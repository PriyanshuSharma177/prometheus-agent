"""
PROMETHEUS — OCR Engine (CV Layer)

EasyOCR wrapper. Loads the model once (heavy: ~200MB on first run), then
extracts text from images. Returns structured blocks with bounding boxes
and confidence scores, plus a clean joined-text version.

This is the first stage of the CV layer. Stage 2 (Week 6) uses Gemini Vision
for dashboard screenshots; this stage handles log/terminal screenshots where
EasyOCR is faster and more accurate.
"""
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Union

# Lazy import — easyocr is heavy
_reader = None


@dataclass
class TextBlock:
    """One detected piece of text with its bounding box."""
    text: str
    confidence: float
    bbox: list[list[float]]   # [[x1,y1],[x2,y2],[x3,y3],[x4,y4]]

    @property
    def y_top(self):
        return min(p[1] for p in self.bbox)

    @property
    def x_left(self):
        return min(p[0] for p in self.bbox)

    def to_dict(self):
        return asdict(self)


@dataclass
class OCRResult:
    """The full output of an OCR run."""
    blocks: list[TextBlock]
    joined_text: str          # all blocks in reading order, newline-separated
    image_size: tuple[int, int]

    def to_dict(self):
        return {
            "blocks": [b.to_dict() for b in self.blocks],
            "joined_text": self.joined_text,
            "image_size": list(self.image_size),
        }


def _get_reader(gpu: bool = False):
    """Lazy-load the EasyOCR reader (downloads ~200MB on first call)."""
    global _reader
    if _reader is None:
        import easyocr
        _reader = easyocr.Reader(["en"], gpu=gpu, verbose=False)
    return _reader


def extract_text(image: Union[str, Path, bytes], gpu: bool = False) -> OCRResult:
    """
    Run OCR on an image and return structured text blocks.

    image: file path, bytes, or anything EasyOCR accepts (numpy array, PIL Image).
    """
    # Get image size for reference
    from PIL import Image as PILImage
    import io
    if isinstance(image, (str, Path)):
        img = PILImage.open(image)
        image_size = img.size
        image_arg = str(image)
    elif isinstance(image, bytes):
        img = PILImage.open(io.BytesIO(image))
        image_size = img.size
        # EasyOCR accepts bytes too via numpy conversion
        import numpy as np
        image_arg = np.array(img.convert("RGB"))
    else:
        # PIL Image or numpy array
        if hasattr(image, "size"):
            image_size = image.size
            import numpy as np
            image_arg = np.array(image.convert("RGB"))
        else:
            image_size = (image.shape[1], image.shape[0])
            image_arg = image

    reader = _get_reader(gpu=gpu)
    raw = reader.readtext(image_arg)

    blocks = [
        TextBlock(text=str(text), confidence=float(conf), bbox=[list(p) for p in bbox])
        for bbox, text, conf in raw
    ]

    # Sort top-to-bottom, then left-to-right within each row
    blocks.sort(key=lambda b: (round(b.y_top / 15), b.x_left))

    # Group blocks into lines by Y position
    lines, current_line, current_y = [], [], None
    for b in blocks:
        if current_y is None or abs(b.y_top - current_y) < 15:
            current_line.append(b.text)
            current_y = b.y_top if current_y is None else current_y
        else:
            lines.append(" ".join(current_line))
            current_line = [b.text]
            current_y = b.y_top
    if current_line:
        lines.append(" ".join(current_line))

    joined = "\n".join(lines)
    return OCRResult(blocks=blocks, joined_text=joined, image_size=image_size)


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python -m cv.ocr_engine <image_path>")
        sys.exit(1)
    print(f"Running OCR on {sys.argv[1]}...")
    result = extract_text(sys.argv[1])
    print(f"\nFound {len(result.blocks)} text blocks")
    print(f"Image size: {result.image_size}")
    print("\n--- Extracted text ---")
    print(result.joined_text)
