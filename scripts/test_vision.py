"""
PROMETHEUS — Gemini Vision Test

Analyze a dashboard screenshot end-to-end:
  1. Gemini Vision reads the image and returns structured JSON
  2. Dashboard parser validates and enriches the output

Usage:
    python scripts/test_vision.py path/to/dashboard.png
    python scripts/test_vision.py data/test_images/sample_dashboard.png
"""
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import GEMINI_API_KEY, GEMINI_MODEL
from cv.vision_engine import analyze_dashboard
from cv.dashboard_parser import parse_dashboard_response, make_rag_query


def main():
    if len(sys.argv) < 2:
        print("Usage: python scripts/test_vision.py <image_path>")
        print("\nGenerate a synthetic dashboard first:")
        print("    python scripts/make_dashboard_image.py")
        sys.exit(1)

    if not GEMINI_API_KEY:
        print("[FAIL] GEMINI_API_KEY not set in config/.env")
        print("       Run: python scripts/diagnose_gemini.py")
        sys.exit(1)

    image_path = Path(sys.argv[1])
    if not image_path.exists():
        print(f"File not found: {image_path}")
        sys.exit(1)

    print("=" * 60)
    print("  PROMETHEUS — Gemini Vision Test")
    print("=" * 60)
    print(f"Image: {image_path}")
    print(f"Model: {GEMINI_MODEL}\n")

    print("[Step 1/2] Sending image to Gemini Vision...")
    try:
        raw = analyze_dashboard(image_path, api_key=GEMINI_API_KEY,
                                 model=GEMINI_MODEL)
    except Exception as e:
        print(f"\n[FAIL] Gemini error: {type(e).__name__}: {str(e)[:300]}")
        print("\nRun: python scripts/diagnose_gemini.py")
        sys.exit(1)

    if raw.get("_parse_error"):
        print("[WARN] Gemini response wasn't valid JSON.")
        print("Raw response:", raw.get("raw_response", "")[:400])
        sys.exit(1)

    print("[Step 2/2] Parsing into structured analysis...")
    analysis = parse_dashboard_response(raw)

    print("\n--- Structured Dashboard Analysis ---")
    print(json.dumps(analysis.to_dict(), indent=2, default=str))

    print("\n--- Derived Insights ---")
    print(f"Has incident:           {analysis.has_incident}")
    print(f"Affected services:      {analysis.affected_services}")
    print(f"Likely incident time:   {analysis.likely_incident_time() or '(not detected)'}")
    print(f"Generated RAG query:    {make_rag_query(analysis)}")

    if analysis.has_incident:
        print("\n[OK] Dashboard analyzed successfully — incident detected.")
    else:
        print("\n[INFO] No incident pattern detected. Dashboard may be healthy.")


if __name__ == "__main__":
    main()
