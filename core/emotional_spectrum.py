"""
core/emotional_spectrum.py — J.A.R.V.I.S. Mark 108 (Sovereign Core) Emotional Spectrum Engine.
State directives, alias resolution, turn evaluation, and prompt construction delegated to `jarvis_rust_core`.
"""

import json
import sys
import time
from pathlib import Path
from threading import Lock
from typing import Optional, Tuple

from core.rust_bridge import (
    build_spectrum_prompt_injection,
    evaluate_emotional_turn,
    get_all_emotional_states,
    resolve_emotional_state,
)


def get_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


BASE_DIR = get_base_dir()
SPECTRUM_STORAGE_PATH = BASE_DIR / "memory" / "emotional_spectrum.json"
_SPECTRUM_LOCK = Lock()

SPECTRUM_STATES = get_all_emotional_states()


class EmotionalSpectrumEngine:
    """Core runtime engine for JARVIS's Emotional Spectrum."""
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init_state()
        return cls._instance

    def _init_state(self):
        self.current_state: str = "TACTICAL"
        self.intensity: float = 0.85
        self.baseline_state: str = "TACTICAL"
        self.history: list[dict] = []
        self.last_shift_time: float = time.time()
        self.sparring_topic: Optional[str] = None
        self._load_persisted_state()

    def _load_persisted_state(self):
        """Loads spectrum state from disk safely."""
        with _SPECTRUM_LOCK:
            if not SPECTRUM_STORAGE_PATH.exists():
                return
            try:
                data = json.loads(SPECTRUM_STORAGE_PATH.read_text(encoding="utf-8"))
                state = data.get("current_state", "TACTICAL").upper()
                if state in SPECTRUM_STATES:
                    self.current_state = state
                self.intensity = float(data.get("intensity", 0.85))
                self.baseline_state = data.get("baseline_state", "TACTICAL")
                self.history = data.get("history", [])[-20:]
            except Exception as e:
                print(f"[EmotionalSpectrum] Warning loading state: {e}")

    def save_state(self):
        """Persists emotional state to memory/emotional_spectrum.json."""
        with _SPECTRUM_LOCK:
            try:
                SPECTRUM_STORAGE_PATH.parent.mkdir(parents=True, exist_ok=True)
                payload = {
                    "current_state": self.current_state,
                    "intensity": round(self.intensity, 2),
                    "baseline_state": self.baseline_state,
                    "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "history": self.history[-20:],
                }
                SPECTRUM_STORAGE_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            except Exception as e:
                print(f"[EmotionalSpectrum] Warning saving state: {e}")

    def get_state_metadata(self, state: Optional[str] = None) -> dict:
        st = (state or self.current_state).upper()
        return SPECTRUM_STATES.get(st, SPECTRUM_STATES["TACTICAL"])

    def set_state(
        self, new_state: str, intensity: float = 0.85, reason: str = "manual", topic: Optional[str] = None
    ) -> Tuple[bool, str]:
        """Explicitly sets emotional spectrum state."""
        resolved = resolve_emotional_state(new_state)
        if not resolved:
            return False, f"Unknown state '{new_state}'. Available: {list(SPECTRUM_STATES.keys())}"

        intensity = max(0.1, min(1.0, float(intensity)))
        prev = self.current_state
        self.current_state = resolved
        self.intensity = intensity
        self.last_shift_time = time.time()
        if topic:
            self.sparring_topic = topic

        entry = {
            "from": prev,
            "to": resolved,
            "intensity": intensity,
            "reason": reason,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        self.history.append(entry)
        self.save_state()
        return True, f"Spectrum shifted to {resolved} ({SPECTRUM_STATES[resolved]['tagline']}) at {int(intensity*100)}% intensity."

    def evaluate_turn(self, user_text: str, jarvis_text: str = "") -> Optional[str]:
        """Evaluates conversational exchange sentiment & keywords via `jarvis_rust_core`."""
        if not user_text:
            return None

        current_hour = time.localtime().tm_hour
        best_state, best_score = evaluate_emotional_turn(user_text, current_hour)

        if best_score >= 2 and best_state != self.current_state:
            if self.current_state == "CHALLENGING" and best_state not in ("EMPATHETIC", "SOLEMN") and self.sparring_topic:
                return None

            intensity = min(1.0, 0.70 + (best_score * 0.10))
            self.set_state(best_state, intensity=intensity, reason=f"dynamic attunement: {best_state.lower()} cues detected")
            return best_state

        return None

    def get_spectrum_prompt_injection(self) -> str:
        """Constructs prompt injection via `jarvis_rust_core`."""
        return build_spectrum_prompt_injection(
            self.current_state, self.intensity, self.sparring_topic
        )


_ENGINE = EmotionalSpectrumEngine()


def get_emotional_spectrum() -> EmotionalSpectrumEngine:
    return _ENGINE


def get_spectrum_prompt_injection() -> str:
    return _ENGINE.get_spectrum_prompt_injection()


def handle_emotional_spectrum_tool(parameters: dict, player=None) -> str:
    """Tool handler for voice commands to query or adjust JARVIS's emotional spectrum."""
    action = parameters.get("action", "set").lower().strip()
    state_param = parameters.get("state", "").upper().strip()
    intensity = float(parameters.get("intensity", 0.85))
    topic = parameters.get("topic")

    engine = get_emotional_spectrum()

    if action == "get":
        meta = engine.get_state_metadata()
        msg = f"Current Emotional Spectrum is {engine.current_state} ({meta['tagline']}) at {int(engine.intensity * 100)}% resonance."
        if player and hasattr(player, "write_log"):
            player.write_log(f"SYS: {msg}")
        return msg

    if action in ("spar", "debate", "challenge"):
        spar_topic = topic or parameters.get("state") or "user proposition"
        engine.set_state("CHALLENGING", intensity=0.95, reason="user requested sparring", topic=spar_topic)
        if player and hasattr(player, "set_emotion"):
            player.set_emotion("CHALLENGING", SPECTRUM_STATES["CHALLENGING"]["aura_color"])
        if player and hasattr(player, "write_log"):
            player.write_log(f"SPECTRUM: Intellectual Sparring engaged on '{spar_topic}'.")
        return f"Intellectual sparring engaged on {spar_topic}. I will critically challenge assumptions and stress-test the logic."

    if action == "reset":
        engine.set_state(engine.baseline_state, intensity=0.85, reason="user reset")
        if player and hasattr(player, "set_emotion"):
            meta = engine.get_state_metadata(engine.baseline_state)
            player.set_emotion(engine.baseline_state, meta["aura_color"])
        return f"Spectrum restored to baseline {engine.baseline_state}."

    if not state_param:
        state_param = "TACTICAL"

    _, desc = engine.set_state(state_param, intensity=intensity, reason="tool command", topic=topic)
    meta = engine.get_state_metadata()
    if player and hasattr(player, "set_emotion"):
        player.set_emotion(engine.current_state, meta["aura_color"])
    if player and hasattr(player, "write_log"):
        player.write_log(f"SPECTRUM: Shifted to {engine.current_state} ({meta['tagline']}).")
        if hasattr(player, "push_notification"):
            player.push_notification(f"Spectrum: {engine.current_state}", "info")

    return desc
