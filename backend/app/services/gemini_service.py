"""Multimodal Gemini service + structured demo fallback for all 3 UdyamSaathi flows."""

from __future__ import annotations

import json
import math
from datetime import date
from typing import Any

from google import genai
from google.genai import types

from app.config import get_language_config, settings
from app.schemas import (
    CatalogProductOut,
    CostBreakdownItem,
    ExtractedDocFields,
    LedgerEntryOut,
    UnitEconomicsResult,
)
from app.services.knowledge_base import (
    load_benchmarks,
    load_schemes,
    match_benchmark,
    recommend_mudra_tier,
)
from app.services.pii_guard import mask_id_number, mask_pii_text


def _get_client() -> genai.Client | None:
    if not settings.use_live_gemini:
        return None
    return genai.Client(api_key=settings.GEMINI_API_KEY)


def _strip_json_fences(raw: str) -> str:
    text = (raw or "").strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text


def _build_unit_economics(payload: dict[str, Any]) -> UnitEconomicsResult:
    """Compute break-even and monthly profit deterministically in Python."""
    selling_price = max(1.0, float(payload.get("selling_price_inr", 140)))
    variable_cost = max(0.0, float(payload.get("variable_cost_inr", 78)))
    fixed_overhead = max(0.0, float(payload.get("monthly_fixed_overhead_inr", 2500)))
    target_units = max(1, int(payload.get("target_monthly_units", 120)))
    capital_inr = max(0.0, float(payload.get("capital_inr", 15000)))

    margin = round(selling_price - variable_cost, 2)
    break_even = math.ceil(fixed_overhead / margin) if margin > 0 else None
    projected_profit = round((margin * target_units) - fixed_overhead, 2)
    mudra_tier, mudra_limit = recommend_mudra_tier(capital_inr)

    breakdown_items = [
        CostBreakdownItem(
            item=str(item.get("item", "Material")),
            cost_inr=max(0.0, float(item.get("cost_inr", 0))),
        )
        for item in payload.get("cost_breakdown", [])
        if isinstance(item, dict)
    ]

    return UnitEconomicsResult(
        business_type=str(payload.get("business_type", "Micro Enterprise")),
        city_or_region=str(payload.get("city_or_region", "India (Tier-2/3)")),
        capital_inr=capital_inr,
        unit_name=str(payload.get("unit_name", "1 Unit")),
        selling_price_inr=selling_price,
        variable_cost_inr=variable_cost,
        contribution_margin_inr=margin,
        monthly_fixed_overhead_inr=fixed_overhead,
        break_even_units=break_even,
        target_monthly_units=target_units,
        projected_monthly_profit_inr=projected_profit,
        cost_breakdown=breakdown_items,
        risks=[str(r) for r in payload.get("risks", [])[:3]],
        recommended_mudra_tier=f"PMMY {mudra_tier}",
        mudra_limit_label=mudra_limit,
        assumptions_note=(
            "Indicative benchmark numbers calibrated to Tier-2/3 local costs. "
            "You can adjust selling price or unit costs anytime."
        ),
    )


