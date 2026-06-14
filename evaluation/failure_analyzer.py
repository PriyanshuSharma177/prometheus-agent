"""
PROMETHEUS — Failure Analyzer

Looks at evaluation results, classifies the failure modes, and points at
the specific component that needs work.

Failure modes:
  - category_misclassification — Agent 1 prompt issue
  - severity_misjudgment       — Agent 1 severity criteria too vague
  - retrieval_miss             — Agent 2 RAG didn't surface right files
  - wrong_fix_type             — Agent 5 prompt issue
  - postmortem_omission        — Agent 6 didn't mention key terms

For each failure, produce:
  - failure_mode (the category above)
  - blamed_agent (which agent is responsible)
  - suggested_action (what the next iteration should do)
"""
import json
from collections import Counter
from dataclasses import dataclass, field, asdict
from pathlib import Path


FAILURE_MODE_BLAME = {
    "category_misclassification": ("Agent 1 (Error Parser)",
                                     "Improve category criteria in CLASSIFICATION_PROMPT, "
                                     "add few-shot examples"),
    "severity_misjudgment":         ("Agent 1 (Error Parser)",
                                     "Add explicit severity examples for each level"),
    "retrieval_miss":               ("Agent 2 (Code Traversal)",
                                     "Increase top_k_initial, improve query construction, "
                                     "consider re-indexing with larger chunks"),
    "wrong_fix_type":               ("Agent 5 (Fix Suggestion)",
                                     "Add fix_type taxonomy examples to FIX_PROMPT"),
    "postmortem_omission":          ("Agent 6 (Postmortem Writer)",
                                     "Strengthen POSTMORTEM_PROMPT to require domain terms"),
}


@dataclass
class FailureAnalysis:
    case_id: str
    case_name: str
    overall_score: int
    failure_modes: list[str] = field(default_factory=list)
    blamed_agents: list[str] = field(default_factory=list)
    suggested_actions: list[str] = field(default_factory=list)
    runtime_error: bool = False

    def to_dict(self):
        return asdict(self)


def analyze_case(result: dict) -> FailureAnalysis:
    """Classify the failure modes for a single case result."""
    fa = FailureAnalysis(
        case_id=result["case_id"],
        case_name=result.get("case_name", ""),
        overall_score=result["overall_score"],
    )

    if result.get("errors"):
        fa.runtime_error = True
        fa.failure_modes.append("runtime_error")
        fa.blamed_agents.append("workflow")
        fa.suggested_actions.append("Check the error message; usually an LLM "
                                      "JSON parse or retriever miss")

    if not result.get("category_match", True):
        fa.failure_modes.append("category_misclassification")

    if not result.get("severity_match", True):
        fa.failure_modes.append("severity_misjudgment")

    if not result.get("file_keyword_found", True):
        fa.failure_modes.append("retrieval_miss")

    if not result.get("fix_type_match", True):
        fa.failure_modes.append("wrong_fix_type")

    if not result.get("postmortem_quality", True):
        fa.failure_modes.append("postmortem_omission")

    # Map failure modes to blamed agents and actions
    seen_agents = set()
    seen_actions = set()
    for mode in fa.failure_modes:
        if mode in FAILURE_MODE_BLAME:
            agent, action = FAILURE_MODE_BLAME[mode]
            if agent not in seen_agents:
                fa.blamed_agents.append(agent)
                seen_agents.add(agent)
            if action not in seen_actions:
                fa.suggested_actions.append(action)
                seen_actions.add(action)

    return fa


@dataclass
class AggregateFailureReport:
    n_cases: int = 0
    n_passed: int = 0       # score >= 80
    n_partial: int = 0      # score 50-79
    n_failed: int = 0       # score < 50
    failure_mode_counts: dict = field(default_factory=dict)
    blamed_agent_counts: dict = field(default_factory=dict)
    top_blamed_agent: str = ""
    top_failure_mode: str = ""
    per_case: list[dict] = field(default_factory=list)

    def to_dict(self):
        return asdict(self)


def analyze_results(results: list[dict]) -> AggregateFailureReport:
    """Analyze every result, aggregate failure modes."""
    report = AggregateFailureReport(n_cases=len(results))
    all_modes = []
    all_agents = []

    for r in results:
        if r["overall_score"] >= 80:
            report.n_passed += 1
        elif r["overall_score"] >= 50:
            report.n_partial += 1
        else:
            report.n_failed += 1

        case_analysis = analyze_case(r)
        all_modes.extend(case_analysis.failure_modes)
        all_agents.extend(case_analysis.blamed_agents)
        report.per_case.append(case_analysis.to_dict())

    mode_counts = Counter(all_modes)
    agent_counts = Counter(all_agents)
    report.failure_mode_counts = dict(mode_counts)
    report.blamed_agent_counts = dict(agent_counts)
    report.top_failure_mode = mode_counts.most_common(1)[0][0] if mode_counts else ""
    report.top_blamed_agent = agent_counts.most_common(1)[0][0] if agent_counts else ""
    return report


def analyze_from_file(json_path: Path) -> AggregateFailureReport:
    data = json.loads(Path(json_path).read_text(encoding="utf-8"))
    return analyze_results(data.get("results", []))
