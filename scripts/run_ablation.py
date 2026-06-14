"""
PROMETHEUS — Ablation Study Runner

Runs the test suite under multiple configurations to measure each
component's contribution to final accuracy.

This produces the table you put on your resume / report:
  "removing the postmortem RAG dropped fix relevance by X%"

IMPORTANT: Groq free tier rate-limits at ~30 req/min. With 5 modes × 16 cases
× ~6 LLM calls = ~480 calls, you WILL hit the limit unless you space them
out. Default --delay 1.5 keeps it under 30/min. Increase if you still see
rate-limit errors. ~25-30 min total runtime is normal.

Usage:
    python scripts/run_ablation.py
    python scripts/run_ablation.py --delay 2.0
    python scripts/run_ablation.py --only full,no_llm    # subset
"""
import sys
import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import CHROMA_DIR, GROQ_API_KEY, GROQ_MODEL, DATA_DIR
from evaluation.test_cases import get_test_cases
from evaluation.ablation import (
    ABLATION_MODES, AblationResult, run_ablation_for_config, compute_deltas,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", default="",
                        help="comma-separated mode names to run "
                              "(default: all)")
    parser.add_argument("--delay", type=float, default=1.5,
                        help="seconds to sleep between cases to avoid Groq "
                              "rate limit (default 1.5)")
    args = parser.parse_args()

    selected_names = (
        set(s.strip() for s in args.only.split(",") if s.strip())
        if args.only else None
    )
    modes = [m for m in ABLATION_MODES
              if not selected_names or m.name in selected_names]

    print("=" * 60)
    print("  PROMETHEUS — Ablation Study")
    print("=" * 60)
    print(f"Modes: {[m.name for m in modes]}")
    cases = get_test_cases()
    print(f"Cases: {len(cases)}")
    print(f"Total runs: {len(modes)} × {len(cases)} = {len(modes)*len(cases)}\n")

    # Load all components once
    print("Loading retrievers + LLM...")
    from rag.code_retriever import CodeRetriever
    from rag.git_retriever import GitRetriever
    from rag.postmortem_retriever import PostmortemRetriever
    from rag.stackoverflow_retriever import StackOverflowRetriever
    code_ret = CodeRetriever(CHROMA_DIR)
    git_ret = GitRetriever(CHROMA_DIR)
    pm_ret = PostmortemRetriever(CHROMA_DIR)
    so_ret = StackOverflowRetriever(CHROMA_DIR)

    llm = None
    if GROQ_API_KEY:
        from langchain_groq import ChatGroq
        llm = ChatGroq(model=GROQ_MODEL, api_key=GROQ_API_KEY, temperature=0)

    def on_progress(mode_name, i, total, case_id):
        print(f"  [{mode_name}] {i}/{total} {case_id}")

    # Run each mode
    start = time.time()
    raw_results = {}
    for idx, config in enumerate(modes):
        print(f"\n--- {config.name}: {config.description} ---")
        result = run_ablation_for_config(
            config, cases,
            code_ret, git_ret, pm_ret, so_ret, llm,
            on_progress=on_progress,
            inter_case_delay=args.delay,
        )
        raw_results[config.name] = result
        # Cool-down between ablation modes (extra protection against rate limits)
        if idx < len(modes) - 1:
            print(f"  (cooldown {args.delay * 4}s before next mode...)")
            time.sleep(args.delay * 4)

    total_time = round(time.time() - start, 1)

    # Compute deltas against full
    baseline = raw_results.get("full", {}).get("summary", {})

    print("\n" + "=" * 60)
    print(f"  COMPARISON TABLE (full pipeline as baseline)")
    print(f"  Total runtime: {total_time}s")
    print("=" * 60)
    print(f"  {'mode':<18} {'score':>7} {'cat%':>6} {'sev%':>6} "
          f"{'file%':>6} {'fix%':>6} {'pm%':>6} {'lat':>6}")
    for config in modes:
        s = raw_results[config.name]["summary"]
        print(f"  {config.name:<18} "
              f"{s.get('avg_overall_score',0):>7} "
              f"{s.get('category_accuracy',0):>6} "
              f"{s.get('severity_accuracy',0):>6} "
              f"{s.get('file_recall',0):>6} "
              f"{s.get('fix_relevance',0):>6} "
              f"{s.get('postmortem_quality',0):>6} "
              f"{s.get('avg_latency_s',0):>6}")

    print("\nDELTAS vs full (negative = worse without the component)")
    print(f"  {'mode':<18} {'Δscore':>8} {'Δcat':>6} {'Δsev':>6} "
          f"{'Δfile':>6} {'Δfix':>6} {'Δpm':>6}")
    for config in modes:
        if config.name == "full":
            continue
        d = compute_deltas(baseline, raw_results[config.name]["summary"])
        print(f"  {config.name:<18} "
              f"{d['avg_overall_score']:>+8} "
              f"{d['category_accuracy']:>+6} "
              f"{d['severity_accuracy']:>+6} "
              f"{d['file_recall']:>+6} "
              f"{d['fix_relevance']:>+6} "
              f"{d['postmortem_quality']:>+6}")

    # Save
    out = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "modes": {
            name: {
                "description": next(m.description for m in modes
                                      if m.name == name),
                "summary": r["summary"],
                "delta_from_full": compute_deltas(baseline, r["summary"])
                                    if name != "full" else None,
            }
            for name, r in raw_results.items()
        },
    }
    out_path = DATA_DIR / "evaluation_reports" / "ablation.json"
    out_path.write_text(json.dumps(out, indent=2, default=str),
                          encoding="utf-8")
    print(f"\nSaved: {out_path}")


if __name__ == "__main__":
    main()
