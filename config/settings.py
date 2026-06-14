"""
PROMETHEUS — central configuration.

All other scripts import from here. Never hardcode paths or API keys elsewhere.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# ============================================================
# PATHS
# ============================================================
PROJECT_ROOT = Path(__file__).parent.parent
ENV_PATH = PROJECT_ROOT / "config" / ".env"

# Load environment variables from config/.env
load_dotenv(ENV_PATH)

# Data paths
DATA_DIR = PROJECT_ROOT / "data"
POSTMORTEMS_DIR = DATA_DIR / "postmortems"
DEMO_REPO_DIR = DATA_DIR / "demo_repo"
CHROMA_DIR = DATA_DIR / "chroma_db"
LINKS_FILE = DATA_DIR / "postmortem_links.json"

# Ensure key directories exist
for d in [POSTMORTEMS_DIR, DEMO_REPO_DIR, CHROMA_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# ============================================================
# API KEYS
# ============================================================
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()

# ============================================================
# MODEL CONFIGURATION
# ============================================================
GROQ_MODEL = "llama-3.3-70b-versatile"
GEMINI_MODEL ="gemini-2.5-flash"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"

# Demo repo to clone for testing
DEMO_REPO_URL = "https://github.com/pallets/flask.git"
DEMO_REPO_NAME = "flask"

# ============================================================
# VALIDATION
# ============================================================
def validate_setup():
    """Return a list of setup issues. Empty list = all good."""
    issues = []
    if not GROQ_API_KEY:
        issues.append("GROQ_API_KEY not set in config/.env")
    if not GEMINI_API_KEY:
        issues.append("GEMINI_API_KEY not set in config/.env")
    return issues
