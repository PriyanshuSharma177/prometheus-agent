"""
PROMETHEUS — Agent Workflow Visualization (final 6-agent version)

The complete LangGraph pipeline. Postmortem displayed prominently at the
top (it's the deliverable), followed by the suggested fix, then per-agent
details collapsed below.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import streamlit as st
from ui._helpers import (
    inject_css, get_code_retriever, get_git_retriever, get_llm,
    codebase_index_exists,
)


st.set_page_config(page_title="Agent Workflow — PROMETHEUS", page_icon="🤖",
                   layout="wide")
inject_css()

st.title("🤖 Multi-Agent Workflow")
st.caption("The complete LangGraph pipeline. **All 6 agents online.**")

if not codebase_index_exists():
    st.error("Codebase index not built.")
    st.stop()


AGENTS = [
    ("Error Parser", "✅", "Parses raw input into structured error"),
    ("Code Traversal", "✅", "Finds candidate functions + call graph"),
    ("Git History", "✅", "Surfaces suspicious commits"),
    ("Similar Incidents", "✅", "Pattern-matches past incidents + SO"),
    ("Fix Suggestion", "✅", "Proposes a specific code diff"),
    ("Postmortem Writer", "✅", "Writes SRE-standard postmortem"),
]

cols = st.columns(6)
for col, (name, status, desc) in zip(cols, AGENTS):
    with col:
        st.markdown(
            f"<div style='text-align:center;'>"
            f"<div style='font-size:24px;'>{status}</div>"
            f"<div style='font-weight:600;font-size:13px;margin-top:4px;'>{name}</div>"
            f"<div style='font-size:11px;color:#a0a0b8;margin-top:4px;'>{desc}</div>"
            f"</div>",
            unsafe_allow_html=True,
        )

st.divider()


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


st.subheader("Input")
input_kind = st.radio("Input type", ["Text", "Screenshot", "Both"], horizontal=True)

error_text, uploaded = "", None
if input_kind in ("Text", "Both"):
    error_text = st.text_area("Error text / description",
                                placeholder="paste a stack trace or describe the incident",
                                height=120)
if input_kind in ("Screenshot", "Both"):
    uploaded = st.file_uploader("Screenshot",
                                  type=["png", "jpg", "jpeg", "bmp", "webp"])

hours_back = st.number_input("Git history hours back", 1, 10000, 72)

run = st.button("▶ Run Full 6-Agent Pipeline", type="primary",
                use_container_width=True)


if not run:
    st.stop()

if not error_text and not uploaded:
    st.warning("Provide text or upload a screenshot first.")
    st.stop()


from agents.workflow import PrometheusWorkflow


@st.cache_resource(show_spinner="Building agent graph...")
def get_workflow():
    wf = PrometheusWorkflow(
        code_retriever=get_code_retriever(),
        git_retriever=get_git_retriever(),
        postmortem_retriever=get_postmortem_retriever(),
        stackoverflow_retriever=get_so_retriever(),
        llm=get_llm(),
    )
    wf.build()
    return wf


wf = get_workflow()
image_bytes = uploaded.getvalue() if uploaded else None

with st.spinner("Running all 6 agents..."):
    result = wf.run(
        error_text=error_text,
        image_bytes=image_bytes,
        hours_back=float(hours_back),
    )


# ============================================================
# THE DELIVERABLE: POSTMORTEM (always at top)
# ============================================================
st.divider()
postmortem = result.get("postmortem_markdown") or ""
if postmortem:
    st.subheader("📄 Generated Postmortem")
    st.caption(f"Investigation completed in {result.get('_duration_seconds', 0)}s · "
               f"the kind of report engineers spend 2-4 hours writing manually")
    # Render the markdown postmortem prominently
    st.markdown(postmortem)
    # Download button
    st.download_button(
        "⬇ Download postmortem.md",
        postmortem,
        file_name="postmortem.md",
        mime="text/markdown",
    )
else:
    st.warning("Postmortem not generated. Check LLM connection.")


# ============================================================
# THE PROPOSED FIX
# ============================================================
st.divider()
fix = result.get("suggested_fix") or {}
if fix:
    st.subheader("🛠 Proposed Fix")

    f1, f2, f3 = st.columns(3)
    f1.metric("Fix type", fix.get("fix_type", "?"))
    f2.metric("Confidence", fix.get("confidence", "?"))
    f3.metric("Target",
              f"{fix.get('target_file','?').split('/')[-1]}:"
              f"{fix.get('target_line_start','?')}")

    if fix.get("explanation"):
        st.info(f"**Why this fix:** {fix['explanation']}")

    if fix.get("proposed_diff"):
        st.markdown("##### Proposed diff")
        st.code(fix["proposed_diff"], language="diff")

    if fix.get("alternative_approaches"):
        st.markdown("##### Alternatives")
        for alt in fix["alternative_approaches"]:
            st.markdown(f"- {alt}")
else:
    st.divider()
    st.subheader("🛠 Proposed Fix")
    st.caption("(no fix produced — check Agent 5 logs below)")


# ============================================================
# EXECUTION TRACE (collapsed)
# ============================================================
with st.expander(f"⏱ Execution trace · {result.get('_duration_seconds', 0)}s", expanded=False):
    for line in result.get("agent_log", []):
        st.markdown(f"`{line}`")
    if result.get("errors"):
        st.markdown("**Errors:**")
        for e in result["errors"]:
            st.warning(e)


# ============================================================
# PER-AGENT DETAILS (collapsed)
# ============================================================
with st.expander("🔎 Agent 1: Error Parser — details"):
    a1, a2, a3 = st.columns(3)
    a1.metric("Category", result.get("error_category", "?"))
    a2.metric("Severity", result.get("error_severity", "?"))
    parsed = result.get("parsed_error") or {}
    a3.metric("Stack frames", len(parsed.get("stack_frames", [])))
    if result.get("error_summary"):
        st.info(f"**Summary:** {result['error_summary']}")
    st.json(parsed)


with st.expander("🧭 Agent 2: Code Traversal — details"):
    candidates = result.get("code_candidates") or []
    call_graph = result.get("call_graph") or []
    most_likely = result.get("most_likely_function") or ""
    b1, b2, b3 = st.columns(3)
    b1.metric("Candidates", len(candidates))
    b2.metric("Call edges", len(call_graph))
    b3.metric("Culprit", most_likely or "(none)")
    if most_likely:
        st.success(f"**Most likely culprit:** `{most_likely}`")
    for c in candidates[:5]:
        is_pick = (c["symbol_name"] == most_likely)
        marker = "🎯" if is_pick else "•"
        st.markdown(f"{marker} **{c['symbol_name']}** "
                    f"({c['filename']}:{c['start_line']}) sim={c['similarity']}")
        st.code(c["code"][:400], language="python")


with st.expander("📜 Agent 3: Git History — details"):
    commits = result.get("commit_candidates") or []
    suspicious = result.get("suspicious_commit")
    c1, c2 = st.columns(2)
    c1.metric("Commits in window", len(commits))
    c2.metric("Suspicious commit",
              suspicious["short_hash"] if suspicious else "(none)")
    if suspicious:
        st.error(
            f"**`{suspicious['short_hash']}`** "
            f"({suspicious.get('confidence', 'medium')} confidence)\n\n"
            f"**Reason:** {suspicious.get('reasoning', '(no reasoning)')}"
        )
    for c in commits[:5]:
        is_pick = (suspicious and c["short_hash"] == suspicious["short_hash"])
        marker = "🎯" if is_pick else "•"
        files_str = ", ".join(c["files_changed"][:4])
        st.markdown(
            f"{marker} `{c['short_hash']}` · rel={c['relevance_score']} · "
            f"{c['date_str'][:16]} · {c['author']}<br>"
            f"<small>{c['summary'][:90]}<br>files: {files_str}</small>",
            unsafe_allow_html=True,
        )


with st.expander("🔄 Agent 4: Similar Incidents — details"):
    incidents = result.get("similar_incidents") or []
    so_solutions = result.get("so_solutions") or []
    col_inc, col_so = st.columns(2)
    with col_inc:
        st.markdown("**Past incidents**")
        for i in incidents[:3]:
            marker = "🎯" if i.get("pattern_match") else "•"
            st.markdown(
                f"{marker} **{i['company']}** {i['date']} ({i['root_cause_type']})<br>"
                f"<small>{i['root_cause_summary'][:150]}</small>",
                unsafe_allow_html=True,
            )
    with col_so:
        st.markdown("**Stack Overflow**")
        for s in so_solutions[:3]:
            marker = "🎯" if s.get("pattern_match") else "•"
            st.markdown(
                f"{marker} **{s['title'][:60]}** (A↑{s['answer_score']})<br>"
                f"<small>{s['answer_preview'][:150]}</small>",
                unsafe_allow_html=True,
            )


with st.expander("🛠 Agent 5: Fix Suggestion — raw output"):
    st.json(fix)


with st.expander("📄 Agent 6: Postmortem Writer — raw markdown"):
    st.code(postmortem, language="markdown")


with st.expander("🐛 Final state (debug)"):
    safe = {k: v for k, v in result.items() if k != "image_bytes"}
    st.json(safe)
