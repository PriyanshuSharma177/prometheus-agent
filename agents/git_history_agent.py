"""
PROMETHEUS — Agent 3: Git History

Role: Given an incident time + the files Agent 2 identified as likely involved,
surface commits that may have caused the incident. Rank by:
  1. Touches a file that's in the stack trace or candidate set
  2. Closeness to the incident time
  3. Code-change magnitude (suspicious large changes)

Then the LLM picks the single most suspicious commit.

This is the agent that gives PROMETHEUS its "the bug appeared 2 days ago,
and this file was modified 2 days ago" intelligence.
"""
import json
import re


SUSPICIOUS_COMMIT_PROMPT = """You are reviewing recent commits to identify which one
most likely caused a production incident.

INCIDENT SUMMARY:
{summary}

ERROR CATEGORY: {category}

FILES MENTIONED IN THE ERROR (stack frames + candidate code locations):
{relevant_files}

RECENT COMMITS (newest first, with relevance score):
{commits_list}

Return ONLY JSON (no markdown fences):
{{
  "suspicious_commit_hash": "the short_hash from the list above, or empty string",
  "reasoning": "One sentence citing the specific evidence",
  "confidence": "high | medium | low"
}}

A commit is suspicious when:
- It touched files in the relevant files list
- It was made shortly before the incident
- Its message suggests changes to functionality that broke

If no commit looks suspicious, return empty string for suspicious_commit_hash."""


def _strip_fences(text: str) -> str:
    text = text.strip()
    text = re.sub(r'^```(?:json)?\s*\n?', '', text)
    text = re.sub(r'\n?```\s*$', '', text)
    return text.strip()


def _relevant_files_from_state(state: dict) -> set[str]:
    """Collect files that appeared in either the stack frames or the candidates."""
    files = set()
    parsed = state.get("parsed_error") or {}

    # Stack frames
    for frame in (parsed.get("stack_frames") or []):
        f = frame.get("file") or ""
        if f:
            # Use basename so partial OCR'd paths still match
            files.add(f.split("/")[-1])
            files.add(f)

    # Generic file references the parser found
    for f in (parsed.get("file_references") or []):
        files.add(f.split("/")[-1])
        files.add(f)

    # Candidate code locations from Agent 2
    for c in (state.get("code_candidates") or []):
        fn = c.get("filename") or ""
        if fn:
            files.add(fn)
            files.add(fn.split("/")[-1])

    return {f for f in files if f}


def _commit_relevance_score(commit: dict, relevant_files: set[str],
                            incident_ts: int) -> float:
    """
    Score how relevant a commit is to the incident.
    Higher = more suspicious.
    """
    # File overlap (weighted heavily)
    file_score = 0.0
    for f in commit.get("files_changed") or []:
        basename = f.split("/")[-1] if isinstance(f, str) else ""
        if f in relevant_files or basename in relevant_files:
            file_score += 1.0
        # Partial match for OCR'd paths
        elif any(basename == rf.split("/")[-1] for rf in relevant_files if isinstance(rf, str)):
            file_score += 0.5

    # Time proximity (commits closer to incident are more suspicious)
    # Max 1.0 if within 1h, decreasing to 0 over 168h (1 week)
    commit_ts = commit.get("timestamp") or 0
    delta_hours = abs(incident_ts - commit_ts) / 3600 if commit_ts else 9999
    time_score = max(0.0, 1.0 - delta_hours / 168) if delta_hours < 168 else 0

    # Magnitude (large diffs are slightly more suspicious)
    changes = commit.get("insertions", 0) + commit.get("deletions", 0)
    magnitude_score = min(1.0, changes / 500)

    return file_score * 2.0 + time_score * 1.5 + magnitude_score * 0.3


