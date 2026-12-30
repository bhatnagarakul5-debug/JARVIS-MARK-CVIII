# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller specification for J.A.R.V.I.S. MARK CVIII (Sovereign Core)."""

from pathlib import Path
from PyInstaller.utils.hooks import (
    collect_all,
    collect_data_files,
    collect_dynamic_libs,
    collect_submodules,
)

ROOT = Path(SPECPATH).resolve()

datas = [
    (str(ROOT / "jarvis_icon.ico"), "."),
    (str(ROOT / "jarvis_logo_original.png"), "."),
    (str(ROOT / "face.png"), "."),
    (str(ROOT / "ui_hud_overlay.py"), "."),
]
binaries = []
hiddenimports = [
    "core.app_paths",
    "core.rust_bridge",
    "core.server_security",
    "core.emotional_spectrum",
    "core.humanizer",
    "core.ai_client",
    "core.omniroute_client",
    "core.skills_engine",
    "core.self_evolution",
    "core.sovereign_core",
    "ui",
    "ui_hud_overlay",
    "main",
]

# Local packages (including lazy/dynamically loaded actions & agents)
for local_pkg in ("actions", "core", "agent", "memory", "config"):
    hiddenimports += collect_submodules(local_pkg)

# Native Rust engine + runtime dependencies
for pkg in (
    "jarvis_rust_core",
    "google.genai",
    "sounddevice",
    "_sounddevice_data",
    "pvporcupine",
    "cv2",
    "docx",
    "pptx",
    "reportlab",
    "openpyxl",
    "matplotlib",
    "sympy",
    "pyttsx3",
    "pycaw",
    "comtypes",
    "pywinauto",
    "psutil",
    "PIL",
    "duckduckgo_search",
    "chromadb",
):
    try:
        d, b, h = collect_all(pkg)
        datas += d
        binaries += b
        hiddenimports += h
    except Exception:
        hiddenimports.append(pkg)

for extra in (
    "bs4",
    "google.auth",
    "google.protobuf",
    "markdown_it",
    "mss",
    "numpy",
    "playwright",
    "playwright.sync_api",
    "pyautogui",
    "pygetwindow",
    "pypdf",
    "pyperclip",
    "pythoncom",
    "pywintypes",
    "requests",
    "send2trash",
    "speech_recognition",
    "tkinter",
    "tkinter.simpledialog",
    "win32api",
    "win32com",
    "win32com.client",
    "win32con",
    "win32gui",
    "youtube_transcript_api",
    "sqlite3",
):
    hiddenimports.append(extra)

# Deduplicate while preserving order
hiddenimports = list(dict.fromkeys(hiddenimports))

excludes = [
    "PyQt5",
    "PyQt5.QtCore",
    "PyQt5.QtGui",
    "PyQt5.QtWidgets",
    "PyQt6.QtWebEngineWidgets",
    "PyQt6.QtWebEngineCore",
    "PyQt6.QtWebEngineQuick",
    "PyQt6.QtWebChannel",
    "torch",
    "torchvision",
    "torchaudio",
    "tensorflow",
    "keras",
    "scipy",
    "IPython",
    "jupyter",
    "pytest",
    "_pytest",
    "google.genai.tests",
    "matplotlib.tests",
]

a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="JARVIS_MARK_CVIII",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=[str(ROOT / "jarvis_icon.ico")],
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="JARVIS_MARK_CVIII",
)
