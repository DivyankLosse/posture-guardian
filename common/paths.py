"""Where things live on disk.

Poise and Align are separate applications and keep separate state, so that
uninstalling one cannot take the other's history with it.

    %LOCALAPPDATA%\\Poise\\   widget_position.json, session_stats.json
    %LOCALAPPDATA%\\Align\\   preferences.json, practice_log.jsonl,
                              programme_progress.json

Ownership is STATIC. There is deliberately no set_app_name(): client/main.py
resolves its position file at import time, which happens before any entry
point could set a global, so a dynamic name would send one file to the wrong
directory with no error at all. Each call site names the app it belongs to.

Both apps previously shared %LOCALAPPDATA%\\PostureGuardian.
migrate_legacy_data() copies each app's own files out of it on first run and
never deletes the original -- if a migration goes wrong, that folder is the
only copy left.
"""

import os
import shutil
import sys
from pathlib import Path
from typing import Iterable, Optional

POISE_DIR_NAME = "Poise"
ALIGN_DIR_NAME = "Align"
LEGACY_DIR_NAME = "PostureGuardian"

# Which app owns which file. Used by the migration and by the uninstallers.
POISE_FILES = ("widget_position.json", "session_stats.json", "session_history.jsonl")
ALIGN_FILES = ("preferences.json", "practice_log.jsonl",
               "programme_progress.json", "measurements.jsonl")


def is_frozen() -> bool:
    """True when running from a PyInstaller bundle."""
    return getattr(sys, "frozen", False)


def resource_root() -> Path:
    """Directory containing bundled read-only assets.
    Frozen: PyInstaller's extraction dir (sys._MEIPASS), falling back to
    the executable's own directory for onedir builds.
    From source: the repository root."""
    if is_frozen():
        base = getattr(sys, "_MEIPASS", None)
        if base:
            return Path(base)
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def resource_path(*parts: str) -> Path:
    """Path to a bundled read-only asset, e.g.
    resource_path("models", "pose_landmarker_lite.task")."""
    return resource_root().joinpath(*parts)


def _local_base() -> Path:
    base = os.environ.get("LOCALAPPDATA")
    if not base:
        base = os.path.expanduser("~/.local/share")
    return Path(base)


def _app_dir(name: str) -> Path:
    """Writable per-user directory. NEVER write inside the install
    directory -- under Program Files that fails for non-admin users."""
    path = _local_base() / name
    path.mkdir(parents=True, exist_ok=True)
    return path


def poise_data_dir() -> Path:
    return _app_dir(POISE_DIR_NAME)


def align_data_dir() -> Path:
    return _app_dir(ALIGN_DIR_NAME)


def poise_data_path(filename: str) -> Path:
    return poise_data_dir() / filename


def align_data_path(filename: str) -> Path:
    return align_data_dir() / filename


def legacy_data_dir() -> Path:
    """The old shared directory. Deliberately does NOT create it: an empty
    PostureGuardian folder appearing on a clean machine would look like
    leftover state from an install that never happened."""
    return _local_base() / LEGACY_DIR_NAME


def migrate_legacy_data(app: str, legacy_dir: Optional[Path] = None,
                        destination: Optional[Path] = None) -> list[str]:
    """Copy this app's own files out of the shared directory, once.

    Only files the app owns are copied -- migrating everything would give
    Poise a practice log and Align a window position. An existing file at
    the destination is never overwritten, so a second run is a no-op, and
    the legacy directory is left untouched.

    Returns the names actually copied. Never raises: failing to bring
    across old history must not stop the app starting.
    """
    names: Iterable[str] = POISE_FILES if app == POISE_DIR_NAME else ALIGN_FILES
    source = legacy_dir if legacy_dir is not None else legacy_data_dir()
    target = destination if destination is not None else _app_dir(app)

    migrated: list[str] = []
    try:
        if not source.is_dir():
            return migrated
        for name in names:
            origin = source / name
            landing = target / name
            if origin.is_file() and not landing.exists():
                shutil.copy2(origin, landing)
                migrated.append(name)
    except Exception:
        return migrated
    return migrated


__all__ = [
    "ALIGN_DIR_NAME", "ALIGN_FILES", "LEGACY_DIR_NAME", "POISE_DIR_NAME",
    "POISE_FILES", "align_data_dir", "align_data_path", "is_frozen",
    "legacy_data_dir", "migrate_legacy_data", "poise_data_dir",
    "poise_data_path", "resource_path", "resource_root",
]
