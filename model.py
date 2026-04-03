"""Training, prediction, and user profile data helpers."""

from __future__ import annotations

import io
import json
import os
import pickle
import shutil
import sys
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

from auth import mark_profile_state, slugify_username
from features import extract_keyboard_features, extract_mouse_features
from security import (
    read_decrypted,
    remove_classifier_hash,
    remove_user_classifier_hash,
    save_classifier_hash,
    save_model_hash,
    save_user_classifier_hash,
    verify_classifier_hash,
    verify_model_hash,
    verify_user_classifier_hash,
)

BASE_DIR = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(BASE_DIR, "models")
DATA_DIR = os.path.join(BASE_DIR, "data")
SESSIONS_DIR = os.path.join(DATA_DIR, "sessions")
LIVE_SESSION_DIR = os.path.join(DATA_DIR, "live_session")

try:
    from pyod.models.iforest import IForest
    USING_PYOD = True
except Exception:
    from sklearn.ensemble import IsolationForest as IForest
    USING_PYOD = False

MODEL_FILE = os.path.join(MODELS_DIR, "model.pkl")
CLASSIFIER_FILE = os.path.join(MODELS_DIR, "classifier.pkl")
METADATA_FILE = os.path.join(MODELS_DIR, "metadata.json")

os.makedirs(MODELS_DIR, exist_ok=True)
os.makedirs(SESSIONS_DIR, exist_ok=True)
os.makedirs(LIVE_SESSION_DIR, exist_ok=True)

KB_HEADER = "key,event,timestamp"
MS_HEADER = "x,y,event,timestamp"


class SecurityError(Exception):
    """Raised when saved model integrity validation fails."""


def _is_global_classifier_path(classifier_path: str) -> bool:
    return os.path.normcase(os.path.abspath(classifier_path)) == os.path.normcase(
        os.path.abspath(CLASSIFIER_FILE)
    )


def _save_classifier_sidecar(classifier_path: str) -> None:
    if _is_global_classifier_path(classifier_path):
        save_classifier_hash(classifier_path)
    else:
        save_user_classifier_hash(classifier_path)


def _remove_classifier_sidecar(classifier_path: str) -> None:
    if _is_global_classifier_path(classifier_path):
        remove_classifier_hash()
    else:
        remove_user_classifier_hash(classifier_path)


def _user_model_dir(user_id: str) -> str:
    safe = slugify_username(user_id)
    return os.path.join(MODELS_DIR, f"user_{safe}")


def _user_model_paths(user_id: str) -> Dict[str, str]:
    base = _user_model_dir(user_id)
    return {
        "base": base,
        "model": os.path.join(base, "model.pkl"),
        "classifier": os.path.join(base, "classifier.pkl"),
        "metadata": os.path.join(base, "metadata.json"),
    }


def read_csv_encrypted(filepath: str, header: str) -> pd.DataFrame:
    content = read_decrypted(filepath, header).strip()

    if not content or content == header:
        return pd.DataFrame(columns=header.split(","))

    try:
        return pd.read_csv(io.StringIO(content))
    except:
        return pd.DataFrame(columns=header.split(","))


def list_session_dirs(base_dir: str = SESSIONS_DIR) -> List[str]:
    if not os.path.exists(base_dir):
        print("❌ sessions folder not found")
        return []

    dirs = []
    for root, _subdirs, _files in os.walk(base_dir):
        kb = os.path.join(root, "keyboard_log.csv")
        ms = os.path.join(root, "mouse_log.csv")
        meta = os.path.join(root, "metadata.json")
        if os.path.exists(kb) and os.path.exists(ms) and os.path.exists(meta):
            dirs.append(root)

    dirs.sort(key=os.path.getmtime)
    return dirs


def extract_from_session(session_path: str, tail_rows: int = 400) -> Dict[str, float]:
    kb_path = os.path.join(session_path, "keyboard_log.csv")
    ms_path = os.path.join(session_path, "mouse_log.csv")

    kb = read_csv_encrypted(kb_path, KB_HEADER)
    ms = read_csv_encrypted(ms_path, MS_HEADER)

    if kb.empty and ms.empty:
        raise ValueError("Session is empty.")

    return {
        **extract_keyboard_features(kb, tail_rows),
        **extract_mouse_features(ms, tail_rows),
    }


def _build_matrix(samples: List[Dict[str, float]], feature_names: List[str]) -> np.ndarray:
    return np.array(
        [[s.get(f, 0.0) for f in feature_names] for s in samples],
        dtype=float
    )


def _get_anomaly_scores(model: Any, X: np.ndarray) -> np.ndarray:
    if USING_PYOD:
        return model.decision_function(X)
    return -model.decision_function(X)


