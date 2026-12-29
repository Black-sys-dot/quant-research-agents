"""Runs AI-written code in a locked box.

Three layers, so one mistake is not enough to escape:
  1. Read the code first and refuse anything not on the allowed list.
  2. Run it in bubblewrap: no network, no personal files, nothing to write to.
  3. Limit its time and memory.
If the box is not available we refuse to run the code at all.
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
WORKER = Path(__file__).with_name("sandbox_worker.py")


class SandboxError(Exception):
    """The code was refused, crashed, or broke a limit."""


class UnsafeCode(SandboxError):
    """The code tried something it is not allowed to do."""


def check_code(code):
    """Layer 1: read the code without running it."""
    if len(code) > 5000:
        raise UnsafeCode("code is too long")
    try:
        tree = ast.parse(code)
    except (SyntaxError, ValueError) as error:
        raise SandboxError(f"not valid Python: {error}") from error
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            for name in names:
                if name not in ALLOWED_IMPORTS:
                    raise UnsafeCode(f"import of '{name}' is not allowed")
            if isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    _check_attribute(alias.name)
        elif isinstance(node, ast.Name) and (node.id in BANNED_NAMES or node.id.startswith("__")):
            raise UnsafeCode(f"'{node.id}' is not allowed")
        elif isinstance(node, ast.Attribute):
            _check_attribute(node.attr)
    functions = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
    if "signal" not in functions:
        raise SandboxError("code must define a function called signal(df)")


def _check_attribute(name):
    writes_or_reads = name.startswith("read_") or (name.startswith("to_") and name not in SAFE_TO)
    if name.startswith("_") or name in BANNED_ATTRIBUTES or writes_or_reads:
        raise UnsafeCode(f"'.{name}' is not allowed")


def run_signal(code, table, config):
    """Returns two lists of signals:
    daily   - made one day at a time, when later prices were not yet in the box
    at_once - made with the whole table visible, as the original agent did
    """
    check_code(code)
    return run_in_box(code, table, config)


def check_box_works(table, config):
    """Run once at startup, so a broken box is never blamed on somebody's idea."""
    try:
        daily, at_once = run_signal("def signal(df):\n    return df['close'] * 0 + 1",
                                    table[:config.warmup_days + 1], config)
    except SandboxError as error:
        raise RuntimeError(f"the sandbox does not work on this computer: {error}") from error
    if daily[-2:] != [1.0, 1.0] or set(at_once) != {1.0}:
        raise RuntimeError("the sandbox gave a wrong answer to a simple check")


def run_in_box(code, table, config):
    """Layers 2 and 3. Tests call this directly to prove the box holds by itself."""
    if shutil.which("bwrap") is None:
        raise SandboxError("bubblewrap is not installed, so generated code will not be run")
    rows = list(zip(table["date"].dt.strftime("%Y-%m-%d %H:%M:%S"), table["close"].tolist()))
    answers, too_late = None, threading.Event()
    with tempfile.TemporaryFile("w+") as errors:
        box = subprocess.Popen(_box_command(), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errors,
                               text=True, preexec_fn=lambda: _set_limits(config))
        clock = threading.Timer(config.sandbox_seconds, lambda: (too_late.set(), box.kill()))
        clock.start()
        try:
            with box:
                answers = _ask_day_by_day(box, code, rows, config.warmup_days)
        except (OSError, ValueError, TypeError):
            pass   # the box stopped or sent nonsense; explained below
        finally:
            clock.cancel()
        errors.seek(0)
        lines = errors.read().strip().splitlines()
    if too_late.is_set():
        raise SandboxError(f"code took longer than {config.sandbox_seconds} seconds")
    if box.returncode != 0:
        raise SandboxError(f"code failed: {lines[-1][:300] if lines else f'exit code {box.returncode}'}")
    # Never trust the shape of what comes back.
    if answers is None or any(len(a) != len(table) for a in answers):
        raise SandboxError("the box returned unreadable output")
    return answers


def _ask_day_by_day(box, code, rows, warmup):
    """Send one day's price, wait for the signal, then send the next. The box never holds a later price."""
    def send(message):
        box.stdin.write(json.dumps(message) + "\n")
        box.stdin.flush()

    def number(value):
        return float("nan") if value is None else float(value)

    send({"code": code, "days": len(rows), "warmup": warmup})
    daily = []
    for day, row in enumerate(rows, start=1):
        send(row)
        daily.append(number(json.loads(box.stdout.readline())) if day >= warmup else float("nan"))
    return daily, [number(value) for value in json.loads(box.stdout.readline())]


def _box_command(worker=WORKER, files=()):
    """files: extra (path on this computer, path in the box) pairs, all read-only."""
    command = [
        "bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--clearenv",
        "--setenv", "OPENBLAS_NUM_THREADS", "1", "--setenv", "PYTHONDONTWRITEBYTECODE", "1",
        "--ro-bind", "/usr", "/usr", "--tmpfs", "/tmp",   # /tmp comes first, in case Python itself lives there
    ]
    for name in ("/lib", "/lib64", "/bin"):
        if Path(name).exists():
            command += ["--ro-bind", str(Path(name).resolve()), name]
    # Only Python itself and its libraries are visible, and read-only.
    base, prefix, python = (os.path.abspath(p) for p in (sys.base_prefix, sys.prefix, sys.executable))
    folders = [base, prefix]
    if os.path.islink(python):   # a venv's python is a shortcut; its target must be visible too
        folders.append(os.path.dirname(os.path.dirname(os.path.join(os.path.dirname(python), os.readlink(python)))))
    for folder in dict.fromkeys(map(os.path.normpath, folders)):
        command += ["--ro-bind", folder, folder]
    command += ["--proc", "/proc", "--dev", "/dev", "--chdir", "/tmp"]
    for source, name in files:
        command += ["--ro-bind", str(source), name]
    command += ["--ro-bind", str(worker), "/worker.py", python, "-I", "/worker.py"]
    return command


def _set_limits(config):
    memory = config.sandbox_memory_mb * 1024 * 1024
    resource.setrlimit(resource.RLIMIT_AS, (memory, memory))
    resource.setrlimit(resource.RLIMIT_CPU, (config.sandbox_seconds, config.sandbox_seconds))
    resource.setrlimit(resource.RLIMIT_FSIZE, (1024 * 1024, 1024 * 1024))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
