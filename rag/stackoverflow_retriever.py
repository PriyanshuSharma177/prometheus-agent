"""
PROMETHEUS — Stack Overflow Retriever

Semantic search over the cached SO question+answer pairs.

Two modes:
  1. cache-only — search whatever's already in the local ChromaDB cache
  2. auto-fetch — if cache is empty/weak, fetch fresh from SO API first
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
class SOMatch:
    question_id: int
    title: str
    question_score: int
    answer_score: int
    answer_preview: str
    tags: list[str]
    link: str
    distance: float

    @property
    def similarity(self):
        return round(1 - self.distance, 3)


class StackOverflowRetriever:
    """Searches the cached SO knowledge base."""

    def __init__(self, persist_dir: Path,
                 collection_name: str = "stackoverflow"):
        self.client = chromadb.PersistentClient(
            path=str(persist_dir),
            settings=Settings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            embedding_function=get_embed_fn(),
        )

    def count(self) -> int:
        return self.collection.count()

    def search(self, query: str, top_k: int = 3,
               auto_fetch: bool = False,
               min_similarity: float = 0.4) -> list[SOMatch]:
        """
        Search cached SO results.

        auto_fetch: if no good matches in cache, fetch fresh from API.
        min_similarity: threshold below which we consider cache "weak".
        """
        # Try cache first
        results = self._search_cache(query, top_k=top_k)

        # If cache is empty or matches are weak, fetch from API
        cache_weak = (not results
                      or max((r.similarity for r in results), default=0)
                         < min_similarity)
        if auto_fetch and cache_weak:
            try:
                from rag.stackoverflow_indexer import StackOverflowIndexer
                indexer = StackOverflowIndexer(
                    Path(self.collection._client._system.settings.persist_directory)
                    if hasattr(self.collection, "_client")
                    else Path("data/chroma_db")
                )
                indexer.fetch_and_index(query, page_size=top_k)
                # Search again with the new data
                results = self._search_cache(query, top_k=top_k)
            except Exception as e:
                # Fall back to whatever we have
                pass

        return results

    def _search_cache(self, query: str, top_k: int) -> list[SOMatch]:
        if self.count() == 0:
            return []
        out = self.collection.query(query_texts=[query], n_results=top_k)
        metas = out["metadatas"][0]
        dists = out["distances"][0]
        results = []
        for m, d in zip(metas, dists):
            results.append(SOMatch(
                question_id=m["question_id"],
                title=m["title"],
                question_score=m["question_score"],
                answer_score=m["answer_score"],
                answer_preview=m.get("answer_preview", ""),
                tags=m.get("tags", "").split("|") if m.get("tags") else [],
                link=m["link"],
                distance=d,
            ))
        return results


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from config.settings import CHROMA_DIR

    ret = StackOverflowRetriever(CHROMA_DIR)
    print(f"SO cache contains {ret.count()} entries")
    if ret.count() == 0:
        print("Cache is empty. Run: python scripts/fetch_stackoverflow.py")
        sys.exit(0)
    q = " ".join(sys.argv[1:]) or "session attribute error"
    print(f"\nSearching: {q}\n")
    for m in ret.search(q, top_k=3):
        print(f"  [{m.similarity}] {m.title}")
        print(f"      score: Q{m.question_score} A{m.answer_score} · tags: {m.tags[:3]}")
        print(f"      {m.link}")
        print()
