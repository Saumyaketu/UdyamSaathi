"""Automated backend tests for UdyamSaathi Phase 2 flows, PII masking, and SQLite persistence."""

from __future__ import annotations

import io
import json
import os
import time
import wave
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app.config import SUPPORTED_LANGUAGES, settings
from app.db import clear_ledger_and_catalog, init_db
from app.main import app
from app.schemas import CatalogProductOut
from app.services.catalog_card_service import generate_catalog_card_png
from app.services.gemini_service import _build_unit_economics, _normalize_audio_mime
from app.services.guardrails import cleanup_ephemeral_redacted_files, preset_cache
from app.services.knowledge_base import evaluate_eligibility, recommend_mudra_tier
from app.services.pii_guard import (
    create_redacted_preview_detailed,
    mask_id_number,
    mask_pii_text,
)


@pytest.fixture(autouse=True)
def isolated_demo_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    """Run every test against an isolated temp SQLite DB & storage dirs in demo mode."""
    monkeypatch.setattr(settings, "DEMO_MODE", "true")
    monkeypatch.setattr(settings, "DATABASE_PATH", tmp_path / "test_udyam.db")
    monkeypatch.setattr(settings, "STORAGE_DIR", tmp_path)
    monkeypatch.setattr(settings, "AUDIO_DIR", tmp_path / "audio")
    monkeypatch.setattr(settings, "PDF_DIR", tmp_path / "pdfs")
    monkeypatch.setattr(settings, "REDACTED_DIR", tmp_path / "redacted")
    monkeypatch.setattr(settings, "CATALOG_DIR", tmp_path / "catalog")
    settings.AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    settings.PDF_DIR.mkdir(parents=True, exist_ok=True)
    settings.REDACTED_DIR.mkdir(parents=True, exist_ok=True)
    settings.CATALOG_DIR.mkdir(parents=True, exist_ok=True)
    preset_cache.clear()

    async def _fake_tts(_text: str, _lang: str):
        stub = settings.AUDIO_DIR / "test_stub.mp3"
        stub.write_bytes(b"ID3test-audio")
        return "/media/audio/test_stub.mp3"

    monkeypatch.setattr("app.main.synthesize_speech", _fake_tts)
    init_db()
    clear_ledger_and_catalog()


