<!-- TOPIO | Product + Engineering README -->

<div align="center">
  <img src="frontend/public/topio-logo.png" width="104" alt="Topio logo" />

  <h1>TOPIO</h1>
  <h3>From PDFs to <span>full-marks thinking.</span></h3>
  <p><strong>Your syllabus in. Your study system out.</strong></p>
  <p>
    An AI-powered academic workspace for CBSE students, college learners and coaching teachers.
    Upload learning material, choose what you need, and let purpose-built AI pipelines do the heavy lifting.
  </p>

  <p>
    <a href="https://topio.vercel.app"><strong>✦ OPEN TOPIO</strong></a>
    &nbsp;·&nbsp;
    <a href="#-the-product">The product</a>
    &nbsp;·&nbsp;
    <a href="#-under-the-hood">Architecture</a>
    &nbsp;·&nbsp;
    <a href="#-run-it-locally">Run locally</a>
  </p>

  <p>
    <img src="https://img.shields.io/badge/STATUS-Active%20Development-7c3aed?style=for-the-badge" alt="Active development" />
    <img src="https://img.shields.io/badge/Next.js-15-111827?style=for-the-badge&logo=nextdotjs" alt="Next.js 15" />
    <img src="https://img.shields.io/badge/FastAPI-Python-009688?style=for-the-badge&logo=fastapi" alt="FastAPI" />
    <img src="https://img.shields.io/badge/AI-Multi--Model-4285F4?style=for-the-badge&logo=googlegemini" alt="Multi model AI" />
    <img src="https://img.shields.io/badge/Supabase-Postgres%20%2B%20Storage-3FCF8E?style=for-the-badge&logo=supabase" alt="Supabase" />
  </p>
  <p>
    <img src="https://img.shields.io/badge/TypeScript-5.7-3178C6?style=flat-square&logo=typescript&logoColor=white" alt="TypeScript" />
    <img src="https://img.shields.io/badge/React-19-149ECA?style=flat-square&logo=react&logoColor=white" alt="React" />
    <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python" />
    <img src="https://img.shields.io/badge/Exports-PDF%20%7C%20PPTX%20%7C%20PNG-DB2777?style=flat-square" alt="Exports" />
  </p>
</div>

<div align="center">
  <img src="frontend/public/study-light-hero.jpg" width="100%" alt="Topio's sunlit, calm study atmosphere" />
  <sub><em>A calmer workspace for doing the hard work of learning.</em></sub>
</div>

---

## ✦ The product

**Topio is not another chat box with a PDF upload button.** It is an academic document pipeline: it understands the selected learning context, extracts source material, routes the task to a suitable model, validates the result, resolves diagrams and renders useful study assets.

| | **SCHOOL · CBSE 6–12** | **COLLEGE · UG / B.TECH** |
|:--|:--|:--|
| **Learn** | Detailed notes with class-aware explanations | Deep conceptual notes, derivations and worked numericals |
| **Revise** | Cheat sheets, key definitions and formulas | Formula sheets, derivations and exam-focused points |
| **Practice** | CBSE/coaching-style question papers and answer keys | Basic → Medium → Hard practice and assignment solutions |
| **Teach** | Branded papers for coaching workflows | Presentation-ready notes and technical explanations |
| **Language** | Formal English / Hinglish | Formal English / Hinglish |

### The outputs

<div align="center">
  <table>
    <tr>
      <td align="center" width="25%"><h2>📚</h2><strong>Notes</strong><br/><sub>Screen + PDF + PPTX</sub></td>
      <td align="center" width="25%"><h2>⚡</h2><strong>Cheat sheets</strong><br/><sub>PDF + PNG</sub></td>
      <td align="center" width="25%"><h2>📝</h2><strong>Question papers</strong><br/><sub>Paper + answer key</sub></td>
      <td align="center" width="25%"><h2>🧩</h2><strong>Solutions</strong><br/><sub>Structured explanations</sub></td>
    </tr>
  </table>
</div>

**School workflows**
- Detailed notes with class-appropriate explanations, examples, formulas and exam keywords.
- CBSE/coaching question-paper generation with configurable marks and difficulty, structured sections, internal choices and a separate answer key.
- Institute branding for question papers: name, logo, header and watermark.

