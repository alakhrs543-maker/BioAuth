from __future__ import annotations

import atexit
import ctypes
import json
import os
import signal
import subprocess
import sys
import time
from collections import deque
from typing import Any, Dict

from app_settings import load_settings
from control import clear_stop, read_session_state, request_stop, should_stop, write_session_state
from model import SecurityError, load_model, load_user_model, predict_live_session, predict_live_session_for_user
from paths import data_dir

DATA_DIR = data_dir()
LOG_FILE = os.path.join(DATA_DIR, "monitor_log.json")
CHECK_INTERVAL = 12
WARNING_LIMIT = 3
RISK_WINDOW = 5
MIN_SAMPLES_FOR_ACTION = 4
MIN_SESSION_SECONDS_BEFORE_LOCK = 45
CONTROL_NAME = "monitor"
EXPECTED_USER = sys.argv[1].strip() if len(sys.argv) > 1 else None
os.makedirs(DATA_DIR, exist_ok=True)
_running = True


def _slugify(value: str) -> str:
    text = "".join(ch.lower() if ch.isalnum() else "_" for ch in str(value).strip())
    while "__" in text:
        text = text.replace("__", "_")
    return text.strip("_")[:40]


def _safe_json_write(path: str, data: Any) -> None:
    tmp = f"{path}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def _request_shutdown(*_args):
    global _running
    _running = False


signal.signal(signal.SIGINT, _request_shutdown)
signal.signal(signal.SIGTERM, _request_shutdown)
atexit.register(_request_shutdown)


def append_log(entry: Dict[str, Any]) -> None:
    log = []
    if os.path.exists(LOG_FILE):
        try:
            with open(LOG_FILE, "r", encoding="utf-8") as f:
                log = json.load(f)
        except Exception:
            log = []
    log.append(entry)
    _safe_json_write(LOG_FILE, log[-500:])


def _normalize_state_label(label):
    v = str(label).strip().lower()
    if v in ("legit", "legitimate", "accepted"):
        return "legit"
    if v == "suspicious":
        return "suspicious"
    if v == "intruder":
        return "intruder"
    return "legit"


def _write_monitor_state(decision="legit", extra=None):
    state = {
        "mode": "monitored",
        "active": True,
        "source": "monitor",
        "decision": _normalize_state_label(decision),
        "expected_user": _slugify(EXPECTED_USER or "") or None,
    }
    if extra and isinstance(extra, dict):
        state.update(extra)
    write_session_state(state)


def _load_runtime_model():
    if EXPECTED_USER:
        return load_user_model(EXPECTED_USER)
    return load_model()


def _predict_runtime(model):
    if EXPECTED_USER:
        return predict_live_session_for_user(EXPECTED_USER)
    return predict_live_session(model)


def _stop_logger_for_context():
    if EXPECTED_USER:
        request_stop(f"logger_user_{_slugify(EXPECTED_USER)}")
    request_stop("logger_legit")
    request_stop("logger_intruder")


def _lock_workstation() -> bool:
    try:
        if os.name == "nt":
            return bool(ctypes.windll.user32.LockWorkStation())

        if sys.platform == "darwin":
            commands = [
                ["/System/Library/CoreServices/Menu Extras/User.menu/Contents/Resources/CGSession", "-suspend"],
                ["pmset", "displaysleepnow"],
            ]
        else:
            commands = [
                ["loginctl", "lock-session"],
                ["gnome-screensaver-command", "-l"],
                ["xdg-screensaver", "lock"],
                ["dm-tool", "lock"],
            ]

        for cmd in commands:
            try:
                completed = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                if completed.returncode == 0:
                    return True
            except Exception:
                continue
    except Exception:
        pass
    return False


def _lock_app_state(session_id: str, risk: int, avg_risk: float, ml: int) -> None:
    screen_locked = _lock_workstation()
    _write_monitor_state(
        decision="intruder",
        extra={
            "session_id": session_id,
            "forced_stop": True,
            "status": "intruder",
            "avg_risk": round(avg_risk, 2),
            "risk": risk,
            "ml": ml,
            "app_locked": True,
            "screen_locked": screen_locked,
            "started_at": read_session_state(default={}).get("started_at"),
            "started_at_text": read_session_state(default={}).get("started_at_text"),
            "alert_title": "Session locked",
            "alert_message": "We detected unusual behavior and locked this device. Please sign in again after unlocking.",
            "alert_token": f"lock-{session_id}-{int(time.time())}",
        },
    )


def _lock_and_stop_for_intruder(session_id: str, risk: int, avg_risk: float, ml: int, ts: str) -> None:
    _lock_app_state(session_id=session_id, risk=risk, avg_risk=avg_risk, ml=ml)
    _stop_logger_for_context()
    append_log(
        {
            "time": ts,
            "status": "locked",
            "risk": risk,
            "avg_risk": round(avg_risk, 2),
            "ml": ml,
            "expected_user": _slugify(EXPECTED_USER or "") or None,
            "session_id": session_id,
        }
    )


