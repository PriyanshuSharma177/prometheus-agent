"""
PROMETHEUS — Build Codebase Index

Parses the demo repo (Flask) and builds the codebase vector store in ChromaDB.
Run this once. It persists to disk, so you only rebuild when code changes.

Usage:
    python scripts/build_index.py
    python scripts/build_index.py --repo path/to/other/repo
"""
import sys
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import CHROMA_DIR, DEMO_REPO_DIR, DEMO_REPO_NAME
from rag.code_indexer import CodeIndexer


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=str, default=None,
                        help="Path to repo to index (default: demo Flask repo)")
    args = parser.parse_args()

    repo_path = Path(args.repo) if args.repo else DEMO_REPO_DIR / DEMO_REPO_NAME

    if not repo_path.exists():
        print(f"ERROR: repo not found at {repo_path}")
        print("Run: python scripts/clone_demo_repo.py")
        sys.exit(1)

    print("=" * 60)
    print("  PROMETHEUS — Building Codebase Index")
    print("=" * 60)
    print(f"Repo:       {repo_path}")
    print(f"Index dir:  {CHROMA_DIR}")
    print("\nFirst run will download the embedding model (~90MB). Be patient.\n")

    indexer = CodeIndexer(CHROMA_DIR)
    indexer.index_repo(repo_path, reset=True)

    print("\n" + "=" * 60)
    print("  Index built. Try querying it:")
    print('    python scripts/query_codebase.py')
    print("=" * 60)


if __name__ == "__main__":
    main()
