"""
PROMETHEUS — Postmortem Parser (RAG Layer)

Loads the postmortem JSON files (collected in Week 1 by extract_postmortem.py)
and turns them into typed records ready for embedding.

This feeds the THIRD ChromaDB collection: incident_history.
That's the one the Similar Incident Agent will query in Month 3.
"""
import json
from pathlib import Path
from dataclasses import dataclass, field, asdict


@dataclass
class PostmortemRecord:
    incident_id: str
    company: str
    date: str
    duration_minutes: int = 0
    affected_services: list[str] = field(default_factory=list)
    estimated_users_impacted: int = 0
    root_cause_type: str = ""
    root_cause_summary: str = ""
    resolution: str = ""
    prevention_measures: list[str] = field(default_factory=list)
    timeline_text: str = ""
    source_url: str = ""

    def to_dict(self):
        return asdict(self)

    def embed_text(self) -> str:
        """
        Build the text we'll embed. The goal: maximize semantic match against
        a description of a NEW incident. So we lead with root cause and services.
        """
        parts = [
            f"Root cause ({self.root_cause_type}): {self.root_cause_summary}",
            f"Services affected: {', '.join(self.affected_services)}",
            f"Resolution: {self.resolution}",
        ]
        if self.prevention_measures:
            parts.append("Prevention: " + "; ".join(self.prevention_measures))
        if self.timeline_text:
            parts.append("Timeline: " + self.timeline_text[:400])
        return "\n".join(parts)


class PostmortemParser:
    """Loads postmortems from disk."""

    def load_directory(self, dir_path: Path) -> list[PostmortemRecord]:
        records = []
        for f in sorted(Path(dir_path).glob("*.json")):
            try:
                rec = self._load_file(f)
                if rec:
                    records.append(rec)
            except Exception as e:
                print(f"  Skipping {f.name}: {e}")
        return records

    def _load_file(self, path: Path) -> PostmortemRecord:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)

        # Skip if it's our schema example or has parse errors
        if "_parse_error" in data:
            return None
        if not data.get("incident_id"):
            return None

        # Flatten timeline into searchable text
        timeline = data.get("timeline") or []
        timeline_text = " | ".join(
            f"{e.get('time','?')}: {e.get('event','')}"
            for e in timeline if isinstance(e, dict)
        )

        return PostmortemRecord(
            incident_id=data.get("incident_id", path.stem),
            company=data.get("company", "unknown"),
            date=str(data.get("date", "unknown")),
            duration_minutes=int(data.get("duration_minutes") or 0),
            affected_services=list(data.get("affected_services") or []),
            estimated_users_impacted=int(data.get("estimated_users_impacted") or 0),
            root_cause_type=str(data.get("root_cause_type") or ""),
            root_cause_summary=str(data.get("root_cause_summary") or ""),
            resolution=str(data.get("resolution") or ""),
            prevention_measures=list(data.get("prevention_measures") or []),
            timeline_text=timeline_text,
            source_url=str(data.get("source_url") or ""),
        )


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from config.settings import POSTMORTEMS_DIR

    parser = PostmortemParser()
    records = parser.load_directory(POSTMORTEMS_DIR)
    print(f"Loaded {len(records)} postmortems")
    for r in records[:5]:
        print(f"  - [{r.root_cause_type}] {r.company} {r.date}: "
              f"{r.root_cause_summary[:60]}")
