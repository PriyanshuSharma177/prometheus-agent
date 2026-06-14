"""
PROMETHEUS — Generate Test Error Screenshot

Creates a fake stack trace image so you can test the OCR pipeline without
having to take a screenshot first. Saves to data/test_images/sample_error.png.

Usage:
    python scripts/make_test_image.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from PIL import Image, ImageDraw, ImageFont
from config.settings import DATA_DIR


OUTPUT_DIR = DATA_DIR / "test_images"

SAMPLE_TRACEBACK = """Traceback (most recent call last):
  File "/app/api/views.py", line 187, in checkout
    user_session = session_store.get(session_id)
  File "/app/sessions/store.py", line 142, in get
    return self._backend[key]
  File "/app/sessions/store.py", line 89, in _backend
    raise AttributeError("session backend not initialized")
AttributeError: session backend not initialized

[2026-05-30T14:32:17Z] ERROR HTTP 500
Request ID: req-a4b2c1d8
User affected: 12,847"""


def _get_font(size=18):
    """Try to find a monospace font; fall back to default."""
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
        "C:/Windows/Fonts/consola.ttf",          # Windows Consolas
        "C:/Windows/Fonts/cour.ttf",             # Windows Courier
        "/System/Library/Fonts/Menlo.ttc",       # macOS
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def make_image(text: str = SAMPLE_TRACEBACK, output: Path = None):
    output = output or (OUTPUT_DIR / "sample_error.png")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    font = _get_font(size=18)
    lines = text.splitlines()

    # Calculate canvas size
    line_height = 26
    padding = 20
    max_line_width = max(font.getbbox(line)[2] for line in lines)
    width = int(max_line_width + 2 * padding)
    height = len(lines) * line_height + 2 * padding

    # Draw — terminal-style: dark bg, light text, red errors
    img = Image.new("RGB", (width, height), color=(20, 24, 32))
    draw = ImageDraw.Draw(img)

    y = padding
    for line in lines:
        color = (220, 220, 220)
        if any(line.strip().startswith(kw) for kw in
               ("AttributeError", "KeyError", "TypeError", "ValueError",
                "RuntimeError", "Exception", "Error")):
            color = (255, 100, 100)
        elif "ERROR" in line or "HTTP 5" in line:
            color = (255, 180, 60)
        elif line.strip().startswith("File"):
            color = (180, 200, 255)
        draw.text((padding, y), line, fill=color, font=font)
        y += line_height

    img.save(output)
    print(f"Saved test image: {output}")
    return output


if __name__ == "__main__":
    path = make_image()
    print(f"\nNow test OCR on it:")
    print(f"  python scripts/test_ocr.py {path}")
