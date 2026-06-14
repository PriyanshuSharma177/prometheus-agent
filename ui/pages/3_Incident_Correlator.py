"""
PROMETHEUS — Incident Correlator (Killer Demo Feature)

Paste an error/incident description. Optionally give an incident time.
Get back:
  - The most relevant code chunks (which functions are likely involved)
  - The recent commits in the time window (what might have caused it)
  - An LLM-synthesized hypothesis (Llama 3.3 70B combines both)

This is the precursor to Month 3's multi-agent system — it does in a single
shot what later will be split across Root Cause + Git History + Code Traversal
agents.
"""
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import streamlit as st
from ui._helpers import (
    inject_css, get_code_retriever, get_git_retriever, get_llm,
    codebase_index_exists,
)


st.set_page_config(page_title="Incident Correlator — PROMETHEUS",
                   page_icon="🎯", layout="wide")
inject_css()

st.title("🎯 Incident Correlator")
st.caption("Paste an error. Get the code that owns it AND the commits that may "
           "have caused it — side by side. The prototype of what Month 3's "
           "multi-agent system will do.")

if not codebase_index_exists():
    st.error("Indexes not built yet. Run the index build scripts first.")
    st.stop()


# ----------------------------------------------------------------
# Input
# ----------------------------------------------------------------
st.subheader("Incident details")

error_text = st.text_area(
    "Error log or incident description",
    placeholder=(
        "Paste any of:\n"
        "  - An exception/traceback\n"
        "  - A monitoring alert\n"
        "  - Free-text description ('users seeing 502 on checkout')\n"
    ),
    height=140,
)

col1, col2, col3 = st.columns([2, 1, 1])
with col1:
    when_input = st.text_input(
        "Incident time (optional)",
        placeholder="leave blank for 'now', or YYYY-MM-DD HH:MM",
        help="Used for the git history window. Blank = use current time.",
    )
with col2:
    hours_back = st.number_input("Hours to look back",
                                  min_value=1, max_value=10000, value=72,
                                  help="Time window before the incident for git correlation")
with col3:
    code_k = st.number_input("Top K code", min_value=1, max_value=15, value=5)

run = st.button("🔥 Investigate", type="primary", use_container_width=True)


# ----------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------
def parse_incident_time(s: str) -> int:
    """Return a Unix timestamp from user input. Default = now."""
    if not s.strip():
        return int(time.time())
    try:
        dt = datetime.strptime(s.strip(), "%Y-%m-%d %H:%M")
        return int(dt.replace(tzinfo=timezone.utc).timestamp())
    except ValueError:
        return int(time.time())


# ----------------------------------------------------------------
# Run investigation
# ----------------------------------------------------------------
if run and error_text.strip():
    code_ret = get_code_retriever()
    git_ret = get_git_retriever()

    incident_ts = parse_incident_time(when_input)

    col_code, col_git = st.columns(2)

    # --- LEFT: relevant code ---
    with col_code:
        st.subheader("📂 Likely-affected code")
        with st.spinner("Searching codebase..."):
            code_results = code_ret.search(error_text, top_k=int(code_k))
        if not code_results:
            st.info("No relevant code found.")
        for r in code_results:
            with st.expander(
                f"{r.symbol_name}  (sim {r.similarity})  — {r.location}"
            ):
                st.code(r.code, language="python")

    # --- RIGHT: recent commits in window ---
    with col_git:
        st.subheader("📜 Commits in the window")
        st.caption(f"{hours_back}h before "
                   f"{datetime.fromtimestamp(incident_ts).strftime('%Y-%m-%d %H:%M')}")
        with st.spinner("Searching git history..."):
            commits = git_ret.commits_in_window(incident_ts,
                                                  hours_before=float(hours_back))
        if not commits:
            st.info("No commits in window. Try a wider hours range.")
        for c in commits[:10]:
            files_preview = ", ".join(c.files_changed[:4])
            more = f" (+{len(c.files_changed)-4} more)" if len(c.files_changed) > 4 else ""
            st.markdown(f"""
            <div class='result-card'>
                <code>{c.short_hash}</code> ·
                <span class='result-meta'>{c.date_str[:16]} · {c.author}</span>
                <div style='margin: 6px 0 4px; font-weight: 600;'>{c.summary[:100]}</div>
                <div class='result-meta'>files: {files_preview}{more}</div>
            </div>
            """, unsafe_allow_html=True)

    # --- LLM hypothesis below ---
    st.divider()
    st.subheader("🧠 PROMETHEUS hypothesis")
    llm = get_llm()
    if llm is None:
        st.info("Set GROQ_API_KEY in config/.env to enable LLM hypothesis.")
    elif code_results or commits:
        with st.spinner("Synthesizing root cause hypothesis..."):
            code_ctx = "\n\n".join(
                f"--- {r.symbol_name} ({r.location}) ---\n{r.code[:800]}"
                for r in code_results[:3]
            )
            commits_ctx = "\n".join(
                f"- {c.short_hash} ({c.date_str[:10]}): {c.summary} "
                f"[files: {', '.join(c.files_changed[:3])}]"
                for c in commits[:8]
            )
            prompt = f"""You are an SRE assistant investigating a production incident.

INCIDENT REPORT:
{error_text}

LIKELY-AFFECTED CODE FROM THE CODEBASE:
{code_ctx if code_ctx else '(none retrieved)'}

RECENT COMMITS WITHIN THE TIME WINDOW:
{commits_ctx if commits_ctx else '(no commits in window)'}

Based on this evidence, write a brief investigation note covering:
1. Most likely root cause (be specific — name the file or commit if possible)
2. Why you believe this (cite the evidence above)
3. Confidence level (high/medium/low) and what would raise your confidence
4. Recommended next step

Keep it under 200 words. This is a hypothesis, not a definitive answer."""
            response = llm.invoke(prompt)
        st.markdown(response.content)
    else:
        st.info("Not enough retrieved evidence to form a hypothesis.")


elif run and not error_text.strip():
    st.warning("Paste an incident description above first.")


# ----------------------------------------------------------------
# How it works (collapsed by default)
# ----------------------------------------------------------------
with st.expander("How this works under the hood"):
    st.markdown("""
    1. **Your error text** → embedded by sentence-transformers
    2. → **Codebase RAG** finds the most semantically similar functions
    3. **Incident time** → ChromaDB time-range query on the git_history collection
    4. → returns every commit in the N-hour window before the incident
    5. Both pieces of evidence → fed to **Llama 3.3 70B**
    6. → LLM synthesizes a root cause hypothesis with cited evidence

    In Month 3 each of these steps becomes its own agent in a LangGraph workflow.
    """)
