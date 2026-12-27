# UdyamSaathi (उद्यमसाथी)

**A Voice-First, Vernacular AI Co-Founder for Micro-Entrepreneurs**  
*GHCI 2027 Hackathon — Problem Statement 1: Founder's Edge (GenAI for Equitable Entrepreneurship)*

UdyamSaathi meets first-time, women, and Tier-2/Tier-3 micro-entrepreneurs inside a familiar WhatsApp-style voice and photo interface—eliminating English, typing, and complex dashboard barriers.

---

## Live Prototype Links

- **Live Web App (Vercel):** https://saumyaketu-udyamsaathi.vercel.app
- **Backend API Health (Render):** https://udyamsathi-api.onrender.com/api/health
- **Interactive API Docs (FastAPI):** https://udyamsathi-api.onrender.com/docs

> **Note:** Both services run on free/starter tiers; if the Render backend has been idle, the first request may take ~30–50s to wake up (the UI automatically retries `/api/health` while waking).

---

## Key Prototype Flows Implemented

1. **Flow 1 — Vernacular Voice Onboarding & Unit Economics (`/api/flow1/voice-onboard`)**
   - Founders record a voice note (or type) in **Hindi, Tamil, Marathi, Bengali, Telugu, English, or Hinglish code-mixing** (up to 60s / 4 MB).
   - Multimodal Gemini understands regional speech/intent calibrated against local Indian micro-business benchmarks (`backend/data/benchmarks.json`), while Python deterministically computes **contribution margin, break-even units/month (rounded up), and projected monthly profit** with interactive What-If sliders.
   - Replies in warm spoken vernacular audio via **free-tier Microsoft Edge Neural TTS (`edge-tts`)** alongside a clean English summary toggle for mentors/judges.

2. **Flow 2 — PII-Masked ID OCR → Bilingual Mudra & Udyam Summary (`/api/flow2/doc-to-form`)**
   - Extracts applicant details from an uploaded synthetic ID/note **in-memory only** (raw ID documents are never saved to disk; ephemeral redacted previews auto-expire).
   - **PII Guard (`backend/app/services/pii_guard.py`)** automatically masks Aadhaar (`XXXX-XXXX-1234`) and PAN (`XXXXX1234F`) numbers and blurs detected bounding boxes (with band-blur fallback).
   - Evaluates eligibility against verified Indian regulations (`backend/data/schemes.json`: April 2025 MSME Udyam tiers, PM Mudra Shishu/Kishore/Tarun/Tarun Plus limits, Goods vs Services CBIC GST thresholds, and FSSAI note) and outputs a **bilingual HTML + PDF pre-fill summary**.

3. **Flow 3 — Handwritten Khata Snap → Digital Ledger & WhatsApp Catalog (`/api/flow3/khata-catalog`)**
   - Digitizes photos of handwritten *khata* (ledger) pages into structured sales, expenses, and inventory rows persisted in **SQLite**—with inline row edit/delete and UTF-8 BOM CSV export (`/api/ledger/export.csv`).
   - Auto-generates forwardable **WhatsApp product catalog cards** (both copyable vernacular text + square 900×900 PNG cards) and polite customer/supplier/udhaar WhatsApp message drafts (`/api/flow3/message-draft`).

---

## Screenshots

### 1. Voice / Hinglish Onboarding & Live What-If Unit Economics
![Flow 1 — Voice Onboarding and Unit Economics](demo-assets/screenshots/flow1_unit_economics.png)

### 2. In-Memory PII Masking, Grounded MSME/Mudra/GST Rules & Bilingual PDF
![Flow 2 — PII Masked ID to Mudra and Udyam Summary](demo-assets/screenshots/flow2_pii_mudra.png)

### 3. Handwritten Khata Digitization, Cashflow Ledger & WhatsApp Catalog PNG
![Flow 3 — Handwritten Khata to Digital Ledger and WhatsApp Catalog](demo-assets/screenshots/flow3_khata_catalog.png)

---

## Architecture (Free-Tier Stack)

```mermaid
flowchart LR
    U["Founder (Mobile Web / WhatsApp-Style UI)<br/>Next.js 15 + Tailwind + MediaRecorder<br/>Hosted on Vercel"] -->|Voice / Image / Form<br/>HTTPS + Strict CORS| API["FastAPI Backend (Python 3.12)<br/>Hosted on Render (Docker)"]
    API -->|Multimodal Audio + Vision + JSON| GM["Google Gemini API (gemini-2.5-flash)<br/>+ 429/503 Flash-Lite & Demo Fallback"]
    API -->|Grounded Rules & Benchmarks| KB["Local RAG JSON<br/>Udyam (Apr 2025) / PMMY / GST"]
    API -->|In-Memory Redaction| PII["PII Guard (Regex + Pillow + OCR Boxes)"]
    API -->|Regional Voice Reply| TTS["edge-tts (hi / ta / mr / bn / te / en)"]
    API -->|Bilingual Form & PNG Cards| DOC["Chromium + Noto Indic Fonts"]
    API -->|Khata & Catalog Persistence| DB["SQLite (udyam_sathi.db)"]
```

