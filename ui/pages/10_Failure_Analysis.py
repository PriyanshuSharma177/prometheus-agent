"""
PROMETHEUS — Failure Analysis Dashboard

Shows which agents are causing failures and what to do about it.
Reads from data/evaluation_reports/ files.
"""
import sys
import json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import streamlit as st
from ui._helpers import inject_css
from config.settings import DATA_DIR


st.set_page_config(page_title="Failure Analysis — PROMETHEUS", page_icon="🔬",
                   layout="wide")
inject_css()

st.title("🔬 Failure Analysis")
st.caption("Which agent broke, and what to do about it. Powered by the latest "
           "evaluation report.")

REPORT_DIR = DATA_DIR / "evaluation_reports"
latest_json = REPORT_DIR / "latest.json"
ablation_json = REPORT_DIR / "ablation.json"

if not latest_json.exists():
    st.warning("No evaluation report yet.")
    st.code("python scripts/run_evaluation.py")
    st.stop()

# Run failure analysis on the fly
from evaluation.failure_analyzer import analyze_from_file
report = analyze_from_file(latest_json)


# ---- Top-level health ----
st.divider()
st.subheader("Health summary")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Cases", report.n_cases)
c2.metric("Passed (≥80)", report.n_passed)
c3.metric("Partial (50-79)", report.n_partial)
c4.metric("Failed (<50)", report.n_failed)


# ---- Failure modes bar ----
st.divider()
st.subheader("Failure modes (most common first)")
if report.failure_mode_counts:
    import pandas as pd
    df_modes = pd.DataFrame(
        sorted(report.failure_mode_counts.items(), key=lambda x: -x[1]),
        columns=["Failure mode", "Count"],
    )
    st.bar_chart(df_modes.set_index("Failure mode"))
else:
    st.success("No failure modes detected — every case passed every criterion.")


# ---- Blamed agents ----
st.divider()
st.subheader("Which agent should I improve next?")
if report.top_blamed_agent:
    st.error(f"**Top target:** {report.top_blamed_agent}\n\n"
             f"**Most common failure mode:** `{report.top_failure_mode}`")
    if report.blamed_agent_counts:
        import pandas as pd
        df_agents = pd.DataFrame(
            sorted(report.blamed_agent_counts.items(), key=lambda x: -x[1]),
            columns=["Agent", "Failures"],
        )
        st.dataframe(df_agents, hide_index=True, use_container_width=True)
else:
    st.success("All agents are performing within tolerance.")


# ---- Per-case breakdown ----
st.divider()
st.subheader("Per-case failure breakdown")
for c in report.per_case:
    score = c["overall_score"]
    if score >= 80:
        color = "🟢"
    elif score >= 50:
        color = "🟡"
    else:
        color = "🔴"
    modes = c["failure_modes"]
    if not modes:
        modes_text = "no failures"
    else:
        modes_text = ", ".join(modes)
    with st.expander(f"{color} **[{score}/100]** `{c['case_id']}` — "
                       f"{c.get('case_name', '')}"):
        st.markdown(f"**Failure modes:** {modes_text}")
        if c["blamed_agents"]:
            st.markdown("**Blamed agents:**")
            for a in c["blamed_agents"]:
                st.markdown(f"- {a}")
        if c["suggested_actions"]:
            st.markdown("**Suggested actions:**")
            for a in c["suggested_actions"]:
                st.markdown(f"- {a}")
        if c.get("runtime_error"):
            st.warning("Runtime error during this case")


# ---- Ablation ----
if ablation_json.exists():
    st.divider()
    st.subheader("Ablation study")
    st.caption("Component contribution to overall accuracy")
    data = json.loads(ablation_json.read_text(encoding="utf-8"))

    rows = []
    for mode_name, m in data["modes"].items():
        s = m["summary"]
        d = m.get("delta_from_full") or {}
        rows.append({
            "Mode": mode_name,
            "Score": s.get("avg_overall_score", 0),
            "ΔScore": d.get("avg_overall_score", "—") if mode_name != "full" else "(baseline)",
            "ΔCat%": d.get("category_accuracy", "—") if mode_name != "full" else "—",
            "ΔSev%": d.get("severity_accuracy", "—") if mode_name != "full" else "—",
            "ΔFile%": d.get("file_recall", "—") if mode_name != "full" else "—",
            "ΔFix%": d.get("fix_relevance", "—") if mode_name != "full" else "—",
            "ΔPM%": d.get("postmortem_quality", "—") if mode_name != "full" else "—",
        })
    import pandas as pd
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)

    st.markdown("**How to read:** negative deltas mean removing that component "
                "hurt the score. The largest negative delta is your most "
                "important component.")
else:
    st.info("No ablation data yet. Run `python scripts/run_ablation.py` for "
            "component-contribution analysis (~10-15 min).")
