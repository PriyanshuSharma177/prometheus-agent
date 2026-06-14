"""
PROMETHEUS — Auto-extract structured postmortem data

For each postmortem URL, fetch the page, clean the HTML, send to Groq Llama 3.3 70B,
and save as a structured JSON file. This is your evaluation ground truth.

Usage:
    python scripts/extract_postmortem.py            # Default: 20 postmortems
    python scripts/extract_postmortem.py 50         # Extract 50
    python scripts/extract_postmortem.py 50 --skip 20   # Skip first 20, do next 50
"""
import sys
import json
import re
import time
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import requests
from bs4 import BeautifulSoup

from config.settings import (
    GROQ_API_KEY, GROQ_MODEL,
    POSTMORTEMS_DIR, LINKS_FILE,
)


EXTRACTION_PROMPT = """You are analyzing a public production incident postmortem.
Extract structured data from this postmortem text and return it as JSON.

POSTMORTEM TEXT:
---
{text}
---

Return ONLY valid JSON in this EXACT schema. No markdown fences, no commentary, just the JSON object:

{{
  "incident_id": "company-name-YYYY-MM (e.g., cloudflare-2022-06)",
  "company": "Company name",
  "date": "YYYY-MM-DD or 'unknown'",
  "duration_minutes": <integer or null>,
  "affected_services": ["list", "of", "services"],
  "estimated_users_impacted": <integer or null>,
  "root_cause_type": "config_change | code_bug | infra_failure | capacity | human_error | dependency_failure | other",
  "root_cause_summary": "One clear sentence describing root cause",
  "timeline": [
    {{"time": "HH:MM UTC or relative", "event": "what happened"}}
  ],
  "resolution": "How was it ultimately resolved",
  "prevention_measures": ["specific prevention 1", "specific prevention 2"],
  "difficulty": "easy | medium | hard"
}}

Rules:
- If information isn't in the text, use null or empty array []
- "difficulty" = easy if root cause is obvious from text, hard if it requires inference
- Keep timeline events specific and chronological
- root_cause_type MUST be one of the exact enum values listed"""


def header(text):
    print(f"\n{'=' * 60}\n  {text}\n{'=' * 60}")


def fetch_page_text(url, max_chars=12000):
    """Fetch a postmortem URL and return cleaned text."""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (PROMETHEUS final-year-project research)"
        }
        r = requests.get(url, headers=headers, timeout=20, allow_redirects=True)
        r.raise_for_status()

        # Parse and clean
        soup = BeautifulSoup(r.text, "html.parser")
        for tag in soup(["script", "style", "nav", "header", "footer",
                         "aside", "iframe", "noscript"]):
            tag.decompose()

        # Prefer main/article tag if available
        main = soup.find("article") or soup.find("main") or soup.body or soup
        text = main.get_text(separator="\n", strip=True)

        # Collapse whitespace
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = re.sub(r'[ \t]+', ' ', text)

        return text[:max_chars]
    except Exception as e:
        print(f"   Fetch failed: {type(e).__name__}: {e}")
        return None


def strip_code_fences(content):
    """Remove markdown code fences if LLM wrapped JSON in them."""
    content = content.strip()
    # Remove leading ```json or ```
    content = re.sub(r'^```(?:json)?\s*\n?', '', content)
    # Remove trailing ```
    content = re.sub(r'\n?```\s*$', '', content)
    return content.strip()


def extract_to_json(text, llm):
    """Send postmortem text to LLM, get structured JSON back."""
    try:
        response = llm.invoke(EXTRACTION_PROMPT.format(text=text))
        content = strip_code_fences(response.content)
        data = json.loads(content)
        return data
    except json.JSONDecodeError as e:
        print(f"   JSON parse error: {e}")
        print(f"   LLM returned: {content[:200]}...")
        return None
    except Exception as e:
        print(f"   LLM error: {e}")
        return None


def sanitize_filename(name):
    """Make a string safe for use as a filename."""
    name = re.sub(r'[^a-z0-9\-]', '-', name.lower())
    name = re.sub(r'-+', '-', name).strip('-')
    return name[:80] or "incident"


def process_postmortem(link, llm, index, total):
    title = link["title"]
    url = link["url"]
    print(f"\n[{index}/{total}] {title[:50]}")
    print(f"   {url[:70]}")

    text = fetch_page_text(url)
    if not text or len(text) < 500:
        print("   SKIP — page text too short or unfetchable")
        return None

    data = extract_to_json(text, llm)
    if not data:
        print("   SKIP — extraction failed")
        return None

    # Add metadata
    data["source_url"] = url
    data["source_title"] = title

    # Save to JSON file
    incident_id = sanitize_filename(data.get("incident_id", f"incident-{index}"))
    out_path = POSTMORTEMS_DIR / f"{incident_id}.json"

    # If filename collides, append index
    if out_path.exists():
        out_path = POSTMORTEMS_DIR / f"{incident_id}-{index}.json"

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    print(f"   OK -> {out_path.name}")
    print(f"   Root cause: {data.get('root_cause_summary', 'N/A')[:80]}")
    return data


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("limit", nargs="?", type=int, default=20,
                        help="How many postmortems to process (default: 20)")
    parser.add_argument("--skip", type=int, default=0,
                        help="Skip first N postmortems")
    args = parser.parse_args()

    header("PROMETHEUS — Postmortem Extractor")

    if not LINKS_FILE.exists():
        print("\nERROR: postmortem_links.json not found.")
        print("Run this first: python scripts/fetch_postmortem_links.py")
        sys.exit(1)

    if not GROQ_API_KEY:
        print("\nERROR: GROQ_API_KEY not set in config/.env")
        sys.exit(1)

    with open(LINKS_FILE, encoding="utf-8") as f:
        all_links = json.load(f)

    links = all_links[args.skip:args.skip + args.limit]
    print(f"Processing {len(links)} postmortems (skipping first {args.skip})")
    print(f"Saving to: {POSTMORTEMS_DIR}")

    from langchain_groq import ChatGroq
    llm = ChatGroq(
        model=GROQ_MODEL,
        api_key=GROQ_API_KEY,
        temperature=0,
    )

    success = 0
    fail = 0

    for i, link in enumerate(links, start=args.skip + 1):
        try:
            if process_postmortem(link, llm, i, args.skip + len(links)):
                success += 1
            else:
                fail += 1
            time.sleep(2)  # rate limit politeness
        except KeyboardInterrupt:
            print("\nStopped by user.")
            break
        except Exception as e:
            print(f"   FATAL ERROR: {e}")
            fail += 1
            continue

    header(f"DONE — Success: {success}, Failed: {fail}")
    print(f"Postmortems saved in: {POSTMORTEMS_DIR}")

    # Show how many total we have
    total = len(list(POSTMORTEMS_DIR.glob("*.json")))
    print(f"Total postmortems in directory: {total}")


if __name__ == "__main__":
    main()
