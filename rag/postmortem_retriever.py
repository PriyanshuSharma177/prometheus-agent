"""
PROMETHEUS — Postmortem Retriever (RAG Layer)

Searches the incident_history collection for past incidents similar to
a new one. This is what feeds the Similar Incident Agent in Month 3.
"""
from pathlib import Path
from dataclasses import dataclass

import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions


_EMBED_FN = None

def get_embed_fn():
    global _EMBED_FN
    if _EMBED_FN is None:
        _EMBED_FN = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"
        )
    return _EMBED_FN


@dataclass
class PostmortemMatch:
    incident_id: str
    company: str
    date: str
    duration_minutes: int
    root_cause_type: str
    root_cause_summary: str
    resolution: str
    affected_services: list[str]
    estimated_users_impacted: int
    source_url: str
    distance: float

    @property
    def similarity(self):
        return round(1 - self.distance, 3)


class PostmortemRetriever:
    """Semantic search over past incident postmortems."""

    def __init__(self, persist_dir: Path,
                 collection_name: str = "incident_history"):
        self.client = chromadb.PersistentClient(
            path=str(persist_dir),
            settings=Settings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_collection(
            name=collection_name,
            embedding_function=get_embed_fn(),
        )

    def search(self, query: str, top_k: int = 3,
               root_cause_type: str = None) -> list[PostmortemMatch]:
        """Find past incidents similar to the given query."""
        where = {"root_cause_type": root_cause_type} if root_cause_type else None
        results = self.collection.query(
            query_texts=[query],
            n_results=top_k,
            where=where,
        )
        metas = results["metadatas"][0]
        dists = results["distances"][0]

        out = []
        for m, d in zip(metas, dists):
            services = m.get("affected_services", "")
            services_list = services.split("|") if services else []
            out.append(PostmortemMatch(
                incident_id=m["incident_id"],
                company=m["company"],
                date=m["date"],
                duration_minutes=m.get("duration_minutes", 0),
                root_cause_type=m.get("root_cause_type", ""),
                root_cause_summary=m.get("root_cause_summary", ""),
                resolution=m.get("resolution", ""),
                affected_services=services_list,
                estimated_users_impacted=m.get("estimated_users_impacted", 0),
                source_url=m.get("source_url", ""),
                distance=d,
            ))
        return out


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from config.settings import CHROMA_DIR

    ret = PostmortemRetriever(CHROMA_DIR)
    q = " ".join(sys.argv[1:]) or "database connection pool exhaustion"
    print(f"Query: {q}\n")
    for m in ret.search(q, top_k=3):
        print(f"  [{m.similarity}] {m.company} {m.date} ({m.root_cause_type})")
        print(f"      {m.root_cause_summary[:100]}")
        print()
