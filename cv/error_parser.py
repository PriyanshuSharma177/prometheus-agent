"""
PROMETHEUS — Error Parser (CV Layer)

Takes raw text (from OCR or otherwise) and extracts structured error info:
  - Error type (e.g. KeyError, NullPointerException, TypeError)
  - Error message
  - Stack trace lines
  - File references with line numbers
  - HTTP status codes
  - Timestamps

This bridges OCR output → RAG queries. Once you know "auth.py line 234"
you can search the codebase for the exact function.
"""
import re
from dataclasses import dataclass, field, asdict


@dataclass
class StackFrame:
    file: str
    line: int
    function: str = ""

    def to_dict(self):
        return asdict(self)


@dataclass
class ParsedError:
    error_type: str = ""              # KeyError, TypeError, etc.
    error_message: str = ""
    stack_frames: list[StackFrame] = field(default_factory=list)
    file_references: list[str] = field(default_factory=list)
    line_references: list[int] = field(default_factory=list)
    http_codes: list[int] = field(default_factory=list)
    timestamps: list[str] = field(default_factory=list)
    raw_text: str = ""

    def has_anything(self) -> bool:
        return bool(
            self.error_type or self.stack_frames or self.file_references
            or self.http_codes
        )

    def to_dict(self):
        d = asdict(self)
        d["stack_frames"] = [f.to_dict() for f in self.stack_frames]
        return d


# ----------------------------------------------------------------
# Regex patterns
# ----------------------------------------------------------------
# Python traceback frame: File "path", line N, in func
# Python traceback frame — tolerant of OCR quirks (mismatched quotes,
# missing commas, stray brackets that OCR sometimes inserts)
RE_PY_FRAME = re.compile(
    r'File\s+[\'"\[\s]*([\w\-./]+\.\w{1,5})[\'"\]\s]*,?\s*line\s+(\d+)'
    r'(?:\s*,?\s*in\s+([\w_]+))?',
    re.IGNORECASE,
)

# Generic file:line  — auth.py:234, app/views.py:89
RE_FILE_LINE = re.compile(r'\b([\w\-/.]+\.\w{1,5})\s*[:@]\s*(\d{1,6})\b')

# Python-style ErrorType: message at end of traceback
RE_PY_ERROR = re.compile(
    r'\b([A-Z][a-zA-Z]*(?:Error|Exception|Warning))\b\s*:\s*(.+?)(?:\n|$)',
)

# Java/JS-style errors
RE_JAVA_ERROR = re.compile(
    r'\b([a-z]+(?:\.[A-Z]\w+)+(?:Exception|Error))\b\s*:?\s*(.*?)(?:\n|$)',
)

# Generic uppercase error type
RE_GENERIC_ERROR = re.compile(
    r'\b([A-Z][a-zA-Z]+(?:Error|Exception|Fault|Failure))\b\s*[:.]?\s*([^\n]*)',
)

# HTTP status codes (3-digit, 4xx/5xx most common in incidents)
RE_HTTP = re.compile(r'\b(?:HTTP\s+|status\s+|code\s+)?([45]\d{2})\b', re.IGNORECASE)

# ISO and common timestamp formats
RE_TIMESTAMP = re.compile(
    r'\b(\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+\-]\d{2}:?\d{2})?)\b'
)


def parse_error(text: str) -> ParsedError:
    """Extract every structured signal we can find from a chunk of text."""
    out = ParsedError(raw_text=text)

    # 1. Python stack frames
    for m in RE_PY_FRAME.finditer(text):
        path, lineno, fn = m.group(1), int(m.group(2)), (m.group(3) or "")
        out.stack_frames.append(StackFrame(file=path, line=lineno, function=fn))

    # 2. Generic file:line references (catch what stack frames missed)
    for m in RE_FILE_LINE.finditer(text):
        path, lineno = m.group(1), int(m.group(2))
        # skip if already in stack frames
        if not any(f.file == path and f.line == lineno for f in out.stack_frames):
            out.file_references.append(path)
            out.line_references.append(lineno)

    # 3. Error type + message (try patterns in priority order)
    for pattern in (RE_PY_ERROR, RE_JAVA_ERROR, RE_GENERIC_ERROR):
        m = pattern.search(text)
        if m:
            out.error_type = m.group(1)
            out.error_message = m.group(2).strip()
            break

    # 4. HTTP codes
    out.http_codes = sorted(set(int(m.group(1)) for m in RE_HTTP.finditer(text)))

    # 5. Timestamps
    out.timestamps = list(dict.fromkeys(  # de-dup, preserve order
        m.group(1) for m in RE_TIMESTAMP.finditer(text)
    ))

    return out


def make_rag_query(parsed: ParsedError) -> str:
    """Turn parsed error into a good query for the codebase RAG."""
    parts = []
    if parsed.error_type:
        parts.append(parsed.error_type)
    if parsed.error_message:
        parts.append(parsed.error_message[:120])
    if parsed.stack_frames:
        # Include the most recent (topmost in code) frame's function
        last = parsed.stack_frames[-1]
        if last.function:
            parts.append(f"function {last.function}")
    if parsed.file_references and not parsed.stack_frames:
        parts.append(parsed.file_references[0])
    return " ".join(parts)[:300]


if __name__ == "__main__":
    sample = """
    Traceback (most recent call last):
      File "/app/payment/handler.py", line 234, in process_payment
        amount = order["total_amount"]
      File "/app/payment/handler.py", line 89, in validate_order
        check_user(user_id)
    KeyError: 'total_amount'

    Status: 500
    Time: 2026-05-30T14:32:17Z
    """
    p = parse_error(sample)
    import json
    print(json.dumps(p.to_dict(), indent=2, default=str))
    print("\nGenerated RAG query:", make_rag_query(p))