def make_git_history_agent(git_retriever, llm=None):
    """Factory. Builds the Agent 3 function with deps captured."""

    def agent(state: dict) -> dict:
        log = []
        errors_out = []

        if git_retriever is None:
            return {
                "agent_log": ["agent_3: skipped — no git retriever"],
                "errors": ["agent_3: git retriever not configured"],
                "commit_candidates": [],
                "suspicious_commit": None,
            }

        incident_ts = int(state.get("incident_time") or 0)
        hours_back = float(state.get("hours_back") or 72)

        if not incident_ts:
            return {
                "agent_log": ["agent_3: skipped — no incident time"],
                "commit_candidates": [],
                "suspicious_commit": None,
            }

        # ---- 3a: pull commits in window ----
        try:
            commits = git_retriever.commits_in_window(incident_ts,
                                                        hours_before=hours_back)
        except Exception as e:
            return {
                "agent_log": [f"agent_3: git query failed"],
                "errors": [f"agent_3: git query failed — {e}"],
                "commit_candidates": [],
                "suspicious_commit": None,
            }

        log.append(f"agent_3: {len(commits)} commits in {hours_back}h window")

        if not commits:
            return {
                "agent_log": log + ["agent_3: nothing to rank"],
                "commit_candidates": [],
                "suspicious_commit": None,
            }

        # ---- 3b: rank by relevance ----
        relevant_files = _relevant_files_from_state(state)
        log.append(f"agent_3: {len(relevant_files)} relevant files from prior agents")

        scored = []
        for c in commits:
            data = {
                "short_hash": c.short_hash,
                "author": c.author,
                "date_str": c.date_str,
                "timestamp": c.timestamp,
                "summary": c.summary,
                "files_changed": c.files_changed,
                "num_files": c.num_files,
                "insertions": c.insertions,
                "deletions": c.deletions,
            }
            score = _commit_relevance_score(data, relevant_files, incident_ts)
            data["relevance_score"] = round(score, 3)
            scored.append(data)

        scored.sort(key=lambda c: c["relevance_score"], reverse=True)
        top_candidates = scored[:8]
        log.append(f"agent_3: top relevance scores: "
                   f"{[c['relevance_score'] for c in top_candidates[:3]]}")

        # ---- 3c: LLM picks suspicious commit ----
        suspicious = None
        if llm is not None and top_candidates:
            try:
                commits_text = "\n".join(
                    f"  {c['short_hash']} | rel={c['relevance_score']} | "
                    f"{c['date_str'][:10]} | {c['author']} | "
                    f"+{c['insertions']}/-{c['deletions']} | "
                    f"files: {', '.join(c['files_changed'][:4])}\n"
                    f"     summary: {c['summary'][:90]}"
                    for c in top_candidates[:8]
                )
                files_text = ", ".join(list(relevant_files)[:10]) or "(none identified)"

                prompt = SUSPICIOUS_COMMIT_PROMPT.format(
                    summary=state.get("error_summary", "(no summary)"),
                    category=state.get("error_category", "unknown"),
                    relevant_files=files_text,
                    commits_list=commits_text,
                )
                response = llm.invoke(prompt)
                data = json.loads(_strip_fences(response.content))
                picked_hash = data.get("suspicious_commit_hash", "")
                if picked_hash:
                    suspicious = next((c for c in top_candidates
                                        if c["short_hash"].startswith(picked_hash)
                                        or picked_hash.startswith(c["short_hash"])),
                                       None)
                    if suspicious:
                        suspicious["reasoning"] = data.get("reasoning", "")
                        suspicious["confidence"] = data.get("confidence", "medium")
                        log.append(f"agent_3: LLM flagged {suspicious['short_hash']} "
                                   f"({suspicious['confidence']})")
                    else:
                        log.append(f"agent_3: LLM pick '{picked_hash}' not in candidates")
                else:
                    log.append("agent_3: LLM found no suspicious commit")
            except Exception as e:
                errors_out.append(f"agent_3: LLM ranking failed — {e}")
                # Fall back to highest relevance score
                suspicious = top_candidates[0] if top_candidates else None

        # If no LLM, surface the top-scored as a candidate
        if suspicious is None and top_candidates and top_candidates[0]["relevance_score"] > 0:
            suspicious = top_candidates[0]
            suspicious["reasoning"] = "(top relevance score, no LLM judgment)"
            suspicious["confidence"] = "medium"
            log.append(f"agent_3: fallback pick by score: {suspicious['short_hash']}")

        return {
            "commit_candidates": top_candidates,
            "suspicious_commit": suspicious,
            "agent_log": log,
            "errors": errors_out,
        }

    return agent
