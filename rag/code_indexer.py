"""
PROMETHEUS — Code Indexer (RAG Layer)

Takes CodeChunks from the parser, embeds them, and stores them in ChromaDB.
ChromaDB uses the all-MiniLM-L6-v2 model by default (the same model the project
spec calls for) via a lightweight ONNX runtime, so no separate embedding step
is needed.

This builds the "Codebase Collection" — the first of PROMETHEUS's three RAG
collections.
"""
from pathlib import Path

import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions

from rag.code_parser import CodeParser, CodeChunk


# all-MiniLM-L6-v2: local, free, runs on CPU. The model the project spec calls for.
# Lazy-loaded so importing this module is fast and doesn't load the model until needed.
_EMBED_FN = None

def get_embed_fn():
    global _EMBED_FN
    if _EMBED_FN is None:
        _EMBED_FN = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"
        )
    return _EMBED_FN


class CodeIndexer:
    """Builds and manages the codebase vector store."""

    def __init__(self, persist_dir: Path, collection_name: str = "codebase"):
        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.collection_name = collection_name

        # PersistentClient writes the index to disk so it survives restarts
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

    # ----------------------------------------------------------------
    def build(self, chunks: list[CodeChunk], reset: bool = True, batch_size: int = 100):
        """Index a list of code chunks into ChromaDB."""
        collection = self._get_collection(reset=reset)

        # Build the text we embed: symbol name + type + code.
        # Including the name helps retrieval match on natural-language queries.
        ids, documents, metadatas = [], [], []
        seen_ids = set()

        for i, c in enumerate(chunks):
            # Ensure unique IDs (some symbol names repeat across overloads)
            cid = c.chunk_id
            if cid in seen_ids:
                cid = f"{cid}#{i}"
            seen_ids.add(cid)

            embed_text = (
                f"{c.symbol_type} {c.symbol_name} in {c.filename}\n\n{c.code}"
            )
            ids.append(cid)
            documents.append(embed_text)
            metadatas.append({
                "filename": c.filename,
                "symbol_name": c.symbol_name,
                "symbol_type": c.symbol_type,
                "start_line": c.start_line,
                "end_line": c.end_line,
            })

        # Add in batches (ChromaDB has a max batch size)
        total = len(ids)
        for start in range(0, total, batch_size):
            end = min(start + batch_size, total)
            collection.add(
                ids=ids[start:end],
                documents=documents[start:end],
                metadatas=metadatas[start:end],
            )
            print(f"  Indexed {end}/{total} chunks...")

        print(f"Done. Codebase collection now has {collection.count()} chunks.")
        return collection

    def index_repo(self, repo_path: Path, reset: bool = True):
        """Convenience: parse a repo directory and index it in one call."""
        print(f"Parsing repo: {repo_path}")
        parser = CodeParser()
        chunks = parser.parse_directory(repo_path)
        print(f"Parsed {len(chunks)} chunks. Indexing into ChromaDB...")
        return self.build(chunks, reset=reset)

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
    indexer = CodeIndexer(CHROMA_DIR)
    indexer.index_repo(repo)
    print(indexer.stats())
