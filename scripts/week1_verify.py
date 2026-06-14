"""
PROMETHEUS — Week 1 Deliverable Check

Run this at the end of Week 1. If everything passes, you're ready for Week 2.

Usage:
    python scripts/week1_verify.py
"""
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import (
    POSTMORTEMS_DIR, DEMO_REPO_DIR, DEMO_REPO_NAME,
    GROQ_API_KEY, GEMINI_API_KEY,
)


PASS = "[PASS]"
FAIL = "[FAIL]"
WARN = "[WARN]"


def check(label, condition, fix=""):
    status = PASS if condition else FAIL
    print(f"  {status}  {label}")
    if not condition and fix:
        print(f"          fix: {fix}")
    return condition


def check_postmortem_quality(pm_files):
    """Spot-check that the JSON files have the required structure."""
    required_fields = ["incident_id", "company", "root_cause_summary",
                       "timeline", "root_cause_type"]
    valid = 0
    invalid = []
    for path in pm_files:
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            missing = [f for f in required_fields if f not in data]
            if missing:
                invalid.append((path.name, missing))
            else:
                valid += 1
        except Exception as e:
            invalid.append((path.name, [f"parse error: {e}"]))
    return valid, invalid


def main():
    print("\n" + "=" * 60)
    print("  PROMETHEUS — Week 1 Verification")
    print("=" * 60 + "\n")

    all_pass = True

    # ---- API keys ----
    print("API Keys:")
    all_pass &= check("GROQ_API_KEY set", bool(GROQ_API_KEY),
                      "add to config/.env")
    all_pass &= check("GEMINI_API_KEY set", bool(GEMINI_API_KEY),
                      "add to config/.env")

    # ---- Folder structure ----
    print("\nFolder structure:")
    required_dirs = ["agents", "rag", "cv", "data", "data/postmortems",
                     "evaluation", "ui", "config", "scripts"]
    for d in required_dirs:
        all_pass &= check(f"  {d}/", Path(d).is_dir())

    # ---- Demo repo ----
    print("\nDemo codebase:")
    demo_path = DEMO_REPO_DIR / DEMO_REPO_NAME
    repo_exists = demo_path.is_dir()
    all_pass &= check("Flask repo cloned", repo_exists,
                      "run: python scripts/clone_demo_repo.py")

    if repo_exists:
        py_files = list(demo_path.rglob("*.py"))
        check(f"  Python files indexed-ready ({len(py_files)} found)",
              len(py_files) > 50)

    # ---- Postmortems ----
    print("\nPostmortem dataset:")
    pm_files = list(POSTMORTEMS_DIR.glob("*.json"))
    pm_count = len(pm_files)

    min_target = 15
    full_target = 50

    if pm_count >= full_target:
        check(f"Postmortems: {pm_count}/{full_target} (full target)", True)
    elif pm_count >= min_target:
        check(f"Postmortems: {pm_count} (>= {min_target} minimum, target {full_target})",
              True)
    else:
        check(f"Postmortems: {pm_count}/{min_target} minimum", False,
              "run: python scripts/extract_postmortem.py 20")
        all_pass = False

    if pm_files:
        valid, invalid = check_postmortem_quality(pm_files)
        check(f"  Valid JSON structure ({valid}/{pm_count})",
              valid == pm_count)
        if invalid:
            print("  Files with issues:")
            for name, issues in invalid[:3]:
                print(f"    - {name}: {issues}")

    # ---- Git initialized ----
    print("\nVersion control:")
    git_dir = Path(".git").is_dir()
    check("Git repo initialized", git_dir,
          "run: git init && git add . && git commit -m 'week 1'")

    # ---- Final verdict ----
    print("\n" + "=" * 60)
    if all_pass:
        print("  WEEK 1 COMPLETE. Ready for Week 2 (Codebase RAG).")
    else:
        print("  Some items incomplete. Fix the [FAIL] items above.")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