**College workflows**
- Zero-to-hero explanations for UG and B.Tech subjects.
- Step-by-step derivations, calculations, comparison tables and programming walkthroughs.
- Optional previous-year paper upload to calibrate the level and style of generated material.
- Assignment question solving with structured answers.

> **Scope clarity:** College PYQs are optional reference material for calibration. Topio does not currently provide a college PYQ database or college test-paper generator.

## ✨ The details that make it Topio

<details open>
<summary><strong>01 · Multi-document intelligence</strong></summary>
<br/>
Upload up to <strong>10 PDFs per request</strong> (25 MB per PDF). Topio extracts page-aware text, combines source context, hashes the input bundle and crops native figures using PyMuPDF.
</details>

<details>
<summary><strong>02 · Source-aware diagrams</strong></summary>
<br/>
Existing figures are cropped from the uploaded PDFs and tracked in a diagram manifest. The generation and export pipeline resolves those assets into the final document instead of treating technical diagrams as decorative AI artwork.
</details>

<details>
<summary><strong>03 · A model router, not a model dependency</strong></summary>
<br/>
A provider abstraction routes supported tasks across OpenAI and Google Gemini. In hybrid mode, School Notes and Cheat Sheets can use <code>gpt-4o-mini</code>; Gemini handles CBSE papers, College Notes and assignment solutions. Supported OpenAI failures can fall back to Gemini.
</details>

<details>
<summary><strong>04 · Academic structure before pretty exports</strong></summary>
<br/>
Model responses are parsed into typed Pydantic document schemas and checked with task-specific validators. A targeted repair attempt is available when the first response fails validation. CBSE paper validation checks the requested total marks.
</details>

<details>
<summary><strong>05 · Three document themes</strong></summary>
<br/>

| Theme | Audience | Design intent |
|:--|:--|:--|
| `classes_6_8` | Classes 6–8 | Larger, approachable, more visual |
| `classes_9_12` | Classes 9–12 | Structured, exam-focused, formula-forward |
| `college` | UG / B.Tech | Minimal technical layouts for equations, tables and code |

PDF, PPTX and PNG are rendered through dedicated export paths.
</details>

<details>
<summary><strong>06 · A living landing experience</strong></summary>
<br/>
The landing page pairs a light editorial study aesthetic with a scroll-responsive canvas, floating visual details, parallax and motion-led feature sections. Motion respects the need to keep the actual study workspace readable.
</details>

## 🧭 Under the hood

Topio is structured as a modular monolith: a Next.js application, a FastAPI service layer and a Supabase/PostgreSQL data layer. AI providers, ingestion, validation, caching and rendering remain separated backend concerns.

```mermaid
flowchart TB
    USER["Student / Teacher"] --> WEB["Next.js 15 · React 19"]
    WEB --> API["FastAPI · /v1"]
    API --> AUTH["Auth · Google OAuth · Role gating"]
    API --> INGEST["Multi-PDF / NCERT / Syllabus / PYQ"]
    INGEST --> EXTRACT["PyMuPDF · Text + Figure Cropping"]
    EXTRACT --> CONTEXT["Source Context · Page Metadata"]
    CONTEXT --> ROUTER["Multi-Model LLM Router"]
    ROUTER --> OPENAI["OpenAI · gpt-4o-mini"]
    ROUTER --> GEMINI["Google Gemini"]
    OPENAI --> VALIDATE["Pydantic · Domain Validators"]
    GEMINI --> VALIDATE
    VALIDATE --> RESOLVE["Diagram Resolver"]
    RESOLVE --> EXPORT["PDF · PPTX · PNG"]
    EXPORT --> STORAGE[("Supabase Storage")]
    API <--> DB[("PostgreSQL")]
    DB --> CACHE["Request-hash Cache"]
    DB --> QUOTA["Daily Usage"]
    WEB --> STORAGE
```

### A generation, end to end

```mermaid
sequenceDiagram
    actor Learner
    participant UI as Next.js
    participant API as FastAPI
    participant PDF as Ingestion
    participant C as Cache + Quota
    participant AI as LLM Router
    participant X as Export Engine

    Learner->>UI: Select mode, language and output
    UI->>API: Submit source context and settings
    API->>PDF: Extract text, hashes and figures
    PDF-->>API: Combined source context
    API->>C: Look up deterministic request hash
    alt Cache hit
        C-->>API: Reuse structured document
    else Cache miss
        API->>C: Consume daily generation credit
        API->>AI: Generate typed academic content
        AI-->>API: Structured response
        API->>API: Validate + repair if required
        API->>C: Persist reusable result
    end
    API->>X: Render requested formats
    X-->>UI: PDF / PPTX / PNG artifact URLs
    UI-->>Learner: Preview and download
```

