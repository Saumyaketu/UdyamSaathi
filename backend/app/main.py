"""FastAPI entrypoint for UdyamSaathi backend."""

from __future__ import annotations

import csv
import io
import json
from contextlib import asynccontextmanager
from pathlib import Path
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
from app.services.guardrails import (
    cleanup_ephemeral_redacted_files,
    preset_cache,
    validate_audio_upload,
    validate_image_upload,
    validate_text_length,
)
from app.services.knowledge_base import evaluate_eligibility, load_schemes
from app.services.pdf_service import generate_bilingual_form_detailed
from app.services.pii_guard import create_redacted_preview_detailed
from app.services.tts_service import synthesize_speech


def _media_url_exists(url: str | None) -> bool:
    if not url:
        return True
    if not url.startswith("/media/"):
        return True
    rel = url[len("/media/"):]
    return (settings.STORAGE_DIR / rel).exists()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings.ensure_directories()
    cleanup_ephemeral_redacted_files(settings.REDACTED_DIR)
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
    allow_origins=settings.CORS_ORIGINS,
    allow_origin_regex=settings.CORS_ALLOW_ORIGIN_REGEX or None,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve generated TTS audio notes, bilingual PDFs/HTMLs, and PII-redacted previews
app.mount("/media", StaticFiles(directory=str(settings.STORAGE_DIR)), name="media")


@app.get("/")
def root() -> dict:
    return {
        "service": "UdyamSaathi API",
        "status": "ok",
        "health": "/api/health",
    }


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "live_gemini_enabled": settings.use_live_gemini,
        "gemini_model": settings.GEMINI_MODEL,
        "tts_provider": "edge-tts (free neural voices)",
        "limits": {
            "max_image_upload_mb": settings.MAX_IMAGE_UPLOAD_MB,
            "max_audio_upload_mb": settings.MAX_AUDIO_UPLOAD_MB,
            "max_audio_duration_seconds": settings.MAX_AUDIO_DURATION_SECONDS,
            "max_text_input_chars": settings.MAX_TEXT_INPUT_CHARS,
        },
        "supported_languages": [
            {"code": cfg.code, "name": cfg.name, "native_name": cfg.native_name}
            for cfg in SUPPORTED_LANGUAGES.values()
        ],
    }