def run_flow1_voice_onboard(
    *,
    language_code: str,
    text: str | None = None,
    audio_bytes: bytes | None = None,
    audio_mime: str = "audio/webm",
    history: list[dict[str, str]] | None = None,
    current_unit_economics: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Process Flow 1: Regional voice/text idea or follow-up question with conversation context."""
    lang_cfg = get_language_config(language_code)
    benchmark = match_benchmark(text or "")
    client = _get_client()
    recent_history = [
        {
            "role": "Founder" if str(m.get("sender", "")).lower() in ("user", "founder") else "UdyamSaathi",
            "text": str(m.get("text", "")).strip()[:500],
        }
        for m in (history or [])[-8:]
        if isinstance(m, dict) and str(m.get("text", "")).strip()
    ]
    has_prior_assistant = any(h["role"] == "UdyamSaathi" for h in recent_history)

    if client:
        history_block = (
            json.dumps(recent_history, ensure_ascii=False)
            if recent_history
            else "None (this is the first turn)."
        )
        context_block = (
            json.dumps(current_unit_economics, ensure_ascii=False)
            if current_unit_economics
            else "None yet."
        )
        benchmark_block = (
            json.dumps(benchmark, ensure_ascii=False)
            if benchmark
            else (
                "No pre-built benchmark matched this query. "
                "Do NOT assume pickle/achar unless the founder actually mentioned pickle/achar! "
                "Estimate realistic Tier-2/3 Indian numbers for the exact business discussed."
            )
        )
        greeting_rule = (
            "Do NOT start with 'नमस्ते!' or re-introduce yourself—continue the ongoing conversation naturally."
            if has_prior_assistant
            else "Keep your opening warm and natural."
        )

        prompt = f"""
You are UdyamSaathi, an encouraging, practical vernacular AI co-founder for first-time Indian micro-entrepreneurs.
Target language for 'reply_vernacular': {lang_cfg.name} ({lang_cfg.native_name}).
Use simple everyday spoken {lang_cfg.name} (no complex English MBA jargon!). {greeting_rule}

Recent conversation history (oldest to newest):
{history_block}

Active business unit economics currently shown in the founder's workspace:
{context_block}

Grounded local benchmark reference (ONLY use if it matches the founder's actual business):
{benchmark_block}

Latest founder input text (may be empty if voice audio is attached): {text or "(see attached voice note)"}

First classify the founder's latest message into one of two intents:
1. "idea_analysis": The founder is proposing a NEW business idea, OR updating the city, capital/budget, selling price, or cost assumptions.
   - Return realistic unit economics strictly for THAT exact business (e.g., restaurant/cafe -> thali/plate/meal realism, bakery/cake -> 500g cake, pickle -> 500g jar).
   - Compute break-even rounded UP: ceil(monthly_fixed_overhead_inr / (selling_price_inr - variable_cost_inr)). For example, 2500 / 62 = 40.32 -> 41 (NOT 40!). Mention that exact rounded-up number in 'reply_vernacular'.
   - Give 1 concrete next step specific to that business.
2. "follow_up": The founder is asking a follow-up question about the CURRENT business in conversation history/workspace (e.g. "which dishes should I sell?", "how to get first customers?", "what license do I need?", "is my budget enough?").
   - Answer THAT EXACT question practically and specifically for the active business (e.g., if the active business is a restaurant, suggest 4-5 starter dishes/thalis with realistic Tier-2/3 prices—NEVER switch back to pickles or force break-even boilerplate unless asked!).
   - Set "unit_economics" fields (business_type through risks) to null so the workspace keeps showing the active business.

Return ONLY valid JSON with these exact keys:
{{
  "intent": "idea_analysis" or "follow_up",
  "transcript": "verbatim or clean transcription of what the founder said in original language",
  "english_summary": "1-sentence English summary of the latest idea or follow-up question",
  "business_type": "short business title (null if follow_up)",
  "city_or_region": "city/town mentioned or India (Tier-2/3) (null if follow_up)",
  "capital_inr": 15000,
  "unit_name": "e.g. 500g Glass Jar or 1 Standard Thali (null if follow_up)",
  "selling_price_inr": 140,
  "variable_cost_inr": 78,
  "monthly_fixed_overhead_inr": 2500,
  "target_monthly_units": 150,
  "cost_breakdown": [
    {{"item": "Raw ingredients", "cost_inr": 48}},
    {{"item": "Packaging", "cost_inr": 20}},
    {{"item": "Fuel & misc", "cost_inr": 10}}
  ],
  "risks": ["risk 1", "risk 2", "risk 3"],
  "reply_vernacular": "Helpful 3-4 sentence reply in {lang_cfg.name}. For idea_analysis: share selling price, per-unit profit, exact ceil break-even units, and 1 practical next step. For follow_up: directly answer the founder's question for the active business.",
  "reply_english": "Accurate English translation of reply_vernacular."
}}
"""
        contents: list[Any] = [prompt]
        if audio_bytes:
            contents.append(
                types.Part.from_bytes(data=audio_bytes, mime_type=audio_mime or "audio/webm")
            )

        last_exc: Exception | None = None
        for model_name in (settings.GEMINI_MODEL, "gemini-2.5-flash-lite"):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.3,
                    ),
                )
                parsed = json.loads(_strip_json_fences(response.text or "{}"))
                intent = (
                    "follow_up"
                    if parsed.get("intent") == "follow_up" and (current_unit_economics or recent_history)
                    else "idea_analysis"
                )
                unit_econ: UnitEconomicsResult | None = None
                if intent == "idea_analysis":
                    has_numbers = any(
                        parsed.get(k) is not None
                        for k in ("selling_price_inr", "variable_cost_inr", "business_type")
                    )
                    if has_numbers:
                        unit_econ = _build_unit_economics(parsed)
                    elif current_unit_economics:
                        intent = "follow_up"

                return {
                    "mode": "gemini_live",
                    "fallback_reason": None,
                    "intent": intent,
                    "transcript": parsed.get("transcript") or (text or "Voice note processed"),
                    "english_summary": parsed.get("english_summary")
                    or (unit_econ.business_type if unit_econ else "Follow-up guidance"),
                    "reply_vernacular": parsed.get("reply_vernacular", ""),
                    "reply_english": parsed.get("reply_english", ""),
                    "unit_economics": unit_econ,
                }
            except Exception as exc:
                last_exc = exc
                err_text = str(exc)
                if "503" not in err_text and "429" not in err_text and "UNAVAILABLE" not in err_text:
                    break
        status_hint = ""
        if last_exc is not None:
            for code in ("503", "429", "500"):
                if code in str(last_exc):
                    status_hint = f" ({code})"
                    break
        fallback_reason = f"Gemini fallback triggered: {type(last_exc).__name__}{status_hint}"
    else:
        fallback_reason = "GEMINI_API_KEY not configured (running grounded offline demo mode)"

    # Deterministic grounded Demo Fallback
    fallback_benchmark = benchmark or load_benchmarks()["benchmarks"][0]
    cost_items = [
        {"item": k.replace("_", " ").title(), "cost_inr": v}
        for k, v in fallback_benchmark["cost_breakdown"].items()
    ]
    capital = float(
        fallback_benchmark["typical_startup_capex_inr"]
        + fallback_benchmark["typical_working_capital_inr"]
    )
    unit_econ = _build_unit_economics(
        {
            "business_type": fallback_benchmark["business_type"],
            "city_or_region": "Jaipur, Rajasthan",
            "capital_inr": capital,
            "unit_name": fallback_benchmark["unit_name"],
            "selling_price_inr": fallback_benchmark["suggested_selling_price_inr"],
            "variable_cost_inr": fallback_benchmark["variable_cost_per_unit_inr"],
            "monthly_fixed_overhead_inr": fallback_benchmark["monthly_fixed_overhead_inr"],
            "target_monthly_units": fallback_benchmark["suggested_monthly_target_units"],
            "cost_breakdown": cost_items,
            "risks": fallback_benchmark["key_risks"],
        }
    )

    demo_replies = {
        "hi": (
            f"शाबाश! {unit_econ.business_type} के लिए ₹{int(unit_econ.capital_inr):,} से शुरुआत बढ़िया है। "
            f"एक {unit_econ.unit_name} ₹{int(unit_econ.selling_price_inr)} में बेचने पर खर्च ₹{int(unit_econ.variable_cost_inr)} कटकर ₹{int(unit_econ.contribution_margin_inr)} मुनाफा बचेगा। "
            f"महीने में सिर्फ {unit_econ.break_even_units} यूनिट बेचते ही आपका खर्च निकल आएगा!"
        ),
        "ta": (
            f"அருமை! ₹{int(unit_econ.capital_inr):,} முதலீட்டில் {unit_econ.business_type} தொடங்குவது நல்ல முடிவு. "
            f"ஒரு {unit_econ.unit_name} ₹{int(unit_econ.selling_price_inr)}-க்கு விற்றால் ₹{int(unit_econ.contribution_margin_inr)} லாபம் கிடைக்கும். "
            f"மாதம் {unit_econ.break_even_units} யூனிட் விற்றாலே செலவு சமன் ஆகும்!"
        ),
        "mr": (
            f"छान! ₹{int(unit_econ.capital_inr):,} भांडवलात {unit_econ.business_type} सुरू करणे उत्तम आहे. "
            f"प्रत्येक {unit_econ.unit_name} ₹{int(unit_econ.selling_price_inr)} ला विकल्यास ₹{int(unit_econ.contribution_margin_inr)} नफा उरेल. "
            f"महिन्याला फक्त {unit_econ.break_even_units} युनिट्स विकल्यास खर्च भरून निघेल!"
        ),
        "bn": (
            f"দারুণ! ₹{int(unit_econ.capital_inr):,} পুঁজিতে {unit_econ.business_type} শুরু করা ভালো উদ্যোগ। "
            f"প্রতি {unit_econ.unit_name} ₹{int(unit_econ.selling_price_inr)}-এ বিক্রি করলে ₹{int(unit_econ.contribution_margin_inr)} লাভ থাকবে। "
            f"মাসে মাত্র {unit_econ.break_even_units}টি বিক্রি করলেই খরচ উঠে আসবে!"
        ),
        "te": (
            f"బాగుంది! ₹{int(unit_econ.capital_inr):,} పెట్టుబడితో {unit_econ.business_type} ప్రారంభించడం మంచి ఆలోచన. "
            f"ఒక్కో {unit_econ.unit_name} ₹{int(unit_econ.selling_price_inr)}కి అమ్మితే ₹{int(unit_econ.contribution_margin_inr)} లాభం మిగులుతుంది. "
            f"నెలకు {unit_econ.break_even_units} యూనిట్లు అమ్మితే ఖర్చు తిరిగి వస్తుంది!"
        ),
    }

    reply_eng = (
        f"Great start! Starting {unit_econ.business_type} with ₹{int(unit_econ.capital_inr):,} is realistic. "
        f"At ₹{int(unit_econ.selling_price_inr)} per {unit_econ.unit_name} and ₹{int(unit_econ.variable_cost_inr)} direct cost, "
        f"you earn ₹{int(unit_econ.contribution_margin_inr)} per unit and break even at {unit_econ.break_even_units} units/month."
    )

    return {
        "mode": "demo_fallback",
        "fallback_reason": fallback_reason,
        "intent": "idea_analysis",
        "transcript": text
        or "मैं जयपुर में ₹15,000 से घर का बना अचार का छोटा व्यवसाय शुरू करना चाहती हूँ।",
        "english_summary": f"{unit_econ.business_type} in {unit_econ.city_or_region} with ₹{int(unit_econ.capital_inr):,} capital",
        "reply_vernacular": demo_replies.get(lang_cfg.code, reply_eng),
        "reply_english": reply_eng,
        "unit_economics": unit_econ,
    }


def run_flow2_doc_extract(
    *,
    language_code: str,
    image_bytes: bytes | None,
    image_mime: str,
    notes: str | None,
    business_name: str | None,
    state: str,
) -> dict[str, Any]:
    """Process Flow 2: Extract ID/note fields via Vision AI and immediately mask PII."""
    lang_cfg = get_language_config(language_code)
    client = _get_client()
    fallback_reason: str | None = None

    if client and image_bytes:
        prompt = f"""
Extract applicant details from this Indian ID card or handwritten business note for assisted Udyam/Mudra form pre-filling.
Additional user note: {notes or "None"}
Business name hint: {business_name or "None"}
State hint: {state}

Return ONLY valid JSON:
{{
  "holder_name": "Full name on card/note (or Sunita Devi if sample)",
  "doc_type": "Aadhaar Card / PAN Card / Handwritten Note",
  "raw_id_number": "Extracted ID number (will be masked immediately)",
  "city_or_state": "City, State",
  "business_activity": "Business activity mentioned or Homemade Food Processing",
  "reply_vernacular": "2-sentence reassuring reply in {lang_cfg.name} confirming ID details are masked safely and pre-filled Mudra/Udyam summary is ready.",
  "reply_english": "English translation of reply_vernacular"
}}
"""
        try:
            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=[
                    prompt,
                    types.Part.from_bytes(
                        data=image_bytes, mime_type=image_mime or "image/jpeg"
                    ),
                ],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.1,
                ),
            )
            parsed = json.loads(_strip_json_fences(response.text or "{}"))
            raw_id = str(parsed.get("raw_id_number", "5432 8765 1290"))
            masked_id = mask_id_number(raw_id, str(parsed.get("doc_type", "")))
            _, hits = mask_pii_text(raw_id)
            extracted = ExtractedDocFields(
                holder_name=str(parsed.get("holder_name", "Sunita Sharma")),
                doc_type=str(parsed.get("doc_type", "Sample ID Card")),
                masked_id_number=masked_id,
                city_or_state=str(parsed.get("city_or_state", f"Jaipur, {state}")),
                business_activity=str(
                    parsed.get("business_activity")
                    or business_name
                    or "Homemade Pickles & Condiments"
                ),
                pii_redacted=True,
                masked_tokens_count=max(1, hits),
            )
            return {
                "mode": "gemini_live",
                "fallback_reason": None,
                "extracted": extracted,
                "reply_vernacular": parsed.get("reply_vernacular", ""),
                "reply_english": parsed.get("reply_english", ""),
            }
        except Exception as exc:
            fallback_reason = f"Gemini fallback triggered: {type(exc).__name__}"
    elif not client:
        fallback_reason = "GEMINI_API_KEY not configured (running grounded offline demo mode)"
    else:
        fallback_reason = "Sample mock ID used (no image uploaded)"

    # Safe synthetic mock extraction (no real Aadhaar ever used)
    sample_raw_id = "9988 7766 4321"
    masked_id = mask_id_number(sample_raw_id, "Mock Aadhaar")
    extracted = ExtractedDocFields(
        holder_name="Sunita Devi (Sample)",
        doc_type="Synthetic Mock Aadhaar Card",
        masked_id_number=masked_id,
        city_or_state=f"Jaipur, {state}",
        business_activity=business_name or "Homemade Pickles & Masala Unit",
        pii_redacted=True,
        masked_tokens_count=1,
    )

    eng_msg = (
        f"Done! I masked your ID as {masked_id} for safety, verified Udyam Micro & PM Mudra Shishu eligibility, "
        "and prepared your bilingual Mudra/Udyam summary PDF."
    )
    vernacular_map = {
        "hi": f"आपका पहचान नंबर सुरक्षा के लिए {masked_id} के रूप में मास्क कर दिया गया है। आपकी उद्यम माइक्रो और पीएम मुद्रा शिशु पात्रता जांचकर द्विभाषी फॉर्म तैयार कर दिया गया है।",
        "ta": f"பாதுகாப்பிற்காக உங்கள் அடையாள எண் {masked_id} என மறைக்கப்பட்டுள்ளது. உத்யம் மற்றும் பிஎம் முத்ரா தகுதி சரிபார்க்கப்பட்டு இருமொழி படிவம் தயாராக உள்ளது.",
        "mr": f"सुरक्षेसाठी तुमचा ओळख क्रमांक {masked_id} असा मास्क केला आहे. उद्यम व पीएम मुद्रा पात्रता तपासून द्विभाषिक फॉर्म तयार केला आहे.",
        "bn": f"নিরাপত্তার জন্য আপনার আইডি নম্বর {masked_id} হিসেবে মাস্ক করা হয়েছে। উদ্যম ও পিএম মুদ্রা যোগ্যতা যাচাই করে দ্বিভাষিক ফর্ম তৈরি হয়েছে।",
        "te": f"భద్రత కోసం మీ ID సంఖ్య {masked_id} గా మాస్క్ చేయబడింది. ఉద్యమ్ & పిఎం ముద్రా అర్హత తనిఖీ చేసి ద్విభాషా ఫారం సిద్ధం చేసాము.",
    }
    return {
        "mode": "demo_fallback",
        "fallback_reason": fallback_reason,
        "extracted": extracted,
        "reply_vernacular": vernacular_map.get(lang_cfg.code, eng_msg),
        "reply_english": eng_msg,
    }


def run_flow3_khata_catalog(
    *,
    language_code: str,
    image_bytes: bytes | None,
    image_mime: str,
    notes: str | None,
) -> dict[str, Any]:
    """Process Flow 3: Handwritten khata/product photo -> ledger entries + WhatsApp catalog."""
    lang_cfg = get_language_config(language_code)
    client = _get_client()
    today_iso = date.today().isoformat()
    fallback_reason: str | None = None

    if client and (image_bytes or notes):
        prompt = f"""
You are UdyamSaathi reading a micro-entrepreneur's handwritten khata (daily ledger) photo or product note.
Target language for vernacular fields: {lang_cfg.name} ({lang_cfg.native_name}).
Text note from user: {notes or "See attached handwritten khata/product image"}

Extract ledger entries (sales, expenses, or inventory) and generate 1-2 WhatsApp-ready product catalog cards.
Return ONLY valid JSON:
{{
  "ledger_entries": [
    {{"item_name": "Mango Pickle 500g", "category": "sale", "quantity": 12, "unit": "jars", "amount_inr": 1680}},
    {{"item_name": "Mustard Oil & Spices", "category": "expense", "quantity": 5, "unit": "kg", "amount_inr": 740}}
  ],
  "catalog_products": [
    {{
      "title_vernacular": "Product title in {lang_cfg.name}",
      "title_english": "Product title in English",
      "price_inr": 140,
      "unit_label": "500g Glass Jar",
      "description_vernacular": "Short appetizing 1-line description in {lang_cfg.name}",
      "whatsapp_share_text": "Ready-to-forward WhatsApp catalog message with emojis, price in ₹, and order CTA in {lang_cfg.name} + English"
    }}
  ],
  "reply_vernacular": "2-sentence summary in {lang_cfg.name} telling total sales/expenses updated in khata and that the WhatsApp catalog is ready to share.",
  "reply_english": "English translation of reply_vernacular"
}}
"""
        contents: list[Any] = [prompt]
        if image_bytes:
            contents.append(
                types.Part.from_bytes(
                    data=image_bytes, mime_type=image_mime or "image/jpeg"
                )
            )
        try:
            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=contents,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.2,
                ),
            )
            parsed = json.loads(_strip_json_fences(response.text or "{}"))
            entries = [
                LedgerEntryOut(
                    item_name=str(e.get("item_name", "Item")),
                    category=e.get("category", "sale")
                    if e.get("category") in ("sale", "expense", "inventory")
                    else "sale",
                    quantity=max(0.0, float(e.get("quantity", 1))),
                    unit=str(e.get("unit", "units")),
                    amount_inr=max(0.0, float(e.get("amount_inr", 0))),
                    entry_date=today_iso,
                )
                for e in parsed.get("ledger_entries", [])
                if isinstance(e, dict)
            ]
            products = [
                CatalogProductOut(
                    title_vernacular=str(p.get("title_vernacular", "Product")),
                    title_english=str(p.get("title_english", "Product")),
                    price_inr=max(0.0, float(p.get("price_inr", 100))),
                    unit_label=str(p.get("unit_label", "1 pack")),
                    description_vernacular=str(p.get("description_vernacular", "")),
                    whatsapp_share_text=str(p.get("whatsapp_share_text", "")),
                )
                for p in parsed.get("catalog_products", [])
                if isinstance(p, dict)
            ]
            if entries:
                return {
                    "mode": "gemini_live",
                    "fallback_reason": None,
                    "entries": entries,
                    "products": products,
                    "reply_vernacular": parsed.get("reply_vernacular", ""),
                    "reply_english": parsed.get("reply_english", ""),
                }
        except Exception as exc:
            fallback_reason = f"Gemini fallback triggered: {type(exc).__name__}"
    elif not client:
        fallback_reason = "GEMINI_API_KEY not configured (running grounded offline demo mode)"
    else:
        fallback_reason = "Sample handwritten khata preset loaded"

    entries = [
        LedgerEntryOut(
            item_name="घर का आम अचार (Mango Pickle 500g)",
            category="sale",
            quantity=14,
            unit="jars",
            amount_inr=1960,
            entry_date=today_iso,
        ),
        LedgerEntryOut(
            item_name="सरसों तेल व मसाला (Mustard Oil & Spices)",
            category="expense",
            quantity=5,
            unit="kg",
            amount_inr=760,
            entry_date=today_iso,
        ),
        LedgerEntryOut(
            item_name="कांच की बोतलें (Glass Jars Stock)",
            category="inventory",
            quantity=40,
            unit="pcs",
            amount_inr=800,
            entry_date=today_iso,
        ),
    ]
    products = [
        CatalogProductOut(
            title_vernacular="माँ के हाथ का शुद्ध आम अचार",
            title_english="Homestyle Sun-Dried Mango Pickle",
            price_inr=140,
            unit_label="500g Glass Jar",
            description_vernacular="शुद्ध सरसों तेल और घर के ताज़ा मसालों से बना — बिना प्रिजर्वेटिव।",
            whatsapp_share_text=(
                "🫙 *माँ के हाथ का शुद्ध आम अचार (Homestyle Mango Pickle)*\n"
                "✅ 100% शुद्ध सरसों तेल & घर के मसाले\n"
                "📦 पैक: 500g Glass Jar — *सिर्फ ₹140*\n"
                "📲 ताज़ा बैच बुक करने के लिए अभी REPLY करें!"
            ),
        )
    ]
    eng_msg = (
        "Updated your digital khata with 3 handwritten entries (₹1,960 sales, ₹760 raw material expense) "
        "and generated your shareable WhatsApp product catalog!"
    )
    vernacular_map = {
        "hi": "आपके हाथ से लिखे खाते से ₹1,960 की बिक्री और ₹760 का खर्च जोड़ दिया गया है। आपका व्हाट्सएप प्रोडक्ट कैटलॉग भी भेजने के लिए तैयार है!",
        "ta": "உங்கள் கையெழுத்து கணக்கிலிருந்து ₹1,960 விற்பனை மற்றும் ₹760 செலவு சேர்க்கப்பட்டது. வாட்ஸ்அப் தயாரிப்பு பட்டியல் தயார்!",
        "mr": "तुमच्या हाताने लिहिलेल्या खात्यातून ₹1,960 विक्री आणि ₹760 खर्च नोंदवला आहे. तुमचे व्हॉट्सअॅप प्रॉडक्ट कॅटलॉग तयार आहे!",
        "bn": "আপনার হাতে লেখা খাতা থেকে ₹1,960 বিক্রি এবং ₹760 খরচ যোগ করা হয়েছে। আপনার হোয়াটসঅ্যাপ ক্যাটালগ শেয়ার করার জন্য তৈরি!",
        "te": "మీ చేతివ్రాత ఖాతా నుండి ₹1,960 అమ్మకాలు మరియు ₹760 ఖర్చు నమోదు చేయబడింది. మీ వాట్సాప్ క్యాటలాగ్ సిద్ధంగా ఉంది!",
    }
    return {
        "mode": "demo_fallback",
        "fallback_reason": fallback_reason,
        "entries": entries,
        "products": products,
        "reply_vernacular": vernacular_map.get(lang_cfg.code, eng_msg),
        "reply_english": eng_msg,
    }


def get_schemes_payload() -> dict[str, Any]:
    return load_schemes()
