"""Feature extraction helpers for keyboard and mouse session data."""

from __future__ import annotations

import numpy as np
import pandas as pd


def _empty_stats(prefix: str) -> dict:
    return {
        f"{prefix}_rows": 0.0,
        f"{prefix}_events_per_sec": 0.0,
        f"{prefix}_delta_mean": 0.0,
        f"{prefix}_delta_std": 0.0,
    }


def _series_delta_stats(series: pd.Series) -> tuple[float, float]:
    if series is None or len(series) < 2:
        return 0.0, 0.0
    deltas = series.diff().dropna().astype(float)
    if deltas.empty:
        return 0.0, 0.0
    return float(deltas.mean()), float(deltas.std(ddof=0))


def extract_keyboard_features(kb: pd.DataFrame, tail_rows: int = 400) -> dict:
    if kb is None or kb.empty:
        return _empty_stats("kb")

    kb = kb.tail(tail_rows).copy()
    kb["timestamp"] = pd.to_numeric(kb.get("timestamp"), errors="coerce")
    kb = kb.dropna(subset=["timestamp"])
    if kb.empty:
        return _empty_stats("kb")

    duration = float(kb["timestamp"].max() - kb["timestamp"].min())
    duration = duration if duration > 0 else 1.0
    delta_mean, delta_std = _series_delta_stats(kb["timestamp"])

    press_ratio = 0.0
    if "event" in kb.columns:
        presses = float((kb["event"].astype(str) == "press").sum())
        press_ratio = presses / max(1.0, float(len(kb)))

    return {
        "kb_rows": float(len(kb)),
        "kb_events_per_sec": float(len(kb)) / duration,
        "kb_delta_mean": delta_mean,
        "kb_delta_std": delta_std,
        "kb_press_ratio": press_ratio,
    }


def extract_mouse_features(ms: pd.DataFrame, tail_rows: int = 400) -> dict:
    if ms is None or ms.empty:
        base = _empty_stats("ms")
        base.update({"ms_distance_mean": 0.0, "ms_distance_std": 0.0, "ms_click_ratio": 0.0})
        return base

    ms = ms.tail(tail_rows).copy()
    ms["timestamp"] = pd.to_numeric(ms.get("timestamp"), errors="coerce")
    ms["x"] = pd.to_numeric(ms.get("x"), errors="coerce")
    ms["y"] = pd.to_numeric(ms.get("y"), errors="coerce")
    ms = ms.dropna(subset=["timestamp", "x", "y"])
    if ms.empty:
        base = _empty_stats("ms")
        base.update({"ms_distance_mean": 0.0, "ms_distance_std": 0.0, "ms_click_ratio": 0.0})
        return base

    duration = float(ms["timestamp"].max() - ms["timestamp"].min())
    duration = duration if duration > 0 else 1.0
    delta_mean, delta_std = _series_delta_stats(ms["timestamp"])

    dx = ms["x"].diff().fillna(0.0)
    dy = ms["y"].diff().fillna(0.0)
    step = np.sqrt(dx * dx + dy * dy)
    click_ratio = 0.0
    if "event" in ms.columns:
        events = ms["event"].astype(str)
        clicks = (events.str.contains("click", na=False)).sum()
        click_ratio = float(clicks) / max(1.0, float(len(ms)))

    return {
        "ms_rows": float(len(ms)),
        "ms_events_per_sec": float(len(ms)) / duration,
        "ms_delta_mean": delta_mean,
        "ms_delta_std": delta_std,
        "ms_distance_mean": float(step.mean()),
        "ms_distance_std": float(step.std(ddof=0)),
        "ms_click_ratio": click_ratio,
    }
