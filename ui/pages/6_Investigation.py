"""
PROMETHEUS — Full Investigation (Week 7 Centerpiece)

The unified pipeline. Input anything (screenshot, text, both, with or without
incident time). Output: structured investigation report using all 3 RAG
collections + CV layer + LLM synthesis.

This is the pre-LangGraph prototype of the Month 3 multi-agent system.
"""
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import streamlit as st
from ui._helpers import (
    inject_css, get_code_retriever, get_git_retriever, get_llm,
    codebase_index_exists,
)


st.set_page_config(page_title="Investigation — PROMETHEUS", page_icon="🔥",
                   layout="wide")
inject_css()

st.title("🔥 Full Investigation")
st.caption("All three RAG collections + CV layer + LLM, in one pipeline. "
           "Pre-agent prototype of the Month 3 multi-agent system.")


# ----------------------------------------------------------------
# Postmortem retriever (lazy)
# ----------------------------------------------------------------
@st.cache_resource(show_spinner="Loading postmortem retriever...")
def get_postmortem_retriever():
    from rag.postmortem_retriever import PostmortemRetriever
    from config.settings import CHROMA_DIR
    try:
        return PostmortemRetriever(CHROMA_DIR)
    except Exception:
        return None


@st.cache_resource(show_spinner="Loading SO retriever...")
def get_so_retriever():
    from rag.stackoverflow_retriever import StackOverflowRetriever
    from config.settings import CHROMA_DIR
    try:
        return StackOverflowRetriever(CHROMA_DIR)
    except Exception:
        return None


# ----------------------------------------------------------------
# Index status — all 3 collections required
# ----------------------------------------------------------------
if not codebase_index_exists():
    st.error("Indexes not built. Run the build scripts first.")
    st.stop()

pm_ret = get_postmortem_retriever()
if pm_ret is None:
    st.warning("**Postmortem index missing.** Run: "
               "`python scripts/build_postmortem_index.py`")
    st.stop()


# ----------------------------------------------------------------
# Input
# ----------------------------------------------------------------
st.subheader("Incident input")

input_mode = st.radio(
    "Input type",
    ["Text only", "Screenshot only", "Both"],
    horizontal=True,
)

error_text = ""
uploaded = None
use_vision = False

if input_mode in ("Text only", "Both"):
    error_text = st.text_area(
        "Describe the incident",
        placeholder=("Paste an error, traceback, log line, or describe what's wrong "
                     "(e.g. 'users seeing 502 on /checkout since 14:30')"),
        height=120,
    )

if input_mode in ("Screenshot only", "Both"):
    col_up, col_type = st.columns([2, 1])
    with col_up:
        uploaded = st.file_uploader(
            "Drop a screenshot",
            type=["png", "jpg", "jpeg", "bmp", "webp"],
        )
    with col_type:
        screenshot_kind = st.radio(
            "What is it?",
            ["Terminal/log (OCR)", "Dashboard (Vision)"],
        )
        use_vision = (screenshot_kind == "Dashboard (Vision)")

# Timing controls
st.subheader("Time window")
col_t1, col_t2, col_t3 = st.columns([2, 1, 2])
with col_t1:
    when = st.text_input(
        "Incident time (UTC)",
        placeholder="leave blank for 'now', or YYYY-MM-DD HH:MM",
    )
with col_t2:
    hours_back = st.number_input("Hours back", 1, 10000, 72)
with col_t3:
    top_k_inc = st.number_input("# similar past incidents", 1, 10, 3)

run = st.button("🔥 Run Investigation", type="primary", use_container_width=True)


# ----------------------------------------------------------------
# Time parsing
# ----------------------------------------------------------------
def parse_time(s: str) -> int:
    if not s.strip():
        return int(time.time())
    try:
        dt = datetime.strptime(s.strip(), "%Y-%m-%d %H:%M")
        return int(dt.replace(tzinfo=timezone.utc).timestamp())
    except ValueError:
        return int(time.time())


# ----------------------------------------------------------------
# Run
# ----------------------------------------------------------------
if not run:
    st.stop()

if not error_text and not uploaded:
    st.warning("Provide text or a screenshot first.")
    st.stop()

incident_ts = parse_time(when)
image_bytes = uploaded.getvalue() if uploaded else None

# Build investigator
from agents.investigator import Investigator
so_ret = get_so_retriever()
inv = Investigator(
    code_retriever=get_code_retriever(),
    git_retriever=get_git_retriever(),
    postmortem_retriever=pm_ret,
    stackoverflow_retriever=so_ret,
    llm=get_llm(),
)

with st.spinner("Running 6-stage investigation..."):
    report = inv.investigate(
        error_text=error_text,
        image_bytes=image_bytes,
        use_ocr=(uploaded is not None and not use_vision),
        use_vision=use_vision,
        incident_time=incident_ts,
        hours_back=float(hours_back),
        top_k_incidents=int(top_k_inc),
    )

