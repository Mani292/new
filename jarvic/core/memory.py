# ══════════════════════════════════════════════════════════════════════════════
#  JARVIC-X  ·  core/memory.py
#  Session memory (RAM) + Persistent memory (JSON file)
# ══════════════════════════════════════════════════════════════════════════════
from __future__ import annotations
import json
import os
from datetime import datetime
from pathlib import Path

MEMORY_FILE = Path(__file__).parent.parent / "data" / "memory.json"


class Memory:
    """Manages both short-term (session) and long-term (file) memory."""

    def __init__(self):
        self.session_history: list[dict] = []   # OpenAI-format messages
        self.facts: dict = {}                    # persistent key→value facts
        self.notes: list[str] = []              # persistent free-text notes
        self._load()

    # ── Persistent (disk) ─────────────────────────────────────────────────────
    def _load(self):
        MEMORY_FILE.parent.mkdir(parents=True, exist_ok=True)
        if MEMORY_FILE.exists():
            try:
                data = json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
                self.facts = data.get("facts", {})
                self.notes = data.get("notes", [])
            except Exception:
                pass

    def save(self):
        data = {"facts": self.facts, "notes": self.notes}
        MEMORY_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def remember(self, key: str, value: str):
        """Store a named fact permanently."""
        self.facts[key] = value
        self.save()

    def recall(self, key: str) -> str | None:
        return self.facts.get(key)

    def add_note(self, note: str):
        ts = datetime.now().strftime("%Y-%m-%d %H:%M")
        self.notes.append(f"[{ts}] {note}")
        self.save()

    def forget(self, key: str):
        self.facts.pop(key, None)
        self.save()

    # ── Session (RAM) ─────────────────────────────────────────────────────────
    def add_message(self, role: str, content: str):
        self.session_history.append({"role": role, "content": content})

    def get_history(self, limit: int = 20) -> list[dict]:
        """Return last N turns for context injection."""
        return self.session_history[-limit:]

    def clear_session(self):
        self.session_history = []

    # ── Summary for system prompt ─────────────────────────────────────────────
    def context_block(self) -> str:
        lines = []
        if self.facts:
            lines.append("Known facts about the user:")
            for k, v in self.facts.items():
                lines.append(f"  • {k}: {v}")
        if self.notes:
            lines.append("Recent notes:")
            for n in self.notes[-5:]:
                lines.append(f"  • {n}")
        return "\n".join(lines) if lines else ""
