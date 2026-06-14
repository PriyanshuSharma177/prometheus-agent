"""
PROMETHEUS — Shared Agent State

The TypedDict every agent reads and writes. Each agent in the LangGraph
workflow takes this state, does its work, and returns a partial dict that
LangGraph merges back in.

Fields annotated with `add` are accumulated (lists concatenated). All others
are replaced when an agent writes to them.

This is the contract Month 3's six agents share.
"""
from operator import add
from typing import Annotated, Any, Optional, TypedDict


class PrometheusState(TypedDict, total=False):
    """
    Shared state object that flows through the agent graph.
    `total=False` makes every field optional — agents only populate what
    they're responsible for.
    """

    # ---- Inputs (set once at invoke time) ----
    raw_error_text: str
    image_bytes: Optional[bytes]
    incident_time: int               # unix timestamp
    hours_back: float
    use_ocr: bool
    use_vision: bool

    # ---- Agent 1 (Error Parser) outputs ----
    ocr_text: str
    parsed_error: dict               # output of cv.error_parser.parse_error
    error_summary: str               # one-line summary
    error_category: str              # config_change | code_bug | infra | etc
    error_severity: str              # high | medium | low

    # ---- Agent 2 (Code Traversal) outputs ----
    code_candidates: list[dict]      # top-ranked relevant code chunks
    call_graph: list[dict]           # [{caller: ..., callee: ...}, ...]
    most_likely_function: str        # the agent's best-guess culprit

    # ---- Agent 3 (Git History) — Week 10 ----
    commit_candidates: list[dict]
    suspicious_commit: Optional[dict]

    # ---- Agent 4 (Similar Incidents) — Week 10 ----
    similar_incidents: list[dict]
    so_solutions: list[dict]

    # ---- Agent 5 (Fix Suggestion) — Week 11 ----
    suggested_fix: dict

    # ---- Agent 6 (Postmortem Writer) — Week 11 ----
    postmortem_markdown: str

    # ---- Accumulators (each agent appends) ----
    agent_log: Annotated[list[str], add]
    errors: Annotated[list[str], add]

    # ---- Per-agent raw outputs for debugging ----
    agent_outputs: dict
