<!--
  TOPIO — README
  Keep this file aligned with the implementation on the default branch.
-->

<div align="center">

  <img src="frontend/public/topio-logo.png" alt="Topio logo" width="112" />

  <h1>TOPIO</h1>
  <h3>Turn study material into exam-ready understanding.</h3>

  <p>
    An AI-powered academic intelligence workspace for CBSE students,
    college learners, and teachers — built around the PDFs and syllabus they already have.
  </p>

  <p>
    <a href="https://topio.vercel.app"><strong>Live App ↗</strong></a>
    &nbsp;·&nbsp;
    <a href="#-what-topio-does">Features</a>
    &nbsp;·&nbsp;
    <a href="#-architecture">Architecture</a>
    &nbsp;·&nbsp;
    <a href="#-local-development">Run locally</a>
  </p>

  <p>
    <img src="https://img.shields.io/badge/status-active%20development-7c3aed?style=for-the-badge" alt="Active development" />
    <img src="https://img.shields.io/badge/frontend-Next.js%2015-111827?style=for-the-badge&logo=nextdotjs" alt="Next.js 15" />
    <img src="https://img.shields.io/badge/backend-FastAPI-009688?style=for-the-badge&logo=fastapi" alt="FastAPI" />
    <img src="https://img.shields.io/badge/AI-Gemini%20%2B%20OpenAI-4285F4?style=for-the-badge" alt="Gemini and OpenAI" />
    <img src="https://img.shields.io/badge/database-PostgreSQL-4169E1?style=for-the-badge&logo=postgresql" alt="PostgreSQL" />
  </p>

  <p>
    <img src="https://img.shields.io/badge/TypeScript-5.7-3178C6?style=flat-square&logo=typescript&logoColor=white" alt="TypeScript" />
    <img src="https://img.shields.io/badge/React-19-149ECA?style=flat-square&logo=react&logoColor=white" alt="React" />
    <img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python" />
    <img src="https://img.shields.io/badge/Supabase-Storage%20%26%20DB-3FCF8E?style=flat-square&logo=supabase&logoColor=white" alt="Supabase" />
    <img src="https://img.shields.io/badge/Exports-PDF%20%7C%20PPTX%20%7C%20PNG-EC4899?style=flat-square" alt="PDF PPTX PNG" />
  </p>

</div>

---

## ✦ The idea

Students shouldn't need to become prompt engineers to study effectively.

Topio takes chapter PDFs, NCERT material, syllabus documents, and optional exam references and turns them into structured learning resources. Users choose their academic track and output; purpose-built generation pipelines handle the extraction, prompting, validation, diagrams, and export.

**Upload the material. Choose the outcome. Study.**

Topio is designed for the realities of Indian classrooms and university exams: CBSE-style question patterns, B.Tech derivations, programming walkthroughs, Hinglish explanations, teacher-ready papers, and documents that are meant to be printed or presented.

## ✨ What Topio does

<table>
  <tr>
    <td width="50%">
      <h3>📘 School · CBSE Classes 6–12</h3>
      <ul>
        <li>Detailed, beginner-friendly notes in Formal English or Hinglish.</li>
        <li>Chapter-wise explanations, key terms, worked examples, formulas, and practice questions.</li>
        <li>CBSE/coaching-style question papers with configurable marks and difficulty.</li>
        <li>Structured sections, Assertion–Reason, case studies, internal choices, and marking schemes.</li>
        <li>Teacher branding for test papers: institute name, logo, headers, and watermark.</li>
      </ul>
    </td>
    <td width="50%">
      <h3>🎓 College · UG / B.Tech</h3>
      <ul>
        <li>In-depth, zero-to-hero conceptual notes.</li>
        <li>Step-by-step derivations, solved numericals, comparison tables, and code walkthroughs.</li>
        <li>Basic → Medium → Hard practice and university-style questions.</li>
        <li>Optional PYQ upload to calibrate the academic depth and exam style.</li>
        <li>Assignment PDF/question solving with structured, point-wise solutions.</li>
      </ul>
    </td>
  </tr>
  <tr>
    <td>
      <h3>🧾 Revision formats</h3>
      <ul>
        <li>Vertical revision cheat sheets.</li>
        <li>Formula cards, definitions, high-yield points, and quick comparisons.</li>
        <li>PDF and phone-friendly PNG exports.</li>
      </ul>
    </td>
    <td>
      <h3>🖥️ Teaching & presentation</h3>
      <ul>
        <li>Editable PowerPoint decks for notes.</li>
        <li>Readable mathematical notation through KaTeX.</li>
        <li>Source figures and resolved diagrams embedded into generated material.</li>
      </ul>
    </td>
  </tr>