def _make_sample_wav(duration_sec: float = 1.0, sample_rate: int = 8000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(1)
        wf.setframerate(sample_rate)
        wf.writeframes(b"\x80" * int(sample_rate * duration_sec))
    return buf.getvalue()


def _make_sample_png(label: str) -> bytes:
    img = Image.new("RGB", (600, 360), color=(248, 250, 252))
    draw = ImageDraw.Draw(img)
    draw.rectangle([(20, 20), (580, 340)], outline=(15, 118, 110), width=4)
    draw.text((40, 60), label, fill=(15, 23, 42))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_pii_masking_aadhaar_spacing_and_pan():
    masked, count = mask_pii_text("Aadhaar 9988  7766  4321 and PAN ABCDE1234F")
    assert count == 2
    assert "9988  7766" not in masked
    assert "XXXX-XXXX-4321" in masked
    assert "XXXXX1234F" in masked
    assert mask_id_number("1234-5678-9012") == "XXXX-XXXX-9012"
    assert mask_id_number("123456789012") == "XXXX-XXXX-9012"
    assert mask_id_number("1234   5678  9012") == "XXXX-XXXX-9012"


def test_pii_redaction_ocr_boxes_and_fallback():
    png_bytes = _make_sample_png("ID 9988  7766  4321")
    url_box, method_box, count_box = create_redacted_preview_detailed(
        png_bytes,
        redaction_boxes=[{"label": "id_number", "box_2d": [700, 120, 860, 840]}],
    )
    assert url_box and url_box.startswith("/media/redacted/")
    assert method_box == "ocr_boxes"
    assert count_box == 1

    url_fb, method_fb, count_fb = create_redacted_preview_detailed(png_bytes, redaction_boxes=[])
    assert url_fb and url_fb.startswith("/media/redacted/")
    assert method_fb == "fallback_band"
    assert count_fb == 1


def test_audio_mime_normalization():
    assert _normalize_audio_mime("audio/webm;codecs=opus") == "audio/webm"
    assert _normalize_audio_mime("audio/mp4;codecs=mp4a.40.2") == "audio/mp4"
    assert _normalize_audio_mime("audio/x-m4a") == "audio/mp4"
    assert _normalize_audio_mime("audio/ogg;codecs=opus") == "audio/ogg"


def test_knowledge_base_goods_vs_services_and_fssai_checklist():
    tier, _ = recommend_mudra_tier(45000)
    assert tier == "Shishu"
    tier_tp, _ = recommend_mudra_tier(1500000)
    assert tier_tp == "Tarun Plus"

    # At ₹25L turnover: Goods (₹40L limit) is exempt, Services (₹20L limit) requires GST
    goods_elig = evaluate_eligibility(
        annual_turnover_inr=2500000,
        loan_amount_inr=50000,
        state="Rajasthan",
        supply_type="goods",
        language_code="hi",
        business_activity="Homemade Pickles & Masala",
    )
    assert "Not mandatory yet" in goods_elig.gst_status
    assert goods_elig.supply_type == "goods"
    assert "FSSAI" in (goods_elig.fssai_note or "")
    assert len(goods_elig.document_checklist) >= 4
    assert len(goods_elig.bank_steps) >= 3

    svc_elig = evaluate_eligibility(
        annual_turnover_inr=2500000,
        loan_amount_inr=50000,
        state="Rajasthan",
        supply_type="services",
        language_code="en",
        business_activity="Home Tailoring Studio",
    )
    assert "Registration required" in svc_elig.gst_status
    assert svc_elig.supply_type == "services"
    assert "not required" in (svc_elig.fssai_note or "").lower()


def test_flow1_dynamic_city_capital_and_multiturn_overrides():
    with TestClient(app) as client:
        resp1 = client.post(
            "/api/flow1/voice-onboard",
            data={
                "language": "hi",
                "text": "I want to start a homemade pickle business in Surat with ₹25,000",
            },
        )
        assert resp1.status_code == 200
        body1 = resp1.json()
        ue1 = body1["unit_economics"]
        assert "Surat" in ue1["city_or_region"]
        assert ue1["capital_inr"] == 25000
        assert ue1["contribution_margin_inr"] == ue1["selling_price_inr"] - ue1["variable_cost_inr"]

        # Turn 2: tweak jar cost from ₹20 -> ₹18
        resp2 = client.post(
            "/api/flow1/voice-onboard",
            data={
                "language": "en",
                "text": "Actually jar cost is ₹18, not ₹20",
                "current_context": json.dumps(ue1),
            },
        )
        assert resp2.status_code == 200
        ue2 = resp2.json()["unit_economics"]
        assert ue2["variable_cost_inr"] == ue1["variable_cost_inr"] - 2

        # Turn 3: change selling price to ₹160
        resp3 = client.post(
            "/api/flow1/voice-onboard",
            data={
                "language": "en",
                "text": "What if I sell at ₹160?",
                "current_context": json.dumps(ue2),
            },
        )
        assert resp3.status_code == 200
        ue3 = resp3.json()["unit_economics"]
        assert ue3["selling_price_inr"] == 160
        assert ue3["contribution_margin_inr"] == 160 - ue2["variable_cost_inr"]


def test_flow2_doc_to_form_services_toggle_and_checklist():
    png_bytes = _make_sample_png("SYNTHETIC MOCK ID\nName: Sunita Devi\nID: 9988  7766  4321")
    with TestClient(app) as client:
        resp = client.post(
            "/api/flow2/doc-to-form",
            data={
                "language": "hi",
                "annual_turnover_inr": "2500000",
                "loan_amount_inr": "50000",
                "state": "Rajasthan",
                "supply_type": "services",
                "business_name": "Sunita Tailoring Studio",
            },
            files={"document": ("mock_id.png", png_bytes, "image/png")},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["extracted_fields"]["pii_redacted"] is True
        assert body["extracted_fields"]["redaction_method"] == "fallback_band"
        assert body["eligibility"]["supply_type"] == "services"
        assert "Registration required" in body["eligibility"]["gst_status"]
        assert len(body["eligibility"]["document_checklist"]) >= 4
        assert body["html_preview_url"].startswith("/media/pdfs/")
        html_filename = Path(body["html_preview_url"]).name
        assert (settings.PDF_DIR / html_filename).exists()


def test_flow3_edit_delete_csv_card_and_draft():
    png_bytes = _make_sample_png("KHATA PAGE\nMango Pickle 14 jars - Rs 1960\nOil Expense - Rs 760")
    with TestClient(app) as client:
        resp = client.post(
            "/api/flow3/khata-catalog",
            data={"language": "hi", "notes": "14 jars sold today"},
            files={"image": ("khata.png", png_bytes, "image/png")},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert len(body["extracted_entries"]) == 3
        assert body["ledger_summary"]["total_sales_inr"] == 1960
        assert body["ledger_summary"]["total_expenses_inr"] == 760
        assert body["ledger_summary"]["net_cashflow_inr"] == 1200

        # Catalog PNG card created
        card_url = body["catalog_products"][0]["image_url"]
        assert card_url and card_url.startswith("/media/catalog/")
        assert (settings.CATALOG_DIR / Path(card_url).name).exists()

        # Inline edit sale entry amount: 1960 -> 2100
        sale_row = next(e for e in body["extracted_entries"] if e["category"] == "sale")
        patch_resp = client.patch(
            f"/api/ledger/{sale_row['id']}",
            json={"amount_inr": 2100, "quantity": 15},
        )
        assert patch_resp.status_code == 200
        assert patch_resp.json()["summary"]["total_sales_inr"] == 2100
        assert patch_resp.json()["summary"]["net_cashflow_inr"] == 1340

        # CSV export includes UTF-8 BOM and edited row
        csv_resp = client.get("/api/ledger/export.csv")
        assert csv_resp.status_code == 200
        assert csv_resp.text.startswith("\ufeffID,Date,Item Name")
        assert "2100.00" in csv_resp.text

        # Delete single expense row
        exp_row = next(e for e in body["extracted_entries"] if e["category"] == "expense")
        del_one = client.delete(f"/api/ledger/{exp_row['id']}")
        assert del_one.status_code == 200
        assert del_one.json()["summary"]["total_expenses_inr"] == 0
        assert del_one.json()["summary"]["total_items_count"] == 2

        # Customer follow-up / supplier negotiation draft generator
        draft_resp = client.post(
            "/api/flow3/message-draft",
            data={
                "language": "hi",
                "draft_type": "supplier_negotiation",
                "context_text": "50 glass jars bulk order",
            },
        )
        assert draft_resp.status_code == 200
        draft_body = draft_resp.json()
        assert draft_body["draft_type"] == "supplier_negotiation"
        assert draft_body["draft_vernacular"]
        assert draft_body["audio_url"] == "/media/audio/test_stub.mp3"

        # Reset all
        del_resp = client.delete("/api/ledger")
        assert del_resp.status_code == 200
        assert client.get("/api/ledger").json()["summary"]["total_items_count"] == 0


def test_flow1_multiturn_overhead_volume_capital_city_and_ceil_math():
    # Ceiling break-even check: 2500 / (140 - 78) = 40.32 -> 41
    ue_ceil = _build_unit_economics(
        {
            "selling_price_inr": 140,
            "variable_cost_inr": 78,
            "monthly_fixed_overhead_inr": 2500,
            "target_monthly_units": 100,
        }
    )
    assert ue_ceil.break_even_units == 41

    # Non-positive margin -> break_even_units is None
    ue_zero = _build_unit_economics({"selling_price_inr": 70, "variable_cost_inr": 80})
    assert ue_zero.break_even_units is None

    with TestClient(app) as client:
        r1 = client.post(
            "/api/flow1/voice-onboard",
            data={
                "language": "ta",
                "text": "நான் ஜெய்ப்பூரில் ₹15,000 முதலீட்டில் வீட்டு ஊறுகாய் தொழில் தொடங்க விரும்புகிறேன்.",
            },
        )
        assert r1.status_code == 200
        ue = r1.json()["unit_economics"]
        assert "Jaipur" in ue["city_or_region"]
        assert ue["capital_inr"] == 15000

        # Multi-turn fixed overhead + target volume + capital + city overrides
        r2 = client.post(
            "/api/flow1/voice-onboard",
            data={
                "language": "en",
                "text": "Fixed overhead is ₹4000 and target 200 units in Pune with ₹30000 capital",
                "current_context": json.dumps(ue),
                "history": "not-valid-json",
            },
        )
        assert r2.status_code == 200
        ue2 = r2.json()["unit_economics"]
        assert ue2["monthly_fixed_overhead_inr"] == 4000
        assert ue2["target_monthly_units"] == 200
        assert ue2["capital_inr"] == 30000
        assert "Pune" in ue2["city_or_region"]


def test_flow1_live_gemini_multiturn_followup_and_429_fallback_transparency(
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setattr(settings, "DEMO_MODE", "false")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "fake-test-key")

    class _FakeResp:
        def __init__(self, payload: dict):
            self.text = json.dumps(payload)

    class _FakeModels:
        def __init__(self):
            self.calls = 0

        def generate_content(self, **_kwargs):
            self.calls += 1
            if self.calls == 1:
                return _FakeResp(
                    {
                        "intent": "follow_up",
                        "transcript": "Which starter dishes should I sell?",
                        "english_summary": "Starter menu suggestion for home tiffin",
                        "business_type": None,
                        "city_or_region": None,
                        "reply_vernacular": "आप दाल-चावल कॉम्बो, राजमा थाली और पराठा पैक से शुरुआत कर सकती हैं।",
                        "reply_english": "Start with Dal-Rice combo, Rajma Thali, and Paratha pack.",
                    }
                )
            raise RuntimeError("429 RESOURCE_EXHAUSTED: Free-tier quota exceeded")

    fake_models = _FakeModels()

    class _FakeClient:
        models = fake_models

    monkeypatch.setattr("app.services.gemini_service._get_client", lambda: _FakeClient())

    with TestClient(app) as client:
        # Turn 1: live Gemini follow_up
        live_res = client.post(
            "/api/flow1/voice-onboard",
            data={
                "language": "hi",
                "text": "Which starter dishes should I sell?",
                "current_context": json.dumps({"business_type": "Home Tiffin Service"}),
            },
        )
        assert live_res.status_code == 200
        live_body = live_res.json()
        assert live_body["mode"] == "gemini_live"
        assert live_body["intent"] == "follow_up"
        assert live_body["fallback_reason"] is None
        assert live_body["unit_economics"] is None

        # Turn 2: Gemini raises 429 -> transparent fallback_reason & NOT cached
        fb_res = client.post(
            "/api/flow1/voice-onboard",
            data={
                "language": "hi",
                "text": "I want to start a pickle business in Jaipur with ₹15,000",
            },
        )
        assert fb_res.status_code == 200
        fb_body = fb_res.json()
        assert fb_body["mode"] == "demo_fallback"
        assert "429" in (fb_body["fallback_reason"] or "")
        assert fb_body["cached"] is False

        # Repeating same query after a live-mode error must NOT return cached error fallback
        calls_before_retry = fake_models.calls
        retry_res = client.post(
            "/api/flow1/voice-onboard",
            data={
                "language": "hi",
                "text": "I want to start a pickle business in Jaipur with ₹15,000",
            },
        )
        assert retry_res.status_code == 200
        assert retry_res.json()["cached"] is False
        assert fake_models.calls > calls_before_retry


def test_gst_goods_vs_services_special_states_and_boundaries():
    # Telangana is a ₹20L special-category state for goods
    tg_goods_15 = evaluate_eligibility(
        annual_turnover_inr=1500000,
        loan_amount_inr=50000,
        state="Telangana",
        supply_type="goods",
        language_code="te",
        business_activity="Spice packing",
    )
    assert "Not mandatory yet" in tg_goods_15.gst_status

    tg_goods_25 = evaluate_eligibility(
        annual_turnover_inr=2500000,
        loan_amount_inr=50000,
        state="Telangana",
        supply_type="goods",
        language_code="te",
        business_activity="Spice packing",
    )
    assert "Registration required" in tg_goods_25.gst_status

    # Manipur is a ₹10L special-category state for services
    mn_svc_8 = evaluate_eligibility(
        annual_turnover_inr=800000,
        loan_amount_inr=50000,
        state="Manipur",
        supply_type="services",
        language_code="en",
        business_activity="Tailoring",
    )
    assert "Not mandatory yet" in mn_svc_8.gst_status

    mn_svc_10 = evaluate_eligibility(
        annual_turnover_inr=1000000,
        loan_amount_inr=50000,
        state="Manipur",
        supply_type="services",
        language_code="en",
        business_activity="Tailoring",
    )
    assert "Registration required" in mn_svc_10.gst_status

    # Exact ₹40L boundary in standard state (Rajasthan) for goods -> required
    rj_exact_40 = evaluate_eligibility(
        annual_turnover_inr=4000000,
        loan_amount_inr=100000,
        state="Rajasthan",
        supply_type="goods",
        language_code="hi",
    )
    assert "Registration required" in rj_exact_40.gst_status
    assert "udyamregistration.gov.in" in rj_exact_40.disclaimer


def test_ledger_edit_delete_edge_cases():
    with TestClient(app) as client:
        # Seed entries
        client.post("/api/flow3/khata-catalog", data={"language": "en", "notes": "seed"})
        entries = client.get("/api/ledger").json()["entries"]
        target = entries[0]

        # Empty PATCH returns existing row unchanged
        empty_patch = client.patch(f"/api/ledger/{target['id']}", json={})
        assert empty_patch.status_code == 200
        assert empty_patch.json()["entry"]["id"] == target["id"]

        # Reclassify inventory -> expense and rename
        reclass = client.patch(
            f"/api/ledger/{target['id']}",
            json={
                "item_name": "Updated Spice Pack",
                "category": "expense",
                "quantity": 10,
                "unit": "packs",
                "amount_inr": 500,
            },
        )
        assert reclass.status_code == 200
        assert reclass.json()["entry"]["item_name"] == "Updated Spice Pack"
        assert reclass.json()["entry"]["category"] == "expense"

        # Negative amount rejected by Pydantic validation
        bad_patch = client.patch(f"/api/ledger/{target['id']}", json={"amount_inr": -50})
        assert bad_patch.status_code == 422

        # Missing IDs return 404
        assert client.patch("/api/ledger/999999", json={"amount_inr": 10}).status_code == 404
        assert client.delete("/api/ledger/999999").status_code == 404


def test_catalog_card_generation_pillow_fallback_and_regenerate(monkeypatch: pytest.MonkeyPatch):
    # Force Pillow fallback by disabling browser & playwright
    monkeypatch.setattr("app.services.catalog_card_service.find_headless_browser", lambda: None)
    import builtins

    real_import = builtins.__import__

    def _block_playwright(name, *args, **kwargs):
        if name.startswith("playwright"):
            raise ImportError("blocked for test")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", _block_playwright)

    prod = CatalogProductOut(
        title_vernacular="घर का अचार",
        title_english="Homemade Mango Pickle",
        price_inr=140,
        unit_label="500g Jar",
        description_vernacular="Pure mustard oil",
        whatsapp_share_text="Order now",
    )
    for lang in SUPPORTED_LANGUAGES:
        url = generate_catalog_card_png(prod, language_code=lang)
        assert url and url.startswith("/media/catalog/")
        png_file = settings.CATALOG_DIR / Path(url).name
        assert png_file.exists() and png_file.stat().st_size > 500
        with Image.open(png_file) as im:
            assert im.format == "PNG"
            assert im.size == (900, 900)

    # Also test API endpoint regeneration + 404
    with TestClient(app) as client:
        r3 = client.post("/api/flow3/khata-catalog", data={"language": "mr", "notes": "14 jars"})
        assert r3.status_code == 200
        prod_id = r3.json()["catalog_products"][0]["id"]
        regen = client.post(f"/api/catalog/{prod_id}/card", data={"language": "mr"})
        assert regen.status_code == 200
        assert regen.json()["image_url"].startswith("/media/catalog/")
        assert client.post("/api/catalog/999999/card", data={"language": "hi"}).status_code == 404


def test_malformed_uploads_and_size_duration_guardrails(monkeypatch: pytest.MonkeyPatch):
    with TestClient(app) as client:
        # 1. Corrupted / non-image uploads to Flow 2 & Flow 3
        bad_doc = client.post(
            "/api/flow2/doc-to-form",
            data={"language": "hi"},
            files={"document": ("fake.png", b"not-a-valid-png-payload", "image/png")},
        )
        assert bad_doc.status_code == 400

        bad_khata = client.post(
            "/api/flow3/khata-catalog",
            data={"language": "hi"},
            files={"image": ("notes.txt", b"plain text pretending to be image", "text/plain")},
        )
        assert bad_khata.status_code == 400

        # Empty document upload
        empty_doc = client.post(
            "/api/flow2/doc-to-form",
            data={"language": "hi"},
            files={"document": ("empty.png", b"", "image/png")},
        )
        assert empty_doc.status_code == 400

        # 2. Oversized image (> MAX_IMAGE_UPLOAD_MB)
        monkeypatch.setattr(settings, "MAX_IMAGE_UPLOAD_MB", 0.0001)  # ~100 bytes
        big_png = _make_sample_png("BIG")
        oversize_doc = client.post(
            "/api/flow2/doc-to-form",
            data={"language": "hi"},
            files={"document": ("big.png", big_png, "image/png")},
        )
        assert oversize_doc.status_code == 413

        oversize_khata = client.post(
            "/api/flow3/khata-catalog",
            data={"language": "hi"},
            files={"image": ("big.png", big_png, "image/png")},
        )
        assert oversize_khata.status_code == 413
        monkeypatch.setattr(settings, "MAX_IMAGE_UPLOAD_MB", 5.0)

        # 3. Audio guardrails: empty, wrong MIME, over-duration, malformed WAV, oversized
        empty_audio = client.post(
            "/api/flow1/voice-onboard",
            data={"language": "hi"},
            files={"audio": ("empty.webm", b"", "audio/webm")},
        )
        assert empty_audio.status_code == 400

        wrong_mime_audio = client.post(
            "/api/flow1/voice-onboard",
            data={"language": "hi"},
            files={"audio": ("doc.pdf", b"%PDF-1.4...", "application/pdf")},
        )
        assert wrong_mime_audio.status_code == 400

        malformed_wav = client.post(
            "/api/flow1/voice-onboard",
            data={"language": "hi"},
            files={"audio": ("bad.wav", b"RIFFbrokenwave", "audio/wav")},
        )
        assert malformed_wav.status_code == 400

        long_wav = _make_sample_wav(duration_sec=65.0, sample_rate=1000)
        too_long_wav = client.post(
            "/api/flow1/voice-onboard",
            data={"language": "hi"},
            files={"audio": ("long.wav", long_wav, "audio/wav")},
        )
        assert too_long_wav.status_code == 400

        too_long_reported = client.post(
            "/api/flow1/voice-onboard",
            data={"language": "hi", "audio_duration_sec": "75"},
            files={"audio": ("clip.webm", b"webm-dummy-bytes", "audio/webm")},
        )
        assert too_long_reported.status_code == 400

        monkeypatch.setattr(settings, "MAX_AUDIO_UPLOAD_MB", 0.0001)
        oversize_audio = client.post(
            "/api/flow1/voice-onboard",
            data={"language": "hi"},
            files={"audio": ("clip.wav", _make_sample_wav(0.5), "audio/wav")},
        )
        assert oversize_audio.status_code == 413
        monkeypatch.setattr(settings, "MAX_AUDIO_UPLOAD_MB", 4.0)

        # 4. Over-length text
        monkeypatch.setattr(settings, "MAX_TEXT_INPUT_CHARS", 20)
        too_long_text = client.post(
            "/api/flow1/voice-onboard",
            data={"language": "en", "text": "x" * 25},
        )
        assert too_long_text.status_code == 400


def test_ephemeral_redacted_cleanup_and_preset_caching(monkeypatch: pytest.MonkeyPatch):
    # Expired files + max-files cap in storage/redacted/
    monkeypatch.setattr(settings, "REDACTED_TTL_SECONDS", 60)
    monkeypatch.setattr(settings, "REDACTED_MAX_FILES", 2)

    expired_file = settings.REDACTED_DIR / "redacted_expired.jpg"
    expired_file.write_bytes(b"old")
    old_ts = time.time() - 3600
    os.utime(expired_file, (old_ts, old_ts))

    keep1 = settings.REDACTED_DIR / "redacted_1.jpg"
    keep2 = settings.REDACTED_DIR / "redacted_2.jpg"
    keep1.write_bytes(b"one")
    keep2.write_bytes(b"two")
    os.utime(keep1, (time.time() - 10, time.time() - 10))
    os.utime(keep2, (time.time() - 5, time.time() - 5))

    png_bytes = _make_sample_png("ID 1234 5678 9012")
    url, _, _ = create_redacted_preview_detailed(png_bytes)
    assert url is not None
    assert not expired_file.exists()
    remaining = list(settings.REDACTED_DIR.glob("*.jpg"))
    assert len(remaining) <= 2

    # Preset response caching across Flow 1, Flow 2, Flow 3, and MessageDraft
    with TestClient(app) as client:
        f1_a = client.post(
            "/api/flow1/voice-onboard",
            data={"language": "hi", "text": "मैं जयपुर में ₹15,000 से अचार का व्यवसाय शुरू करना चाहती हूँ।"},
        )
        f1_b = client.post(
            "/api/flow1/voice-onboard",
            data={"language": "hi", "text": "मैं जयपुर में ₹15,000 से अचार का व्यवसाय शुरू करना चाहती हूँ।"},
        )
        assert f1_a.status_code == 200 and f1_a.json()["cached"] is False
        assert f1_b.status_code == 200 and f1_b.json()["cached"] is True
        assert f1_b.json()["unit_economics"] == f1_a.json()["unit_economics"]

        f2_a = client.post(
            "/api/flow2/doc-to-form",
            data={"language": "en", "annual_turnover_inr": "600000", "loan_amount_inr": "50000"},
        )
        f2_b = client.post(
            "/api/flow2/doc-to-form",
            data={"language": "en", "annual_turnover_inr": "600000", "loan_amount_inr": "50000"},
        )
        assert f2_a.status_code == 200 and f2_a.json()["cached"] is False
        assert f2_b.status_code == 200 and f2_b.json()["cached"] is True

        f3_a = client.post(
            "/api/flow3/khata-catalog",
            data={"language": "hi", "notes": "preset khata 14 jars"},
        )
        f3_b = client.post(
            "/api/flow3/khata-catalog",
            data={"language": "hi", "notes": "preset khata 14 jars"},
        )
        assert f3_a.status_code == 200 and f3_a.json()["cached"] is False
        assert f3_b.status_code == 200 and f3_b.json()["cached"] is True

        d_a = client.post(
            "/api/flow3/message-draft",
            data={"language": "ta", "draft_type": "customer_followup"},
        )
        d_b = client.post(
            "/api/flow3/message-draft",
            data={"language": "ta", "draft_type": "customer_followup"},
        )
        assert d_a.status_code == 200 and d_a.json()["cached"] is False
        assert d_b.status_code == 200 and d_b.json()["cached"] is True

        # Purge redacted endpoint
        purge_res = client.delete("/api/privacy/redacted")
        assert purge_res.status_code == 200
        assert cleanup_ephemeral_redacted_files(settings.REDACTED_DIR) == 0
        assert client.get("/api/health").json()["limits"]["max_audio_duration_seconds"] == 60


def test_root_and_cors_strict_allowlist():
    with TestClient(app) as client:
        root_res = client.get("/")
        assert root_res.status_code == 200
        assert root_res.json()["status"] == "ok"

        allowed_origin = settings.CORS_ORIGINS[0]
        ok_cors = client.get("/api/health", headers={"Origin": allowed_origin})
        assert ok_cors.headers.get("access-control-allow-origin") == allowed_origin

        blocked_cors = client.get("/api/health", headers={"Origin": "https://evil.example.com"})
        assert blocked_cors.headers.get("access-control-allow-origin") is None
