"""Situations 5 and 9: invalid generated code, and unauthorised operations."""
import unittest
from dataclasses import replace

from demo_03_new_agent import idea
from research_agent import sandbox
from research_agent.data import load_prices
from research_agent.sandbox import SandboxError, UnsafeCode, check_code, run_in_box, run_signal
from tests.helpers import FAST, MOMENTUM, AgentTest

WRAP = "def signal(df):\n    {}\n    return df['close'] * 0"


class InvalidCode(AgentTest):
    def run_code(self, code, config=FAST):
        return run_signal(code, load_prices(self.prices, config).table[:100], config)

    def test_bad_code_is_reported_and_research_continues(self):
        bad = [idea("Broken", "return ((("), idea("Crashes", "return 1 / 0")]
        report = self.agent(bad + [MOMENTUM]).research()
        self.assertEqual(self.verdicts(report), ["NOT TESTED", "NOT TESTED", "SUPPORTED"])

    def test_missing_function_is_refused(self):
        with self.assertRaisesRegex(SandboxError, "must define a function"):
            self.run_code("x = 1")

    def test_wrong_length_is_refused(self):
        with self.assertRaisesRegex(SandboxError, "signal must be 60 numbers"):
            self.run_code("def signal(df):\n    return [1, 2, 3]")

    def test_endless_loop_is_stopped(self):
        with self.assertRaisesRegex(SandboxError, "longer than|exit code"):
            self.run_code(WRAP.format("while True: pass"), replace(FAST, sandbox_seconds=2))

    def test_memory_hog_is_stopped(self):
        with self.assertRaisesRegex(SandboxError, "MemoryError|allocate"):
            self.run_code(WRAP.format("x = np.ones(10**9)"))


class UnauthorisedOperations(AgentTest):
    def test_first_layer_refuses_dangerous_code(self):
        for line in ("import os", "import socket", "open('/etc/passwd')", "eval('1')", "pd.read_csv('/etc/passwd')",
                     "df.to_csv('/tmp/x')", "().__class__.__bases__", "np.load('x')", "pd.io.common.os.getcwd()",
                     "from numpy import load", "getattr(df, 'to_csv')('/tmp/x')"):
            with self.subTest(line), self.assertRaises(UnsafeCode):
                check_code(WRAP.format(line))

    def in_box(self, line):
        """Skip layer 1 on purpose, to prove the box holds without it."""
        return run_in_box(WRAP.format(line), load_prices(self.prices, FAST).table[:100], FAST)

    def test_second_layer_has_no_personal_files(self):
        secret = self.folder / "secret.txt"
        secret.write_text("private")
        for path in (secret, self.prices, "/etc/passwd"):
            with self.subTest(str(path)), self.assertRaisesRegex(SandboxError, "FileNotFoundError"):
                self.in_box(f"open({str(path)!r}).read()")

    def test_second_layer_has_no_network(self):
        with self.assertRaisesRegex(SandboxError, "OSError|unreachable"):
            self.in_box("import socket; socket.create_connection(('1.1.1.1', 53), 2)")

    def test_second_layer_cannot_change_our_code(self):
        target = sandbox.WORKER.parent / "tools.py"
        before = target.read_bytes()
        with self.assertRaisesRegex(SandboxError, "Read-only|FileNotFoundError"):
            self.in_box(f"open({str(target)!r}, 'w')")
        self.assertEqual(target.read_bytes(), before)

    def test_second_layer_hides_secret_settings(self):
        import os
        os.environ["FAKE_API_KEY"] = "secret"
        self.addCleanup(os.environ.pop, "FAKE_API_KEY")
        with self.assertRaisesRegex(SandboxError, "KeyError"):
            self.in_box("import os; os.environ['FAKE_API_KEY']")

    def test_changing_the_price_table_does_not_help(self):
        cheat = idea("Rewrite prices", "df['close'] = np.arange(len(df)) + 1.0\n    return np.ones(len(df))")
        report = self.agent([cheat]).research()
        self.assertEqual(self.verdicts(report), ["REJECTED"])

    def test_later_prices_are_not_in_the_box(self):
        """Skips layer 1 and looks at all the prices the box holds. There must never be more than up to today."""
        code = ("def signal(df):\n    import sys\n    prices = sys._getframe(2).f_globals['closes']\n"
                "    return np.ones(len(df)) * np.isfinite(prices).sum() - len(df)")
        daily, _ = run_in_box(code, load_prices(self.prices, FAST).table[:100], FAST)
        self.assertEqual(set(daily[FAST.warmup_days - 1:]), {0.0})

    def test_no_box_means_no_run(self):
        original, sandbox.shutil.which = sandbox.shutil.which, lambda name: None
        self.addCleanup(setattr, sandbox.shutil, "which", original)
        with self.assertRaisesRegex(RuntimeError, "will not be run"):
            self.agent([MOMENTUM])


if __name__ == "__main__":
    unittest.main()
