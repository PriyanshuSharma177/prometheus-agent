"""
PROMETHEUS — Workflow Runner (CLI)

Runs the LangGraph multi-agent workflow against any input.
Week 9: just Agent 1 + Agent 2. Weeks 10-11 add the rest.

Usage:
    python scripts/test_workflow.py --text "..."
    python scripts/test_workflow.py --image data/test_images/sample_error.png
"""
import sys
import json
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import CHROMA_DIR, GROQ_API_KEY, GROQ_MODEL
from rag.code_retriever import CodeRetriever


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--text", default="", help="Error description")
    parser.add_argument("--image", default="", help="Screenshot path")
    parser.add_argument("--no-llm", action="store_true",
                        help="Skip LLM steps (faster, useful for debugging)")
    parser.add_argument("--no-ocr", action="store_true")
    args = parser.parse_args()

    if not args.text and not args.image:
        print("Need --text or --image")
        sys.exit(1)

    print("=" * 60)
    print("  PROMETHEUS — Agent Workflow (Week 9: 2 of 6 agents)")
    print("=" * 60)

    # Load resources
    print("\nLoading retrievers and LLM...")
    code_ret = CodeRetriever(CHROMA_DIR)

    llm = None
    if not args.no_llm and GROQ_API_KEY:
        from langchain_groq import ChatGroq
        llm = ChatGroq(model=GROQ_MODEL, api_key=GROQ_API_KEY, temperature=0)

    # Build workflow
    from agents.workflow import PrometheusWorkflow
    wf = PrometheusWorkflow(code_retriever=code_ret, llm=llm)
    wf.build()

    image_bytes = Path(args.image).read_bytes() if args.image else None

    print(f"\nRunning workflow on: "
          f"{'image' if image_bytes else 'text'}"
          f"{' + text' if (image_bytes and args.text) else ''}")
    result = wf.run(
        error_text=args.text,
        image_bytes=image_bytes,
        use_ocr=not args.no_ocr,
    )

    # Report
    print(f"\n{'=' * 60}")
    print(f"  AGENT EXECUTION TRACE  ({result.get('_duration_seconds')}s)")
    print(f"{'=' * 60}")

    print("\nAgent log:")
    for line in result.get("agent_log", []):
        print(f"  • {line}")

    if result.get("errors"):
        print("\nErrors:")
        for e in result["errors"]:
            print(f"  ! {e}")

    print(f"\n--- Agent 1 (Error Parser) ---")
    print(f"  Category: {result.get('error_category', '?')}")
    print(f"  Severity: {result.get('error_severity', '?')}")
    print(f"  Summary:  {result.get('error_summary', '?')[:120]}")
    parsed = result.get("parsed_error") or {}
    print(f"  Parsed error type: {parsed.get('error_type', '(none)')}")
    print(f"  Stack frames: {len(parsed.get('stack_frames', []))}")
    for f in (parsed.get("stack_frames") or [])[:3]:
        print(f"    - {f.get('file')}:{f.get('line')} in {f.get('function')}")

    print(f"\n--- Agent 2 (Code Traversal) ---")
    cands = result.get("code_candidates") or []
    print(f"  {len(cands)} candidate functions ranked")
    for c in cands[:5]:
        print(f"    - {c['symbol_name']} ({c['filename']}:{c['start_line']}) "
              f"sim={c['similarity']}")
    cg = result.get("call_graph") or []
    print(f"  {len(cg)} call-graph edges")
    for e in cg[:5]:
        print(f"    - {e['caller']} -> {e['callee']}")
    print(f"  Most likely culprit: {result.get('most_likely_function') or '(none)'}")


if __name__ == "__main__":
    main()
