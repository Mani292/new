# ══════════════════════════════════════════════════════════════════════════════
#  JARVIC-X  ·  agents/file_agent.py
#  File system: create, read, write, find, delete, quick notes
# ══════════════════════════════════════════════════════════════════════════════
from __future__ import annotations
import os
import glob
from pathlib import Path
from datetime import datetime
from core.agent import BaseAgent

NOTES_DIR = Path(__file__).parent.parent / "data" / "notes"


def _read_file(path: str) -> str:
    try:
        return Path(path).read_text(encoding="utf-8")
    except Exception as e:
        return f"[error] {e}"


def _write_file(path: str, content: str) -> str:
    try:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return f"Written to {path} ({len(content)} chars)."
    except Exception as e:
        return f"[error] {e}"


def _append_file(path: str, content: str) -> str:
    try:
        with open(path, "a", encoding="utf-8") as f:
            f.write(content + "\n")
        return f"Appended to {path}."
    except Exception as e:
        return f"[error] {e}"


def _delete_file(path: str) -> str:
    try:
        Path(path).unlink()
        return f"Deleted: {path}"
    except Exception as e:
        return f"[error] {e}"


def _find_files(pattern: str, directory: str = ".") -> str:
    try:
        matches = glob.glob(os.path.join(directory, "**", pattern), recursive=True)
        if not matches:
            return f"No files matching '{pattern}' found in {directory}."
        return "\n".join(matches[:30])
    except Exception as e:
        return f"[error] {e}"


def _list_directory(path: str = ".") -> str:
    try:
        entries = list(Path(path).iterdir())
        lines = []
        for e in sorted(entries):
            tag = "[DIR] " if e.is_dir() else "[FILE]"
            size = f" {e.stat().st_size} bytes" if e.is_file() else ""
            lines.append(f"{tag} {e.name}{size}")
        return "\n".join(lines) if lines else "Empty directory."
    except Exception as e:
        return f"[error] {e}"


def _quick_note(title: str, content: str) -> str:
    NOTES_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = NOTES_DIR / f"{ts}_{title.replace(' ','_')}.md"
    filename.write_text(f"# {title}\n\n{content}\n", encoding="utf-8")
    return f"Note saved: {filename}"


class FileAgent(BaseAgent):
    name = "FileAgent"
    description = "Read, write, find, delete files. Save quick notes."

    def _register_tools(self):
        r = self.registry

        r.register("read_file", _read_file, "Read a file's contents",
            parameters={"path": {"type": "string", "description": "Absolute or relative file path"}},
            required=["path"])

        r.register("write_file", _write_file, "Write/overwrite a file with content",
            parameters={
                "path":    {"type": "string", "description": "File path"},
                "content": {"type": "string", "description": "Content to write"},
            }, required=["path", "content"])

        r.register("append_file", _append_file, "Append text to an existing file",
            parameters={
                "path":    {"type": "string", "description": "File path"},
                "content": {"type": "string", "description": "Text to append"},
            }, required=["path", "content"])

        r.register("delete_file", _delete_file, "Delete a file",
            parameters={"path": {"type": "string", "description": "File path to delete"}},
            required=["path"])

        r.register("find_files", _find_files, "Find files by name pattern (glob)",
            parameters={
                "pattern":   {"type": "string", "description": "Glob pattern e.g. *.txt"},
                "directory": {"type": "string", "description": "Root directory to search"},
            }, required=["pattern"])

        r.register("list_directory", _list_directory, "List contents of a directory",
            parameters={"path": {"type": "string", "description": "Directory path"}},
            required=[])

        r.register("quick_note", _quick_note, "Save a quick markdown note to data/notes/",
            parameters={
                "title":   {"type": "string", "description": "Note title"},
                "content": {"type": "string", "description": "Note body"},
            }, required=["title", "content"])
