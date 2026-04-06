"""Local account management for the BioAuth desktop beta."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import sys
import re
import secrets
import shutil
import threading
import time
from typing import Any, Dict, List, Optional

from paths import users_file

USERS_FILE = users_file()

MAX_LOGIN_FAILS = 5
LOCKOUT_SECONDS = 300
_AUTH_LOCK = threading.Lock()
_login_failures: Dict[str, Dict[str, Any]] = {}


def _safe_json_load(path: str, default: Any) -> Any:
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def _safe_json_write(path: str, data: Any) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def slugify_username(value: str) -> str:
    text = re.sub(r"[^a-zA-Z0-9_\-.]+", "_", str(value).strip().lower())
    text = re.sub(r"_+", "_", text).strip("_.-")
    return text[:40]


def _load_users() -> Dict[str, Dict[str, Any]]:
    data = _safe_json_load(USERS_FILE, {})
    return data if isinstance(data, dict) else {}


def _save_users(users: Dict[str, Dict[str, Any]]) -> None:
    _safe_json_write(USERS_FILE, users)


def _hash_password(password: str, salt: bytes) -> str:
    derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000)
    return base64.b64encode(derived).decode("ascii")


def _verify_password(user: Dict[str, Any], password: str) -> bool:
    try:
        salt = base64.b64decode(user["password_salt"])
        expected = user["password_hash"]
    except Exception:
        return False
    actual = _hash_password(password, salt)
    return hmac.compare_digest(expected, actual)


def create_user(username: str, password: str, display_name: str = "") -> Dict[str, Any]:
    user_id = slugify_username(username)
    if not user_id:
        return {"ok": False, "message": "Please enter a valid username."}
    pw = password or ""
    if len(pw) < 10:
        return {"ok": False, "message": "Password must be at least 10 characters."}
    if not any(ch.isalpha() for ch in pw) or not any(ch.isdigit() for ch in pw):
        return {"ok": False, "message": "Password must include at least one letter and one number."}

    users = _load_users()
    if user_id in users:
        return {"ok": False, "message": "Username already exists."}

    salt = secrets.token_bytes(16)
    users[user_id] = {
        "user_id": user_id,
        "display_name": (display_name or username).strip()[:60],
        "username": username.strip(),
        "password_salt": base64.b64encode(salt).decode("ascii"),
        "password_hash": _hash_password(password, salt),
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "last_login_at": None,
        "profile_state": "new",
    }
    _save_users(users)
    return {"ok": True, "message": "Account created successfully.", "user": public_user(users[user_id])}



def verify_user(username: str, password: str) -> Dict[str, Any]:
    user_id = slugify_username(username) or "_invalid"
    now = time.time()

    with _AUTH_LOCK:
        entry = _login_failures.get(user_id, {"fails": 0, "locked_until": 0.0})
        locked_until = float(entry.get("locked_until", 0.0))
        if now < locked_until:
            remaining = int(max(0, locked_until - now))
            mins = max(1, remaining // 60)
            return {
                "ok": False,
                "message": f"Too many failed attempts. Try again in about {mins} minute(s).",
            }

    users = _load_users()
    user = users.get(user_id)
    ok = bool(user and _verify_password(user, password))

    if ok:
        with _AUTH_LOCK:
            _login_failures.pop(user_id, None)
        user["last_login_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        users[user_id] = user
        _save_users(users)
        return {"ok": True, "message": "Signed in successfully.", "user": public_user(user)}

    with _AUTH_LOCK:
        rec = _login_failures.get(user_id, {"fails": 0, "locked_until": 0.0})
        rec["fails"] = int(rec.get("fails", 0)) + 1
        if rec["fails"] >= MAX_LOGIN_FAILS:
            rec["locked_until"] = now + LOCKOUT_SECONDS
            rec["fails"] = 0
        _login_failures[user_id] = rec

    return {"ok": False, "message": "Invalid username or password."}



def change_password(user_id: str, current_password: str, new_password: str) -> Dict[str, Any]:
    safe_id = slugify_username(user_id)
    users = _load_users()
    user = users.get(safe_id)
    if not user:
        return {"ok": False, "message": "Account not found."}
    if not _verify_password(user, current_password):
        return {"ok": False, "message": "Current password is incorrect."}
    pw = new_password or ""
    if len(pw) < 10:
        return {"ok": False, "message": "New password must be at least 10 characters."}
    if not any(ch.isalpha() for ch in pw) or not any(ch.isdigit() for ch in pw):
        return {"ok": False, "message": "New password must include at least one letter and one number."}

    salt = secrets.token_bytes(16)
    user["password_salt"] = base64.b64encode(salt).decode("ascii")
    user["password_hash"] = _hash_password(new_password, salt)
    user["password_changed_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    users[safe_id] = user
    _save_users(users)
    return {"ok": True, "message": "Password updated successfully."}



def mark_profile_state(user_id: str, state: str) -> None:
    safe_id = slugify_username(user_id)
    users = _load_users()
    user = users.get(safe_id)
    if not user:
        return
    user["profile_state"] = str(state).strip().lower()[:30]
    users[safe_id] = user
    _save_users(users)



def delete_user_account(user_id: str, password: str) -> Dict[str, Any]:
    safe_id = slugify_username(user_id)
    users = _load_users()
    user = users.get(safe_id)
    if not user:
        return {"ok": False, "message": "Account not found."}
    if not _verify_password(user, password):
        return {"ok": False, "message": "Password is incorrect."}
    users.pop(safe_id, None)
    _save_users(users)
    return {"ok": True, "message": "Account deleted."}



def get_user(user_id: str) -> Optional[Dict[str, Any]]:
    user = _load_users().get(slugify_username(user_id))
    return public_user(user) if user else None



def list_users() -> List[Dict[str, Any]]:
    users = [public_user(u) for u in _load_users().values()]
    users.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    return users



def public_user(user: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not user:
        return None
    return {
        "user_id": user.get("user_id"),
        "display_name": user.get("display_name") or user.get("username") or user.get("user_id"),
        "username": user.get("username") or user.get("user_id"),
        "created_at": user.get("created_at", ""),
        "last_login_at": user.get("last_login_at"),
        "profile_state": user.get("profile_state", "new"),
    }
