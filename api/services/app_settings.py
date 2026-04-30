"""Frontend settings persistence."""
import json
import os

from utils.path_tool import get_abs_path


DEFAULT_APP_SETTINGS = {
    "api_base_url": "http://127.0.0.1:8000",
    "default_score_threshold": 0.5,
    "show_references": True,
    "show_debug": False,
}

SETTINGS_FILE = get_abs_path("storage/app_settings/settings.json")


def _ensure_settings_file() -> None:
    os.makedirs(os.path.dirname(SETTINGS_FILE), exist_ok=True)
    if not os.path.exists(SETTINGS_FILE):
        with open(SETTINGS_FILE, "w", encoding="utf-8") as file:
            json.dump(DEFAULT_APP_SETTINGS, file, ensure_ascii=False, indent=2)


def read_settings() -> dict:
    _ensure_settings_file()
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as file:
            raw = json.load(file)
    except Exception:
        raw = {}

    settings = DEFAULT_APP_SETTINGS.copy()
    if isinstance(raw, dict):
        settings.update(raw)
    return settings


def save_settings(patch: dict) -> dict:
    settings = read_settings()
    settings.update(patch)
    with open(SETTINGS_FILE, "w", encoding="utf-8") as file:
        json.dump(settings, file, ensure_ascii=False, indent=2)
    return settings
