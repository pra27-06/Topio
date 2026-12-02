# Topio — AI-Powered EdTech SaaS Platform

Monorepo for **Topio v1** (School CBSE Classes 6–12 & College General UG / B.Tech).

## Structure
- `frontend/` — Next.js App Router, TypeScript, Tailwind CSS, KaTeX
- `backend/` — FastAPI, Pydantic v2, PyMuPDF + Web Image Fallback, Multi-Model Router (`gpt-4o-mini` & `gemini-2.5-flash`), Playwright + KaTeX PDF/PNG renderer, `python-pptx` slide engine
- `supabase/` — PostgreSQL migrations, RLS, storage buckets, CBSE blueprint seeds
- `SCHEMA_CONTRACT.md` — Single source of truth for exact JSON field names across LLMs, renderers, and frontend