### AI routing at a glance

| Output pipeline | Provider selection |
|:--|:--|
| School Notes | OpenAI in hybrid mode with a usable key; otherwise Gemini |
| Cheat Sheet | OpenAI in hybrid mode with a usable key; otherwise Gemini |
| CBSE Question Paper | Gemini |
| College Notes | Gemini |
| Assignment Solutions | Gemini |

The Gemini model is environment-configurable (repository default: `gemini-3-flash-preview`). Provider selection and fallback behaviour are implemented in the backend router.

## 🧰 The stack

| Layer | Tools |
|:--|:--|
| Web application | Next.js 15 · React 19 · TypeScript 5.7 |
| Styling & interaction | Tailwind CSS 4 · Lucide |
| Math | KaTeX |
| API | Python 3.11+ · FastAPI · Uvicorn |
| Contracts & validation | Pydantic v2 |
| Document ingestion | PyMuPDF · python-multipart |
| AI | Google Gen AI SDK · OpenAI SDK |
| PDF / PNG | Playwright · Chromium · HTML templates |
| PowerPoint | python-pptx |
| Image processing | Pillow · Matplotlib |
| Auth & persistence | Supabase · PostgreSQL · JWT |
| Deployment | Vercel · Render |

## 🗂️ Repository map

```text
Topio/
├── frontend/
│   ├── public/                       # Logo, study imagery and static assets
│   └── src/
│       ├── app/                      # Next.js App Router
│       ├── components/
│       │   ├── landing/              # Intro + animated study canvas
│       │   ├── auth/                 # Student / teacher auth experience
│       │   └── workspace/            # Studio + upload workflow
│       └── lib/                      # API and frontend utilities
│
├── backend/
│   ├── app/
│   │   ├── api/v1/                   # Auth, ingestion, generation, exports, quota
│   │   ├── core/                     # Settings, auth, hashing, Supabase
│   │   ├── schemas/                  # Typed requests and document contracts
│   │   └── services/
│   │       ├── llm/                  # Providers, router, prompts, validators
│   │       ├── pdf_ingest/           # Extraction, cropping, diagram resolution
│   │       ├── cache_and_quota/      # Cache + daily credit enforcement
│   │       └── renderers/            # PDF, PNG and PPTX
│   ├── tests/
│   └── pyproject.toml
│
├── supabase/
│   └── migrations/                   # Database migrations and policies
├── SCHEMA_CONTRACT.md                # Shared document schema contract
└── README.md
```

## 🚀 Run it locally

### Requirements

- Node.js and npm
- Python 3.11+
- Google Gemini API key
- OpenAI API key for OpenAI-enabled hybrid routing
- Supabase project credentials for persistent auth, database and storage

### 1. Clone

```bash
git clone https://github.com/pra27-06/Topio.git
cd Topio
```

### 2. Backend

```bash
cd backend
cp .env.example .env
python -m pip install -e ".[dev]"
python -m playwright install chromium
uvicorn app.main:app --reload --port 8000
```

Configure the values in `backend/.env`. The main settings include:

```dotenv
ENVIRONMENT=development
FRONTEND_ORIGIN=http://localhost:3000

# Local development only. Keep false in production.
DEV_BYPASS_AUTH=true

LLM_PROVIDER_MODE=hybrid
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4o-mini
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3-flash-preview
GEMINI_MAX_OUTPUT_TOKENS=65536

SUPABASE_URL=
SUPABASE_ANON_KEY=
SUPABASE_SERVICE_ROLE_KEY=
SUPABASE_JWT_SECRET=
GOOGLE_CLIENT_ID=

SERPER_API_KEY=
```

### 3. Frontend

Open another terminal:

```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

Set the frontend's public API and Supabase values in `frontend/.env.local`:

```dotenv
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_SUPABASE_URL=
NEXT_PUBLIC_SUPABASE_ANON_KEY=
NEXT_PUBLIC_GOOGLE_CLIENT_ID=
```

Open **http://localhost:3000**.

### 4. Verify your changes

```bash
# Frontend
cd frontend
npm run typecheck
npm run build

