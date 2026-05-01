"""Small JSON-backed chat session store for API compatibility."""
import json
import os
import re
from datetime import datetime

from utils.path_tool import get_abs_path


HISTORY_DIR = get_abs_path("storage/history")


def _safe_session_id(session_id: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "_", session_id.strip())
    return cleaned or "default"


def _session_path(session_id: str) -> str:
    os.makedirs(HISTORY_DIR, exist_ok=True)
    return os.path.join(HISTORY_DIR, f"{_safe_session_id(session_id)}.json")


def load_messages(session_id: str) -> list[dict]:
    path = _session_path(session_id)
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as file:
            data = json.load(file)
    except Exception:
        return []
    if not isinstance(data, list):
        return []
    messages = []
    for item in data:
        if not isinstance(item, dict) or item.get("role") not in {"user", "assistant"} or not item.get("content"):
            continue

        message = {"role": item.get("role"), "content": item.get("content")}
        references = item.get("references")
        if isinstance(references, list):
            message["references"] = references
        messages.append(message)
    return messages


def save_messages(session_id: str, messages: list[dict]) -> None:
    path = _session_path(session_id)
    with open(path, "w", encoding="utf-8") as file:
        json.dump(messages, file, ensure_ascii=False, indent=2)


def append_exchange(session_id: str, user_message: str, assistant_message: str, references: list[dict] | None = None) -> None:
    messages = load_messages(session_id)
    messages.append({"role": "user", "content": user_message})
    assistant_entry = {"role": "assistant", "content": assistant_message}
    if references:
        assistant_entry["references"] = references
    messages.append(assistant_entry)
    save_messages(session_id, messages)


def clear_session(session_id: str) -> None:
    save_messages(session_id, [])


def delete_session(session_id: str) -> bool:
    path = _session_path(session_id)
    if not os.path.exists(path):
        return False
    os.remove(path)
    return True


def _session_title(messages: list[dict]) -> str | None:
    for message in messages:
        if message.get("role") != "user":
            continue
        title = " ".join(str(message.get("content", "")).split())
        if not title:
            continue
        return title if len(title) <= 28 else f"{title[:28]}..."
    return None


def list_sessions() -> list[dict]:
    os.makedirs(HISTORY_DIR, exist_ok=True)
    rows = []
    for entry in os.scandir(HISTORY_DIR):
        if not entry.is_file() or not entry.name.endswith(".json"):
            continue
        session_id = entry.name[:-5]
        messages = load_messages(session_id)
        stat = entry.stat()
        rows.append(
            {
                "session_id": session_id,
                "title": _session_title(messages),
                "message_count": len(messages),
                "updated_at": datetime.fromtimestamp(stat.st_mtime).isoformat(),
            }
        )
    rows.sort(key=lambda row: row["updated_at"], reverse=True)
    return rows
