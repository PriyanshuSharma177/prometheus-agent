"""
PROMETHEUS — Agent 1: Error Parser

Role: Take raw input (text and/or screenshot) and produce a structured,
classified error description that downstream agents can reason over.

Steps:
  1. If image present, run OCR (or Vision later)
  2. Run regex-based error parser (Week 5's cv.error_parser)
  3. Use the LLM to classify and summarize
  4. Return updates to the shared state

This is a factory pattern — `make_error_parser_agent(llm)` returns the
agent function. LangGraph nodes can't take dependencies directly, so we
inject them via closure.
"""
import json
import re
from typing import Optional


CLASSIFICATION_PROMPT = """You are reviewing a production error. Classify it using
the criteria below.

ERROR TEXT:
{error_text}

ALREADY-PARSED STRUCTURE:
{parsed_structure}

SEVERITY CRITERIA (apply strictly):
  - "high": user-facing outage, money/auth/payment broken, data loss risk,
            checkout/login blocked, traceback in critical path, 5xx errors,
            >1% users affected, words like "users blocked", "production down"
  - "medium": degraded experience, single feature broken, background job failing,
              edge case crashes, intermittent error, CI broken, dev workflow
              affected but production still serving
  - "low": warning/info only, deprecated code paths, dev-only failure,
           recoverable error with retries, no production impact

CATEGORY CRITERIA:
  - code_bug: error in application code (KeyError, AttributeError, TypeError, etc)
  - config_change: a config/env change caused it (env var, feature flag, config file)
  - infra_failure: hardware/network/disk/OS-level failure
  - capacity: out-of-memory, connection pool exhausted, rate limit, OOM, timeout
              from load
  - dependency_failure: third-party API/DB/cache down
  - human_error: manual operation (wrong deploy, accidental delete, etc)
  - unknown: not enough evidence

Return ONLY a JSON object (no markdown fences, no commentary) with this schema:
{{
  "category": "config_change | code_bug | infra_failure | capacity | dependency_failure | human_error | unknown",
  "summary": "One clear sentence describing what happened",
  "severity": "high | medium | low",
  "confidence": "high | medium | low"
}}"""


def _strip_fences(text: str) -> str:
    text = text.strip()
    text = re.sub(r'^```(?:json)?\s*\n?', '', text)
    text = re.sub(r'\n?```\s*$', '', text)
    return text.strip()


def make_error_parser_agent(llm=None):
    """Factory. Returns a LangGraph node function with llm captured in closure."""

    def agent(state: dict) -> dict:
        raw_text = state.get("raw_error_text", "") or ""
        image_bytes = state.get("image_bytes")
        use_ocr = state.get("use_ocr", True)
        log = []
        errors_out = []
        ocr_text = ""

        # ---- Stage 1a: OCR if image present ----
        if image_bytes and use_ocr:
            try:
                from cv.ocr_engine import extract_text
                ocr_result = extract_text(image_bytes)
                ocr_text = ocr_result.joined_text
                log.append(
                    f"agent_1: OCR extracted {len(ocr_result.blocks)} blocks"
                )
            except Exception as e:
                errors_out.append(f"agent_1: OCR failed — {e}")
                log.append("agent_1: OCR skipped")

        combined_text = "\n".join(t for t in (raw_text, ocr_text) if t).strip()

        if not combined_text:
            errors_out.append("agent_1: no input text and no image")
            return {
                "agent_log": log + ["agent_1: aborted — no input"],
                "errors": errors_out,
                "ocr_text": "",
                "parsed_error": {},
                "error_summary": "",
                "error_category": "unknown",
                "error_severity": "low",
            }

        # ---- Stage 1b: regex parse ----
        try:
            from cv.error_parser import parse_error
            parsed = parse_error(combined_text).to_dict()
            log.append(
                f"agent_1: parsed — type={parsed.get('error_type') or 'unknown'}, "
                f"frames={len(parsed.get('stack_frames') or [])}"
            )
        except Exception as e:
            parsed = {}
            errors_out.append(f"agent_1: regex parse failed — {e}")

        # ---- Stage 1c: LLM classification ----
        category = "unknown"
        summary = parsed.get("error_message") or combined_text[:120]
        severity = "medium"

        if llm is not None:
            try:
                prompt = CLASSIFICATION_PROMPT.format(
                    error_text=combined_text[:1500],
                    parsed_structure=json.dumps({
                        "error_type": parsed.get("error_type", ""),
                        "stack_frames": (parsed.get("stack_frames") or [])[:3],
                        "http_codes": parsed.get("http_codes", []),
                    }, indent=2),
                )
                response = llm.invoke(prompt)
                data = json.loads(_strip_fences(response.content))
                category = data.get("category", "unknown")
                summary = data.get("summary", summary)
                severity = data.get("severity", severity)
                log.append(f"agent_1: LLM classified as {category} ({severity})")
            except json.JSONDecodeError as e:
                errors_out.append(f"agent_1: LLM JSON parse failed — {e}")
                log.append("agent_1: LLM classify failed")
            except Exception as e:
                errors_out.append(f"agent_1: LLM call failed — {e}")
                log.append("agent_1: LLM unavailable")
        else:
            log.append("agent_1: LLM skipped (none provided)")

        return {
            "ocr_text": ocr_text,
            "parsed_error": parsed,
            "error_summary": summary,
            "error_category": category,
            "error_severity": severity,
            "agent_log": log,
            "errors": errors_out,
        }

    return agent
