from __future__ import annotations

import os
import sys
from typing import Optional


APP_NAME = "BioAuth"


def runtime_base_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def _windows_known_folder(env_key: str) -> Optional[str]:
    value = os.environ.get(env_key)
    if value and os.path.isdir(value):
        return value
    return None


def app_data_dir() -> str:
    """
    Per-user writable data directory.
    - Windows: %LOCALAPPDATA%\\BioAuth (preferred), else %APPDATA%\\BioAuth
    - Others: ~/.local/share/BioAuth
    """
    if os.name == "nt":
        base = _windows_known_folder("LOCALAPPDATA") or _windows_known_folder("APPDATA")
        if base:
            d = os.path.join(base, APP_NAME)
            os.makedirs(d, exist_ok=True)
            return d

    home = os.path.expanduser("~")
    d = os.path.join(home, ".local", "share", APP_NAME)
    os.makedirs(d, exist_ok=True)
    return d


def data_dir() -> str:
    d = os.path.join(app_data_dir(), "data")
    os.makedirs(d, exist_ok=True)
    return d


def models_dir() -> str:
    d = os.path.join(app_data_dir(), "models")
    os.makedirs(d, exist_ok=True)
    return d


def sessions_dir() -> str:
    d = os.path.join(data_dir(), "sessions")
    os.makedirs(d, exist_ok=True)
    return d


def live_session_dir() -> str:
    d = os.path.join(data_dir(), "live_session")
    os.makedirs(d, exist_ok=True)
    return d


def control_dir() -> str:
    d = os.path.join(data_dir(), "control")
    os.makedirs(d, exist_ok=True)
    return d


def settings_file() -> str:
    return os.path.join(data_dir(), "settings.json")


def users_file() -> str:
    return os.path.join(data_dir(), "users.json")

