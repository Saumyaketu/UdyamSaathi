"""FastAPI entrypoint for UdyamSaathi backend."""

from __future__ import annotations

import csv
import io
import json
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles

from app.config import SUPPORTED_LANGUAGES, settings
from app.db import (
    add_catalog_products,
    add_ledger_entries,
    clear_ledger_and_catalog,
    delete_ledger_entry,
    get_all_ledger_entries,
    get_catalog_products,
    get_ledger_entries,
    init_db,
    save_unit_economics_snapshot,
    update_catalog_product_image,
    update_ledger_entry,
)
from app.schemas import (
    Flow1VoiceResponse,
    Flow2DocResponse,
    Flow3KhataResponse,
    LedgerEntryUpdate,
    LedgerMutationResponse,
    MessageDraftResponse,
)
from app.services.catalog_card_service import generate_catalog_card_png
from app.services.gemini_service import (
    get_schemes_payload,
    run_flow1_voice_onboard,
    run_flow2_doc_extract,
    run_flow3_khata_catalog,
    run_flow3_message_draft,
)
from app.services.knowledge_base import evaluate_eligibility, load_schemes
from app.services.pdf_service import generate_bilingual_form_detailed
from app.services.pii_guard import create_redacted_preview_detailed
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


@app.patch("/api/ledger/{entry_id}", response_model=LedgerMutationResponse)
def edit_ledger_entry(entry_id: int, payload: LedgerEntryUpdate) -> LedgerMutationResponse:
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        entries, summary = get_ledger_entries()
        existing = next((e for e in entries if e.id == entry_id), None)
        if existing is None:
            raise HTTPException(status_code=404, detail="Ledger entry not found.")
        return LedgerMutationResponse(entry=existing, summary=summary)

    updated, summary = update_ledger_entry(entry_id, updates)
    if updated is None:
        raise HTTPException(status_code=404, detail="Ledger entry not found.")
    return LedgerMutationResponse(entry=updated, summary=summary)


@app.delete("/api/ledger/{entry_id}", response_model=LedgerMutationResponse)
def remove_ledger_entry(entry_id: int) -> LedgerMutationResponse:
    deleted, summary = delete_ledger_entry(entry_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Ledger entry not found.")
    return LedgerMutationResponse(deleted_id=entry_id, summary=summary)


@app.get("/api/ledger/export.csv")
def export_ledger_csv() -> StreamingResponse:
    entries = get_all_ledger_entries()
    buffer = io.StringIO()
    # UTF-8 BOM ensures Excel/Sheets opens Indic scripts and ₹ cleanly
    buffer.write("\ufeff")
    writer = csv.writer(buffer)
    writer.writerow(["ID", "Date", "Item Name", "Category", "Quantity", "Unit", "Amount (INR)"])
    for e in entries:
        writer.writerow([
            e.id or "",
            e.entry_date,
            e.item_name,
            e.category,
            e.quantity,
            e.unit,
            f"{e.amount_inr:.2f}",
        ])
    buffer.seek(0)
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="udyamsaathi_khata_ledger.csv"'},
    )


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
    supply_type: str = Form("goods"),
    business_name: Optional[str] = Form(None),
    notes: Optional[str] = Form(None),
    document: Optional[UploadFile] = File(None),
) -> Flow2DocResponse:
    image_bytes: bytes | None = None
    image_mime = "image/jpeg"
    if document is not None:
        image_bytes = await document.read()
        image_mime = document.content_type or "image/jpeg"

    norm_supply = "services" if supply_type.strip().lower() == "services" else "goods"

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
    redaction_boxes = extracted_res.get("redaction_boxes") or None

    redacted_preview_url: str | None = None
    if image_bytes:
        redacted_preview_url, redaction_method, boxes_count = create_redacted_preview_detailed(
            image_bytes, redaction_boxes=redaction_boxes
        )
        extracted = extracted.model_copy(
            update={
                "redaction_method": redaction_method,
                "redaction_boxes_count": boxes_count,
            }
        )

    eligibility = evaluate_eligibility(
        annual_turnover_inr=annual_turnover_inr,
        loan_amount_inr=loan_amount_inr,
        state=state,
        supply_type=norm_supply,
        language_code=language,
        business_activity=extracted.business_activity,
    )

    pdf_url, html_preview_url, pdf_engine_note = generate_bilingual_form_detailed(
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
        pdf_engine_note=pdf_engine_note,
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

    enriched_products = []
    for prod in res["products"]:
        card_url = generate_catalog_card_png(prod, language_code=language)
        enriched_products.append(prod.model_copy(update={"image_url": card_url}))

    saved_entries = add_ledger_entries(res["entries"])
    saved_products = add_catalog_products(enriched_products)
    _, summary = get_ledger_entries()
    audio_url = await synthesize_speech(res["reply_vernacular"], language)

    return Flow3KhataResponse(
        mode=res["mode"],
        fallback_reason=res["fallback_reason"],
        language=language,
        extracted_entries=saved_entries,
        catalog_products=saved_products,
        ledger_summary=summary,
        reply_vernacular=res["reply_vernacular"],
        reply_english=res["reply_english"],
        audio_url=audio_url,
    )


@app.post("/api/catalog/{product_id}/card")
def regenerate_catalog_card(product_id: int, language: str = Form("hi")) -> dict:
    products = get_catalog_products(limit=100)
    target = next((p for p in products if p.id == product_id), None)
    if target is None:
        raise HTTPException(status_code=404, detail="Catalog product not found.")
    card_url = generate_catalog_card_png(target, language_code=language)
    if not card_url:
        raise HTTPException(status_code=500, detail="Could not generate catalog card image.")
    updated = update_catalog_product_image(product_id, card_url)
    return {"product": updated.model_dump() if updated else None, "image_url": card_url}


@app.post("/api/flow3/message-draft", response_model=MessageDraftResponse)
async def flow3_message_draft(
    language: str = Form("hi"),
    draft_type: str = Form("customer_followup"),
    context_text: Optional[str] = Form(None),
    product_title: Optional[str] = Form(None),
    price_inr: Optional[float] = Form(None),
    audio: Optional[UploadFile] = File(None),
) -> MessageDraftResponse:
    audio_bytes: bytes | None = None
    audio_mime = "audio/webm"
    if audio is not None:
        audio_bytes = await audio.read()
        audio_mime = audio.content_type or "audio/webm"

    res = run_flow3_message_draft(
        language_code=language,
        draft_type=draft_type,
        context_text=context_text,
        audio_bytes=audio_bytes if audio_bytes else None,
        audio_mime=audio_mime,
        product_title=product_title,
        price_inr=price_inr,
    )
    audio_url = await synthesize_speech(res["draft_vernacular"], language)
    return MessageDraftResponse(
        mode=res["mode"],
        fallback_reason=res["fallback_reason"],
        language=language,
        draft_type=res["draft_type"],
        draft_vernacular=res["draft_vernacular"],
        draft_english=res["draft_english"],
        audio_url=audio_url,
    )
