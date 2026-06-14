"""
PROMETHEUS — Evaluation Runner (CLI)

Runs the full 6-agent pipeline against the test suite and produces an
evaluation report. The numbers it prints are the numbers you put in your
resume — no fudging.

Usage:
    python scripts/run_evaluation.py
    python scripts/run_evaluation.py --case flask_session_keyerror
    python scripts/run_evaluation.py --no-llm        # debug without API costs
    python scripts/run_evaluation.py --label "v3-fix-prompt" --notes "tuned agent 5"
"""
import sys
import argparse
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import (
    CHROMA_DIR, GROQ_API_KEY, GROQ_MODEL, DATA_DIR,
)
from evaluation.test_cases import get_test_cases, get_test_case
from evaluation.evaluator import Evaluator, summarize
from evaluation.reporter import write_reports
from evaluation.history import HistoryStore


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", default="",
                        help="Run a single case by id (default: all)")
    parser.add_argument("--no-llm", action="store_true",
                        help="Skip LLM steps (regex-only baseline)")
    parser.add_argument("--no-history", action="store_true",
                        help="Don't append this run to history")
    parser.add_argument("--label", default="",
                        help="Short label for this run in history (e.g. 'v3-fix-prompt')")
    parser.add_argument("--notes", default="",
                        help="Notes about what changed this iteration")
    args = parser.parse_args()

    print("=" * 60)
    print("  PROMETHEUS — Full Pipeline Evaluation")
    print("=" * 60)

    # Pick cases
    if args.case:
        case = get_test_case(args.case)
        if not case:
            print(f"Unknown case: {args.case}")
            sys.exit(1)
        cases = [case]
    else:
        cases = get_test_cases()
    print(f"Running {len(cases)} test case(s)\n")

    # Load all retrievers
    print("Loading retrievers...")
    from rag.code_retriever import CodeRetriever
    from rag.git_retriever import GitRetriever
    code_ret = CodeRetriever(CHROMA_DIR)
    git_ret = GitRetriever(CHROMA_DIR)

    try:
        from rag.postmortem_retriever import PostmortemRetriever
        pm_ret = PostmortemRetriever(CHROMA_DIR)
    except Exception:
        pm_ret = None
        print("  [warn] postmortem index missing")

    try:
        from rag.stackoverflow_retriever import StackOverflowRetriever
        so_ret = StackOverflowRetriever(CHROMA_DIR)
    except Exception:
        so_ret = None
        print("  [warn] SO index missing")

    # LLM
    llm = None
    if not args.no_llm and GROQ_API_KEY:
        from langchain_groq import ChatGroq
        llm = ChatGroq(model=GROQ_MODEL, api_key=GROQ_API_KEY, temperature=0)
        print(f"  using LLM: {GROQ_MODEL}")
    elif args.no_llm:
        print("  LLM disabled (--no-llm)")
    else:
        print("  [warn] no GROQ_API_KEY — running without LLM")

    # Build workflow
    from agents.workflow import PrometheusWorkflow
    wf = PrometheusWorkflow(
        code_retriever=code_ret,
        git_retriever=git_ret,
        postmortem_retriever=pm_ret,
        stackoverflow_retriever=so_ret,
        llm=llm,
    )
    wf.build()
    print("  workflow built\n")

    # Run
    evaluator = Evaluator(workflow=wf)

    def on_progress(i, total, case_id):
        print(f"  [{i}/{total}] {case_id}...")

    start = time.time()
    results = evaluator.run_all(cases, on_progress=on_progress)
    total_time = round(time.time() - start, 2)

    # Write reports
    out_dir = DATA_DIR / "evaluation_reports"
    paths = write_reports(results, out_dir)
    summary = paths["summary"]

    # Console summary
    print()
    print("=" * 60)
    print("  AGGREGATE METRICS")
    print("=" * 60)
    print(f"  Test cases:           {summary['n']}")
    print(f"  Avg overall score:    {summary['avg_overall_score']}/100")
    print(f"  Category accuracy:    {summary['category_accuracy']}%")
    print(f"  Severity accuracy:    {summary['severity_accuracy']}%")
    print(f"  File recall:          {summary['file_recall']}%")
    print(f"  Fix relevance:        {summary['fix_relevance']}%")
    print(f"  Postmortem quality:   {summary['postmortem_quality']}%")
    print(f"  Avg latency/case:     {summary['avg_latency_s']}s")
    print(f"  Cases with errors:    {summary['n_with_errors']}")
    print(f"  Total runtime:        {total_time}s\n")

    print("=" * 60)
    print("  PER-CASE RESULTS")
    print("=" * 60)
    for r in results:
        print(f"  [{r.overall_score:3d}/100]  {r.case_id:35s}  "
              f"({r.duration_seconds}s)")

    print()
    print(f"Markdown report: {paths['latest_markdown']}")
    print(f"JSON report:     {paths['latest_json']}")

    # Append to run history (unless --no-history or single-case)
    if not args.no_history and not args.case:
        history = HistoryStore(DATA_DIR / "evaluation_reports" / "history.jsonl")
        snap = history.append(
            summary=summary,
            n_cases=len(results),
            label=args.label or None,
            notes=args.notes or "",
        )
        all_snaps = history.list_all()
        print(f"History:         saved as '{snap.label}' (run #{len(all_snaps)})")
        if len(all_snaps) >= 2:
            first_score = all_snaps[0].summary.get("avg_overall_score", 0)
            delta = round(summary["avg_overall_score"] - first_score, 1)
            sign = "+" if delta >= 0 else ""
            print(f"                 {sign}{delta} avg score vs first run "
                  f"('{all_snaps[0].label}': {first_score})")

    print()
    print("These numbers are honest. Put exactly these in your resume.")


if __name__ == "__main__":
    main()