def monitor():
    global _running
    _running = True
    clear_stop(CONTROL_NAME)

    try:
        model = _load_runtime_model()
    except SecurityError as exc:
        print(exc, flush=True)
        return

    if not model:
        print("No model found", flush=True)
        return

    existing = read_session_state(default={})
    session_id = existing.get("session_id")
    _write_monitor_state(
        decision=existing.get("decision", "legit"),
        extra={
            "session_id": session_id,
            "user_id": existing.get("user_id"),
            "session_kind": existing.get("session_kind", "protected"),
            "app_locked": False,
            "started_at": existing.get("started_at"),
            "started_at_text": existing.get("started_at_text"),
        },
    )

    warnings = 0
    risk_buffer = deque(maxlen=RISK_WINDOW)

    try:
        while _running:
            settings = load_settings()
            interval = int(settings.get("monitor_interval_sec", CHECK_INTERVAL) or CHECK_INTERVAL)
            interval = max(5, min(120, interval))
            time.sleep(interval)
            if should_stop(CONTROL_NAME):
                break

            ts = time.strftime("%H:%M:%S")
            try:
                final, raw, risk, ml = _predict_runtime(model)
                decision = _normalize_state_label(final)
                risk_buffer.append(risk)
                avg_risk = sum(risk_buffer) / len(risk_buffer)

                append_log(
                    {
                        "time": ts,
                        "status": final,
                        "risk": risk,
                        "avg_risk": round(avg_risk, 2),
                        "ml": ml,
                        "expected_user": _slugify(EXPECTED_USER or "") or None,
                        "session_id": session_id,
                    }
                )

                extra = {
                    "session_id": session_id,
                    "user_id": existing.get("user_id") or _slugify(EXPECTED_USER or "") or None,
                    "risk": risk,
                    "avg_risk": round(avg_risk, 2),
                    "ml": ml,
                    "status": final,
                    "updated_at_text": ts,
                    "session_kind": existing.get("session_kind", "protected"),
                    "started_at": existing.get("started_at"),
                    "started_at_text": existing.get("started_at_text"),
                }

                if decision == "suspicious":
                    extra.update(
                        {
                            "alert_title": "Unusual behavior",
                            "alert_message": "We noticed unusual behavior in this session. Please keep using the app normally.",
                            "alert_token": f"warn-{session_id}-{ts}",
                        }
                    )
                _write_monitor_state(decision=decision, extra=extra)

                if decision == "intruder":
                    _lock_and_stop_for_intruder(
                        session_id=session_id,
                        risk=risk,
                        avg_risk=avg_risk,
                        ml=ml,
                        ts=ts,
                    )
                    warnings = 0
                    continue

                if len(risk_buffer) < MIN_SAMPLES_FOR_ACTION:
                    continue

                if avg_risk < 40:
                    warnings = 0
                elif avg_risk >= 50:
                    warnings += 1
                    if warnings >= WARNING_LIMIT:
                        started_at = existing.get("started_at")
                        elapsed = 0.0
                        try:
                            if started_at not in (None, ""):
                                elapsed = max(0.0, time.time() - float(started_at))
                        except Exception:
                            elapsed = 0.0
                        if elapsed < MIN_SESSION_SECONDS_BEFORE_LOCK:
                            continue
                        _lock_and_stop_for_intruder(
                            session_id=session_id,
                            risk=risk,
                            avg_risk=avg_risk,
                            ml=ml,
                            ts=ts,
                        )
                        warnings = 0
                else:
                    pass
            except Exception as exc:
                print(f"Monitor error: {exc}", flush=True)
    finally:
        previous = read_session_state(default={})
        write_session_state(
            {
                "mode": "monitored",
                "active": False,
                "source": "monitor",
                "decision": _normalize_state_label(previous.get("decision", "legit")),
                "session_id": session_id,
                "user_id": previous.get("user_id") or _slugify(EXPECTED_USER or "") or None,
                "expected_user": _slugify(EXPECTED_USER or "") or None,
                "session_kind": previous.get("session_kind", "protected"),
                "risk": previous.get("risk"),
                "avg_risk": previous.get("avg_risk"),
                "ml": previous.get("ml"),
                "status": previous.get("status"),
                "forced_stop": previous.get("forced_stop", False),
                "app_locked": previous.get("app_locked", False),
                "screen_locked": previous.get("screen_locked", False),
                "alert_title": previous.get("alert_title"),
                "alert_message": previous.get("alert_message"),
                "alert_token": previous.get("alert_token"),
                "started_at": previous.get("started_at"),
                "started_at_text": previous.get("started_at_text"),
            }
        )
        clear_stop(CONTROL_NAME)


if __name__ == "__main__":
    monitor()
