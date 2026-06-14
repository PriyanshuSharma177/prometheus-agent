"""
PROMETHEUS — Streamlit Home Page

The landing page. Make-or-break first impression.

Run from project root:
    streamlit run ui/app.py
"""
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st
from ui._helpers import inject_css, index_stats


# ----------------------------------------------------------------
# Page config
# ----------------------------------------------------------------
st.set_page_config(
    page_title="PROMETHEUS — Autonomous Incident Intelligence",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_css()


# ----------------------------------------------------------------
# Hero
# ----------------------------------------------------------------
st.markdown("""
<div class="prometheus-hero">
    <div class="eyebrow">🔥 PROMETHEUS</div>
    <h1>Autonomous Production<br/>Incident Intelligence Agent</h1>
    <p class="tagline">
        Paste an error log or upload a monitoring dashboard screenshot.
        Six LangGraph agents reconstruct what happened, find the suspicious
        commit, propose a fix, and write the SRE-standard postmortem — in
        under 20 seconds. The kind of report engineers spend 2-4 hours on
        manually at 4&nbsp;AM.
    </p>
</div>
""", unsafe_allow_html=True)


# ----------------------------------------------------------------
# Live metrics from BEST evaluation run
# ----------------------------------------------------------------
from config.settings import DATA_DIR

latest_json = DATA_DIR / "evaluation_reports" / "latest.json"
history_jsonl = DATA_DIR / "evaluation_reports" / "history.jsonl"


def _best_run_summary():
    if history_jsonl.exists():
        snaps = []
        for line in history_jsonl.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                snaps.append(json.loads(line))
            except Exception:
                continue
        if snaps:
            best = max(snaps,
                        key=lambda s: s.get("summary", {}).get("avg_overall_score", 0))
            return best.get("summary", {}), best.get("label", ""), best.get("timestamp", "")
    if latest_json.exists():
        data = json.loads(latest_json.read_text(encoding="utf-8"))
        return data.get("summary", {}), "latest", data.get("generated_at", "")
    return {}, "", ""


summary, label, ts = _best_run_summary()

st.markdown(
    "### 📊 Measured performance "
    "<span style='font-size:13px; color:var(--text-muted); font-weight:400;'>"
    "&nbsp;· honest numbers from real test runs</span>",
    unsafe_allow_html=True,
)

if summary:
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Avg score",
              f"{summary.get('avg_overall_score', 0)}/100")
    c2.metric("Category accuracy",
              f"{summary.get('category_accuracy', 0)}%")
    c3.metric("Severity accuracy",
              f"{summary.get('severity_accuracy', 0)}%")
    c4.metric("File recall",
              f"{summary.get('file_recall', 0)}%")
    c5.metric("Fix relevance",
              f"{summary.get('fix_relevance', 0)}%")
    st.caption(
        f"Best run: `{label}` · {ts[:19] if ts else 'unknown'} · "
        f"{summary.get('n', '?')} test cases · "
        f"avg {summary.get('avg_latency_s', '?')}s per case · "
        "see **Evaluation** page for full breakdown"
    )
else:
    st.info("No evaluation run yet. Run `python scripts/run_evaluation.py`.")


# ----------------------------------------------------------------
# 6-Agent flow visualization
# ----------------------------------------------------------------
st.markdown("<br>", unsafe_allow_html=True)
st.markdown(
    "### 🤖 The pipeline "
    "<span style='font-size:13px; color:var(--text-muted); font-weight:400;'>"
    "&nbsp;· each agent reads shared state and writes its output</span>",
    unsafe_allow_html=True,
)

