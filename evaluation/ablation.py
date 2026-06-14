"""
PROMETHEUS — Ablation Study

Runs the test suite under different configurations to measure each
component's contribution. Standard ML rigor — you can quote the deltas in
an interview ("removing the postmortem RAG dropped fix relevance by X%").

Modes:
  - full:         baseline (everything enabled)
  - no_llm:       skip all LLM steps; retrieval + regex only
  - no_postmortem: disable the past-incident RAG
  - no_so:        disable the Stack Overflow RAG
  - no_git:       disable the git history agent
"""
from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class AblationConfig:
    name: str
    description: str
    use_llm: bool = True
    use_postmortem_rag: bool = True
    use_so_rag: bool = True
    use_git_rag: bool = True


ABLATION_MODES = [
    AblationConfig(
        name="full",
        description="Full pipeline — all 4 RAGs + LLM (baseline)",
    ),
    AblationConfig(
        name="no_llm",
        description="No LLM (retrieval + regex only)",
        use_llm=False,
    ),
    AblationConfig(
        name="no_postmortem",
        description="No incident history RAG",
        use_postmortem_rag=False,
    ),
    AblationConfig(
        name="no_so",
        description="No Stack Overflow RAG",
        use_so_rag=False,
    ),
    AblationConfig(
        name="no_git",
        description="No git history RAG (Agent 3 disabled)",
        use_git_rag=False,
    ),
]


@dataclass
class AblationResult:
    """Result for one ablation mode."""
    config_name: str
    description: str
    summary: dict = field(default_factory=dict)
    delta_from_baseline: dict = field(default_factory=dict)

    def to_dict(self):
        return asdict(self)


def run_ablation_for_config(
    config: AblationConfig,
    test_cases: list,
    code_retriever,
    git_retriever,
    postmortem_retriever,
    stackoverflow_retriever,
    llm,
    on_progress=None,
    inter_case_delay: float = 0.0,
) -> dict:
    """Build a workflow for this config and run the suite. Returns summary dict.

    inter_case_delay: seconds between cases (used to avoid LLM rate limits).
    """
    import time
    from agents.workflow import PrometheusWorkflow
    from evaluation.evaluator import Evaluator, summarize

    # Conditionally disable components
    wf = PrometheusWorkflow(
        code_retriever=code_retriever,
        git_retriever=git_retriever if config.use_git_rag else None,
        postmortem_retriever=postmortem_retriever if config.use_postmortem_rag else None,
        stackoverflow_retriever=stackoverflow_retriever if config.use_so_rag else None,
        llm=llm if config.use_llm else None,
    )
    wf.build()
    ev = Evaluator(wf)

    # Manual loop so we can sleep between cases
    results = []
    for i, case in enumerate(test_cases, 1):
        if on_progress:
            on_progress(config.name, i, len(test_cases), case.id)
        results.append(ev.run_case(case))
        if inter_case_delay > 0 and i < len(test_cases):
            time.sleep(inter_case_delay)

    return {
        "summary": summarize(results),
        "results": [r.to_dict() for r in results],
    }


def compute_deltas(baseline: dict, variant: dict) -> dict:
    """For each numeric metric, compute variant - baseline."""
    deltas = {}
    for key in ["avg_overall_score", "category_accuracy", "severity_accuracy",
                "file_recall", "fix_relevance", "postmortem_quality",
                "avg_latency_s"]:
        b = baseline.get(key, 0)
        v = variant.get(key, 0)
        try:
            deltas[key] = round(v - b, 2)
        except TypeError:
            deltas[key] = 0
    return deltas