</table>

### Output matrix

| Output | School | College |
|---|:---:|:---:|
| Detailed notes | ✓ | ✓ |
| Editable PPTX | ✓ | ✓ |
| Revision cheat sheet (PDF + PNG) | ✓ | ✓ |
| Board / coaching question paper | ✓ | — |
| Separate marking scheme / answer key | ✓ | — |
| Assignment solutions | — | ✓ |
| Optional PYQ calibration | — | ✓ |

> **Scope note:** College PYQ upload is an optional reference for calibration; it is not a college PYQ database or a college test-paper generator.

## 🧠 Built for learning, not just summarising

Topio's generation pipelines are designed to produce useful academic material rather than a short paraphrase of the source.

- **Zero-to-hero teaching:** introduce prerequisites and explain unfamiliar terms before using them.
- **Exam-aware structure:** include definitions, keywords, worked answers, derivations, and question practice where relevant.
- **Programming depth:** explain prerequisites, provide complete working examples, walk through code, and show dry runs where the topic requires them.
- **Math-aware content:** preserve equations and render LaTeX through KaTeX-compatible document templates.
- **Language control:** Formal English or Roman-script Hinglish, depending on the selected workflow.
- **Structured output:** model responses are parsed into typed document schemas before rendering.

## 🪄 Document intelligence

### Multi-PDF ingestion

The ingestion API accepts up to **10 PDFs per request**, with a **25 MB per-file limit**. Topio extracts page-aware text, calculates input hashes, and builds a combined source context.

Syllabus images/PDFs and optional college PYQ references have separate ingestion flows and limits.

### Diagram handling

Topio uses PyMuPDF to inspect uploaded PDFs and crop native figures/diagram regions. A diagram manifest tracks source metadata such as file/page references and asset paths. The generation pipeline can reference extracted assets; a web-image fallback is also available for diagram references that do not map to an uploaded figure.

The goal is to preserve useful source visuals instead of asking an LLM to fabricate technical diagrams.

### Class-adaptive document themes

| Theme band | Intended audience | Visual direction |
|---|---|---|
| `classes_6_8` | Classes 6–8 | Larger, approachable, more visual |
| `classes_9_12` | Classes 9–12 | Structured, exam-focused, formula-forward |
| `college` | UG / B.Tech | Minimal technical layouts for equations, tables, derivations, and code |

PDF and PPTX rendering are handled separately so the output format can use the right layout rules.

## 🏗️ Architecture

Topio is a **modular monolith**: one Next.js frontend, one FastAPI backend, and a PostgreSQL/Supabase data layer. AI providers, document ingestion, validation, and rendering are separated into backend services.

```mermaid
flowchart TB
    U[Student / Teacher] --> FE[Next.js App Router]
    FE --> API[FastAPI v1]
    API --> AUTH[Authentication & Role Gating]
    API --> INGEST[PDF / Syllabus / PYQ Ingestion]
    INGEST --> EXTRACT[PyMuPDF Extraction]
    EXTRACT --> CONTEXT[Page-aware Source Context]
    CONTEXT --> ROUTER[LLM Router]
    ROUTER --> OA[OpenAI gpt-4o-mini]
    ROUTER --> GE[Google Gemini]
    OA --> VALIDATE[Pydantic + Domain Validation]
    GE --> VALIDATE
    VALIDATE --> DIAGRAMS[Diagram Resolver]
    DIAGRAMS --> RENDER[PDF / PPTX / PNG Renderers]
    RENDER --> STORE[(Supabase Storage)]
    API <--> DB[(PostgreSQL)]
    DB --> CACHE[Request-hash Cache]
    DB --> QUOTA[Daily Usage Quota]
    FE --> STORE
```

### Generation lifecycle

```mermaid
sequenceDiagram
    actor User
    participant Web as Next.js
    participant API as FastAPI
    participant Ingest as PDF Ingestion
    participant Cache as Cache / Quota
    participant LLM as Model Router
    participant Render as Export Engine

    User->>Web: Select mode, settings and source files
    Web->>API: Submit source + generation request
    API->>Ingest: Extract text, hashes and diagrams
    Ingest-->>API: Structured source context
    API->>Cache: Check request hash
    alt Cache hit
        Cache-->>API: Reuse structured output
    else Cache miss
        API->>Cache: Consume daily credit
        API->>LLM: Generate typed academic document
        LLM-->>API: Structured model response
        API->>API: Validate schema and academic constraints
        API->>Cache: Store reusable output
    end
    API->>Render: Render requested artifacts
    Render-->>Web: PDF / PPTX / PNG URLs
    Web-->>User: Preview and download
```

