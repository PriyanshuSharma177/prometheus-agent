"""
PROMETHEUS — Week 14 Deliverable Check

Verifies the reliability improvements:
  - Agent 5 prompt now has explicit fix_type taxonomy
  - LLM helpers with retry available
  - Run history tracking
  - Ablation has rate-limit protection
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
    print("  PROMETHEUS — Week 14 Verification")
    print("=" * 60 + "\n")

    all_pass = True

    print("New modules:")
    for f in ["agents/_llm_helpers.py", "evaluation/history.py",
              "ui/pages/11_Run_History.py", "scripts/week14_verify.py"]:
        all_pass &= check(f"  {f}", Path(f).is_file())

    # Agent 5 prompt has taxonomy
    print("\nAgent 5 fix taxonomy:")
    try:
        from agents.fix_suggestion_agent import FIX_PROMPT
        all_pass &= check("  prompt has FIX TYPE TAXONOMY",
                          "FIX TYPE TAXONOMY" in FIX_PROMPT)
        all_pass &= check("  prompt has DECISION GUIDE",
                          "DECISION GUIDE" in FIX_PROMPT)
    except Exception as e:
        all_pass = False
        check(f"  import error: {e}", False)

    # LLM helpers
    print("\nLLM retry helpers:")
    try:
        from agents._llm_helpers import (
            strip_fences, parse_first_json_object, llm_json_call, llm_text_call,
        )
        all_pass &= check("  strip_fences works",
                          strip_fences("```json\n{}\n```") == "{}")
        all_pass &= check("  parse_first_json_object handles plain",
                          parse_first_json_object('{"a": 1}').get("a") == 1)
        all_pass &= check("  parse_first_json_object handles fences",
                          parse_first_json_object('```json\n{"a": 1}\n```').get("a") == 1)
        all_pass &= check("  parse_first_json_object handles embedded",
                          parse_first_json_object('preamble {"a": 1} suffix').get("a") == 1)
        # llm_json_call with None llm
        data, err = llm_json_call(None, "prompt")
        all_pass &= check("  llm_json_call handles None llm",
                          data == {} and "llm not configured" in err)
    except Exception as e:
        all_pass = False
        check(f"  helpers error: {e}", False)

    # Run history
    print("\nRun history:")
    try:
        from evaluation.history import HistoryStore, HistorySnapshot
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            store = HistoryStore(Path(td) / "history.jsonl")
            snap = store.append(
                summary={"avg_overall_score": 80},
                n_cases=10,
                label="test",
            )
            all_pass &= check("  append works", snap.label == "test")
            all_pass &= check("  list_all returns one",
                              len(store.list_all()) == 1)
            store.append(summary={"avg_overall_score": 90}, n_cases=10,
                          label="test2")
            deltas = store.deltas_from_first()
            all_pass &= check("  deltas computed correctly",
                              deltas.get("avg_overall_score") == 10)
    except Exception as e:
        all_pass = False
        check(f"  history error: {e}", False)

    # Ablation rate limit
    print("\nAblation rate limit protection:")
    try:
        from evaluation.ablation import run_ablation_for_config
        import inspect
        sig = inspect.signature(run_ablation_for_config)
        all_pass &= check("  run_ablation_for_config has inter_case_delay param",
                          "inter_case_delay" in sig.parameters)
    except Exception as e:
        all_pass = False
        check(f"  ablation error: {e}", False)

    # run_evaluation.py supports history
    print("\nEvaluation script supports --label / --notes:")
    try:
        eval_text = Path("scripts/run_evaluation.py").read_text()
        all_pass &= check("  --label arg present", "--label" in eval_text)
        all_pass &= check("  --notes arg present", "--notes" in eval_text)
        all_pass &= check("  HistoryStore import present",
                          "HistoryStore" in eval_text)
    except Exception as e:
        all_pass = False
        check(f"  script error: {e}", False)

    print("\n" + "=" * 60)
    if all_pass:
        print("  WEEK 14 COMPLETE.")
        print("\n  Next moves:")
        print("    1. python scripts/run_evaluation.py --label v3 --notes 'agent 5 taxonomy'")
        print("       (re-run eval with improved prompt + tracked in history)")
        print("    2. python scripts/run_ablation.py --delay 2.0")
        print("       (now with rate-limit safety, ~25-30 min runtime)")
        print("    3. streamlit run ui/app.py  →  Run History page")
        print("       Shows your iteration arc visually")
        print("\n  Next: Week 15 — deployment, demo prep.")
    else:
        print("  Some items incomplete. Fix the [FAIL] items above.")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
