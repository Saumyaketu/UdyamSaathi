"""Automated backend tests for UdyamSaathi grounded flows, PII masking, and SQLite persistence."""

from __future__ import annotations

import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app.config import settings
from app.db import clear_ledger_and_catalog, init_db
from app.main import app
from app.services.knowledge_base import evaluate_eligibility, recommend_mudra_tier
from app.services.pii_guard import mask_id_number, mask_pii_text


@pytest.fixture(autouse=True)
def reset_demo_state(monkeypatch: pytest.MonkeyPatch):
    """Run tests deterministically in demo fallback mode without hitting external APIs."""
    monkeypatch.setattr(settings, "DEMO_MODE", "true")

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


def test_pii_masking_aadhaar_and_pan():
    masked, count = mask_pii_text("Aadhaar 9988 7766 4321 and PAN ABCDE1234F")
    assert count == 2
    assert "9988 7766" not in masked
    assert "XXXX-XXXX-4321" in masked
    assert "XXXXX1234F" in masked
    assert mask_id_number("1234-5678-9012") == "XXXX-XXXX-9012"


def test_knowledge_base_rules():
    tier, _ = recommend_mudra_tier(45000)
    assert tier == "Shishu"
    tier_tp, _ = recommend_mudra_tier(1500000)
    assert tier_tp == "Tarun Plus"

    elig = evaluate_eligibility(
        annual_turnover_inr=600000,
        loan_amount_inr=50000,
        state="Rajasthan",
        supply_type="goods",
    )
    assert "Micro" in elig.udyam_category
    assert "Shishu" in elig.mudra_category
    assert elig.mudra_collateral_required is False
    assert "Not mandatory yet" in elig.gst_status


def test_flow1_voice_onboard_demo_math():
    with TestClient(app) as client:
        resp = client.post(
            "/api/flow1/voice-onboard",
            data={
                "language": "hi",
                "text": "I want to start a homemade pickle business in Jaipur with Rs 15000",
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["mode"] == "demo_fallback"
        ue = body["unit_economics"]
        assert ue["contribution_margin_inr"] == ue["selling_price_inr"] - ue["variable_cost_inr"]
        assert ue["break_even_units"] > 0
        assert body["audio_url"] == "/media/audio/test_stub.mp3"


def test_flow2_doc_to_form_redaction_and_bilingual_output():
    png_bytes = _make_sample_png("SYNTHETIC MOCK ID\nName: Sunita Devi\nID: 9988 7766 4321")
    with TestClient(app) as client:
        resp = client.post(
            "/api/flow2/doc-to-form",
            data={
                "language": "hi",
                "annual_turnover_inr": "600000",
                "loan_amount_inr": "50000",
                "state": "Rajasthan",
                "business_name": "Sunita Home Pickles",
            },
            files={"document": ("mock_id.png", png_bytes, "image/png")},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["extracted_fields"]["pii_redacted"] is True
        assert "XXXX-XXXX-" in body["extracted_fields"]["masked_id_number"]
        assert body["redacted_preview_url"].startswith("/media/redacted/")
        assert body["html_preview_url"].startswith("/media/pdfs/")
        html_filename = Path(body["html_preview_url"]).name
        assert (settings.PDF_DIR / html_filename).exists()


def test_flow3_khata_persistence_and_reset():
    png_bytes = _make_sample_png("KHATA PAGE\nMango Pickle 14 jars - Rs 1960\nOil Expense - Rs 760")
    with TestClient(app) as client:
        resp = client.post(
            "/api/flow3/khata-catalog",
            data={"language": "hi", "notes": "14 jars sold today"},
            files={"image": ("khata.png", png_bytes, "image/png")},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert len(body["extracted_entries"]) >= 2
        assert body["ledger_summary"]["total_sales_inr"] == 1960
        assert body["ledger_summary"]["total_expenses_inr"] == 760
        assert body["ledger_summary"]["net_cashflow_inr"] == 1200

        ledger_resp = client.get("/api/ledger")
        assert ledger_resp.status_code == 200
        assert ledger_resp.json()["summary"]["total_items_count"] == len(body["extracted_entries"])

        del_resp = client.delete("/api/ledger")
        assert del_resp.status_code == 200
        assert client.get("/api/ledger").json()["summary"]["total_items_count"] == 0
