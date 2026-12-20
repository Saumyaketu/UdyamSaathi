"""FastAPI entrypoint for UdyamSaathi backend."""

from __future__ import annotations

import json
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import SUPPORTED_LANGUAGES, settings
from app.db import (
    add_catalog_products,
    add_ledger_entries,
    clear_ledger_and_catalog,
    get_catalog_products,
    get_ledger_entries,
    init_db,
    save_unit_economics_snapshot,
)
from app.schemas import (
    Flow1VoiceResponse,
    Flow2DocResponse,
    Flow3KhataResponse,
)
from app.services.gemini_service import (
    get_schemes_payload,
    run_flow1_voice_onboard,
    run_flow2_doc_extract,
    run_flow3_khata_catalog,
)
from app.services.knowledge_base import evaluate_eligibility, load_schemes
from app.services.pdf_service import generate_bilingual_form
from app.services.pii_guard import create_redacted_preview
from app.services.tts_service import synthesize_speech


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings.ensure_directories()
    init_db()
    yield


app = FastAPI(
    title="UdyamSaathi API",
    description="Voice-first, vernacular GenAI co-founder backend for Indian micro-entrepreneurs.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve generated TTS audio notes, bilingual PDFs/HTMLs, and PII-redacted previews
app.mount("/media", StaticFiles(directory=str(settings.STORAGE_DIR)), name="media")


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "live_gemini_enabled": settings.use_live_gemini,
        "gemini_model": settings.GEMINI_MODEL,
        "tts_provider": "edge-tts (free neural voices)",
        "supported_languages": [
            {"code": cfg.code, "name": cfg.name, "native_name": cfg.native_name}
            for cfg in SUPPORTED_LANGUAGES.values()
        ],
    }


@app.get("/api/schemes")
def list_schemes() -> dict:
    return get_schemes_payload()


@app.get("/api/ledger")
def list_ledger() -> dict:
    entries, summary = get_ledger_entries()
    catalog = get_catalog_products()
    return {
        "entries": [e.model_dump() for e in entries],
        "summary": summary.model_dump(),
        "catalog": [c.model_dump() for c in catalog],
    }


@app.delete("/api/ledger")
def reset_ledger() -> dict:
    clear_ledger_and_catalog()
    return {"status": "cleared"}


@app.post("/api/flow1/voice-onboard", response_model=Flow1VoiceResponse)
async def flow1_voice_onboard(
    language: str = Form("hi"),
    text: Optional[str] = Form(None),
    audio: Optional[UploadFile] = File(None),
    history: Optional[str] = Form(None),
    current_context: Optional[str] = Form(None),
) -> Flow1VoiceResponse:
    audio_bytes: bytes | None = None
    audio_mime = "audio/webm"
    if audio is not None:
        audio_bytes = await audio.read()
        audio_mime = audio.content_type or "audio/webm"

    if not (text and text.strip()) and not audio_bytes:
        raise HTTPException(
            status_code=400,
            detail="Please provide a voice recording or a text description of your business idea.",
        )

    parsed_history: list[dict[str, str]] | None = None
    if history:
        try:
            loaded = json.loads(history)
            if isinstance(loaded, list):
                parsed_history = loaded
        except (ValueError, TypeError):
            parsed_history = None

    parsed_context: dict | None = None
    if current_context:
        try:
            loaded_ctx = json.loads(current_context)
            if isinstance(loaded_ctx, dict):
                parsed_context = loaded_ctx
        except (ValueError, TypeError):
            parsed_context = None

    result = run_flow1_voice_onboard(
        language_code=language,
        text=text.strip() if text else None,
        audio_bytes=audio_bytes if audio_bytes else None,
        audio_mime=audio_mime,
        history=parsed_history,
        current_unit_economics=parsed_context,
    )
    unit_econ = result["unit_economics"]

    if unit_econ is not None:
        save_unit_economics_snapshot(
            language=language,
            business_type=unit_econ.business_type,
            city_or_region=unit_econ.city_or_region,
            capital_inr=unit_econ.capital_inr,
            selling_price_inr=unit_econ.selling_price_inr,
            variable_cost_inr=unit_econ.variable_cost_inr,
            break_even_units=unit_econ.break_even_units,
            projected_monthly_profit_inr=unit_econ.projected_monthly_profit_inr,
        )

    audio_url = await synthesize_speech(result["reply_vernacular"], language)
    schemes_meta = load_schemes()["metadata"]["sources"]

    return Flow1VoiceResponse(
        mode=result["mode"],
        fallback_reason=result["fallback_reason"],
        intent=result.get("intent", "idea_analysis"),
        language=language,
        transcript=result["transcript"],
        english_summary=result["english_summary"],
        reply_vernacular=result["reply_vernacular"],
        reply_english=result["reply_english"],
        audio_url=audio_url,
        unit_economics=unit_econ,
        citations=schemes_meta,
    )