def _get_label(session_path: str, session_name: str) -> int:
    meta_path = os.path.join(session_path, "metadata.json")

    if os.path.exists(meta_path):
        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                meta = json.load(f)

            label = str(meta.get("label", "")).strip().lower()
            return 1 if label == "intruder" else 0

        except:
            pass

    if "intruder" in session_name.lower():
        return 1

    return 0


def train_model(
    sessions: Optional[List[str]] = None,
    model_file: str = MODEL_FILE,
    classifier_file: str = CLASSIFIER_FILE,
    metadata_file: str = METADATA_FILE,
) -> tuple[Optional[Any], str]:
    print("\n🔥 START TRAINING...\n")

    sessions = sessions if sessions is not None else list_session_dirs()

    if not sessions:
        print("❌ No sessions found. Collect data first.")
        return None, "fail"

    samples = []
    labels = []
    session_names = []

    for s in sessions:
        name = os.path.basename(s)

        try:
            kb = read_csv_encrypted(os.path.join(s, "keyboard_log.csv"), KB_HEADER)
            ms = read_csv_encrypted(os.path.join(s, "mouse_log.csv"), MS_HEADER)

            kb_rows = len(kb)
            ms_rows = len(ms)
            print(f"[SESSION] {name} | kb_rows={kb_rows} | ms_rows={ms_rows}")

            feats = extract_from_session(s)

            if not feats:
                continue

            samples.append(feats)
            session_names.append(name)
            labels.append(_get_label(s, name))

        except Exception as e:
            print(f"[SKIP] {name}: {e}")

    if len(samples) < 2:
        print("❌ Not enough data for training")
        return None, "fail"

    feature_names = list(samples[0].keys())
    X = _build_matrix(samples, feature_names)
    y = np.array(labels)

    print(f"[INFO] samples={len(X)} legit={sum(y==0)} intruder={sum(y==1)}")

    model = IForest(contamination=0.1, random_state=42)
    model.fit(X)

    scores = _get_anomaly_scores(model, X)
    p10, p90 = np.percentile(scores, [10, 90])

    clf = None
    if len(set(y)) > 1:
        clf = RandomForestClassifier(n_estimators=100, random_state=42)
        clf.fit(X, y)
    else:
        print("⚠️ Only one class detected → skipping classifier")

    model_dir = os.path.dirname(model_file)
    os.makedirs(model_dir, exist_ok=True)

    with open(model_file, "wb") as f:
        pickle.dump(model, f)

    if clf:
        with open(classifier_file, "wb") as f:
            pickle.dump(clf, f)
        _save_classifier_sidecar(classifier_file)
    elif os.path.exists(classifier_file):
        try:
            os.remove(classifier_file)
        except OSError:
            pass
        _remove_classifier_sidecar(classifier_file)

    save_model_hash(model_file)

    metadata = {
        "feature_names": feature_names,
        "p10": float(p10),
        "p90": float(p90),
        "sessions": session_names,
        "labels": labels,
    }

    with open(metadata_file, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)

    print("\n✅ TRAINING DONE\n")
    return model, "ok"


def load_model(model_file: str = MODEL_FILE) -> Optional[Any]:
    if not os.path.exists(model_file):
        return None

    if not verify_model_hash(model_file):
        raise SecurityError("⚠️ Model tampered")

    with open(model_file, "rb") as f:
        return pickle.load(f)


def load_classifier(classifier_file: str = CLASSIFIER_FILE):
    if not os.path.exists(classifier_file):
        return None
    if _is_global_classifier_path(classifier_file):
        if not verify_classifier_hash(classifier_file):
            raise SecurityError("⚠️ Classifier tampered")
    else:
        if not verify_user_classifier_hash(classifier_file):
            raise SecurityError("⚠️ Classifier tampered")
    with open(classifier_file, "rb") as f:
        return pickle.load(f)


def load_metadata(metadata_file: str = METADATA_FILE) -> Optional[Dict[str, Any]]:
    if not os.path.exists(metadata_file):
        return None
    with open(metadata_file, encoding="utf-8") as f:
        return json.load(f)


def compute_risk(raw: float, meta: Dict[str, Any]) -> int:
    p10 = meta.get("p10")
    p90 = meta.get("p90")

    if p10 is None or p90 is None:
        return 0

    if abs(float(p90) - float(p10)) < 1e-9:
        return 50

    return int(np.clip(
        np.interp(raw, [p10, p90], [0, 100]),
        0,
        100
    ))


def predict_from_session(
    model: Any,
    session_path: str,
    metadata_file: str = METADATA_FILE,
    classifier_file: str = CLASSIFIER_FILE,
):
    meta = load_metadata(metadata_file)

    if not meta or "feature_names" not in meta:
        return "unknown", 0.0, 0, 0

    clf = load_classifier(classifier_file)

    feats = extract_from_session(session_path)
    X = np.array([[feats.get(f, 0.0) for f in meta["feature_names"]]], dtype=float)

    raw = float(_get_anomaly_scores(model, X)[0])
    risk = compute_risk(raw, meta)

    ml_pred = int(clf.predict(X)[0]) if clf else 0

    # Be conservative with hard lock decisions: require either
    # classifier alarm plus elevated risk, or very high risk alone.
    if (ml_pred == 1 and risk >= 70) or risk >= 90:
        final = "intruder"
    elif risk >= 55:
        final = "suspicious"
    else:
        final = "legitimate"

    return final, raw, risk, ml_pred