# Backend
cd backend
python -m pytest -v
```

API health checks:

- `GET /health`
- `GET /v1/ping`
- Interactive API docs: `http://localhost:8000/docs`

## 🔌 API surface

The FastAPI v1 router is mounted at `/v1`.

| Method | Endpoint | Responsibility |
|:--|:--|:--|
| `POST` | `/v1/auth/signup` | Email/password signup |
| `POST` | `/v1/auth/login` | Email/password login |
| `POST` | `/v1/auth/google` | Google ID-token verification |
| `POST` | `/v1/pdfs/ingest` | Multi-PDF extraction + diagram cropping |
| `GET` | `/v1/pdfs/ncert/catalog` | NCERT Classes 6–12 catalog |
| `POST` | `/v1/pdfs/ncert/prepare` | Prepare selected NCERT chapters |
| `POST` | `/v1/pdfs/ncert/ingest` | Ingest selected NCERT chapters |
| `POST` | `/v1/pdfs/syllabus-extract` | Syllabus image/PDF extraction |
| `POST` | `/v1/pdfs/pyq-extract` | Optional reference-paper extraction |
| `POST` | `/v1/generate` | Generate and render academic material |
| `GET` | `/v1/exports/{job_id}/pdf` | Download PDF |
| `GET` | `/v1/exports/{job_id}/pptx` | Download PPTX |
| `GET` | `/v1/exports/{job_id}/png` | Download PNG |
| `GET` | `/v1/me/quota` | Current daily quota |

For exact request and response contracts, use the OpenAPI docs from the running backend.

## 💸 Built with cost-awareness

- **Deterministic request hashing** uses source PDF hashes and generation settings to identify repeat work.
- **Cache-first generation** reuses structured output before calling a model.
- **Export reuse** allows cached structured content to be rendered into supported formats without a fresh LLM call.
- **Daily quota** defaults to 3 fresh generations for free accounts when the Supabase-backed quota is configured.
- **Atomic credit consumption** is backed by the `consume_daily_credit` PostgreSQL RPC.

A generation is not the same as an export. Re-downloading or rendering an existing structured result should not require another model generation.

## 🔐 Security checklist

- Keep provider API keys and Supabase service-role credentials on the backend.
- Never commit `.env`, `.env.local`, OAuth secrets or private student documents.
- Set `DEV_BYPASS_AUTH=false` in staging and production.
- Configure Google OAuth allowed origins and callback URLs for each deployed domain.
- Keep user uploads and generated files in private storage buckets; serve downloads through controlled endpoints or short-lived signed URLs.
- Apply and verify Supabase migrations and Row Level Security policies before enabling shared production data.

## 🧪 Engineering quality

The backend test suite includes coverage for schemas and prompts, generation, cache/quota behaviour, authentication and optional PYQ calibration.

When changing a feature, add regression coverage for:
- Request and response contracts.
- Extraction, page references and diagram manifests.
- Cache-key changes and cache-hit behaviour.
- Quota consumption on cache misses.
- Export artifact creation and availability.

## 🛣️ What's next

Topio is actively evolving. Current engineering priorities are reliability, not feature sprawl:

- More resilient extraction for scanned and complex PDFs.
- Stronger source-to-answer traceability.
- More robust question-paper and marking-scheme validation.
- Reliable generation and export behaviour under real-world workloads.
- Better previews and document-library workflows.

Only features verified in the default branch should be described as shipped.

## 🤝 Contributing

Focused issues and pull requests are welcome.

1. Keep prompt definitions and Pydantic schemas aligned.
2. Update `SCHEMA_CONTRACT.md` when shared document contracts change.
3. Add tests for generation, validation and rendering changes.
4. Never commit secrets, private student data or copyrighted textbook PDFs.

## 📜 License

No repository license is currently specified. All rights remain with their respective owners unless and until a license is added.

---

<div align="center">
  <h2>Less prompt engineering. More actual learning.</h2>
  <p><strong>Built for the way India studies. ✦</strong></p>
  <a href="https://topio.vercel.app"><strong>Experience Topio →</strong></a>
  <br/><br/>
  <sub>Designed with intent. Engineered for the exam hall.</sub>
</div>
