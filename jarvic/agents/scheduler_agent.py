# ══════════════════════════════════════════════════════════════════════════════
#  JARVIC-X  ·  agents/scheduler_agent.py
#  Reminders, timers, alarms — in-process scheduler (schedule library)
# ══════════════════════════════════════════════════════════════════════════════
from __future__ import annotations
import schedule
import time
import threading
from datetime import datetime, timedelta
from core.agent import BaseAgent

_reminders: list[dict] = []         # active reminder log
_scheduler_thread: threading.Thread | None = None
_scheduler_running = False


def _ensure_scheduler():
    global _scheduler_thread, _scheduler_running
    if _scheduler_running:
        return
    _scheduler_running = True

    def _loop():
        while _scheduler_running:
            schedule.run_pending()
            time.sleep(1)

    _scheduler_thread = threading.Thread(target=_loop, daemon=True)
    _scheduler_thread.start()


def _remind_in(seconds: int, message: str) -> str:
    _ensure_scheduler()
    fire_at = datetime.now() + timedelta(seconds=seconds)

    def _fire():
        print(f"\n\n🔔 REMINDER: {message}\n")
        try:
            import pyttsx3
            engine = pyttsx3.init()
            engine.say(f"Reminder: {message}")
            engine.runAndWait()
        except Exception:
            pass
        _reminders.append({"message": message, "fired": True, "at": str(fire_at)})
        return schedule.CancelJob

    schedule.every(seconds).seconds.do(_fire)
    _reminders.append({"message": message, "fired": False, "at": str(fire_at)})
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    time_str = f"{h}h {m}m {s}s" if h else f"{m}m {s}s"
    return f"Reminder set for {time_str} from now: '{message}'"


def _remind_at(time_str: str, message: str) -> str:
    """time_str in HH:MM format (24h)."""
    _ensure_scheduler()
    try:
        target = datetime.strptime(time_str, "%H:%M")
        now    = datetime.now()
        fire   = now.replace(hour=target.hour, minute=target.minute, second=0)
        if fire <= now:
            fire += timedelta(days=1)
        secs = int((fire - now).total_seconds())
        return _remind_in(secs, message)
    except ValueError:
        return f"Invalid time format: '{time_str}'. Use HH:MM (24-hour)."


def _list_reminders() -> str:
    if not _reminders:
        return "No reminders set."
    lines = []
    for r in _reminders[-10:]:
        status = "✅ Fired" if r["fired"] else "⏳ Pending"
        lines.append(f"  [{status}] {r['at']} — {r['message']}")
    return "\n".join(lines)


def _current_time() -> str:
    now = datetime.now()
    return (
        f"Current date/time: {now.strftime('%A, %d %B %Y  %H:%M:%S')}\n"
        f"Week number: {now.isocalendar()[1]}\n"
        f"Day of year : {now.timetuple().tm_yday}"
    )


class SchedulerAgent(BaseAgent):
    name = "SchedulerAgent"
    description = "Set reminders and alarms, check current time, list pending reminders."

    def _register_tools(self):
        r = self.registry

        r.register("remind_in", _remind_in,
            "Set a reminder N seconds from now",
            parameters={
                "seconds": {"type": "integer", "description": "Seconds until reminder fires"},
                "message": {"type": "string",  "description": "Reminder message"},
            }, required=["seconds", "message"])

        r.register("remind_at", _remind_at,
            "Set a reminder at a specific time (HH:MM 24-hour format)",
            parameters={
                "time_str": {"type": "string", "description": "Time in HH:MM format"},
                "message":  {"type": "string", "description": "Reminder message"},
            }, required=["time_str", "message"])

        r.register("list_reminders", _list_reminders,
            "Show all pending and fired reminders")

        r.register("current_time", _current_time,
            "Get the current date and time")