### AI routing

The backend uses a provider abstraction rather than coupling document generation to a single model vendor.

| Pipeline | Routing behaviour |
|---|---|
| School notes | OpenAI when a usable key is configured in hybrid mode; otherwise Gemini |
| Cheat sheet | OpenAI when a usable key is configured in hybrid mode; otherwise Gemini |
| College notes | Gemini |
| CBSE question paper | Gemini |
| College assignment solutions | Gemini |

Current code defaults include `gpt-4o-mini` and `gemini-3-flash-preview`. Actual model selection depends on environment configuration and the configured provider mode.

### Validation before rendering

Generated documents are validated against Pydantic schemas and output-specific checks. The router supports a targeted repair attempt when the initial response fails validation. CBSE paper validation checks the generated paper against the requested total marks.

The renderers consume typed document objects — they do not ask the model to write arbitrary PDF or PowerPoint files.

## ⚙️ Technology stack

| Layer | Technologies |
|---|---|
| Frontend | Next.js 15, React 19, TypeScript |
| Styling & UI | Tailwind CSS 4, custom component system, Lucide |
| Math rendering | KaTeX |
| Backend API | Python 3.11+, FastAPI, Uvicorn |
| Validation | Pydantic v2 |
| PDF ingestion | PyMuPDF, python-multipart |
| AI providers | Google Gen AI SDK, OpenAI SDK |
| PDF / PNG export | Playwright, Chromium, HTML templates, KaTeX |
| PowerPoint export | python-pptx |
| Image processing | Pillow, Matplotlib |
| Auth & data | Supabase, PostgreSQL, JWT |
| Deployment | Vercel (frontend), Render (backend) |

## 📁 Repository map

```text
Topio/
├── frontend/
│   ├── public/                  # Brand assets and study-scene images
│   └── src/
│       ├── app/                 # App Router pages and layouts
│       ├── components/
│       │   ├── landing/         # Intro, animated study canvas, landing sections
│       │   ├── auth/            # Student / teacher authentication UI
│       │   └── workspace/       # Studio, uploads and generation controls
│       └── lib/                 # API client, schemas and frontend utilities
│
├── backend/
│   ├── app/
│   │   ├── api/v1/              # Auth, ingestion, generation, exports, quota
│   │   ├── core/                # Settings, auth, hashing, Supabase client
│   │   ├── schemas/              # Typed request and document contracts
│   │   └── services/
│   │       ├── llm/             # Provider clients, router, prompts, validators
│   │       ├── pdf_ingest/      # Extraction, diagram cropping and resolution
│   │       ├── cache_and_quota/ # Request cache and daily credits
│   │       └── renderers/       # PDF, PNG and PPTX export
│   ├── tests/
│   └── pyproject.toml
│
├── supabase/
│   └── migrations/              # Core schema, policies and database functions
│
├── SCHEMA_CONTRACT.md           # Cross-layer JSON contract
└── README.md
```

## 🚀 Local development

### Prerequisites

- Node.js compatible with the Next.js 15 toolchain
- Python **3.11+**
- npm
- A Google Gemini API key
- An OpenAI API key if you want OpenAI routing for supported pipelines
- Supabase project credentials for persistent auth/data/storage features

### 1. Clone the repository

```bash
git clone https://github.com/pra27-06/Topio.git
cd Topio
```

### 2. Configure the backend

```bash
cd backend
cp .env.example .env
```

Configure the values in `backend/.env`:

```dotenv
# Runtime
ENVIRONMENT=development
FRONTEND_ORIGIN=http://localhost:3000

# Local development only — never enable in production
DEV_BYPASS_AUTH=true

# AI provider routing
LLM_PROVIDER_MODE=hybrid
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4o-mini
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3-flash-preview
GEMINI_MAX_OUTPUT_TOKENS=65536

# Supabase — required for persistent shared data and storage
SUPABASE_URL=
SUPABASE_ANON_KEY=
SUPABASE_SERVICE_ROLE_KEY=
SUPABASE_JWT_SECRET=

# Optional diagram image search provider
SERPER_API_KEY=
```

Install the backend and development dependencies:

```bash
python -m pip install -e ".[dev]"
python -m playwright install chromium
```