# ----------------------------------------------------------------
# Render report
# ----------------------------------------------------------------
st.divider()
st.subheader(f"Investigation Report  ·  {report.duration_seconds}s")

# Pipeline trace
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("CV evidence",
          "yes" if (report.parsed_error or report.dashboard_analysis) else "no")
c2.metric("Code matches", len(report.code_matches))
c3.metric("Commits in window", len(report.commit_matches))
c4.metric("Past incidents", len(report.incident_matches))
c5.metric("SO solutions", len(report.stackoverflow_matches))

if report.rag_query:
    st.markdown(f"**Auto-built RAG query:** `{report.rag_query}`")
if report.errors:
    for e in report.errors:
        st.warning(e)

# ---- The Hypothesis (top of page, most prominent) ----
if report.hypothesis:
    st.markdown("### 🧠 PROMETHEUS Hypothesis")
    st.markdown(report.hypothesis)

st.divider()

# ---- Three RAG columns ----
col_code, col_git, col_inc = st.columns(3)

with col_code:
    st.markdown("#### 📂 Likely-affected code")
    if not report.code_matches:
        st.caption("(no matches)")
    for c in report.code_matches[:5]:
        with st.expander(f"{c['symbol_name']}  (sim {c['similarity']})"):
            st.caption(f"{c['filename']}:{c['start_line']}-{c['end_line']}")
            st.code(c["code"][:500], language="python")

with col_git:
    st.markdown("#### 📜 Commits in window")
    if not report.commit_matches:
        st.caption("(no commits in window — try a larger 'hours back')")
    for c in report.commit_matches[:8]:
        files = ", ".join(c["files_changed"][:3])
        more = (f" +{len(c['files_changed'])-3} more"
                if len(c["files_changed"]) > 3 else "")
        st.markdown(
            f"<div class='result-card'>"
            f"<code>{c['short_hash']}</code> · "
            f"<span class='result-meta'>{c['date_str'][:16]} · {c['author']}</span>"
            f"<div style='margin: 4px 0; font-weight: 600;'>{c['summary'][:80]}</div>"
            f"<div class='result-meta'>files: {files}{more}</div>"
            f"</div>",
            unsafe_allow_html=True,
        )

with col_inc:
    st.markdown("#### 📚 Similar past incidents")
    if not report.incident_matches:
        st.caption("(no past matches — build postmortem index first)")
    for i in report.incident_matches:
        st.markdown(
            f"<div class='result-card'>"
            f"<span class='similarity-pill'>sim {i['similarity']}</span> "
            f"<strong>{i['company']}</strong> · "
            f"<span class='result-meta'>{i['date']} · {i['root_cause_type']}</span>"
            f"<div style='margin: 6px 0;'>{i['root_cause_summary'][:200]}</div>"
            f"<div class='result-meta'><em>Resolved by:</em> "
            f"{i['resolution'][:150] if i['resolution'] else 'n/a'}</div>"
            f"</div>",
            unsafe_allow_html=True,
        )
        if i.get("source_url"):
            st.markdown(f"<small><a href='{i['source_url']}' target='_blank'>"
                        f"source</a></small>", unsafe_allow_html=True)

# ---- Stack Overflow row (full-width below the three columns) ----
if report.stackoverflow_matches:
    st.divider()
    st.markdown("#### 💬 Stack Overflow solutions (cached community knowledge)")
    so_cols = st.columns(min(len(report.stackoverflow_matches), 3))
    for col, s in zip(so_cols, report.stackoverflow_matches[:3]):
        with col:
            st.markdown(
                f"<div class='result-card'>"
                f"<span class='similarity-pill'>sim {s['similarity']}</span> "
                f"<strong>↑{s['answer_score']}</strong><br/>"
                f"<div style='margin: 6px 0; font-weight: 600;'>{s['title'][:80]}</div>"
                f"<div class='result-meta'>tags: {', '.join(s['tags'][:4])}</div>"
                f"<div style='margin-top: 8px; font-size: 12px; color: #c0c4cc;'>"
                f"{s['answer_preview'][:220]}...</div>"
                f"<a href='{s['link']}' target='_blank' "
                f"style='font-size: 12px;'>view on SO →</a>"
                f"</div>",
                unsafe_allow_html=True,
            )

# ---- CV layer details (collapsed) ----
if report.parsed_error or report.dashboard_analysis or report.ocr_text:
    st.divider()
    with st.expander("CV layer details"):
        if report.ocr_text:
            st.markdown("**OCR extracted text:**")
            st.code(report.ocr_text[:1500], language="text")
        if report.parsed_error:
            st.markdown("**Parsed error structure:**")
            st.json(report.parsed_error)
        if report.dashboard_analysis:
            st.markdown("**Dashboard analysis:**")
            st.json(report.dashboard_analysis)


# ---- Raw report (collapsed) ----
with st.expander("Raw report JSON"):
    st.json(report.to_dict())
