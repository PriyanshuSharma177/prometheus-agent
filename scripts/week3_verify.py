"""
PROMETHEUS — Week 3 Deliverable Check

Verifies git history is parsed, indexed, and queryable (semantic + time-range).

Usage:
    python scripts/week3_verify.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import CHROMA_DIR, DEMO_REPO_DIR, DEMO_REPO_NAME


PASS = "[PASS]"
FAIL = "[FAIL]"


def check(label, condition, fix=""):
    print(f"  {PASS if condition else FAIL}  {label}")
    if not condition and fix:
        print(f"          fix: {fix}")
    return condition


def main():
    print("\n" + "=" * 60)
    print("  PROMETHEUS — Week 3 Verification")
    print("=" * 60 + "\n")

    all_pass = True

    # Repo has git history
    repo = DEMO_REPO_DIR / DEMO_REPO_NAME
    has_git = (repo / ".git").exists()
    all_pass &= check("Demo repo has git history", has_git,
                      "python scripts/clone_demo_repo.py")

    # Modules
    print("\nGit RAG modules:")
    for mod in ["rag/git_parser.py", "rag/git_indexer.py", "rag/git_retriever.py"]:
        all_pass &= check(f"  {mod}", Path(mod).is_file())

    # Both collections should exist now
    print("\nVector collections:")
    try:
        import chromadb
        from chromadb.config import Settings
        client = chromadb.PersistentClient(
            path=str(CHROMA_DIR),
            settings=Settings(anonymized_telemetry=False),
        )
        names = [c.name for c in client.list_collections()]
        all_pass &= check("  'codebase' collection (Week 2)", "codebase" in names,
                          "python scripts/build_index.py")
        all_pass &= check("  'git_history' collection (Week 3)",
                          "git_history" in names,
                          "python scripts/build_git_index.py")
    except Exception as e:
        all_pass = False
        check(f"  ChromaDB error: {e}", False)

    # Live git retrieval test
    if has_git and (CHROMA_DIR / "chroma.sqlite3").exists():
        print("\nLive git retrieval test:")
        try:
            from rag.git_retriever import GitRetriever
            print("  (loading embedding model...)")
            ret = GitRetriever(CHROMA_DIR)

            sem = ret.search("update dependencies", top_k=3)
            all_pass &= check(f"  Semantic search returned {len(sem)} commits",
                              len(sem) > 0)

            recent = ret.recent_commits(hours_before=100000)
            all_pass &= check(f"  Time-window query returned {len(recent)} commits",
                              len(recent) > 0)
            if recent:
                c = recent[0]
                print(f"          newest commit: {c.short_hash} {c.date_str[:10]}")
                all_pass &= check("  Commits have timestamp metadata",
                                  c.timestamp > 0)
        except Exception as e:
            all_pass = False
            check(f"  Retrieval failed: {e}", False)

    print("\n" + "=" * 60)
    if all_pass:
        print("  WEEK 3 COMPLETE. Codebase + Git history both indexed.")
        print("  Next: Week 4 — Streamlit interface to tie it together.")
    else:
        print("  Some items incomplete. Fix the [FAIL] items above.")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
