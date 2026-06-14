"""
PROMETHEUS — Fetch Postmortem Links

Downloads the danluu/post-mortems list (curated list of real production incidents
from major companies) and saves all the links as JSON.

Output: data/postmortem_links.json

Usage:
    python scripts/fetch_postmortem_links.py
"""
import sys
import re
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import requests
from config.settings import LINKS_FILE

DANLUU_README = "https://raw.githubusercontent.com/danluu/post-mortems/master/README.md"


def fetch_links():
    print(f"Fetching postmortem list from danluu/post-mortems...")
    response = requests.get(DANLUU_README, timeout=30)
    response.raise_for_status()
    markdown = response.text

    # The format is: [Title](url). Description text...
    # Each postmortem starts a paragraph with [Company](url). followed by description
    # Pattern: link at start of line followed by a period and space
    pattern = r'\[([^\]]+)\]\((https?://[^)]+)\)'
    matches = re.findall(pattern, markdown)

    # Filter out: TOC anchors, contributor links, "other lists" section
    links = []
    seen_urls = set()
    skip_keywords = ["github.com/danluu", "twitter.com", "github.io/", "/contributors"]

    for title, url in matches:
        url = url.strip()
        title = title.strip()

        # Dedup
        if url in seen_urls:
            continue
        # Skip TOC and meta links
        if any(kw in url for kw in skip_keywords):
            continue
        # Must look like a real postmortem URL (has a path, not just domain root)
        if url.count("/") < 3:
            continue

        seen_urls.add(url)
        links.append({"title": title, "url": url})

    # Save
    LINKS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(LINKS_FILE, "w", encoding="utf-8") as f:
        json.dump(links, f, indent=2, ensure_ascii=False)

    print(f"\nFound {len(links)} postmortem links.")
    print(f"Saved to: {LINKS_FILE}")
    print("\nFirst 5 entries:")
    for link in links[:5]:
        print(f"  - {link['title'][:60]}")

    return links


if __name__ == "__main__":
    fetch_links()
