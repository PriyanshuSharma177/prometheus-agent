"""
PROMETHEUS — Run Investigation (CLI)

End-to-end investigation in one command:
  CV → 3 RAG searches → LLM hypothesis

Usage:
    python scripts/run_investigation.py --text "users seeing 500 on checkout"
    python scripts/run_investigation.py --image data/test_images/sample_error.png
    python scripts/run_investigation.py --image data/test_images/sample_dashboard.png --vision
    python scripts/run_investigation.py --text "..." --image ... --hours-back 48
"""
import sys
import json
import argparse
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import CHROMA_DIR, GROQ_API_KEY, GROQ_MODEL
from rag.code_retriever import CodeRetriever
from rag.git_retriever import GitRetriever
from rag.postmortem_retriever import PostmortemRetriever
from agents.investigator import Investigator


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--text", default="", help="Error description text")
    parser.add_argument("--image", default="", help="Screenshot path")
    parser.add_argument("--vision", action="store_true",
                        help="Use Gemini Vision (for dashboards). Default: OCR only.")
    parser.add_argument("--no-ocr", action="store_true", help="Skip OCR")
    parser.add_argument("--incident-time", type=int, default=None,
                        help="Unix timestamp of incident (default: now)")
    parser.add_argument("--hours-back", type=float, default=72,
                        help="Hours of git history to search (default 72)")
    args = parser.parse_args()

    if not args.text and not args.image:
        print("Need at least --text or --image")
        sys.exit(1)

    print("=" * 60)
    print("  PROMETHEUS — Investigation")
    print("=" * 60)

    # Load retrievers
    print("\nLoading retrievers (first run downloads embedding model)...")
    code_ret = CodeRetriever(CHROMA_DIR)
    git_ret = GitRetriever(CHROMA_DIR)
    try:
        pm_ret = PostmortemRetriever(CHROMA_DIR)
    except Exception as e:
        print(f"ERROR: postmortem index not built. Run: "
              f"python scripts/build_postmortem_index.py")
        sys.exit(1)

    # LLM
    llm = None
    if GROQ_API_KEY:
        from langchain_groq import ChatGroq
        llm = ChatGroq(model=GROQ_MODEL, api_key=GROQ_API_KEY, temperature=0)

    inv = Investigator(code_ret, git_ret, pm_ret, llm)

    # Read image if provided
    image_bytes = None
    if args.image:
        image_bytes = Path(args.image).read_bytes()

    print(f"\nRunning investigation...")
    report = inv.investigate(
        error_text=args.text,
        image_bytes=image_bytes,
        use_ocr=not args.no_ocr,
        use_vision=args.vision,
        incident_time=args.incident_time,
        hours_back=args.hours_back,
    )

    # Print report
    print(f"\n{'=' * 60}\n  INVESTIGATION REPORT  ({report.duration_seconds}s)\n{'=' * 60}")
    print(f"\nSteps run: {', '.join(report.steps_run)}")
    print(f"RAG query: {report.rag_query}")

    if report.parsed_error and report.parsed_error.get("error_type"):
        print(f"\nParsed error: {report.parsed_error['error_type']}: "
              f"{report.parsed_error.get('error_message', '')}")

    if report.dashboard_analysis and report.dashboard_analysis.get("summary"):
        print(f"\nDashboard: {report.dashboard_analysis['summary']}")

    print(f"\n--- Top {len(report.code_matches)} code matches ---")
    for c in report.code_matches[:5]:
        print(f"  [{c['similarity']}] {c['symbol_name']} "
              f"({c['filename']}:{c['start_line']})")

    print(f"\n--- Top {len(report.commit_matches)} commits in window ---")
    for c in report.commit_matches[:5]:
        print(f"  {c['short_hash']} {c['date_str'][:10]} - {c['summary'][:70]}")

    print(f"\n--- Top {len(report.incident_matches)} similar past incidents ---")
    for i in report.incident_matches:
        print(f"  [{i['similarity']}] {i['company']} {i['date']} "
              f"({i['root_cause_type']}): {i['root_cause_summary'][:80]}")

    if report.hypothesis:
        print(f"\n--- PROMETHEUS HYPOTHESIS ---")
        print(report.hypothesis)

    if report.errors:
        print(f"\n--- Errors ---")
        for e in report.errors:
            print(f"  - {e}")


if __name__ == "__main__":
    main()
