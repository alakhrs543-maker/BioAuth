"""
security.py — Central security module for BioAuth
CSV file encryption + model integrity verification
"""

import hashlib
import hmac
import json
import os
import stat
import subprocess
import sys
import threading
from functools import lru_cache
from cryptography.fernet import Fernet

from paths import models_dir

MODELS_DIR = models_dir()
KEY_FILE = os.path.join(MODELS_DIR, "secret.key")
KEY_FILE_DPAPI = os.path.join(MODELS_DIR, "secret.key.dpapi")
HASH_FILE = os.path.join(MODELS_DIR, "model.hash")
CLASSIFIER_HASH_FILE = os.path.join(MODELS_DIR, "classifier.hash")

_FILE_LOCK = threading.RLock()


def _restrict_secret_key_permissions(path: str) -> None:
    """Restrict secret.key to owner read/write (600 on POSIX; best-effort on Windows)."""
    if not os.path.exists(path):
        return
    try:
        if os.name == "posix":
            os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)
        elif os.name == "nt":
            user = os.environ.get("USERNAME") or os.environ.get("USERDOMAIN", "")
            if user:
                subprocess.run(
                    ["icacls", path, "/inheritance:r", "/grant:r", f"{user}:(R,W)"],
                    capture_output=True,
                    check=False,
                    timeout=30,
                )
    except Exception:
        pass


@lru_cache(maxsize=1)
def get_or_create_key() -> bytes:
    """Loads the key or creates a new one if it does not exist."""
    if os.name == "nt":
        existing = _dpapi_load_key()
        if existing:
            return existing
    else:
        if os.path.exists(KEY_FILE):
            try:
                os.chmod(KEY_FILE, stat.S_IRUSR | stat.S_IWUSR)
            except OSError:
                pass
            with open(KEY_FILE, "rb") as f:
                return f.read()

    key = Fernet.generate_key()
    if os.name == "nt":
        _dpapi_save_key(key)
    else:
        with open(KEY_FILE, "wb") as f:
            f.write(key)
        _restrict_secret_key_permissions(KEY_FILE)
    return key


def _dpapi_save_key(key: bytes) -> None:
    """
    Windows-only: protect the Fernet key with DPAPI, tied to current user.
    Falls back to plaintext file if DPAPI fails (best-effort), but still outside app folder.
    """
    try:
        blob = _dpapi_protect(key)
        if blob:
            with open(KEY_FILE_DPAPI, "wb") as f:
                f.write(blob)
            _restrict_secret_key_permissions(KEY_FILE_DPAPI)
            return
    except Exception:
        pass
    try:
        with open(KEY_FILE, "wb") as f:
            f.write(key)
        _restrict_secret_key_permissions(KEY_FILE)
    except Exception:
        pass


def _dpapi_load_key() -> bytes | None:
    try:
        if os.path.exists(KEY_FILE_DPAPI):
            with open(KEY_FILE_DPAPI, "rb") as f:
                blob = f.read()
            if blob:
                out = _dpapi_unprotect(blob)
                if out:
                    return out
    except Exception:
        return None
    try:
        if os.path.exists(KEY_FILE):
            with open(KEY_FILE, "rb") as f:
                key = f.read()
            return key or None
    except Exception:
        return None
    return None


def _dpapi_protect(data: bytes) -> bytes | None:
    if os.name != "nt":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        class DATA_BLOB(ctypes.Structure):
            _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_byte))]

        crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

        in_blob = DATA_BLOB(len(data), ctypes.cast(ctypes.create_string_buffer(data), ctypes.POINTER(ctypes.c_byte)))
        out_blob = DATA_BLOB()

        if not crypt32.CryptProtectData(ctypes.byref(in_blob), None, None, None, None, 0, ctypes.byref(out_blob)):
            return None
        try:
            ptr = ctypes.cast(out_blob.pbData, ctypes.POINTER(ctypes.c_char))
            return ctypes.string_at(ptr, out_blob.cbData)
        finally:
            kernel32.LocalFree(out_blob.pbData)
    except Exception:
        return None


