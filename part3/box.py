"""Runs AI-written tools in a locked box. Same three layers as our Problem 1 agent:

  1. Read the code first and refuse anything not on the allowed list.
  2. Run it in bubblewrap: no network, no personal files, nothing to write to.
  3. Limit its time and memory.
Without the box the code is not run at all.
"""
import ast
import json
import os
import resource
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ALLOWED_IMPORTS = {"numpy", "pandas", "math"}
BANNED_NAMES = {
    "open", "exec", "eval", "compile", "input", "breakpoint", "getattr", "setattr",
    "delattr", "globals", "locals", "vars", "memoryview", "help", "exit", "quit",
}
SAFE_TO = {"to_numpy", "to_datetime", "to_numeric", "to_frame", "to_list", "to_timedelta"}
BANNED_ATTRIBUTES = {
    "io", "lib", "os", "sys", "ctypeslib", "load", "save", "savez", "savez_compressed", "savetxt",
    "loadtxt", "genfromtxt", "fromfile", "tofile", "memmap", "eval", "query", "testing", "f2py",
}
WORKER = Path(__file__).with_name("box_worker.py")
MEMORY = 1024 ** 3
FIRST_DAY = 60   # history a tool gets before its first answer


class BoxError(Exception):
    """The code was refused, crashed, or broke a limit."""


def check_code(code):
    """Layer 1: read the code without running it."""
    if len(code) > 5000:
        raise BoxError("the code is too long")
    try:
        tree = ast.parse(code)
    except (SyntaxError, ValueError) as error:
        raise BoxError(f"not valid Python: {error}") from error
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules, names = [a.name for a in node.names], []
        elif isinstance(node, ast.ImportFrom):
            modules, names = [node.module or ""], [a.name for a in node.names]
        else:
            modules, names = [], [node.attr] if isinstance(node, ast.Attribute) else []
        for module in modules:
            if module not in ALLOWED_IMPORTS:
                raise BoxError(f"import of '{module}' is not allowed")
        for name in names:
            reads_or_writes = name.startswith("read_") or (name.startswith("to_") and name not in SAFE_TO)
            if name.startswith("_") or name in BANNED_ATTRIBUTES or reads_or_writes:
                raise BoxError(f"'.{name}' is not allowed")
        if isinstance(node, ast.Name) and (node.id in BANNED_NAMES or node.id.startswith("__")):
            raise BoxError(f"'{node.id}' is not allowed")
    if "tool" not in [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]:
        raise BoxError("the code must define a function called tool(df)")


def run_tool(code, prices, seconds=60):
    """Returns (daily, whole): answers made one day at a time, and answers made with all prices visible."""
    check_code(code)
    return run_in_box(code, prices, seconds)


def run_in_box(code, prices, seconds=60):
    """Layers 2 and 3. Tests call this directly to prove the box holds by itself."""
    if shutil.which("bwrap") is None:
        raise BoxError("bubblewrap is not installed, so generated code will not be run")
    first_day = min(FIRST_DAY, len(prices))
    table = prices.assign(date=prices["date"].dt.strftime("%Y-%m-%d")).astype(object)
    rows = table.where(table.notna(), None).values.tolist()
    job = {"code": code, "first_day": first_day, "days": len(rows), "columns": list(table.columns)}
    answers, too_late = None, threading.Event()
    with tempfile.TemporaryFile("w+") as errors:
        box = subprocess.Popen(_command(), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errors,
                               text=True, preexec_fn=lambda: _set_limits(seconds))
        clock = threading.Timer(seconds, lambda: (too_late.set(), box.kill()))
        clock.start()
        try:
            with box:
                answers = _ask_day_by_day(box, job, rows)
        except (OSError, ValueError, TypeError):
            pass   # the box stopped or sent nonsense; explained below
        finally:
            clock.cancel()
        errors.seek(0)
        lines = errors.read().strip().splitlines()
    if too_late.is_set():
        raise BoxError(f"the code took longer than {seconds} seconds")
    if box.returncode != 0:
        raise BoxError(f"the code failed: {lines[-1][:300] if lines else f'exit code {box.returncode}'}")
    if answers is None or any(len(a) != len(prices) for a in answers):   # never trust the shape of what comes back
        raise BoxError("the box returned something unreadable")
    return answers


def _ask_day_by_day(box, job, rows):
    """Send one day's prices, wait for the answer, then send the next. The box never holds a later price."""
    def send(message):
        box.stdin.write(json.dumps(message) + "\n")
        box.stdin.flush()

    def number(value):
        return float("nan") if value is None else float(value)

    send(job)
    daily = []
    for day, row in enumerate(rows, start=1):
        send(row)
        daily.append(number(json.loads(box.stdout.readline())) if day >= job["first_day"] else float("nan"))
    return daily, [number(value) for value in json.loads(box.stdout.readline())]


def _command():
    command = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--clearenv",
               "--setenv", "OPENBLAS_NUM_THREADS", "1", "--ro-bind", "/usr", "/usr",
               "--tmpfs", "/tmp"]   # /tmp comes first, in case Python itself lives there
    for name in ("/lib", "/lib64", "/bin"):
        if Path(name).exists():
            command += ["--ro-bind", str(Path(name).resolve()), name]
    # Only Python itself and its libraries are visible, and read-only.
    python = os.path.abspath(sys.executable)
    folders = [os.path.abspath(sys.base_prefix), os.path.abspath(sys.prefix)]
    if os.path.islink(python):   # a venv's python is a shortcut; its target must be visible too
        folders.append(os.path.dirname(os.path.dirname(os.path.join(os.path.dirname(python), os.readlink(python)))))
    for folder in dict.fromkeys(map(os.path.normpath, folders)):
        command += ["--ro-bind", folder, folder]
    return command + ["--proc", "/proc", "--dev", "/dev", "--chdir", "/tmp",
                      "--ro-bind", str(WORKER), "/worker.py", python, "-I", "-B", "/worker.py"]


def _set_limits(seconds):
    for limit, value in ((resource.RLIMIT_AS, MEMORY), (resource.RLIMIT_CPU, seconds),
                         (resource.RLIMIT_FSIZE, 1024 ** 2), (resource.RLIMIT_CORE, 0)):
        resource.setrlimit(limit, (value, value))
