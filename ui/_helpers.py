"""
PROMETHEUS — Streamlit Shared Helpers

Cached loaders for the heavy resources (embedding model, retrievers, LLM).
Streamlit's @st.cache_resource ensures we only load these once per session
instead of every time a page reloads.
"""
import sys
from pathlib import Path

# Make project root importable from anywhere in ui/
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st

from config.settings import (
    CHROMA_DIR, POSTMORTEMS_DIR,
    GROQ_API_KEY, GROQ_MODEL, GEMINI_API_KEY,
)


# ----------------------------------------------------------------
# Cached resources (loaded once per session)
# ----------------------------------------------------------------
@st.cache_resource(show_spinner="Loading codebase retriever...")
def get_code_retriever():
    from rag.code_retriever import CodeRetriever
    return CodeRetriever(CHROMA_DIR)


@st.cache_resource(show_spinner="Loading git history retriever...")
def get_git_retriever():
    from rag.git_retriever import GitRetriever
    return GitRetriever(CHROMA_DIR)


@st.cache_resource(show_spinner="Connecting to Groq...")
def get_llm():
    if not GROQ_API_KEY:
        return None
    from langchain_groq import ChatGroq
    return ChatGroq(model=GROQ_MODEL, api_key=GROQ_API_KEY, temperature=0)


# ----------------------------------------------------------------
# Index status checks
# ----------------------------------------------------------------
def codebase_index_exists() -> bool:
    return (CHROMA_DIR / "chroma.sqlite3").exists()


def index_stats() -> dict:
    """Get stats about both ChromaDB collections + postmortem dataset."""
    stats = {"codebase": 0, "git_history": 0, "postmortems": 0,
             "groq_ready": bool(GROQ_API_KEY), "gemini_ready": bool(GEMINI_API_KEY)}
    if codebase_index_exists():
        try:
            import chromadb
            from chromadb.config import Settings
            client = chromadb.PersistentClient(
                path=str(CHROMA_DIR),
                settings=Settings(anonymized_telemetry=False),
            )
            for c in client.list_collections():
                if c.name in stats:
                    stats[c.name] = c.count()
        except Exception:
            pass
    if POSTMORTEMS_DIR.exists():
        stats["postmortems"] = len(list(POSTMORTEMS_DIR.glob("*.json")))
    return stats


