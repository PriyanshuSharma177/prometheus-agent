"""
PROMETHEUS — API Connection Test
Run this FIRST after setting your API keys in config/.env

Usage:
    python scripts/test_apis.py
"""
import sys
from pathlib import Path

# Add project root to path so we can import config
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import (
    GROQ_API_KEY, GEMINI_API_KEY,
    GROQ_MODEL, GEMINI_MODEL,
    validate_setup,
)


def header(text):
    print("\n" + "=" * 60)
    print(f"  {text}")
    print("=" * 60)


def ok(text):
    print(f"  [OK]   {text}")


def fail(text):
    print(f"  [FAIL] {text}")


def test_groq():
    """Verify Groq API key works and Llama 3.3 70B responds."""
    print("\n  Testing Groq (LLM layer)...")
    from langchain_groq import ChatGroq
    llm = ChatGroq(
        model=GROQ_MODEL,
        api_key=GROQ_API_KEY,
        temperature=0,
    )
    response = llm.invoke("Reply with exactly this and nothing else: PROMETHEUS Groq layer online")
    text = response.content.strip()
    print(f"         Response: {text}")
    return "PROMETHEUS" in text or "online" in text.lower()


def test_gemini():
    """Verify Gemini Vision API key works."""
    print("\n  Testing Gemini (Vision layer)...")
    from google import genai
    client = genai.Client(api_key=GEMINI_API_KEY)
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents="Reply with exactly this and nothing else: PROMETHEUS Vision layer ready"
    )
    text = response.text.strip()
    print(f"         Response: {text}")
    return "PROMETHEUS" in text or "ready" in text.lower()


def main():
    header("PROMETHEUS — API Connection Test")

    # Check setup first
    issues = validate_setup()
    if issues:
        print("\n  Setup issues found:")
        for issue in issues:
            fail(issue)
        print("\n  Fix: put your API keys in config/.env")
        print("  Template at: config/.env.template")
        sys.exit(1)

    # Test Groq
    try:
        if test_groq():
            ok("Groq connected, Llama 3.3 70B responding")
        else:
            fail("Groq responded but content unexpected")
            sys.exit(1)
    except Exception as e:
        fail(f"Groq error: {e}")
        sys.exit(1)

    # Test Gemini
    try:
        if test_gemini():
            ok("Gemini connected, Vision model ready")
        else:
            fail("Gemini responded but content unexpected")
            sys.exit(1)
    except Exception as e:
        fail(f"Gemini error: {e}")
        sys.exit(1)

    header("ALL APIs WORKING — You are ready to proceed")
    print()


if __name__ == "__main__":
    main()
