"""
PROMETHEUS — Stack Overflow Quick Test

Single-query test that exercises both the live API and the cache:
  1. Searches cached results
  2. If nothing relevant, fetches fresh from SO
  3. Searches cache again
  4. Shows what would feed the investigator

Usage:
    python scripts/test_stackoverflow.py "python AttributeError NoneType"
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import CHROMA_DIR
from rag.stackoverflow_indexer import StackOverflowIndexer
from rag.stackoverflow_retriever import StackOverflowRetriever


def main():
    query = " ".join(sys.argv[1:]) or "python AttributeError NoneType has no attribute"

    print("=" * 60)
    print("  PROMETHEUS — Stack Overflow Test")
    print("=" * 60)
    print(f"Query: {query}\n")

    indexer = StackOverflowIndexer(CHROMA_DIR)
    retriever = StackOverflowRetriever(CHROMA_DIR)

    print(f"[Step 1] Cache currently has {retriever.count()} entries")

    print("[Step 2] Searching cache...")
    cached = retriever.search(query, top_k=3)
    if cached:
        top_sim = max(c.similarity for c in cached)
        print(f"          {len(cached)} cached hits, top similarity {top_sim}")
    else:
        print("          cache empty for this topic")

    # If weak match, fetch from API
    if not cached or max((c.similarity for c in cached), default=0) < 0.5:
        print("\n[Step 3] Fetching fresh from Stack Overflow API...")
        try:
            res = indexer.fetch_and_index(query, page_size=4)
            print(f"          fetched {res['fetched']}, "
                  f"added {res['added_to_cache']} new "
                  f"(quota remaining: {res['quota_remaining']})")
            cached = retriever.search(query, top_k=3)
        except Exception as e:
            print(f"          API error: {e}")

    print(f"\n[Step 4] Top-3 results for the investigator:\n")
    for m in cached:
        print(f"  [{m.similarity}] {m.title}")
        print(f"      Q score: {m.question_score}, A score: {m.answer_score}")
        print(f"      tags: {m.tags[:4]}")
        print(f"      {m.link}")
        if m.answer_preview:
            preview = m.answer_preview[:200].replace("\n", " ")
            print(f"      answer: {preview}...")
        print()


if __name__ == "__main__":
    main()
