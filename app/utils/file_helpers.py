"""
app/utils/file_helpers.py
──────────────────────────
Utility functions related to file handling.
"""

from __future__ import annotations

import os
from pathlib import Path


def human_readable_size(size_bytes: int) -> str:
    """
    Convert a byte count into a human-readable string.

    Examples
    --------
    >>> human_readable_size(1024)
    '1.00 KB'
    >>> human_readable_size(1048576)
    '1.00 MB'
    """
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0  # type: ignore[assignment]
    return f"{size_bytes:.2f} PB"


def ensure_directory(path: str | Path) -> Path:
    """
    Create *path* (and all parents) if it does not already exist.

    Returns the resolved ``Path`` object.
    """
    resolved = Path(path).resolve()
    resolved.mkdir(parents=True, exist_ok=True)
    return resolved


def is_allowed_extension(filename: str, allowed: set[str]) -> bool:
    """Return ``True`` if *filename*'s extension is in the allowed set."""
    ext = Path(filename).suffix.lower()
    return ext in allowed
