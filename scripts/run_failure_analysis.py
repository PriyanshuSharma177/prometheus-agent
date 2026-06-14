"""
PROMETHEUS — Failure Analysis Runner

Examines the latest evaluation report, classifies the failure modes, and
points at the specific component that needs work.

Usage:
    python scripts/run_failure_analysis.py
"""
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import DATA_DIR
from evaluation.failure_analyzer import analyze_from_file


def main():
    latest = DATA_DIR / "evaluation_reports" / "latest.json"
    if not latest.exists():
        print(f"No evaluation report found at {latest}")
        print("Run: python scripts/run_evaluation.py")
        sys.exit(1)

    print("=" * 60)
    print("  PROMETHEUS — Failure Analysis")
    print("=" * 60)
    print(f"Reading: {latest}\n")

    report = analyze_from_file(latest)

    print("AGGREGATE")
    print(f"  Total cases:     {report.n_cases}")
    print(f"  Passed (>=80):   {report.n_passed}")
    print(f"  Partial (50-79): {report.n_partial}")
    print(f"  Failed (<50):    {report.n_failed}")

    print("\nFAILURE MODES (most common first)")
    for mode, n in sorted(report.failure_mode_counts.items(),
                            key=lambda x: -x[1]):
        print(f"  {n:3d}× {mode}")

    print("\nBLAMED AGENTS")
    for agent, n in sorted(report.blamed_agent_counts.items(),
                             key=lambda x: -x[1]):
        print(f"  {n:3d}× {agent}")

    if report.top_blamed_agent:
        print(f"\nTOP TARGET FOR NEXT ITERATION:  {report.top_blamed_agent}")
        print(f"  Most common failure: {report.top_failure_mode}")

    print("\n" + "=" * 60)
    print("PER-CASE")
    print("=" * 60)
    for c in report.per_case:
        if c["overall_score"] >= 80:
            tag = "✓"
        else:
            tag = "✗"
        modes = ", ".join(c["failure_modes"]) or "(none)"
        print(f"  [{c['overall_score']:3d}] {tag} {c['case_id']:30s} → {modes}")

    # Save analysis
    out = DATA_DIR / "evaluation_reports" / "failure_analysis.json"
    out.write_text(json.dumps(report.to_dict(), indent=2, default=str),
                    encoding="utf-8")
    print(f"\nSaved: {out}")


if __name__ == "__main__":
    main()
