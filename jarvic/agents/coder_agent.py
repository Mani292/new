# ══════════════════════════════════════════════════════════════════════════════
#  JARVIC-X  ·  agents/coder_agent.py
#  Execute Python, do math, generate scripts, run shell commands
# ══════════════════════════════════════════════════════════════════════════════
from __future__ import annotations
import subprocess
import sys
import io
import contextlib
import traceback
from pathlib import Path
from core.agent import BaseAgent

SCRIPTS_DIR = Path(__file__).parent.parent / "data" / "scripts"


def _run_python(code: str) -> str:
    """Execute Python code in a sandboxed namespace and capture output."""
    stdout_buf = io.StringIO()
    stderr_buf = io.StringIO()
    namespace: dict = {"__builtins__": __builtins__}
    try:
        with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(stderr_buf):
            exec(compile(code, "<jarvic>", "exec"), namespace)  # noqa: S102
        output = stdout_buf.getvalue()
        errors = stderr_buf.getvalue()
        result = output if output else "(no output)"
        if errors:
            result += f"\nSTDERR:\n{errors}"
    except Exception:
        result = f"Error:\n{traceback.format_exc()}"
    return result[:3000]


def _calculate(expression: str) -> str:
    """Evaluate a math expression safely."""
    import math
    safe_globals = {k: getattr(math, k) for k in dir(math) if not k.startswith("_")}
    safe_globals["__builtins__"] = {}
    try:
        result = eval(expression, safe_globals)  # noqa: S307
        return f"{expression} = {result}"
    except Exception as e:
        return f"Calculation error: {e}"


def _save_script(filename: str, code: str, language: str = "python") -> str:
    SCRIPTS_DIR.mkdir(parents=True, exist_ok=True)
    ext = {"python": ".py", "bash": ".sh", "powershell": ".ps1"}.get(language, ".txt")
    if not filename.endswith(ext):
        filename += ext
    path = SCRIPTS_DIR / filename
    path.write_text(code, encoding="utf-8")
    return f"Script saved: {path}"


def _run_shell(command: str, timeout: int = 30) -> str:
    """Run a shell command and return output."""
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        out = result.stdout.strip()
        err = result.stderr.strip()
        if result.returncode != 0:
            return f"Exit code {result.returncode}\n{err or out}"
        return out or "(command completed, no output)"
    except subprocess.TimeoutExpired:
        return f"Command timed out after {timeout}s."
    except Exception as e:
        return f"Shell command failed: {e}"


def _pip_install(package: str) -> str:
    result = subprocess.run(
        [sys.executable, "-m", "pip", "install", package],
        capture_output=True, text=True, timeout=120,
    )
    return result.stdout[-1500:] + result.stderr[-500:]


class CoderAgent(BaseAgent):
    name = "CoderAgent"
    description = "Runs Python code, evaluates math, saves scripts, runs shell commands, installs packages."

    def _register_tools(self):
        r = self.registry

        r.register("run_python", _run_python, "Execute Python code and return output",
            parameters={"code": {"type": "string", "description": "Python code to run"}},
            required=["code"])

        r.register("calculate", _calculate, "Evaluate a math expression (supports math module)",
            parameters={"expression": {"type": "string", "description": "e.g. 'sqrt(144) + 2**10'"}},
            required=["expression"])

        r.register("save_script", _save_script, "Save a code snippet as a script file",
            parameters={
                "filename": {"type": "string",  "description": "Script filename"},
                "code":     {"type": "string",  "description": "The code"},
                "language": {"type": "string",  "description": "python, bash, or powershell"},
            }, required=["filename", "code"])

        r.register("run_shell", _run_shell, "Run a shell / PowerShell command",
            parameters={
                "command": {"type": "string", "description": "Shell command"},
                "timeout": {"type": "integer","description": "Timeout in seconds"},
            }, required=["command"])

        r.register("pip_install", _pip_install, "Install a Python package with pip",
            parameters={"package": {"type": "string", "description": "Package name"}},
            required=["package"])