Start the API:

```bash
uvicorn app.main:app --reload --port 8000
```

The backend health endpoints are:

- `http://localhost:8000/health`
- `http://localhost:8000/docs` — interactive OpenAPI docs

### 3. Configure the frontend

Open a second terminal:

```bash
cd frontend
cp .env.example .env.local
```

Set `frontend/.env.local`:

```dotenv
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_SUPABASE_URL=
NEXT_PUBLIC_SUPABASE_ANON_KEY=
NEXT_PUBLIC_GOOGLE_CLIENT_ID=
```

Install and run:

```bash
npm install
npm run dev
```

Open **http://localhost:3000**.

### 4. Useful checks

Frontend:

```bash
cd frontend
npm run typecheck
npm run build
```

Backend:

```bash
cd backend
python -m pytest -v
```

## 🔌 API surface

The FastAPI application mounts its v1 router under `/v1`.

| Route | Purpose |
|---|---|
| `GET /health` | Backend health check |
| `GET /v1/ping` | API v1 readiness |
| `POST /v1/auth/signup` | Email/password account creation |
| `POST /v1/auth/login` | Email/password login |
| `POST /v1/auth/google` | Google ID-token verification |
| `POST /v1/pdfs/ingest` | Multi-PDF extraction and diagram cropping |
| `POST /v1/pdfs/syllabus-extract` | Syllabus image/PDF extraction |
| `POST /v1/pdfs/pyq-extract` | Optional previous-paper extraction |
| `POST /v1/generate` | Generate a typed academic document |
| `GET /v1/exports/{job_id}/pdf` | PDF export |
| `GET /v1/exports/{job_id}/pptx` | PPTX export when supported |
| `GET /v1/exports/{job_id}/png` | PNG export when supported |

See the live OpenAPI docs on your running backend for the current request and response contracts.

## 💸 Caching & usage economics

Topio is designed to avoid paying for the same generation repeatedly.

- A deterministic request hash is computed from source PDF hashes and generation settings.
- A cache hit reuses the structured document instead of invoking the LLM again.
- Re-rendering or applying institute branding can happen from cached structured output.
- Daily free usage is enforced through a PostgreSQL RPC when the Supabase-backed quota service is configured.
- The current default free allowance is **3 fresh generations per day**.

A generation and an export are different operations: the same structured result can produce multiple supported artifacts without requiring a fresh model response.

## 🔐 Security notes

- Keep API keys and service-role credentials on the backend only.
- Never commit `.env`, `.env.local`, OAuth secrets, or Supabase service-role keys.
- Set `DEV_BYPASS_AUTH=false` in staging and production.
- Configure Google OAuth redirect origins and callback URLs for the deployed domains.
- Keep uploaded documents and generated artifacts in private storage buckets; expose downloads through controlled endpoints or short-lived signed URLs.
- Apply and verify the Supabase migrations and Row Level Security policies before enabling shared production data.

## 🧪 Testing philosophy

The backend test suite covers core contracts such as schemas/prompts, generation, caching/quota, authentication, and optional PYQ calibration. Run the complete suite locally before deploying changes.

For a feature change, add or update tests for:
1. Request and response schema validation.
2. Source extraction and page/diagram references.
3. Cache-key behaviour.
4. Quota behaviour on cache hits and misses.
5. Export generation and artifact availability.

## 🗺️ Product direction

Topio is under active development. The current focus is improving reliability across the complete academic workflow:

- More robust extraction for scanned and complex PDFs.
- Better source-to-answer traceability.
- Stronger validation for question-paper structure and marking schemes.
- More resilient generation and export jobs.
- Better document previews and library workflows.

Features should be described as shipped only after they are present in the default branch and verified end-to-end.

## 🤝 Contributing

Issues and focused pull requests are welcome.

Before opening a PR:
- Keep prompts and Pydantic schemas in sync.
- Update `SCHEMA_CONTRACT.md` when document contracts change.
- Add regression tests for generation and rendering behaviour.
- Never include secrets, private student documents, or copyrighted textbook PDFs in commits.

## 📄 License

No license is currently specified in this repository. All rights remain with the respective copyright holders unless a license is added.

---

<div align="center">

  <h3>Less prompt engineering. More actual learning.</h3>
  <p><strong>Built for the way India studies.</strong></p>
  <a href="https://topio.vercel.app">Explore Topio ↗</a>
  <br/><br/>
  <sub>Made with intent, iteration, and a lot of PDFs.</sub>

</div>
