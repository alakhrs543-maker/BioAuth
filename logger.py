from __future__ import annotations

import atexit
import hashlib
import json
import os
import shutil
import signal
import sys
import threading
import time
import uuid
from typing import Optional

from pynput import keyboard, mouse

from control import clear_stop, read_session_state, should_stop, write_session_state
from security import append_encrypted_rows, get_or_create_key, read_decrypted, rotate_encrypted, write_encrypted

MAX_SIZE = 5 * 1024 * 1024
BASE_DIR = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
LIVE_DIR = os.path.join(BASE_DIR, "data", "live_session")
ARCHIVE_DIR = os.path.join(BASE_DIR, "data", "sessions")
AUTHORIZED_ARCHIVE_DIR = os.path.join(ARCHIVE_DIR, "authorized")
UNAUTHORIZED_ARCHIVE_DIR = os.path.join(ARCHIVE_DIR, "unauthorized")

KEYBOARD_FILE = os.path.join(LIVE_DIR, "keyboard_log.csv")
MOUSE_FILE = os.path.join(LIVE_DIR, "mouse_log.csv")

KB_HEADER = "key,event,timestamp"
MS_HEADER = "x,y,event,timestamp"
FLUSH_INTERVAL = 0.5
MAX_BUFFER_ROWS = 120
MONITOR_DECISION_WAIT = 12.0

os.makedirs(LIVE_DIR, exist_ok=True)
os.makedirs(ARCHIVE_DIR, exist_ok=True)
os.makedirs(AUTHORIZED_ARCHIVE_DIR, exist_ok=True)
os.makedirs(UNAUTHORIZED_ARCHIVE_DIR, exist_ok=True)

_buffer_lock = threading.Lock()
_flush_event = threading.Event()
_stop_event = threading.Event()
_keyboard_buffer = []
_mouse_buffer = []
kb_listener = None
ms_listener = None
_archived = False


def _slugify(value: str) -> str:
    text = "".join(ch.lower() if ch.isalnum() else "_" for ch in str(value).strip())
    while "__" in text:
        text = text.replace("__", "_")
    return text.strip("_")[:40] or "user"


def _parse_args():
    arg1 = sys.argv[1].strip() if len(sys.argv) > 1 else "legit"
    arg2 = sys.argv[2].strip().lower() if len(sys.argv) > 2 else None

    if arg1.lower() in {"legit", "intruder"} and arg2 is None:
        return {
            "legacy": True,
            "user_id": None,
            "safe_user": None,
            "session_label": arg1.lower(),
            "session_kind": "legacy",
            "control_name": f"logger_{arg1.lower()}",
        }

    user_id = arg1
    safe_user = _slugify(user_id)
    session_kind = arg2 or "active"
    return {
        "legacy": False,
        "user_id": user_id,
        "safe_user": safe_user,
        "session_label": safe_user,
        "session_kind": session_kind,
        "control_name": f"logger_user_{safe_user}",
    }


ARGS = _parse_args()
SESSION_ID = str(uuid.uuid4())[:8]
SESSION_STARTED_AT = time.time()
SESSION_STARTED_AT_TEXT = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(SESSION_STARTED_AT))
CONTROL_NAME = ARGS["control_name"]


