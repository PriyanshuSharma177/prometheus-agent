"""
PROMETHEUS — Postmortem Indexer (RAG Layer)

The THIRD ChromaDB collection: incident_history.

Indexes the postmortem JSON files collected in Week 1. The embedding text
focuses on root cause + services so that semantic search against a new
incident description finds the closest past matches.
"""
from pathlib import Path

import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions

from rag.postmortem_parser import PostmortemParser, PostmortemRecord


_EMBED_FN = None

def get_embed_fn():
    global _EMBED_FN
    if _EMBED_FN is None:
        _EMBED_FN = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"
        )
    return _EMBED_FN


class PostmortemIndexer:
    """Builds and manages the incident_history vector store."""

    def __init__(self, persist_dir: Path,
                 collection_name: str = "incident_history"):
        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.collection_name = collection_name
        self.client = chromadb.PersistentClient(
            path=str(self.persist_dir),
            settings=Settings(anonymized_telemetry=False),
        )

    def _get_collection(self, reset: bool = False):
        if reset:
            try:
                self.client.delete_collection(self.collection_name)
            except Exception:
                pass
        return self.client.get_or_create_collection(
            name=self.collection_name,
            embedding_function=get_embed_fn(),
            metadata={"hnsw:space": "cosine"},
        )

    def build(self, records: list[PostmortemRecord], reset: bool = True,
              batch_size: int = 50):
        collection = self._get_collection(reset=reset)

        ids, documents, metadatas = [], [], []
        seen_ids = set()
        for r in records:
            cid = r.incident_id
            # Ensure uniqueness
            while cid in seen_ids:
                cid = f"{cid}_{len(seen_ids)}"
            seen_ids.add(cid)

            ids.append(cid)
            documents.append(r.embed_text())
            # ChromaDB metadata must be scalar
            metadatas.append({
                "incident_id": r.incident_id,
                "company": r.company,
                "date": r.date,
                "duration_minutes": r.duration_minutes,
                "root_cause_type": r.root_cause_type,
                "root_cause_summary": r.root_cause_summary[:300],
                "resolution": r.resolution[:300],
                "affected_services": "|".join(r.affected_services),
                "estimated_users_impacted": r.estimated_users_impacted,
                "source_url": r.source_url,
            })

        total = len(ids)
        for start in range(0, total, batch_size):
            end = min(start + batch_size, total)
            collection.add(
                ids=ids[start:end],
                documents=documents[start:end],
                metadatas=metadatas[start:end],
            )
            print(f"  Indexed {end}/{total} postmortems...")

        print(f"Done. incident_history collection now has "
              f"{collection.count()} postmortems.")
        return collection

    def index_directory(self, dir_path: Path, reset: bool = True):
        print(f"Loading postmortems from: {dir_path}")
        parser = PostmortemParser()
        records = parser.load_directory(dir_path)
        print(f"Parsed {len(records)} postmortems. Indexing into ChromaDB...")
        return self.build(records, reset=reset)

    def stats(self):
        collection = self._get_collection(reset=False)
        return {
            "collection": self.collection_name,
            "count": collection.count(),
            "persist_dir": str(self.persist_dir),
        }


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from config.settings import CHROMA_DIR, POSTMORTEMS_DIR

    indexer = PostmortemIndexer(CHROMA_DIR)
    indexer.index_directory(POSTMORTEMS_DIR)
    print(indexer.stats())
