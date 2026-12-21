"""Automated backend tests for UdyamSaathi Phase 2 flows, PII masking, and SQLite persistence."""

from __future__ import annotations

import io
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app.config import settings
from app.db import clear_ledger_and_catalog, init_db
from app.main import app
from app.services.gemini_service import _normalize_audio_mime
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
    monkeypatch.setattr(settings, "PDF_DIR", tmp_path / "pdfs")
    monkeypatch.setattr(settings, "REDACTED_DIR", tmp_path / "redacted")
    monkeypatch.setattr(settings, "CATALOG_DIR", tmp_path / "catalog")
    settings.PDF_DIR.mkdir(parents=True, exist_ok=True)
    settings.REDACTED_DIR.mkdir(parents=True, exist_ok=True)
    settings.CATALOG_DIR.mkdir(parents=True, exist_ok=True)

    async def _fake_tts(_text: str, _lang: str):
        return "/media/audio/test_stub.mp3"

    monkeypatch.setattr("app.main.synthesize_speech", _fake_tts)
    init_db()
    clear_ledger_and_catalog()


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
