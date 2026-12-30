"""The tools the researcher can use, and the exam every new tool must pass.

A tool is a small function: prices in, one number per day out. The researcher starts
with the few in tools/ and writes more when something is missing.
"""
import ast
import hashlib
from pathlib import Path

import numpy as np

from box import FIRST_DAY, BoxError, run_tool

STARTERS = Path(__file__).parent / "tools"


class ToolRefused(Exception):
    """Why a new tool did not pass. Told to the researcher so it can fix the tool."""


def fingerprint(code):
    """Same fingerprint for the same code, whatever its spacing, comments or description."""
    tree = ast.parse(code)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef)) and ast.get_docstring(node) is not None:
            node.body = node.body[1:] or [ast.Pass()]
    return hashlib.sha256(ast.dump(tree).encode()).hexdigest()


def same(first, second, tolerance=1e-6):
    """Do two lists of answers agree on every day, blanks included?"""
    return bool(np.allclose(first, second, rtol=tolerance, atol=1e-9, equal_nan=True))


class Toolbox:
    def __init__(self, prices):
        """prices: {market name: table}. The first market is used for the exam."""
        self.prices, self.tools, self._answers = prices, {}, {}
        for file in sorted(STARTERS.glob("*.py")):
            code = file.read_text()
            self.tools[file.stem] = {"about": ast.get_docstring(ast.parse(code)), "code": code, "made_by": "us"}

    def values(self, name, market):
        """The tool's answers, one day at a time. Kept, because the same question always has the same answer."""
        key = (name, market)
        if key not in self._answers:
            self._answers[key] = np.array(run_tool(self.tools[name]["code"], self.prices[market])[0])
        return self._answers[key]

    def forget(self, market):
        """The prices of this market changed, so its old answers are worthless."""
        self._answers = {key: answer for key, answer in self._answers.items() if key[1] != market}

    def examine(self, name, about, code, write_again):
        """Raises ToolRefused, or adds the tool.

        write_again(about) returns code written by somebody who only saw the description.
        If both programs give the same numbers, the code does what the description says.
        """
        if not name.isidentifier() or name in self.tools:
            raise ToolRefused(f"'{name}' is not a free, simple name")
        market = next(iter(self.prices))
        prices = self.prices[market]
        try:
            daily, whole = run_tool(code, prices)
        except BoxError as error:
            raise ToolRefused(str(error)) from error
        start = FIRST_DAY - 1
        if not same(daily[start:], whole[start:]):
            raise ToolRefused("its answers change when later prices are visible, so it peeks at the future")
        late = np.array(daily[len(daily) // 4:])
        if np.isnan(late).mean() > 0.1:
            raise ToolRefused("it gives no number on more than 10% of days")
        if np.nanstd(late) < 1e-12:
            raise ToolRefused("it always gives the same number")
        for other in self.tools:
            known = self.values(other, market)
            both = ~np.isnan(known) & ~np.isnan(daily)
            if both.sum() > 100 and abs(np.corrcoef(known[both], np.array(daily)[both])[0, 1]) > 0.99:
                raise ToolRefused(f"it tells us the same as '{other}'")
        second = write_again(about)
        try:
            again, _ = run_tool(second, prices)
        except BoxError as error:
            raise ToolRefused(f"a second program written from your description did not run: {error}") from error
        if not same(daily[start:], again[start:]):
            day = next(d for d in range(start, len(daily)) if not same(daily[d], again[d]))
            raise ToolRefused(f"a second program written from your description gives other numbers (day {day}: yours "
                              f"{daily[day]:.6g}, second {again[day]:.6g}). Make the description exact, or fix the code")
        self.tools[name] = {"about": about, "code": code, "made_by": "researcher", "second_program": second}
        self._answers[name, market] = np.array(daily)