def predict_live_session(model):
    return predict_from_session(model, LIVE_SESSION_DIR)


def _user_session_paths(user_id: str) -> List[str]:
    safe = slugify_username(user_id)
    all_sessions = list_session_dirs()
    result = []
    for session_path in all_sessions:
        name = os.path.basename(session_path)
        if name.startswith(f"{safe}_"):
            result.append(session_path)
    return result


def train_user_model(user_id: str, min_sessions: int = 3) -> Dict[str, Any]:
    safe = slugify_username(user_id)
    paths = _user_model_paths(safe)
    sessions = [
        p
        for p in _user_session_paths(safe)
        if "_enrollment_" in os.path.basename(p) and "\\authorized\\" in p.replace("/", "\\")
    ]
    if len(sessions) < int(min_sessions):
        mark_profile_state(safe, "collecting")
        return {
            "ok": False,
            "message": f"Need at least {min_sessions} enrollment sessions before training.",
            "session_count": len(sessions),
        }

    model, status = train_model(
        sessions=sessions,
        model_file=paths["model"],
        classifier_file=paths["classifier"],
        metadata_file=paths["metadata"],
    )
    if model is None or status != "ok":
        mark_profile_state(safe, "failed")
        return {"ok": False, "message": "Training failed. Please collect more data and try again."}

    mark_profile_state(safe, "ready")
    return {"ok": True, "message": "Training finished. Profile is ready."}


def load_user_model(user_id: str):
    safe = slugify_username(user_id)
    paths = _user_model_paths(safe)
    return load_model(paths["model"])


def predict_live_session_for_user(user_id: str):
    safe = slugify_username(user_id)
    paths = _user_model_paths(safe)
    model = load_user_model(safe)
    if model is None:
        return "unknown", 0.0, 0, 0
    return predict_from_session(model, LIVE_SESSION_DIR, metadata_file=paths["metadata"], classifier_file=paths["classifier"])


def read_session_metadata(path: str) -> Optional[Dict[str, Any]]:
    meta_path = os.path.join(path, "metadata.json")
    if not os.path.exists(meta_path):
        return None
    try:
        with open(meta_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return data
        return None
    except Exception:
        return None


def summarize_user_sessions(user_id: str) -> List[Dict[str, Any]]:
    safe = slugify_username(user_id)
    items: List[Dict[str, Any]] = []
    for path in _user_session_paths(safe):
        meta = read_session_metadata(path) or {}
        items.append(
            {
                "path": path,
                "session_id": meta.get("session_id") or os.path.basename(path),
                "created_at": meta.get("created_at", ""),
                "session_kind": meta.get("session_kind", "unknown"),
                "decision": meta.get("final_decision", meta.get("archive_label", "unknown")),
                "bucket": meta.get("bucket", "authorized"),
                "duration_seconds": int(meta.get("duration_seconds", 0) or 0),
                "keyboard_rows": int(meta.get("keyboard_rows", 0) or 0),
                "mouse_rows": int(meta.get("mouse_rows", 0) or 0),
            }
        )
    items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    return items


def user_profile_status(user_id: str) -> Dict[str, Any]:
    safe = slugify_username(user_id)
    paths = _user_model_paths(safe)
    sessions = [p for p in _user_session_paths(safe) if "_enrollment_" in os.path.basename(p)]
    trained_at = None
    if os.path.exists(paths["metadata"]):
        trained_at = str(int(os.path.getmtime(paths["metadata"])))
    return {
        "ready": os.path.exists(paths["model"]) and os.path.exists(paths["metadata"]),
        "session_count": len(sessions),
        "trained_at": trained_at,
    }


def reset_user_profile(user_id: str, delete_sessions: bool = False) -> Dict[str, Any]:
    safe = slugify_username(user_id)
    paths = _user_model_paths(safe)
    try:
        if os.path.isdir(paths["base"]):
            shutil.rmtree(paths["base"], ignore_errors=True)
        if delete_sessions:
            for path in _user_session_paths(safe):
                shutil.rmtree(path, ignore_errors=True)
        mark_profile_state(safe, "new")
        return {"ok": True, "message": "Profile reset successfully."}
    except Exception as exc:
        return {"ok": False, "message": f"Could not reset profile: {exc}"}


def delete_user_data(user_id: str) -> Dict[str, Any]:
    return reset_user_profile(user_id, delete_sessions=True)


if __name__ == "__main__":
    train_model()