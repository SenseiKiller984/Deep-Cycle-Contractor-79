"""Per-OS locations for save data and settings (Windows, Linux, macOS)."""

import json
import os
import sys
from pathlib import Path

_APP_DIR_WINDOWS = "DeepCycleContractor79"
_APP_DIR_UNIX = "deep-cycle-contractor-79"


def data_dir() -> Path:
    override = os.environ.get("DEEPCYCLE_DATA_DIR")
    if override:
        path = Path(override)
    elif sys.platform.startswith("win"):
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        path = Path(base) / _APP_DIR_WINDOWS
    elif sys.platform == "darwin":
        path = Path.home() / "Library" / "Application Support" / _APP_DIR_WINDOWS
    else:
        base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
        path = Path(base) / _APP_DIR_UNIX
    path.mkdir(parents=True, exist_ok=True)
    return path


SLOTS = (1, 2, 3)


def save_path(slot: int = 1) -> Path:
    return data_dir() / f"save{int(slot)}.json"


def legacy_save_path() -> Path:
    """Single save file used before save slots existed."""
    return data_dir() / "save.json"


def migrate_legacy_save() -> None:
    legacy, first = legacy_save_path(), save_path(1)
    if legacy.exists() and not first.exists():
        try:
            os.replace(legacy, first)
        except OSError:
            pass


def delete_save(slot: int) -> None:
    try:
        save_path(slot).unlink()
    except FileNotFoundError:
        pass


def settings_path() -> Path:
    return data_dir() / "settings.json"


def write_json_atomic(path: Path, payload) -> None:
    """Write JSON via a temp file + os.replace so a crash never corrupts the save."""
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=1)
    os.replace(tmp, path)


def read_json(path: Path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


DEFAULT_SETTINGS = {
    "master_volume": 0.7,
    "sfx_volume": 0.8,
    "music_volume": 0.5,
    "fullscreen": False,
    "screen_shake": True,
    "crt_effect": True,
    "last_slot": 1,
}


def load_settings() -> dict:
    data = read_json(settings_path()) or {}
    merged = dict(DEFAULT_SETTINGS)
    for key, value in data.items():
        if key in merged and isinstance(value, type(merged[key])):
            merged[key] = value
    return merged


def save_settings(settings: dict) -> None:
    try:
        write_json_atomic(settings_path(), settings)
    except OSError:
        pass