def _normalize_label(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    v = str(value).strip().lower()
    if v in ("legit", "legitimate", "accepted"):
        return "legit"
    if v == "suspicious":
        return "suspicious"
    if v == "intruder":
        return "intruder"
    return None


def _privacy_safe_key(key) -> str:
    raw = str(key)
    secret = get_or_create_key()
    digest = hashlib.sha256(secret + raw.encode("utf-8", errors="ignore")).hexdigest()[:16]
    return f"k_{digest}"


def _count_rows(filepath: str, header: str) -> int:
    try:
        text = read_decrypted(filepath, header).strip()
        if not text or text == header:
            return 0
        return max(0, len(text.splitlines()) - 1)
    except Exception:
        return 0


def _ensure_seed_files() -> None:
    write_encrypted(KEYBOARD_FILE, [], KB_HEADER)
    write_encrypted(MOUSE_FILE, [], MS_HEADER)


def _reset_live_session_buffers() -> None:
    with _buffer_lock:
        _keyboard_buffer.clear()
        _mouse_buffer.clear()


def reset_live_session_files() -> None:
    _reset_live_session_buffers()
    _ensure_seed_files()


def _request_shutdown() -> None:
    _stop_event.set()
    _flush_event.set()
    global kb_listener, ms_listener
    try:
        if kb_listener is not None:
            kb_listener.stop()
    except Exception:
        pass
    try:
        if ms_listener is not None:
            ms_listener.stop()
    except Exception:
        pass


def _signal_handler(*_args):
    _request_shutdown()


signal.signal(signal.SIGINT, _signal_handler)
signal.signal(signal.SIGTERM, _signal_handler)
atexit.register(_request_shutdown)


def _session_mode() -> str:
    state = read_session_state(default={})
    if not isinstance(state, dict):
        return "standalone"
    return str(state.get("mode", "standalone")).strip().lower()


def _determine_archive_decision() -> str:
    mode = _session_mode()
    if mode == "monitored":
        deadline = time.time() + MONITOR_DECISION_WAIT
        last_seen = None
        while time.time() < deadline and not _stop_event.is_set():
            state = read_session_state(default={})
            if state.get("forced_stop") or state.get("app_locked"):
                return "intruder"
            decision = _normalize_label(state.get("decision"))
            if decision in ("legit", "suspicious", "intruder"):
                last_seen = decision
                if decision in ("intruder", "suspicious"):
                    return decision
            time.sleep(0.5)
        if last_seen:
            return last_seen
    return "accepted" if not ARGS["legacy"] else ARGS["session_label"]


def _archive_folder_name(archive_decision: str) -> str:
    if ARGS["legacy"]:
        return f"{archive_decision}_{SESSION_ID}"
    return f"{ARGS['safe_user']}_{ARGS['session_kind']}_{SESSION_ID}"


def _archive_root_for_decision(archive_decision: str) -> str:
    normalized = _normalize_label(archive_decision) or "legit"
    if normalized == "intruder":
        return UNAUTHORIZED_ARCHIVE_DIR
    return AUTHORIZED_ARCHIVE_DIR


def archive_live_session() -> None:
    global _archived
    if _archived:
        return

    archive_decision = _determine_archive_decision()
    session_archive = os.path.join(_archive_root_for_decision(archive_decision), _archive_folder_name(archive_decision))
    os.makedirs(session_archive, exist_ok=True)

    if os.path.exists(KEYBOARD_FILE):
        shutil.copy2(KEYBOARD_FILE, os.path.join(session_archive, "keyboard_log.csv"))
    if os.path.exists(MOUSE_FILE):
        shutil.copy2(MOUSE_FILE, os.path.join(session_archive, "mouse_log.csv"))

    meta = {
        "session_id": SESSION_ID,
        "command_label": ARGS["session_label"],
        "archive_label": archive_decision,
        "final_decision": archive_decision,
        "mode": _session_mode(),
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "started_at": SESSION_STARTED_AT,
        "started_at_text": SESSION_STARTED_AT_TEXT,
        "duration_seconds": max(0, int(time.time() - SESSION_STARTED_AT)),
        "keyboard_rows": _count_rows(KEYBOARD_FILE, KB_HEADER),
        "mouse_rows": _count_rows(MOUSE_FILE, MS_HEADER),
        "keyboard_bytes": os.path.getsize(KEYBOARD_FILE) if os.path.exists(KEYBOARD_FILE) else 0,
        "mouse_bytes": os.path.getsize(MOUSE_FILE) if os.path.exists(MOUSE_FILE) else 0,
    }
    if not ARGS["legacy"]:
        meta.update({
            "user_id": ARGS["safe_user"],
            "session_kind": ARGS["session_kind"],
            "privacy_mode": "hashed_keys",
            "bucket": "unauthorized" if (_normalize_label(archive_decision) == "intruder") else "authorized",
            "started_at": SESSION_STARTED_AT,
            "started_at_text": SESSION_STARTED_AT_TEXT,
        })

    with open(os.path.join(session_archive, "metadata.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    write_session_state(
        {
            "session_id": SESSION_ID,
            "mode": "monitored" if meta["mode"] == "monitored" else "standalone",
            "decision": archive_decision,
            "active": False,
            "archived": True,
            "archive_label": archive_decision,
            "archive_path": session_archive,
            "user_id": ARGS["safe_user"],
            "session_kind": ARGS["session_kind"],
            "started_at": SESSION_STARTED_AT,
            "started_at_text": SESSION_STARTED_AT_TEXT,
        }
    )

    print(f"[Logger] Archived session at {session_archive}", flush=True)
    _archived = True


def _queue_keyboard_row(row):
    with _buffer_lock:
        _keyboard_buffer.append(row)
        should_flush = len(_keyboard_buffer) >= MAX_BUFFER_ROWS
    if should_flush:
        _flush_event.set()


def _queue_mouse_row(row):
    with _buffer_lock:
        _mouse_buffer.append(row)
        should_flush = len(_mouse_buffer) >= MAX_BUFFER_ROWS
    if should_flush:
        _flush_event.set()


def _flush_buffers() -> None:
    with _buffer_lock:
        kb = _keyboard_buffer[:]
        ms = _mouse_buffer[:]
        _keyboard_buffer.clear()
        _mouse_buffer.clear()
    if kb:
        rotate_encrypted(KEYBOARD_FILE, KB_HEADER, MAX_SIZE)
        append_encrypted_rows(KEYBOARD_FILE, kb, KB_HEADER)
    if ms:
        rotate_encrypted(MOUSE_FILE, MS_HEADER, MAX_SIZE)
        append_encrypted_rows(MOUSE_FILE, ms, MS_HEADER)


def _flush_worker() -> None:
    while not _stop_event.is_set():
        if should_stop(CONTROL_NAME):
            print("[Logger] Stop requested", flush=True)
            _request_shutdown()
            break
        _flush_event.wait(timeout=FLUSH_INTERVAL)
        _flush_event.clear()
        _flush_buffers()
    _flush_buffers()


def _stop_watcher() -> None:
    while not _stop_event.is_set():
        if should_stop(CONTROL_NAME):
            _request_shutdown()
            break
        time.sleep(0.5)


def on_press(key):
    _queue_keyboard_row([_privacy_safe_key(key), "press", time.time()])


def on_release(key):
    _queue_keyboard_row([_privacy_safe_key(key), "release", time.time()])
    if key == keyboard.Key.esc:
        _request_shutdown()
        return False


def on_move(x, y):
    _queue_mouse_row([x, y, "move", time.time()])


def on_click(x, y, button, pressed):
    event = "click_press" if pressed else "click_release"
    _queue_mouse_row([x, y, event, time.time()])


def run_logger() -> None:
    clear_stop(CONTROL_NAME)
    write_session_state(
        {
            "session_id": SESSION_ID,
            "mode": "standalone",
            "decision": None,
            "active": True,
            "source": "logger",
            "command_label": ARGS["session_label"],
            "user_id": ARGS["safe_user"],
            "session_kind": ARGS["session_kind"],
        }
    )
    reset_live_session_files()

    watcher = threading.Thread(target=_stop_watcher, daemon=True)
    watcher.start()
    flusher = threading.Thread(target=_flush_worker, daemon=True)
    flusher.start()

    global kb_listener, ms_listener
    kb_listener = keyboard.Listener(on_press=on_press, on_release=on_release)
    ms_listener = mouse.Listener(on_move=on_move, on_click=on_click)
    kb_listener.start()
    ms_listener.start()

    print(f"[Logger] Started for {ARGS['session_label']} ({ARGS['session_kind']})", flush=True)

    try:
        kb_listener.join()
    finally:
        _request_shutdown()
        try:
            ms_listener.stop()
            ms_listener.join(timeout=2.0)
        except Exception:
            pass
        try:
            kb_listener.stop()
            kb_listener.join(timeout=2.0)
        except Exception:
            pass
        flusher.join(timeout=2.0)
        _flush_buffers()
        archive_live_session()
        clear_stop(CONTROL_NAME)
        reset_live_session_files()


if __name__ == "__main__":
    run_logger()
