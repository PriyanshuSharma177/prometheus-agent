"""
PROMETHEUS — Agent 5: Fix Suggestion

Role: Combine findings from Agents 1-4 to propose a specific code fix:
  - WHICH file and lines to change
  - WHAT kind of change (null check, exception handling, config, revert, etc.)
  - The actual proposed diff in unified format
  - WHY this fix solves the issue (cites evidence from prior agents)

Inputs (from state): parsed_error, most_likely_function, code_candidates,
                      suspicious_commit, similar_incidents, so_solutions
Output (to state): suggested_fix (dict)
"""
import json
import re


FIX_PROMPT = """You are PROMETHEUS, proposing a code fix for a production incident.
Combine evidence from all prior agents into one concrete fix proposal.

INCIDENT
  Summary: {summary}
  Category: {category}
  Severity: {severity}

PARSED ERROR
  Type: {error_type}
  Message: {error_msg}
  Stack frames: {stack_frames}

MOST LIKELY CULPRIT (from Agent 2)
  Function: {culprit_name}
  Location: {culprit_location}
  Code:
{culprit_code}

SUSPICIOUS COMMIT (from Agent 3)
{suspicious_commit_info}

HOW SIMILAR PAST INCIDENTS WERE RESOLVED (from Agent 4)
{past_resolutions}

STACK OVERFLOW ACCEPTED ANSWERS (from Agent 4)
{so_solutions}

FIX TYPE TAXONOMY (pick the most specific one that applies):
  - add_null_check: error is KeyError, AttributeError on NoneType, IndexError,
                    or any "missing field / no such key" failure. Fix is a
                    guard with .get(), `if x is None`, or `if key in dict`.
  - add_exception_handling: error from external call (network, DB, file IO),
                            third-party API, retryable operation. Fix is try/except
                            with logging or retry.
  - add_validation: bad/malformed input from user, request, env var, or upstream
                    service. Fix is to check input shape/type/value before using.
  - change_config: pool size too small, timeout too short, missing env var,
                   feature flag wrong, threshold wrong. Fix is in config, not code.
  - revert_commit: a recent commit (especially the suspicious one above) clearly
                   broke things and the simplest fix is rolling it back.
  - other: refactor, dependency upgrade, multi-file change, or it doesn't fit
           cleanly into the above.

DECISION GUIDE:
  KeyError, AttributeError on None  →  add_null_check
  ConnectionError, TimeoutError      →  add_exception_handling
  ValueError on malformed input      →  add_validation
  OOM, pool exhausted, rate limit    →  change_config
  Started right after a commit       →  revert_commit (especially if other clues are weak)

Return ONLY JSON (no markdown fences) with this exact schema:
{{
  "fix_type": "add_null_check | add_exception_handling | change_config | revert_commit | add_validation | other",
  "target_file": "exact filename from the culprit info",
  "target_line_start": <integer line number>,
  "target_line_end": <integer line number>,
  "proposed_diff": "unified diff showing the change (use --- a/ and +++ b/ headers)",
  "explanation": "2-3 sentences on why this fix solves the issue, citing specific evidence",
  "confidence": "high | medium | low",
  "alternative_approaches": ["other valid options"]
}}

The proposed_diff MUST use the actual culprit code above as the starting point.
Make the smallest change that addresses the root cause."""


def _strip_fences(text: str) -> str:
    text = text.strip()
    text = re.sub(r'^```(?:json)?\s*\n?', '', text)
    text = re.sub(r'\n?```\s*$', '', text)
    return text.strip()


def make_fix_suggestion_agent(llm=None):
    """Factory."""

    def agent(state: dict) -> dict:
        log = []
        errors_out = []

        if llm is None:
            return {
                "agent_log": ["agent_5: skipped — no LLM"],
                "suggested_fix": {},
            }

        # Gather context from prior agents
        parsed = state.get("parsed_error") or {}
        candidates = state.get("code_candidates") or []
        culprit_name = state.get("most_likely_function") or ""
        culprit = next(
            (c for c in candidates if c["symbol_name"] == culprit_name),
            candidates[0] if candidates else None,
        )

        if not culprit:
            return {
                "agent_log": ["agent_5: skipped — no culprit code"],
                "suggested_fix": {},
            }

        # Format the prompt context
        stack_frames_text = "\n".join(
            f"    {f.get('file', '?')}:{f.get('line', '?')} in {f.get('function', '?')}"
            for f in (parsed.get("stack_frames") or [])[:3]
        ) or "    (none)"

        suspicious = state.get("suspicious_commit")
        if suspicious:
            suspicious_info = (
                f"  Hash: {suspicious['short_hash']}\n"
                f"  Author: {suspicious['author']} on {suspicious['date_str'][:10]}\n"
                f"  Changes: +{suspicious['insertions']}/-{suspicious['deletions']}\n"
                f"  Files: {', '.join(suspicious['files_changed'][:4])}\n"
                f"  Summary: {suspicious['summary'][:120]}\n"
                f"  Why suspicious: {suspicious.get('reasoning', '(no reasoning)')}"
            )
        else:
            suspicious_info = "  (no suspicious commit identified)"

        past_resolutions = "\n".join(
            f"  - {i['company']} {i['date']} ({i['root_cause_type']}): "
            f"{i['resolution'][:150]}"
            for i in (state.get("similar_incidents") or [])[:3]
        ) or "  (no similar past incidents)"

        so_solutions = "\n".join(
            f"  - {s['title'][:80]}\n      answer: {s['answer_preview'][:200]}"
            for s in (state.get("so_solutions") or [])[:2]
        ) or "  (no SO solutions cached)"

        prompt = FIX_PROMPT.format(
            summary=state.get("error_summary", "(no summary)"),
            category=state.get("error_category", "unknown"),
            severity=state.get("error_severity", "medium"),
            error_type=parsed.get("error_type", "(unknown)"),
            error_msg=str(parsed.get("error_message", ""))[:150],
            stack_frames=stack_frames_text,
            culprit_name=culprit_name or culprit["symbol_name"],
            culprit_location=f"{culprit['filename']}:"
                              f"{culprit['start_line']}-{culprit['end_line']}",
            culprit_code=culprit["code"][:1200],
            suspicious_commit_info=suspicious_info,
            past_resolutions=past_resolutions,
            so_solutions=so_solutions,
        )

        try:
            response = llm.invoke(prompt)
            data = json.loads(_strip_fences(response.content))

            # Validate required fields
            required = ["fix_type", "target_file", "proposed_diff",
                        "explanation", "confidence"]
            missing = [k for k in required if not data.get(k)]
            if missing:
                errors_out.append(f"agent_5: LLM output missing fields: {missing}")

            log.append(
                f"agent_5: proposed {data.get('fix_type', 'unknown')} fix "
                f"({data.get('confidence', '?')}) for {data.get('target_file', '?')}"
            )

            return {
                "suggested_fix": data,
                "agent_log": log,
                "errors": errors_out,
            }
        except json.JSONDecodeError as e:
            errors_out.append(f"agent_5: JSON parse failed — {e}")
            log.append("agent_5: fallback to no fix")
        except Exception as e:
            errors_out.append(f"agent_5: LLM call failed — {e}")
            log.append("agent_5: LLM unavailable")

        return {
            "suggested_fix": {},
            "agent_log": log,
            "errors": errors_out,
        }

    return agent
