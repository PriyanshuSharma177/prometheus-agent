"""
PROMETHEUS — Log Screenshot Analyzer (Week 5)

Upload a terminal/log screenshot. PROMETHEUS will:
  1. Run OCR (EasyOCR) to extract the text
  2. Parse the text for error structure (stack frames, error types, etc.)
  3. Optionally run the parsed query through codebase RAG to find culprit code
"""
import sys
import json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import streamlit as st
from ui._helpers import (
    inject_css, get_code_retriever, codebase_index_exists,
)


st.set_page_config(page_title="Log Screenshot — PROMETHEUS", page_icon="📸",
                   layout="wide")
inject_css()

st.title("📸 Log Screenshot Analyzer")
st.caption("Upload an error/terminal screenshot. PROMETHEUS extracts the text, "
           "parses the error structure, and finds the relevant code.")


# Cached OCR loader — model loads once, ~200MB download on first use
@st.cache_resource(show_spinner="Loading EasyOCR model (~200MB first time)...")
def get_ocr():
    from cv.ocr_engine import _get_reader
    return _get_reader(gpu=False)


# ----------------------------------------------------------------
# Upload
# ----------------------------------------------------------------
col_up, col_info = st.columns([2, 1])
with col_up:
    uploaded = st.file_uploader(
        "Drop a screenshot here",
        type=["png", "jpg", "jpeg", "bmp", "webp"],
    )
with col_info:
    st.info(
        "**Tip:** if you don't have a screenshot yet, run:\n\n"
        "`python scripts/make_test_image.py`\n\n"
        "to generate a synthetic stack trace at "
        "`data/test_images/sample_error.png`"
    )

if not uploaded:
    st.stop()


# ----------------------------------------------------------------
# Show original
# ----------------------------------------------------------------
st.subheader("Uploaded image")
st.image(uploaded, use_container_width=False)


# ----------------------------------------------------------------
# Run OCR
# ----------------------------------------------------------------
from cv.ocr_engine import extract_text
from cv.error_parser import parse_error, make_rag_query

# Make sure the reader is loaded before extract_text
_ = get_ocr()

image_bytes = uploaded.getvalue()
with st.spinner("Running OCR..."):
    ocr_result = extract_text(image_bytes)

st.divider()
st.subheader("OCR Output")

mean_conf = (sum(b.confidence for b in ocr_result.blocks)
             / max(len(ocr_result.blocks), 1))
c1, c2, c3 = st.columns(3)
c1.metric("Text blocks", len(ocr_result.blocks))
c2.metric("Mean confidence", f"{mean_conf:.2f}")
c3.metric("Image size", f"{ocr_result.image_size[0]}×{ocr_result.image_size[1]}")

with st.expander("Raw extracted text", expanded=True):
    st.code(ocr_result.joined_text, language="text")


# ----------------------------------------------------------------
# Parse for error structure
# ----------------------------------------------------------------
parsed = parse_error(ocr_result.joined_text)

st.subheader("Parsed Error Structure")

if not parsed.has_anything():
    st.warning("No recognizable error pattern detected in the extracted text. "
               "OCR may have failed, or the image isn't an error screenshot.")
else:
    col_a, col_b = st.columns(2)
    with col_a:
        if parsed.error_type:
            st.markdown(f"**Error type:** `{parsed.error_type}`")
        if parsed.error_message:
            st.markdown(f"**Message:** {parsed.error_message}")
        if parsed.http_codes:
            st.markdown(f"**HTTP codes:** {', '.join(map(str, parsed.http_codes))}")
        if parsed.timestamps:
            st.markdown(f"**Timestamps:** {', '.join(parsed.timestamps)}")
    with col_b:
        if parsed.stack_frames:
            st.markdown("**Stack trace:**")
            for f in parsed.stack_frames:
                st.markdown(
                    f"- `{f.file}:{f.line}`"
                    + (f" in **{f.function}**" if f.function else "")
                )
        if parsed.file_references:
            st.markdown(f"**Other file references:** "
                        f"{', '.join(parsed.file_references[:5])}")


# ----------------------------------------------------------------
# Connect to RAG (bonus — preview of Week 7)
# ----------------------------------------------------------------
if parsed.has_anything() and codebase_index_exists():
    st.divider()
    st.subheader("🔗 Codebase Correlation")
    query = make_rag_query(parsed)
    st.markdown(f"Generated query for codebase RAG:")
    st.code(query)
    if st.button("Search codebase for related code"):
        with st.spinner("Searching..."):
            retriever = get_code_retriever()
            results = retriever.search(query, top_k=5)
        if not results:
            st.info("No relevant code found.")
        for r in results:
            with st.expander(
                f"{r.symbol_name}  (sim {r.similarity})  — {r.location}"
            ):
                st.code(r.code, language="python")
