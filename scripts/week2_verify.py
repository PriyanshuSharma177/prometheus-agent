"""
PROMETHEUS — Week 2 Deliverable Check

Verifies the codebase RAG pipeline is built and queryable.

Usage:
    python scripts/week2_verify.py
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
    print("  PROMETHEUS — Week 2 Verification")
    print("=" * 60 + "\n")

    all_pass = True

    # Demo repo present
    repo = DEMO_REPO_DIR / DEMO_REPO_NAME
    all_pass &= check("Demo repo present", repo.is_dir(),
                      "python scripts/clone_demo_repo.py")

    # RAG modules exist
    print("\nRAG modules:")
    for mod in ["rag/code_parser.py", "rag/code_indexer.py", "rag/code_retriever.py"]:
        all_pass &= check(f"  {mod}", Path(mod).is_file())

    # Index built
    print("\nVector index:")
    index_exists = (CHROMA_DIR / "chroma.sqlite3").exists()
    all_pass &= check("ChromaDB index built", index_exists,
                      "python scripts/build_index.py")

    # Try a real query end to end
    if index_exists:
        print("\nLive retrieval test:")
        try:
            from rag.code_retriever import CodeRetriever
            print("  (loading embedding model, may take a moment...)")
            retriever = CodeRetriever(CHROMA_DIR)
            results = retriever.search("how are routes registered", top_k=3)
            got_results = len(results) > 0
            all_pass &= check(f"  Query returned {len(results)} results", got_results)
            if got_results:
                top = results[0]
                print(f"          top hit: {top.symbol_name} ({top.location})")
                # Metadata sanity
                all_pass &= check("  Results have valid metadata",
                                  bool(top.filename and top.start_line))
        except Exception as e:
            all_pass = False
            check(f"  Retrieval failed: {e}", False)

    print("\n" + "=" * 60)
    if all_pass:
        print("  WEEK 2 COMPLETE. Codebase RAG is live.")
        print("  Next: Week 3 — git history indexing.")
    else:
        print("  Some items incomplete. Fix the [FAIL] items above.")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
