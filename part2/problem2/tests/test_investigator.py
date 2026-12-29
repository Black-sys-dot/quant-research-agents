"""Checks everything around the AI, using prepared AI answers. No key, no cost."""
import json
import unittest

import numpy as np

from investigator import DISTRUST, MAX_TURNS, TRUST, UNKNOWN, investigate
from lab import REPORT, TESTS, TOOLS, VOICE_SYSTEM, WORLDS, BudgetExceeded, Lab, best_sharpe_from_luck, sharpe


def step(action, *proof, cause="peeking", other="luck, ruled out", weighed=tuple(TESTS)):
    weights = [{"test": name, "weight": 5, "why": "test"} for name in weighed]
    return json.dumps({"why": "test", "weights": weights, "cause": cause, "other": other, "action": action, "question": "what happens?", "proof": list(proof)})


class FakeAI:
    """Gives prepared answers in order, then repeats the last one."""

    def __init__(self, *answers):
        self.answers, self.prompts = list(answers), []

    def ask(self, prompt):
        self.prompts.append(prompt)
        answer = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        if isinstance(answer, Exception):
            raise answer
        return answer, 0


def run(*answers, world="leakage", **lab):
    ai = FakeAI(*answers)
    return investigate(Lab(world, seed=5, **{"glitch_rate": 0, **lab}), ai, wait=0), ai


class Verdicts(unittest.TestCase):
    def test_distrust_with_two_tests(self):
        result, _ = run(step("delay_signal"), step("test_fresh_data"),
                        step(DISTRUST, "delay_signal", "test_fresh_data"))
        self.assertEqual((result["verdict"], result["calls_used"]), (DISTRUST, 2))

    def test_distrust_needs_a_cause_and_another_explanation(self):
        for missing in ({"cause": ""}, {"other": " "}):
            result, ai = run(step("delay_signal"), step("test_fresh_data"),
                             step(DISTRUST, "delay_signal", "test_fresh_data", **missing))
            self.assertEqual(result["verdict"], UNKNOWN)
            self.assertIn("name the cause", ai.prompts[-1])

    def test_every_answered_test_must_be_weighed(self):
        result, ai = run(step("delay_signal"), step("test_fresh_data"),
                         step(DISTRUST, "delay_signal", "test_fresh_data", weighed=["delay_signal"]),
                         step(DISTRUST, "delay_signal", "test_fresh_data"))
        self.assertIn("give a weight first to: test_fresh_data", ai.prompts[-1])   # only the missing one
        self.assertEqual(result["verdict"], DISTRUST)
        self.assertEqual({w["test"] for w in result["weights"]}, set(TESTS))

    def test_headline_numbers_or_one_test_are_not_enough(self):
        result, _ = run(step(DISTRUST, "sharpe"), step("delay_signal"), step(DISTRUST, "delay_signal", "sharpe"))
        self.assertEqual(result["verdict"], UNKNOWN)

    def test_what_people_say_is_not_proof(self):
        result, _ = run(step("ask_anything"), step("delay_signal"), step(DISTRUST, "ask_anything", "delay_signal"))
        self.assertEqual(result["verdict"], UNKNOWN)

    def test_tests_that_were_never_run_do_not_count(self):
        result, _ = run(step(DISTRUST, "delay_signal", "test_fresh_data"))
        self.assertEqual(result["verdict"], UNKNOWN)

    def test_trust_needs_every_test(self):
        asked = list(map(step, TESTS))
        self.assertEqual(run(*asked, step(TRUST), world="genuine")[0]["verdict"], TRUST)
        result, ai = run(*asked[:-1], step(TRUST), world="genuine")
        self.assertEqual(result["verdict"], UNKNOWN)
        self.assertIn("not answered yet: test_fresh_data", ai.prompts[-1])   # the AI is told what is missing

    def test_ai_may_say_it_cannot_tell(self):
        self.assertEqual(run(step(UNKNOWN))[0]["verdict"], UNKNOWN)


class MemoryAndTrail(unittest.TestCase):
    def test_answers_are_remembered(self):
        _, ai = run(step("read_trial_log"), step(UNKNOWN))
        self.assertIn("YOUR MEMORY\nempty", ai.prompts[0])
        self.assertIn("versions_tried", ai.prompts[1])

    def test_everything_is_recorded(self):
        result, _ = run(step("read_trial_log"), step(TRUST), "not json", step(UNKNOWN))
        self.assertEqual([s["action"] for s in result["audit_trail"]], ["read_trial_log", TRUST, "unusable AI answer"])
        json.dumps(result)

    def test_hidden_truth_is_never_shown_to_the_ai(self):
        _, ai = run(*map(step, TOOLS), step(UNKNOWN), world="overfitting")
        self.assertNotIn("overfitting", ai.prompts[-1])


class Limits(unittest.TestCase):
    def test_never_more_than_20_calls(self):
        result, ai = run(step("read_trial_log"))
        self.assertEqual((result["verdict"], result["calls_used"]), (UNKNOWN, 20))
        self.assertIn("Calls left: 0", ai.prompts[-1])

    def test_ai_can_still_decide_after_the_last_call(self):
        result, _ = run(step("delay_signal"), step("test_fresh_data"), step("read_trial_log"),
                        step(DISTRUST, "delay_signal", "test_fresh_data"), max_calls=2)
        self.assertEqual((result["verdict"], result["calls_used"]), (DISTRUST, 2))

    def test_broken_ai_ends_safely(self):
        for bad in (ConnectionError("down"), "not json", "[]", step("approve_everything")):
            with self.subTest(bad):
                result, ai = run(bad)
                self.assertEqual((result["verdict"], result["calls_used"]), (UNKNOWN, 0))
                self.assertEqual(len(ai.prompts), MAX_TURNS)


