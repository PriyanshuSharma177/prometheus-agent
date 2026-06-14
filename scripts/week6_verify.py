"""
PROMETHEUS — Week 6 Deliverable Check

Verifies the Gemini Vision pipeline for dashboard analysis.

Usage:
    python scripts/week6_verify.py
"""
import sys
import importlib.util
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import GEMINI_API_KEY, DATA_DIR


PASS = "[PASS]"
FAIL = "[FAIL]"


def check(label, condition, fix=""):
    print(f"  {PASS if condition else FAIL}  {label}")
    if not condition and fix:
        print(f"          fix: {fix}")
    return condition


def main():
    print("\n" + "=" * 60)
    print("  PROMETHEUS — Week 6 Verification")
    print("=" * 60 + "\n")

    all_pass = True

    # Files
    print("Vision module files:")
    for f in ["cv/vision_engine.py", "cv/dashboard_parser.py"]:
        all_pass &= check(f"  {f}", Path(f).is_file())

    print("\nScripts:")
    for f in ["scripts/diagnose_gemini.py", "scripts/test_vision.py",
              "scripts/make_dashboard_image.py"]:
        all_pass &= check(f"  {f}", Path(f).is_file())

    print("\nUI:")
    all_pass &= check("  ui/pages/5_Dashboard_Vision.py",
                      Path("ui/pages/5_Dashboard_Vision.py").is_file())

    # Dependencies
    print("\nDependencies:")
    for pkg in ["google.genai", "matplotlib", "PIL"]:
        ok = importlib.util.find_spec(pkg) is not None
        all_pass &= check(f"  {pkg} installed", ok,
                          "pip install google-genai matplotlib Pillow")

    # API key
    print("\nGemini key:")
    has_key = bool(GEMINI_API_KEY)
    all_pass &= check("  GEMINI_API_KEY set", has_key, "add to config/.env")

    # Sample image
    print("\nTest dashboard image:")
    img = DATA_DIR / "test_images" / "sample_dashboard.png"
    check("  sample_dashboard.png exists", img.exists(),
          "python scripts/make_dashboard_image.py")

    # Parser smoke test (no API call)
    print("\nDashboard parser smoke test:")
    try:
        from cv.dashboard_parser import parse_dashboard_response, make_rag_query
        fake = {
            "dashboard_type": "grafana",
            "title": "test",
            "metrics": [
                {"name": "cpu", "service": "auth", "trend": "spike",
                 "anomaly_time": "14:32", "current_value": "94%"}
            ],
            "incidents": [
                {"time": "14:32", "metric": "cpu", "description": "CPU spike",
                 "severity": "high"}
            ],
            "threshold_breaches": ["cpu > 80%"],
            "services_visible": ["auth"],
            "summary": "Spike detected",
            "_model_used": "test",
        }
        a = parse_dashboard_response(fake)
        all_pass &= check("  Parses incidents correctly",
                          a.has_incident and len(a.incidents) == 1)
        all_pass &= check("  Derives incident time",
                          a.likely_incident_time() == "14:32")
        all_pass &= check("  Generates RAG query", bool(make_rag_query(a)))
    except Exception as e:
        all_pass = False
        check(f"  Parser error: {e}", False)

    print("\n" + "=" * 60)
    if all_pass and has_key:
        print("  WEEK 6 COMPLETE.")
        print("\n  End-to-end test (uses Gemini API):")
        print("    python scripts/diagnose_gemini.py")
        print("    python scripts/test_vision.py data/test_images/sample_dashboard.png")
        print("\n  Or in Streamlit:")
        print("    streamlit run ui/app.py  (then go to Dashboard Vision page)")
    elif not has_key:
        print("  WEEK 6 CODE READY. Gemini key still needs fixing.")
        print("  Run: python scripts/diagnose_gemini.py")
    else:
        print("  Some items incomplete. Fix the [FAIL] items above.")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
