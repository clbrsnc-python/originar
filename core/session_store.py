"""Temporary session-backed persistence for the latest analysis across full-page reloads."""

import pickle
from pathlib import Path
from typing import Any

from config import get_settings


def _latest_file() -> Path:
    settings = get_settings()
    settings.ensure_directories()
    return settings.temp_storage_dir / "latest_analysis.pkl"


def save_latest_analysis(payload: dict[str, Any]) -> None:
    """Persist the latest analysis dict to temporary storage so page reloads keep it."""
    target = _latest_file()
    with target.open("wb") as fh:
        pickle.dump(payload, fh)


def load_latest_analysis() -> dict[str, Any] | None:
    """Load the latest analysis dict from temporary storage if available."""
    target = _latest_file()
    if not target.exists():
        return None
    try:
        with target.open("rb") as fh:
            return pickle.load(fh)
    except Exception:
        return None
