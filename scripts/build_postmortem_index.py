"""
PROMETHEUS — Build Postmortem (Incident History) Index

Indexes the postmortem JSON files into the THIRD ChromaDB collection.
After this, you have all three RAG collections live:
  - codebase
  - git_history
  - incident_history

Usage:
    python scripts/build_postmortem_index.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import CHROMA_DIR, POSTMORTEMS_DIR
from rag.postmortem_indexer import PostmortemIndexer


def main():
    if not POSTMORTEMS_DIR.exists() or not any(POSTMORTEMS_DIR.glob("*.json")):
        print(f"ERROR: no postmortems found at {POSTMORTEMS_DIR}")
        print("Run: python scripts/extract_postmortem.py 20")
        sys.exit(1)

    print("=" * 60)
    print("  PROMETHEUS — Building Postmortem Index")
    print("=" * 60)
    print(f"Source:    {POSTMORTEMS_DIR}")
    print(f"Index dir: {CHROMA_DIR}\n")

    indexer = PostmortemIndexer(CHROMA_DIR)
    indexer.index_directory(POSTMORTEMS_DIR, reset=True)

    print("\n" + "=" * 60)
    print("  Done. All 3 RAG collections live.")
    print("=" * 60)


if __name__ == "__main__":
    main()
