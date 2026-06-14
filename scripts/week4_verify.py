"""
PROMETHEUS — Week 4 Deliverable Check

Verifies the Streamlit UI is in place and indexes are ready.

Usage:
    python scripts/week4_verify.py
"""
import sys
import importlib.util
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import CHROMA_DIR, GROQ_API_KEY


PASS = "[PASS]"
FAIL = "[FAIL]"


def check(label, condition, fix=""):
    print(f"  {PASS if condition else FAIL}  {label}")
    if not condition and fix:
        print(f"          fix: {fix}")
    return condition


def main():
    print("\n" + "=" * 60)
    print("  PROMETHEUS — Week 4 Verification")
    print("=" * 60 + "\n")

    all_pass = True

    # UI files
    print("Streamlit UI files:")
    files = [
        "ui/app.py",
        "ui/_helpers.py",
        "ui/pages/1_Codebase_QA.py",
        "ui/pages/2_Git_History.py",
        "ui/pages/3_Incident_Correlator.py",
    ]
    for f in files:
        all_pass &= check(f"  {f}", Path(f).is_file())

    # Streamlit installed
    print("\nDependencies:")
    streamlit_ok = importlib.util.find_spec("streamlit") is not None
    all_pass &= check("  streamlit installed", streamlit_ok,
                      "pip install streamlit")

    # Indexes
    print("\nIndexes:")
    has_index = (CHROMA_DIR / "chroma.sqlite3").exists()
    all_pass &= check("  ChromaDB present", has_index,
                      "python scripts/build_index.py && "
                      "python scripts/build_git_index.py")

    if has_index:
        try:
            import chromadb
            from chromadb.config import Settings
            client = chromadb.PersistentClient(
                path=str(CHROMA_DIR),
                settings=Settings(anonymized_telemetry=False),
            )
            names = [c.name for c in client.list_collections()]
            all_pass &= check("  codebase collection", "codebase" in names,
                              "python scripts/build_index.py")
            all_pass &= check("  git_history collection",
                              "git_history" in names,
                              "python scripts/build_git_index.py")
        except Exception as e:
            check(f"  ChromaDB error: {e}", False)
            all_pass = False

    # LLM key
    print("\nLLM:")
    all_pass &= check("  GROQ_API_KEY set", bool(GROQ_API_KEY),
                      "add key to config/.env")

    print("\n" + "=" * 60)
    if all_pass:
        print("  WEEK 4 COMPLETE. UI is built. Month 1 done.")
        print("\n  Launch the app:")
        print("      streamlit run ui/app.py")
        print("\n  Next: Month 2 — Computer Vision + Multimodal layer.")
    else:
        print("  Some items incomplete. Fix the [FAIL] items above.")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
