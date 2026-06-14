"""
PROMETHEUS — Evaluation Dashboard

Shows the latest evaluation results: aggregate metrics, per-case table,
and drill-down into individual cases. Reads from data/evaluation_reports/.
"""
import sys
import json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import streamlit as st
from ui._helpers import inject_css
from config.settings import DATA_DIR


st.set_page_config(page_title="Evaluation — PROMETHEUS", page_icon="📊",
                   layout="wide")
inject_css()

st.title("📊 Evaluation Dashboard")
st.caption("How well PROMETHEUS actually performs. These numbers are real — "
           "no fudging.")


# ----------------------------------------------------------------
# Load latest report
# ----------------------------------------------------------------
REPORT_DIR = DATA_DIR / "evaluation_reports"
latest_json = REPORT_DIR / "latest.json"

if not latest_json.exists():
    st.warning("No evaluation report found yet.")
    st.markdown("""
    Run the evaluation first:
    ```powershell
    python scripts\\run_evaluation.py
    ```
    Then refresh this page.
    """)
    st.stop()

data = json.loads(latest_json.read_text(encoding="utf-8"))
summary = data.get("summary", {})
results = data.get("results", [])

st.caption(f"Latest run: {data.get('generated_at', 'unknown')}")


# ----------------------------------------------------------------
# Aggregate metrics
# ----------------------------------------------------------------
st.divider()
st.subheader("Aggregate Metrics")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Avg score", f"{summary.get('avg_overall_score', 0)}/100")
c2.metric("Category accuracy", f"{summary.get('category_accuracy', 0)}%")
c3.metric("File recall", f"{summary.get('file_recall', 0)}%")
c4.metric("Fix relevance", f"{summary.get('fix_relevance', 0)}%")

c5, c6, c7, c8 = st.columns(4)
c5.metric("Severity accuracy", f"{summary.get('severity_accuracy', 0)}%")
c6.metric("Postmortem quality", f"{summary.get('postmortem_quality', 0)}%")
c7.metric("Avg latency", f"{summary.get('avg_latency_s', 0)}s")
c8.metric("Cases", summary.get("n", 0))


# ----------------------------------------------------------------
# Per-case table
# ----------------------------------------------------------------
st.divider()
st.subheader("Per-Case Results")

import pandas as pd
df = pd.DataFrame([
    {
        "Case": r["case_id"],
        "Score": r["overall_score"],
        "Cat": "✅" if r["category_match"] else "❌",
        "Sev": "✅" if r["severity_match"] else "❌",
        "File": "✅" if r["file_keyword_found"] else "❌",
        "Fix": "✅" if r["fix_type_match"] else "❌",
        "PM": "✅" if r["postmortem_quality"] else "❌",
        "Latency": f"{r['duration_seconds']}s",
    }
    for r in results
])
st.dataframe(df, use_container_width=True, hide_index=True)


# ----------------------------------------------------------------
# Drill-down
# ----------------------------------------------------------------
st.divider()
st.subheader("Drill-down")

if not results:
    st.stop()

selected_id = st.selectbox(
    "Case",
    [r["case_id"] for r in results],
    format_func=lambda x: f"{x} — {next(r['case_name'] for r in results if r['case_id']==x)}",
)

case = next(r for r in results if r["case_id"] == selected_id)

d1, d2 = st.columns([1, 2])
with d1:
    st.metric("Overall score", f"{case['overall_score']}/100")
    st.markdown(f"**Detected category:** `{case['detected_category']}`")
    st.markdown(f"**Detected severity:** `{case['detected_severity']}`")
    st.markdown(f"**Suggested fix type:** `{case['suggested_fix_type']}`")
    st.markdown(f"**Latency:** {case['duration_seconds']}s")

with d2:
    st.markdown("**Scoring breakdown**")
    checks = [
        ("Category match", case["category_match"]),
        ("Severity match", case["severity_match"]),
        ("File keyword found in candidates", case["file_keyword_found"]),
        ("Fix type matches expectation", case["fix_type_match"]),
        ("Postmortem mentions expected terms", case["postmortem_quality"]),
    ]
    for label, passed in checks:
        st.markdown(f"- {'✅' if passed else '❌'} {label}")

if case.get("candidate_files"):
    st.markdown("**Top candidate files**")
    for f in case["candidate_files"][:8]:
        st.markdown(f"- `{f}`")

if case.get("postmortem_excerpt"):
    st.markdown("**Postmortem excerpt**")
    st.code(case["postmortem_excerpt"], language="markdown")

if case.get("errors"):
    st.markdown("**Errors during execution**")
    for e in case["errors"]:
        st.warning(e)


# ----------------------------------------------------------------
# Raw report
# ----------------------------------------------------------------
with st.expander("Raw report JSON"):
    st.json(data)

latest_md = REPORT_DIR / "latest.md"
if latest_md.exists():
    with st.expander("Markdown report"):
        st.markdown(latest_md.read_text(encoding="utf-8"))
        st.download_button(
            "⬇ Download latest.md",
            latest_md.read_text(encoding="utf-8"),
            file_name="prometheus-eval-report.md",
            mime="text/markdown",
        )
