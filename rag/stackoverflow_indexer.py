"""
PROMETHEUS — Stack Overflow Indexer (4th ChromaDB collection)

Caches SO question+answer pairs locally so repeat queries don't burn API quota.
Combined with semantic search, the cache becomes a queryable knowledge base.

After this, you have all FOUR RAG collections:
  - codebase           (Week 2)
  - git_history        (Week 3)
  - incident_history   (Week 7)
  - stackoverflow      (Week 8 — this file)
"""
from pathlib import Path

import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions

from rag.stackoverflow_client import SOQuestion, fetch_solutions


_EMBED_FN = None

def get_embed_fn():
    global _EMBED_FN
    if _EMBED_FN is None:
        _EMBED_FN = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"
        )
    return _EMBED_FN


class StackOverflowIndexer:
    """Caches and indexes SO solutions for repeat queries."""

    def __init__(self, persist_dir: Path,
                 collection_name: str = "stackoverflow"):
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

    def existing_question_ids(self) -> set[int]:
        """Return the question IDs already cached so we skip re-fetching."""
        try:
            col = self._get_collection(reset=False)
            data = col.get()
            ids = data.get("ids", []) or []
            return {int(i.split("_")[-1]) for i in ids if i.startswith("so_")}
        except Exception:
            return set()

    def add_questions(self, questions: list[SOQuestion]) -> int:
        """Insert new SO questions into the cache. Skips ones already cached."""
        if not questions:
            return 0

        collection = self._get_collection(reset=False)
        existing = self.existing_question_ids()
        new = [q for q in questions if q.question_id not in existing]
        if not new:
            return 0

        ids, documents, metadatas = [], [], []
        for q in new:
            ids.append(f"so_{q.question_id}")
            documents.append(q.embed_text())
            metadatas.append({
                "title": q.title[:300],
                "question_id": q.question_id,
                "question_score": q.question_score,
                "answer_score": q.answer_score,
                "tags": "|".join(q.tags),
                "link": q.link,
                "has_accepted_answer": q.is_accepted,
                "answer_preview": q.answer_body[:500],
            })

        collection.add(ids=ids, documents=documents, metadatas=metadatas)
        return len(new)

    def fetch_and_index(self, query: str, tags: list[str] = None,
                         page_size: int = 5) -> dict:
        """Fetch fresh from SO and add new results to the cache."""
        questions, quota = fetch_solutions(query, tags=tags, page_size=page_size)
        added = self.add_questions(questions)
        return {
            "query": query,
            "fetched": len(questions),
            "added_to_cache": added,
            "quota_remaining": quota.get("quota_remaining"),
        }

    def stats(self) -> dict:
        collection = self._get_collection(reset=False)
        return {
            "collection": self.collection_name,
            "count": collection.count(),
        }


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from config.settings import CHROMA_DIR

    idx = StackOverflowIndexer(CHROMA_DIR)
    query = " ".join(sys.argv[1:]) or "AttributeError NoneType has no attribute"
    print(f"Fetching SO results for: {query}")
    result = idx.fetch_and_index(query)
    print(result)
    print(f"Cache now has: {idx.stats()['count']} entries")
