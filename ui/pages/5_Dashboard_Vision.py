"""
PROMETHEUS — Dashboard Vision Analyzer (Week 6)

Upload a monitoring dashboard screenshot (Grafana, Datadog, etc.).
Gemini Vision reads the graphs, identifies spikes/incidents, and outputs
structured data: which services, which metrics, when the spike happened.

This is the input that the Week 7 multi-agent system will use as the
starting point for incident investigation.
"""
import sys
import json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import streamlit as st
from ui._helpers import (
    inject_css, get_code_retriever, get_git_retriever, codebase_index_exists,
)
from config.settings import GEMINI_API_KEY, GEMINI_MODEL


st.set_page_config(page_title="Dashboard Vision — PROMETHEUS", page_icon="📊",
                   layout="wide")
inject_css()

st.title("📊 Dashboard Vision Analyzer")
st.caption("Upload a monitoring dashboard screenshot. Gemini Vision reads the "
           "graphs and extracts structured incident data.")


# ----------------------------------------------------------------
# API key check up front
# ----------------------------------------------------------------
if not GEMINI_API_KEY:
    st.error("**Gemini API key not set.**")
    st.markdown("""
    1. Run `python scripts/diagnose_gemini.py` to see what's wrong
    2. If needed, create a fresh key at https://aistudio.google.com
    3. Add it to `config/.env` as `GEMINI_API_KEY=...`
    """)
    st.stop()


# ----------------------------------------------------------------
# Upload
# ----------------------------------------------------------------
col_up, col_info = st.columns([2, 1])
with col_up:
    uploaded = st.file_uploader(
        "Drop a dashboard screenshot here",
        type=["png", "jpg", "jpeg", "bmp", "webp"],
    )
with col_info:
    st.info(
        "**Need a test image?**\n\n"
        "`python scripts/make_dashboard_image.py`\n\n"
        "Creates a synthetic Grafana-style dashboard at "
        "`data/test_images/sample_dashboard.png`"
    )

if not uploaded:
    st.stop()


# ----------------------------------------------------------------
# Show original
# ----------------------------------------------------------------
st.subheader("Uploaded dashboard")
st.image(uploaded, use_container_width=True)


# ----------------------------------------------------------------
# Run Vision
# ----------------------------------------------------------------
from cv.vision_engine import analyze_dashboard
from cv.dashboard_parser import parse_dashboard_response, make_rag_query

with st.spinner(f"Analyzing with Gemini ({GEMINI_MODEL})..."):
    try:
        raw = analyze_dashboard(
            uploaded.getvalue(),
            api_key=GEMINI_API_KEY,
            model=GEMINI_MODEL,
        )
    except Exception as e:
        st.error(f"Gemini API error: {type(e).__name__}: {str(e)[:300]}")
        st.markdown("Run `python scripts/diagnose_gemini.py` to debug.")
        st.stop()

if raw.get("_parse_error"):
    st.warning("Gemini returned text that wasn't valid JSON. Raw output:")
    st.code(raw.get("raw_response", "")[:600])
    st.stop()

analysis = parse_dashboard_response(raw)


# ----------------------------------------------------------------
# Summary card
# ----------------------------------------------------------------
st.divider()
st.subheader("Summary")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Dashboard", analysis.dashboard_type)
c2.metric("Metrics seen", len(analysis.metrics))
c3.metric("Incidents", len(analysis.incidents))
c4.metric("Threshold breaches", len(analysis.threshold_breaches))

if analysis.summary:
    st.info(f"**Gemini's summary:** {analysis.summary}")

if analysis.has_incident:
    st.error(f"**Incident detected.** Likely start: "
             f"`{analysis.likely_incident_time() or 'time unclear'}` · "
             f"Affected: {', '.join(analysis.affected_services) or 'unknown'}")
else:
    st.success("No incident pattern detected. Dashboard appears healthy.")


# ----------------------------------------------------------------
# Detailed sections
# ----------------------------------------------------------------
st.divider()
col_l, col_r = st.columns(2)

with col_l:
    st.subheader("Metrics")
    if not analysis.metrics:
        st.caption("No metrics detected")
    for m in analysis.metrics:
        trend_color = {
            "spike": "🔴", "drop": "🟠", "volatile": "🟡", "steady": "🟢",
        }.get(m.trend, "⚪")
        st.markdown(f"""
        <div class='result-card'>
            {trend_color} <strong>{m.name}</strong>
            {f' · <code>{m.service}</code>' if m.service else ''}<br/>
            <span class='result-meta'>
            current: <strong>{m.current_value or '?'}</strong> ·
            trend: {m.trend or '?'}
            {f" · anomaly at {m.anomaly_time}" if m.anomaly_time else ""}
            </span>
        </div>
        """, unsafe_allow_html=True)

with col_r:
    st.subheader("Incidents")
    if not analysis.incidents:
        st.caption("No incidents detected")
    for inc in analysis.incidents:
        sev_color = {"high": "🔴", "medium": "🟠", "low": "🟡"}.get(inc.severity, "⚪")
        st.markdown(f"""
        <div class='result-card'>
            {sev_color} <strong>{inc.description}</strong><br/>
            <span class='result-meta'>
            metric: <code>{inc.metric}</code> · time: <strong>{inc.time}</strong>
            · severity: {inc.severity}
            </span>
        </div>
        """, unsafe_allow_html=True)

if analysis.threshold_breaches:
    st.subheader("Threshold breaches")
    for b in analysis.threshold_breaches:
        st.markdown(f"- {b}")


# ----------------------------------------------------------------
# Raw JSON (collapsed)
# ----------------------------------------------------------------
with st.expander("Raw Gemini JSON response"):
    st.json(analysis.to_dict())


# ----------------------------------------------------------------
# RAG correlation
# ----------------------------------------------------------------
if analysis.has_incident and codebase_index_exists():
    st.divider()
    st.subheader("🔗 Correlate with Codebase + Git History")

    rag_query = make_rag_query(analysis)
    st.markdown(f"Auto-generated query:")
    st.code(rag_query)

    if st.button("Investigate", type="primary"):
        col_code, col_git = st.columns(2)

        with col_code:
            st.markdown("**Likely-affected code**")
            with st.spinner("Searching codebase..."):
                code_results = get_code_retriever().search(rag_query, top_k=4)
            for r in code_results:
                with st.expander(f"{r.symbol_name}  (sim {r.similarity})"):
                    st.code(r.code[:600], language="python")

        with col_git:
            st.markdown("**Recent commits (last 72h)**")
            import time as _time
            with st.spinner("Searching commits..."):
                commits = get_git_retriever().commits_in_window(
                    int(_time.time()), hours_before=72,
                )
            for c in commits[:6]:
                st.markdown(
                    f"`{c.short_hash}` · {c.date_str[:10]} · {c.author}<br/>"
                    f"<span class='result-meta'>{c.summary[:80]}</span>",
                    unsafe_allow_html=True,
                )
