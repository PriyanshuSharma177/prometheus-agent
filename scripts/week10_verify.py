"""
PROMETHEUS — Week 10 Deliverable Check

Verifies Agents 3 (Git History) and 4 (Similar Incidents) are wired in.

Usage:
    python scripts/week10_verify.py
"""
import sys
import importlib.util
import time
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
    print("  PROMETHEUS — Week 10 Verification")
    print("=" * 60 + "\n")

    all_pass = True

    print("New agent files:")
    files = [
        "agents/git_history_agent.py",
        "agents/similar_incidents_agent.py",
    ]
    for f in files:
        all_pass &= check(f"  {f}", Path(f).is_file())

    print("\nUpdated files:")
    for f in ["agents/workflow.py", "ui/pages/8_Agent_Workflow.py"]:
        all_pass &= check(f"  {f}", Path(f).is_file())

    print("\nDependencies:")
    for pkg in ["langgraph", "langchain_groq"]:
        ok = importlib.util.find_spec(pkg) is not None
        all_pass &= check(f"  {pkg} installed", ok)

    print("\nWorkflow compilation (4 agents):")
    try:
        from agents.workflow import PrometheusWorkflow
        wf = PrometheusWorkflow()
        wf.build()
        # Sanity-check the compiled graph
        compiled = wf._compiled
        all_pass &= check("  Workflow compiles with 4 agents", compiled is not None)
    except Exception as e:
        all_pass = False
        check(f"  Compile failed: {e}", False)

    print("\nState fields used by Agents 3 + 4:")
    try:
        from agents.state import PrometheusState
        anns = PrometheusState.__annotations__
        for field in ["commit_candidates", "suspicious_commit",
                      "similar_incidents", "so_solutions"]:
            all_pass &= check(f"  {field}", field in anns)
    except Exception as e:
        all_pass = False
        check(f"  Import error: {e}", False)

    print("\nEnd-to-end smoke test (no external deps):")
    try:
        from agents.workflow import PrometheusWorkflow
        wf = PrometheusWorkflow()   # all retrievers None
        wf.build()
        out = wf.run(
            error_text='Traceback: File "/x.py", line 1, in foo\nKeyError: bar',
            use_ocr=False,
            incident_time=int(time.time()),
        )
        # Agent 1 should still classify
        all_pass &= check("  Agent 1 produced parsed_error",
                          bool(out.get("parsed_error")))
        # Agent 3/4 should gracefully report missing retrievers
        all_pass &= check("  Agent 3 ran (graceful no-retriever)",
                          "commit_candidates" in out)
        all_pass &= check("  Agent 4 ran (graceful no-retriever)",
                          "similar_incidents" in out)
        # The log should mention all 4 agents
        log_text = " ".join(out.get("agent_log", []))
        for agent_name in ["agent_1", "agent_2", "agent_3", "agent_4"]:
            all_pass &= check(f"  log mentions {agent_name}", agent_name in log_text)
    except Exception as e:
        all_pass = False
        check(f"  Smoke test failed: {e}", False)

    print("\n" + "=" * 60)
    if all_pass:
        print("  WEEK 10 COMPLETE. 4 of 6 agents online in LangGraph.")
        print("\n  Try it:")
        print('    python scripts/test_workflow.py --text "your error"')
        print("    streamlit run ui/app.py   (Agent Workflow page)")
        print("\n  Next: Week 11 — Agents 5 (Fix Suggestion) + 6 (Postmortem Writer).")
    else:
        print("  Some items incomplete. Fix the [FAIL] items above.")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
