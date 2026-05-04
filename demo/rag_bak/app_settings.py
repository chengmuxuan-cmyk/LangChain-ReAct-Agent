"""
Application settings persistence used by the frontend settings page.
"""
import json
import os
from demo.rag_bak import settings


DEFAULT_APP_SETTINGS = {
    "api_base_url": "http://localhost:8000",
    "default_score_threshold": 0.5,
    "show_references": True,
    "show_debug": False,
}


def _ensure_settings_file():
    os.makedirs(settings.APP_SETTINGS_DIR, exist_ok=True)
    if not os.path.exists(settings.APP_SETTINGS_FILE):
        with open(settings.APP_SETTINGS_FILE, "w", encoding="utf-8") as file:
            json.dump(DEFAULT_APP_SETTINGS, file, ensure_ascii=False, indent=2)


def read_settings() -> dict:
    _ensure_settings_file()
    try:
        with open(settings.APP_SETTINGS_FILE, "r", encoding="utf-8") as file:
            raw = json.load(file)
    except Exception:
        raw = {}
    merged = DEFAULT_APP_SETTINGS.copy()
    merged.update(raw if isinstance(raw, dict) else {})
    return merged


def save_settings(patch: dict) -> dict:
    merged = read_settings()
    merged.update(patch)
    with open(settings.APP_SETTINGS_FILE, "w", encoding="utf-8") as file:
        json.dump(merged, file, ensure_ascii=False, indent=2)
    return merged
