"""
actions/agent_desktop.py — Vercel Labs agent-desktop Integration for J.A.R.V.I.S. Mark 108 (MARK CVIII — Sovereign Core)
Deterministic computer use via native OS accessibility trees (UI Automation on Windows).
Replaces slow, fragile screenshot/vision coordinate guessing with rock-solid semantic refs.
"""

import os
import sys
import json
import time
import subprocess
import shutil
from pathlib import Path
from typing import Dict, Any, Optional, List, Union

def _get_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent

BASE_DIR = _get_base_dir()


class AgentDesktop:
    """
    Python wrapper for Vercel Labs' agent-desktop CLI.
    Interacts with Windows UI Automation via deterministic @ref IDs.
    """

    def __init__(self):
        self._bin_path = self._locate_binary()
        self._last_snapshot: Optional[Dict[str, Any]] = None

    def _locate_binary(self) -> str:
        """Finds native agent-desktop-win32-x64.exe first (shell=False safe), then agent-desktop."""
        appdata = os.environ.get("APPDATA", "")
        if appdata:
            native_exe = (
                Path(appdata)
                / "npm"
                / "node_modules"
                / "agent-desktop"
                / "bin"
                / "agent-desktop-win32-x64.exe"
            )
            if native_exe.exists():
                return str(native_exe)

        exe_in_path = shutil.which("agent-desktop-win32-x64")
        if exe_in_path:
            return exe_in_path

        path_bin = shutil.which("agent-desktop")
        if path_bin:
            return path_bin

        if appdata:
            npm_bin = Path(appdata) / "npm" / "agent-desktop.cmd"
            if npm_bin.exists():
                return str(npm_bin)

        return "agent-desktop"

    def run_cmd(self, args: List[str], timeout: int = 25) -> Dict[str, Any]:
        """
        Executes an agent-desktop CLI command and returns parsed JSON.
        Uses shell=False whenever native binary (.exe) is resolved.
        """
        use_shell = self._bin_path.lower().endswith((".cmd", ".bat"))
        clean_args = [str(a) for a in args]
        if use_shell:
            # Strip shell metacharacters when invoking via .cmd shim
            clean_args = [a.replace("&", "").replace("|", "").replace(";", "").replace("`", "") for a in clean_args]
        cmd = [self._bin_path] + clean_args
        try:
            res = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
                shell=use_shell,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            stdout = res.stdout.strip()
            if not stdout and res.stderr:
                return {
                    "ok": False,
                    "error": {
                        "code": "CLI_ERROR",
                        "message": res.stderr.strip()
                    }
                }

            # Attempt JSON parse
            try:
                data = json.loads(stdout)
                return data
            except json.JSONDecodeError:
                # Fallback if raw text
                return {
                    "ok": res.returncode == 0,
                    "raw_output": stdout,
                    "stderr": res.stderr.strip()
                }

        except subprocess.TimeoutExpired:
            return {
                "ok": False,
                "error": {
                    "code": "TIMEOUT",
                    "message": f"agent-desktop command timed out after {timeout}s"
                }
            }
        except Exception as e:
            return {
                "ok": False,
                "error": {
                    "code": "EXECUTION_EXCEPTION",
                    "message": str(e)
                }
            }

    # ==========================================
    # System & App Management
    # ==========================================

    def status(self) -> Dict[str, Any]:
        """Checks adapter health and permissions."""
        return self.run_cmd(["status"])

    def list_apps(self, filter_name: Optional[str] = None) -> Dict[str, Any]:
        """Lists running GUI applications."""
        args = ["list-apps"]
        if filter_name:
            args.extend(["--app", filter_name])
        return self.run_cmd(args)

    def list_windows(self, app: Optional[str] = None) -> Dict[str, Any]:
        """Lists visible windows."""
        args = ["list-windows"]
        if app:
            args.extend(["--app", app])
        return self.run_cmd(args)

    def focus_window(self, title_or_app: str) -> Dict[str, Any]:
        """Brings an application window to the foreground."""
        res = self.run_cmd(["focus-window", "--title", title_or_app])
        if not res.get("ok"):
            res = self.run_cmd(["focus-window", "--app", title_or_app])
        return res

    def launch(self, app_name: str, activate: bool = True) -> Dict[str, Any]:
        """Launches a desktop application."""
        args = ["launch", app_name]
        if activate:
            args.append("--activate")
        return self.run_cmd(args, timeout=30)

    def close_app(self, app_name: str, force: bool = False) -> Dict[str, Any]:
        """Closes an application."""
        args = ["close-app", app_name]
        if force:
            args.append("--force")
        return self.run_cmd(args)

    # ==========================================
    # Observation (Accessibility Tree)
    # ==========================================

    def snapshot(
        self,
        app: Optional[str] = None,
        root_ref: Optional[str] = None,
        compact: bool = True,
        interactive_only: bool = True,
        skeleton: bool = False,
        wait_for: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Captures the accessibility tree as structured JSON with @ref IDs.
        """
        args = ["snapshot"]
        if app:
            args.extend(["--app", app])
        if root_ref:
            # Quote ref for PowerShell/Windows safety
            clean_ref = root_ref.strip("'\"")
            args.extend(["--root", clean_ref])
        if compact:
            args.append("--compact")
        if interactive_only:
            args.append("-i")
        if skeleton:
            args.append("--skeleton")
        if wait_for:
            args.extend(["--wait-for", wait_for])

        res = self.run_cmd(args)
        if res.get("ok"):
            self._last_snapshot = res
        return res

    def find(
        self,
        query: str,
        app: Optional[str] = None,
        role: Optional[str] = None,
        exact: bool = False,
    ) -> Dict[str, Any]:
        """
        Finds actionable UI elements by text content, name, or role.
        """
        args = ["find"]
        if app:
            args.extend(["--app", app])
        if role:
            args.extend(["--role", role])
        if exact:
            args.append("--exact")
            if query:
                args.extend(["--name", query])
        else:
            if query:
                args.extend(["--text", query])
        return self.run_cmd(args)

    # ==========================================
    # Deterministic Ref Actions
    # ==========================================

    def click(self, ref: str, headed: bool = False) -> Dict[str, Any]:
        """Clicks an element by its @ref ID."""
        clean_ref = ref.strip("'\"")
        args = ["click", clean_ref]
        if headed:
            args.append("--headed")
        return self.run_cmd(args)

    def double_click(self, ref: str) -> Dict[str, Any]:
        """Double clicks an element by ref (headed)."""
        clean_ref = ref.strip("'\"")
        return self.run_cmd(["double-click", clean_ref, "--headed"])

    def right_click(self, ref: str, headed: bool = False) -> Dict[str, Any]:
        """Right-clicks an element by ref."""
        clean_ref = ref.strip("'\"")
        args = ["right-click", clean_ref]
        if headed:
            args.append("--headed")
        return self.run_cmd(args)

    def type_text(self, ref: str, text: str) -> Dict[str, Any]:
        """Types text into an element by ref."""
        clean_ref = ref.strip("'\"")
        return self.run_cmd(["type", clean_ref, text])

    def set_value(self, ref: str, value: str) -> Dict[str, Any]:
        """Sets element value directly."""
        clean_ref = ref.strip("'\"")
        return self.run_cmd(["set-value", clean_ref, value])

    def clear(self, ref: str) -> Dict[str, Any]:
        """Clears text inside an element."""
        clean_ref = ref.strip("'\"")
        return self.run_cmd(["clear", clean_ref])

    def press(self, key_combo: str) -> Dict[str, Any]:
        """Sends key combinations (e.g. 'ctrl+c', 'return', 'tab', 'escape')."""
        return self.run_cmd(["press", key_combo])

    def scroll(
        self,
        ref: Optional[str] = None,
        direction: str = "down",
        amount: int = 3
    ) -> Dict[str, Any]:
        """Scrolls element or active window."""
        args = ["scroll", "--direction", direction, "--amount", str(amount)]
        if ref:
            args.append(ref.strip("'\""))
        return self.run_cmd(args)

    def wait(self, element_ref: Optional[str] = None, timeout_ms: int = 5000) -> Dict[str, Any]:
        """Waits for element or event."""
        if element_ref:
            args = [
                "wait",
                "--element", element_ref.strip("'\""),
                "--predicate", "actionable",
                "--timeout", str(timeout_ms),
            ]
        else:
            args = ["wait", str(timeout_ms)]
        return self.run_cmd(args, timeout=(timeout_ms // 1000) + 5)


_AGENT_DESKTOP_INSTANCE = AgentDesktop()

def get_agent_desktop() -> AgentDesktop:
    return _AGENT_DESKTOP_INSTANCE


def agent_desktop_control(parameters: Dict[str, Any], player=None) -> str:
    """
    Dispatches agent-desktop actions for J.A.R.V.I.S.
    """
    params = parameters or {}
    action = params.get("action", "").lower().strip()
    app = params.get("app", "")
    target = params.get("target") or params.get("ref") or params.get("name") or params.get("query", "")
    text = params.get("text", "")
    headed = params.get("headed", False)

    ad = get_agent_desktop()

    if player and hasattr(player, "write_log"):
        player.write_log(f"DESKTOP: agent-desktop -> {action} target='{target}' app='{app}'")

    try:
        from core.rust_bridge import (
            batch_parse_pilot_script,
            classify_pilot_command_risk,
            format_ui_controls_compact,
            pilot_arm_panic_brake,
            pilot_check_panic_brake,
            pilot_disarm_panic_brake,
        )

        # Rust Double-Esc / Mouse-Wiggle Panic Brake check before active UI piloting
        if action in ("click", "press_element", "type", "write", "fill", "press", "key", "hotkey", "use_app", "pilot", "open_and_do", "control_app", "pilot_script"):
            tripped, reason = pilot_check_panic_brake()
            if tripped:
                pilot_disarm_panic_brake()
                return f"PILOT ABORTED: Rust emergency panic brake triggered ({reason})."

        # Rust password-box / banking block + risky-click confirmation gate
        if action in ("click", "press_element", "type", "write", "fill"):
            risk_level, risk_reason = classify_pilot_command_risk(
                "type" if action in ("type", "write", "fill") else "click",
                target,
                app,
            )
            if risk_level == "BLOCKED":
                return f"SECURITY BLOCK: {risk_reason}. Refusing to interact with sensitive field."
            if risk_level == "CONFIRM" and not bool(params.get("confirmed", False)):
                return f"CONFIRMATION REQUIRED: {risk_reason}. Re-run with confirmed=true after user approval."

        # 1. Status / Diagnostics
        if action in ("status", "health"):
            res = ad.status()
            if res.get("ok"):
                data = res.get("data", {})
                plat = data.get("platform", "unknown")
                acc = data.get("permissions", {}).get("accessibility", {}).get("state", "unknown")
                return f"agent-desktop online (Platform: {plat}, Accessibility: {acc}, Version: {data.get('version')})."
            return f"agent-desktop status error: {res.get('error', {}).get('message')}"

        # 2. Snapshot
        elif action in ("snapshot", "inspect", "tree"):
            res = ad.snapshot(app=app or None, root_ref=target if target.startswith("@") else None)
            if res.get("ok"):
                raw = json.dumps(res.get("data", {}), indent=2)
                if len(raw) > 2500:
                    raw = raw[:2500] + "\n... [truncated for brevity]"
                return f"Desktop UI Snapshot ({app or 'Active Window'}):\n{raw}"
            err = res.get("error", {})
            return f"Snapshot failed: {err.get('code')} — {err.get('message')}"

        # 3. Find
        elif action in ("find", "search_element"):
            if not target:
                return "Please provide an element name, query, or text to find."
            res = ad.find(target, app=app or None, role=params.get("role"))
            if res.get("ok"):
                data = res.get("data", {})
                elements = data.get("matches", data.get("elements", [])) if isinstance(data, dict) else data
                if not elements:
                    return f"No matching UI elements found for '{target}'."
                lines = [f"Found {len(elements)} element(s) matching '{target}':"]
                for el in elements[:8]:
                    ref_id = el.get("ref_id") or el.get("ref")
                    lines.append(f"• Ref: `{ref_id}` | Role: {el.get('role')} | Name: '{el.get('name')}'")
                return "\n".join(lines)
            err = res.get("error", {})
            return f"Find failed: {err.get('code')} — {err.get('message')}"

        # 4. Click
        elif action in ("click", "press_element"):
            if not target:
                return "Please provide a @ref ID or element name to click."

            # If user passed text instead of @ref, search first
            ref = target
            if not ref.startswith("@"):
                find_res = ad.find(target, app=app or None)
                if find_res.get("ok"):
                    data = find_res.get("data", {})
                    els = data.get("matches", data.get("elements", [])) if isinstance(data, dict) else (data if isinstance(data, list) else [])
                    if els:
                        ref = els[0].get("ref_id") or els[0].get("ref", "")
                    else:
                        return f"Could not find any UI element named '{target}' to click."
                else:
                    return f"Element search error: {find_res.get('error', {}).get('message')}"

            res = ad.click(ref, headed=headed)
            if res.get("ok"):
                return f"Successfully clicked element `{ref}` ({target})."
            err = res.get("error", {})
            return f"Click failed on `{ref}`: {err.get('code')} — {err.get('message')}"

        # 5. Type
        elif action in ("type", "write", "fill"):
            if not target:
                return "Please provide a @ref ID or element name to type into."
            ref = target
            if not ref.startswith("@"):
                find_res = ad.find(target, app=app or None)
                if find_res.get("ok"):
                    data = find_res.get("data", {})
                    els = data.get("matches", data.get("elements", [])) if isinstance(data, dict) else (data if isinstance(data, list) else [])
                    if els:
                        ref = els[0].get("ref_id") or els[0].get("ref", "")
                    else:
                        return f"Could not find UI field '{target}' to type into."
                else:
                    return f"Element search error: {find_res.get('error', {}).get('message')}"

            res = ad.type_text(ref, text)
            if res.get("ok"):
                return f"Typed '{text}' into element `{ref}`."
            err = res.get("error", {})
            return f"Type failed on `{ref}`: {err.get('code')} — {err.get('message')}"

        # 6. Key Combo Press
        elif action in ("press", "key", "hotkey"):
            key_combo = target or params.get("keys") or params.get("key", "return")
            res = ad.press(key_combo)
            if res.get("ok"):
                return f"Pressed key combo: {key_combo}"
            err = res.get("error", {})
            return f"Press failed: {err.get('code')} — {err.get('message')}"

        # 7. Focus Window
        elif action in ("focus_window", "focus"):
            win_target = target or app
            if not win_target:
                return "Please provide a window title or app name to focus."
            res = ad.focus_window(win_target)
            if res.get("ok"):
                return f"Focused window for '{win_target}'."
            err = res.get("error", {})
            return f"Focus failed: {err.get('code')} — {err.get('message')}"

        # 8. Launch App (uses universal open_app map first, then UIA launch fallback)
        elif action in ("launch", "open_app"):
            app_to_launch = target or app
            if not app_to_launch:
                return "Please provide an application name to launch."
            try:
                from actions.open_app import open_app
                launch_res = open_app({"app_name": app_to_launch}, player=player)
                if "Launched " in launch_res:
                    return launch_res
            except Exception:
                pass
            res = ad.launch(app_to_launch)
            if res.get("ok"):
                return f"Launched application '{app_to_launch}'."
            err = res.get("error", {})
            return f"Launch failed: {err.get('code')} — {err.get('message')}"

        # 8b. Universal 1-Command App Pilot (Launch/Focus -> Find -> Click -> Type -> Snapshot)
        elif action in ("use_app", "pilot", "open_and_do", "control_app"):
            app_name = app or target
            if not app_name:
                return "Please specify 'app' (application name) to pilot."
            if player and hasattr(player, "set_state"):
                player.set_state("PILOTING")
            if player and hasattr(player, "write_log"):
                player.write_log(f"UIA // PILOTING {app_name.upper()}")

            steps_done = []
            # Step 1: Focus existing window or launch via open_app
            foc = ad.focus_window(app_name)
            if not foc.get("ok"):
                from actions.open_app import open_app
                open_app({"app_name": app_name}, player=player)
                import time
                time.sleep(1.8)
                ad.focus_window(app_name)
                steps_done.append(f"Launched & focused '{app_name}'")
            else:
                steps_done.append(f"Focused '{app_name}'")

            # Step 2: If a target UI element was specified, find & click/type into it
            ui_target = target if (app and target and target != app) else params.get("element", "")
            if ui_target:
                ref = ui_target
                if not ref.startswith("@"):
                    f_res = ad.find(ui_target, app=app_name)
                    if f_res.get("ok"):
                        data = f_res.get("data", {})
                        els = data.get("matches", data.get("elements", [])) if isinstance(data, dict) else (data if isinstance(data, list) else [])
                        if els:
                            ref = els[0].get("ref_id") or els[0].get("ref", "")
                        else:
                            ref = ""
                if ref and ref.startswith("@"):
                    if text:
                        t_res = ad.type_text(ref, text)
                        if t_res.get("ok"):
                            steps_done.append(f"Typed '{text}' into {ref} ({ui_target})")
                        else:
                            ad.click(ref, headed=headed)
                            steps_done.append(f"Clicked {ref} ({ui_target})")
                    else:
                        c_res = ad.click(ref, headed=headed)
                        if c_res.get("ok"):
                            steps_done.append(f"Clicked {ref} ({ui_target})")
                else:
                    steps_done.append(f"Element '{ui_target}' not directly matched; returning live controls")
            elif text:
                # Type directly or press key combo if no specific element ref was given
                ad.press(text)
                steps_done.append(f"Sent key/input '{text}'")

            # Step 3: Capture concise interactive controls so Gemini can continue seamlessly
            snap = ad.snapshot(app=app_name, compact=True, interactive_only=True)
            snap_preview = ""
            if snap.get("ok"):
                raw = json.dumps(snap.get("data", {}))
                snap_preview = f"\nActive Controls in {app_name}: {raw[:1200]}"
            return " | ".join(steps_done) + snap_preview

        # 9. List Apps / Windows
        elif action in ("list_apps", "apps"):
            res = ad.list_apps()
            if res.get("ok"):
                data = res.get("data", {})
                apps_list = data.get("apps", []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
                if not apps_list:
                    return "No running GUI applications detected."
                formatted = [
                    f"{a.get('name', 'App')} (PID {a.get('pid', '?')})" if isinstance(a, dict) else str(a)
                    for a in apps_list[:15]
                ]
                return "Running GUI applications:\n• " + "\n• ".join(formatted)
            return f"List apps failed: {res.get('error', {}).get('message')}"

        elif action in ("list_windows", "windows"):
            res = ad.list_windows(app=app or None)
            if res.get("ok"):
                data = res.get("data", [])
                wins = data.get("windows", []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
                if not wins:
                    return "No visible windows found."
                lines = ["Visible Windows:"]
                for w in wins[:10]:
                    title = w.get("title") or w.get("name") or "Untitled"
                    app_lbl = w.get("app_name") or w.get("app") or "App"
                    lines.append(f"• [{app_lbl}] {title}")
                return "\n".join(lines)
            return f"List windows failed: {res.get('error', {}).get('message')}"

        # 10. Scroll
        elif action == "scroll":
            direction = params.get("direction", "down")
            amount = int(params.get("amount", 3))
            res = ad.scroll(ref=target if target.startswith("@") else None, direction=direction, amount=amount)
            if res.get("ok"):
                return f"Scrolled {direction} by {amount}."
            return f"Scroll failed: {res.get('error', {}).get('message')}"

        # 11. Rust-Compacted Password-Stripped UI Control List (ideal for small local models & Pilot)
        elif action in ("compact_snapshot", "pilot_controls"):
            res = ad.snapshot(app=app or None, compact=True, interactive_only=True)
            if not res.get("ok"):
                err = res.get("error", {})
                return f"Compact snapshot failed: {err.get('code')} — {err.get('message')}"
            raw_data = res.get("data", {})
            raw_els = raw_data.get("elements", raw_data.get("nodes", [])) if isinstance(raw_data, dict) else (raw_data if isinstance(raw_data, list) else [])
            tuples = [
                (
                    str(e.get("ref_id") or e.get("ref") or ""),
                    str(e.get("role") or "control"),
                    str(e.get("name") or e.get("title") or ""),
                )
                for e in raw_els
                if isinstance(e, dict)
            ]
            compact_txt, hidden_cnt = format_ui_controls_compact(
                tuples, window_title=app or "", max_items=int(params.get("max_items", 40))
            )
            note = f" ({hidden_cnt} sensitive field(s) masked by Rust shield)" if hidden_cnt else ""
            return f"Compact Controls{note}:\n{compact_txt or '(none)'}"

        # 12. Streaming One-Line-Per-Command Rust Pilot Script Runner
        elif action == "pilot_script":
            script = str(params.get("script") or text or "")
            cmds = batch_parse_pilot_script(script)
            if not cmds:
                return "No valid Pilot commands provided."
            pilot_arm_panic_brake()
            executed = []
            try:
                for idx, cmd in enumerate(cmds, 1):
                    tripped, reason = pilot_check_panic_brake()
                    if tripped:
                        executed.append(f"ABORTED at step {idx}: panic brake ({reason})")
                        break
                    op = cmd.get("op", "unknown")
                    tgt = cmd.get("target", "")
                    risk_level, risk_reason = classify_pilot_command_risk(op, tgt, app)
                    if risk_level == "BLOCKED":
                        executed.append(f"BLOCKED step {idx}: {risk_reason}")
                        break
                    if risk_level == "CONFIRM" and not bool(params.get("confirmed", False)):
                        executed.append(f"PAUSED step {idx} for approval: {risk_reason}")
                        break
                    if op == "done":
                        executed.append(f"Step {idx}: Done")
                        break
                    elif op == "ask":
                        executed.append(f"ASK step {idx}: {cmd.get('question', 'Confirm?')}")
                        break
                    elif op == "wait":
                        import time
                        time.sleep(float(cmd.get("seconds", "1.0")))
                        executed.append(f"Step {idx}: waited {cmd.get('seconds')}s")
                    elif op in ("click", "double_click", "right_click"):
                        sub = agent_desktop_control({"action": "click", "target": tgt, "app": app, "confirmed": True}, player=player)
                        executed.append(f"Step {idx}: {sub}")
                    elif op == "type":
                        sub = agent_desktop_control({"action": "type", "target": tgt, "text": cmd.get("text", ""), "app": app, "confirmed": True}, player=player)
                        executed.append(f"Step {idx}: {sub}")
                    elif op == "press":
                        sub = agent_desktop_control({"action": "press", "target": tgt, "app": app}, player=player)
                        executed.append(f"Step {idx}: {sub}")
                    elif op == "scroll":
                        sub = agent_desktop_control({"action": "scroll", "direction": cmd.get("direction", "down"), "amount": int(cmd.get("amount", "3"))}, player=player)
                        executed.append(f"Step {idx}: {sub}")
                    elif op in ("open", "focus"):
                        sub = agent_desktop_control({"action": "launch" if op == "open" else "focus", "target": tgt}, player=player)
                        executed.append(f"Step {idx}: {sub}")
            finally:
                pilot_disarm_panic_brake()
            return "\n".join(executed)

        else:
            return f"Unknown agent-desktop action: '{action}'. Available: status, snapshot, compact_snapshot, find, click, type, press, focus_window, launch, scroll, pilot_script, list_apps, list_windows."

    except Exception as e:
        return f"agent_desktop_control error: {e}"
