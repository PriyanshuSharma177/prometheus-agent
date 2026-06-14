"""
PROMETHEUS — Run History

Shows the iteration arc — how the metrics improved (or regressed) across
evaluation runs. This is the resume-killer: it visually proves you didn't
just build it once and call it done; you measured, iterated, measured again.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import streamlit as st
import pandas as pd

from ui._helpers import inject_css
from config.settings import DATA_DIR
from evaluation.history import HistoryStore


st.set_page_config(page_title="Run History — PROMETHEUS", page_icon="📈",
                   layout="wide")
inject_css()

st.title("📈 Iteration History")
st.caption("How the metrics moved across evaluation runs. Each row is one "
           "iteration with a snapshot of all aggregate metrics.")


history_path = DATA_DIR / "evaluation_reports" / "history.jsonl"
store = HistoryStore(history_path)
snaps = store.list_all()

if not snaps:
    st.warning("No run history yet.")
    st.markdown("Run an evaluation to start tracking:")
    st.code("python scripts/run_evaluation.py --label v1 --notes 'baseline'")
    st.stop()

# ----------------------------------------------------------------
# Latest snapshot summary
# ----------------------------------------------------------------
latest = snaps[-1]
st.divider()
st.subheader(f"Latest run: `{latest.label}`  ·  {latest.timestamp[:19]}")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Avg score", f"{latest.summary.get('avg_overall_score', 0)}/100")
c2.metric("Category", f"{latest.summary.get('category_accuracy', 0)}%")
c3.metric("Severity", f"{latest.summary.get('severity_accuracy', 0)}%")
c4.metric("Fix relevance", f"{latest.summary.get('fix_relevance', 0)}%")

if latest.notes:
    st.info(f"**Notes:** {latest.notes}")

# ----------------------------------------------------------------
# Deltas from first run
# ----------------------------------------------------------------
if len(snaps) >= 2:
    st.divider()
    st.subheader("Progression from first run")
    first = snaps[0]
    deltas = store.deltas_from_first()
    dc1, dc2, dc3, dc4 = st.columns(4)
    dc1.metric("Avg score",
               f"{latest.summary.get('avg_overall_score', 0)}",
               f"{deltas.get('avg_overall_score', 0):+}")
    dc2.metric("Category accuracy",
               f"{latest.summary.get('category_accuracy', 0)}%",
               f"{deltas.get('category_accuracy', 0):+}%")
    dc3.metric("Severity accuracy",
               f"{latest.summary.get('severity_accuracy', 0)}%",
               f"{deltas.get('severity_accuracy', 0):+}%")
    dc4.metric("Fix relevance",
               f"{latest.summary.get('fix_relevance', 0)}%",
               f"{deltas.get('fix_relevance', 0):+}%")
    st.caption(f"vs first run `{first.label}` on {first.timestamp[:10]}")

# ----------------------------------------------------------------
# Charts
# ----------------------------------------------------------------
st.divider()
st.subheader("Metrics over time")

df = pd.DataFrame([
    {
        "run": s.label,
        "timestamp": s.timestamp[:19],
        "avg_score": s.summary.get("avg_overall_score", 0),
        "category_acc": s.summary.get("category_accuracy", 0),
        "severity_acc": s.summary.get("severity_accuracy", 0),
        "file_recall": s.summary.get("file_recall", 0),
        "fix_relevance": s.summary.get("fix_relevance", 0),
        "postmortem_quality": s.summary.get("postmortem_quality", 0),
        "avg_latency_s": s.summary.get("avg_latency_s", 0),
    }
    for s in snaps
])

if len(snaps) >= 2:
    chart_df = df.set_index("run")[
        ["avg_score", "category_acc", "severity_acc",
         "file_recall", "fix_relevance", "postmortem_quality"]
    ]
    st.line_chart(chart_df)
else:
    st.info("Need at least 2 runs to plot a trend. Run more evaluations.")

# ----------------------------------------------------------------
# Table view
# ----------------------------------------------------------------
st.divider()
st.subheader("All runs")
st.dataframe(df, hide_index=True, use_container_width=True)

# ----------------------------------------------------------------
# Notes view
# ----------------------------------------------------------------
runs_with_notes = [s for s in snaps if s.notes]
if runs_with_notes:
    st.divider()
    st.subheader("What changed each iteration")
    for s in reversed(runs_with_notes):
        st.markdown(f"**`{s.label}`** _({s.timestamp[:10]})_ — {s.notes}")
