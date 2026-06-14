"""
PROMETHEUS — Git History Search Page

Three query modes:
  - Semantic     "commits about authentication"
  - Time-range   "commits in last N hours"
  - File-touch   "commits that changed pyproject.toml"
"""
import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import streamlit as st
from ui._helpers import inject_css, get_git_retriever, codebase_index_exists


st.set_page_config(page_title="Git History — PROMETHEUS", page_icon="📜",
                   layout="wide")
inject_css()

st.title("📜 Git History Search")
st.caption("Explore commit history three ways. Same data, three different lenses.")

if not codebase_index_exists():
    st.error("No git history index found. Run: `python scripts/build_git_index.py`")
    st.stop()

retriever = get_git_retriever()


# ----------------------------------------------------------------
# Render a single commit card
# ----------------------------------------------------------------
def render_commit(c, show_sim=False):
    sim_pill = (f"<span class='similarity-pill'>sim {c.similarity}</span>  "
                if (show_sim and c.similarity is not None) else "")
    files_preview = ", ".join(c.files_changed[:5])
    more = f" (+{len(c.files_changed)-5} more)" if len(c.files_changed) > 5 else ""

    st.markdown(f"""
    <div class='result-card'>
        {sim_pill}
        <code>{c.short_hash}</code> ·
        <span class='result-meta'>{c.date_str[:16]} ·
        {c.author} · +{c.insertions}/-{c.deletions} ·
        {c.num_files} files</span>
        <div style='margin: 6px 0 4px; font-weight: 600;'>{c.summary[:120]}</div>
        <div class='result-meta'>files: {files_preview}{more}</div>
    </div>
    """, unsafe_allow_html=True)


# ----------------------------------------------------------------
# Three tabs
# ----------------------------------------------------------------
tab_sem, tab_time, tab_file = st.tabs([
    "🧠 Semantic search",
    "⏰ Time-range",
    "📄 File touch",
])

# --- Semantic ---
with tab_sem:
    st.markdown("**Find commits by what they were about.**")
    q = st.text_input("Query", placeholder="e.g. dependency updates, security fix",
                       key="sem_query")
    k = st.slider("Number of results", 1, 20, 8, key="sem_k")
    if q:
        with st.spinner("Searching..."):
            commits = retriever.search(q, top_k=k)
        st.markdown(f"**{len(commits)} commits**")
        for c in commits:
            render_commit(c, show_sim=True)


# --- Time-range ---
with tab_time:
    st.markdown("**Find commits in a time window.** "
                "Used by the Git History Agent to find changes near an incident.")
    col1, col2 = st.columns([1, 2])
    with col1:
        hours = st.number_input("Hours back from now",
                                 min_value=1, max_value=10000, value=720,
                                 help="720 = 30 days")
    if st.button("Find Commits", key="time_btn"):
        with st.spinner("Searching..."):
            commits = retriever.recent_commits(hours_before=float(hours))
        st.markdown(f"**{len(commits)} commits in the last {hours} hours**")
        for c in commits[:30]:
            render_commit(c)


# --- File touch ---
with tab_file:
    st.markdown("**Find commits that changed a specific file.**")
    fname = st.text_input("Filename or path fragment",
                           placeholder="e.g. pyproject.toml, app.py, sessions",
                           key="file_query")
    if fname:
        with st.spinner("Searching..."):
            commits = retriever.commits_touching_file(fname, top_k=15)
        st.markdown(f"**{len(commits)} commits touched files matching '{fname}'**")
        for c in commits:
            render_commit(c)
