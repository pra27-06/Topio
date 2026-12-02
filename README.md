# Topio — AI-Powered EdTech SaaS Platform

Monorepo for **Topio v1** (School CBSE Classes 6–12 & College General UG / B.Tech).

## Structure
- `frontend/` — Next.js App Router, TypeScript, Tailwind CSS, KaTeX (Light-Mode Pastel Glassmorphism Bento UI)
- `backend/` — FastAPI, Pydantic v2, PyMuPDF + Web Image Fallback, Multi-Model Router (`gpt-4o-mini` & `gemini-2.5-flash`), Playwright + KaTeX PDF/PNG renderer, `python-pptx` slide engine
- `supabase/` — PostgreSQL migrations, RLS, storage buckets, CBSE blueprint seeds
- `SCHEMA_CONTRACT.md` — Single source of truth for exact JSON field names across LLMs, renderers, and frontend

---

## Local Setup & Run Commands

### 1. Backend (`backend/`)
1. Copy `backend/.env.example` to `backend/.env` and set keys:
   - `OPENAI_API_KEY` (for School Notes & 9:16 Cheat Sheets via `gpt-4o-mini`)
   - `GEMINI_API_KEY` (for CBSE Papers & College Notes via `gemini-2.5-flash`)
   - `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET` (or set `DEV_BYPASS_AUTH=true` for local testing without Supabase)
2. Install dependencies & Playwright Chromium (once):
   ```bash
   cd backend
   pip install -e .
   python -m playwright install chromium
   ```
3. Run the FastAPI server:
   ```bash
   cd backend
   uvicorn app.main:app --reload --port 8000
   ```
4. Run backend tests:
   ```bash
   cd backend
   python -m pytest -v
   ```

### 2. Frontend (`frontend/`)
1. Copy `frontend/.env.example` to `frontend/.env.local` and set:
   - `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000`
   - `NEXT_PUBLIC_SUPABASE_URL` & `NEXT_PUBLIC_SUPABASE_ANON_KEY` (optional when `DEV_BYPASS_AUTH=true`)
2. Install dependencies and start the dev server:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
3. Verify production build & TypeScript types:
   ```bash
   cd frontend
   npm run typecheck
   npm run build
   ```
