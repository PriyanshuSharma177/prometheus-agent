"""
PROMETHEUS — Evaluator

Runs each TestCase through the full 6-agent workflow and scores the output
against the case's ground truth.

Scoring criteria (each contributes to overall_score):
  - category_match     (binary)    weight 20
  - severity_match     (binary)    weight 10
  - file_keyword_found (binary)    weight 25  — was the right file in candidates?
  - fix_type_match     (binary)    weight 20  — was the proposed fix appropriate?
  - postmortem_quality (binary)    weight 25  — does postmortem mention expected keywords?

overall_score = sum of matched weights, scaled to 0-100.
"""
import time
from dataclasses import dataclass, field, asdict
from typing import Optional

from evaluation.test_cases import TestCase


@dataclass
class CaseResult:
    """The outcome of running PROMETHEUS on one test case."""
    case_id: str
    case_name: str
    duration_seconds: float = 0.0

    # Raw agent outputs
    detected_category: str = ""
    detected_severity: str = ""
    candidate_files: list[str] = field(default_factory=list)
    suggested_fix_type: str = ""
    postmortem_excerpt: str = ""

    # Scoring per criterion
    category_match: bool = False
    severity_match: bool = False
    file_keyword_found: bool = False
    fix_type_match: bool = False
    postmortem_quality: bool = False

    # Final score 0-100
    overall_score: int = 0

    # Errors during execution
    errors: list[str] = field(default_factory=list)

    def to_dict(self):
        return asdict(self)


# Score weights
WEIGHTS = {
    "category_match": 20,
    "severity_match": 10,
    "file_keyword_found": 25,
    "fix_type_match": 20,
    "postmortem_quality": 25,
}


def score_case(case: TestCase, workflow_result: dict) -> CaseResult:
    """Compare a workflow result to the case's ground truth."""
    result = CaseResult(
        case_id=case.id,
        case_name=case.name,
        duration_seconds=workflow_result.get("_duration_seconds", 0),
        errors=list(workflow_result.get("errors", [])),
    )

    # Pull agent outputs from state
    result.detected_category = workflow_result.get("error_category", "")
    result.detected_severity = workflow_result.get("error_severity", "")

    candidates = workflow_result.get("code_candidates") or []
    result.candidate_files = [c.get("filename", "") for c in candidates]

    fix = workflow_result.get("suggested_fix") or {}
    result.suggested_fix_type = fix.get("fix_type", "")

    postmortem = workflow_result.get("postmortem_markdown") or ""
    result.postmortem_excerpt = postmortem[:400]

    # ---- Score each criterion ----
    if case.expected_category and result.detected_category:
        result.category_match = (
            case.expected_category.lower() == result.detected_category.lower()
        )

    if case.expected_severity and result.detected_severity:
        result.severity_match = (
            case.expected_severity.lower() == result.detected_severity.lower()
        )

    if case.expected_file_keywords:
        result.file_keyword_found = any(
            any(kw.lower() in f.lower() for f in result.candidate_files)
            for kw in case.expected_file_keywords
        )
    else:
        # No file expectation — graceful pass
        result.file_keyword_found = True

    if case.expected_fix_types:
        result.fix_type_match = (
            result.suggested_fix_type.lower() in
            [t.lower() for t in case.expected_fix_types]
        )

    if case.expected_postmortem_keywords and postmortem:
        pm_lower = postmortem.lower()
        result.postmortem_quality = any(
            kw.lower() in pm_lower for kw in case.expected_postmortem_keywords
        )

    # ---- Compute overall_score ----
    total_weight = 0
    earned = 0
    for crit, weight in WEIGHTS.items():
        total_weight += weight
        if getattr(result, crit):
            earned += weight
    result.overall_score = round((earned / total_weight) * 100)

    return result


class Evaluator:
    """Runs the test suite end-to-end."""

    def __init__(self, workflow):
        self.workflow = workflow

    def run_case(self, case: TestCase) -> CaseResult:
        """Run a single test case through the workflow."""
        image_bytes = None
        if case.image_path:
            try:
                from pathlib import Path
                image_bytes = Path(case.image_path).read_bytes()
            except Exception:
                pass

        incident_time = int(time.time())
        if case.incident_time_offset_hours:
            incident_time -= int(case.incident_time_offset_hours * 3600)

        try:
            workflow_result = self.workflow.run(
                error_text=case.input_text,
                image_bytes=image_bytes,
                incident_time=incident_time,
            )
        except Exception as e:
            r = CaseResult(case_id=case.id, case_name=case.name)
            r.errors = [f"workflow crashed: {e}"]
            return r

        return score_case(case, workflow_result)

    def run_all(self, cases: list[TestCase],
                 on_progress=None) -> list[CaseResult]:
        """Run every case. on_progress(i, total, case_id) called between cases."""
        results = []
        for i, case in enumerate(cases, 1):
            if on_progress:
                on_progress(i, len(cases), case.id)
            results.append(self.run_case(case))
        return results


def summarize(results: list[CaseResult]) -> dict:
    """Aggregate metrics across all results."""
    if not results:
        return {"n": 0}
    n = len(results)
    return {
        "n": n,
        "avg_overall_score": round(
            sum(r.overall_score for r in results) / n, 1
        ),
        "category_accuracy": round(
            sum(1 for r in results if r.category_match) / n * 100, 1
        ),
        "severity_accuracy": round(
            sum(1 for r in results if r.severity_match) / n * 100, 1
        ),
        "file_recall": round(
            sum(1 for r in results if r.file_keyword_found) / n * 100, 1
        ),
        "fix_relevance": round(
            sum(1 for r in results if r.fix_type_match) / n * 100, 1
        ),
        "postmortem_quality": round(
            sum(1 for r in results if r.postmortem_quality) / n * 100, 1
        ),
        "avg_latency_s": round(
            sum(r.duration_seconds for r in results) / n, 2
        ),
        "n_with_errors": sum(1 for r in results if r.errors),
    }
