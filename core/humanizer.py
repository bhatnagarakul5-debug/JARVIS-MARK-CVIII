"""
core/humanizer.py — Thin shim delegating AI-detector scoring, watermark scrubbing,
and structured slide/document humanization to `jarvis_rust_core`.
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

from core.ai_client import generate_text_with_retry
from core.rust_bridge import (
    detect_ai_patterns as _detect_ai_rust,
    format_humanizer_tool_report,
    humanize_document_sections_deterministic,
    humanize_slides_spec_rust,
    scrub_ai_watermarks as _scrub_rust,
)


def detect_ai_patterns(text: str) -> Dict[str, Any]:
    return _detect_ai_rust(text or "")


def scrub_ai_watermarks(text: str) -> str:
    if not text or not isinstance(text, str):
        return text or ""
    return _scrub_rust(text)


def humanize_text(
    text: str,
    use_llm: bool = True,
    tone: str = "natural_academic",
    player=None,
) -> Tuple[str, Dict[str, Any]]:
    if not text or not text.strip():
        return "", detect_ai_patterns("")

    scrubbed = scrub_ai_watermarks(text)
    initial_metrics = detect_ai_patterns(scrubbed)

    if not use_llm or initial_metrics["word_count"] < 28:
        return scrubbed, initial_metrics

    if player and hasattr(player, "write_log"):
        player.write_log("HUMANIZER // REWRITING FOR HIGH BURSTINESS & AI-DETECTOR BYPASS...")

    prompt = (
        f"Rewrite the following text so it reads 100% like an authentic, sharp human writer ({tone} tone) "
        f"and completely bypasses AI detectors (Turnitin, GPTZero, Originality.ai).\n\n"
        f"STRICT LINGUISTIC RULES:\n"
        f"1. HIGH BURSTINESS: Dramatically vary sentence lengths. Mix short, punchy 5-to-8 word sentences "
        f"right next to longer 22-to-34 word sentences with natural clauses.\n"
        f"2. BANNED AI WORDS (NEVER USE): delve, tapestry, testament, underscore, pivotal, paramount, "
        f"crucial, multifaceted, nuanced, realm, beacon, foster, harness, leverage, utilize, moreover, "
        f"furthermore, consequently, subsequently, meticulous, seamless, robust, comprehensive, in conclusion, "
        f"it is important to note, ever-evolving.\n"
        f"3. Write with direct active voice, concrete specifics, and natural human flow. Do NOT use em-dashes (—).\n"
        f"4. Preserve 100% of the factual accuracy, numbers, formulas, and core meaning.\n"
        f"5. Return ONLY the rewritten text without any intro or commentary.\n\n"
        f"TEXT TO HUMANIZE:\n{scrubbed}"
    )

    try:
        rewritten = generate_text_with_retry(prompt, temperature=0.82)
        if rewritten and len(rewritten.strip()) > len(scrubbed) * 0.45:
            rewritten = scrub_ai_watermarks(rewritten.strip())
            final_metrics = detect_ai_patterns(rewritten)
            if final_metrics["human_score"] >= initial_metrics["human_score"]:
                return rewritten, final_metrics
    except Exception:
        pass

    return scrubbed, initial_metrics


def humanize_document_sections(
    sections: List[Dict[str, Any]], use_llm: bool = False
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    if not use_llm:
        return humanize_document_sections_deterministic(sections)

    all_text_parts = []
    cleaned_sections = []
    for sec in sections or []:
        new_sec = dict(sec)
        if new_sec.get("heading"):
            new_sec["heading"] = scrub_ai_watermarks(str(new_sec["heading"]))
        if new_sec.get("content"):
            h_content, _ = humanize_text(str(new_sec["content"]), use_llm=True)
            new_sec["content"] = h_content
            all_text_parts.append(h_content)
        if new_sec.get("callout"):
            h_call = scrub_ai_watermarks(str(new_sec["callout"]))
            new_sec["callout"] = h_call
            all_text_parts.append(h_call)
        if new_sec.get("bullets") and isinstance(new_sec["bullets"], list):
            new_bullets = [scrub_ai_watermarks(str(b)) for b in new_sec["bullets"]]
            new_sec["bullets"] = new_bullets
            all_text_parts.extend(new_bullets)
        cleaned_sections.append(new_sec)

    return cleaned_sections, detect_ai_patterns("\n".join(all_text_parts))


def humanize_slides_spec(
    slides: List[Dict[str, Any]],
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    return humanize_slides_spec_rust(slides)


def humanizer_tool(parameters: dict, player=None) -> str:
    params = parameters or {}
    action = (params.get("action") or "humanize").lower().strip()
    raw_text = (params.get("text") or params.get("content") or "").strip()
    file_path = (params.get("file_path") or "").strip()
    tone = (params.get("tone") or "natural_academic").strip()

    if file_path and not raw_text:
        from pathlib import Path
        p = Path(file_path).expanduser()
        if p.exists() and p.is_file():
            try:
                raw_text = p.read_text(encoding="utf-8", errors="replace")
            except Exception as e:
                return f"Could not read file {file_path}: {e}"

    if not raw_text:
        return "Please provide text or a file path to scan or humanize, sir."

    if action in ("detect", "scan", "check", "score"):
        rep = detect_ai_patterns(raw_text)
        if player and hasattr(player, "write_log"):
            player.write_log(f"HUMAN DETECTOR // SCORE: {rep['human_score']}% HUMAN ({rep['verdict']})")
        return format_humanizer_tool_report("detect", rep)

    before_rep = detect_ai_patterns(raw_text)
    rewritten, after_rep = humanize_text(raw_text, use_llm=True, tone=tone, player=player)

    if player and hasattr(player, "write_log"):
        player.write_log(
            f"HUMANIZER // {before_rep['human_score']}% -> {after_rep['human_score']}% HUMAN ({after_rep['verdict']})"
        )

    return format_humanizer_tool_report(
        "humanize", after_rep, before_human_score=before_rep["human_score"], rewritten=rewritten
    )
