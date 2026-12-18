# UdyamSaathi (उद्यमसाथी)

**A Voice-First, Vernacular AI Co-Founder for Micro-Entrepreneurs**  
*GHCI 2027 Hackathon — Problem Statement 1: Founder's Edge (GenAI for Equitable Entrepreneurship)*

UdyamSaathi meets first-time, women, and Tier-2/Tier-3 micro-entrepreneurs inside a familiar WhatsApp-style voice and photo interface—eliminating English, typing, and complex dashboard barriers.

---

## Key Prototype Flows Implemented

1. **Flow 1 — Vernacular Voice Onboarding & Unit Economics (`/api/flow1/voice-onboard`)**
   - Founders record a voice note (or type) in **Hindi, Tamil, Marathi, Bengali, Telugu, or English**.
   - Multimodal Gemini understands regional speech/intent calibrated against local Indian micro-business benchmarks (`backend/data/benchmarks.json`), while Python deterministically computes **contribution margin, break-even units/month, and projected monthly profit**.
   - Replies in warm spoken vernacular audio via **free-tier Microsoft Edge Neural TTS (`edge-tts`)** alongside a clean English summary toggle for mentors/judges.

2. **Flow 2 — PII-Masked ID OCR → Bilingual Mudra & Udyam Summary (`/api/flow2/doc-to-form`)**
   - Extracts applicant details from an uploaded synthetic ID/note **in-memory only** (raw ID documents are never saved to disk).
   - **PII Guard (`backend/app/services/pii_guard.py`)** automatically masks Aadhaar (`XXXX-XXXX-1234`) and PAN (`XXXXX1234F`) numbers and generates a blurred preview banner.
   - Evaluates eligibility against verified Indian regulations (`backend/data/schemes.json`: April 2025 MSME Udyam tiers, PM Mudra Shishu/Kishore/Tarun/Tarun Plus limits, and CBIC GST thresholds) and outputs a **bilingual HTML + PDF pre-fill summary**.

3. **Flow 3 — Handwritten Khata Snap → Digital Ledger & WhatsApp Catalog (`/api/flow3/khata-catalog`)**
   - Digitizes photos of handwritten *khata* (ledger) pages into structured sales, expenses, and inventory rows persisted in **SQLite**.
   - Auto-generates forwardable **WhatsApp product catalog cards** in the founder's native language with one-click copy.

---

## Architecture (Free-Tier Option A Stack)

```mermaid
flowchart LR
    U["Founder (Mobile Web / WhatsApp-Style UI)<br/>Next.js + Tailwind + MediaRecorder"] -->|Voice / Image / Form| API["FastAPI Backend (Python)"]
    API -->|Multimodal Audio + Vision + JSON| GM["Google Gemini API (Free Tier)<br/>+ Grounded Demo Fallback"]
    API -->|Grounded Rules & Benchmarks| KB["Local RAG JSON<br/>Udyam / PMMY / GST"]
    API -->|PII Redaction| PII["PII Guard (In-Memory + Pillow)"]
    API -->|Free Neural Voice Reply| TTS["edge-tts (hi/ta/mr/bn/te/en)"]
    API -->|Bilingual Form| PDF["HTML + Headless PDF (Noto Sans)"]
    API -->|Khata & Catalog Persistence| DB["SQLite (udyam_sathi.db)"]
```

---

## Responsible AI, Privacy & Anti-Hallucination Safeguards

- **Zero Raw ID Retention:** Uploaded ID images are read into memory for extraction, masked via regex + Pillow band blurring, and never persisted unmasked.
- **Deterministic Math & Grounded Schemes:** Break-even calculations run in Python (not LLM guesswork), and MSME/Mudra/GST rules are strictly grounded in `backend/data/schemes.json` with source citations.
- **Offline / Quota Resilience:** If `GEMINI_API_KEY` is unset or free-tier quota is exhausted, the backend gracefully switches to a clearly labeled `demo_fallback` mode so demos never crash.

---

## Project Structure

```text
UdyamSathi/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI routes & static media mount
│   │   ├── config.py                # Env settings & Indian language configs
│   │   ├── db.py                    # SQLite persistence layer
│   │   ├── schemas.py               # Pydantic request/response models
│   │   └── services/
│   │       ├── gemini_service.py    # Multimodal Gemini + grounded demo fallback
│   │       ├── knowledge_base.py    # Verified MSME / Mudra / GST eligibility engine
│   │       ├── pii_guard.py         # Aadhaar/PAN masking & blurred preview
│   │       ├── pdf_service.py       # Bilingual HTML & PDF summary generator
│   │       └── tts_service.py       # Free regional speech via edge-tts
│   ├── data/
│   │   ├── schemes.json             # Grounded Indian MSME, Mudra, GST rules
│   │   └── benchmarks.json          # Tier-2/3 micro-enterprise unit benchmarks
│   ├── scripts/
│   │   └── generate_demo_assets.py  # Generates synthetic mock ID & khata samples
│   ├── tests/
│   │   └── test_api.py              # Automated pytest suite
│   └── requirements.txt
├── frontend/
│   ├── src/app/page.tsx             # WhatsApp-style voice/photo chat simulator
│   ├── src/components/WorkspacePanel.tsx
│   └── src/lib/                     # Typed API client & interfaces
├── demo-assets/                     # Synthetic mock ID & khata images for testing
├── .env.example
└── README.md
```

---

## Local Setup & Run Instructions

### 1. Environment Configuration
Copy `.env.example` to `backend/.env` and optionally add your free-tier Google AI Studio `GEMINI_API_KEY` (without a key, the app still runs cleanly in grounded `demo_fallback` mode):
```bash
cp .env.example backend/.env
```

### 2. Start Backend (FastAPI on port 8000)
```powershell
cd backend
# Activate your Python 3.12+ virtual environment
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 3. Start Frontend (Next.js on port 3000)
```powershell
cd frontend
npm install
npm run dev
```

Open **http://localhost:3000** in your browser.

### 4. Generate Synthetic Demo Assets & Run Tests
```powershell
cd backend
python scripts/generate_demo_assets.py
pytest -v
```
