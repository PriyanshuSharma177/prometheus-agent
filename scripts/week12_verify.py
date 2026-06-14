"""
PROMETHEUS — Week 12 Deliverable Check

Verifies the evaluation framework is in place.
Month 3 ends here.

Usage:
    python scripts/week12_verify.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


PASS = "[PASS]"
FAIL = "[FAIL]"


def check(label, condition, fix=""):
    print(f"  {PASS if condition else FAIL}  {label}")
    if not condition and fix:
        print(f"          fix: {fix}")
    return condition


def main():
    print("\n" + "=" * 60)
    print("  PROMETHEUS — Week 12 Verification")
    print("=" * 60 + "\n")

    all_pass = True

    print("Evaluation framework files:")
    files = [
        "evaluation/__init__.py",
        "evaluation/test_cases.py",
        "evaluation/evaluator.py",
        "evaluation/reporter.py",
        "scripts/run_evaluation.py",
        "ui/pages/9_Evaluation.py",
    ]
    for f in files:
        all_pass &= check(f"  {f}", Path(f).is_file())

    # Test case loader
    print("\nTest case loader:")
    try:
        from evaluation.test_cases import get_test_cases, get_test_case, TestCase
        cases = get_test_cases()
        all_pass &= check(f"  loaded {len(cases)} test cases", len(cases) >= 5)
        first = cases[0] if cases else None
        all_pass &= check("  TestCase has ground truth fields",
                          bool(first and first.expected_category))
        # Lookup by id
        all_pass &= check("  get_test_case lookup works",
                          get_test_case(cases[0].id) is not None if cases else False)
    except Exception as e:
        all_pass = False
        check(f"  Import error: {e}", False)

    # Evaluator
    print("\nEvaluator:")
    try:
        from evaluation.evaluator import (
            Evaluator, CaseResult, score_case, summarize, WEIGHTS,
        )
        all_pass &= check("  imports work", True)
        all_pass &= check("  WEIGHTS sum to 100",
                          sum(WEIGHTS.values()) == 100)
        # Scoring smoke test
        from evaluation.test_cases import get_test_cases
        case = get_test_cases()[0]
        fake_result = {
            "_duration_seconds": 1.5,
            "error_category": case.expected_category,
            "error_severity": case.expected_severity,
            "code_candidates": [{"filename": f"{case.expected_file_keywords[0]}.py"}] if case.expected_file_keywords else [],
            "suggested_fix": {"fix_type": case.expected_fix_types[0]} if case.expected_fix_types else {},
            "postmortem_markdown": (" ".join(case.expected_postmortem_keywords)
                                     if case.expected_postmortem_keywords else ""),
        }
        scored = score_case(case, fake_result)
        all_pass &= check(f"  perfect-input scores {scored.overall_score}/100",
                          scored.overall_score >= 90)
        # Aggregate
        agg = summarize([scored])
        all_pass &= check("  summarize() returns metrics",
                          "avg_overall_score" in agg)
    except Exception as e:
        all_pass = False
        check(f"  Evaluator error: {e}", False)

    # Reporter
    print("\nReporter:")
    try:
        from evaluation.reporter import render_markdown, write_reports
        all_pass &= check("  imports work", True)
        # Render smoke test
        from evaluation.evaluator import CaseResult, summarize
        r = CaseResult(case_id="x", case_name="x", overall_score=80,
                        category_match=True, file_keyword_found=True)
        md = render_markdown([r], summarize([r]))
        all_pass &= check("  markdown contains aggregate metrics",
                          "Aggregate Metrics" in md and "Per-Case Results" in md)
    except Exception as e:
        all_pass = False
        check(f"  Reporter error: {e}", False)

    # Full workflow available
    print("\nWorkflow dependency:")
    try:
        from agents.workflow import PrometheusWorkflow
        wf = PrometheusWorkflow()
        wf.build()
        all_pass &= check("  6-agent workflow still compiles", True)
    except Exception as e:
        all_pass = False
        check(f"  Workflow compile failed: {e}", False)

    print("\n" + "=" * 60)
    if all_pass:
        print("  WEEK 12 COMPLETE.  EVALUATION FRAMEWORK ONLINE.")
        print("\n  Run the evaluation:")
        print("    python scripts/run_evaluation.py")
        print("\n  Then view results:")
        print("    streamlit run ui/app.py   (Evaluation page)")
        print("\n  Report files saved to: data/evaluation_reports/")
        print("\n  Next: Weeks 13-16 — failure analysis, polish, deploy.")
    else:
        print("  Some items incomplete. Fix the [FAIL] items above.")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
