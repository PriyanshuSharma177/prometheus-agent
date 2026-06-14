"""
PROMETHEUS — Agent 2: Code Traversal

Role: Given a parsed error, find the functions in the codebase most likely
responsible. Goes beyond simple RAG by traversing the call graph — finding
not just matching functions but the functions that call/are called by them.

Steps:
  1. Build a precise query from Agent 1's parsed error
  2. Run codebase RAG for initial candidates
  3. For each stack frame, additionally search by filename
  4. Construct a rough call-graph: which candidates reference each other
  5. Use the LLM to rank the most-likely culprit

This is what later lets Agent 5 (Fix Suggestion) propose patches at the
right location.
"""
import json
import re


CULPRIT_PROMPT = """You are reviewing candidate functions to identify the most likely
culprit for a production error.

ERROR SUMMARY:
{error_summary}

ERROR CATEGORY: {error_category}

PARSED STACK FRAMES:
{stack_frames}

CANDIDATE FUNCTIONS (top-ranked by semantic similarity):
{candidates}

CALL-GRAPH HINTS:
{call_graph_hints}

Return ONLY JSON (no fences):
{{
  "most_likely_function": "symbol_name from the candidates list",
  "reasoning": "One-sentence reason citing evidence",
  "confidence": "high | medium | low"
}}

Pick the candidate that BEST matches the stack frames and error category.
If the stack frames point at a specific file/function, prefer candidates
in that file."""


def _build_query(state: dict) -> str:
    """Construct a focused search query from parsed error."""
    parts = []
    parsed = state.get("parsed_error") or {}
    summary = state.get("error_summary", "")

    if parsed.get("error_type"):
        parts.append(parsed["error_type"])
    if parsed.get("error_message"):
        parts.append(str(parsed["error_message"])[:120])

    # Add function names from stack frames (deepest first - the actual fault)
    frames = parsed.get("stack_frames") or []
    fn_names = [f.get("function") for f in frames if f.get("function")]
    parts.extend(fn_names[-3:])   # last 3 frames are usually most relevant

    if not parts and summary:
        parts.append(summary[:200])

    return " ".join(parts)[:400]


def _trace_call_graph(candidates: list, all_candidates_by_name: dict) -> list[dict]:
    """
    Find which candidates reference each other by name.
    Returns a list of {caller, callee} dicts.
    """
    edges = []
    names = {c["symbol_name"].split(".")[-1] for c in all_candidates_by_name.values()}

    for c in candidates:
        code = c.get("code", "")
        caller_name = c["symbol_name"]
        # Look for function calls of other candidates in the body
        for fn_name in names:
            if fn_name == caller_name.split(".")[-1]:
                continue
            # Match `fn_name(` or `.fn_name(` to reduce false positives
            if re.search(rf'\b{re.escape(fn_name)}\s*\(', code):
                edges.append({"caller": caller_name, "callee": fn_name})
    return edges[:20]   # cap to keep state small


def make_code_traversal_agent(code_retriever, llm=None,
                                top_k_initial: int = 8):
    """Factory."""

    def agent(state: dict) -> dict:
        log = []
        errors_out = []

        if code_retriever is None:
            return {
                "agent_log": ["agent_2: skipped — no code retriever"],
                "errors": ["agent_2: code retriever not configured"],
                "code_candidates": [],
                "call_graph": [],
                "most_likely_function": "",
            }

        # ---- Stage 2a: build query ----
        query = _build_query(state)
        if not query:
            return {
                "agent_log": ["agent_2: skipped — no query material"],
                "code_candidates": [],
                "call_graph": [],
                "most_likely_function": "",
            }

        # ---- Stage 2b: semantic search ----
        try:
            semantic = code_retriever.search(query, top_k=top_k_initial)
        except Exception as e:
            return {
                "agent_log": ["agent_2: semantic search failed"],
                "errors": [f"agent_2: semantic search failed — {e}"],
                "code_candidates": [],
                "call_graph": [],
                "most_likely_function": "",
            }

        # ---- Stage 2c: stack-frame-targeted search ----
        frame_hits = []
        parsed = state.get("parsed_error") or {}
        for frame in (parsed.get("stack_frames") or [])[:4]:
            fn_name = frame.get("function") or ""
            filename = frame.get("file") or ""
            # Filename can be partial — use just the basename for search
            search_term = " ".join(filter(None, [fn_name, filename.split("/")[-1]]))
            if not search_term:
                continue
            try:
                hits = code_retriever.search(search_term, top_k=3)
                frame_hits.extend(hits)
            except Exception:
                continue

        # ---- Stage 2d: dedupe + merge ----
        all_by_id = {}
        for r in list(semantic) + list(frame_hits):
            key = f"{r.filename}::{r.symbol_name}"
            if key not in all_by_id:
                all_by_id[key] = r

        ranked = sorted(all_by_id.values(),
                         key=lambda r: r.similarity, reverse=True)[:8]

        candidates = [
            {
                "symbol_name": r.symbol_name,
                "symbol_type": r.symbol_type,
                "filename": r.filename,
                "start_line": r.start_line,
                "end_line": r.end_line,
                "similarity": r.similarity,
                "code": r.code[:800],
            }
            for r in ranked
        ]
        log.append(f"agent_2: {len(candidates)} candidates "
                   f"({len(semantic)} semantic + {len(frame_hits)} stack-frame)")

        # ---- Stage 2e: call-graph hints ----
        by_name = {c["symbol_name"]: c for c in candidates}
        call_graph = _trace_call_graph(candidates, by_name)
        log.append(f"agent_2: {len(call_graph)} call-graph edges")

        # ---- Stage 2f: LLM picks most likely culprit ----
        most_likely = candidates[0]["symbol_name"] if candidates else ""
        if llm is not None and candidates:
            try:
                stack_text = json.dumps(
                    [{"file": f.get("file"), "line": f.get("line"),
                      "function": f.get("function")}
                     for f in (parsed.get("stack_frames") or [])[:5]],
                    indent=2,
                )
                cand_text = "\n".join(
                    f"  - {c['symbol_name']} ({c['filename']}:{c['start_line']}) "
                    f"sim={c['similarity']}"
                    for c in candidates[:8]
                )
                cg_text = "\n".join(
                    f"  - {e['caller']} -> {e['callee']}"
                    for e in call_graph[:10]
                ) or "  (no edges found)"

                prompt = CULPRIT_PROMPT.format(
                    error_summary=state.get("error_summary", "(no summary)"),
                    error_category=state.get("error_category", "unknown"),
                    stack_frames=stack_text,
                    candidates=cand_text,
                    call_graph_hints=cg_text,
                )
                response = llm.invoke(prompt)
                content = response.content.strip()
                content = re.sub(r'^```(?:json)?\s*\n?', '', content)
                content = re.sub(r'\n?```\s*$', '', content)
                data = json.loads(content)
                picked = data.get("most_likely_function", "")
                if picked and any(c["symbol_name"] == picked for c in candidates):
                    most_likely = picked
                    log.append(f"agent_2: LLM picked '{picked}' ({data.get('confidence')})")
                else:
                    log.append("agent_2: LLM pick not in candidates, kept top-similarity")
            except Exception as e:
                errors_out.append(f"agent_2: LLM ranking failed — {e}")

        return {
            "code_candidates": candidates,
            "call_graph": call_graph,
            "most_likely_function": most_likely,
            "agent_log": log,
            "errors": errors_out,
        }

    return agent
