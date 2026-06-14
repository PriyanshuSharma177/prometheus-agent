"""
PROMETHEUS — Week 5 Deliverable Check

Verifies the CV layer (OCR + error parser) is wired up.

Usage:
    python scripts/week5_verify.py
"""
import sys
import importlib.util
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import DATA_DIR


PASS = "[PASS]"
FAIL = "[FAIL]"


def check(label, condition, fix=""):
    print(f"  {PASS if condition else FAIL}  {label}")
    if not condition and fix:
        print(f"          fix: {fix}")
    return condition


def main():
    print("\n" + "=" * 60)
    print("  PROMETHEUS — Week 5 Verification")
    print("=" * 60 + "\n")

    all_pass = True

    # CV module files
    print("CV module files:")
    for f in ["cv/ocr_engine.py", "cv/error_parser.py"]:
        all_pass &= check(f"  {f}", Path(f).is_file())

    # Scripts
    print("\nScripts:")
    for f in ["scripts/test_ocr.py", "scripts/make_test_image.py"]:
        all_pass &= check(f"  {f}", Path(f).is_file())

    # Streamlit page
    print("\nUI:")
    all_pass &= check("  ui/pages/4_Log_Screenshot.py",
                      Path("ui/pages/4_Log_Screenshot.py").is_file())

    # Dependencies
    print("\nDependencies:")
    for pkg in ["easyocr", "PIL"]:
        ok = importlib.util.find_spec(pkg) is not None
        all_pass &= check(f"  {pkg} installed", ok,
                          f"pip install {pkg if pkg != 'PIL' else 'Pillow'}")

    # Error parser smoke test (no network, no OCR, just regex)
    print("\nError parser smoke test:")
    try:
        from cv.error_parser import parse_error, make_rag_query
        sample = ('Traceback (most recent call last):\n'
                  '  File "/app/x.py", line 42, in foo\n'
                  'KeyError: "missing"')
        p = parse_error(sample)
        all_pass &= check("  Detects error type",
                          p.error_type == "KeyError")
        all_pass &= check("  Detects stack frame",
                          len(p.stack_frames) == 1
                          and p.stack_frames[0].file == "/app/x.py"
                          and p.stack_frames[0].line == 42)
        all_pass &= check("  Generates RAG query",
                          bool(make_rag_query(p)))
    except Exception as e:
        all_pass = False
        check(f"  Parser error: {e}", False)

    # Test image available (optional but recommended)
    print("\nTest image:")
    test_img = DATA_DIR / "test_images" / "sample_error.png"
    has_img = test_img.exists()
    check(f"  Sample test image exists", has_img,
          "python scripts/make_test_image.py")

    print("\n" + "=" * 60)
    if all_pass:
        print("  WEEK 5 COMPLETE. OCR + error parser ready.")
        print("\n  Try it:")
        print("    python scripts/make_test_image.py")
        print("    python scripts/test_ocr.py data/test_images/sample_error.png")
        print("    streamlit run ui/app.py   (then go to Log Screenshot page)")
        print("\n  Next: Week 6 — Gemini Vision for dashboard screenshots.")
    else:
        print("  Some items incomplete. Fix the [FAIL] items above.")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
