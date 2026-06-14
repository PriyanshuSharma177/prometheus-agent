"""
PROMETHEUS — Git History Indexer (RAG Layer)

Takes CommitRecords from the git parser, embeds them, and stores them in a
separate ChromaDB collection ("git_history"). Timestamps are stored as integers
so we can do time-range queries ("commits in the 48 hours before the incident").
"""
from pathlib import Path

import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions

from rag.git_parser import GitParser, CommitRecord


_EMBED_FN = None

def get_embed_fn():
    global _EMBED_FN
    if _EMBED_FN is None:
        _EMBED_FN = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"
        )
    return _EMBED_FN


class GitIndexer:
    """Builds and manages the git history vector store."""

    def __init__(self, persist_dir: Path, collection_name: str = "git_history"):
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

    def build(self, commits: list[CommitRecord], reset: bool = True,
              batch_size: int = 100):
        collection = self._get_collection(reset=reset)

        ids, documents, metadatas = [], [], []
        for c in commits:
            # Embeddable text: the commit message + the files it touched.
            # This lets semantic search match on intent ("auth changes") AND
            # on filenames.
            files_str = ", ".join(c.files_changed[:20])
            embed_text = f"{c.message}\n\nFiles changed: {files_str}"

            ids.append(c.commit_hash)
            documents.append(embed_text)
            # ChromaDB metadata must be scalar — join file list into a string
            metadatas.append({
                "short_hash": c.short_hash,
                "author": c.author,
                "timestamp": c.timestamp,          # int → time-range filtering
                "date_str": c.date_str,
                "summary": c.summary[:200],
                "files_changed": "|".join(c.files_changed),  # pipe-joined
                "num_files": c.num_files,
                "insertions": c.insertions,
                "deletions": c.deletions,
            })

        total = len(ids)
        for start in range(0, total, batch_size):
            end = min(start + batch_size, total)
            collection.add(
                ids=ids[start:end],
                documents=documents[start:end],
                metadatas=metadatas[start:end],
            )
            print(f"  Indexed {end}/{total} commits...")

        print(f"Done. Git history collection now has {collection.count()} commits.")
        return collection

    def index_repo(self, repo_path: Path, max_commits: int = None, reset: bool = True):
        print(f"Parsing git history: {repo_path}")
        parser = GitParser(repo_path)
        commits = parser.parse_commits(max_commits=max_commits)
        print(f"Parsed {len(commits)} commits. Indexing into ChromaDB...")
        return self.build(commits, reset=reset)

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
    from config.settings import CHROMA_DIR, DEMO_REPO_DIR, DEMO_REPO_NAME

    repo = DEMO_REPO_DIR / DEMO_REPO_NAME
    indexer = GitIndexer(CHROMA_DIR)
    indexer.index_repo(repo, max_commits=100)
    print(indexer.stats())
