"""
PROMETHEUS — Codebase Q&A Page

Ask any question about the indexed codebase. Get an LLM-powered answer
backed by retrieved code chunks with exact file:line citations.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import streamlit as st
from ui._helpers import (
    inject_css, get_code_retriever, get_llm, codebase_index_exists,
)


st.set_page_config(page_title="Codebase Q&A — PROMETHEUS", page_icon="🔍",
                   layout="wide")
inject_css()

st.title("🔍 Codebase Q&A")
st.caption("Ask anything about the indexed Flask codebase. "
           "Retrieval finds relevant code, Llama 3.3 70B answers.")

if not codebase_index_exists():
    st.error("No codebase index found. Run: `python scripts/build_index.py`")
    st.stop()


# ----------------------------------------------------------------
# Inputs
# ----------------------------------------------------------------
question = st.text_input(
    "Your question",
    placeholder="e.g. How are routes registered in Flask?",
)
col_a, col_b, col_c = st.columns([1, 1, 4])
with col_a:
    top_k = st.number_input("Top K", min_value=1, max_value=15, value=5)
with col_b:
    use_llm = st.toggle("Use LLM", value=True,
                         help="Off = raw retrieval only")

if not question:
    st.info("Try one of these:")
    examples = [
        "How are routes registered in Flask?",
        "What handles session cookies?",
        "Where is the request context managed?",
        "How does Flask handle 404 errors?",
        "Which class is responsible for blueprints?",
    ]
    for ex in examples:
        if st.button(ex, key=ex):
            st.session_state["question"] = ex
            st.rerun()
    question = st.session_state.get("question", "")

if not question:
    st.stop()


# ----------------------------------------------------------------
# Run the query
# ----------------------------------------------------------------
retriever = get_code_retriever()

with st.spinner("Searching the codebase..."):
    results = retriever.search(question, top_k=int(top_k))

if not results:
    st.warning("No relevant code found.")
    st.stop()


# ----------------------------------------------------------------
# LLM-generated answer
# ----------------------------------------------------------------
if use_llm:
    llm = get_llm()
    if llm is None:
        st.warning("GROQ_API_KEY not set. Showing raw retrieval only.")
    else:
        with st.spinner("Reasoning with Llama 3.3 70B..."):
            context = "\n\n".join(
                f"--- {r.symbol_name} ({r.location}) ---\n{r.code}"
                for r in results
            )
            prompt = (
                "You are a senior engineer helping someone understand a codebase.\n"
                "Answer the question using ONLY the code context provided. Be specific — "
                "reference function names and file locations. If the context doesn't "
                "contain the answer, say so.\n\n"
                f"QUESTION:\n{question}\n\n"
                f"RELEVANT CODE:\n{context}\n\n"
                "Answer clearly and concisely."
            )
            response = llm.invoke(prompt)

        st.subheader("Answer")
        st.markdown(response.content)


# ----------------------------------------------------------------
# Retrieved chunks
# ----------------------------------------------------------------
st.divider()
st.subheader(f"Sources — {len(results)} code chunks retrieved")

for i, r in enumerate(results, 1):
    with st.expander(
        f"{i}. {r.symbol_name}  ({r.symbol_type}, sim={r.similarity})  "
        f"— {r.location}"
    ):
        st.code(r.code, language="python")
