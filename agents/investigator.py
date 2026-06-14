"""
PROMETHEUS — Investigator (Pre-Agent Orchestrator)

Week 7's centerpiece. Ties together every piece you've built so far:

  Input:  screenshot and/or text, optional incident time
  Steps:
    1. CV layer (if image provided)   — OCR (logs) or Vision (dashboards)
    2. Build a search query           — from CV output + raw text
    3. Codebase RAG                   — likely-affected functions
    4. Git history RAG                — recent commits in time window
    5. Postmortem RAG                 — similar past incidents
    6. LLM synthesis                  — Llama 3.3 70B reasons over all evidence
  Output: structured InvestigationReport

In Month 3 each of these steps becomes its own LangGraph agent. For now it's
a clean synchronous orchestrator — the prototype of the multi-agent system.
"""
import time
from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class InvestigationReport:
    """Complete output of an investigation."""
    # CV layer outputs
    ocr_text: str = ""
    parsed_error: dict = field(default_factory=dict)
    dashboard_analysis: dict = field(default_factory=dict)

    # RAG outputs
    rag_query: str = ""
    code_matches: list[dict] = field(default_factory=list)
    commit_matches: list[dict] = field(default_factory=list)
    incident_matches: list[dict] = field(default_factory=list)
    stackoverflow_matches: list[dict] = field(default_factory=list)

    # LLM synthesis
    hypothesis: str = ""

    # Meta
    incident_time: int = 0
    duration_seconds: float = 0.0
    steps_run: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def to_dict(self):
        return asdict(self)


SYNTHESIS_PROMPT = """You are PROMETHEUS, an autonomous incident investigation agent.
Analyze the evidence below and produce a brief, evidence-based hypothesis.

INCIDENT INPUT
{input_description}

CV LAYER OUTPUT
{cv_summary}

LIKELY-AFFECTED CODE (top {n_code} from codebase RAG)
{code_evidence}

RECENT COMMITS IN TIME WINDOW (top {n_git} from git history RAG)
{git_evidence}

SIMILAR PAST INCIDENTS (top {n_inc} from incident history RAG)
{incident_evidence}

STACK OVERFLOW SOLUTIONS (top {n_so} from cached community knowledge)
{stackoverflow_evidence}

Write an investigation report under 250 words covering:
1. Most likely root cause (be specific — cite a file/commit/past incident)
2. Why you believe this — reference the evidence above
3. Pattern recognition — does any past incident or SO answer match this signature?
4. Confidence level (high/medium/low) and what would raise it
5. Recommended next step

Stay strictly evidence-based. If a piece of evidence is missing, say so."""


