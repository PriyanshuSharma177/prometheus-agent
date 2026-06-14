"""
PROMETHEUS — Code Retriever (RAG Layer)

Queries the codebase vector store. Given a natural-language question, returns
the most semantically similar code chunks with their metadata.

This is the "Retrieval" in Retrieval-Augmented Generation. The chunks returned
here become the context the LLM reasons over.
"""
from pathlib import Path
from dataclasses import dataclass

import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions


# Must match the embedding function used during indexing. Lazy-loaded.
_EMBED_FN = None

def get_embed_fn():
    global _EMBED_FN
    if _EMBED_FN is None:
        _EMBED_FN = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"
        )
    return _EMBED_FN


@dataclass
class RetrievalResult:
    symbol_name: str
    symbol_type: str
    filename: str
    start_line: int
    end_line: int
    code: str
    distance: float   # lower = more similar (cosine distance)

    @property
    def location(self):
        return f"{self.filename}:{self.start_line}-{self.end_line}"

    @property
    def similarity(self):
        # convert cosine distance to a 0-1 similarity score
        return round(1 - self.distance, 3)


class CodeRetriever:
    """Searches the codebase collection by semantic similarity."""

    def __init__(self, persist_dir: Path, collection_name: str = "codebase"):
        self.client = chromadb.PersistentClient(
            path=str(persist_dir),
            settings=Settings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_collection(
            name=collection_name,
            embedding_function=get_embed_fn(),
        )

    def search(self, query: str, top_k: int = 5,
               symbol_type: str = None) -> list[RetrievalResult]:
        """
        Find the top_k code chunks most relevant to the query.

        symbol_type: optionally filter to only "function", "method", or "class".
        """
        where = {"symbol_type": symbol_type} if symbol_type else None

        results = self.collection.query(
            query_texts=[query],
            n_results=top_k,
            where=where,
        )

        # ChromaDB returns parallel lists; unpack the first (only) query
        out = []
        docs = results["documents"][0]
        metas = results["metadatas"][0]
        dists = results["distances"][0]

        for doc, meta, dist in zip(docs, metas, dists):
            # The document is "type name in file\n\ncode" — strip the header back off
            code = doc.split("\n\n", 1)[-1]
            out.append(RetrievalResult(
                symbol_name=meta["symbol_name"],
                symbol_type=meta["symbol_type"],
                filename=meta["filename"],
                start_line=meta["start_line"],
                end_line=meta["end_line"],
                code=code,
                distance=dist,
            ))
        return out


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from config.settings import CHROMA_DIR

    retriever = CodeRetriever(CHROMA_DIR)
    query = " ".join(sys.argv[1:]) or "how are application routes registered"
    print(f"Query: {query}\n")
    for i, r in enumerate(retriever.search(query, top_k=5), 1):
        print(f"{i}. [{r.similarity}] {r.symbol_name}  ({r.location})")