# ----------------------------------------------------------------
# Shared UI helpers
# ----------------------------------------------------------------
def inject_css():
    """Comprehensive design system. Applied to every page."""
    st.markdown("""
    <style>
        /* ========================================================
           Design tokens
           ========================================================*/
        :root {
            --bg-deep: #0a0e1a;
            --bg-base: #0d1322;
            --bg-elevated: #161b2e;
            --bg-card: #1a2038;
            --bg-card-hover: #20274a;
            --border-subtle: #252a40;
            --border-strong: #353a54;

            --text-primary: #e8eaed;
            --text-secondary: #9aa0b0;
            --text-muted: #6b7180;

            --accent: #f5a623;          /* Prometheus amber */
            --accent-soft: rgba(245,166,35,0.12);
            --accent-glow: rgba(245,166,35,0.35);
            --accent-2: #ff6b35;        /* warm orange for gradient */

            --cyan: #5dbcf5;
            --success: #4ade80;
            --danger: #ff5566;
            --warning: #facc15;
            --purple: #a78bfa;

            --radius-sm: 8px;
            --radius-md: 12px;
            --radius-lg: 16px;
            --radius-xl: 20px;

            --shadow-sm: 0 2px 8px rgba(0,0,0,0.25);
            --shadow-md: 0 8px 24px rgba(0,0,0,0.35);
            --shadow-glow: 0 8px 24px var(--accent-glow);
        }

        /* ========================================================
           Hide Streamlit chrome we don't need
           ========================================================*/
        [data-testid="stToolbar"] { display: none; }
        #MainMenu { visibility: hidden; }
        footer { visibility: hidden; }
        header[data-testid="stHeader"] { background: transparent; }

        /* ========================================================
           App background — subtle gradient instead of flat black
           ========================================================*/
        .stApp {
            background:
                radial-gradient(ellipse 800px 600px at 10% 0%,
                                rgba(245,166,35,0.08) 0%,
                                transparent 60%),
                radial-gradient(ellipse 600px 400px at 90% 100%,
                                rgba(93,188,245,0.05) 0%,
                                transparent 60%),
                linear-gradient(180deg, var(--bg-deep) 0%, var(--bg-base) 100%);
            color: var(--text-primary);
        }
        .main .block-container { padding-top: 2rem; max-width: 1200px; }

        /* ========================================================
           Typography
           ========================================================*/
        h1, h2, h3, h4, h5, h6 {
            font-family: -apple-system, BlinkMacSystemFont, 'Inter',
                         'Segoe UI', sans-serif;
            font-weight: 700;
            letter-spacing: -0.02em;
            color: var(--text-primary);
        }
        h1 { font-size: 2.6em; line-height: 1.15; }
        h2 { font-size: 1.8em; }
        h3 { font-size: 1.35em; }

        p, div, span, label, [data-testid="stMarkdownContainer"] {
            color: var(--text-primary);
        }

        code {
            background: rgba(245,166,35,0.10);
            color: var(--accent);
            padding: 1px 6px;
            border-radius: 4px;
            font-size: 0.9em;
            font-family: 'JetBrains Mono', 'SF Mono', 'Menlo',
                         'Consolas', monospace;
        }

        /* ========================================================
           Sidebar polish
           ========================================================*/
        section[data-testid="stSidebar"] {
            background: var(--bg-deep);
            border-right: 1px solid var(--border-subtle);
        }
        section[data-testid="stSidebar"] .stRadio label,
        section[data-testid="stSidebar"] [data-testid="stSidebarNav"] li a {
            color: var(--text-secondary) !important;
            transition: color 0.15s ease;
        }
        section[data-testid="stSidebar"] [data-testid="stSidebarNav"] li a:hover {
            color: var(--accent) !important;
        }

        /* ========================================================
           Metric cards (st.metric)
           ========================================================*/
        [data-testid="stMetric"] {
            background: var(--bg-card);
            border: 1px solid var(--border-subtle);
            border-radius: var(--radius-md);
            padding: 18px 20px;
            transition: all 0.18s ease;
        }
        [data-testid="stMetric"]:hover {
            border-color: var(--accent);
            transform: translateY(-1px);
            box-shadow: var(--shadow-md);
        }
        [data-testid="stMetricLabel"] {
            font-size: 12px !important;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: var(--text-muted) !important;
            font-weight: 600;
        }
        [data-testid="stMetricValue"] {
            font-size: 1.9em !important;
            font-weight: 700;
            color: var(--text-primary) !important;
        }
        [data-testid="stMetricDelta"] {
            font-size: 13px !important;
        }

        /* ========================================================
           Buttons
           ========================================================*/
        .stButton button, .stDownloadButton button {
            background: var(--bg-card);
            color: var(--text-primary);
            border: 1px solid var(--border-strong);
            border-radius: var(--radius-sm);
            font-weight: 600;
            padding: 8px 18px;
            transition: all 0.18s ease;
        }
        .stButton button:hover, .stDownloadButton button:hover {
            background: var(--bg-card-hover);
            border-color: var(--accent);
            transform: translateY(-1px);
        }
        .stButton button[kind="primary"] {
            background: linear-gradient(135deg, var(--accent) 0%, var(--accent-2) 100%);
            color: #0a0e1a;
            border: none;
            font-weight: 700;
        }
        .stButton button[kind="primary"]:hover {
            box-shadow: var(--shadow-glow);
            transform: translateY(-1px);
        }

        /* ========================================================
           Inputs
           ========================================================*/
        .stTextInput input, .stTextArea textarea, .stNumberInput input,
        .stSelectbox > div > div, .stMultiSelect > div {
            background: var(--bg-elevated) !important;
            border: 1px solid var(--border-subtle) !important;
            border-radius: var(--radius-sm) !important;
            color: var(--text-primary) !important;
        }
        .stTextInput input:focus, .stTextArea textarea:focus {
            border-color: var(--accent) !important;
            box-shadow: 0 0 0 2px var(--accent-soft) !important;
        }

        /* ========================================================
           Result cards (used across most pages)
           ========================================================*/
        .result-card {
            background: var(--bg-card);
            border: 1px solid var(--border-subtle);
            border-left: 3px solid var(--accent);
            border-radius: var(--radius-md);
            padding: 14px 18px;
            margin-bottom: 10px;
            transition: all 0.18s ease;
        }
        .result-card:hover {
            background: var(--bg-card-hover);
            border-color: var(--accent);
            border-left-color: var(--accent-2);
            transform: translateX(2px);
        }
        .result-meta {
            color: var(--text-muted);
            font-size: 12px;
        }
        .similarity-pill {
            display: inline-block;
            background: var(--accent-soft);
            color: var(--accent);
            padding: 2px 10px;
            border-radius: 999px;
            font-size: 11px;
            font-weight: 600;
            letter-spacing: 0.02em;
        }

        /* ========================================================
           Hero (home page)
           ========================================================*/
        .prometheus-hero {
            padding: 32px 0 16px 0;
            text-align: left;
        }
        .prometheus-hero .eyebrow {
            display: inline-block;
            background: var(--accent-soft);
            color: var(--accent);
            padding: 6px 14px;
            border-radius: 999px;
            font-size: 12px;
            font-weight: 700;
            letter-spacing: 0.1em;
            text-transform: uppercase;
            margin-bottom: 18px;
            border: 1px solid var(--accent);
        }
        .prometheus-hero h1 {
            font-size: 3.4em;
            line-height: 1.05;
            margin-bottom: 16px;
            background: linear-gradient(135deg,
                #ffffff 0%, var(--accent) 50%, var(--accent-2) 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }
        .prometheus-hero .tagline {
            font-size: 1.15em;
            color: var(--text-secondary);
            max-width: 720px;
            line-height: 1.6;
            margin-bottom: 4px;
        }

        /* ========================================================
           6-agent flow visualization
           ========================================================*/
        .agent-flow {
            display: grid;
            grid-template-columns: repeat(6, 1fr);
            gap: 8px;
            margin: 20px 0 8px 0;
            position: relative;
        }
        .agent-node {
            background: var(--bg-card);
            border: 1px solid var(--border-subtle);
            border-radius: var(--radius-md);
            padding: 16px 12px;
            text-align: center;
            position: relative;
            transition: all 0.2s ease;
        }
        .agent-node:hover {
            border-color: var(--accent);
            transform: translateY(-2px);
            box-shadow: var(--shadow-md);
        }
        .agent-node.active {
            border-color: var(--accent);
            background: linear-gradient(180deg, var(--bg-card) 0%,
                                        rgba(245,166,35,0.06) 100%);
        }
        .agent-node .agent-num {
            display: inline-block;
            width: 24px;
            height: 24px;
            line-height: 24px;
            border-radius: 50%;
            background: var(--accent-soft);
            color: var(--accent);
            font-weight: 700;
            font-size: 11px;
            margin-bottom: 6px;
        }
        .agent-node .agent-icon {
            font-size: 22px;
            margin-bottom: 4px;
        }
        .agent-node .agent-name {
            font-weight: 600;
            font-size: 13px;
            color: var(--text-primary);
            margin-bottom: 4px;
        }
        .agent-node .agent-desc {
            font-size: 11px;
            color: var(--text-muted);
            line-height: 1.35;
        }
        .agent-node::after {
            content: '→';
            position: absolute;
            right: -10px;
            top: 50%;
            transform: translateY(-50%);
            color: var(--text-muted);
            font-size: 14px;
            z-index: 1;
        }
        .agent-node:last-child::after { display: none; }

        /* ========================================================
           Demo cards (home page)
           ========================================================*/
        .demo-card {
            background: var(--bg-card);
            border: 1px solid var(--border-subtle);
            border-radius: var(--radius-lg);
            padding: 20px;
            margin-bottom: 12px;
            transition: all 0.2s ease;
            min-height: 140px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }
        .demo-card:hover {
            border-color: var(--accent);
            transform: translateY(-2px);
            box-shadow: var(--shadow-md);
        }
        .demo-card .demo-title {
            font-size: 15px;
            font-weight: 700;
            color: var(--text-primary);
            margin-bottom: 6px;
            line-height: 1.3;
        }
        .demo-card .demo-pitch {
            font-size: 13px;
            color: var(--text-secondary);
            line-height: 1.5;
            margin-bottom: 12px;
        }
        .demo-card .demo-status {
            font-size: 11px;
            font-weight: 600;
            letter-spacing: 0.04em;
        }
        .demo-card .demo-status.cached {
            color: var(--success);
        }
        .demo-card .demo-status.not-cached {
            color: var(--text-muted);
        }

        /* ========================================================
           Pillar cards (architecture overview)
           ========================================================*/
        .pillar-card {
            background: var(--bg-card);
            border: 1px solid var(--border-subtle);
            border-radius: var(--radius-lg);
            padding: 22px;
            height: 100%;
            transition: all 0.2s ease;
        }
        .pillar-card:hover {
            border-color: var(--accent);
            transform: translateY(-2px);
        }
        .pillar-card .pillar-icon {
            font-size: 28px;
            margin-bottom: 12px;
        }
        .pillar-card .pillar-title {
            font-size: 16px;
            font-weight: 700;
            color: var(--text-primary);
            margin-bottom: 12px;
        }
        .pillar-card ul {
            list-style: none;
            padding: 0;
            margin: 0;
        }
        .pillar-card ul li {
            color: var(--text-secondary);
            font-size: 13px;
            padding: 4px 0;
            line-height: 1.5;
        }
        .pillar-card ul li strong {
            color: var(--text-primary);
        }

        /* ========================================================
           Score badges (eval / drill-down)
           ========================================================*/
        .score-badge {
            display: inline-block;
            padding: 3px 10px;
            border-radius: 6px;
            font-size: 12px;
            font-weight: 700;
            background: var(--bg-elevated);
        }
        .score-high { color: var(--success); border: 1px solid var(--success); }
        .score-mid  { color: var(--warning); border: 1px solid var(--warning); }
        .score-low  { color: var(--danger);  border: 1px solid var(--danger); }

        /* ========================================================
           Dividers & expanders
           ========================================================*/
        hr, [data-testid="stDivider"] {
            border: none;
            border-top: 1px solid var(--border-subtle);
            margin: 24px 0;
        }
        [data-testid="stExpander"] {
            background: var(--bg-card);
            border: 1px solid var(--border-subtle);
            border-radius: var(--radius-md);
        }
        [data-testid="stExpander"] summary {
            color: var(--text-primary) !important;
            font-weight: 600;
        }

        /* ========================================================
           Tables
           ========================================================*/
        [data-testid="stDataFrame"] {
            border: 1px solid var(--border-subtle);
            border-radius: var(--radius-md);
            overflow: hidden;
        }

        /* ========================================================
           Code blocks
           ========================================================*/
        pre {
            background: var(--bg-deep) !important;
            border: 1px solid var(--border-subtle) !important;
            border-radius: var(--radius-md) !important;
        }

        /* ========================================================
           Alert boxes (info / warning / error / success)
           ========================================================*/
        [data-testid="stAlert"] {
            border-radius: var(--radius-md);
            border-width: 1px;
            border-style: solid;
        }

        /* ========================================================
           Captions
           ========================================================*/
        [data-testid="stCaptionContainer"] {
            color: var(--text-muted);
        }
    </style>
    """, unsafe_allow_html=True)


def status_badge(ok: bool, label: str) -> str:
    icon = "🟢" if ok else "🔴"
    return f"{icon} {label}"
