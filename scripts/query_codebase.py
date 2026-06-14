"""
PROMETHEUS — Codebase Query Tool (Interactive RAG)

This is the full Retrieval-Augmented Generation loop:
  1. You ask a question in plain English
  2. Retriever finds the most relevant code chunks (Retrieval)
  3. Groq Llama 3.3 70B answers using those chunks as context (Generation)

Two modes:
  - Default: LLM answers your question using retrieved code
  - --raw:   just show the retrieved chunks, no LLM

Usage:
    python scripts/query_codebase.py
    python scripts/query_codebase.py --raw
    python scripts/query_codebase.py "how are routes registered"
"""
import sys
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import CHROMA_DIR, GROQ_API_KEY, GROQ_MODEL
from rag.code_retriever import CodeRetriever


ANSWER_PROMPT = """You are a senior engineer helping someone understand a codebase.
Answer the question using ONLY the code context provided. Be specific — reference
function names and file locations. If the context doesn't contain the answer, say so.

QUESTION:
{question}

RELEVANT CODE:
{context}

Answer clearly and concisely. Cite the specific functions and files you used."""


def format_context(results):
    """Turn retrieval results into a context string for the LLM."""
    blocks = []
    for r in results:
        blocks.append(
            f"--- {r.symbol_name} ({r.location}) ---\n{r.code}"
        )
    return "\n\n".join(blocks)


def answer_with_llm(question, results, llm):
    context = format_context(results)
    prompt = ANSWER_PROMPT.format(question=question, context=context)
    response = llm.invoke(prompt)
    return response.content


def print_raw(results):
    print(f"\nTop {len(results)} relevant code chunks:\n")
    for i, r in enumerate(results, 1):
        print(f"{i}. [{r.symbol_type}] {r.symbol_name}")
        print(f"   Location: {r.location}")
        print(f"   Similarity: {r.similarity}")
        # Show first 4 lines of the code as preview
        preview = "\n".join(r.code.splitlines()[:4])
        print(f"   Preview:\n      " + preview.replace("\n", "\n      "))
        print()


def run_query(question, retriever, llm, raw_mode, top_k=5):
    results = retriever.search(question, top_k=top_k)
    if not results:
        print("No relevant code found.")
        return

    if raw_mode:
        print_raw(results)
    else:
        print("\nSearching codebase and reasoning...\n")
        answer = answer_with_llm(question, results, llm)
        print("ANSWER:")
        print("-" * 60)
        print(answer)
        print("-" * 60)
        print("\nSources used:")
        for r in results:
            print(f"  - {r.symbol_name} ({r.location})")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("question", nargs="*", help="Your question (optional)")
    parser.add_argument("--raw", action="store_true",
                        help="Show retrieved chunks only, skip LLM")
    parser.add_argument("--top-k", type=int, default=5)
    args = parser.parse_args()

    # Check index exists
    if not (CHROMA_DIR / "chroma.sqlite3").exists():
        print("ERROR: No index found. Build it first:")
        print("    python scripts/build_index.py")
        sys.exit(1)

    print("Loading retriever (first load downloads embedding model)...")
    retriever = CodeRetriever(CHROMA_DIR)

    llm = None
    if not args.raw:
        if not GROQ_API_KEY:
            print("WARNING: no GROQ_API_KEY, falling back to --raw mode")
            args.raw = True
        else:
            from langchain_groq import ChatGroq
            llm = ChatGroq(model=GROQ_MODEL, api_key=GROQ_API_KEY, temperature=0)

    # One-shot mode if question passed as argument
    if args.question:
        run_query(" ".join(args.question), retriever, llm, args.raw, args.top_k)
        return

    # Interactive REPL
    print("\n" + "=" * 60)
    print("  PROMETHEUS — Codebase Q&A")
    print("  Ask anything about the Flask codebase. Type 'quit' to exit.")
    print("=" * 60)
    print("\nExample questions:")
    print("  - How are routes registered in Flask?")
    print("  - What handles session cookies?")
    print("  - Where is the request context managed?")

    while True:
        try:
            q = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye.")
            break
        if q.lower() in ("quit", "exit", "q"):
            print("Bye.")
            break
        if not q:
            continue
        run_query(q, retriever, llm, args.raw, args.top_k)


if __name__ == "__main__":
    main()
