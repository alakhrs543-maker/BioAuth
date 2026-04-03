import json
import os
import sys
import threading
import time

_SESSION_STATE_LOCK = threading.Lock()

BASE_DIR = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
CONTROL_DIR = os.path.join(BASE_DIR, "data", "control")
os.makedirs(CONTROL_DIR, exist_ok=True)

# -------------------------
# Stop control system
# -------------------------


def _control_path(name: str) -> str:
    return os.path.join(CONTROL_DIR, f"{name}.json")


def request_stop(name: str):
    """Create stop flag for a running module (logger/monitor/etc)."""
    with open(_control_path(name), "w", encoding="utf-8") as f:
        json.dump(
            {"stop": True, "ts": time.time()},
            f,
            ensure_ascii=False,
            indent=2,
        )


def clear_stop(name: str):
    """Remove stop flag."""
    path = _control_path(name)
    if os.path.exists(path):
        try:
            os.remove(path)
        except Exception:
            pass


def should_stop(name: str) -> bool:
    """Check if stop was requested."""
    path = _control_path(name)
    if not os.path.exists(path):
        return False

    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return bool(data.get("stop", False))
    except Exception:
        return True


# -------------------------
# Session state system
# (for dashboard ↔ logger ↔ monitor sync)
# -------------------------

SESSION_STATE_FILE = os.path.join(CONTROL_DIR, "session_state.json")


def write_session_state(data: dict):
    """
    Save shared system state with HMAC integrity.
    """
    from security import sign_session_state_payload

    with _SESSION_STATE_LOCK:
        payload = dict(data) if isinstance(data, dict) else {}
        payload.pop("_integrity", None)
        payload["_integrity"] = sign_session_state_payload(payload)
        tmp = f"{SESSION_STATE_FILE}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        os.replace(tmp, SESSION_STATE_FILE)


def read_session_state(default=None):
    """
    Read shared state safely; reject tampered or unsigned payloads.
    """
    from security import verify_session_state_payload

    if default is None:
        default = {}

    with _SESSION_STATE_LOCK:
        if not os.path.exists(SESSION_STATE_FILE):
            return default

        try:
            with open(SESSION_STATE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                return default
            if "_integrity" not in data:
                return data if data else default
            if not verify_session_state_payload(data):
                return default
            out = dict(data)
            out.pop("_integrity", None)
            return out
        except Exception:
            return default


def clear_session_state():
    """
    Reset system state (use on new session start)
    """
    with _SESSION_STATE_LOCK:
        if os.path.exists(SESSION_STATE_FILE):
            try:
                os.remove(SESSION_STATE_FILE)
            except Exception:
                pass
