"""
PROMETHEUS — Git History Query Tool

Explore the git history index. Three query types:

  1. Semantic:   "what commits changed authentication"
  2. Recent:     recent <hours>      → commits in the last N hours
  3. File:       file <name>         → commits that touched a file

Usage:
    python scripts/query_git.py
    python scripts/query_git.py "dependency updates"
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import CHROMA_DIR
from rag.git_retriever import GitRetriever


def print_commit(c, show_sim=False):
    sim = f"[{c.similarity}] " if (show_sim and c.similarity is not None) else ""
    print(f"  {sim}{c.short_hash}  {c.date_str[:10]}  "
          f"({c.num_files} files, +{c.insertions}/-{c.deletions})")
    print(f"      {c.summary[:70]}")
    if c.files_changed:
        preview = ", ".join(c.files_changed[:4])
        more = f" (+{len(c.files_changed)-4} more)" if len(c.files_changed) > 4 else ""
        print(f"      files: {preview}{more}")


def run(query, retriever):
    parts = query.split(maxsplit=1)
    cmd = parts[0].lower()

    if cmd == "recent":
        hours = float(parts[1]) if len(parts) > 1 else 168  # default 1 week
        commits = retriever.recent_commits(hours_before=hours)
        print(f"\n{len(commits)} commits in the last {hours:.0f} hours:\n")
        for c in commits[:15]:
            print_commit(c)

    elif cmd == "file":
        if len(parts) < 2:
            print("Usage: file <filename>")
            return
        commits = retriever.commits_touching_file(parts[1], top_k=10)
        print(f"\n{len(commits)} commits touching '{parts[1]}':\n")
        for c in commits:
            print_commit(c)

    else:
        # Default: semantic search
        commits = retriever.search(query, top_k=5)
        print(f"\nTop {len(commits)} commits matching '{query}':\n")
        for c in commits:
            print_commit(c, show_sim=True)


def main():
    if not (CHROMA_DIR / "chroma.sqlite3").exists():
        print("ERROR: No index found. Build it first:")
        print("    python scripts/build_git_index.py")
        sys.exit(1)

    print("Loading git retriever (first load downloads embedding model)...")
    retriever = GitRetriever(CHROMA_DIR)

    # One-shot mode
    if len(sys.argv) > 1:
        run(" ".join(sys.argv[1:]), retriever)
        return

    # Interactive
    print("\n" + "=" * 60)
    print("  PROMETHEUS — Git History Q&A")
    print("=" * 60)
    print("\nCommands:")
    print("  <any text>          semantic search of commit messages")
    print("  recent <hours>      commits in the last N hours")
    print("  file <name>         commits that touched a file")
    print("  quit                exit")

    while True:
        try:
            q = input("\ngit> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye.")
            break
        if q.lower() in ("quit", "exit", "q"):
            break
        if not q:
            continue
        run(q, retriever)


if __name__ == "__main__":
    main()
