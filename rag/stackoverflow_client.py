"""
PROMETHEUS — Stack Exchange API Client

Fetches relevant questions + accepted answers from Stack Overflow.

Why API instead of bulk dump:
  - Full SO dump is 50GB+. Indexing locally on a student laptop is impractical.
  - The Stack Exchange API gives 300 free requests/day per IP (10000 with a key).
  - Live results are fresher than a static dump.
  - Combined with a ChromaDB cache (stackoverflow_indexer), repeat queries are free.
"""
import re
import time
from dataclasses import dataclass, field, asdict

import requests
from bs4 import BeautifulSoup


API_BASE = "https://api.stackexchange.com/2.3"
USER_AGENT = "PROMETHEUS-research/1.0"
DEFAULT_TIMEOUT = 20


@dataclass
class SOQuestion:
    """A Stack Overflow question with its accepted answer."""
    question_id: int
    title: str
    question_body: str          # plain text, HTML stripped
    answer_id: int = 0
    answer_body: str = ""        # plain text, HTML stripped
    question_score: int = 0
    answer_score: int = 0
    tags: list[str] = field(default_factory=list)
    link: str = ""
    is_accepted: bool = False

    def to_dict(self):
        return asdict(self)

    def embed_text(self) -> str:
        """Text we'll embed for semantic search."""
        parts = [
            f"Question: {self.title}",
            self.question_body[:800],
        ]
        if self.answer_body:
            parts.append("Accepted Answer:")
            parts.append(self.answer_body[:1500])
        return "\n\n".join(parts)


def _strip_html(html: str) -> str:
    """Convert SO post HTML to plain text."""
    if not html:
        return ""
    soup = BeautifulSoup(html, "html.parser")
    # Preserve code blocks with their language hints if any
    for code in soup.find_all("code"):
        code.replace_with(f"`{code.get_text()}`")
    text = soup.get_text(separator="\n", strip=True)
    # Collapse excess whitespace
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def search_questions(query: str,
                     tags: list[str] = None,
                     page_size: int = 5,
                     accepted_only: bool = True) -> tuple[list[dict], dict]:
    """
    Search Stack Overflow for relevant questions.

    Returns (items, quota_info).
    quota_info has 'quota_remaining' and 'quota_max'.
    """
    params = {
        "q": query[:200],
        "site": "stackoverflow",
        "sort": "relevance",
        "pagesize": page_size,
        "filter": "withbody",   # include body in response
    }
    if accepted_only:
        params["accepted"] = "True"
    if tags:
        params["tagged"] = ";".join(tags)

    response = requests.get(
        f"{API_BASE}/search/advanced",
        params=params,
        headers={"User-Agent": USER_AGENT},
        timeout=DEFAULT_TIMEOUT,
    )
    response.raise_for_status()
    data = response.json()
    if "error_id" in data:
        raise RuntimeError(f"Stack Exchange API error: {data.get('error_message')}")
    quota = {
        "quota_max": data.get("quota_max"),
        "quota_remaining": data.get("quota_remaining"),
    }
    return data.get("items", []), quota


def get_answers(answer_ids: list[int]) -> list[dict]:
    """Fetch full answer bodies by answer IDs."""
    if not answer_ids:
        return []
    ids_str = ";".join(map(str, answer_ids[:100]))   # API limit: 100
    response = requests.get(
        f"{API_BASE}/answers/{ids_str}",
        params={
            "site": "stackoverflow",
            "filter": "withbody",
            "sort": "votes",
        },
        headers={"User-Agent": USER_AGENT},
        timeout=DEFAULT_TIMEOUT,
    )
    response.raise_for_status()
    data = response.json()
    if "error_id" in data:
        raise RuntimeError(f"Stack Exchange API error: {data.get('error_message')}")
    return data.get("items", [])


def fetch_solutions(query: str,
                    tags: list[str] = None,
                    page_size: int = 5,
                    accepted_only: bool = True) -> tuple[list[SOQuestion], dict]:
    """
    High-level: search SO for a query, return SOQuestion objects with accepted
    answers populated.
    """
    questions, quota = search_questions(query, tags, page_size, accepted_only)
    if not questions:
        return [], quota

    # Collect accepted answer IDs
    answer_ids = [q["accepted_answer_id"] for q in questions
                  if q.get("accepted_answer_id")]
    answers_by_id = {}
    if answer_ids:
        try:
            time.sleep(0.3)  # be polite to the API
            for ans in get_answers(answer_ids):
                answers_by_id[ans["answer_id"]] = ans
        except Exception:
            pass

    out = []
    for q in questions:
        ans_id = q.get("accepted_answer_id", 0)
        ans = answers_by_id.get(ans_id, {})
        out.append(SOQuestion(
            question_id=q["question_id"],
            title=q["title"],
            question_body=_strip_html(q.get("body", "")),
            answer_id=ans_id,
            answer_body=_strip_html(ans.get("body", "")) if ans else "",
            question_score=q.get("score", 0),
            answer_score=ans.get("score", 0) if ans else 0,
            tags=q.get("tags", []),
            link=q.get("link", ""),
            is_accepted=bool(ans_id),
        ))
    return out, quota


if __name__ == "__main__":
    import sys
    query = " ".join(sys.argv[1:]) or "python AttributeError NoneType has no attribute"
    print(f"Searching SO for: {query}\n")
    results, quota = fetch_solutions(query, page_size=3)
    print(f"Quota remaining: {quota['quota_remaining']}/{quota['quota_max']}")
    print(f"Got {len(results)} questions with accepted answers\n")
    for r in results:
        print(f"  [{r.question_score}↑ Q / {r.answer_score}↑ A] {r.title}")
        print(f"    {r.link}")
        print(f"    tags: {', '.join(r.tags)}")
        print(f"    answer preview: {r.answer_body[:150]}")
        print()
