"""
PROMETHEUS — Week 8 Deliverable Check

Verifies the Stack Overflow knowledge base integration.

Usage:
    python scripts/week8_verify.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import CHROMA_DIR


PASS = "[PASS]"
FAIL = "[FAIL]"


def check(label, condition, fix=""):
    print(f"  {PASS if condition else FAIL}  {label}")
    if not condition and fix:
        print(f"          fix: {fix}")
    return condition


def main():
    print("\n" + "=" * 60)
    print("  PROMETHEUS — Week 8 Verification")
    print("=" * 60 + "\n")

    all_pass = True

    print("New modules:")
    files = [
        "rag/stackoverflow_client.py",
        "rag/stackoverflow_indexer.py",
        "rag/stackoverflow_retriever.py",
        "scripts/fetch_stackoverflow.py",
        "scripts/test_stackoverflow.py",
        "ui/pages/7_StackOverflow.py",
    ]
    for f in files:
        all_pass &= check(f"  {f}", Path(f).is_file())

    # All 4 RAG collections
    print("\nAll FOUR RAG collections (Month 2 goal):")
    if (CHROMA_DIR / "chroma.sqlite3").exists():
        try:
            import chromadb
            from chromadb.config import Settings
            client = chromadb.PersistentClient(
                path=str(CHROMA_DIR),
                settings=Settings(anonymized_telemetry=False),
            )
            collections = {c.name: c for c in client.list_collections()}
            for name, fix in [
                ("codebase", "python scripts/build_index.py"),
                ("git_history", "python scripts/build_git_index.py"),
                ("incident_history", "python scripts/build_postmortem_index.py"),
                ("stackoverflow", "python scripts/fetch_stackoverflow.py"),
            ]:
                exists = name in collections
                all_pass &= check(f"  {name}", exists, fix)
                if exists:
                    print(f"          count: {collections[name].count()}")
        except Exception as e:
            all_pass = False
            check(f"  ChromaDB error: {e}", False)
    else:
        all_pass = False
        check("  ChromaDB present", False, "build the indexes")

    # Investigator updated with SO
    print("\nInvestigator integration:")
    try:
        from agents.investigator import Investigator, InvestigationReport
        report = InvestigationReport()
        all_pass &= check("  InvestigationReport has stackoverflow_matches",
                          hasattr(report, "stackoverflow_matches"))
    except Exception as e:
        all_pass = False
        check(f"  Import error: {e}", False)

    # Client smoke test (no network call)
    print("\nSO client smoke test:")
    try:
        from rag.stackoverflow_client import _strip_html, SOQuestion
        # HTML stripping
        stripped = _strip_html("<p>Hello <code>world</code></p>")
        all_pass &= check("  HTML stripper works", "world" in stripped)
        # Dataclass
        q = SOQuestion(question_id=1, title="test", question_body="body")
        all_pass &= check("  SOQuestion serializes", q.to_dict()["question_id"] == 1)
        all_pass &= check("  embed_text non-empty", bool(q.embed_text()))
    except Exception as e:
        all_pass = False
        check(f"  Client error: {e}", False)

    print("\n" + "=" * 60)
    if all_pass:
        print("  WEEK 8 COMPLETE. Month 2 done.")
        print("\n  Try it:")
        print("    python scripts/fetch_stackoverflow.py    # warms cache")
        print('    python scripts/test_stackoverflow.py "python KeyError dict"')
        print("\n  Next: Month 3 begins — LangGraph multi-agent system.")
    else:
        print("  Some items incomplete. Fix the [FAIL] items above.")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