@app.delete("/api/privacy/redacted")
def purge_redacted_previews() -> dict:
    removed = 0
    if settings.REDACTED_DIR.exists():
        for entry in settings.REDACTED_DIR.iterdir():
            if entry.is_file() and not entry.name.startswith("."):
                entry.unlink(missing_ok=True)
                removed += 1
    return {"status": "purged", "removed_files": removed}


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
    audio_duration_sec: Optional[float] = Form(None),
    history: Optional[str] = Form(None),
    current_context: Optional[str] = Form(None),
) -> Flow1VoiceResponse:
    cleaned_text = validate_text_length(text, field_name="business idea text")
    audio_bytes: bytes | None = None
    audio_mime = "audio/webm"
    if audio is not None:
        raw_audio = await audio.read()
        if raw_audio:
            audio_bytes, audio_mime = validate_audio_upload(
                raw_audio,
                content_type=audio.content_type,
                duration_sec=audio_duration_sec,
            )
        elif not cleaned_text:
            raise HTTPException(
                status_code=400,
                detail="Uploaded voice recording is empty. Please record again or type your idea.",
            )

    if not cleaned_text and not audio_bytes:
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

    is_cacheable = bool(cleaned_text and not audio_bytes and not parsed_history and not parsed_context)
    cache_key = (
        preset_cache.build_key(
            "flow1",
            {"language": language.strip().lower(), "text": cleaned_text},
        )
        if is_cacheable
        else None
    )
    if cache_key:
        cached_payload = preset_cache.get(cache_key)
        if cached_payload and _media_url_exists(cached_payload.get("audio_url")):
            cached_payload["cached"] = True
            return Flow1VoiceResponse(**cached_payload)

    result = run_flow1_voice_onboard(
        language_code=language,
        text=cleaned_text,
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

    response = Flow1VoiceResponse(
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
        cached=False,
    )
    should_cache = is_cacheable and (
        response.mode == "gemini_live" or not settings.use_live_gemini
    )
    if cache_key and should_cache:
        preset_cache.set(cache_key, response.model_dump())
    return response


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
    cleaned_notes = validate_text_length(notes, field_name="notes")
    cleaned_biz = validate_text_length(business_name, field_name="business name")
    image_bytes: bytes | None = None
    image_mime = "image/jpeg"
    if document is not None:
        raw_doc = await document.read()
        if raw_doc:
            image_bytes, image_mime = validate_image_upload(raw_doc, document.content_type)
        elif document.filename:
            raise HTTPException(status_code=400, detail="Uploaded document image is empty.")

    norm_supply = "services" if supply_type.strip().lower() == "services" else "goods"
    is_cacheable = not image_bytes
    cache_key = (
        preset_cache.build_key(
            "flow2",
            {
                "language": language.strip().lower(),
                "annual_turnover_inr": annual_turnover_inr,
                "loan_amount_inr": loan_amount_inr,
                "state": state.strip().lower(),
                "supply_type": norm_supply,
                "business_name": cleaned_biz or "",
                "notes": cleaned_notes or "",
            },
        )
        if is_cacheable
        else None
    )
    if cache_key:
        cached_payload = preset_cache.get(cache_key)
        if (
            cached_payload
            and _media_url_exists(cached_payload.get("audio_url"))
            and _media_url_exists(cached_payload.get("html_preview_url"))
            and _media_url_exists(cached_payload.get("pdf_url"))
        ):
            cached_payload["cached"] = True
            return Flow2DocResponse(**cached_payload)

    # Extract in-memory and mask PII immediately; raw upload is never written to disk
    extracted_res = run_flow2_doc_extract(
        language_code=language,
        image_bytes=image_bytes if image_bytes else None,
        image_mime=image_mime,
        notes=cleaned_notes,
        business_name=cleaned_biz,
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

    response = Flow2DocResponse(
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
        cached=False,
    )
    if cache_key and (response.mode == "gemini_live" or not settings.use_live_gemini or not image_bytes):
        preset_cache.set(cache_key, response.model_dump())
    return response


@app.post("/api/flow3/khata-catalog", response_model=Flow3KhataResponse)
async def flow3_khata_catalog(
    language: str = Form("hi"),
    notes: Optional[str] = Form(None),
    image: Optional[UploadFile] = File(None),
) -> Flow3KhataResponse:
    cleaned_notes = validate_text_length(notes, field_name="khata notes")
    image_bytes: bytes | None = None
    image_mime = "image/jpeg"
    if image is not None:
        raw_img = await image.read()
        if raw_img:
            image_bytes, image_mime = validate_image_upload(raw_img, image.content_type)
        elif image.filename:
            raise HTTPException(status_code=400, detail="Uploaded khata image is empty.")

    is_cacheable = not image_bytes
    cache_key = (
        preset_cache.build_key(
            "flow3",
            {"language": language.strip().lower(), "notes": cleaned_notes or ""},
        )
        if is_cacheable
        else None
    )
    cached_bundle = preset_cache.get(cache_key) if cache_key else None

    if cached_bundle and _media_url_exists(cached_bundle.get("audio_url")):
        from app.schemas import CatalogProductOut, LedgerEntryOut

        entries_to_save = [LedgerEntryOut(**e) for e in cached_bundle["entries"]]
        products_to_save = []
        for p in cached_bundle["products"]:
            prod = CatalogProductOut(**p)
            if not _media_url_exists(prod.image_url):
                prod = prod.model_copy(
                    update={"image_url": generate_catalog_card_png(prod, language_code=language)}
                )
            products_to_save.append(prod)

        saved_entries = add_ledger_entries(entries_to_save)
        saved_products = add_catalog_products(products_to_save)
        _, summary = get_ledger_entries()
        return Flow3KhataResponse(
            mode=cached_bundle["mode"],
            fallback_reason=cached_bundle["fallback_reason"],
            language=language,
            extracted_entries=saved_entries,
            catalog_products=saved_products,
            ledger_summary=summary,
            reply_vernacular=cached_bundle["reply_vernacular"],
            reply_english=cached_bundle["reply_english"],
            audio_url=cached_bundle["audio_url"],
            cached=True,
        )

    res = run_flow3_khata_catalog(
        language_code=language,
        image_bytes=image_bytes if image_bytes else None,
        image_mime=image_mime,
        notes=cleaned_notes,
    )

    enriched_products = []
    for prod in res["products"]:
        card_url = generate_catalog_card_png(prod, language_code=language)
        enriched_products.append(prod.model_copy(update={"image_url": card_url}))

    saved_entries = add_ledger_entries(res["entries"])
    saved_products = add_catalog_products(enriched_products)
    _, summary = get_ledger_entries()
    audio_url = await synthesize_speech(res["reply_vernacular"], language)

    if cache_key and (res["mode"] == "gemini_live" or not settings.use_live_gemini):
        preset_cache.set(
            cache_key,
            {
                "mode": res["mode"],
                "fallback_reason": res["fallback_reason"],
                "entries": [e.model_dump(exclude={"id", "created_at"}) for e in res["entries"]],
                "products": [p.model_dump(exclude={"id"}) for p in enriched_products],
                "reply_vernacular": res["reply_vernacular"],
                "reply_english": res["reply_english"],
                "audio_url": audio_url,
            },
        )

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
        cached=False,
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
    audio_duration_sec: Optional[float] = Form(None),
) -> MessageDraftResponse:
    cleaned_ctx = validate_text_length(context_text, field_name="draft context")
    audio_bytes: bytes | None = None
    audio_mime = "audio/webm"
    if audio is not None:
        raw_audio = await audio.read()
        if raw_audio:
            audio_bytes, audio_mime = validate_audio_upload(
                raw_audio,
                content_type=audio.content_type,
                duration_sec=audio_duration_sec,
            )

    is_cacheable = not audio_bytes
    cache_key = (
        preset_cache.build_key(
            "message_draft",
            {
                "language": language.strip().lower(),
                "draft_type": draft_type.strip().lower(),
                "context_text": cleaned_ctx or "",
                "product_title": (product_title or "").strip(),
                "price_inr": price_inr,
            },
        )
        if is_cacheable
        else None
    )
    if cache_key:
        cached_payload = preset_cache.get(cache_key)
        if cached_payload and _media_url_exists(cached_payload.get("audio_url")):
            cached_payload["cached"] = True
            return MessageDraftResponse(**cached_payload)

    res = run_flow3_message_draft(
        language_code=language,
        draft_type=draft_type,
        context_text=cleaned_ctx,
        audio_bytes=audio_bytes if audio_bytes else None,
        audio_mime=audio_mime,
        product_title=product_title,
        price_inr=price_inr,
    )
    audio_url = await synthesize_speech(res["draft_vernacular"], language)
    response = MessageDraftResponse(
        mode=res["mode"],
        fallback_reason=res["fallback_reason"],
        language=language,
        draft_type=res["draft_type"],
        draft_vernacular=res["draft_vernacular"],
        draft_english=res["draft_english"],
        audio_url=audio_url,
        cached=False,
    )
    if cache_key and (response.mode == "gemini_live" or not settings.use_live_gemini):
        preset_cache.set(cache_key, response.model_dump())
    return response