class Investigator:
    """Orchestrates CV + RAG + LLM into a single investigation."""

    def __init__(self, code_retriever, git_retriever, postmortem_retriever, llm,
                 stackoverflow_retriever=None):
        self.code_retriever = code_retriever
        self.git_retriever = git_retriever
        self.postmortem_retriever = postmortem_retriever
        self.stackoverflow_retriever = stackoverflow_retriever
        self.llm = llm

    def investigate(self,
                    error_text: str = "",
                    image_bytes: Optional[bytes] = None,
                    use_ocr: bool = True,
                    use_vision: bool = False,
                    use_stackoverflow: bool = True,
                    incident_time: Optional[int] = None,
                    hours_back: float = 72,
                    top_k_code: int = 5,
                    top_k_commits: int = 8,
                    top_k_incidents: int = 3,
                    top_k_so: int = 3) -> InvestigationReport:
        start = time.time()
        report = InvestigationReport(
            incident_time=int(incident_time or time.time()),
        )

        # ---- Stage 1: CV layer ----
        cv_query_parts = [error_text] if error_text else []

        if image_bytes and use_ocr:
            try:
                from cv.ocr_engine import extract_text
                from cv.error_parser import parse_error, make_rag_query
                ocr = extract_text(image_bytes)
                report.ocr_text = ocr.joined_text
                parsed = parse_error(ocr.joined_text)
                report.parsed_error = parsed.to_dict()
                if parsed.has_anything():
                    cv_query_parts.append(make_rag_query(parsed))
                report.steps_run.append("ocr")
            except Exception as e:
                report.errors.append(f"OCR failed: {e}")

        if image_bytes and use_vision:
            try:
                from cv.vision_engine import analyze_dashboard
                from cv.dashboard_parser import (
                    parse_dashboard_response, make_rag_query as make_dash_query
                )
                from config.settings import GEMINI_API_KEY, GEMINI_MODEL
                raw = analyze_dashboard(image_bytes, api_key=GEMINI_API_KEY,
                                          model=GEMINI_MODEL)
                analysis = parse_dashboard_response(raw)
                report.dashboard_analysis = analysis.to_dict()
                if analysis.has_incident:
                    cv_query_parts.append(make_dash_query(analysis))
                report.steps_run.append("vision")
            except Exception as e:
                report.errors.append(f"Vision failed: {e}")

        # ---- Stage 2: build RAG query ----
        rag_query = " ".join(p for p in cv_query_parts if p).strip()[:400]
        if not rag_query:
            rag_query = "production incident error"
        report.rag_query = rag_query

        # ---- Stage 3: Codebase RAG ----
        try:
            code_results = self.code_retriever.search(rag_query, top_k=top_k_code)
            report.code_matches = [
                {
                    "symbol_name": r.symbol_name,
                    "filename": r.filename,
                    "start_line": r.start_line,
                    "end_line": r.end_line,
                    "similarity": r.similarity,
                    "code": r.code[:800],
                }
                for r in code_results
            ]
            report.steps_run.append("codebase_rag")
        except Exception as e:
            report.errors.append(f"Codebase RAG failed: {e}")

        # ---- Stage 4: Git history RAG ----
        try:
            commits = self.git_retriever.commits_in_window(
                report.incident_time, hours_before=hours_back,
            )
            report.commit_matches = [
                {
                    "short_hash": c.short_hash,
                    "author": c.author,
                    "date_str": c.date_str,
                    "summary": c.summary,
                    "files_changed": c.files_changed[:6],
                    "num_files": c.num_files,
                }
                for c in commits[:top_k_commits]
            ]
            report.steps_run.append("git_rag")
        except Exception as e:
            report.errors.append(f"Git RAG failed: {e}")

        # ---- Stage 5: Postmortem RAG ----
        try:
            incidents = self.postmortem_retriever.search(
                rag_query, top_k=top_k_incidents,
            )
            report.incident_matches = [
                {
                    "incident_id": m.incident_id,
                    "company": m.company,
                    "date": m.date,
                    "root_cause_type": m.root_cause_type,
                    "root_cause_summary": m.root_cause_summary,
                    "resolution": m.resolution,
                    "similarity": m.similarity,
                    "source_url": m.source_url,
                }
                for m in incidents
            ]
            report.steps_run.append("postmortem_rag")
        except Exception as e:
            report.errors.append(f"Postmortem RAG failed: {e}")

        # ---- Stage 5b: Stack Overflow RAG (4th collection) ----
        if use_stackoverflow and self.stackoverflow_retriever is not None:
            try:
                so_results = self.stackoverflow_retriever.search(
                    rag_query, top_k=top_k_so, auto_fetch=False,
                )
                report.stackoverflow_matches = [
                    {
                        "question_id": m.question_id,
                        "title": m.title,
                        "question_score": m.question_score,
                        "answer_score": m.answer_score,
                        "answer_preview": m.answer_preview,
                        "tags": m.tags,
                        "link": m.link,
                        "similarity": m.similarity,
                    }
                    for m in so_results
                ]
                report.steps_run.append("stackoverflow_rag")
            except Exception as e:
                report.errors.append(f"Stack Overflow RAG failed: {e}")

        # ---- Stage 6: LLM synthesis ----
        if self.llm is not None:
            try:
                report.hypothesis = self._synthesize(report, error_text)
                report.steps_run.append("synthesis")
            except Exception as e:
                report.errors.append(f"LLM synthesis failed: {e}")

        report.duration_seconds = round(time.time() - start, 2)
        return report

    def _synthesize(self, r: InvestigationReport, error_text: str) -> str:
        """Build the synthesis prompt and call the LLM."""
        # Format each evidence block
        input_desc = error_text or "(image-only investigation — see CV section)"

        cv_lines = []
        if r.parsed_error:
            pe = r.parsed_error
            if pe.get("error_type"):
                cv_lines.append(f"  parsed error: {pe['error_type']}: "
                                f"{pe.get('error_message', '')}")
            for f in pe.get("stack_frames", [])[:3]:
                cv_lines.append(f"  stack: {f['file']}:{f['line']}"
                                + (f" in {f['function']}" if f.get('function') else ''))
        if r.dashboard_analysis:
            d = r.dashboard_analysis
            if d.get("summary"):
                cv_lines.append(f"  dashboard: {d['summary']}")
            if d.get("likely_incident_time"):
                cv_lines.append(f"  incident time: {d['likely_incident_time']}")
        cv_summary = "\n".join(cv_lines) if cv_lines else "  (no CV evidence)"

        code_evidence = "\n".join(
            f"  - {c['symbol_name']} ({c['filename']}:{c['start_line']}-"
            f"{c['end_line']}) sim={c['similarity']}"
            for c in r.code_matches[:5]
        ) or "  (no code matches)"

        git_evidence = "\n".join(
            f"  - {c['short_hash']} {c['date_str'][:10]} {c['author']}: "
            f"{c['summary'][:80]} (files: {', '.join(c['files_changed'][:3])})"
            for c in r.commit_matches[:8]
        ) or "  (no commits in window)"

        inc_evidence = "\n".join(
            f"  - {i['company']} {i['date']} ({i['root_cause_type']}, "
            f"sim={i['similarity']}): {i['root_cause_summary'][:120]}"
            for i in r.incident_matches[:3]
        ) or "  (no similar past incidents)"

        so_evidence = "\n".join(
            f"  - [{s['similarity']}, A↑{s['answer_score']}] {s['title'][:80]}\n"
            f"      answer: {s['answer_preview'][:150]}"
            for s in r.stackoverflow_matches[:3]
        ) or "  (no relevant SO solutions in cache)"

        prompt = SYNTHESIS_PROMPT.format(
            input_description=input_desc,
            cv_summary=cv_summary,
            n_code=len(r.code_matches), code_evidence=code_evidence,
            n_git=len(r.commit_matches), git_evidence=git_evidence,
            n_inc=len(r.incident_matches), incident_evidence=inc_evidence,
            n_so=len(r.stackoverflow_matches), stackoverflow_evidence=so_evidence,
        )
        response = self.llm.invoke(prompt)
        return response.content
