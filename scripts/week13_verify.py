"""
PROMETHEUS — Week 13 Deliverable Check

Verifies the failure-analysis + ablation framework is in place,
and the test suite has been expanded.

Usage:
    python scripts/week13_verify.py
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
    print("  PROMETHEUS — Week 13 Verification")
    print("=" * 60 + "\n")

    all_pass = True

    print("New analysis modules:")
    for f in ["evaluation/failure_analyzer.py", "evaluation/ablation.py",
              "scripts/run_failure_analysis.py", "scripts/run_ablation.py",
              "ui/pages/10_Failure_Analysis.py"]:
        all_pass &= check(f"  {f}", Path(f).is_file())

    # Test suite expansion
    print("\nExpanded test suite:")
    try:
        from evaluation.test_cases import get_test_cases
        cases = get_test_cases()
        all_pass &= check(f"  test suite expanded to >= 16 cases",
                          len(cases) >= 16)
        # Severity distribution
        sev_counts = {}
        for c in cases:
            sev_counts[c.expected_severity] = sev_counts.get(c.expected_severity, 0) + 1
        all_pass &= check(f"  has low-severity cases ({sev_counts.get('low', 0)})",
                          sev_counts.get("low", 0) >= 2)
        all_pass &= check(f"  has medium-severity cases ({sev_counts.get('medium', 0)})",
                          sev_counts.get("medium", 0) >= 4)
        all_pass &= check(f"  has high-severity cases ({sev_counts.get('high', 0)})",
                          sev_counts.get("high", 0) >= 6)
        # Category diversity
        cat_set = {c.expected_category for c in cases}
        all_pass &= check(f"  category diversity ({len(cat_set)})",
                          len(cat_set) >= 4)
    except Exception as e:
        all_pass = False
        check(f"  Test cases error: {e}", False)

    # Improved Agent 1 prompt
    print("\nAgent 1 prompt improvement:")
    try:
        from agents.error_parser_agent import CLASSIFICATION_PROMPT
        all_pass &= check("  prompt has severity criteria",
                          "SEVERITY CRITERIA" in CLASSIFICATION_PROMPT)
        all_pass &= check("  prompt has category criteria",
                          "CATEGORY CRITERIA" in CLASSIFICATION_PROMPT)
    except Exception as e:
        all_pass = False
        check(f"  Prompt check error: {e}", False)

    # Failure analyzer smoke test
    print("\nFailure analyzer:")
    try:
        from evaluation.failure_analyzer import analyze_results, FAILURE_MODE_BLAME
        all_pass &= check("  imports work", True)
        # Smoke test
        fake_results = [
            {
                "case_id": "x", "case_name": "x", "overall_score": 60,
                "category_match": True, "severity_match": False,
                "file_keyword_found": True, "fix_type_match": False,
                "postmortem_quality": True, "errors": [],
            }
        ]
        report = analyze_results(fake_results)
        all_pass &= check("  detects failure modes",
                          "severity_misjudgment" in report.failure_mode_counts)
        all_pass &= check("  blames the right agent",
                          "Agent 1 (Error Parser)" in report.blamed_agent_counts)
    except Exception as e:
        all_pass = False
        check(f"  Failure analyzer error: {e}", False)

    # Ablation module
    print("\nAblation module:")
    try:
        from evaluation.ablation import (
            ABLATION_MODES, AblationConfig, compute_deltas,
        )
        all_pass &= check(f"  ablation modes defined ({len(ABLATION_MODES)})",
                          len(ABLATION_MODES) >= 4)
        all_pass &= check("  has 'full' baseline mode",
                          any(m.name == "full" for m in ABLATION_MODES))
        all_pass &= check("  has 'no_llm' mode",
                          any(m.name == "no_llm" for m in ABLATION_MODES))
        # Deltas
        d = compute_deltas({"avg_overall_score": 80}, {"avg_overall_score": 70})
        all_pass &= check("  compute_deltas correct",
                          d["avg_overall_score"] == -10)
    except Exception as e:
        all_pass = False
        check(f"  Ablation error: {e}", False)

    print("\n" + "=" * 60)
    if all_pass:
        print("  WEEK 13 COMPLETE.")
        print("\n  Workflow this week:")
        print("    1. python scripts/run_evaluation.py")
        print("       (re-run eval with expanded test set + improved prompt)")
        print("    2. python scripts/run_failure_analysis.py")
        print("       (see which agent needs the most work)")
        print("    3. python scripts/run_ablation.py")
        print("       (~10-15min — measures each component's contribution)")
        print("    4. streamlit run ui/app.py")
        print("       Failure Analysis page shows it all visually")
        print("\n  Next: Week 14 — apply the lessons, re-run, ship.")
    else:
        print("  Some items incomplete. Fix the [FAIL] items above.")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