def _dpapi_unprotect(blob: bytes) -> bytes | None:
    if os.name != "nt":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        class DATA_BLOB(ctypes.Structure):
            _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_byte))]

        crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

        in_blob = DATA_BLOB(len(blob), ctypes.cast(ctypes.create_string_buffer(blob), ctypes.POINTER(ctypes.c_byte)))
        out_blob = DATA_BLOB()
        if not crypt32.CryptUnprotectData(ctypes.byref(in_blob), None, None, None, None, 0, ctypes.byref(out_blob)):
            return None
        try:
            ptr = ctypes.cast(out_blob.pbData, ctypes.POINTER(ctypes.c_char))
            return ctypes.string_at(ptr, out_blob.cbData)
        finally:
            kernel32.LocalFree(out_blob.pbData)
    except Exception:
        return None


def session_state_hmac_key() -> bytes:
    """Derive a dedicated key for HMAC(session_state) from the Fernet secret."""
    master = get_or_create_key()
    return hmac.new(master, b"bioauth.session_state.v1", hashlib.sha256).digest()


def canonical_session_state_json(data: dict) -> str:
    """JSON for signing: sorted keys, no _integrity field."""
    body = {k: v for k, v in data.items() if k != "_integrity"}
    return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sign_session_state_payload(data: dict) -> str:
    payload = canonical_session_state_json(data)
    return hmac.new(session_state_hmac_key(), payload.encode("utf-8"), hashlib.sha256).hexdigest()


def verify_session_state_payload(data: dict) -> bool:
    if not isinstance(data, dict):
        return False
    sig = data.get("_integrity")
    if not sig or not isinstance(sig, str):
        return False
    expected = sign_session_state_payload({k: v for k, v in data.items() if k != "_integrity"})
    return hmac.compare_digest(expected, sig)


@lru_cache(maxsize=1)
def get_cipher() -> Fernet:
    return Fernet(get_or_create_key())


def _rows_to_csv_text(rows: list) -> str:
    return "\n".join(",".join(str(c) for c in row) for row in rows)


def write_encrypted(filepath: str, rows: list, header: str):
    """Writes encrypted CSV rows to the file."""
    with _FILE_LOCK:
        cipher = get_cipher()
        body = _rows_to_csv_text(rows)
        content = header + "\n" + body if body else header + "\n"
        encrypted = cipher.encrypt(content.encode("utf-8"))
        with open(filepath, "wb") as f:
            f.write(encrypted)


def reset_encrypted_file(filepath: str, header: str):
    """Clears the encrypted file and resets it with only the header."""
    write_encrypted(filepath, [], header)


def append_encrypted_row(filepath: str, row: list, header: str):
    """Appends a single row to an encrypted CSV file."""
    append_encrypted_rows(filepath, [row], header)


def append_encrypted_rows(filepath: str, rows: list, header: str):
    """Appends multiple rows at once to reduce disk and CPU overhead."""
    if not rows:
        return

    with _FILE_LOCK:
        existing = read_decrypted(filepath, header)
        existing = existing.rstrip("\n")
        new_body = _rows_to_csv_text(rows)

        if existing and existing != header:
            content = existing + "\n" + new_body
        else:
            content = header + "\n" + new_body

        cipher = get_cipher()
        with open(filepath, "wb") as f:
            f.write(cipher.encrypt(content.encode("utf-8")))


def read_decrypted(filepath: str, header: str) -> str:
    """Reads an encrypted CSV file and returns it as plain text."""
    if not os.path.exists(filepath):
        return header + "\n"

    with _FILE_LOCK:
        with open(filepath, "rb") as f:
            data = f.read()

        if not data:
            return header + "\n"

        cipher = get_cipher()
        try:
            return cipher.decrypt(data).decode("utf-8")
        except Exception:
            # Production behavior: never fall back to plaintext.
            # (Dev override: BIOAUTH_ALLOW_PLAINTEXT=1)
            if os.environ.get("BIOAUTH_ALLOW_PLAINTEXT", "").strip() == "1":
                try:
                    with open(filepath, "r", encoding="utf-8") as f:
                        return f.read()
                except Exception:
                    return header + "\n"
            return header + "\n"


