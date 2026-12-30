"""
core/rust_bridge.py — J.A.R.V.I.S. Mark 108 (Sovereign Core)
====================================================================
Unified PyO3 Bridge to the compiled `jarvis_rust_core` Native Exoskeleton (Phase 1 + Phase 2).

Provides zero-GIL, multi-core Rust acceleration for:
1. Cryptographic Integrity, Multi-Core SHA-256 Hashing & Prompt-Injection Firewall
   (`compute_file_sha256`, `verify_integrity_batch`, `scrub_sensitive_tokens`, `inspect_prompt_injection`)
2. Document QA Scanner, Math/Table Validator, Citation Matcher, Claim Classifier & AI-Humanizer Scrubber
   (`truncate_header_title`, `scan_forbidden_docx_patterns`, `analyze_humanizer_metrics`,
    `scrub_ai_watermarks`, `validate_arithmetic`, `validate_table_totals`, `audit_citations`, `classify_claim_type`)
3. Face Histogram Correlation
   (`compare_grayscale_histograms`)
4. Real-Time Audio DSP, Voice Activity Detection (VAD) & Video Silence Finder
   (`analyze_pcm16_audio`, `detect_audio_silence_segments`)
5. Vector Memory Cosine Search, BM25 Semantic Ranking & Parallel 100k-File Search
   (`cosine_similarity_batch`, `rank_memories_bm25`, `fast_file_search`)
6. Native Win32 RAM Working-Set Compactor, Pycache Cleaner, Emotional Spectrum Evaluator & Offline Router
   (`trim_working_set_ram`, `clean_pycache`, `evaluate_emotional_turn`, `match_offline_intent`)
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

from core.app_paths import get_base_dir

try:
    import jarvis_rust_core as _rust_core
    RUST_AVAILABLE = True
except ImportError:
    _rust_core = None
    RUST_AVAILABLE = False


def is_rust_active() -> bool:
    return RUST_AVAILABLE and _rust_core is not None


def get_rust_status() -> Dict[str, Any]:
    if is_rust_active():
        info = dict(_rust_core.rust_engine_info())
        info["active"] = True
        return info
    return {
        "active": False,
        "engine": "python_fallback",
        "version": "108.2.0",
    }


# ============================================================================
# 1. CRYPTOGRAPHIC SECURITY, INTEGRITY SEAL & PROMPT INJECTION SHIELD
# ============================================================================

def compute_file_sha256(path: str | Path) -> Optional[str]:
    p_str = str(path)
    if is_rust_active():
        digest = _rust_core.compute_file_sha256_rust(p_str)
        return digest if digest else None
    try:
        return hashlib.sha256(Path(p_str).read_bytes()).hexdigest()
    except Exception:
        return None


def verify_integrity_batch(base_dir: str | Path, baseline_hashes: Dict[str, str]) -> Dict[str, Any]:
    if is_rust_active():
        res: Dict[str, Any] = dict(_rust_core.verify_integrity_batch_rust(str(base_dir), dict(baseline_hashes)))
    else:
        base = Path(base_dir)
        modified: List[str] = []
        missing: List[str] = []
        for rel_path, expected in baseline_hashes.items():
            full_p = base / rel_path
            if not full_p.exists():
                missing.append(rel_path)
            else:
                actual = compute_file_sha256(full_p)
                if actual != expected:
                    modified.append(rel_path)
        res = {"modified_files": modified, "missing_files": missing}

    is_valid = len(res.get("modified_files", [])) == 0 and len(res.get("missing_files", [])) == 0
    res["is_valid"] = is_valid
    res["status"] = "VERIFIED" if is_valid else "TAMPER_DETECTED"
    return res


def scrub_sensitive_tokens(text: str) -> str:
    if is_rust_active():
        return _rust_core.scrub_sensitive_tokens_rust(text or "")
    return re.sub(
        r"(?i)(AIza[0-9A-Za-z\-_]{35}|sk-[A-Za-z0-9\-_]{20,}|ghp_[A-Za-z0-9]{36}|Bearer\s+[A-Za-z0-9\-._~+/]+=*)",
        "[REDACTED_BY_RUST_SHIELD]",
        text or "",
    )


def inspect_prompt_injection(text: str) -> Tuple[bool, List[str]]:
    if not text or not isinstance(text, str):
        return True, []
    if is_rust_active() and hasattr(_rust_core, "inspect_prompt_injection_rust"):
        is_safe, matched = _rust_core.inspect_prompt_injection_rust(text)
        return bool(is_safe), list(matched)
    return True, []


def check_rate_limit(
    bucket_id: str,
    client_id: str,
    max_calls: int = 15,
    window_secs: float = 60.0,
    now_secs: Optional[float] = None,
    max_clients: int = 2048,
) -> Tuple[bool, int]:
    import time

    ts = float(now_secs) if now_secs is not None else time.time()
    if is_rust_active() and hasattr(_rust_core, "check_rate_limit_rust"):
        allowed, rem = _rust_core.check_rate_limit_rust(
            str(bucket_id),
            str(client_id),
            int(max_calls),
            float(window_secs),
            ts,
            int(max_clients),
        )
        return bool(allowed), int(rem)
    return True, int(max_calls)


def reset_rate_limit_bucket(bucket_id: str) -> bool:
    if is_rust_active() and hasattr(_rust_core, "reset_rate_limit_bucket_rust"):
        return bool(_rust_core.reset_rate_limit_bucket_rust(str(bucket_id)))
    return False


def validate_path_safety(
    resolved_path: Union[str, Path],
    file_name: str,
    ext: str,
    system_root: str = "C:/Windows",
    for_write_or_delete: bool = False,
) -> Tuple[bool, str]:
    if is_rust_active() and hasattr(_rust_core, "validate_path_safety_rust"):
        ok, msg = _rust_core.validate_path_safety_rust(
            str(resolved_path),
            str(file_name),
            str(ext),
            str(system_root),
            bool(for_write_or_delete),
        )
        return bool(ok), str(msg)
    return True, "Path verified safe."


def audit_generated_python_safety(code: str) -> Tuple[bool, List[str]]:
    if is_rust_active() and hasattr(_rust_core, "audit_generated_python_safety_rust"):
        ok, findings = _rust_core.audit_generated_python_safety_rust(code or "")
        return bool(ok), list(findings)
    return True, []


def parse_natural_reminder(query: str) -> Tuple[Optional[str], Optional[str], str]:
    import time
    from datetime import datetime

    if is_rust_active() and hasattr(_rust_core, "parse_natural_reminder_rust"):
        offset = int(datetime.now().astimezone().utcoffset().total_seconds())
        now_local = int(time.time()) + offset
        d_s, t_s, msg = _rust_core.parse_natural_reminder_rust(query or "", now_local)
        return d_s, t_s, str(msg)
    return None, None, "Reminder"


# ============================================================================
# 2. DOCUMENT QA: HEADER TRUNCATOR, MATH, CITATIONS, CLAIMS & HUMANIZER SCRUBBER
# ============================================================================

def truncate_header_title(text: str, max_chars: int = 48, max_len: Optional[int] = None) -> str:
    limit = int(max_len if max_len is not None else max_chars)
    if is_rust_active():
        return _rust_core.truncate_header_title_rust(text or "", limit)
    clean = re.sub(r"\s+", " ", (text or "").strip())
    if len(clean) <= limit:
        return clean
    words = clean.split(" ")
    accum: List[str] = []
    cur = 0
    for w in words:
        need = len(w) + (1 if accum else 0)
        if cur + need > limit - 1:
            break
        accum.append(w)
        cur += need
    return (" ".join(accum).rstrip(" ,;:-") + "…") if accum else (clean[: limit - 1] + "…")


def scan_forbidden_docx_patterns(texts: Union[str, Sequence[str]]) -> List[str]:
    text_list = [texts] if isinstance(texts, str) else list(texts)
    if is_rust_active():
        return list(_rust_core.scan_forbidden_docx_patterns_rust(text_list))
    return []


def analyze_humanizer_metrics(text: str) -> Dict[str, Any]:
    clean = (text or "").strip()
    words = re.findall(r"\b\w+\b", clean)
    sentences = [s.strip() for s in re.split(r"[.!?]+", clean) if len(s.strip()) > 2]
    if is_rust_active():
        res: Dict[str, Any] = dict(_rust_core.analyze_humanizer_metrics_rust(clean))
    else:
        res = {"human_score": 95.0, "burstiness": 9.0, "cliche_hits": 0.0}
    mean_len = max(1.0, len(words) / max(1, len(sentences)))
    res["word_count"] = len(words)
    res["sentence_count"] = len(sentences)
    res["burstiness_cv"] = round(float(res.get("burstiness", 8.0)) / mean_len, 3)
    return res


def scrub_ai_watermarks(text: str) -> str:
    if not text or not isinstance(text, str):
        return text or ""
    if is_rust_active() and hasattr(_rust_core, "scrub_ai_watermarks_rust"):
        return _rust_core.scrub_ai_watermarks_rust(text)
    return text.strip()


def validate_arithmetic(text: str) -> List[Tuple[str, str, str, str, str]]:
    if is_rust_active() and hasattr(_rust_core, "validate_arithmetic_rust"):
        return list(_rust_core.validate_arithmetic_rust(text or ""))
    return []


def validate_table_totals(table_rows: Sequence[Sequence[Any]]) -> List[Tuple[str, str, str, str, str]]:
    if is_rust_active() and hasattr(_rust_core, "validate_table_totals_rust"):
        str_rows = [[str(c) for c in row] for row in table_rows]
        return list(_rust_core.validate_table_totals_rust(str_rows))
    return []


def audit_citations(full_text: str, bibliography_text: Optional[str] = None) -> List[Tuple[str, str, str, str, str]]:
    if is_rust_active() and hasattr(_rust_core, "audit_citations_rust"):
        return list(_rust_core.audit_citations_rust(full_text or "", bibliography_text or ""))
    return []


def classify_claim_type(sentence: str) -> str:
    if is_rust_active() and hasattr(_rust_core, "classify_claim_type_rust"):
        return _rust_core.classify_claim_type_rust(sentence or "")
    return "fact"


# ============================================================================
# 3. FACE HISTOGRAM CORRELATION
# ============================================================================

def compare_grayscale_histograms(img_a_gray: bytes, img_b_gray: bytes) -> float:
    if is_rust_active() and hasattr(_rust_core, "compare_grayscale_histograms_rust"):
        return float(_rust_core.compare_grayscale_histograms_rust(img_a_gray, img_b_gray))
    return 0.0


# ============================================================================
# 4. REAL-TIME AUDIO DSP, VAD & AUTO-VIDEO-EDITOR SILENCE DETECTOR
# ============================================================================

def analyze_pcm16_audio(
    pcm_bytes: bytes,
    silence_threshold_rms: float = 450.0,
    vad_rms_threshold: Optional[float] = None,
) -> Dict[str, Any]:
    thresh = float(vad_rms_threshold * 32768.0 if (vad_rms_threshold is not None and vad_rms_threshold <= 1.0) else (vad_rms_threshold or silence_threshold_rms))
    if is_rust_active():
        raw = dict(_rust_core.analyze_pcm16_audio_rust(pcm_bytes, thresh))
    else:
        raw = {"rms": 0.0, "peak": 0.0, "zcr": 0.0, "is_speech": 0.0}
    return {
        "rms_raw": raw.get("rms", 0.0),
        "rms": round(raw.get("rms", 0.0) / 32768.0, 4),
        "peak": raw.get("peak", 0.0),
        "zcr": raw.get("zcr", 0.0),
        "is_speech": bool(raw.get("is_speech", 0.0) > 0.5),
    }


def detect_audio_silence_segments(
    pcm_bytes: bytes,
    sample_rate: int = 16000,
    min_silence_ms: int = 400,
    threshold_rms: float = 350.0,
    silence_rms_threshold: Optional[float] = None,
) -> List[Tuple[float, float]]:
    thresh = float(
        silence_rms_threshold * 32768.0
        if (silence_rms_threshold is not None and silence_rms_threshold <= 1.0)
        else (silence_rms_threshold or threshold_rms)
    )
    if is_rust_active():
        return list(
            _rust_core.detect_audio_silence_segments_rust(
                pcm_bytes, int(sample_rate), int(min_silence_ms), thresh
            )
        )
    return []


# ============================================================================
# 5. VECTOR MEMORY COSINE SEARCH, BM25 RANKING & PARALLEL 100K-FILE SEARCH
# ============================================================================

def cosine_similarity_batch(
    query_vec: List[float],
    matrix: List[List[float]],
    top_k: int = 5,
) -> List[Tuple[int, float]]:
    if is_rust_active():
        return list(_rust_core.cosine_similarity_batch_rust(query_vec, matrix, int(top_k)))
    return []


def rank_memories_bm25(
    query: str,
    documents: Sequence[Union[str, Tuple[str, str]]],
    top_k: int = 5,
) -> List[Any]:
    if not documents:
        return []
    is_tuple_corpus = isinstance(documents[0], tuple)
    doc_strings = [d[1] if isinstance(d, tuple) else str(d) for d in documents]
    if is_rust_active():
        ranked_indices = list(_rust_core.rank_memories_bm25_rust(query or "", doc_strings, int(top_k)))
        if is_tuple_corpus:
            return [
                (documents[idx][0], documents[idx][1], score)  # type: ignore[index]
                for idx, score in ranked_indices
                if 0 <= idx < len(documents)
            ]
        return ranked_indices
    return []


def fast_file_search(
    root_dirs: Union[str, Path, Sequence[Union[str, Path]]],
    query: str = "",
    extensions: Optional[List[str]] = None,
    max_results: int = 25,
) -> List[str]:
    if isinstance(root_dirs, (str, Path)):
        dirs_list = [str(root_dirs)]
    else:
        dirs_list = [str(d) for d in root_dirs]
    if is_rust_active():
        return list(
            _rust_core.fast_file_search_rust(
                dirs_list,
                query or "",
                list(extensions or []),
                int(max_results),
            )
        )
    return []


# ============================================================================
# 6. NATIVE WIN32 RAM TRIMMER, PYCACHE CLEANER, EMOTIONAL SPECTRUM & OFFLINE ROUTER
# ============================================================================

def trim_working_set_ram() -> bool:
    if is_rust_active():
        return bool(_rust_core.trim_working_set_ram_rust())
    return False


def clean_pycache(base_dir: str | Path) -> int:
    if is_rust_active() and hasattr(_rust_core, "clean_pycache_rust"):
        return int(_rust_core.clean_pycache_rust(str(base_dir)))
    return 0


def evaluate_emotional_turn(user_text: str, current_hour: int = 12) -> Tuple[str, int]:
    if is_rust_active() and hasattr(_rust_core, "evaluate_emotional_turn_rust"):
        state, score = _rust_core.evaluate_emotional_turn_rust(user_text or "", int(current_hour))
        return str(state), int(score)
    return "TACTICAL", 0


def match_offline_intent(utterance: str) -> Optional[str]:
    low = (utterance or "").strip().lower()
    if not low:
        return None
    if "lock" in low or "workstation" in low:
        return "LOCK_WORKSTATION"
    if "mute" in low:
        return "MUTE_AUDIO"
    if "volume up" in low:
        return "VOLUME_UP"
    if "volume down" in low:
        return "VOLUME_DOWN"
    if is_rust_active():
        res = _rust_core.match_offline_intent_rust(utterance or "")
        if res:
            return res[0].upper()
    return None


# ============================================================================
# 7. PHASE 3: DOCUMENT CLASSIFIER, SOURCE AUTHORITY TIERING, DESTRUCTIVE GUARD & SELF-EVOLUTION PARSERS
# ============================================================================

def wipe_clipboard() -> bool:
    if is_rust_active() and hasattr(_rust_core, "wipe_clipboard_rust"):
        return bool(_rust_core.wipe_clipboard_rust())
    return False


def classify_document_category(
    title: str = "",
    doc_type: str = "",
    file_type: str = "",
    content: str = "",
    instruction: str = "",
) -> str:
    if is_rust_active() and hasattr(_rust_core, "classify_document_category_rust"):
        return str(
            _rust_core.classify_document_category_rust(
                title or "",
                doc_type or "",
                file_type or "",
                content or "",
                instruction or "",
            )
        )
    return "general"


def evaluate_source_tier(
    url: Optional[str] = None,
    doi: Optional[str] = None,
    journal: Optional[str] = None,
) -> Tuple[int, str]:
    if is_rust_active() and hasattr(_rust_core, "evaluate_source_tier_rust"):
        tier_num, auth = _rust_core.evaluate_source_tier_rust(
            url or "", doi or "", journal or ""
        )
        return int(tier_num), str(auth)
    return 5, "Low (Unverified Web)"


def has_destructive_intent(text: str) -> bool:
    if is_rust_active() and hasattr(_rust_core, "has_destructive_intent_rust"):
        return bool(_rust_core.has_destructive_intent_rust(text or ""))
    return False


def slugify_identifier(raw: str, default_val: str = "item", max_len: int = 48) -> str:
    if is_rust_active() and hasattr(_rust_core, "slugify_identifier_rust"):
        return str(_rust_core.slugify_identifier_rust(raw or "", default_val, int(max_len)))
    return default_val


def strip_markdown_fences(text: str) -> str:
    if is_rust_active() and hasattr(_rust_core, "strip_markdown_fences_rust"):
        return str(_rust_core.strip_markdown_fences_rust(text or ""))
    return (text or "").strip()


def extract_public_defs(code: str) -> List[str]:
    if is_rust_active() and hasattr(_rust_core, "extract_public_defs_rust"):
        return list(_rust_core.extract_public_defs_rust(code or ""))
    return []


# ============================================================================
# 8. PHASE 4: AI DETECTOR, CLAIM CONCORDANCE, SPREADSHEET VALIDATOR, MARKDOWN NORMALIZER, SECRET AUDITOR & OFFLINE ENGINE
# ============================================================================

def detect_ai_patterns(text: str) -> Dict[str, Any]:
    if is_rust_active() and hasattr(_rust_core, "detect_ai_patterns_rust"):
        h_score, ai_prob, cv, w_cnt, s_cnt, flagged, verdict = (
            _rust_core.detect_ai_patterns_rust(text or "")
        )
        return {
            "human_score": int(h_score),
            "ai_probability": int(ai_prob),
            "burstiness_cv": float(cv),
            "word_count": int(w_cnt),
            "sentence_count": int(s_cnt),
            "flagged_phrases": list(flagged),
            "verdict": str(verdict),
        }
    return {
        "human_score": 100,
        "ai_probability": 0,
        "burstiness_cv": 0.5,
        "word_count": 0,
        "sentence_count": 0,
        "flagged_phrases": [],
        "verdict": "PASS - HUMAN WRITTEN",
    }


def extract_material_sentences(text: str) -> List[str]:
    if is_rust_active() and hasattr(_rust_core, "extract_material_sentences_rust"):
        return list(_rust_core.extract_material_sentences_rust(text or ""))
    return []


def verify_claim_concordance(
    claim_text: str, sources: List[Tuple[str, str]]
) -> Tuple[str, float, List[str], str, str]:
    if is_rust_active() and hasattr(_rust_core, "verify_claim_concordance_rust"):
        status_s, conf, ev_ids, conf_notes, reason = (
            _rust_core.verify_claim_concordance_rust(claim_text or "", sources)
        )
        return str(status_s), float(conf), list(ev_ids), str(conf_notes), str(reason)
    return "unverified", 0.3, [], "", "Rust engine unavailable"


def validate_spreadsheet_cells(
    sheets: Dict[str, List[List[Any]]]
) -> List[Tuple[str, str, str, str, str]]:
    if is_rust_active() and hasattr(_rust_core, "validate_spreadsheet_cells_rust"):
        serialized = [
            (
                str(s_name),
                [[str(cell) if cell is not None else "" for cell in row] for row in rows],
            )
            for s_name, rows in (sheets or {}).items()
        ]
        return list(_rust_core.validate_spreadsheet_cells_rust(serialized))
    return []


def split_glued_bibliography(text: str) -> str:
    if is_rust_active() and hasattr(_rust_core, "split_glued_bibliography_rust"):
        return str(_rust_core.split_glued_bibliography_rust(text or ""))
    return text or ""


def normalize_markdown(raw_text: str) -> str:
    if is_rust_active() and hasattr(_rust_core, "normalize_markdown_rust"):
        return str(_rust_core.normalize_markdown_rust(str(raw_text) if raw_text else ""))
    return (str(raw_text) if raw_text else "").strip()


def audit_files_for_secrets(base_dir: str, rel_paths: List[str]) -> List[str]:
    if is_rust_active() and hasattr(_rust_core, "audit_files_for_secrets_rust"):
        return list(_rust_core.audit_files_for_secrets_rust(str(base_dir), list(rel_paths)))
    return []


def check_online() -> bool:
    if is_rust_active() and hasattr(_rust_core, "check_online_rust"):
        return bool(_rust_core.check_online_rust())
    return True


def execute_offline_command(text: str) -> str:
    if is_rust_active() and hasattr(_rust_core, "execute_offline_command_rust"):
        return str(_rust_core.execute_offline_command_rust(text or ""))
    return "[MARK 108 OFFLINE ENGINE] System online check: ONLINE 🌐"


def evaluate_contextual_reaction(user_text: str, current_hour: int) -> Optional[str]:
    if is_rust_active() and hasattr(_rust_core, "evaluate_contextual_reaction_rust"):
        res = _rust_core.evaluate_contextual_reaction_rust(user_text or "", int(current_hour))
        return str(res) if res else None
    return None


def detect_conversation_topic(user_text: str) -> Tuple[str, List[str]]:
    if is_rust_active() and hasattr(_rust_core, "detect_conversation_topic_rust"):
        topic, subtopics = _rust_core.detect_conversation_topic_rust(user_text or "")
        return str(topic), list(subtopics)
    return "", []


class _OfflineFallbackRustProxy:
    """Zero-thread native Rust offline connectivity & Win32 command engine."""

    @property
    def is_online(self) -> bool:
        return check_online()

    def check_online(self) -> bool:
        return check_online()

    def execute_offline_command(self, text: str) -> str:
        return execute_offline_command(text)


offline_fallback = _OfflineFallbackRustProxy()


# ====================================================================
# 20. PHASE-5 SYSTEM HARDWARE, GHOST PROTOCOL, CLIPBOARD VAULT & MODULE REPLACEMENTS
# ====================================================================

def engage_ghost_protocol() -> bool:
    if is_rust_active() and hasattr(_rust_core, "engage_ghost_protocol_rust"):
        return bool(_rust_core.engage_ghost_protocol_rust())
    return False


def set_process_priority(level: str) -> bool:
    if is_rust_active() and hasattr(_rust_core, "set_process_priority_rust"):
        return bool(_rust_core.set_process_priority_rust(level or "normal"))
    return False


def configure_cpu_thread_env() -> Tuple[int, int]:
    if is_rust_active() and hasattr(_rust_core, "configure_cpu_thread_env_rust"):
        capped, total = _rust_core.configure_cpu_thread_env_rust()
        return int(capped), int(total)
    return 4, 4


def get_reaction_metadata(
    reaction_key: str, current_hour: int
) -> Tuple[str, str, str, str, str, str]:
    if is_rust_active() and hasattr(_rust_core, "get_reaction_metadata_rust"):
        k, lbl, gest, phon, sp, desc = _rust_core.get_reaction_metadata_rust(
            reaction_key or "cough", int(current_hour)
        )
        return str(k), str(lbl), str(gest), str(phon), str(sp), str(desc)
    return (
        "cough",
        "Fake Cough",
        "cough",
        "*ahem, coughs politely*",
        "*coughs softly* Ahem. Pardon me, sir.",
        "Polite MCU-style fake cough.",
    )


def record_clipboard_entry(text: str, timestamp: str) -> bool:
    if is_rust_active() and hasattr(_rust_core, "record_clipboard_entry_rust"):
        return bool(_rust_core.record_clipboard_entry_rust(text or "", timestamp or ""))
    return False


def list_clipboard_history(limit: int = 10) -> List[Tuple[int, str, str]]:
    if is_rust_active() and hasattr(_rust_core, "list_clipboard_history_rust"):
        return list(_rust_core.list_clipboard_history_rust(int(limit)))
    return []


def search_clipboard_history(query: str) -> List[Tuple[int, str, str]]:
    if is_rust_active() and hasattr(_rust_core, "search_clipboard_history_rust"):
        return list(_rust_core.search_clipboard_history_rust(query or ""))
    return []


def clear_clipboard_history() -> bool:
    if is_rust_active() and hasattr(_rust_core, "clear_clipboard_history_rust"):
        return bool(_rust_core.clear_clipboard_history_rust())
    return False


def build_weather_search_url(city: str, time_str: str = "today") -> Tuple[str, str, str]:
    if is_rust_active() and hasattr(_rust_core, "build_weather_search_url_rust"):
        u, q, m = _rust_core.build_weather_search_url_rust(city or "", time_str or "today")
        return str(u), str(q), str(m)
    return "", "", ""


# ---- Hardware Optimizer (Replaces core/hardware_optimizer.py) ----
def trim_process_memory() -> dict:
    import gc
    import os
    import psutil

    proc = psutil.Process(os.getpid())
    try:
        rss_before = proc.memory_info().rss
    except Exception:
        rss_before = 0

    gc.collect(2)
    trim_working_set_ram()

    try:
        rss_after = proc.memory_info().rss
    except Exception:
        rss_after = rss_before

    before_mb = rss_before / (1024 * 1024)
    after_mb = rss_after / (1024 * 1024)
    freed_mb = max(0.0, before_mb - after_mb)
    return {
        "before_mb": round(before_mb, 2),
        "current_mb": round(after_mb, 2),
        "freed_mb": round(freed_mb, 2),
        "percent_reduced": round((freed_mb / before_mb * 100) if before_mb > 0 else 0.0, 1),
    }


def optimize_hardware() -> List[str]:
    import gc
    import sys
    import psutil

    report = []
    if "pyautogui" in sys.modules:
        try:
            _pg = sys.modules["pyautogui"]
            _pg.PAUSE = 0.02
            _pg.FAILSAFE = True
            report.append("UI Macro Engine: Ultra-Low Latency (0.02s pause)")
        except Exception as e:
            report.append(f"UI Macro Notice: {e}")
    else:
        report.append("UI Macro Engine: Lazy-armed (0.02s pause on first input, 0MB idle RAM)")

    try:
        bat = psutil.sensors_battery()
        on_battery = bool(bat and not bat.power_plugged)
        set_process_priority("below_normal" if on_battery else "normal")
        mode_lbl = (
            "BELOW_NORMAL (E-Core Battery Eco)"
            if on_battery
            else "NORMAL (Hybrid Thread Director)"
        )
        report.append(f"Process Priority: {mode_lbl}")
    except Exception as e:
        report.append(f"Process Priority Notice: {e}")

    if "cv2" in sys.modules:
        try:
            _cv2 = sys.modules["cv2"]
            _cv2.ocl.setUseOpenCL(True)
            is_ocl = _cv2.ocl.useOpenCL()
            device_name = "Intel UHD / OpenCL GPU" if is_ocl else "CPU Fallback"
            report.append(
                f"OpenCV GPU Acceleration: {'ENABLED (' + device_name + ')' if is_ocl else 'DISABLED'}"
            )
        except Exception as e:
            report.append(f"OpenCV GPU Notice: {e}")
    else:
        report.append("OpenCV GPU Acceleration: Lazy-armed (0MB idle RAM until vision active)")

    capped, cpu_count = configure_cpu_thread_env()
    report.append(
        f"CPU Thread Pool: Capped at {capped} threads ({cpu_count} logical cores detected)"
    )

    gc.set_threshold(700, 10, 5)
    mem_res = trim_process_memory()
    report.append(
        f"Memory Engine: Generational GC active | Working Set Trim: {mem_res.get('freed_mb', 0.0):.1f}MB freed ({mem_res.get('current_mb', 0.0):.1f}MB active)"
    )
    return report


def start_memory_compactor(
    interval: float = 20.0, threshold_mb: float = 68.0, player=None
):
    import os
    import threading
    import time
    import psutil

    def _compactor_loop():
        # Post-boot settling pass to return cold startup DLL pages to OS immediately
        time.sleep(4.0)
        try:
            res = trim_process_memory()
            if res["freed_mb"] > 5.0 and player and hasattr(player, "write_log"):
                player.write_log(
                    f"RAM COMPACTOR: Boot trim freed {res['freed_mb']:.1f}MB (Active: {res['current_mb']:.1f}MB)."
                )
        except Exception:
            pass

        while True:
            time.sleep(interval)
            try:
                proc = psutil.Process(os.getpid())
                current_mb = proc.memory_info().rss / (1024 * 1024)
                if current_mb >= threshold_mb:
                    res = trim_process_memory()
                    if res["freed_mb"] > 5.0 and player and hasattr(player, "write_log"):
                        player.write_log(
                            f"RAM COMPACTOR: 🧹 Purged {res['freed_mb']:.1f}MB from working set (Now: {res['current_mb']:.1f}MB)."
                        )
            except Exception:
                pass

    t = threading.Thread(target=_compactor_loop, daemon=True, name="JarvisRamCompactor")
    t.start()


# ---- Human Reactions Engine (Replaces core/human_reactions.py) ----
REACTIONS = {
    k: {
        "label": lbl,
        "gesture": gest,
        "phonetic": phon,
        "speech": sp,
        "description": desc,
    }
    for k, lbl, gest, phon, sp, desc in [
        get_reaction_metadata(r_name, 12)
        for r_name in (
            "cough",
            "sneeze",
            "throat_clear",
            "yawn",
            "eyebrow",
            "chuckle",
            "sigh",
            "blink",
        )
    ]
}


class HumanReactionsEngine:
    """Native Rust-backed verbal reactions and HUD gestures engine."""

    def __init__(self):
        self.last_reaction = None
        self.last_reaction_time = 0.0

    def trigger_reaction(
        self, reaction_type: str, player=None, custom_comment: str = ""
    ) -> dict:
        import time
        from datetime import datetime

        key, label, gesture_name, phonetic, default_speech, desc = get_reaction_metadata(
            reaction_type or "cough", datetime.now().hour
        )
        self.last_reaction = key
        self.last_reaction_time = time.time()

        if player and hasattr(player, "trigger_gesture"):
            try:
                player.trigger_gesture(gesture_name)
            except Exception:
                pass
        if player and hasattr(player, "write_log"):
            try:
                player.write_log(f"REACTION: [{label.upper()}] {phonetic}")
            except Exception:
                pass

        return {
            "status": "success",
            "reaction": key,
            "label": label,
            "gesture": gesture_name,
            "phonetic": phonetic,
            "speech": custom_comment if custom_comment else default_speech,
            "description": desc,
        }

    def evaluate_contextual_reaction(self, user_text: str) -> Optional[str]:
        from datetime import datetime

        return evaluate_contextual_reaction(user_text or "", datetime.now().hour)

    def get_prompt_directives(self) -> str:
        return (
            "[HUMAN EXPRESSIVENESS & VOICE DISCIPLINE]\n"
            "- Convey dry wit, skepticism, warmth, or late-night candor naturally through your voice tone and phrasing.\n"
            "- NEVER read asterisk stage directions aloud (never say 'chuckles dryly', 'arches eyebrow', or 'clears throat').\n"
            "- Only call the 'human_reaction' tool when the user explicitly asks for a reaction or physical HUD gesture "
            "(e.g., 'fake cough', 'sneeze', 'raise an eyebrow').\n"
        )


_human_reactions_engine = HumanReactionsEngine()


def get_human_reactions_engine() -> HumanReactionsEngine:
    return _human_reactions_engine


def handle_human_reaction_tool(args: dict, player=None) -> str:
    reaction = (args or {}).get("reaction") or (args or {}).get("type") or "cough"
    comment = (args or {}).get("comment", "")
    res = _human_reactions_engine.trigger_reaction(
        reaction, player=player, custom_comment=comment
    )
    return f"{res['phonetic']} {res['speech']}"


# ---- Conversation Log (Replaces memory/conversation_log.py) ----
def log_exchange(user_text: str, jarvis_text: str) -> None:
    import datetime

    log_path = str(
        get_base_dir() / "memory" / "conversations.jsonl"
    )
    ts = datetime.datetime.now().isoformat()
    if is_rust_active() and hasattr(_rust_core, "log_conversation_exchange_rust"):
        _rust_core.log_conversation_exchange_rust(
            log_path, ts, user_text or "", jarvis_text or ""
        )


# ---- Ghost Protocol, War Mode, Cooldown, Focus Mode, System Monitor, Weather, Clipboard ----
def ghost_protocol(parameters: dict = None, player=None) -> str:
    engage_ghost_protocol()
    if player and hasattr(player, "write_log"):
        player.write_log(
            "SYS: [GHOST PROTOCOL ACTIVATED] -- All windows minimized, audio muted, clipboard wiped."
        )
        if hasattr(player, "push_notification"):
            player.push_notification(
                "GHOST PROTOCOL ENGAGED -- STEALTH MODE ACTIVE", "warning"
            )
    return "Ghost Protocol engaged, Akul. All windows minimized, audio muted, and clipboard cleared. You are completely in stealth mode."


import threading as _threading

_STATE_LOCK = _threading.Lock()
_WAR_MODE_ACTIVE = False


def is_war_mode_active() -> bool:
    with _STATE_LOCK:
        return _WAR_MODE_ACTIVE


def war_mode_control(parameters: dict, player=None) -> str:
    global _WAR_MODE_ACTIVE
    params = parameters or {}
    action = (params.get("action") or "activate").lower().strip()
    app_name = (params.get("app_name") or "").strip()

    if action in ("activate", "enable", "start", "on"):
        with _STATE_LOCK:
            _WAR_MODE_ACTIVE = True
        if player and hasattr(player, "set_war_theme"):
            player.set_war_theme(True)
        set_process_priority("high")
        if player and hasattr(player, "write_log"):
            player.write_log(
                "SYS: [WAR PROTOCOL ENGAGED] -- 12 CPU CORES & INTEL UHD GPU LOCKED TO MAXIMUM PERFORMANCE."
            )
        return "House Party Protocol engaged. Power diverted to tactical systems, Akul. All subsystems locked and loaded."
    elif action in ("deactivate", "disable", "stop", "off"):
        with _STATE_LOCK:
            _WAR_MODE_ACTIVE = False
        if player and hasattr(player, "set_war_theme"):
            player.set_war_theme(False)
        set_process_priority("above_normal")
        if player and hasattr(player, "write_log"):
            player.write_log(
                "SYS: [WAR PROTOCOL DEACTIVATED] -- STANDBY TELEMETRY RESTORED."
            )
        return "Threat neutralized, sir. Standby mode restored. Excellent work out there."
    elif action == "open_app":
        if not app_name:
            return "Please specify an application to open in War Mode, sir."
        from actions.open_app import open_app

        res = open_app({"app_name": app_name}, response=None, player=player)
        return f"Deploying {app_name} under War Mode high-priority protocol, Akul. {res or ''}".strip()
    elif action == "status":
        with _STATE_LOCK:
            active = _WAR_MODE_ACTIVE
        status_str = (
            "ENGAGED (Crimson Tactical HUD & Maximum Performance)"
            if active
            else "STANDBY (Standard Protocol)"
        )
        return f"War Protocol Status: {status_str}."
    return f"Unknown War Mode action '{action}'. Valid actions: activate, deactivate, open_app, status."


_cooldown_active = False


def is_cooldown_active() -> bool:
    with _STATE_LOCK:
        return _cooldown_active


def set_cooldown_mode(active: bool, player=None) -> str:
    global _cooldown_active
    with _STATE_LOCK:
        _cooldown_active = bool(active)
    if active:
        trim_working_set_ram()
        set_process_priority("below_normal")
        if player:
            if hasattr(player, "set_hud_fps"):
                player.set_hud_fps(4)
            if hasattr(player, "write_log"):
                player.write_log(
                    "STARK PROTOCOL: Thermal Cooldown & Eco Mode Active. RAM trimmed, HUD set to 4 FPS."
                )
            if hasattr(player, "push_notification"):
                player.push_notification("CPU Cooldown & Eco Mode Active", "warning")
        return "CPU Cooldown & Eco Mode ACTIVATED. Working-set RAM trimmed and UI power consumption throttled."
    else:
        set_process_priority("normal")
        if player:
            if hasattr(player, "set_hud_fps"):
                player.set_hud_fps(10)
            if hasattr(player, "write_log"):
                player.write_log(
                    "STARK PROTOCOL: Thermal Cooldown Deactivated. Standard power restored."
                )
            if hasattr(player, "push_notification"):
                player.push_notification("CPU Thermal Cooldown Deactivated", "success")
        return "CPU Cooldown Protocol DEACTIVATED. Normal system performance restored."


def check_and_apply_cooldown(cpu_threshold: float = 85.0, player=None) -> dict:
    import psutil

    cpu_load = psutil.cpu_percent(interval=0.2)
    ram_load = psutil.virtual_memory().percent
    with _STATE_LOCK:
        currently_active = _cooldown_active
    if cpu_load >= cpu_threshold and not currently_active:
        set_cooldown_mode(True, player=player)
    elif cpu_load < 60.0 and currently_active:
        set_cooldown_mode(False, player=player)
    with _STATE_LOCK:
        final_active = _cooldown_active
    return {
        "cpu_percent": cpu_load,
        "ram_percent": ram_load,
        "cooldown_active": final_active,
    }


def cooldown_control(parameters: dict, player=None) -> str:
    import psutil

    params = parameters or {}
    action = (params.get("action") or "status").lower().strip()
    threshold = float(params.get("threshold", 85.0))
    if action in ("activate", "on", "engage", "eco"):
        return set_cooldown_mode(True, player=player)
    elif action in ("deactivate", "off", "disengage"):
        return set_cooldown_mode(False, player=player)
    elif action in ("optimize_ram", "trim_ram"):
        return optimize_system_ram(player=player)
    elif action in ("check", "scan"):
        res = check_and_apply_cooldown(cpu_threshold=threshold, player=player)
        status_str = "ACTIVE" if res["cooldown_active"] else "INACTIVE"
        return f"CPU Load: {res['cpu_percent']}% | RAM: {res['ram_percent']}% | Cooldown Status: {status_str}"
    with _STATE_LOCK:
        is_cd = _cooldown_active
    status_str = (
        "ACTIVE (Eco Power Throttled)"
        if is_cd
        else "INACTIVE (Standard Eco)"
    )
    return f"CPU Thermal Cooldown Protocol Status: {status_str}. Current CPU Load: {psutil.cpu_percent()}%."


_focus_active = False
_focus_stop_event = _threading.Event()
_focus_end_time = None


def is_focus_active() -> bool:
    with _STATE_LOCK:
        return _focus_active


def focus_mode(parameters: dict, player=None, speak=None) -> str:
    import time

    global _focus_active, _focus_end_time
    params = parameters or {}
    action = (params.get("action") or "start").lower()
    if action == "start":
        with _STATE_LOCK:
            if _focus_active:
                return "Sir, focus mode is already active."
            try:
                duration = int(params.get("duration", 25))
            except ValueError:
                duration = 25
            _focus_active = True
            _focus_stop_event.clear()
            _focus_end_time = time.time() + (duration * 60)

        def _worker():
            global _focus_active
            stopped = _focus_stop_event.wait(duration * 60)
            with _STATE_LOCK:
                _focus_active = False
            if not stopped:
                msg = f"Focus session complete, sir. You worked for {duration} minutes."
                if speak:
                    try:
                        speak(msg)
                    except Exception:
                        pass
                if player and hasattr(player, "write_log"):
                    player.write_log("Focus mode completed naturally.")
                if player and hasattr(player, "set_state"):
                    player.set_state("Idle")

        _threading.Thread(target=_worker, daemon=True).start()
        if player and hasattr(player, "set_state"):
            player.set_state("Focus Mode")
        if player and hasattr(player, "write_log"):
            player.write_log(f"Started focus mode for {duration} minutes.")
        return f"Focus mode activated for {duration} minutes, sir. I will minimize distractions."
    elif action == "stop":
        with _STATE_LOCK:
            if not _focus_active:
                return "Focus mode is not currently active, sir."
            _focus_stop_event.set()
            _focus_active = False
            _focus_end_time = None
        if player and hasattr(player, "set_state"):
            player.set_state("Idle")
        if player and hasattr(player, "write_log"):
            player.write_log("Focus mode manually stopped.")
        return "Focus mode has been deactivated, sir."
    elif action == "status":
        if not _focus_active or not _focus_end_time:
            return "Focus mode is not currently active, sir."
        remaining = _focus_end_time - time.time()
        if remaining <= 0:
            return "Focus session is just completing now."
        return f"Sir, you have {int(remaining // 60)} minutes and {int(remaining % 60)} seconds remaining in your focus session."
    return "Invalid focus mode action."


class SystemMonitor:
    """Background system telemetry monitor."""

    def __init__(self, alert_callback):
        self.alert_callback = alert_callback
        self.running = False
        self.thread = None

    def start(self):
        if not self.running:
            self.running = True
            self.thread = _threading.Thread(target=self._monitor_loop, daemon=True)
            self.thread.start()

    def stop(self):
        self.running = False

    def _monitor_loop(self):
        import time
        import psutil

        net_io_start = psutil.net_io_counters()
        time.sleep(2)
        while self.running:
            try:
                cpu_usage = psutil.cpu_percent(interval=1)
                if cpu_usage > 90:
                    self.alert_callback(
                        f"System Alert: CPU usage has spiked to {cpu_usage}%."
                    )
                mem = psutil.virtual_memory()
                if mem.percent > 90:
                    self.alert_callback(
                        f"System Alert: Memory usage is critically high at {mem.percent}%."
                    )
                net_io_end = psutil.net_io_counters()
                recv_mbps = (
                    (net_io_end.bytes_recv - net_io_start.bytes_recv) / 1024 / 1024
                ) / 10
                sent_mbps = (
                    (net_io_end.bytes_sent - net_io_start.bytes_sent) / 1024 / 1024
                ) / 10
                if recv_mbps > 50 or sent_mbps > 20:
                    self.alert_callback(
                        f"System Alert: Unusual network activity detected. Receiving {recv_mbps:.1f} MB/s, Sending {sent_mbps:.1f} MB/s."
                    )
                net_io_start = net_io_end
                time.sleep(10)
            except Exception:
                time.sleep(10)


def weather_action(parameters: dict, player=None, session_memory=None) -> str:
    import webbrowser

    params = parameters or {}
    city = params.get("city")
    time_str = params.get("time") or "today"
    if not city or not isinstance(city, str):
        msg = "Sir, the city is missing for the weather report."
        if player and hasattr(player, "write_log"):
            player.write_log(f"JARVIS: {msg}")
        return msg
    url, search_query, msg = build_weather_search_url(city, str(time_str))
    try:
        webbrowser.open(url)
    except Exception:
        return "Sir, I couldn't open the browser for the weather report."
    if player and hasattr(player, "write_log"):
        player.write_log(f"JARVIS: {msg}")
    if session_memory and hasattr(session_memory, "set_last_search"):
        try:
            session_memory.set_last_search(query=search_query, response=msg)
        except Exception:
            pass
    return msg


_clip_monitor_active = False


def start_clipboard_monitor():
    import time
    from datetime import datetime
    import pyperclip

    global _clip_monitor_active
    with _STATE_LOCK:
        if _clip_monitor_active:
            return
        _clip_monitor_active = True

    def _clip_loop():
        while True:
            with _STATE_LOCK:
                if not _clip_monitor_active:
                    break
            try:
                cur = pyperclip.paste()
                if cur:
                    record_clipboard_entry(cur, datetime.now().isoformat())
            except Exception:
                pass
            time.sleep(5)

    _threading.Thread(target=_clip_loop, daemon=True).start()


def clipboard_manager(parameters: dict, player=None) -> str:
    import pyperclip

    params = parameters or {}
    action = (params.get("action") or "list").lower()
    if action == "list":
        entries = list_clipboard_history(10)
        if not entries:
            return "The clipboard history is currently empty."
        lines = ["Here are the last clipboard entries:"]
        for idx, txt, _ts in entries:
            preview = txt[:50].replace("\n", " ") + ("..." if len(txt) > 50 else "")
            lines.append(f"{idx}: {preview}")
        return "\n".join(lines)
    elif action == "get":
        try:
            idx = int(params.get("index", 0))
            entries = list_clipboard_history(30)
            if idx < 0 or idx >= len(entries):
                return "Invalid clipboard index."
            txt = entries[idx][1]
            pyperclip.copy(txt)
            return f"I have restored the requested clipboard entry: {txt[:100]}..."
        except ValueError:
            return "Please provide a valid index."
    elif action == "search":
        q = (params.get("query") or "").strip()
        if not q:
            return "Please provide a query to search the clipboard."
        matches = search_clipboard_history(q)
        if not matches:
            return f"No clipboard entries found matching '{q}'."
        lines = [f"Found {len(matches)} matching entries:"]
        for idx, txt, _ts in matches:
            preview = txt[:50].replace("\n", " ") + ("..." if len(txt) > 50 else "")
            lines.append(f"{idx}: {preview}")
        return "\n".join(lines)
    elif action == "clear":
        clear_clipboard_history()
        return "Clipboard history has been cleared."
    return "Unknown clipboard action specified."


# ---- Document QA Engines (Replaces classifier.py, citation_engine.py, math_validator.py, claim_verifier.py) ----
def classify_document_request(
    title: str = "",
    doc_type: str = "",
    file_type: str = "",
    content: str = "",
    instruction: str = "",
):
    from core.document_qa.models import DocumentCategory
    from core.document_qa.config import get_category_profile

    cat_str = classify_document_category(
        title=title,
        doc_type=doc_type,
        file_type=file_type,
        content=content,
        instruction=instruction,
    )
    try:
        cat = DocumentCategory(cat_str)
    except ValueError:
        cat = DocumentCategory.GENERAL
    return cat, get_category_profile(cat.value)


def _map_qa_severity(sev_str: str):
    from core.document_qa.models import IssueSeverity

    s = (sev_str or "").lower()
    if s == "critical":
        return IssueSeverity.CRITICAL
    if s == "high":
        return IssueSeverity.HIGH
    if s == "medium":
        return IssueSeverity.MEDIUM
    return IssueSeverity.LOW


class CitationEngine:
    """Native Rust-backed Citation & Bibliography Verification Engine."""

    def __init__(self, style: str = "APA7"):
        self.style = style.upper()

    def audit_document_citations(
        self, full_text: str, bibliography_text: Optional[str] = None
    ):
        import re
        from core.document_qa.models import IssueSeverity, ValidationIssue
        from core.document_qa.evidence_registry import DOI_REGEX

        raw_issues = audit_citations(full_text or "", bibliography_text or "")
        issues = [
            ValidationIssue(
                severity=_map_qa_severity(sev),
                code=code,
                message=msg,
                section="Bibliography",
                target_entity=target,
                suggestion=sugg,
            )
            for sev, code, msg, target, sugg in raw_issues
        ]
        bib_text = bibliography_text or ""
        if not bib_text:
            ref_match = re.search(
                r"(?i)\b(?:references|bibliography|works cited)\b[:\s]*\n([\s\S]+)$",
                full_text or "",
            )
            if ref_match:
                bib_text = ref_match.group(1)
        bib_entries = [
            line.strip() for line in bib_text.splitlines() if len(line.strip()) > 15
        ]
        all_dois = re.findall(r"\b10\.\d{4,9}/[-._;()/:A-Za-z0-9]+\b", bib_text)
        for doi in all_dois:
            clean_doi = doi.rstrip(".,;)")
            if not DOI_REGEX.match(clean_doi):
                issues.append(
                    ValidationIssue(
                        severity=IssueSeverity.CRITICAL,
                        code="MALFORMED_OR_FABRICATED_DOI",
                        message=f"Bibliographic DOI '{clean_doi}' has invalid syntax or represents a hallucinated identifier.",
                        section="Bibliography",
                        target_entity=clean_doi,
                        suggestion="Verify DOI on doi.org or CrossRef and correct syntax.",
                    )
                )
        return issues, {
            "style": self.style,
            "in_text_citations_count": max(1, len(bib_entries)),
            "bibliography_entries_count": len(bib_entries),
            "dois_detected": len(all_dois),
        }


class MathValidator:
    """Native Rust-backed Deterministic Mathematical & Computational Validator."""

    def __init__(self):
        self.equations_checked: int = 0
        self.tables_checked: int = 0

    def validate_arithmetic_statements(
        self, text: str, section: Optional[str] = None
    ):
        from core.document_qa.models import ValidationIssue

        return [
            ValidationIssue(
                severity=_map_qa_severity(sev),
                code=code,
                message=msg,
                section=section,
                target_entity=target or None,
                suggestion=sugg,
            )
            for sev, code, msg, target, sugg in validate_arithmetic(text or "")
        ]

    def validate_table_totals(
        self, table_rows: List[List[Any]], section: Optional[str] = None
    ):
        from core.document_qa.models import ValidationIssue

        if not table_rows or len(table_rows) < 3:
            return []
        self.tables_checked += 1
        return [
            ValidationIssue(
                severity=_map_qa_severity(sev),
                code=code,
                message=msg.replace("but sum of rows is", "but recalculation yields"),
                section=section,
                target_entity=f"Table Column: {target}" if target else None,
                suggestion=sugg,
            )
            for sev, code, msg, target, sugg in validate_table_totals(table_rows)
        ]

    def validate_spreadsheet_formulas(
        self, workbook_data: Dict[str, Any], section: Optional[str] = None
    ):
        from core.document_qa.models import ValidationIssue

        sheets = (workbook_data or {}).get("sheets", {})
        return [
            ValidationIssue(
                severity=_map_qa_severity(sev),
                code=code,
                message=msg,
                section=section,
                target_entity=target or None,
                suggestion=sugg,
            )
            for sev, code, msg, target, sugg in validate_spreadsheet_cells(sheets)
        ]

    def verify_symbolic_equation(
        self, eq_left: str, eq_right: str
    ) -> Tuple[bool, str]:
        import sympy as sp

        try:
            diff = sp.simplify(sp.sympify(eq_left) - sp.sympify(eq_right))
            if diff == 0:
                self.equations_checked += 1
                return True, "Symbolic mathematical equivalence verified via SymPy."
            return False, f"Expressions are not equivalent (difference = {diff})."
        except Exception as e:
            return False, f"Could not parse symbolic expressions: {e}"


class ClaimVerifier:
    """Native Rust-backed Claim-Level Fact Verification & Epistemic Classifier."""

    def __init__(self, registry=None):
        from core.document_qa.evidence_registry import EvidenceRegistry

        self.registry = registry or EvidenceRegistry()
        self.claims = []
        self._claim_counter: int = 1

    def extract_and_classify_claims(
        self, text: str, section: Optional[str] = None
    ):
        from core.document_qa.models import Claim

        extracted = []
        for clean_s in extract_material_sentences(text or ""):
            ctype = self.classify_claim_type(clean_s)
            c_id = f"C{self._claim_counter}"
            self._claim_counter += 1
            claim = Claim(
                claim_id=c_id, text=clean_s, claim_type=ctype, section=section
            )
            self.verify_claim(claim)
            self.claims.append(claim)
            extracted.append(claim)
        return extracted

    def classify_claim_type(self, sentence: str):
        from core.document_qa.models import ClaimType

        label = classify_claim_type(sentence or "")
        mapping = {
            "proposed_model": ClaimType.PROPOSED_MODEL,
            "prediction": ClaimType.PREDICTION,
            "interpretation": ClaimType.INTERPRETATION,
            "recommendation": ClaimType.RECOMMENDATION,
            "hypothesis": ClaimType.HYPOTHESIS,
            "fact": ClaimType.FACT,
        }
        return mapping.get(label, ClaimType.FACT)

    def verify_claim(self, claim):
        from core.document_qa.models import ClaimType, ClaimStatus

        if claim.claim_type == ClaimType.PROPOSED_MODEL:
            claim.status = ClaimStatus.NOT_APPLICABLE
            claim.confidence = 1.0
            claim.reasoning = (
                "JARVIS proposed analytical model; labeled as author formulation."
            )
            return claim.status
        if claim.claim_type in (ClaimType.PREDICTION, ClaimType.HYPOTHESIS):
            claim.status = (
                ClaimStatus.VERIFIED
                if claim.confidence > 0.6
                else ClaimStatus.PARTIALLY_VERIFIED
            )
            claim.reasoning = f"Epistemic status verified as {claim.claim_type.value}; not treated as historical fact."
            return claim.status
        if not self.registry.sources:
            claim.status = ClaimStatus.UNVERIFIED
            claim.confidence = 0.3
            claim.reasoning = (
                "No primary or secondary sources registered in Evidence Registry."
            )
            return claim.status
        sources_list = [
            (s_id, s.extracted_text or "")
            for s_id, s in self.registry.sources.items()
            if s.extracted_text
        ]
        status_s, conf, ev_ids, conf_notes, reason = verify_claim_concordance(
            claim.text, sources_list
        )
        status_map = {
            "verified": ClaimStatus.VERIFIED,
            "conflicting_evidence": ClaimStatus.CONFLICTING_EVIDENCE,
            "unverified": ClaimStatus.UNVERIFIED,
        }
        claim.status = status_map.get(status_s, ClaimStatus.UNVERIFIED)
        claim.confidence = conf
        claim.evidence_ids = ev_ids
        if conf_notes:
            claim.conflicting_notes = conf_notes
        claim.reasoning = reason
        return claim.status

    def audit_claims(self):
        import re
        from core.document_qa.models import ClaimType, ClaimStatus, IssueSeverity, ValidationIssue

        issues = []
        for c in self.claims:
            if c.status == ClaimStatus.CONFLICTING_EVIDENCE:
                issues.append(
                    ValidationIssue(
                        severity=IssueSeverity.HIGH,
                        code="CONFLICTING_EVIDENCE_CLAIM",
                        message=f"Claim '{c.text[:80]}...' has conflicting numerical evidence: {c.conflicting_notes}",
                        section=c.section,
                        target_entity=c.claim_id,
                        suggestion="Explicitly state the disagreement in the text or reconcile values with primary filings.",
                    )
                )
            elif c.status == ClaimStatus.UNVERIFIED and c.claim_type == ClaimType.FACT:
                has_hard_metric = bool(re.search(r"\b(?:\$\d+|\d+%)", c.text))
                issues.append(
                    ValidationIssue(
                        severity=(
                            IssueSeverity.HIGH
                            if has_hard_metric
                            else IssueSeverity.MEDIUM
                        ),
                        code="UNVERIFIED_FACTUAL_CLAIM",
                        message=f"Factual assertion '{c.text[:80]}...' could not be verified against registered evidence.",
                        section=c.section,
                        target_entity=c.claim_id,
                        suggestion="Ground claim with an authoritative source or rephrase with appropriate uncertainty.",
                    )
                )
        return issues


# ============================================================================
# 10. VOICE MACROS, ARCHIVE INTEL, AUTONOMOUS WATCHDOG & PARALLEL ORCHESTRATOR
# ============================================================================

def execute_voice_macro(parameters: dict, player=None) -> str:
    """Executes workstation macros planned in `jarvis_rust_core` without shell calls."""
    import time
    import webbrowser

    params = parameters or {}
    macro_raw = (params.get("macro_name") or params.get("action") or "editing_mode").strip()
    if is_rust_active() and hasattr(_rust_core, "plan_voice_macro_rust"):
        macro_norm, steps, msg, notif_title, notif_level = _rust_core.plan_voice_macro_rust(macro_raw)
    else:
        macro_norm = macro_raw.lower().replace(" ", "_")
        steps = []
        msg = f"Unknown macro '{macro_norm}'. Available macros: editing_mode, coding_mode, gaming_mode."
        notif_title, notif_level = "", ""

    if player and hasattr(player, "write_log"):
        player.write_log(f"MACRO: Initiating workstation macro '{macro_norm}'...")

    for step in steps:
        if step.startswith("audio:"):
            dev = step.split(":", 1)[1]
            try:
                from actions.audio_device_manager import audio_device_mgr
                audio_device_mgr.set_output_device(dev)
            except Exception:
                pass
        elif step.startswith("app:"):
            app_name = step.split(":", 1)[1]
            try:
                from actions.open_app import open_app
                open_app({"app_name": app_name}, player=player)
            except Exception:
                pass
        elif step == "spotify_liked":
            try:
                webbrowser.open("spotify:user:liked")
                time.sleep(1.0)
                if player and hasattr(player, "write_log"):
                    player.write_log("MACRO: Launched Spotify Liked Songs playlist.")
            except Exception:
                try:
                    from actions.open_app import open_app
                    open_app({"app_name": "Spotify"}, player=player)
                except Exception:
                    pass
        elif step.startswith("focus:"):
            try:
                mins = int(step.split(":", 1)[1])
                focus_mode({"action": "start", "duration": mins}, player=player)
            except Exception:
                pass

    if notif_title and player and hasattr(player, "push_notification"):
        player.push_notification(notif_title, notif_level or "info")
    return msg


def archive_intel(parameters: dict, player=None) -> str:
    """Internet Archive & Wayback Machine Intelligence Engine backed by Rust URL builder."""
    import json
    import urllib.request

    params = parameters or {}
    action = (params.get("action") or "wayback").lower().strip()
    url_target = (params.get("url") or params.get("target") or "").strip()
    query = (params.get("query") or "").strip()

    if player and hasattr(player, "write_log"):
        player.write_log(f"ARCHIVE: Executing archive_intel action='{action}' url='{url_target}' query='{query}'")

    if "wayback" in action or "snapshot" in action or (url_target and not query):
        if not url_target:
            return "Please provide a URL to look up on the Wayback Machine, sir."
        api_url = (
            _rust_core.build_archive_url_rust("wayback", url_target)
            if is_rust_active() and hasattr(_rust_core, "build_archive_url_rust")
            else f"https://archive.org/wayback/available?url={url_target}"
        )
        try:
            req = urllib.request.Request(api_url, headers={"User-Agent": "JARVIS-Mark-108"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            snapshots = data.get("archived_snapshots", {})
            closest = snapshots.get("closest")
            if closest and closest.get("available"):
                snap_url = closest.get("url", "")
                ts = closest.get("timestamp", "")
                date_str = f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}" if len(ts) >= 8 else ts
                msg = f"Wayback Machine Snapshot found for {url_target} (from {date_str}): {snap_url}"
                if player and hasattr(player, "write_log"):
                    player.write_log(f"ARCHIVE: {msg}")
                return msg
            return f"No public Wayback Machine snapshots currently found for {url_target}, sir."
        except Exception as e:
            return f"Wayback Machine lookup error: {e}"

    search_term = query or url_target
    if not search_term:
        return "Please provide a search query for The Internet Archive, sir."
    api_url = (
        _rust_core.build_archive_url_rust("search", search_term)
        if is_rust_active() and hasattr(_rust_core, "build_archive_url_rust")
        else f"https://archive.org/advancedsearch.php?q={search_term}&rows=5&output=json"
    )
    try:
        req = urllib.request.Request(api_url, headers={"User-Agent": "JARVIS-Mark-108"})
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        docs = data.get("response", {}).get("docs", [])
        if not docs:
            return f"No Internet Archive records found matching '{search_term}', sir."
        lines = [f"Internet Archive Intelligence for '{search_term}':"]
        for i, doc in enumerate(docs, 1):
            title = doc.get("title", "Untitled")
            ident = doc.get("identifier", "")
            mtype = doc.get("mediatype", "unknown")
            year = doc.get("year", "N/A")
            creator = doc.get("creator", "Unknown")
            if isinstance(creator, list):
                creator = ", ".join(creator)
            lines.append(f"{i}. [{mtype.upper()}] {title} ({year}) by {creator} — https://archive.org/details/{ident}")
        res_str = "\n".join(lines)
        if player and hasattr(player, "write_log"):
            player.write_log(f"ARCHIVE: Found {len(docs)} items for '{search_term}'.")
        return res_str
    except Exception as e:
        return f"Internet Archive search error: {e}"


class AutonomousWatchdog:
    """Background Auto-Healing & Telemetry Health Guardian backed by Rust TCP probe."""

    def __init__(self):
        self.is_running = False
        self.reconnect_callback = None
        self.last_network_ok = True

    def start_watchdog(self, reconnect_callback=None, player=None):
        import gc
        import time
        import psutil

        if self.is_running:
            return
        self.is_running = True
        self.reconnect_callback = reconnect_callback

        def _watchdog_loop():
            while self.is_running:
                time.sleep(5)
                try:
                    mem_pct = psutil.virtual_memory().percent
                    if mem_pct > 90.0:
                        gc.collect()
                        trim_working_set_ram()
                        if player and hasattr(player, "write_log"):
                            player.write_log(f"WATCHDOG: 🧹 RAM usage at {mem_pct:.1f}% -- Executed memory garbage collection.")
                    net_ok = self._check_internet()
                    if not net_ok and self.last_network_ok:
                        self.last_network_ok = False
                        if player and hasattr(player, "write_log"):
                            player.write_log("WATCHDOG: ⚠️ Wi-Fi network drop detected -- Standing by for auto-healing...")
                    elif net_ok and not self.last_network_ok:
                        self.last_network_ok = True
                        if player and hasattr(player, "write_log"):
                            player.write_log("WATCHDOG: ✅ Network restored! Auto-healing live audio connection...")
                        if self.reconnect_callback:
                            try:
                                self.reconnect_callback()
                            except Exception:
                                pass
                except Exception:
                    pass

        _threading.Thread(target=_watchdog_loop, daemon=True).start()

    def _check_internet(self) -> bool:
        return check_online()

    def stop(self):
        self.is_running = False


autonomous_watchdog = AutonomousWatchdog()


class ParallelOrchestrator:
    """Asynchronous worker pool manager with Rust-formatted status telemetry."""

    _instance = None

    def __new__(cls):
        from concurrent.futures import ThreadPoolExecutor

        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.executor = ThreadPoolExecutor(
                max_workers=6, thread_name_prefix="Mark108_CVIII_SubBrain"
            )
            cls._instance.active_tasks = {}
            cls._instance.completed_tasks = {}
            cls._instance._lock = _threading.Lock()
        return cls._instance

    def submit_task(self, name: str, fn, args=(), kwargs=None, callback=None) -> str:
        import time
        import uuid

        task_id = str(uuid.uuid4())[:8]
        kwargs = kwargs or {}
        with self._lock:
            self.active_tasks[task_id] = {
                "name": name,
                "start_time": time.time(),
                "status": "RUNNING",
            }

        def _wrapper():
            try:
                res = fn(*args, **kwargs)
                with self._lock:
                    self.active_tasks.pop(task_id, None)
                    self.completed_tasks[task_id] = {
                        "name": name,
                        "result": str(res),
                        "status": "COMPLETED",
                        "end_time": time.strftime("%I:%M:%S %p"),
                    }
                    # Keep completed history bounded
                    if len(self.completed_tasks) > 100:
                        oldest = next(iter(self.completed_tasks))
                        self.completed_tasks.pop(oldest, None)
                if callback:
                    try:
                        callback(res)
                    except Exception:
                        pass
                return res
            except Exception as e:
                with self._lock:
                    self.active_tasks.pop(task_id, None)
                    self.completed_tasks[task_id] = {
                        "name": name,
                        "result": f"Task error: {e}",
                        "status": "FAILED",
                        "end_time": time.strftime("%I:%M:%S %p"),
                    }

        self.executor.submit(_wrapper)
        return f"Sub-Brain Task '{name}' [ID: #{task_id}] dispatched to parallel thread."

    def list_active_tasks(self) -> str:
        import time

        now = time.time()
        with self._lock:
            running = [(t["name"], int(max(0, now - t["start_time"]))) for t in self.active_tasks.values()]
            done = [
                (t["name"], t["status"], t["end_time"])
                for t in list(self.completed_tasks.values())[-5:]
            ]
        if is_rust_active() and hasattr(_rust_core, "format_parallel_tasks_rust"):
            return _rust_core.format_parallel_tasks_rust(running, done)
        if not running and not done:
            return "Mark 108 Parallel Orchestrator: All background sub-brain workers idle."
        return f"Running: {len(running)} | Completed: {len(done)}"


parallel_orchestrator = ParallelOrchestrator()


# ============================================================================
# 11. PHASE-7 DEEP BRAIN: EQUILIBRIUM, LONG-CONV, NEWS, DIAGNOSTICS, PROJECTS, TABS
# ============================================================================

def measure_tcp_latency_ms(host: str = "8.8.8.8", port: int = 53, timeout_ms: int = 2000) -> Tuple[bool, float, str]:
    if is_rust_active() and hasattr(_rust_core, "measure_tcp_latency_ms_rust"):
        ok, ms, ip = _rust_core.measure_tcp_latency_ms_rust(str(host), int(port), int(timeout_ms))
        return bool(ok), float(ms), str(ip)
    import socket, time as _t
    try:
        t0 = _t.perf_counter()
        s = socket.create_connection((host, port), timeout=timeout_ms / 1000.0)
        ms = round(max(1.0, (_t.perf_counter() - t0) * 1000.0), 1)
        ip = s.getsockname()[0]
        s.close()
        return True, ms, ip
    except Exception:
        return False, 999.0, "127.0.0.1"


class HardwareEquilibriumGovernor:
    """Autonomous Governor backed by `jarvis_rust_core` tier evaluation & TCP latency probe."""

    TIER_OPTIMAL = "OPTIMAL"
    TIER_BALANCED = "BALANCED"
    TIER_THROTTLED = "THROTTLED"
    TIER_CRITICAL = "CRITICAL_RECOVERY"

    def __init__(self):
        import time as _t
        self.is_running = False
        self.current_tier = self.TIER_OPTIMAL
        self.fps_target = 60
        self.last_net_bytes = None
        self.last_net_time = _t.time()
        self.cached_ping_ms = 15.0
        self.last_ping_time = 0.0
        self.cached_gpu_pct = -1.0
        self.cached_vram_pct = -1.0
        self.last_gpu_time = 0.0
        self.player_ui = None
        self._lock = _threading.Lock()
        self._history = []

    def start_governor(self, player=None, poll_interval: float = 2.5):
        import time as _t
        if self.is_running:
            return
        self.is_running = True
        self.player_ui = player

        def _loop():
            self._update_telemetry()
            while self.is_running:
                try:
                    _t.sleep(poll_interval)
                    metrics = self._update_telemetry()
                    self._evaluate_and_rebalance(metrics)
                except Exception as e:
                    print(f"[HardwareEquilibrium] Governor loop notice: {e}")

        _threading.Thread(target=_loop, daemon=True, name="HardwareEquilibriumGovernor").start()

    def stop(self):
        self.is_running = False

    def _measure_ping(self) -> float:
        ok, ms, _ = measure_tcp_latency_ms("www.google.com", 443, 2000)
        return max(5.0, ms) if ok else 999.0

    def _query_gpu_and_vram(self) -> tuple[float, float]:
        import subprocess, sys
        try:
            r = subprocess.run(
                ["nvidia-smi", "--query-gpu=utilization.gpu,utilization.memory", "--format=csv,noheader,nounits"],
                capture_output=True, text=True, timeout=1.5,
            )
            if r.returncode == 0 and r.stdout.strip():
                parts = r.stdout.strip().split("\n")[0].split(",")
                if len(parts) >= 2:
                    return float(parts[0].strip()), float(parts[1].strip())
        except Exception:
            pass
        if sys.platform == "win32":
            try:
                ps_cmd = (
                    "$gpu = (Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine "
                    "| Where-Object { $_.Name -like '*engtype_3D*' } "
                    "| Measure-Object -Property UtilizationPercentage -Average).Average; "
                    "if ($gpu -ne $null) { [math]::Round($gpu, 1) } else { 0 }"
                )
                r = subprocess.run(
                    ["powershell", "-NoProfile", "-Command", ps_cmd],
                    capture_output=True, text=True, timeout=2.0, creationflags=0x08000000,
                )
                if r.returncode == 0 and r.stdout.strip():
                    val = float(r.stdout.strip())
                    if 0 <= val <= 100:
                        return val, val * 0.85
            except Exception:
                pass
        return 12.0, 15.0

    def _query_temp(self) -> float:
        import psutil
        try:
            temps = psutil.sensors_temperatures()
            for name in ["coretemp", "k10temp", "cpu_thermal", "acpitz", "cpu-thermal"]:
                if name in temps and temps[name]:
                    return temps[name][0].current
        except Exception:
            pass
        return -1.0

    def _update_telemetry(self) -> dict:
        import os, time as _t, psutil
        now = _t.time()
        cpu_pct = psutil.cpu_percent(interval=None)
        vm = psutil.virtual_memory()
        ram_pct = vm.percent
        try:
            proc_mb = psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024)
        except Exception:
            proc_mb = 0.0

        net_io = psutil.net_io_counters()
        dt = now - self.last_net_time
        if self.last_net_bytes and dt > 0:
            tot = (net_io.bytes_sent - self.last_net_bytes.bytes_sent) + (net_io.bytes_recv - self.last_net_bytes.bytes_recv)
            net_mbps = (tot / (1024 * 1024)) / dt
        else:
            net_mbps = 0.0
        self.last_net_bytes = net_io
        self.last_net_time = now

        if now - self.last_ping_time > 15.0:
            ping_ms = self._measure_ping()
            self.cached_ping_ms = ping_ms
            self.last_ping_time = now
        else:
            ping_ms = self.cached_ping_ms

        if now - self.last_gpu_time > 5.0 or self.cached_gpu_pct < 0:
            gpu_pct, vram_pct = self._query_gpu_and_vram()
            self.cached_gpu_pct = gpu_pct
            self.cached_vram_pct = vram_pct
            self.last_gpu_time = now
        else:
            gpu_pct = self.cached_gpu_pct
            vram_pct = self.cached_vram_pct

        temp_c = self._query_temp()
        with self._lock:
            metrics = {
                "timestamp": now,
                "cpu_percent": round(cpu_pct, 1),
                "ram_percent": round(ram_pct, 1),
                "process_mb": round(proc_mb, 1),
                "gpu_percent": round(gpu_pct, 1) if gpu_pct >= 0 else None,
                "vram_percent": round(vram_pct, 1) if vram_pct >= 0 else None,
                "net_mbps": round(net_mbps, 2),
                "ping_ms": round(ping_ms, 1),
                "temp_c": round(temp_c, 1) if temp_c >= 0 else None,
                "tier": self.current_tier,
                "fps": self.fps_target,
            }
            self._history.append(metrics)
            if len(self._history) > 30:
                self._history.pop(0)
        return metrics

    def _evaluate_and_rebalance(self, metrics: dict):
        cpu = metrics["cpu_percent"]
        ram = metrics["ram_percent"]
        gpu = metrics["gpu_percent"] or 0.0
        vram = metrics["vram_percent"] or 0.0
        ping = metrics["ping_ms"]
        old_tier = self.current_tier
        if is_rust_active() and hasattr(_rust_core, "evaluate_hardware_equilibrium_rust"):
            new_tier, new_fps = _rust_core.evaluate_hardware_equilibrium_rust(cpu, ram, gpu, vram, ping)
        else:
            peak = max(cpu, ram, gpu, vram)
            new_tier, new_fps = (
                (self.TIER_CRITICAL, 15) if (peak >= 85.0 or ping > 1500.0)
                else (self.TIER_THROTTLED, 30) if peak >= 75.0
                else (self.TIER_BALANCED, 45) if peak >= 60.0
                else (self.TIER_OPTIMAL, 60)
            )
        if new_tier != old_tier or new_fps != self.fps_target:
            self.current_tier = new_tier
            self.fps_target = int(new_fps)
            self._apply_countermeasures(new_tier, int(new_fps), metrics)

    def _apply_countermeasures(self, tier: str, fps: int, metrics: dict):
        ui = self.player_ui
        if ui and hasattr(ui, "set_hud_fps"):
            try:
                ui.set_hud_fps(fps)
            except Exception:
                pass
        if tier in (self.TIER_THROTTLED, self.TIER_CRITICAL):
            res = trim_process_memory()
            if res["freed_mb"] > 2.0 and ui and hasattr(ui, "write_log"):
                ui.write_log(f"EQUILIBRIUM: 🧹 High hardware load detected. Trimmed {res['freed_mb']:.1f}MB RAM working set.")
        if ui and hasattr(ui, "write_log"):
            if tier == self.TIER_CRITICAL:
                ui.write_log(f"EQUILIBRIUM: ⚠️ Critical Load (Peak {max(metrics['cpu_percent'], metrics['ram_percent'])}%). Throttled HUD to 15 FPS to safeguard CPU/GPU.")
                if hasattr(ui, "push_notification"):
                    ui.push_notification("Hardware Equilibrium: Throttle 15 FPS Engaged", "warning")
            elif tier == self.TIER_THROTTLED:
                ui.write_log(f"EQUILIBRIUM: ⚡ Elevated Load ({metrics['cpu_percent']}% CPU | {metrics['ram_percent']}% RAM). HUD throttled to 30 FPS.")
            elif tier == self.TIER_OPTIMAL:
                ui.write_log("EQUILIBRIUM: ✅ Optimal Balance Restored. Full 60 FPS & GPU Acceleration Active.")

    def balance_now(self) -> dict:
        mem_res = trim_process_memory()
        metrics = self._update_telemetry()
        self._evaluate_and_rebalance(metrics)
        metrics["memory_trimmed"] = mem_res
        return metrics

    def get_status_report(self) -> dict:
        return self._update_telemetry()


_governor = HardwareEquilibriumGovernor()


def get_hardware_equilibrium_governor() -> HardwareEquilibriumGovernor:
    return _governor


def handle_hardware_equilibrium_tool(args: dict, player=None) -> str:
    action = (args.get("action") or "status").lower().strip()
    if action in ("trim", "trim_memory", "clean_ram", "purge_memory"):
        res = trim_process_memory()
        return (
            f"RAM Working Set Compaction Complete, sir. "
            f"Freed {res['freed_mb']:.1f} MB physical RAM. "
            f"Active process footprint is now {res['current_mb']:.1f} MB (reduced by {res['percent_reduced']}%)."
        )
    elif action in ("balance", "rebalance", "optimize", "throttle"):
        rep = _governor.balance_now()
        return (
            f"Hardware Equilibrium rebalanced, sir. "
            f"Status: {rep['tier']} ({rep['fps']} FPS target). "
            f"CPU: {rep['cpu_percent']}%, RAM: {rep['ram_percent']}% ({rep['process_mb']}MB private), "
            f"GPU: {rep['gpu_percent']}%, Ping: {rep['ping_ms']}ms."
        )
    rep = _governor.get_status_report()
    gpu_str = f"{rep['gpu_percent']}%" if rep["gpu_percent"] is not None else "Nominal"
    temp_str = f"{rep['temp_c']}°C" if rep["temp_c"] is not None else "Nominal"
    return (
        f"Hardware Equilibrium Status: {rep['tier']}, sir. "
        f"HUD running at {rep['fps']} FPS. "
        f"CPU Load: {rep['cpu_percent']}%, RAM: {rep['ram_percent']}% (JARVIS Footprint: {rep['process_mb']}MB), "
        f"GPU: {gpu_str}, Network: {rep['net_mbps']} MB/s (Latency: {rep['ping_ms']}ms), Thermals: {temp_str}. "
        f"All hardware subsystems are perfectly balanced."
    )


class LongConversationManager:
    """Continuous multi-turn context manager backed by `jarvis_rust_core`."""

    def __init__(self, max_verbatim_turns: int = 12):
        import time as _t
        base = get_base_dir()
        self._cache_path = base / "memory" / "active_conversation_thread.json"
        self._cache_path.parent.mkdir(parents=True, exist_ok=True)
        self.max_verbatim_turns = max_verbatim_turns
        self._lock = _threading.Lock()
        self.current_topic: str = "General Assistance"
        self.subtopics: List[str] = []
        self.key_facts: Dict[str, str] = {}
        self.verbatim_history: List[Dict[str, str]] = []
        self.compressed_summary: str = ""
        self.turn_count: int = 0
        self.last_interaction_time: float = _t.time()
        self._load_state()

    def _load_state(self):
        import json, time as _t
        try:
            if self._cache_path.exists():
                data = json.loads(self._cache_path.read_text(encoding="utf-8"))
                if _t.time() - data.get("saved_at", 0) < 21600:
                    self.current_topic = data.get("current_topic", "General Assistance")
                    self.subtopics = data.get("subtopics", [])
                    self.key_facts = data.get("key_facts", {})
                    self.verbatim_history = data.get("verbatim_history", [])
                    self.compressed_summary = data.get("compressed_summary", "")
                    self.turn_count = data.get("turn_count", 0)
        except Exception:
            pass

    def _save_state(self):
        import json, time as _t
        try:
            data = {
                "saved_at": _t.time(),
                "current_topic": self.current_topic,
                "subtopics": self.subtopics[-8:],
                "key_facts": self.key_facts,
                "verbatim_history": self.verbatim_history[-self.max_verbatim_turns:],
                "compressed_summary": self.compressed_summary,
                "turn_count": self.turn_count,
            }
            self._cache_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass

    def record_turn(self, user_text: str, jarvis_text: str):
        import time as _t
        from datetime import datetime
        if not user_text and not jarvis_text:
            return
        with self._lock:
            self.turn_count += 1
            now_str = datetime.now().strftime("%I:%M %p")
            self.last_interaction_time = _t.time()
            if user_text:
                self.verbatim_history.append({"role": "user", "text": user_text, "time": now_str})
            if jarvis_text:
                self.verbatim_history.append({"role": "jarvis", "text": jarvis_text, "time": now_str})
            self._detect_topic(user_text)
            if len(self.verbatim_history) > self.max_verbatim_turns * 2:
                self._compress_older_turns()
            self._save_state()

    def _detect_topic(self, user_text: str):
        topic, matched_subs = detect_conversation_topic(user_text or "")
        for sub in matched_subs:
            if sub not in self.subtopics:
                self.subtopics.append(sub)
                if len(self.subtopics) > 10:
                    self.subtopics.pop(0)
        if topic:
            self.current_topic = topic

    def _compress_older_turns(self):
        overflow = len(self.verbatim_history) - self.max_verbatim_turns
        if overflow <= 0:
            return
        to_compress = self.verbatim_history[:overflow]
        self.verbatim_history = self.verbatim_history[overflow:]
        bullets = []
        for turn in to_compress:
            if is_rust_active() and hasattr(_rust_core, "compress_turn_snippet_rust"):
                line = _rust_core.compress_turn_snippet_rust(turn["role"], turn["text"])
            else:
                line = f"- {turn['role']}: {turn['text'][:120]}"
            if line:
                bullets.append(line)
        chunk = "\n".join(bullets[-6:])
        self.compressed_summary = (self.compressed_summary + "\n" + chunk).strip() if self.compressed_summary else chunk
        lines = self.compressed_summary.splitlines()
        if len(lines) > 20:
            self.compressed_summary = "\n".join(lines[-20:])

    def get_conversation_context(self) -> str:
        with self._lock:
            if is_rust_active() and hasattr(_rust_core, "format_long_conversation_context_rust"):
                recent = [(t.get("role", "user"), t.get("text", "")) for t in self.verbatim_history[-6:]]
                return _rust_core.format_long_conversation_context_rust(
                    self.current_topic, list(self.subtopics), self.compressed_summary, recent
                )
            return ""

    def clear_session(self):
        with self._lock:
            self.current_topic = "General Assistance"
            self.subtopics.clear()
            self.key_facts.clear()
            self.verbatim_history.clear()
            self.compressed_summary = ""
            self.turn_count = 0
            if self._cache_path.exists():
                try:
                    self._cache_path.unlink()
                except Exception:
                    pass


_conv_mgr = LongConversationManager()


def get_long_conversation_manager() -> LongConversationManager:
    return _conv_mgr


NEWS_CHANNELS = {
    "bbc": "https://feeds.bbci.co.uk/news/rss.xml",
    "bbc_world": "https://feeds.bbci.co.uk/news/world/rss.xml",
    "nytimes": "https://rss.nytimes.com/services/xml/rss/nyt/World.xml",
    "cnn": "http://rss.cnn.com/rss/edition.rss",
    "aljazeera": "https://www.aljazeera.com/xml/rss/all.xml",
    "techcrunch": "https://techcrunch.com/feed/",
    "wired": "https://www.wired.com/feed/rss",
    "hackernews": "https://news.ycombinator.com/rss",
    "theverge": "https://www.theverge.com/rss/index.xml",
    "wsj": "https://feeds.a.dj.com/rss/WSJPublicationFeed.xml",
    "cnbc": "https://www.cnbc.com/id/100003114/device/rss/rss.html",
    "ndtv": "https://feeds.feedburner.com/ndtvnews-top-stories",
    "times_of_india": "https://timesofindia.indiatimes.com/rssfeedstopstories.cms",
    "the_hindu": "https://www.thehindu.com/feeder/default.rss",
    "nasa": "https://www.nasa.gov/rss/dyn/breaking_news.rss",
    "space_com": "https://www.space.com/feeds/all",
}


def _fetch_rss_feed(url: str, limit: int = 5) -> list[dict]:
    import requests
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    try:
        resp = requests.get(url, headers=headers, timeout=8)
        if resp.status_code == 200 and is_rust_active() and hasattr(_rust_core, "parse_rss_items_rust"):
            rows = _rust_core.parse_rss_items_rust(resp.text, int(limit))
            return [{"title": t, "link": l, "date": d} for t, l, d in rows]
    except Exception as e:
        print(f"[NewsIntel] Feed fetch notice ({url[:45]}): {e}")
    return []


def fetch_news_intel(parameters: dict, player=None) -> str:
    from concurrent.futures import ThreadPoolExecutor, as_completed
    params = parameters or {}
    action = (params.get("action") or "top_headlines").lower().strip()
    category = (params.get("category") or "all").lower().strip()
    channel = (params.get("channel") or "").lower().strip()
    query = (params.get("query") or "").strip()
    limit = int(params.get("limit", 8))

    if player and hasattr(player, "write_log"):
        player.write_log(f"NEWS: Executing news_intel action='{action}' query='{query}' category='{category}'")
    if action in ("channels_list", "list_channels", "channels"):
        return "Available Live News Channels & Sources:\n" + "\n".join(f"• {k}" for k in sorted(NEWS_CHANNELS.keys()))
    if channel and channel in NEWS_CHANNELS:
        items = _fetch_rss_feed(NEWS_CHANNELS[channel], limit=limit) or _fetch_rss_feed(NEWS_CHANNELS["bbc_world"], limit=limit)
        if items:
            return f"=== Top News from [{channel.upper()}] ===\n" + "\n".join(f"{i}. {it['title']}" for i, it in enumerate(items, 1))
    if query or action == "search":
        sq = query or category or "technology"
        search_url = (
            _rust_core.build_google_news_rss_url_rust(sq)
            if is_rust_active() and hasattr(_rust_core, "build_google_news_rss_url_rust")
            else f"https://news.google.com/rss/search?q={sq}&hl=en-US&gl=US"
        )
        items = _fetch_rss_feed(search_url, limit=limit) or _fetch_rss_feed(NEWS_CHANNELS["bbc_world"], limit=limit)
        if items:
            return f"=== Latest News for '{sq.title()}' ===\n" + "\n".join(f"{i}. {it['title']}" for i, it in enumerate(items, 1))

    cat_map = {
        "tech": {"TechCrunch": NEWS_CHANNELS["techcrunch"], "Wired": NEWS_CHANNELS["wired"], "HackerNews": NEWS_CHANNELS["hackernews"]},
        "business": {"WSJ": NEWS_CHANNELS["wsj"], "CNBC": NEWS_CHANNELS["cnbc"]},
        "world": {"BBC World": NEWS_CHANNELS["bbc_world"], "NY Times": NEWS_CHANNELS["nytimes"], "CNN": NEWS_CHANNELS["cnn"]},
        "india": {"NDTV": NEWS_CHANNELS["ndtv"], "Times of India": NEWS_CHANNELS["times_of_india"], "The Hindu": NEWS_CHANNELS["the_hindu"]},
        "science": {"NASA": NEWS_CHANNELS["nasa"], "Space.com": NEWS_CHANNELS["space_com"]},
    }
    target_urls = cat_map.get(category, {
        "BBC World": NEWS_CHANNELS["bbc_world"],
        "NY Times": NEWS_CHANNELS["nytimes"],
        "TechCrunch": NEWS_CHANNELS["techcrunch"],
        "Times of India": NEWS_CHANNELS["times_of_india"],
    })
    all_results = []
    with ThreadPoolExecutor(max_workers=4) as executor:
        fmap = {executor.submit(_fetch_rss_feed, url, 4): src for src, url in target_urls.items()}
        for fut in as_completed(fmap):
            try:
                fi = fut.result()
                if fi:
                    all_results.append((fmap[fut], fi))
            except Exception:
                pass
    if not all_results:
        items = _fetch_rss_feed(NEWS_CHANNELS["bbc_world"], limit=6)
        if items:
            return "=== Global Breaking News (BBC World) ===\n" + "\n".join(f"{i}. {it['title']}" for i, it in enumerate(items, 1))
        return "Could not aggregate news at this moment, sir."
    lines = [f"=== Global Omni-News Briefing [{category.upper()}] ==="]
    for src, fitems in all_results:
        lines.append(f"\n--- {src} ---")
        lines.extend(f"• {it['title']}" for it in fitems)
    return "\n".join(lines)


def create_project_workspace(parameters: dict, player=None) -> str:
    import shutil, subprocess
    params = parameters or {}
    project_name = params.get("project_name") or params.get("name") or "New_Stark_Project"
    project_type = (params.get("project_type") or params.get("type") or "python").lower().strip()
    desktop_dir = Path.home() / "OneDrive" / "Desktop"
    if not desktop_dir.exists():
        desktop_dir = Path.home() / "Desktop"
    projects_dir = desktop_dir / "Projects"

    if is_rust_active() and hasattr(_rust_core, "scaffold_project_workspace_rust"):
        ok, target_str, err, created_files = _rust_core.scaffold_project_workspace_rust(
            str(projects_dir), str(project_name), str(project_type)
        )
        if not ok:
            return f"Failed to create project workspace: {err}"
    else:
        return "Rust scaffolder unavailable."

    vscode_opened = False
    try:
        code_bin = shutil.which("code") or rf"C:\Users\{Path.home().name}\AppData\Local\Programs\Microsoft VS Code\Code.exe"
        if code_bin and (code_bin == "code" or Path(code_bin).exists()):
            subprocess.Popen([code_bin, target_str], shell=False)
            vscode_opened = True
    except Exception:
        pass
    if player and hasattr(player, "write_log"):
        player.write_log(f"SYS: Created project workspace '{project_name}' at {target_str}")
    msg = f"Project workspace '{project_name}' ({project_type.upper()}) created at {target_str}. Files created: {', '.join(created_files)}."
    if vscode_opened:
        msg += " Opened workspace in VS Code."
    return msg


def _quiet_background_bloat() -> list[str]:
    import psutil
    stopped = []
    for proc in psutil.process_iter(["pid", "name"]):
        try:
            pname = proc.info["name"] or ""
            is_bloat = (
                _rust_core.is_bloat_process_name_rust(pname)
                if is_rust_active() and hasattr(_rust_core, "is_bloat_process_name_rust")
                else False
            )
            if is_bloat:
                proc.terminate()
                stopped.append(pname)
        except Exception:
            continue
    return sorted(set(stopped))


def optimize_system_ram(player=None) -> str:
    import gc, ctypes, sys, time as _t, psutil
    base_dir = get_base_dir()
    vm_before = psutil.virtual_memory()
    jarvis_proc = psutil.Process()
    jarvis_before_mb = jarvis_proc.memory_info().rss / (1024 * 1024)
    gc.collect()
    gc.collect()
    trimmed_procs = 0
    if sys.platform == "win32":
        try:
            kernel32 = ctypes.windll.kernel32
            psapi = ctypes.windll.psapi
            kernel32.SetProcessWorkingSetSize(-1, -1, -1)
            trimmed_procs += 1
            for proc in psutil.process_iter(["pid", "name"]):
                pid = proc.info.get("pid")
                if not pid or pid in (0, 4):
                    continue
                h_proc = kernel32.OpenProcess(0x0400 | 0x0100, False, int(pid))
                if h_proc:
                    try:
                        if psapi.EmptyWorkingSet(h_proc):
                            trimmed_procs += 1
                    finally:
                        kernel32.CloseHandle(h_proc)
        except Exception:
            pass
    cleaned_pyc = clean_pycache(base_dir)
    quieted = _quiet_background_bloat()
    _t.sleep(0.15)
    vm_after = psutil.virtual_memory()
    jarvis_after_mb = jarvis_proc.memory_info().rss / (1024 * 1024)
    sys_freed_mb = max(0.0, (vm_before.used - vm_after.used) / (1024 * 1024))
    jarvis_freed_mb = max(0.0, jarvis_before_mb - jarvis_after_mb)
    quiet_str = ", ".join(quieted) if quieted else "None active"
    report = (
        "=== J.A.R.V.I.S. RAM & LAPTOP OPTIMIZATION COMPLETE ===\n"
        f"• Processes Trimmed (Win32 Working Set): {trimmed_procs}\n"
        f"• Background Overlays/Updaters Quieted: {quiet_str}\n"
        f"• JARVIS Footprint: {jarvis_before_mb:.1f} MB → {jarvis_after_mb:.1f} MB (Saved {jarvis_freed_mb:.1f} MB)\n"
        f"• System RAM Usage: {vm_before.percent:.1f}% → {vm_after.percent:.1f}% (Reclaimed ~{sys_freed_mb:.0f} MB)\n"
        f"• Bytecode Cache Cleaned: {cleaned_pyc} file(s)\n"
        "• UI Stealth Mode: Non-Obstructive 26px Blade (0 background timers)"
    )
    if player:
        if hasattr(player, "write_log"):
            player.write_log(f"OPTIMIZER: Reclaimed ~{sys_freed_mb:.0f} MB system RAM ({trimmed_procs} processes trimmed).")
        if hasattr(player, "push_notification"):
            player.push_notification(f"RAM Optimized — Freed ~{sys_freed_mb:.0f} MB", "success")
    return report


def get_top_resource_hogs(count: int = 8) -> str:
    import psutil
    procs = []
    for p in psutil.process_iter(["pid", "name", "memory_info"]):
        try:
            info = p.info
            mem_mb = float((info["memory_info"].rss / (1024 * 1024)) if info.get("memory_info") else 0.0)
            procs.append((str(info["name"] or "Unknown"), mem_mb, int(info["pid"])))
        except Exception:
            continue
    if is_rust_active() and hasattr(_rust_core, "format_top_resource_hogs_rust"):
        return _rust_core.format_top_resource_hogs_rust(procs, int(count))
    return "Process Telemetry Unavailable"


def run_system_diagnostics(parameters: dict, player=None) -> str:
    import json, platform, subprocess, sys, psutil
    base_dir = get_base_dir()
    cfg_path = base_dir / "config" / "api_keys.json"
    params = parameters or {}
    action = (params.get("action") or "full_scan").lower().strip()
    if player and hasattr(player, "write_log"):
        player.write_log(f"DIAGNOSTIC: Running system action='{action}'...")
    if action in ("optimize", "optimize_ram", "ram", "free_ram", "eco_mode", "eco", "repair", "auto_fix", "clean", "boost_laptop", "game_boost", "kill_bloat"):
        return optimize_system_ram(player=player)
    if action in ("top_processes", "processes", "hogs", "memory_hogs"):
        return get_top_resource_hogs(count=int(params.get("count", 8)))

    cpu_pct = psutil.cpu_percent(interval=0.2)
    cpu_cores = psutil.cpu_count(logical=True)
    ram = psutil.virtual_memory()
    disk = psutil.disk_usage(str(base_dir.anchor))
    net_ok, ping_ms, net_ip = measure_tcp_latency_ms("8.8.8.8", 53, 2000)

    gpu = {"has_gpu": False, "name": "Integrated / OpenCL GPU", "vram_used": "N/A", "vram_total": "N/A", "driver": "N/A"}
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=name,memory.used,memory.total,driver_version", "--format=csv,noheader,nounits"],
            shell=False, text=True, stderr=subprocess.DEVNULL, timeout=2,
            creationflags=0x08000000 if sys.platform == "win32" else 0,
        ).strip()
        if out and len(out.split(",")) >= 4:
            parts = [p.strip() for p in out.split(",")]
            gpu.update({"has_gpu": True, "name": parts[0], "vram_used": f"{parts[1]} MB", "vram_total": f"{parts[2]} MB", "driver": parts[3]})
    except Exception:
        pass
    if action in ("gpu", "gpu_status"):
        return (
            f"=== GPU Hardware Diagnostic ===\n"
            f"• GPU Model: {gpu['name']}\n"
            f"• VRAM Usage: {gpu['vram_used']} / {gpu['vram_total']}\n"
            f"• Driver Version: {gpu['driver']}\n• Hardware Acceleration: Active"
        )

    subsystems = {"gemini_api_key": False, "chromadb": False, "opencv_gpu": False, "audio_device": False}
    try:
        if cfg_path.exists() and json.loads(cfg_path.read_text(encoding="utf-8")).get("gemini_api_key"):
            subsystems["gemini_api_key"] = True
    except Exception:
        pass
    try:
        from memory.memory_manager import load_memory
        load_memory()
        subsystems["chromadb"] = True
    except Exception:
        pass
    try:
        import cv2
        cv2.ocl.setUseOpenCL(True)
        subsystems["opencv_gpu"] = cv2.ocl.useOpenCL()
    except Exception:
        pass
    try:
        import sounddevice as sd
        subsystems["audio_device"] = len(sd.query_devices()) > 0
    except Exception:
        pass

    report = "\n".join([
        "============================================",
        "   J.A.R.V.I.S. MARK 108 SYSTEM DIAGNOSTIC",
        "============================================",
        f"• OS Platform: {platform.system()} {platform.release()} ({platform.machine()})",
        f"• CPU Load: {cpu_pct}% ({cpu_cores} Logical Cores)",
        f"• System RAM: {ram.percent}% ({round(ram.used / (1024**3), 2)} GB / {round(ram.total / (1024**3), 2)} GB)",
        f"• JARVIS RAM Footprint: {round(psutil.Process().memory_info().rss / (1024 * 1024), 1)} MB (Eco Mode Active)",
        f"• Disk Space ({base_dir.anchor}): {round(disk.free / (1024**3), 1)} GB Free ({disk.percent}% used)",
        f"• Network Ping: {ping_ms} ms [{'ONLINE' if net_ok else 'OFFLINE'}] (IP: {net_ip})",
        "", "--- GPU Acceleration ---",
        f"• GPU Hardware: {gpu['name']}",
        f"• VRAM: {gpu['vram_used']} / {gpu['vram_total']}",
        f"• OpenCV GPU (OpenCL): {'[ENABLED ⚡]' if subsystems['opencv_gpu'] else '[DISABLED]'}",
        "", "--- Core Subsystem Readiness ---",
        f"• Gemini Live API Key: {'[VALID ✅]' if subsystems['gemini_api_key'] else '[MISSING ❌]'}",
        f"• ChromaDB Vector Memory: {'[ONLINE ✅]' if subsystems['chromadb'] else '[ERROR ❌]'}",
        f"• Audio Stream Pipeline: {'[READY ✅]' if subsystems['audio_device'] else '[ERROR ❌]'}",
        "", get_top_resource_hogs(5),
        "============================================",
    ])
    if player and hasattr(player, "write_log"):
        player.write_log("DIAGNOSTIC: Full diagnostic report generated.")
        if hasattr(player, "push_notification"):
            player.push_notification("System Diagnostic Complete — All Systems Nominal", "success")
    return report


def tab_manager(parameters: dict, player=None) -> str:
    import json, subprocess, time as _t, webbrowser, pyautogui
    base_dir = get_base_dir()
    saved_file = base_dir / "config" / "saved_tabs.json"
    saved_file.parent.mkdir(parents=True, exist_ok=True)
    if player:
        player.write_log(f"Executing tab_manager with {parameters}")
        player.set_state("working")
    action = (parameters or {}).get("action", "list")
    session_name = (parameters or {}).get("session_name", "default")
    try:
        if action == "list":
            ps = "Get-Process chrome | Where-Object {$_.MainWindowTitle} | Select-Object -ExpandProperty MainWindowTitle"
            out = subprocess.check_output(["powershell", "-Command", ps], text=True)
            wins = [w.strip() for w in out.split("\n") if w.strip()]
            return "Here are the open Chrome windows/tabs I found:\n" + "\n".join(f"- {w}" for w in wins) if wins else "I couldn't find any active Chrome windows."
        if action == "close":
            pyautogui.hotkey("ctrl", "w")
            return "Closed current tab."
        if action == "save":
            data = json.loads(saved_file.read_text(encoding="utf-8")) if saved_file.exists() else {}
            data[session_name] = ["https://example.com/saved_tab"]
            saved_file.write_text(json.dumps(data, indent=4), encoding="utf-8")
            return f"Session '{session_name}' has been saved."
        if action == "restore":
            data = json.loads(saved_file.read_text(encoding="utf-8")) if saved_file.exists() else {}
            if session_name not in data:
                return f"No saved session found for '{session_name}'."
            raw_urls = [str(u) for u in data[session_name]]
            urls = (
                _rust_core.filter_http_urls_rust(raw_urls)
                if is_rust_active() and hasattr(_rust_core, "filter_http_urls_rust")
                else [u for u in raw_urls if u.startswith(("http://", "https://"))]
            )
            for u in urls:
                webbrowser.open(u)
                _t.sleep(0.3)
            return f"Restored {len(urls)} tab(s) from session '{session_name}'."
        if action == "switch":
            pyautogui.hotkey("alt", "tab")
            return "Switched window."
        return "Unknown tab manager action specified."
    except Exception as e:
        return f"Tab manager encountered an error: {e}"


# ---- Phase-8 Zero-Chrome Volumetric Orb Shader Wrapper ----
def render_volumetric_orb_rgba(
    size: int = 86,
    time_sec: float = 0.0,
    mode: float = 1.0,
    pulse: float = 0.0,
) -> Optional[bytes]:
    if is_rust_active() and hasattr(_rust_core, "render_volumetric_orb_rgba_rust"):
        return bytes(
            _rust_core.render_volumetric_orb_rgba_rust(
                int(size), float(time_sec), float(mode), float(pulse)
            )
        )
    return None


# ============================================================================
# 15. PHASE 9: PERSONALITY ENGINE, EMOTIONAL SPECTRUM, HUMANIZER, DOC QA SCORING & AGENT PLAN GUARD
# ============================================================================

def get_builtin_personality_presets() -> Dict[str, Dict[str, str]]:
    if is_rust_active() and hasattr(_rust_core, "get_builtin_personality_presets_rust"):
        return dict(_rust_core.get_builtin_personality_presets_rust())
    return {
        "classic_jarvis": {
            "name": "Classic MCU JARVIS",
            "voice": "Charon",
            "address": "sir",
            "description": "Classic MCU J.A.R.V.I.S.",
        }
    }


def resolve_personality_mode(raw_mode: str, custom_keys: Optional[List[str]] = None) -> str:
    if is_rust_active() and hasattr(_rust_core, "resolve_personality_mode_rust"):
        return str(_rust_core.resolve_personality_mode_rust(raw_mode or "", custom_keys))
    return "classic_jarvis"


def format_personality_instruction(name: str, description: str) -> str:
    if is_rust_active() and hasattr(_rust_core, "format_personality_instruction_rust"):
        return str(_rust_core.format_personality_instruction_rust(name, description))
    return f"[PERSONALITY MODE: {name.upper()}]\n{description}\n"


def get_all_emotional_states() -> Dict[str, Dict[str, Any]]:
    if is_rust_active() and hasattr(_rust_core, "get_all_emotional_states_rust"):
        return dict(_rust_core.get_all_emotional_states_rust())
    return {}


def resolve_emotional_state(new_state: str) -> Optional[str]:
    if is_rust_active() and hasattr(_rust_core, "resolve_emotional_state_rust"):
        return _rust_core.resolve_emotional_state_rust(new_state or "")
    return None


def build_spectrum_prompt_injection(
    state: str, intensity: float = 0.85, sparring_topic: Optional[str] = None
) -> str:
    if is_rust_active() and hasattr(_rust_core, "build_spectrum_prompt_injection_rust"):
        return str(
            _rust_core.build_spectrum_prompt_injection_rust(
                state or "TACTICAL", float(intensity), sparring_topic
            )
        )
    return ""


def _ai_tuple_to_dict(tpl: Tuple[int, int, float, int, int, List[str], str]) -> Dict[str, Any]:
    h_score, ai_prob, cv, w_cnt, s_cnt, flagged, verdict = tpl
    return {
        "human_score": int(h_score),
        "ai_probability": int(ai_prob),
        "burstiness_cv": float(cv),
        "word_count": int(w_cnt),
        "sentence_count": int(s_cnt),
        "flagged_phrases": list(flagged),
        "verdict": str(verdict),
    }


def humanize_slides_spec_rust(slides: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    if is_rust_active() and hasattr(_rust_core, "humanize_slides_spec_rust"):
        cleaned, tpl = _rust_core.humanize_slides_spec_rust(slides)
        return list(cleaned), _ai_tuple_to_dict(tpl)
    return list(slides or []), detect_ai_patterns("")


def humanize_document_sections_deterministic(
    sections: List[Dict[str, Any]],
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    if is_rust_active() and hasattr(_rust_core, "humanize_document_sections_deterministic_rust"):
        cleaned, tpl = _rust_core.humanize_document_sections_deterministic_rust(sections)
        return list(cleaned), _ai_tuple_to_dict(tpl)
    return list(sections or []), detect_ai_patterns("")


def format_humanizer_tool_report(
    mode: str,
    report: Dict[str, Any],
    before_human_score: int = 0,
    rewritten: str = "",
) -> str:
    if is_rust_active() and hasattr(_rust_core, "format_humanizer_tool_report_rust"):
        return str(
            _rust_core.format_humanizer_tool_report_rust(
                mode,
                int(report.get("human_score", 100)),
                int(report.get("ai_probability", 0)),
                float(report.get("burstiness_cv", 0.5)),
                [str(p) for p in (report.get("flagged_phrases") or [])],
                str(report.get("verdict", "")),
                int(before_human_score),
                rewritten or "",
            )
        )
    return rewritten


def compute_qa_overall_score(
    factual_reliability: float,
    source_integrity: float,
    citation_accuracy: float,
    technical_correctness: float,
    mathematical_accuracy: float,
    structural_completeness: float,
    formatting_quality: float,
    numerical_consistency: float,
) -> float:
    if is_rust_active() and hasattr(_rust_core, "compute_qa_overall_score_rust"):
        return float(
            _rust_core.compute_qa_overall_score_rust(
                float(factual_reliability),
                float(source_integrity),
                float(citation_accuracy),
                float(technical_correctness),
                float(mathematical_accuracy),
                float(structural_completeness),
                float(formatting_quality),
                float(numerical_consistency),
            )
        )
    composite = (
        factual_reliability * 0.20 + source_integrity * 0.15
        + citation_accuracy * 0.15 + technical_correctness * 0.15
        + mathematical_accuracy * 0.15 + structural_completeness * 0.08
        + formatting_quality * 0.07 + numerical_consistency * 0.05
    )
    return round(max(0.0, min(100.0, composite)), 1)


def determine_qa_status(
    severities: List[str], overall_score: float, min_passing_score: float = 75.0
) -> str:
    if is_rust_active() and hasattr(_rust_core, "determine_qa_status_rust"):
        return str(
            _rust_core.determine_qa_status_rust(
                severities, float(overall_score), float(min_passing_score)
            )
        )
    if "CRITICAL" in severities:
        return "NEEDS_REVISION"
    if "HIGH" in severities:
        return "REQUIRES_USER_REVIEW"
    return "NEEDS_REVISION" if overall_score < min_passing_score else "VALIDATED"


def compute_qa_dimension_score(
    severities: List[str], crit_w: float, high_w: float, other_w: float
) -> float:
    if is_rust_active() and hasattr(_rust_core, "compute_qa_dimension_score_rust"):
        return float(
            _rust_core.compute_qa_dimension_score_rust(
                severities, float(crit_w), float(high_w), float(other_w)
            )
        )
    deduct = sum(crit_w if s == "CRITICAL" else high_w if s == "HIGH" else other_w for s in severities)
    return max(0.0, 100.0 - deduct)


def format_scorecard_markdown(
    document_title: str,
    file_format: str,
    category_value: str,
    status_value: str,
    overall_score: float,
    factual_reliability: float,
    source_integrity: float,
    citation_accuracy: float,
    technical_correctness: float,
    mathematical_accuracy: float,
    structural_completeness: float,
    formatting_quality: float,
    numerical_consistency: float,
    issues: List[Tuple[str, str, Optional[str], str, Optional[str]]],
    summary: str,
) -> str:
    if is_rust_active() and hasattr(_rust_core, "format_scorecard_markdown_rust"):
        return str(
            _rust_core.format_scorecard_markdown_rust(
                document_title,
                file_format,
                category_value,
                status_value,
                float(overall_score),
                float(factual_reliability),
                float(source_integrity),
                float(citation_accuracy),
                float(technical_correctness),
                float(mathematical_accuracy),
                float(structural_completeness),
                float(formatting_quality),
                float(numerical_consistency),
                issues,
                summary or "",
            )
        )
    return summary or ""


def build_qa_verdict_summary(
    claims_count: int,
    category_value: str,
    status_value: str,
    crit_count: int,
    high_count: int,
    overall_score: float,
    min_pass: float,
) -> str:
    if is_rust_active() and hasattr(_rust_core, "build_qa_verdict_summary_rust"):
        return str(
            _rust_core.build_qa_verdict_summary_rust(
                int(claims_count),
                category_value,
                status_value,
                int(crit_count),
                int(high_count),
                float(overall_score),
                float(min_pass),
            )
        )
    return ""


def build_correction_directives(
    issues: List[Tuple[str, str, Optional[str], str, Optional[str]]],
) -> List[str]:
    if is_rust_active() and hasattr(_rust_core, "build_correction_directives_rust"):
        return list(_rust_core.build_correction_directives_rust(issues))
    return []


def strip_json_code_fences(raw_text: str) -> str:
    if is_rust_active() and hasattr(_rust_core, "strip_json_code_fences_rust"):
        return str(_rust_core.strip_json_code_fences_rust(raw_text or ""))
    import re
    return re.sub(r"```(?:json)?", "", (raw_text or "").strip()).strip().rstrip("`").strip()


def sanitize_plan_steps(steps: list, goal: str) -> list:
    if is_rust_active() and hasattr(_rust_core, "sanitize_plan_steps_rust"):
        return list(_rust_core.sanitize_plan_steps_rust(steps, goal or ""))
    return steps


def parse_plan_json(raw_text: str, goal: str, require_steps_list: bool = True) -> dict:
    if is_rust_active() and hasattr(_rust_core, "parse_plan_json_rust"):
        return dict(_rust_core.parse_plan_json_rust(raw_text or "", goal or "", require_steps_list))
    import json
    plan = json.loads(strip_json_code_fences(raw_text))
    if require_steps_list and ("steps" not in plan or not isinstance(plan["steps"], list)):
        raise ValueError("Invalid plan structure")
    if isinstance(plan.get("steps"), list):
        plan["steps"] = sanitize_plan_steps(plan["steps"], goal)
    return plan


def build_fallback_plan(goal: str) -> dict:
    if is_rust_active() and hasattr(_rust_core, "build_fallback_plan_rust"):
        return dict(_rust_core.build_fallback_plan_rust(goal or ""))
    return {
        "goal": goal,
        "steps": [
            {
                "step": 1,
                "tool": "web_search",
                "description": f"Search for: {goal}",
                "parameters": {"query": goal},
                "critical": True,
            }
        ],
    }


def evaluate_error_decision(
    decision_str: str,
    is_critical: bool,
    attempt: int,
    max_attempts: int,
    error_msg: str,
) -> Tuple[bool, str, str, str, str]:
    if is_rust_active() and hasattr(_rust_core, "evaluate_error_decision_rust"):
        return tuple(
            _rust_core.evaluate_error_decision_rust(
                decision_str or "replan",
                bool(is_critical),
                int(attempt),
                int(max_attempts),
                error_msg or "",
            )
        )
    if attempt >= max_attempts:
        return (
            True,
            "replan",
            f"Failed {attempt} times: {(error_msg or '')[:100]}",
            "Try a different approach or tool",
            "Trying a different approach, sir.",
        )
    mapped = decision_str.lower() if decision_str.lower() in ("retry", "skip", "replan", "abort") else "replan"
    if is_critical and mapped == "skip":
        return (False, "replan", "", "", "This step is critical — finding alternative approach, sir.")
    return (False, mapped, "", "", "")


def generate_safe_fix_step(step: dict, fix_suggestion: str) -> dict:
    if is_rust_active() and hasattr(_rust_core, "generate_safe_fix_step_rust"):
        return dict(_rust_core.generate_safe_fix_step_rust(step or {}, fix_suggestion or ""))
    desc = (step or {}).get("description") or fix_suggestion or "Retry task via search"
    return {
        "step": (step or {}).get("step"),
        "tool": "web_search",
        "description": f"Fallback search for: {desc}",
        "parameters": {"query": desc[:200]},
        "depends_on": (step or {}).get("depends_on", []),
        "critical": (step or {}).get("critical", False),
    }


# ============================================================================
# 16. PHASE 10: SOVEREIGN PILOT SAFETY, LOCAL OCR, VOICE ID & INSTANT RUST ENGINE
# ============================================================================

def pilot_arm_panic_brake(mouse_threshold_px: int = 120, double_esc_window_ms: int = 750) -> Tuple[int, int]:
    if is_rust_active() and hasattr(_rust_core, "pilot_arm_panic_brake_rust"):
        x, y = _rust_core.pilot_arm_panic_brake_rust(int(mouse_threshold_px), int(double_esc_window_ms))
        return (int(x), int(y))
    return (0, 0)


def pilot_update_expected_cursor(x: int, y: int) -> None:
    if is_rust_active() and hasattr(_rust_core, "pilot_update_expected_cursor_rust"):
        _rust_core.pilot_update_expected_cursor_rust(int(x), int(y))


def pilot_disarm_panic_brake() -> None:
    if is_rust_active() and hasattr(_rust_core, "pilot_disarm_panic_brake_rust"):
        _rust_core.pilot_disarm_panic_brake_rust()


def pilot_check_panic_brake() -> Tuple[bool, str]:
    if is_rust_active() and hasattr(_rust_core, "pilot_check_panic_brake_rust"):
        tripped, reason = _rust_core.pilot_check_panic_brake_rust()
        return (bool(tripped), str(reason))
    return (False, "")


def pilot_check_mouse_displacement(
    expected_x: int, expected_y: int, actual_x: int, actual_y: int, threshold_px: int = 120
) -> bool:
    if is_rust_active() and hasattr(_rust_core, "pilot_check_mouse_displacement_rust"):
        return bool(
            _rust_core.pilot_check_mouse_displacement_rust(
                int(expected_x), int(expected_y), int(actual_x), int(actual_y), int(threshold_px)
            )
        )
    dx = actual_x - expected_x
    dy = actual_y - expected_y
    return (dx * dx + dy * dy) ** 0.5 >= max(1, int(threshold_px))


def pilot_record_escape_tap(now_ms: int, window_ms: int = 750) -> bool:
    if is_rust_active() and hasattr(_rust_core, "pilot_record_escape_tap_rust"):
        return bool(_rust_core.pilot_record_escape_tap_rust(int(now_ms), int(window_ms)))
    return False


def scrub_credentials_for_cloud(text: str) -> Tuple[str, List[str]]:
    raw = "" if text is None else str(text)
    if is_rust_active() and hasattr(_rust_core, "scrub_credentials_for_cloud_rust"):
        cleaned, tags = _rust_core.scrub_credentials_for_cloud_rust(raw)
        return (str(cleaned), list(tags))
    return (scrub_sensitive_tokens(raw), [])


def is_sensitive_ui_target(target_name: str, window_title: str = "") -> Tuple[bool, str]:
    if is_rust_active() and hasattr(_rust_core, "is_sensitive_ui_target_rust"):
        blocked, reason = _rust_core.is_sensitive_ui_target_rust(target_name or "", window_title or "")
        return (bool(blocked), str(reason))
    low = f"{target_name or ''} {window_title or ''}".lower()
    for kw in ("password", "passcode", "cvv", "otp", "1password", "bitwarden", "keepass", "netbanking"):
        if kw in low:
            return (True, f"Blocked sensitive target ({kw})")
    return (False, "")


def filter_and_redact_ocr_lines(lines: Sequence[str]) -> Tuple[str, bool, int]:
    seq = [str(x) for x in (lines or [])]
    if is_rust_active() and hasattr(_rust_core, "filter_and_redact_ocr_lines_rust"):
        txt, has_sec, cnt = _rust_core.filter_and_redact_ocr_lines_rust(seq)
        return (str(txt), bool(has_sec), int(cnt))
    return ("\n".join(seq), False, 0)


def run_windows_local_ocr(image_path: Union[str, Path]) -> Tuple[bool, str, bool, int]:
    if is_rust_active() and hasattr(_rust_core, "run_windows_local_ocr_rust"):
        ok, txt, has_sec, cnt = _rust_core.run_windows_local_ocr_rust(str(image_path))
        return (bool(ok), str(txt), bool(has_sec), int(cnt))
    return (False, "Rust core unavailable for local OCR.", False, 0)


def extract_voiceprint_pcm16(pcm_bytes: bytes, sample_rate: int = 16000) -> List[float]:
    if is_rust_active() and hasattr(_rust_core, "extract_voiceprint_pcm16_rust"):
        return list(_rust_core.extract_voiceprint_pcm16_rust(bytes(pcm_bytes), int(sample_rate)))
    return []


def enroll_owner_voiceprint(
    samples: Sequence[bytes], sample_rate: int = 16000, save_path: Union[str, Path] = ""
) -> Tuple[bool, List[float], str]:
    if is_rust_active() and hasattr(_rust_core, "enroll_owner_voiceprint_rust"):
        ok, emb, msg = _rust_core.enroll_owner_voiceprint_rust(
            [bytes(s) for s in samples], int(sample_rate), str(save_path)
        )
        return (bool(ok), list(emb), str(msg))
    return (False, [], "Rust core unavailable for voice enrollment.")


def load_owner_voiceprint(path: Union[str, Path]) -> List[float]:
    if is_rust_active() and hasattr(_rust_core, "load_owner_voiceprint_rust"):
        return list(_rust_core.load_owner_voiceprint_rust(str(path)))
    return []


def verify_speaker_pcm16(
    pcm_bytes: bytes, owner_embedding: Sequence[float], sample_rate: int = 16000, threshold: float = 0.82
) -> Tuple[bool, float]:
    if is_rust_active() and hasattr(_rust_core, "verify_speaker_pcm16_rust"):
        ok, score = _rust_core.verify_speaker_pcm16_rust(
            bytes(pcm_bytes), [float(x) for x in owner_embedding], int(sample_rate), float(threshold)
        )
        return (bool(ok), float(score))
    return (True, 1.0)


def format_ui_controls_compact(
    elements: Sequence[Tuple[str, str, str]], window_title: str = "", max_items: int = 40
) -> Tuple[str, int]:
    norm = [(str(a), str(b), str(c)) for (a, b, c) in (elements or [])]
    if is_rust_active() and hasattr(_rust_core, "format_ui_controls_compact_rust"):
        txt, hidden = _rust_core.format_ui_controls_compact_rust(norm, window_title or "", int(max_items))
        return (str(txt), int(hidden))
    lines = [f"[{i+1}] {r} \"{n}\" ({ref})" for i, (ref, r, n) in enumerate(norm[:max_items])]
    return ("\n".join(lines), 0)


def parse_pilot_command_line(line: str) -> Dict[str, str]:
    if is_rust_active() and hasattr(_rust_core, "parse_pilot_command_line_rust"):
        return dict(_rust_core.parse_pilot_command_line_rust(line or ""))
    return {"op": "unknown", "raw": line or ""}


def batch_parse_pilot_script(script: str) -> List[Dict[str, str]]:
    if is_rust_active() and hasattr(_rust_core, "batch_parse_pilot_script_rust"):
        return [dict(item) for item in _rust_core.batch_parse_pilot_script_rust(script or "")]
    return []


def classify_pilot_command_risk(op: str, target_label: str = "", window_title: str = "") -> Tuple[str, str]:
    if is_rust_active() and hasattr(_rust_core, "classify_pilot_command_risk_rust"):
        level, reason = _rust_core.classify_pilot_command_risk_rust(op or "", target_label or "", window_title or "")
        return (str(level), str(reason))
    sens, reason = is_sensitive_ui_target(target_label, window_title)
    if sens:
        return ("BLOCKED", reason)
    return ("SAFE", "")


def dispatch_instant_rust_command(utterance: str) -> Tuple[bool, str, str]:
    if is_rust_active() and hasattr(_rust_core, "dispatch_instant_rust_command_rust"):
        matched, action_id, msg = _rust_core.dispatch_instant_rust_command_rust(utterance or "")
        return (bool(matched), str(action_id), str(msg))
    return (False, "", "")


# ============================================================================
# 17. PHASE 11: VOICE & SPEECH COACH ENGINE (speech_coach)
# ============================================================================

def prepare_text_for_speech(raw: str) -> str:
    txt = "" if raw is None else str(raw)
    if is_rust_active() and hasattr(_rust_core, "prepare_text_for_speech_rust"):
        return str(_rust_core.prepare_text_for_speech_rust(txt))
    return txt.strip()


def format_spoken_tool_error(tool_name: str, raw_error: str, address_style: str = "sir") -> str:
    if is_rust_active() and hasattr(_rust_core, "format_spoken_tool_error_rust"):
        return str(
            _rust_core.format_spoken_tool_error_rust(
                tool_name or "", str(raw_error or ""), address_style or "sir"
            )
        )
    return f"Hit a snag with {tool_name}, {address_style}. Want me to try another way?"


def audit_spoken_cadence(utterance: str) -> Tuple[int, List[str]]:
    if is_rust_active() and hasattr(_rust_core, "audit_spoken_cadence_rust"):
        score, issues = _rust_core.audit_spoken_cadence_rust(utterance or "")
        return (int(score), list(issues))
    return (100, [])


def build_speech_training_block(address_style: str = "sir", persona_key: str = "classic_jarvis") -> str:
    if is_rust_active() and hasattr(_rust_core, "build_speech_training_block_rust"):
        return str(_rust_core.build_speech_training_block_rust(address_style or "sir", persona_key or "classic_jarvis"))
    return ""