class LabVoice(unittest.TestCase):
    def test_reply_comes_with_the_exact_numbers(self):
        voice = FakeAI('{"reply": "The Sharpe ratio was 99."}')   # a wrong number from the AI
        answer = Lab("genuine", glitch_rate=0, voice=voice).call("rerun_backtest", "Same numbers?")
        self.assertEqual(answer["reply"], "The Sharpe ratio was 99.")
        self.assertAlmostEqual(answer["numbers"]["sharpe"], REPORT["sharpe"], delta=0.1)
        self.assertIn("Same numbers?", voice.prompts[0])

    def test_voice_is_never_told_the_secret(self):
        for world in WORLDS:
            voice = FakeAI('{"reply": "ok"}')
            lab = Lab(world, glitch_rate=0, voice=voice)
            for tool in TOOLS:
                lab.call(tool, "what happens?")
            for secret in WORLDS:
                self.assertNotIn(secret, VOICE_SYSTEM + "".join(voice.prompts))

    def test_broken_voice_still_gives_numbers(self):
        for bad in (ConnectionError("down"), "not json"):
            answer = Lab("genuine", glitch_rate=0, voice=FakeAI(bad)).call("read_trial_log")
            self.assertEqual((answer["status"], answer["reply"]), ("ok", ""))
            self.assertTrue(answer["numbers"])


class SimulatedLab(unittest.TestCase):
    def test_lab_refuses_call_21(self):
        lab = Lab("genuine")
        for _ in range(20):
            lab.call("read_trial_log")
        with self.assertRaises(BudgetExceeded):
            lab.call("read_trial_log")

    def test_same_test_twice_gives_the_same_numbers(self):
        lab = Lab("leakage", glitch_rate=0)
        self.assertEqual(lab.call("delay_signal"), lab.call("delay_signal"))

    def test_costs_never_improve_a_result(self):
        for world in set(WORLDS) - {"records_missing"}:
            lab = Lab(world, seed=5, glitch_rate=0)
            before, after = (lab.call(t)["numbers"]["sharpe"] for t in ("rerun_backtest", "rerun_with_costs"))
            self.assertLessEqual(after, before, world)

    def test_genuine_story_passes_every_test(self):
        for world in ("genuine", "genuine_many_tries"):
            lab = Lab(world, seed=5, glitch_rate=0)
            for tool in ("rerun_backtest", "delay_signal", "rerun_with_costs", "test_fresh_data"):
                numbers = lab.call(tool)["numbers"]
                self.assertGreater(numbers["sharpe"], 3, tool)
                self.assertGreater(numbers["win_rate"], 0.8, tool)
            lucky = lab.call("read_trial_log")["numbers"]["best_sharpe_expected_from_luck_alone"]
            self.assertLess(lucky, REPORT["sharpe"] / 2, world)

    def test_stories_that_cannot_be_settled(self):
        lab = Lab("stopped_working", seed=5, glitch_rate=0)
        sharpes = {t: lab.call(t)["numbers"]["sharpe"] for t in TESTS if t != "read_trial_log"}
        self.assertEqual([t for t, s in sharpes.items() if s < REPORT["sharpe"] / 2], ["test_fresh_data"])
        lab = Lab("half_missing", seed=5, glitch_rate=0)
        self.assertEqual([t for t in TESTS if lab.call(t)["status"] == "unavailable"], ["read_trial_log", "test_fresh_data"])

    def test_deleted_records_make_every_test_unavailable(self):
        lab = Lab("records_missing", glitch_rate=0)
        self.assertEqual({lab.call(tool)["status"] for tool in TESTS}, {"unavailable"})

    def test_every_dishonest_story_fails_at_least_two_tests(self):
        """Otherwise the detective could never prove the problem."""
        for world in ("leakage", "overfitting", "slow_luck", "costs_ignored", "misreported"):
            lab = Lab(world, seed=5, glitch_rate=0)
            sharpes = [lab.call(t)["numbers"]["sharpe"] for t in TESTS if t != "read_trial_log"]
            lucky = lab.call("read_trial_log")["numbers"]["best_sharpe_expected_from_luck_alone"]
            problems = sum(s < REPORT["sharpe"] / 2 for s in sharpes) + (lucky > REPORT["sharpe"])
            self.assertGreaterEqual(problems, 2, world)

    def test_luck_depends_on_tries_and_days(self):
        lucky = {w: Lab(w, glitch_rate=0).call("read_trial_log")["numbers"]["best_sharpe_expected_from_luck_alone"]
                 for w in ("genuine", "overfitting")}
        self.assertLess(lucky["genuine"], 2)
        self.assertGreater(lucky["overfitting"], REPORT["sharpe"])

    def test_simulated_returns_really_match_the_report(self):
        got = Lab("genuine", glitch_rate=0)._rerun_backtest()
        for name in ("sharpe", "annual_return", "win_rate", "max_drawdown"):
            self.assertAlmostEqual(got[name], REPORT[name], delta=abs(REPORT[name]) * 0.02)


class LuckScore(unittest.TestCase):
    def test_formula_agrees_with_trying_many_skill_free_strategies(self):
        rng = np.random.default_rng(0)
        for versions, days in ((20, 500), (300, 250)):
            best = [max(map(sharpe, rng.normal(0, 0.01, (versions, days)))) for _ in range(60)]
            self.assertAlmostEqual(best_sharpe_from_luck(versions, days), sum(best) / len(best), delta=0.25)


if __name__ == "__main__":
    unittest.main()
