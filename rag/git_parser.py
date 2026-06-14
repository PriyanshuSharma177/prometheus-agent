"""
PROMETHEUS — Git History Parser (RAG Layer)

Uses GitPython to walk a repository's commit history and extract structured
data from each commit: who changed what, when, and why.

This feeds the "Deployment Collection" — the second of PROMETHEUS's three RAG
collections. It's what later lets the Git History Agent say:
  "This file was changed 2 days ago, and the incident appeared 2 days ago."
"""
from pathlib import Path
from dataclasses import dataclass, asdict, field

from git import Repo


@dataclass
class CommitRecord:
    """A single parsed commit."""
    commit_hash: str          # full sha
    short_hash: str           # first 8 chars
    author: str
    author_email: str
    timestamp: int            # unix epoch (for time-range filtering)
    date_str: str             # human-readable ISO date
    message: str              # full commit message
    summary: str              # first line of the message
    files_changed: list[str] = field(default_factory=list)
    num_files: int = 0
    insertions: int = 0
    deletions: int = 0

    def to_dict(self):
        return asdict(self)


class GitParser:
    """Extracts structured commit history from a git repository."""

    def __init__(self, repo_path: Path):
        self.repo_path = Path(repo_path)
        if not (self.repo_path / ".git").exists():
            raise ValueError(f"Not a git repo: {repo_path} (no .git folder)")
        self.repo = Repo(str(self.repo_path))

    def parse_commits(self, max_commits: int = None) -> list[CommitRecord]:
        """Walk commit history newest-first and extract each commit."""
        records = []
        commits = self.repo.iter_commits()

        for i, commit in enumerate(commits):
            if max_commits and i >= max_commits:
                break
            records.append(self._parse_commit(commit))
        return records

    def _parse_commit(self, commit) -> CommitRecord:
        # Files changed + line stats
        try:
            files = list(commit.stats.files.keys())
            total = commit.stats.total
            insertions = total.get("insertions", 0)
            deletions = total.get("deletions", 0)
        except Exception:
            files, insertions, deletions = [], 0, 0

        message = commit.message.strip()
        summary = message.splitlines()[0] if message else "(no message)"

        return CommitRecord(
            commit_hash=commit.hexsha,
            short_hash=commit.hexsha[:8],
            author=commit.author.name or "unknown",
            author_email=commit.author.email or "unknown",
            timestamp=int(commit.committed_date),
            date_str=commit.committed_datetime.isoformat(),
            message=message,
            summary=summary,
            files_changed=files,
            num_files=len(files),
            insertions=insertions,
            deletions=deletions,
        )


if __name__ == "__main__":
    import sys
    repo = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/demo_repo/flask")
    parser = GitParser(repo)
    commits = parser.parse_commits(max_commits=50)
    print(f"Parsed {len(commits)} commits from {repo}\n")
    print("Most recent 8 commits:")
    for c in commits[:8]:
        print(f"  {c.short_hash}  {c.date_str[:10]}  "
              f"{c.num_files} files  {c.summary[:50]}")
