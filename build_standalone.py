"""
Build and verify the standalone Windows GUI desktop application for
J.A.R.V.I.S. MARK CVIII (Sovereign Core).

Outputs:
  dist/JARVIS_MARK_CVIII/JARVIS_MARK_CVIII.exe
  Desktop + Start Menu .lnk shortcuts with jarvis_icon.ico
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST_APP_DIR = ROOT / "dist" / "JARVIS_MARK_CVIII"
EXE_PATH = DIST_APP_DIR / "JARVIS_MARK_CVIII.exe"
ICON_PATH = ROOT / "jarvis_icon.ico"


def _rmtree_force(path: Path) -> None:
    if not path.exists():
        return

    def _onexc(func, p, _exc):
        try:
            os.chmod(p, stat.S_IWRITE)
            func(p)
        except Exception:
            pass

    shutil.rmtree(path, onexc=_onexc)


def _compute_sha256(path: Path) -> str:
    try:
        import jarvis_rust_core  # type: ignore

        digest = jarvis_rust_core.compute_file_sha256_rust(str(path))
        if digest:
            return digest
    except Exception:
        pass
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _copy_tree_clean(src: Path, dst: Path) -> None:
    if not src.exists():
        return
    _rmtree_force(dst)
    ignored = {"__pycache__", ".pytest_cache"}
    skipped = 0
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d not in ignored]
        rel = Path(root).relative_to(src)
        target_dir = dst / rel
        target_dir.mkdir(parents=True, exist_ok=True)
        for fname in files:
            if fname.endswith((".pyc", ".pyo")) or fname == "smoke_test_result.json":
                continue
            s_file = Path(root) / fname
            d_file = target_dir / fname
            try:
                shutil.copy2(s_file, d_file)
            except OSError as exc:
                skipped += 1
                print(f"[Build] Warning: skipped unavailable/cloud file {s_file.name}: {exc}")
    if skipped:
        print(f"[Build] Skipped {skipped} offline cloud placeholder file(s) from {src.name}/.")


def stage_runtime_assets() -> None:
    print("[Build] Staging writable config, memory, actions, and icons beside .exe...")
    _copy_tree_clean(ROOT / "config", DIST_APP_DIR / "config")
    _copy_tree_clean(ROOT / "memory", DIST_APP_DIR / "memory")
    _copy_tree_clean(ROOT / "actions", DIST_APP_DIR / "actions")

    for asset in ("jarvis_icon.ico", "jarvis_logo_original.png", "face.png"):
        src = ROOT / asset
        if src.is_file():
            shutil.copy2(src, DIST_APP_DIR / asset)

    # Generate sealed frozen baseline so IntegritySeal verifies cleanly on launch
    baseline: dict[str, str] = {}
    if EXE_PATH.is_file():
        baseline[EXE_PATH.name] = _compute_sha256(EXE_PATH)
    remote_bridge = DIST_APP_DIR / "actions" / "remote_bridge.py"
    if remote_bridge.is_file():
        baseline["actions/remote_bridge.py"] = _compute_sha256(remote_bridge)

    frozen_baseline_path = DIST_APP_DIR / "config" / "integrity_baseline_frozen.json"
    frozen_baseline_path.parent.mkdir(parents=True, exist_ok=True)
    frozen_baseline_path.write_text(json.dumps(baseline, indent=4), encoding="utf-8")
    print(f"[Build] Sealed frozen integrity baseline ({len(baseline)} targets).")


def _find_desktop_dir() -> Path:
    candidates = [
        Path.home() / "OneDrive" / "Desktop",
        Path.home() / "Desktop",
    ]
    for c in candidates:
        if c.is_dir():
            return c
    return Path.home() / "Desktop"


def create_shortcuts() -> list[Path]:
    import win32com.client  # type: ignore

    shell = win32com.client.Dispatch("WScript.Shell")
    desktop_dir = Path(shell.SpecialFolders("Desktop"))
    programs_dir = Path(shell.SpecialFolders("Programs"))
    targets = [
        desktop_dir / "J.A.R.V.I.S. Mark CVIII.lnk",
        programs_dir / "J.A.R.V.I.S. Mark CVIII.lnk",
    ]

    app_ico = DIST_APP_DIR / "jarvis_icon.ico"
    icon_target = app_ico if app_ico.is_file() else EXE_PATH

    created: list[Path] = []
    for lnk_path in targets:
        lnk_path.parent.mkdir(parents=True, exist_ok=True)
        sc = shell.CreateShortcut(str(lnk_path))
        sc.TargetPath = str(EXE_PATH)
        sc.WorkingDirectory = str(DIST_APP_DIR)
        sc.IconLocation = f"{icon_target},0"
        sc.Description = "J.A.R.V.I.S. MARK CVIII (Sovereign Core)"
        sc.Save()
        created.append(lnk_path)
        print(f"[Build] Shortcut created: {lnk_path}")
    return created


def run_frozen_smoke_test() -> dict:
    print("[Verify] Running standalone JARVIS_MARK_CVIII.exe --smoke-test ...")
    result_file = DIST_APP_DIR / "memory" / "smoke_test_result.json"
    if result_file.exists():
        result_file.unlink()

    proc = subprocess.run(
        [str(EXE_PATH), "--smoke-test"],
        cwd=str(DIST_APP_DIR),
        capture_output=True,
        text=True,
        timeout=45,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"Standalone --smoke-test exited with code {proc.returncode}.\n"
            f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    # Wait briefly in case file flush finished right at exit
    for _ in range(10):
        if result_file.exists():
            break
        time.sleep(0.1)
    if not result_file.exists():
        raise RuntimeError(f"smoke_test_result.json was not written by {EXE_PATH}")

    data = json.loads(result_file.read_text(encoding="utf-8"))
    print("[Verify] Standalone smoke test result:", json.dumps(data, indent=2))
    assert data.get("frozen") is True, f"Expected frozen=True, got {data.get('frozen')}"
    assert data.get("rust_active") is True, "Rust engine is not active in standalone EXE!"
    assert data.get("integrity_valid") is True, f"IntegritySeal failed: {data}"
    assert data.get("window_icon_loaded") is True, "Window icon failed to load!"
    for k, v in data.get("runtime_checks", {}).items():
        assert str(v).startswith("ok"), f"Runtime subsystem {k} failed inside EXE: {v}"
    return data


def main() -> int:
    parser = argparse.ArgumentParser(description="Build standalone J.A.R.V.I.S. Mark CVIII app.")
    parser.add_argument("--skip-shortcuts", action="store_true", help="Do not create Desktop/Start Menu shortcuts")
    parser.add_argument("--skip-smoke", action="store_true", help="Skip running --smoke-test after build")
    parser.add_argument("--stage-only", action="store_true", help="Skip PyInstaller compile and only stage assets/shortcuts")
    parser.add_argument("--no-clean", action="store_true", help="Reuse cached PyInstaller analysis/build directory")
    args = parser.parse_args()

    if not ICON_PATH.is_file():
        raise FileNotFoundError(f"Missing icon at {ICON_PATH}")

    if not args.stage_only:
        _rmtree_force(DIST_APP_DIR)
        cmd = [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
        ]
        if not args.no_clean:
            cmd.append("--clean")
        cmd.append(str(ROOT / "JARVIS_MARK_CVIII.spec"))
        print("[Build] Running:", " ".join(cmd))
        res = subprocess.run(cmd, cwd=str(ROOT))
        if res.returncode != 0:
            return res.returncode

    stage_runtime_assets()

    if not args.skip_shortcuts:
        create_shortcuts()

    if not args.skip_smoke:
        run_frozen_smoke_test()

    print(f"[Build] SUCCESS -> {EXE_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
