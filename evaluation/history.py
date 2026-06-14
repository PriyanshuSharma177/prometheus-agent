"""
PROMETHEUS — Evaluation Run History

Stores a snapshot of every evaluation run. Lets you show the iteration
arc — "v1: 84%, v2 with prompt fix: 93%, v3 with retry: 96%".

Storage: data/evaluation_reports/history.jsonl
(JSON-lines file, one snapshot per line, easy to append + read)
"""
import json
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


@dataclass
class HistorySnapshot:
    timestamp: str
    label: str                 # short name for this run (e.g. "v3 with retry")
    n_cases: int
    summary: dict              # full summary from evaluator
    notes: str = ""            # optional user note about what changed

    def to_dict(self):
        return asdict(self)


class HistoryStore:
    """Append-only run history."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def append(self, summary: dict, n_cases: int,
                label: Optional[str] = None,
                notes: str = "") -> HistorySnapshot:
        """Add a new snapshot. Label auto-generates from timestamp if not given."""
        now = datetime.now(timezone.utc)
        stamp = now.isoformat()
        if not label:
            existing = self.list_all()
            label = f"v{len(existing) + 1}"
        snap = HistorySnapshot(
            timestamp=stamp,
            label=label,
            n_cases=n_cases,
            summary=dict(summary),
            notes=notes,
        )
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(snap.to_dict()) + "\n")
        return snap

    def list_all(self) -> list[HistorySnapshot]:
        if not self.path.exists():
            return []
        snaps = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
                snaps.append(HistorySnapshot(**d))
            except Exception:
                continue
        return snaps

    def latest(self) -> Optional[HistorySnapshot]:
        all_snaps = self.list_all()
        return all_snaps[-1] if all_snaps else None

    def deltas_from_first(self) -> dict:
        """Return improvement from first run to latest, per metric."""
        snaps = self.list_all()
        if len(snaps) < 2:
            return {}
        first = snaps[0].summary
        latest = snaps[-1].summary
        result = {}
        for key in ["avg_overall_score", "category_accuracy", "severity_accuracy",
                    "file_recall", "fix_relevance", "postmortem_quality"]:
            f = first.get(key, 0)
            l = latest.get(key, 0)
            try:
                result[key] = round(l - f, 2)
            except TypeError:
                result[key] = 0
        return result
