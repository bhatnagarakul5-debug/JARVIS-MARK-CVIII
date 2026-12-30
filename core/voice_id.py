"""
core/voice_id.py — Thin Python facade over JARVIS Rust Speaker Voiceprint Engine (`voice_id_rust`).

All audio DSP, 26-band Log-Mel filterbanks, 36-dim MFCC+prosody embeddings, L2 cosine matching,
and local voiceprint persistence execute in compiled native Rust (`jarvis_rust_core`).
Voice ID stays safely opt-in (disabled until owner enrolls) so it never locks out fresh installs.
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Sequence, Tuple

from core.app_paths import get_base_dir
from core.rust_bridge import (
    enroll_owner_voiceprint,
    extract_voiceprint_pcm16,
    load_owner_voiceprint,
    verify_speaker_pcm16,
)

VOICEPRINT_PATH = get_base_dir() / "config" / "voiceid" / "owner_voiceprint.json"
DEFAULT_THRESHOLD = 0.82


class RustVoiceID:
    def __init__(self, path: Optional[Path] = None, threshold: float = DEFAULT_THRESHOLD):
        self.path = Path(path) if path else VOICEPRINT_PATH
        self.threshold = float(threshold)
        self._owner_embedding: List[float] = load_owner_voiceprint(self.path)

    @property
    def is_enrolled(self) -> bool:
        return len(self._owner_embedding) == 36

    def reload(self) -> bool:
        self._owner_embedding = load_owner_voiceprint(self.path)
        return self.is_enrolled

    def enroll_from_pcm_samples(
        self, pcm_samples: Sequence[bytes], sample_rate: int = 16000
    ) -> Tuple[bool, str]:
        ok, emb, msg = enroll_owner_voiceprint(pcm_samples, sample_rate=sample_rate, save_path=self.path)
        if ok and len(emb) == 36:
            self._owner_embedding = emb
        return ok, msg

    def enroll_from_microphone(
        self, num_clips: int = 3, clip_seconds: float = 2.0, sample_rate: int = 16000
    ) -> Tuple[bool, str]:
        import sounddevice as sd

        clips: List[bytes] = []
        frames = int(sample_rate * clip_seconds)
        for _ in range(max(1, int(num_clips))):
            audio = sd.rec(frames, samplerate=sample_rate, channels=1, dtype="int16")
            sd.wait()
            clips.append(audio.tobytes())
        return self.enroll_from_pcm_samples(clips, sample_rate=sample_rate)

    def verify_pcm16(self, pcm_bytes: bytes, sample_rate: int = 16000) -> Tuple[bool, float]:
        if not self.is_enrolled:
            return (True, 1.0)
        return verify_speaker_pcm16(
            pcm_bytes, self._owner_embedding, sample_rate=sample_rate, threshold=self.threshold
        )

    def forget(self) -> str:
        self._owner_embedding = []
        try:
            if self.path.exists():
                self.path.unlink()
        except Exception:
            pass
        return "Owner voiceprint deleted. Voice ID lock disabled."


_INSTANCE: Optional[RustVoiceID] = None


def get_voice_id() -> RustVoiceID:
    global _INSTANCE
    if _INSTANCE is None:
        _INSTANCE = RustVoiceID()
    return _INSTANCE


__all__ = [
    "RustVoiceID",
    "get_voice_id",
    "extract_voiceprint_pcm16",
    "VOICEPRINT_PATH",
    "DEFAULT_THRESHOLD",
]