@app.post("/api/flow2/doc-to-form", response_model=Flow2DocResponse)
async def flow2_doc_to_form(
    language: str = Form("hi"),
    annual_turnover_inr: float = Form(600000),
    loan_amount_inr: float = Form(50000),
    state: str = Form("Rajasthan"),
    business_name: Optional[str] = Form(None),
    notes: Optional[str] = Form(None),
    document: Optional[UploadFile] = File(None),
) -> Flow2DocResponse:
    image_bytes: bytes | None = None
    image_mime = "image/jpeg"
    if document is not None:
        image_bytes = await document.read()
        image_mime = document.content_type or "image/jpeg"

    # Extract in-memory and mask PII immediately; raw upload is never written to disk
    extracted_res = run_flow2_doc_extract(
        language_code=language,
        image_bytes=image_bytes if image_bytes else None,
        image_mime=image_mime,
        notes=notes,
        business_name=business_name,
        state=state,
    )
    extracted = extracted_res["extracted"]

    redacted_preview_url = (
        create_redacted_preview(image_bytes) if image_bytes else None
    )

    eligibility = evaluate_eligibility(
        annual_turnover_inr=annual_turnover_inr,
        loan_amount_inr=loan_amount_inr,
        state=state,
        supply_type="goods",
    )

    pdf_url, html_preview_url = generate_bilingual_form(
        language_code=language,
        extracted=extracted,
        eligibility=eligibility,
        loan_amount_inr=loan_amount_inr,
        annual_turnover_inr=annual_turnover_inr,
    )

    audio_url = await synthesize_speech(extracted_res["reply_vernacular"], language)

    return Flow2DocResponse(
        mode=extracted_res["mode"],
        fallback_reason=extracted_res["fallback_reason"],
        language=language,
        extracted_fields=extracted,
        eligibility=eligibility,
        redacted_preview_url=redacted_preview_url,
        pdf_url=pdf_url,
        html_preview_url=html_preview_url,
        reply_vernacular=extracted_res["reply_vernacular"],
        reply_english=extracted_res["reply_english"],
        audio_url=audio_url,
    )


@app.post("/api/flow3/khata-catalog", response_model=Flow3KhataResponse)
async def flow3_khata_catalog(
    language: str = Form("hi"),
    notes: Optional[str] = Form(None),
    image: Optional[UploadFile] = File(None),
) -> Flow3KhataResponse:
    image_bytes: bytes | None = None
    image_mime = "image/jpeg"
    if image is not None:
        image_bytes = await image.read()
        image_mime = image.content_type or "image/jpeg"

    res = run_flow3_khata_catalog(
        language_code=language,
        image_bytes=image_bytes if image_bytes else None,
        image_mime=image_mime,
        notes=notes,
    )

    saved_entries = add_ledger_entries(res["entries"])
    add_catalog_products(res["products"])
    _, summary = get_ledger_entries()
    audio_url = await synthesize_speech(res["reply_vernacular"], language)

    return Flow3KhataResponse(
        mode=res["mode"],
        fallback_reason=res["fallback_reason"],
        language=language,
        extracted_entries=saved_entries,
        catalog_products=res["products"],
        ledger_summary=summary,
        reply_vernacular=res["reply_vernacular"],
        reply_english=res["reply_english"],
        audio_url=audio_url,
    )