st.markdown("""
<div class="agent-flow">
    <div class="agent-node active">
        <div class="agent-num">1</div>
        <div class="agent-icon">🔍</div>
        <div class="agent-name">Error Parser</div>
        <div class="agent-desc">OCR + regex + LLM classification</div>
    </div>
    <div class="agent-node active">
        <div class="agent-num">2</div>
        <div class="agent-icon">🧭</div>
        <div class="agent-name">Code Traversal</div>
        <div class="agent-desc">RAG + call-graph reasoning</div>
    </div>
    <div class="agent-node active">
        <div class="agent-num">3</div>
        <div class="agent-icon">📜</div>
        <div class="agent-name">Git History</div>
        <div class="agent-desc">Relevance-scored commits</div>
    </div>
    <div class="agent-node active">
        <div class="agent-num">4</div>
        <div class="agent-icon">🔄</div>
        <div class="agent-name">Similar Incidents</div>
        <div class="agent-desc">Postmortems + Stack Overflow</div>
    </div>
    <div class="agent-node active">
        <div class="agent-num">5</div>
        <div class="agent-icon">🛠</div>
        <div class="agent-name">Fix Suggestion</div>
        <div class="agent-desc">Unified diff with confidence</div>
    </div>
    <div class="agent-node active">
        <div class="agent-num">6</div>
        <div class="agent-icon">📄</div>
        <div class="agent-name">Postmortem Writer</div>
        <div class="agent-desc">SRE-standard markdown</div>
    </div>
</div>
""", unsafe_allow_html=True)


# ----------------------------------------------------------------
# One-click demos
# ----------------------------------------------------------------
st.markdown("<br>", unsafe_allow_html=True)
st.markdown(
    "### 🎬 Try it now "
    "<span style='font-size:13px; color:var(--text-muted); font-weight:400;'>"
    "&nbsp;· cached runs replay instantly, no API calls</span>",
    unsafe_allow_html=True,
)

from demo.sample_inputs import get_demos
from demo.replay import has_cache, load_run

demos = get_demos()
cached_count = sum(1 for d in demos if has_cache(d.id))
total = len(demos)

if cached_count == 0:
    st.info(
        "**No demos cached yet.** Run `python scripts/cache_demo_runs.py` "
        "to record all demo runs for instant offline replay."
    )
else:
    st.caption(f"**{cached_count} of {total}** demos cached and ready to replay")

# Render demos in a 2-column grid
cols = st.columns(2)
for i, demo in enumerate(demos):
    with cols[i % 2]:
        cached = has_cache(demo.id)
        status_class = "cached" if cached else "not-cached"
        status_text = "⚡ cached · replays instantly" if cached else "○ not cached"
        st.markdown(
            f"<div class='demo-card'>"
            f"<div>"
            f"<div class='demo-title'>{demo.title}</div>"
            f"<div class='demo-pitch'>{demo.one_liner}</div>"
            f"</div>"
            f"<div class='demo-status {status_class}'>{status_text}</div>"
            f"</div>",
            unsafe_allow_html=True,
        )
        if cached:
            if st.button(f"▶  Replay this run",
                          key=f"replay_{demo.id}",
                          use_container_width=True,
                          type="primary"):
                st.session_state["replay_demo"] = demo.id


# ----------------------------------------------------------------
# Render replayed demo
# ----------------------------------------------------------------
if st.session_state.get("replay_demo"):
    demo_id = st.session_state["replay_demo"]
    cached = load_run(demo_id)
    if cached:
        st.divider()
        st.markdown(
            f"### 📼 Replay: {cached.get('demo_title', demo_id)}"
        )
        st.caption(
            f"Cached on: {cached.get('cached_at', 'unknown')} · "
            "no live LLM calls — this is the recorded output from when this "
            "ran live."
        )

        result = cached.get("result", {})
        input_data = cached.get("input", {})

        # Input shown collapsed
        with st.expander("Input"):
            if input_data.get("error_text"):
                st.code(input_data["error_text"], language="text")
            if input_data.get("image_path"):
                p = Path(input_data["image_path"])
                if p.exists():
                    st.image(str(p), use_container_width=True)

        # Postmortem first (the deliverable)
        pm = result.get("postmortem_markdown") or ""
        if pm:
            st.markdown("### 📄 Generated Postmortem")
            st.markdown(pm)

        # Fix
        fix = result.get("suggested_fix") or {}
        if fix:
            st.markdown("### 🛠 Proposed Fix")
            f1, f2, f3 = st.columns(3)
            f1.metric("Fix type", fix.get("fix_type", "?"))
            f2.metric("Confidence", fix.get("confidence", "?"))
            f3.metric(
                "Target",
                f"{(fix.get('target_file','?').split('/')[-1])}:"
                f"{fix.get('target_line_start','?')}",
            )
            if fix.get("explanation"):
                st.info(fix["explanation"])
            if fix.get("proposed_diff"):
                st.code(fix["proposed_diff"], language="diff")

        with st.expander("Agent execution trace"):
            for line in result.get("agent_log", []):
                st.markdown(f"`{line}`")

        if st.button("← Clear replay"):
            del st.session_state["replay_demo"]
            st.rerun()