---

## Responsible AI, Privacy & Anti-Hallucination Safeguards

- **Zero Raw ID Retention:** Uploaded ID images are read into memory for extraction, masked via regex + Pillow bounding-box/band blurring, and never persisted unmasked. Redacted previews in `storage/redacted/` auto-expire via TTL cleanup (`REDACTED_TTL_SECONDS`).
- **Deterministic Math & Grounded Schemes:** Break-even calculations run in Python (`math.ceil(fixed / margin)`), and MSME/Mudra/GST rules are strictly grounded in `backend/data/schemes.json` with source citations and non-advisory disclaimers.
- **Offline / Quota Resilience:** If `GEMINI_API_KEY` is unset or free-tier quota is exhausted, the backend gracefully switches to a clearly labeled `demo_fallback` mode with a one-click retry option so demos never crash.

---

## Project Structure

```text
UdyamSathi/
├── backend/
│   ├── app/
│   │   ├── main.py                      # FastAPI routes, strict CORS & /media static mount
│   │   ├── config.py                    # Env settings & Indian language configs
│   │   ├── db.py                        # SQLite persistence layer
│   │   ├── schemas.py                   # Pydantic request/response models
│   │   └── services/
│   │       ├── gemini_service.py        # Multimodal Gemini + grounded demo fallback
│   │       ├── guardrails.py            # Upload limits, TTL cleanup & preset cache
│   │       ├── knowledge_base.py        # Verified MSME / Mudra / GST eligibility engine
│   │       ├── pii_guard.py             # Aadhaar/PAN masking & blurred preview
│   │       ├── pdf_service.py             # Bilingual HTML & PDF summary generator
│   │       ├── catalog_card_service.py  # 900x900 WhatsApp product PNG card generator
│   │       └── tts_service.py           # Free regional speech via edge-tts
│   ├── data/
│   │   ├── schemes.json                 # Grounded Indian MSME, Mudra, GST rules
│   │   └── benchmarks.json              # Tier-2/3 micro-enterprise unit benchmarks
│   ├── scripts/
│   │   └── generate_demo_assets.py      # Generates synthetic mock ID & khata samples
│   ├── tests/
│   │   └── test_api.py                  # Automated pytest suite (15 tests)
│   ├── Dockerfile                       # Python 3.12 + Chromium + Noto Indic fonts
│   └── requirements.txt
├── frontend/
│   ├── src/app/page.tsx                 # WhatsApp-style voice/photo chat simulator
│   ├── src/components/WorkspacePanel.tsx# Interactive What-If, PII/PDF & Khata/Catalog workspace
│   ├── src/lib/                         # Typed API client, interfaces & 6-language UI i18n
│   └── .env.example
├── demo-assets/                         # Synthetic mock ID, khata samples & screenshots
├── render.yaml                          # Render Blueprint for backend deployment
├── .env.example
└── README.md
```

---

## Fresh-Clone Local Setup & Verification

### 1. Clone & Configure Environment
```bash
git clone https://github.com/Saumyaketu/UdyamSathi.git
cd UdyamSathi
cp .env.example backend/.env
cp frontend/.env.example frontend/.env.local
```
*(Optional)* Add your free-tier Google AI Studio `GEMINI_API_KEY` inside `backend/.env`. Without a key, UdyamSaathi still runs end-to-end in grounded `demo_fallback` mode.

### 2. Start Backend (FastAPI on port 8000)
```bash
cd backend
python -m venv .venv
```
Activate the virtual environment:
- **Windows PowerShell:** `.\.venv\Scripts\Activate.ps1`
- **macOS / Linux:** `source .venv/bin/activate`

Install dependencies and launch:
```bash
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 3. Start Frontend (Next.js on port 3000)
In a second terminal:
```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:3000** in your browser.

### 4. Generate Synthetic Demo Assets & Run Automated Tests
```bash
cd backend
python scripts/generate_demo_assets.py
pytest -v
```

---

## Production Deployment Guide (Render + Vercel Free Tier)

### 1. Deploy Backend → Render
- Connect this repository on Render using the included [`render.yaml`](render.yaml) Blueprint (uses [`backend/Dockerfile`](backend/Dockerfile) with Chromium + Noto Indic fonts and `/api/health` healthcheck).
- Set environment variables in the Render dashboard:
  - `GEMINI_API_KEY`: `<your Google AI Studio key>`
  - `DEMO_MODE`: `auto`
  - `CORS_ORIGINS`: `https://saumyaketu-udyamsaathi.vercel.app` *(no trailing slash; locked strictly to your Vercel frontend)*

### 2. Deploy Frontend → Vercel
- Import the repository in Vercel with **Root Directory** set to `frontend`.
- Set environment variable:
  - `NEXT_PUBLIC_API_URL`: `https://udyamsathi-api.onrender.com` *(no trailing slash)*
- Deploy, then verify `CORS_ORIGINS` on Render matches the final Vercel URL (`https://saumyaketu-udyamsaathi.vercel.app`) and test in an **incognito browser window**.
