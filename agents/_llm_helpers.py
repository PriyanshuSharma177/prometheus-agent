"""
PROMETHEUS — Shared LLM helpers

A small utility every agent uses for robust LLM calls:
  - strips ```json fences
  - retries JSON parse failures with an explicit re-prompt
  - returns (data, last_error) so callers can handle gracefully
"""
import json
import re
import time


_FENCE_OPEN = re.compile(r'^```(?:json)?\s*\n?')
_FENCE_CLOSE = re.compile(r'\n?```\s*$')


def strip_fences(text: str) -> str:
    """Remove ```json ... ``` wrappers if the LLM added them."""
    if not text:
        return ""
    text = text.strip()
    text = _FENCE_OPEN.sub("", text)
    text = _FENCE_CLOSE.sub("", text)
    return text.strip()


def parse_first_json_object(text: str) -> dict:
    """Try a few strategies to extract a JSON object from arbitrary text."""
    if not text:
        return {}
    cleaned = strip_fences(text)
    # First try direct parse
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass
    # Try finding the first balanced {...} block
    match = re.search(r'\{.*\}', cleaned, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass
    return {}


def llm_json_call(llm, prompt: str, max_retries: int = 2,
                   inter_retry_delay: float = 0.5) -> tuple[dict, str]:
    """
    Call llm.invoke(prompt), parse JSON, retry once with a stricter prompt
    if parse fails.

    Returns: (data_or_empty_dict, error_message_or_empty_string).

    Callers can decide what to do on failure. No exceptions raised — keeps
    agents resilient.
    """
    if llm is None:
        return {}, "llm not configured"

    last_err = ""
    cur_prompt = prompt
    for attempt in range(max_retries + 1):
        try:
            response = llm.invoke(cur_prompt)
            raw = getattr(response, "content", "") or ""
            data = parse_first_json_object(raw)
            if data:
                return data, ""
            last_err = f"empty/invalid JSON (attempt {attempt+1})"
        except Exception as e:
            last_err = f"{type(e).__name__}: {str(e)[:200]}"

        if attempt < max_retries:
            time.sleep(inter_retry_delay)
            cur_prompt = (
                prompt
                + "\n\nREMINDER: Return ONLY a valid JSON object. "
                  "No markdown fences, no commentary, no leading text. "
                  f"Previous attempt failed: {last_err}"
            )

    return {}, last_err


def llm_text_call(llm, prompt: str, max_retries: int = 2,
                   inter_retry_delay: float = 0.5) -> tuple[str, str]:
    """Same idea but for free-form text responses (Agent 6 uses this)."""
    if llm is None:
        return "", "llm not configured"

    last_err = ""
    for attempt in range(max_retries + 1):
        try:
            response = llm.invoke(prompt)
            raw = getattr(response, "content", "") or ""
            if raw.strip():
                return raw.strip(), ""
            last_err = f"empty response (attempt {attempt+1})"
        except Exception as e:
            last_err = f"{type(e).__name__}: {str(e)[:200]}"
        if attempt < max_retries:
            time.sleep(inter_retry_delay)

    return "", last_err
