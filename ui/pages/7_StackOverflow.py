"""
PROMETHEUS — Stack Overflow Knowledge Base

Direct interface to the cached Stack Overflow solutions.
Search the cache, or pull new solutions from the live API.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import streamlit as st
from ui._helpers import inject_css
from config.settings import CHROMA_DIR


st.set_page_config(page_title="Stack Overflow — PROMETHEUS", page_icon="💬",
                   layout="wide")
inject_css()

st.title("💬 Stack Overflow Knowledge Base")
st.caption("Query the cached SO solutions, or fetch fresh from the live API. "
           "Cache is the 4th of PROMETHEUS's RAG collections.")


@st.cache_resource
def get_retriever():
    from rag.stackoverflow_retriever import StackOverflowRetriever
    return StackOverflowRetriever(CHROMA_DIR)


@st.cache_resource
def get_indexer():
    from rag.stackoverflow_indexer import StackOverflowIndexer
    return StackOverflowIndexer(CHROMA_DIR)


retriever = get_retriever()
indexer = get_indexer()

# Status bar
c1, c2 = st.columns([3, 1])
with c1:
    st.markdown(f"**Cache:** {retriever.count()} Q&A pairs indexed")
with c2:
    if retriever.count() == 0:
        st.warning("Empty — run `fetch_stackoverflow.py` to warm up")

st.divider()

# Query box
query = st.text_input(
    "Search Stack Overflow",
    placeholder="e.g. python AttributeError NoneType has no attribute",
)
col_a, col_b, col_c = st.columns([1, 1, 4])
with col_a:
    top_k = st.number_input("Top K", 1, 10, 5)
with col_b:
    fetch_live = st.toggle("Fetch live if needed",
                            help="Hits the SO API if cache results are weak")

if not query:
    st.stop()

# Run
with st.spinner("Searching..."):
    results = retriever.search(query, top_k=int(top_k))

# If cache results are weak and user opted in, fetch fresh
if fetch_live and (not results or max((r.similarity for r in results), default=0) < 0.5):
    st.info("Cache match weak. Fetching fresh from Stack Overflow API...")
    try:
        res = indexer.fetch_and_index(query, page_size=int(top_k))
        st.success(f"Added {res['added_to_cache']} new entries. "
                   f"Quota remaining: {res['quota_remaining']}")
        # Re-search
        results = retriever.search(query, top_k=int(top_k))
        # Clear cached count
        st.cache_resource.clear()
    except Exception as e:
        st.error(f"SO API error: {e}")

if not results:
    st.warning("No results. Try `Fetch live if needed` or rephrase the query.")
    st.stop()

st.subheader(f"{len(results)} results")
for r in results:
    st.markdown(
        f"<div class='result-card'>"
        f"<span class='similarity-pill'>sim {r.similarity}</span> "
        f"<strong>Q↑{r.question_score}</strong> · "
        f"<strong>A↑{r.answer_score}</strong>"
        f"<div style='margin: 8px 0; font-size: 15px; font-weight: 600;'>"
        f"{r.title}</div>"
        f"<div class='result-meta'>tags: {', '.join(r.tags[:5])}</div>"
        f"</div>",
        unsafe_allow_html=True,
    )
    with st.expander("Show accepted answer"):
        st.markdown(r.answer_preview if r.answer_preview
                    else "_(answer text not cached)_")
        st.markdown(f"[View on Stack Overflow]({r.link})")
