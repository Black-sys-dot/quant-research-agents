"""The loop: get an idea, check it, test it, let the verifier attack it, remember it."""
import ast
import hashlib
import json
import time
from dataclasses import asdict

from . import verifier
from .config import Config
from .context import build_context, describe_training_data
from .data import load_prices
from .llm import LLMError, read_idea
from .sandbox import SandboxError, check_box_works, run_signal
from .store import Store
from .tools import MathError, standard_toolbox


def code_fingerprint(code):
    """Same fingerprint for the same code, whatever its spacing or comments."""
    try:
        text = ast.dump(ast.parse(code))
    except (SyntaxError, ValueError):
        text = code
    return hashlib.sha256(text.encode()).hexdigest()


class ResearchAgent:
    def __init__(self, llm, data_path, store_path, config=Config(), toolbox=None, say=lambda text: None):
        self.llm, self.config, self.say = llm, config, say
        self.tools = toolbox or standard_toolbox()        # stops here if any maths tool is wrong
        self.data = load_prices(data_path, config)        # stops here if the data is unusable
        check_box_works(self.data.table, config)          # stops here if code cannot be locked in
        rows = len(self.data.table)
        self.train_end = int(rows * config.train_share)
        self.validation_end = int(rows * (config.train_share + config.validation_share))
        self.returns = self.tools.make_returns(self.data.table["close"], self.data.table["date"], config.max_gap_days)
        self.summary = describe_training_data(self.data.table[:self.train_end], config)

        self.store = Store(store_path)
        run, resumed = self.store.open_run(self.data.sha256, json.dumps(asdict(config), sort_keys=True))
        self.run_id = run["id"]
        self.llm_calls, self.tokens = run["llm_calls"], run["tokens"]
        self.earlier_seconds, self.started = run["seconds"], time.monotonic()
        self._log("resumed" if resumed else "started", f"data {self.data.sha256[:12]}, {rows} rows")
        for warning in self.data.warnings:
            self._log("data warning", warning)

    # ---- the main loop ----
    def research(self):
        self._finish_interrupted_work()
        wasted, problem = 0, None
        while True:
            stop = self._budget_reason()
            if stop is None and wasted >= self.config.max_wasted_turns:
                stop = f"{wasted} turns in a row gave nothing new"
            if stop:
                return self._finish(stop)
            try:
                idea = self._ask_for_idea(problem)
            except LLMError as error:
                problem, wasted = str(error), wasted + 1
                self._log("LLM problem", problem)
                continue
            fingerprint = code_fingerprint(idea["code"])
            if any(e["code_hash"] == fingerprint for e in self._history()):
                problem, wasted = f"'{idea['title']}' was already tested", wasted + 1
                self._log("repeat skipped", problem)
                continue
            experiment = self.store.start_experiment(self.run_id, self.data.sha256, idea, fingerprint)
            useful, problem = self._run_experiment(experiment, idea)
            wasted = 0 if useful else wasted + 1

    def _run_experiment(self, experiment, idea):
        """Returns (was this useful?, problem to tell the LLM about)."""
        self._log("testing", idea["title"])
        try:
            verdict, metrics, signal_hash = self._test(idea["code"], experiment)
        except (SandboxError, MathError) as error:
            history = self._history()
            crashed_twice = bool(history) and history[-1]["status"] == "failed"
            self.store.finish_experiment(experiment, "failed", "NOT TESTED", [str(error)], {})
            self._log("not tested", f"{idea['title']}: {error}")
            if crashed_twice:
                return False, f"{error}. Move on to a different idea."
            return False, f"{error}. Fix the code and send the same idea again. Your code was:\n{idea['code']}"
        status = "repeat" if verdict is None else "done"
        label = "REPEAT" if verdict is None else verdict.label
        reasons = ["same signals as an earlier idea"] if verdict is None else verdict.reasons
        self.store.finish_experiment(experiment, status, label, reasons, metrics, signal_hash)
        self._log("verdict", f"{idea['title']}: {label} - {reasons[0]}")
        return verdict is not None, None if verdict else reasons[0]

    # ---- testing one idea ----
    def _test(self, code, experiment):
        cfg, table = self.config, self.data.table
        # The locked final rows are not even sent to the code at this stage.
        visible = table[:self.validation_end]
        signal, at_once = run_signal(code, visible, cfg)   # made one day at a time
        signal_hash = hashlib.sha256(json.dumps([round(x, 9) for x in signal]).encode()).hexdigest()
        history = self._history()
        if any(e["signal_hash"] == signal_hash for e in history):
            return None, {}, signal_hash
        if verifier.tried_to_peek(signal, at_once, cfg.warmup_days):
            return verifier.Verdict(verifier.REJECTED, ["the code used future prices"]), {}, signal_hash

        metrics = {"train": self._score(signal, cfg.warmup_days, self.train_end),
                   "validation": self._score(signal, self.train_end, self.validation_end)}
        tried = 1 + sum(e["status"] == "done" for e in history)
        verdict = verifier.judge_seen_and_unseen(metrics["train"], metrics["validation"], cfg, tried)
        if verdict is None:
            opened = 1 + sum("test" in e["metrics"] for e in history)
            self._log("final test opened", f"experiment {experiment}, opening number {opened}")
            full, full_at_once = run_signal(code, table, cfg)
            if verifier.tried_to_peek(full, full_at_once, cfg.warmup_days):
                return verifier.Verdict(verifier.REJECTED, ["the code used future prices"]), metrics, signal_hash
            metrics["test"] = self._score(full, self.validation_end, len(table))
            verdict = verifier.judge_final(metrics["test"], cfg, opened)
        return verdict, metrics, signal_hash

    def _score(self, signal, start, end):
        cfg, tools = self.config, self.tools
        positions = tools.make_positions(signal)[start:end]
        returns = self.returns[start:end]
        earned = tools.strategy_returns(positions, returns, cfg.cost_per_trade)
        active = int((positions != 0).sum())
        if active < cfg.min_active_days:
            return {"active_days": active}
        score = tools.sharpe(earned, cfg.periods_per_year)

        # A second, separate calculation must agree before we use the number.
        skipped = set((self.data.table["date"].diff().dt.days > cfg.max_gap_days).to_numpy().nonzero()[0])
        again = verifier.recompute_sharpe(signal, self.data.table["close"].tolist(), skipped, start, end, cfg)
        if abs(score - again) > 1e-6:
            raise MathError(f"two calculations disagree ({score:.4f} and {again:.4f}); result thrown away")

        half = len(earned) // 2
        return {
            "sharpe": score,
            "luck_chance": tools.luck_chance(positions, returns, cfg.cost_per_trade),
            "max_drawdown": tools.max_drawdown(earned),
            "total_return": float((1 + earned).prod() - 1),
            "buy_and_hold_return": float((1 + returns).prod() - 1),
            "active_days": active,
            "first_half_mean": float(earned[:half].mean()),
            "second_half_mean": float(earned[half:].mean()),
        }

    # ---- asking the LLM ----
    def _ask_for_idea(self, problem):
        context = build_context(self.summary, self._history(), problem)
        for attempt in range(1, self.config.llm_attempts + 1):
            self.llm_calls += 1
            try:
                text, tokens = self.llm.ask(context)
                self.tokens += tokens
                return read_idea(text)
            except LLMError as error:
                last = error
                self._log("LLM attempt failed", f"attempt {attempt}: {error}")
            finally:
                self._save_spending()
            if self._budget_reason():
                break
            if attempt < self.config.llm_attempts:
                time.sleep(self.config.llm_wait_seconds * 2 ** (attempt - 1))
        raise last

    # ---- budget, memory and reporting ----
    def _seconds(self):
        return self.earlier_seconds + time.monotonic() - self.started

    def _budget_reason(self):
        cfg = self.config
        done = sum(e["run_id"] == self.run_id for e in self._history())
        if self.llm_calls >= cfg.max_llm_calls:
            return "LLM call budget used up"
        if done >= cfg.max_experiments:
            return "experiment budget used up"
        if self.tokens >= cfg.max_tokens:
            return "token budget used up"
        if self._seconds() >= cfg.max_seconds:
            return "time budget used up"
        return None

    def _history(self):
        return [e for e in self.store.experiments(self.data.sha256) if e["status"] != "running"]

    def _finish_interrupted_work(self):
        """The idea was saved before the crash, so test it without paying the LLM again."""
        for e in self.store.experiments(self.data.sha256):
            if e["status"] == "running" and e["run_id"] == self.run_id:
                self._log("recovered", f"restarting '{e['title']}' after an interruption")
                self._run_experiment(e["id"], e)

    def _save_spending(self):
        self.store.save_spending(self.run_id, self.llm_calls, self.tokens, self._seconds())

    def _log(self, kind, detail):
        self.store.log(self.run_id, kind, detail)
        self.say(f"[{kind}] {detail}")

    def _finish(self, reason):
        self._save_spending()
        self.store.finish_run(self.run_id, reason)
        self._log("stopped", reason)
        mine = [e for e in self.store.experiments(self.data.sha256) if e["run_id"] == self.run_id]
        fields = ("id", "title", "reasoning", "reject_if", "verdict", "reasons", "metrics", "code", "code_hash")
        return {
            "stopped_because": reason,
            "data_sha256": self.data.sha256,
            "data_warnings": self.data.warnings,
            "config": asdict(self.config),
            "spent": {"llm_calls": self.llm_calls, "tokens": self.tokens, "seconds": round(self._seconds(), 1)},
            "findings": [{name: e[name] for name in fields} for e in mine],
        }
