"""
PROMETHEUS — Git History Retriever (RAG Layer)

Queries the git history collection two ways:
  1. Semantic   — "find commits about authentication changes"
  2. Time-range — "find all commits in the 48 hours before <incident time>"

The time-range capability is the key one for PROMETHEUS: given when an incident
started, it surfaces the commits most likely to have caused it.
"""
import time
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
class CommitResult:
    short_hash: str
    author: str
    date_str: str
    timestamp: int
    summary: str
    files_changed: list[str]
    num_files: int
    insertions: int
    deletions: int
    distance: float = None   # only set for semantic search

    @property
    def similarity(self):
        if self.distance is None:
            return None
        return round(1 - self.distance, 3)


def _meta_to_result(meta, distance=None):
    files = meta.get("files_changed", "")
    files_list = files.split("|") if files else []
    return CommitResult(
        short_hash=meta["short_hash"],
        author=meta["author"],
        date_str=meta["date_str"],
        timestamp=meta["timestamp"],
        summary=meta["summary"],
        files_changed=files_list,
        num_files=meta["num_files"],
        insertions=meta["insertions"],
        deletions=meta["deletions"],
        distance=distance,
    )


class GitRetriever:
    """Searches the git history collection."""

    def __init__(self, persist_dir: Path, collection_name: str = "git_history"):
        self.client = chromadb.PersistentClient(
            path=str(persist_dir),
            settings=Settings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_collection(
            name=collection_name,
            embedding_function=get_embed_fn(),
        )

    # ----------------------------------------------------------------
    # 1. Semantic search
    # ----------------------------------------------------------------
    def search(self, query: str, top_k: int = 5) -> list[CommitResult]:
        """Find commits semantically similar to the query."""
        results = self.collection.query(query_texts=[query], n_results=top_k)
        metas = results["metadatas"][0]
        dists = results["distances"][0]
        return [_meta_to_result(m, d) for m, d in zip(metas, dists)]

    # ----------------------------------------------------------------
    # 2. Time-range search (the PROMETHEUS-critical one)
    # ----------------------------------------------------------------
    def commits_in_window(self, end_timestamp: int,
                          hours_before: float = 48) -> list[CommitResult]:
        """
        Return all commits between (end_timestamp - hours_before) and end_timestamp,
        sorted newest-first. Used to find changes near an incident time.
        """
        start_ts = int(end_timestamp - hours_before * 3600)

        # ChromaDB requires a query for .query(); for pure metadata filtering
        # we use .get() with a where clause.
        results = self.collection.get(
            where={
                "$and": [
                    {"timestamp": {"$gte": start_ts}},
                    {"timestamp": {"$lte": int(end_timestamp)}},
                ]
            }
        )
        metas = results["metadatas"]
        commits = [_meta_to_result(m) for m in metas]
        commits.sort(key=lambda c: c.timestamp, reverse=True)
        return commits

    def recent_commits(self, hours_before: float = 48) -> list[CommitResult]:
        """Convenience: commits in the last N hours from now."""
        return self.commits_in_window(int(time.time()), hours_before)

    # ----------------------------------------------------------------
    # 3. Combined: commits near a time that also match a query
    # ----------------------------------------------------------------
    def commits_touching_file(self, filename: str,
                              top_k: int = 10) -> list[CommitResult]:
        """Find commits that changed a specific file."""
        # Semantic search biased by filename, then filter to actual matches
        results = self.search(filename, top_k=top_k * 3)
        matches = [c for c in results
                   if any(filename in f for f in c.files_changed)]
        return matches[:top_k]


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from config.settings import CHROMA_DIR

    retriever = GitRetriever(CHROMA_DIR)

    print("=== Semantic search: 'dependency updates' ===")
    for c in retriever.search("dependency updates", top_k=3):
        print(f"  [{c.similarity}] {c.short_hash} {c.summary[:50]}")

    print("\n=== Most recent commits in repo (last 1000 hours) ===")
    for c in retriever.recent_commits(hours_before=1000)[:5]:
        print(f"  {c.short_hash} {c.date_str[:10]} {c.summary[:50]}")
