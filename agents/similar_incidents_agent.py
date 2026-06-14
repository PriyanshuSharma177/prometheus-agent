"""
PROMETHEUS — Agent 4: Similar Incidents (Duplicate Detection)

Role: Search both the past incident postmortem database and the cached
Stack Overflow knowledge base for matches to the current incident. Use
the LLM to identify the strongest pattern match.

This agent answers: "Have we (or anyone else) seen this kind of failure before?"
It's the agent that lets PROMETHEUS say "this is the same pattern as Cloudflare's
BGP outage of 2022" or "the SO community has a known fix for this."

Inputs from state: error_summary, error_category, parsed_error
Outputs to state: similar_incidents, so_solutions
"""
import json
import re


PATTERN_MATCH_PROMPT = """You are reviewing potential matches to a current production
incident. Pick the strongest pattern match from each source.

CURRENT INCIDENT:
  Summary: {summary}
  Category: {category}
  Error type: {error_type}

PAST INCIDENTS FROM POSTMORTEM DATABASE:
{incidents_block}

STACK OVERFLOW SOLUTIONS:
{so_block}

Return ONLY JSON (no fences):
{{
  "best_incident_id": "incident_id from the past incidents list, or empty",
  "best_so_question_id": question_id_from_the_so_list_as_integer_or_zero,
  "pattern_explanation": "One sentence on the matching pattern",
  "confidence": "high | medium | low"
}}

A strong match shares: failure category, affected component type, or sequence
of events. If nothing is a real match, return empty/zero values."""


def _strip_fences(text: str) -> str:
    text = text.strip()
    text = re.sub(r'^```(?:json)?\s*\n?', '', text)
    text = re.sub(r'\n?```\s*$', '', text)
    return text.strip()


def _build_query(state: dict) -> str:
    """Compose a search query from the prior agents' outputs."""
    parts = []
    parsed = state.get("parsed_error") or {}
    if state.get("error_summary"):
        parts.append(state["error_summary"][:150])
    if parsed.get("error_type"):
        parts.append(parsed["error_type"])
    if parsed.get("error_message"):
        parts.append(str(parsed["error_message"])[:80])
    return " ".join(parts)[:300]


def make_similar_incidents_agent(postmortem_retriever=None,
                                   stackoverflow_retriever=None,
                                   llm=None,
                                   top_k_incidents: int = 5,
                                   top_k_so: int = 5):
    """Factory."""

    def agent(state: dict) -> dict:
        log = []
        errors_out = []

        query = _build_query(state)
        if not query:
            return {
                "agent_log": ["agent_4: skipped — no query material"],
                "similar_incidents": [],
                "so_solutions": [],
            }

        # ---- 4a: postmortem search ----
        incidents = []
        if postmortem_retriever is not None:
            try:
                results = postmortem_retriever.search(query, top_k=top_k_incidents)
                incidents = [
                    {
                        "incident_id": m.incident_id,
                        "company": m.company,
                        "date": m.date,
                        "root_cause_type": m.root_cause_type,
                        "root_cause_summary": m.root_cause_summary,
                        "resolution": m.resolution,
                        "similarity": m.similarity,
                        "source_url": m.source_url,
                    }
                    for m in results
                ]
                log.append(f"agent_4: {len(incidents)} postmortem matches")
            except Exception as e:
                errors_out.append(f"agent_4: postmortem search failed — {e}")
        else:
            log.append("agent_4: postmortem retriever not configured")

        # ---- 4b: stack overflow search ----
        so_results = []
        if stackoverflow_retriever is not None:
            try:
                results = stackoverflow_retriever.search(
                    query, top_k=top_k_so, auto_fetch=False,
                )
                so_results = [
                    {
                        "question_id": m.question_id,
                        "title": m.title,
                        "question_score": m.question_score,
                        "answer_score": m.answer_score,
                        "answer_preview": m.answer_preview,
                        "tags": m.tags,
                        "link": m.link,
                        "similarity": m.similarity,
                    }
                    for m in results
                ]
                log.append(f"agent_4: {len(so_results)} SO matches")
            except Exception as e:
                errors_out.append(f"agent_4: SO search failed — {e}")
        else:
            log.append("agent_4: SO retriever not configured")

        # ---- 4c: LLM picks best pattern matches ----
        if llm is not None and (incidents or so_results):
            try:
                incidents_text = "\n".join(
                    f"  - id={i['incident_id']} | sim={i['similarity']} | "
                    f"{i['company']} {i['date']} ({i['root_cause_type']})\n"
                    f"      cause: {i['root_cause_summary'][:120]}"
                    for i in incidents[:5]
                ) or "  (no postmortem matches)"

                so_text = "\n".join(
                    f"  - question_id={s['question_id']} | sim={s['similarity']} | "
                    f"A↑{s['answer_score']} | {s['title'][:80]}"
                    for s in so_results[:5]
                ) or "  (no SO matches)"

                prompt = PATTERN_MATCH_PROMPT.format(
                    summary=state.get("error_summary", "(no summary)"),
                    category=state.get("error_category", "unknown"),
                    error_type=(state.get("parsed_error") or {}).get("error_type",
                                                                       "unknown"),
                    incidents_block=incidents_text,
                    so_block=so_text,
                )
                response = llm.invoke(prompt)
                data = json.loads(_strip_fences(response.content))
                best_inc_id = data.get("best_incident_id", "") or ""
                best_so_qid = data.get("best_so_question_id", 0) or 0

                # Reorder lists to put LLM's pick first
                if best_inc_id:
                    incidents = sorted(
                        incidents,
                        key=lambda i: 0 if i["incident_id"] == best_inc_id else 1,
                    )
                    if incidents and incidents[0]["incident_id"] == best_inc_id:
                        incidents[0]["pattern_match"] = True
                        incidents[0]["pattern_reason"] = data.get(
                            "pattern_explanation", ""
                        )

                if best_so_qid:
                    try:
                        best_so_qid = int(best_so_qid)
                    except (TypeError, ValueError):
                        best_so_qid = 0
                    if best_so_qid:
                        so_results = sorted(
                            so_results,
                            key=lambda s: 0 if s["question_id"] == best_so_qid else 1,
                        )
                        if so_results and so_results[0]["question_id"] == best_so_qid:
                            so_results[0]["pattern_match"] = True

                log.append(f"agent_4: LLM pattern match "
                           f"({data.get('confidence', 'medium')})")
            except Exception as e:
                errors_out.append(f"agent_4: LLM pattern match failed — {e}")

        return {
            "similar_incidents": incidents,
            "so_solutions": so_results,
            "agent_log": log,
            "errors": errors_out,
        }

    return agent
