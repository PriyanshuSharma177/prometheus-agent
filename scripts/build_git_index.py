"""
PROMETHEUS — Build Git History Index

Parses the demo repo's commit history and builds the git_history vector store.
This is the SECOND ChromaDB collection (the first was the codebase in Week 2).

Usage:
    python scripts/build_git_index.py
    python scripts/build_git_index.py --max-commits 200
    python scripts/build_git_index.py --repo path/to/other/repo
"""
import sys
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import CHROMA_DIR, DEMO_REPO_DIR, DEMO_REPO_NAME
from rag.git_indexer import GitIndexer


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=str, default=None)
    parser.add_argument("--max-commits", type=int, default=100,
                        help="How many recent commits to index (default 100)")
    args = parser.parse_args()

    repo_path = Path(args.repo) if args.repo else DEMO_REPO_DIR / DEMO_REPO_NAME

    if not (repo_path / ".git").exists():
        print(f"ERROR: not a git repo at {repo_path}")
        print("Run: python scripts/clone_demo_repo.py")
        sys.exit(1)

    print("=" * 60)
    print("  PROMETHEUS — Building Git History Index")
    print("=" * 60)
    print(f"Repo:        {repo_path}")
    print(f"Max commits: {args.max_commits}")
    print(f"Index dir:   {CHROMA_DIR}\n")

    indexer = GitIndexer(CHROMA_DIR)
    indexer.index_repo(repo_path, max_commits=args.max_commits, reset=True)

    print("\n" + "=" * 60)
    print("  Git index built. Try querying it:")
    print("    python scripts/query_git.py")
    print("=" * 60)


if __name__ == "__main__":
    main()
