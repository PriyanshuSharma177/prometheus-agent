"""
PROMETHEUS — Week 9 Deliverable Check

Verifies LangGraph is set up and the first 2 agents run end to end.

Usage:
    python scripts/week9_verify.py
"""
import sys
import importlib.util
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
    print("  PROMETHEUS — Week 9 Verification")
    print("=" * 60 + "\n")

    all_pass = True

    print("Agent files:")
    files = [
        "agents/state.py",
        "agents/error_parser_agent.py",
        "agents/code_traversal_agent.py",
        "agents/workflow.py",
        "scripts/test_workflow.py",
        "ui/pages/8_Agent_Workflow.py",
    ]
    for f in files:
        all_pass &= check(f"  {f}", Path(f).is_file())

    print("\nDependencies:")
    for pkg in ["langgraph", "langchain_groq"]:
        ok = importlib.util.find_spec(pkg) is not None
        all_pass &= check(f"  {pkg} installed", ok,
                          "pip install langgraph langchain-groq")

    # State schema check
    print("\nState schema:")
    try:
        from agents.state import PrometheusState
        all_pass &= check("  PrometheusState imports", True)
        # Has the key fields each agent writes to
        required_keys = ["parsed_error", "error_summary", "code_candidates",
                         "most_likely_function", "agent_log"]
        annotations = PrometheusState.__annotations__
        for k in required_keys:
            all_pass &= check(f"  field '{k}' defined", k in annotations)
    except Exception as e:
        all_pass = False
        check(f"  Import error: {e}", False)

    # Workflow builds
    print("\nWorkflow compilation:")
    try:
        from agents.workflow import PrometheusWorkflow
        wf = PrometheusWorkflow()       # no deps, just check it builds
        wf.build()
        all_pass &= check("  Workflow compiles with 2 agents", True)
    except Exception as e:
        all_pass = False
        check(f"  Compile failed: {e}", False)

    # End-to-end smoke test (no LLM, no retriever)
    print("\nEnd-to-end smoke test (no external deps):")
    try:
        from agents.workflow import PrometheusWorkflow
        wf = PrometheusWorkflow()
        wf.build()
        sample = ('Traceback (most recent call last):\n'
                  '  File "/x.py", line 1, in foo\n'
                  'KeyError: bar')
        out = wf.run(error_text=sample, use_ocr=False)
        all_pass &= check("  Agent 1 parsed error type",
                          out.get("parsed_error", {}).get("error_type") == "KeyError")
        all_pass &= check("  Agent log populated",
                          len(out.get("agent_log", [])) >= 1)
    except Exception as e:
        all_pass = False
        check(f"  Smoke test failed: {e}", False)

    print("\n" + "=" * 60)
    if all_pass:
        print("  WEEK 9 COMPLETE. 2 of 6 agents online in LangGraph.")
        print("\n  Try it:")
        print('    python scripts/test_workflow.py --text "your error here"')
        print("    streamlit run ui/app.py   (Agent Workflow page)")
        print("\n  Next: Week 10 — Agents 3 (Git History) + 4 (Similar Incidents).")
    else:
        print("  Some items incomplete. Fix the [FAIL] items above.")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
