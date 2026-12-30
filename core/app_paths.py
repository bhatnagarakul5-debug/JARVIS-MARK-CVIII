"""
Unified path and executable resolution for both source and frozen (PyInstaller) modes.

Zero heavy imports to preserve JARVIS Mark CVIII minimal boot memory overhead.
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path
from typing import Union


def is_frozen() -> bool:
    """Return True when running inside a PyInstaller / frozen bundle."""
    return bool(getattr(sys, "frozen", False))


def get_app_dir() -> Path:
    """Return the application root directory.

    - Frozen (--onedir): directory containing the executable (writable config/memory live here).
    - Source mode: repository root directory (parent of core/).
    """
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def get_bundle_dir() -> Path:
    """Return the read-only bundle directory (_MEIPASS in PyInstaller, repo root in source)."""
    if is_frozen():
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            return Path(meipass).resolve()
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def get_base_dir() -> Path:
    """Return the active JARVIS base directory for config/, memory/, actions/, etc."""
    app_dir = get_app_dir()
    if is_frozen():
        # Prefer the writable directory beside the .exe when config/ or memory/ lives there.
        if (app_dir / "config").exists() or (app_dir / "memory").exists():
            return app_dir
        bundle_dir = get_bundle_dir()
        if (bundle_dir / "config").exists():
            return bundle_dir
    return app_dir


def get_resource_path(rel_path: Union[str, os.PathLike]) -> Path:
    """Resolve a resource path, checking app_dir first and _MEIPASS second when frozen."""
    rel = Path(rel_path)
    if rel.is_absolute():
        return rel
    app_candidate = get_app_dir() / rel
    if app_candidate.exists() or not is_frozen():
        return app_candidate
    bundle_candidate = get_bundle_dir() / rel
    if bundle_candidate.exists():
        return bundle_candidate
    return app_candidate


def get_python_executable() -> str:
    """Return a real Python interpreter path for subprocess tools (.py scripts, pip).

    When running frozen, sys.executable is the JARVIS .exe itself, so we resolve
    an installed Python interpreter instead of recursively spawning the GUI app.
    """
    if not is_frozen():
        return sys.executable

    app_dir = get_app_dir()
    candidates = [
        app_dir / "venv" / "Scripts" / "python.exe",
        app_dir.parent / "venv" / "Scripts" / "python.exe",
        app_dir.parent.parent / "venv" / "Scripts" / "python.exe",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)

    for cmd in ("python", "python3"):
        found = shutil.which(cmd)
        if found and Path(found).resolve() != Path(sys.executable).resolve():
            return found

    return "python"
