"""
PROMETHEUS — Stack Overflow Cache Warmer

Pre-fetches SO solutions for the most common error patterns PROMETHEUS will see.
Run this once. Each query uses ~2 API calls (search + answers).

Default 12 queries × 2 calls = 24 of your daily 300 free SO requests.

Usage:
    python scripts/fetch_stackoverflow.py
    python scripts/fetch_stackoverflow.py --query "django redis connection refused"
"""
import sys
import time
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import CHROMA_DIR
from rag.stackoverflow_indexer import StackOverflowIndexer


# High-frequency error patterns the agents will hit
DEFAULT_QUERIES = [
    ("python KeyError dict missing key", ["python"]),
    ("AttributeError NoneType has no attribute", ["python"]),
    ("TypeError NoneType not callable", ["python"]),
    ("ConnectionError connection refused", ["python"]),
    ("database connection pool exhausted timeout", ["python", "postgresql"]),
    ("TimeoutError request timed out python", ["python"]),
    ("MemoryError out of memory python", ["python"]),
    ("PermissionError permission denied python", ["python"]),
    ("flask 500 internal server error", ["python", "flask"]),
    ("flask session backend not initialized", ["python", "flask"]),
    ("redis connection pool exhausted", ["redis"]),
    ("django database is locked", ["python", "django"]),
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--query", default=None,
                        help="One-off query (default: warm up with 12 common patterns)")
    parser.add_argument("--page-size", type=int, default=4,
                        help="Results per query")
    args = parser.parse_args()

    queries = [(args.query, None)] if args.query else DEFAULT_QUERIES

    print("=" * 60)
    print("  PROMETHEUS — Stack Overflow Cache Warmer")
    print("=" * 60)
    print(f"Queries to fetch: {len(queries)}")
    print(f"Page size:        {args.page_size}\n")

    indexer = StackOverflowIndexer(CHROMA_DIR)
    print(f"Cache before: {indexer.stats()['count']} entries\n")

    total_added = 0
    quota_remaining = None

    for i, (q, tags) in enumerate(queries, 1):
        print(f"[{i}/{len(queries)}] '{q[:50]}'")
        try:
            res = indexer.fetch_and_index(q, tags=tags, page_size=args.page_size)
            print(f"   fetched {res['fetched']}, added {res['added_to_cache']} "
                  f"(quota remaining: {res['quota_remaining']})")
            total_added += res["added_to_cache"]
            quota_remaining = res["quota_remaining"]
            # Stop if we're running low on quota
            if quota_remaining is not None and quota_remaining < 5:
                print("   Quota low, stopping.")
                break
            time.sleep(1)   # be polite to the API
        except Exception as e:
            print(f"   ERROR: {e}")
            continue

    print(f"\n{'='*60}")
    print(f"Added {total_added} new entries to cache.")
    print(f"Cache now: {indexer.stats()['count']} entries")
    if quota_remaining is not None:
        print(f"SO API quota remaining today: {quota_remaining}")
    print('='*60)


if __name__ == "__main__":
    main()
