"""
PROMETHEUS — Gemini Diagnostic

Run this if Gemini is broken. It tells you exactly what's wrong and how to fix.

Usage:
    python scripts/diagnose_gemini.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import GEMINI_API_KEY


def header(text):
    print(f"\n{'=' * 60}\n  {text}\n{'=' * 60}")


def main():
    header("PROMETHEUS — Gemini Diagnostic")

    if not GEMINI_API_KEY:
        print("\n[FAIL] GEMINI_API_KEY is empty in config/.env")
        print("       Fix: add your key to config/.env")
        sys.exit(1)

    print(f"\nUsing API key: {GEMINI_API_KEY[:8]}...{GEMINI_API_KEY[-4:]}")

    # Try the new SDK
    try:
        from google import genai
    except ImportError:
        print("\n[FAIL] google-genai package not installed")
        print("       Fix: pip install google-genai")
        sys.exit(1)

    client = genai.Client(api_key=GEMINI_API_KEY)

    # Step 1: list available models
    print("\n[Step 1] Listing models your key has access to...")
    try:
        models = list(client.models.list())
        print(f"         Found {len(models)} models")
        usable = []
        for m in models:
            name = m.name.replace("models/", "")
            supports = getattr(m, "supported_actions", []) or []
            if "generateContent" in supports or hasattr(m, "input_token_limit"):
                usable.append(name)
        print(f"         Models supporting generateContent: {len(usable)}")
        for name in usable[:10]:
            print(f"           - {name}")
    except Exception as e:
        print(f"         [FAIL] {type(e).__name__}: {str(e)[:200]}")
        print("\nThis means the key is invalid OR the project hasn't enabled the API.")
        print("Fix: create a fresh key from https://aistudio.google.com")
        print("     Click 'Get API Key' → 'Create API key in new project'")
        sys.exit(1)

    # Step 2: try generating content
    print("\n[Step 2] Trying to generate content with a known-good model...")
    models_to_try = ["gemini-2.0-flash", "gemini-1.5-flash", "gemini-1.5-flash-8b",
                     "gemini-2.0-flash-lite"]
    working_model = None
    for model_name in models_to_try:
        try:
            print(f"         Trying {model_name}...", end=" ", flush=True)
            response = client.models.generate_content(
                model=model_name,
                contents="Reply with exactly: ONLINE",
            )
            text = response.text.strip()
            if "ONLINE" in text.upper():
                print(f"WORKS")
                working_model = model_name
                break
            else:
                print(f"weird response: {text[:50]}")
        except Exception as e:
            err_msg = str(e)
            if "limit: 0" in err_msg or "RESOURCE_EXHAUSTED" in err_msg:
                print("no free-tier quota for this model")
            elif "404" in err_msg or "NOT_FOUND" in err_msg:
                print("model not available")
            else:
                print(f"{type(e).__name__}: {err_msg[:80]}")

    # Verdict
    header("VERDICT")
    if working_model:
        print(f"\n[OK] Gemini is working. Use model: {working_model}")
        print(f"\nUpdate config/settings.py if needed:")
        print(f'    GEMINI_MODEL = "{working_model}"')
    else:
        print("\n[FAIL] No working model found with this API key.")
        print("\nThis means your key doesn't have free-tier quota allocated.")
        print("This happens when the key was created in Google Cloud Console")
        print("instead of AI Studio.")
        print("\nFix (takes 2 minutes):")
        print("  1. Go to https://aistudio.google.com")
        print("  2. Sign in with Google")
        print("  3. Click 'Get API Key' (top left)")
        print("  4. Click 'Create API key' -> 'Create API key in new project'")
        print("  5. Copy the NEW key")
        print("  6. Replace GEMINI_API_KEY in config/.env")
        print("  7. Run this diagnostic again")
        sys.exit(1)


if __name__ == "__main__":
    main()
