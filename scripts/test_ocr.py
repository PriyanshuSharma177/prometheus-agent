"""
PROMETHEUS — OCR Test Tool

Run OCR on any image file and show:
  - Extracted text
  - Parsed error structure
  - Suggested RAG query

Usage:
    python scripts/test_ocr.py path/to/screenshot.png
    python scripts/test_ocr.py data/test_images/sample_error.png
"""
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from cv.ocr_engine import extract_text
from cv.error_parser import parse_error, make_rag_query


def main():
    if len(sys.argv) < 2:
        print("Usage: python scripts/test_ocr.py <image_path>")
        print("\nIf you don't have an image yet:")
        print("    python scripts/make_test_image.py")
        sys.exit(1)

    image_path = Path(sys.argv[1])
    if not image_path.exists():
        print(f"File not found: {image_path}")
        sys.exit(1)

    print("=" * 60)
    print("  PROMETHEUS — OCR + Error Parser Test")
    print("=" * 60)
    print(f"Image: {image_path}")
    print("\n[Step 1/2] Running EasyOCR...")
    print("(first run downloads ~200MB of model files, be patient)\n")

    ocr_result = extract_text(image_path)
    print(f"Detected {len(ocr_result.blocks)} text blocks "
          f"(image size: {ocr_result.image_size})")
    print(f"Mean confidence: "
          f"{sum(b.confidence for b in ocr_result.blocks)/max(len(ocr_result.blocks),1):.2f}")

    print("\n--- Extracted text ---")
    print(ocr_result.joined_text)

    print("\n[Step 2/2] Parsing error structure...")
    parsed = parse_error(ocr_result.joined_text)

    print("\n--- Parsed structure ---")
    print(json.dumps(parsed.to_dict(), indent=2, default=str))

    print("\n--- Suggested RAG query ---")
    print(f"  {make_rag_query(parsed)}")

    if parsed.has_anything():
        print("\n[OK] Error structure detected — ready for codebase RAG correlation.")
    else:
        print("\n[WARN] No error structure detected. OCR may have failed, "
              "or the image doesn't contain a recognizable error pattern.")


if __name__ == "__main__":
    main()
