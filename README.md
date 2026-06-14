# PROMETHEUS

> An autonomous AI agent that takes error logs and monitoring dashboard screenshots,
> reconstructs what happened in production, identifies root cause, and writes a
> complete SRE-standard postmortem — in under 3 minutes.

## What It Does

When a production system goes down, engineers spend 2–4 hours writing a postmortem
after an already-exhausting incident. PROMETHEUS automates that work:

- Reads monitoring dashboard screenshots via multimodal CV
- Indexes the entire codebase and git history via RAG
- Runs 6 specialized agents (LangGraph) to reconstruct the incident
- Generates a complete, structured postmortem document

## Architecture

```
INPUT (logs + screenshot + repo)
   ↓
[CV Layer]    EasyOCR + Gemini 1.5 Flash Vision
   ↓
[RAG Layer]   3 ChromaDB collections: Codebase, Deployments, Past Incidents
   ↓
[Agent Layer] 6 LangGraph agents:
              1. Timeline Reconstruction
              2. Root Cause Analysis
              3. Blast Radius Estimation
              4. Similar Incident Finder
              5. Prevention Advisor
              6. Postmortem Writer
   ↓
OUTPUT (structured postmortem + action items)
```

## Tech Stack

| Layer | Tool | Cost |
|---|---|---|
| LLM | Groq (Llama 3.3 70B) | Free |
| Vision | Gemini 1.5 Flash | Free tier |
| Agents | LangGraph | Free |
| RAG | LlamaIndex + ChromaDB | Free |
| Embeddings | sentence-transformers (local) | Free |
| Frontend | Streamlit | Free |

## Status

- [x] Week 1 — Project setup + postmortem dataset
- [x] Week 2 — Codebase RAG pipeline
- [x] Week 3 — Git history indexing
- [x] Week 4 — Basic Streamlit interface
- [x] Week 5 — OCR + error parser (CV layer stage 1)
- [x] Week 6 — Gemini Vision for dashboards
- [x] Week 7 — CV → RAG correlation + postmortem index
- [x] Week 8 — Stack Overflow knowledge base (Month 2 complete)
- [x] Week 9 — LangGraph + Agents 1-2 (Month 3 begins)
- [x] Week 10 — Agents 3-4 (Git History + Similar Incidents)
- [x] Week 11 — Agents 5-6 (Fix Suggestion + Postmortem Writer)
- [x] Week 12 — Evaluation framework + first measured numbers
- [x] Week 13 — Failure analysis, expanded test suite, ablation study
- [x] Week 14 — Reliability hardening + run history + ablation rate-limit fix
- [ ] Week 15 — Deployment to Hugging Face Spaces
- [ ] Month 4 — Evaluation + Deployment

## Setup

```bash
python -m venv venv
venv\Scripts\activate    # Windows
pip install -r requirements.txt
```

Get free API keys:
- Groq: https://console.groq.com
- Gemini: https://aistudio.google.com

Put them in `config/.env`:
```
GROQ_API_KEY=your_key_here
GEMINI_API_KEY=your_key_here
```

Verify setup:
```bash
python scripts/test_apis.py
python scripts/week1_verify.py
```