# ----------------------------------------------------------------
# Architecture pillars
# ----------------------------------------------------------------
st.divider()
st.markdown("### 🏗 What's inside")

c1, c2, c3 = st.columns(3)

with c1:
    st.markdown("""
    <div class="pillar-card">
        <div class="pillar-icon">👁</div>
        <div class="pillar-title">Computer Vision</div>
        <ul>
            <li><strong>OCR</strong> via EasyOCR — terminal/log screenshots</li>
            <li><strong>Vision</strong> via Gemini — monitoring dashboards</li>
            <li><strong>Parser</strong> — regex-based error structure</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)

with c2:
    st.markdown("""
    <div class="pillar-card">
        <div class="pillar-icon">🧠</div>
        <div class="pillar-title">4 RAG Collections</div>
        <ul>
            <li><strong>Codebase</strong> · Flask, function-level chunks</li>
            <li><strong>Git history</strong> · timestamps + file metadata</li>
            <li><strong>Postmortems</strong> · 31 real public incidents</li>
            <li><strong>Stack Overflow</strong> · cached community Q&amp;A</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)

with c3:
    st.markdown("""
    <div class="pillar-card">
        <div class="pillar-icon">🔗</div>
        <div class="pillar-title">LangGraph Pipeline</div>
        <ul>
            <li>Shared <strong>TypedDict</strong> state across agents</li>
            <li>6 nodes, linear composition</li>
            <li><strong>Llama 3.3 70B</strong> via Groq for synthesis</li>
            <li>Ablation-tested component contributions</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)


# ----------------------------------------------------------------
# System status (compact)
# ----------------------------------------------------------------
st.divider()
stats = index_stats()
sc1, sc2, sc3, sc4, sc5 = st.columns(5)
sc1.metric("Code chunks", stats["codebase"])
sc2.metric("Git commits", stats["git_history"])
sc3.metric("Postmortems", stats["postmortems"])
sc4.metric("Groq", "✓ ready" if stats["groq_ready"] else "✗ key missing")
sc5.metric("Gemini", "✓ ready" if stats["gemini_ready"] else "✗ key missing")


# ----------------------------------------------------------------
# Navigation hint
# ----------------------------------------------------------------
st.divider()
st.markdown("### 👀 Explore further")
st.markdown("""
Use the sidebar to navigate:

- **Agent Workflow** — run the full 6-agent pipeline on your own input
- **Investigation** — pre-LangGraph orchestrator (faster, fewer LLM calls)
- **Dashboard Vision** — upload a Grafana screenshot, watch Gemini read it
- **Evaluation** — see the latest measured metrics
- **Failure Analysis** — drill into what's breaking, ablation table
- **Run History** — track the iteration arc over time
""")


# ----------------------------------------------------------------
# Footer
# ----------------------------------------------------------------
st.divider()
st.markdown(
    """
    <div style='text-align: center; color: var(--text-muted); font-size: 13px;
                padding: 24px 0;'>
        <strong style='color: var(--accent);'>PROMETHEUS</strong> · Final Year Project<br/>
        Llama 3.3 70B · Gemini 2.5 Flash · LangGraph · LlamaIndex · ChromaDB ·
        EasyOCR · Streamlit
        <br/><br/>
        <span style='font-size: 11px;'>
            Total infrastructure cost: ₹0 · everything runs on free tiers
        </span>
    </div>
    """,
    unsafe_allow_html=True,
)