def rotate_encrypted(filepath: str, header: str, max_bytes: int = 5 * 1024 * 1024):
    """Rotates the file if it exceeds the maximum size."""
    if not os.path.exists(filepath):
        return

    if os.path.getsize(filepath) < max_bytes:
        return

    with _FILE_LOCK:
        content = read_decrypted(filepath, header)
        lines = content.splitlines()

        if not lines:
            return

        if len(lines) == 1:
            keep = lines
        else:
            keep = [lines[0]] + lines[len(lines) // 2 :]

        cipher = get_cipher()
        with open(filepath, "wb") as f:
            f.write(cipher.encrypt("\n".join(keep).encode("utf-8")))


def save_model_hash(model_path: str):
    """Calculates SHA256 for the model and saves it."""
    with open(model_path, "rb") as f:
        content = f.read()

    h = hashlib.sha256(content).hexdigest()
    with open(HASH_FILE, "w", encoding="utf-8") as f:
        f.write(h)


def verify_model_hash(model_path: str) -> bool:
    """Verifies that the model has not been modified."""
    if not os.path.exists(model_path):
        return True
    if not os.path.exists(HASH_FILE):
        return False

    with open(model_path, "rb") as f:
        content = f.read()

    current_hash = hashlib.sha256(content).hexdigest()
    with open(HASH_FILE, encoding="utf-8") as f:
        saved_hash = f.read().strip()

    return current_hash == saved_hash


def save_classifier_hash(classifier_path: str) -> None:
    """SHA256 sidecar for classifier.pkl (pickle load only after verify)."""
    with open(classifier_path, "rb") as f:
        content = f.read()
    h = hashlib.sha256(content).hexdigest()
    with open(CLASSIFIER_HASH_FILE, "w", encoding="utf-8") as f:
        f.write(h)


def verify_classifier_hash(classifier_path: str) -> bool:
    if not os.path.exists(classifier_path):
        return True
    if not os.path.exists(CLASSIFIER_HASH_FILE):
        return False
    with open(classifier_path, "rb") as f:
        content = f.read()
    current = hashlib.sha256(content).hexdigest()
    with open(CLASSIFIER_HASH_FILE, encoding="utf-8") as f:
        saved = f.read().strip()
    return current == saved


def remove_classifier_hash() -> None:
    if os.path.exists(CLASSIFIER_HASH_FILE):
        try:
            os.remove(CLASSIFIER_HASH_FILE)
        except OSError:
            pass


def save_user_classifier_hash(classifier_path: str) -> None:
    """Per-user classifier hash next to user model folder."""
    d = os.path.dirname(classifier_path)
    hash_path = os.path.join(d, "classifier.hash")
    with open(classifier_path, "rb") as f:
        content = f.read()
    h = hashlib.sha256(content).hexdigest()
    with open(hash_path, "w", encoding="utf-8") as f:
        f.write(h)


def verify_user_classifier_hash(classifier_path: str) -> bool:
    if not os.path.exists(classifier_path):
        return True
    hash_path = os.path.join(os.path.dirname(classifier_path), "classifier.hash")
    if not os.path.exists(hash_path):
        return False
    with open(classifier_path, "rb") as f:
        content = f.read()
    current = hashlib.sha256(content).hexdigest()
    with open(hash_path, encoding="utf-8") as f:
        saved = f.read().strip()
    return current == saved


def remove_user_classifier_hash(classifier_path: str) -> None:
    hash_path = os.path.join(os.path.dirname(classifier_path), "classifier.hash")
    if os.path.exists(hash_path):
        try:
            os.remove(hash_path)
        except OSError:
            pass