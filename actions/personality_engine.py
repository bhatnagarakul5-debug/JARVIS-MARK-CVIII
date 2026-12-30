"""
actions/personality_engine.py — Thin shim delegating personality presets & resolution to jarvis_rust_core.
"""

import json
import sys
from pathlib import Path

from core.rust_bridge import (
    format_personality_instruction,
    get_builtin_personality_presets,
    resolve_personality_mode,
)


def get_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


BASE_DIR = get_base_dir()
SETTINGS_PATH = BASE_DIR / "config" / "jarvis_settings.json"
CUSTOM_PERSONAS_PATH = BASE_DIR / "config" / "custom_personas.json"

PERSONALITY_PRESETS = get_builtin_personality_presets()


def get_all_personality_presets() -> dict:
    """Merges built-in presets with dynamically acquired custom personas."""
    presets = dict(PERSONALITY_PRESETS)
    if CUSTOM_PERSONAS_PATH.exists():
        try:
            custom = json.loads(CUSTOM_PERSONAS_PATH.read_text(encoding="utf-8"))
            if isinstance(custom, dict):
                presets.update(custom)
        except Exception:
            pass
    return presets


def get_personality_instruction(mode_key: str = None) -> str:
    """Returns detailed personality instructions to inject into system prompt."""
    try:
        all_presets = get_all_personality_presets()
        if not mode_key and SETTINGS_PATH.exists():
            data = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
            mode_key = data.get("personality", "classic_jarvis").lower().replace(" ", "_")

        preset = all_presets.get(
            mode_key,
            all_presets.get("classic_jarvis", PERSONALITY_PRESETS["classic_jarvis"]),
        )
        return format_personality_instruction(preset["name"], preset["description"])
    except Exception:
        fallback = PERSONALITY_PRESETS["classic_jarvis"]
        return format_personality_instruction("CLASSIC JARVIS", fallback["description"])


def set_personality(parameters: dict, player=None) -> str:
    """Sets or switches JARVIS's active personality mode."""
    raw_mode = parameters.get("mode", "")
    all_presets = get_all_personality_presets()
    custom_keys = [k for k in all_presets if k not in PERSONALITY_PRESETS]
    mode = resolve_personality_mode(raw_mode, custom_keys)
    preset = all_presets.get(mode, PERSONALITY_PRESETS["classic_jarvis"])

    try:
        data = {}
        if SETTINGS_PATH.exists():
            data = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))

        data["personality"] = mode
        data["voice_name"] = "Charon"  # PERMANENT VOICE LOCK
        data["address_style"] = preset["address"]
        SETTINGS_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")

        if player:
            player.write_log(f"SYS: Personality switched to {preset['name']}.")
            player.push_notification(f"Personality: {preset['name']}", "info")

        return f"Personality switched to {preset['name']}. Voice set to {preset['voice']}, address style: {preset['address']}."
    except Exception as e:
        return f"Failed to update personality: {e}"
