import json
import re
import sys
from pathlib import Path
from enum import Enum
from google import genai
from google.genai import types

from core.rust_bridge import (
    evaluate_error_decision,
    generate_safe_fix_step,
    strip_json_code_fences,
)


def get_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


BASE_DIR        = get_base_dir()
API_CONFIG_PATH = BASE_DIR / "config" / "api_keys.json"


class ErrorDecision(Enum):
    RETRY  = "retry"
    SKIP   = "skip"
    REPLAN = "replan"
    ABORT  = "abort"


ERROR_ANALYST_PROMPT = """You are the error recovery module of J.A.R.V.I.S. Mark 108.

A task step has failed. Analyze the error and decide what to do.

DECISIONS:
- retry   : Transient error (network timeout, temporary file lock, race condition).
- skip    : This step is not critical and the task can succeed without it.
- replan  : The approach was wrong. A different tool or method should be tried.
- abort   : The task is fundamentally impossible or unsafe to continue.

Return ONLY valid JSON:
{
  "decision": "retry|skip|replan|abort",
  "reason": "why it failed",
  "fix_suggestion": "what to try instead (for replan)",
  "max_retries": 1,
  "user_message": "Short message to tell the user (max 15 words)"
}
"""


def _get_api_key() -> str:
    with open(API_CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f).get("gemini_api_key", "")


def analyze_error(
    step: dict,
    error: str,
    attempt: int = 1,
    max_attempts: int = 2
) -> dict:
    forced, decision_val, reason_ov, fix_ov, user_ov = evaluate_error_decision(
        "replan", bool(step.get("critical", False)), attempt, max_attempts, error
    )
    if forced:
        print(f"[ErrorHandler] ⚠️ Max attempts reached for step {step.get('step')} — forcing replan")
        return {
            "decision":       ErrorDecision.REPLAN,
            "reason":         reason_ov,
            "fix_suggestion": fix_ov,
            "max_retries":    0,
            "user_message":   user_ov,
        }

    prompt = f"""Failed step:
Tool: {step.get('tool')}
Description: {step.get('description')}
Parameters: {json.dumps(step.get('parameters', {}), indent=2)}
Critical: {step.get('critical', False)}

Error:
{error[:500]}

Attempt number: {attempt}"""

    try:
        client = genai.Client(api_key=_get_api_key())
        response = client.models.generate_content(
            model="gemini-2.5-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(system_instruction=ERROR_ANALYST_PROMPT),
        )
        text = strip_json_code_fences(response.text or "")
        result = json.loads(text)
        decision_str = result.get("decision", "replan")
        _, mapped_val, _, _, crit_msg = evaluate_error_decision(
            decision_str, bool(step.get("critical", False)), attempt, max_attempts, error
        )
        result["decision"] = ErrorDecision(mapped_val)
        if crit_msg:
            result["user_message"] = crit_msg

        print(f"[ErrorHandler] Decision: {result['decision'].value} — {result.get('reason', '')}")
        return result

    except Exception as e:
        print(f"[ErrorHandler] ⚠️ Analysis failed: {e} — defaulting to replan")
        return {
            "decision":       ErrorDecision.REPLAN,
            "reason":         str(e),
            "fix_suggestion": "Try alternative approach",
            "max_retries":    1,
            "user_message":   "Encountered an issue, adjusting approach, sir.",
        }


def generate_fix(step: dict, error: str, fix_suggestion: str) -> dict:
    """Generates a safe replacement step using existing structured tools."""
    return generate_safe_fix_step(step, fix_suggestion)
