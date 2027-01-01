"""Secure file storage with randomised filenames, path-traversal guards, and temp cleanup."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import secrets

from config import get_settings


def _safe_resolve_under(base_dir: Path, filename: str) -> Path:
    """Resolve filename strictly under base_dir, rejecting any traversal attempts."""
    base = base_dir.resolve()
    target = (base / filename).resolve()
    target.relative_to(base)  # raises ValueError if outside base
    return target


def store_private_file(
    original_filename: str,
    data: bytes,
    temporary: bool = True,
) -> tuple[str, Path]:
    """Store uploaded bytes under a randomised filename outside public directories."""
    settings = get_settings()
    settings.ensure_directories()
    target_dir = settings.temp_storage_dir if temporary else (settings.storage_dir / "projects")
    target_dir.mkdir(parents=True, exist_ok=True)

    ext = Path(original_filename).suffix.lower()
    if ext not in (".pdf", ".docx", ".txt"):
        ext = ".bin"

    stored_name = f"{secrets.token_hex(16)}{ext}"
    dest = _safe_resolve_under(target_dir, stored_name)
    dest.write_bytes(data)
    return stored_name, dest


def delete_stored_file(storage_path: str | Path) -> bool:
    """Safely delete a stored file if it resides inside the configured storage directory."""
    settings = get_settings()
    base = settings.storage_dir.resolve()
    try:
        target = Path(storage_path).resolve()
        target.relative_to(base)
        if target.exists() and target.is_file():
            target.unlink()
            return True
    except Exception:
        return False
    return False


def cleanup_expired_temp_files(retention_hours: int | None = None) -> int:
    """Delete temporary files older than TEMP_FILE_RETENTION_HOURS."""
    settings = get_settings()
    hours = retention_hours if retention_hours is not None else settings.temp_file_retention_hours
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    removed = 0

    if not settings.temp_storage_dir.exists():
        return 0

    for item in settings.temp_storage_dir.iterdir():
        if item.name == ".gitkeep" or not item.is_file():
            continue
        mtime = datetime.fromtimestamp(item.stat().st_mtime, tz=timezone.utc)
        if mtime < cutoff:
            try:
                item.unlink()
                removed += 1
            except Exception:
                pass
    return removed
