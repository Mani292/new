# ══════════════════════════════════════════════════════════════════════════════
#  JARVIC-X  ·  agents/system_agent.py
#  Windows system control — apps, volume, power, processes
# ══════════════════════════════════════════════════════════════════════════════
from __future__ import annotations
import os
import subprocess
import psutil
from core.agent import BaseAgent


APPS = {
    "chrome":    "start chrome",
    "firefox":   "start firefox",
    "edge":      "start msedge",
    "notepad":   "notepad",
    "calculator":"calc",
    "explorer":  "explorer",
    "task manager": "taskmgr",
    "paint":     "mspaint",
    "spotify":   "start spotify",
    "discord":   "start discord",
    "vscode":    "code",
    "cmd":       "start cmd",
    "powershell":"start powershell",
    "word":      "start winword",
    "excel":     "start excel",
}


def _open_app(app_name: str) -> str:
    key = app_name.lower().strip()
    cmd = APPS.get(key)
    if cmd:
        os.system(cmd)
        return f"Opened {app_name} successfully."
    # Try as a direct executable
    try:
        subprocess.Popen(app_name, shell=True)
        return f"Attempted to launch: {app_name}"
    except Exception as e:
        return f"Could not open '{app_name}': {e}"


def _close_app(process_name: str) -> str:
    killed = []
    for proc in psutil.process_iter(["name", "pid"]):
        if process_name.lower() in proc.info["name"].lower():
            proc.kill()
            killed.append(proc.info["name"])
    return f"Killed: {', '.join(killed)}" if killed else f"No process named '{process_name}' found."


def _set_volume(level: int) -> str:
    # Uses PowerShell to set system volume (0–100)
    level = max(0, min(100, level))
    script = (
        f"$obj = New-Object -ComObject WScript.Shell; "
        f"1..50 | ForEach-Object {{ $obj.SendKeys([char]174) }}; "  # mute first
        f"$steps = [math]::Round({level} / 2); "
        f"1..$steps | ForEach-Object {{ $obj.SendKeys([char]175) }}"
    )
    subprocess.run(["powershell", "-Command", script], capture_output=True)
    return f"Volume set to approximately {level}%."


def _shutdown(action: str) -> str:
    actions = {
        "shutdown": "shutdown /s /t 5",
        "restart":  "shutdown /r /t 5",
        "sleep":    "rundll32.exe powrprof.dll,SetSuspendState 0,1,0",
        "lock":     "rundll32.exe user32.dll,LockWorkStation",
        "hibernate":"shutdown /h",
    }
    cmd = actions.get(action.lower())
    if not cmd:
        return f"Unknown action: {action}. Use: shutdown, restart, sleep, lock, hibernate."
    os.system(cmd)
    return f"Executing: {action}."


def _list_processes(filter_name: str = "") -> str:
    procs = []
    for p in psutil.process_iter(["name", "pid", "cpu_percent", "memory_info"]):
        try:
            name = p.info["name"]
            if filter_name and filter_name.lower() not in name.lower():
                continue
            mem_mb = round(p.info["memory_info"].rss / 1_048_576, 1)
            procs.append(f"{name} (PID:{p.info['pid']}) — {mem_mb} MB")
        except Exception:
            pass
    if not procs:
        return "No matching processes found."
    return "\n".join(procs[:20])


class SystemAgent(BaseAgent):
    name = "SystemAgent"
    description = "Controls Windows: opens/closes apps, manages processes, volume, power states."

    def _register_tools(self):
        r = self.registry

        r.register("open_app", _open_app, "Open an application by name",
            parameters={"app_name": {"type": "string", "description": "App to open e.g. chrome, spotify, notepad"}},
            required=["app_name"])

        r.register("close_app", _close_app, "Kill/close a running process",
            parameters={"process_name": {"type": "string", "description": "Process name to kill e.g. chrome.exe"}},
            required=["process_name"])

        r.register("set_volume", _set_volume, "Set system volume 0–100",
            parameters={"level": {"type": "integer", "description": "Volume level 0 to 100"}},
            required=["level"])

        r.register("power_action", _shutdown, "Shutdown, restart, sleep, lock, or hibernate the PC",
            parameters={"action": {"type": "string", "enum": ["shutdown","restart","sleep","lock","hibernate"]}},
            required=["action"])

        r.register("list_processes", _list_processes, "List running processes, optionally filtered by name",
            parameters={"filter_name": {"type": "string", "description": "Optional filter string"}})
