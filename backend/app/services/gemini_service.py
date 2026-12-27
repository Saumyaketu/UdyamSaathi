"""Multimodal Gemini service + structured demo fallback for all 3 UdyamSaathi flows."""

from __future__ import annotations

import json
import math
import re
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


def _normalize_audio_mime(raw_mime: str | None) -> str:
    """Strip codec suffixes (e.g. audio/webm;codecs=opus) for cross-browser Gemini compatibility."""
    base = (raw_mime or "audio/webm").split(";", 1)[0].strip().lower()
    mapping = {
        "audio/x-m4a": "audio/mp4",
        "audio/m4a": "audio/mp4",
        "video/mp4": "audio/mp4",
        "audio/opus": "audio/ogg",
        "audio/wave": "audio/wav",
        "audio/x-wav": "audio/wav",
        "audio/mp3": "audio/mpeg",
    }
    base = mapping.get(base, base)
    if base in ("audio/webm", "audio/mp4", "audio/ogg", "audio/wav", "audio/mpeg", "audio/aac"):
        return base
    return "audio/webm"


def _generate_json_with_retry(
    client: genai.Client,
    contents: list[Any],
    *,
    temperature: float = 0.2,
) -> tuple[dict[str, Any] | None, str | None]:
    """Call Gemini with automatic fallback to gemini-2.5-flash-lite on 503/429."""
    last_exc: Exception | None = None
    models_to_try = [settings.GEMINI_MODEL]
    if settings.GEMINI_MODEL != "gemini-2.5-flash-lite":
        models_to_try.append("gemini-2.5-flash-lite")

    for model_name in models_to_try:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=contents,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=temperature,
                ),
            )
            parsed = json.loads(_strip_json_fences(response.text or "{}"))
            return parsed, None
        except Exception as exc:
            last_exc = exc
            err_text = str(exc)
            if (
                "503" not in err_text
                and "429" not in err_text
                and "UNAVAILABLE" not in err_text
                and "RESOURCE_EXHAUSTED" not in err_text
            ):
                break

    if last_exc is not None:
        err_text = str(last_exc)
        if "429" in err_text or "RESOURCE_EXHAUSTED" in err_text:
            return None, "Gemini rate limit reached (429) — switched to grounded offline fallback"
        if "503" in err_text or "UNAVAILABLE" in err_text:
            return None, "Gemini temporarily unavailable (503) — switched to grounded offline fallback"
        if "500" in err_text:
            return None, "Gemini service error (500) — switched to grounded offline fallback"
        return None, f"Gemini request error ({type(last_exc).__name__}) — switched to grounded offline fallback"
    return None, "Gemini unavailable — switched to grounded offline fallback"


_CITY_MAP: list[tuple[tuple[str, ...], str]] = [
    (("jaipur", "जयपुर", "जयपूर", "ஜெய்ப்பூ", "জয়পুর", "జైపూర్"), "Jaipur, Rajasthan"),
    (("jodhpur", "जोधपुर"), "Jodhpur, Rajasthan"),
    (("udaipur", "उदयपुर"), "Udaipur, Rajasthan"),
    (("lucknow", "लखनऊ"), "Lucknow, Uttar Pradesh"),
    (("varanasi", "banaras", "वाराणसी", "बनारस"), "Varanasi, Uttar Pradesh"),
    (("kanpur", "कानपुर"), "Kanpur, Uttar Pradesh"),
    (("gorakhpur", "गोरखपुर"), "Gorakhpur, Uttar Pradesh"),
    (("patna", "पटना"), "Patna, Bihar"),
    (("bhopal", "भोपाल"), "Bhopal, Madhya Pradesh"),
    (("indore", "इंदौर"), "Indore, Madhya Pradesh"),
    (("pune", "पुणे"), "Pune, Maharashtra"),
    (("nagpur", "नागपुर"), "Nagpur, Maharashtra"),
    (("nashik", "नाशिक"), "Nashik, Maharashtra"),
    (("mumbai", "मुंबई"), "Mumbai, Maharashtra"),
    (("delhi", "दिल्ली", "noida", "नोएडा", "gurgaon", "gurugram"), "Delhi NCR"),
    (("chennai", "சென்னை"), "Chennai, Tamil Nadu"),
    (("coimbatore", "கோவை", "கோயம்புத்தூர்"), "Coimbatore, Tamil Nadu"),
    (("madurai", "மதுரை"), "Madurai, Tamil Nadu"),
    (("kolkata", "কলকাতা"), "Kolkata, West Bengal"),
    (("siliguri", "শিলিগুড়ি"), "Siliguri, West Bengal"),
    (("hyderabad", "హైదరాబాద్"), "Hyderabad, Telangana"),
    (("vijayawada", "విజయవాడ"), "Vijayawada, Andhra Pradesh"),
    (("visakhapatnam", "vizag", "విశాఖపట్నం"), "Visakhapatnam, Andhra Pradesh"),
    (("bengaluru", "bangalore", "बेंगलुरु"), "Bengaluru, Karnataka"),
    (("ahmedabad", "अहमदाबाद"), "Ahmedabad, Gujarat"),
    (("surat", "सूरत"), "Surat, Gujarat"),
    (("guwahati", "गुवाहाटी"), "Guwahati, Assam"),
    (("bhubaneswar", "भुवनेश्वर"), "Bhubaneswar, Odisha"),
]


def _extract_city(text: str | None) -> str | None:
    raw = (text or "").strip()
    if not raw:
        return None
    low = raw.lower()
    for aliases, label in _CITY_MAP:
        if any(a in low for a in aliases):
            return label
    # Simple pattern like "in Surat" / "from Kochi"
    m = re.search(r"\b(?:in|at|from|near)\s+([A-Z][a-z]{2,18}(?:\s+[A-Z][a-z]{2,15})?)\b", raw)
    if m:
        candidate = m.group(1).strip()
        if candidate.lower() not in {"india", "rs", "inr", "my", "our", "the", "a", "home"}:
            return candidate
    return None


def _extract_capital_inr(text: str | None) -> float | None:
    raw = (text or "").strip().lower().replace(",", "")
    if not raw:
        return None
    lakh_m = re.search(r"(?:₹|rs\.?|inr)?\s*(\d+(?:\.\d+)?)\s*(?:lakh|lakhs|lac|lacs|लाख)\b", raw)
    if lakh_m:
        return max(1000.0, float(lakh_m.group(1)) * 100000.0)
    k_m = re.search(r"(?:₹|rs\.?|inr)?\s*(\d+(?:\.\d+)?)\s*k\b", raw)
    if k_m:
        return max(500.0, float(k_m.group(1)) * 1000.0)
    curr_m = re.search(r"(?:₹|rs\.?|inr)\s*(\d{4,7})\b", raw)
    if curr_m:
        return float(curr_m.group(1))
    num_m = re.search(r"\b(\d{4,7})\s*(?:rupees|rs|रुपये|रुपए|से|budget|capital|investment)\b", raw)
    if num_m:
        return float(num_m.group(1))
    return None


def _extract_demo_override_patch(
    text: str,
    current_ctx: dict[str, Any],
) -> tuple[dict[str, Any], list[str]] | None:
    """Detect simple multi-turn cost/price/unit tweaks in offline demo fallback."""
    low = text.strip().lower().replace(",", "")
    if not low or not current_ctx:
        return None

    updated = json.loads(json.dumps(current_ctx))
    changes: list[str] = []

    def _first_amount(pattern: str) -> float | None:
        m = re.search(pattern, low)
        if not m:
            return None
        try:
            return float(m.group(1))
        except (TypeError, ValueError):
            return None

    # Selling price updates (e.g. "What if I sell at ₹160?" / "price 160")
    new_price = _first_amount(
        r"(?:sell(?:ing)?\s*(?:price)?\s*(?:at|is|to|=)?|price\s*(?:is|at|to|=)?|rate\s*(?:is|at)?)\s*(?:₹|rs\.?|inr)?\s*(\d+(?:\.\d+)?)"
    )
    if new_price is not None and new_price > 0:
        updated["selling_price_inr"] = new_price
        changes.append(f"selling price → ₹{int(new_price) if new_price.is_integer() else new_price}")

    # Specific cost breakdown item updates (e.g. "Actually jar cost is ₹18, not ₹20")
    breakdown = updated.get("cost_breakdown") or []
    breakdown_updated = False
    for item in breakdown:
        if not isinstance(item, dict):
            continue
        item_label = str(item.get("item", "")).lower()
        words = [w for w in re.findall(r"[a-z]{3,}", item_label) if w not in {"and", "misc", "cost", "unit", "the"}]
        if any(w in low for w in words):
            item_val = _first_amount(
                r"(?:is|to|cost(?:s)?\s*(?:is)?|=|₹|rs\.?)\s*(?:₹|rs\.?|inr)?\s*(\d+(?:\.\d+)?)"
            )
            if item_val is not None and item_val >= 0:
                old_val = float(item.get("cost_inr", 0))
                item["cost_inr"] = item_val
                breakdown_updated = True
                changes.append(
                    f"{item.get('item')} ₹{int(old_val) if old_val.is_integer() else old_val} → ₹{int(item_val) if item_val.is_integer() else item_val}"
                )
                break

    if breakdown_updated:
        updated["variable_cost_inr"] = round(
            sum(max(0.0, float(x.get("cost_inr", 0))) for x in breakdown if isinstance(x, dict)),
            2,
        )
    else:
        # Generic direct/variable cost update
        new_var = _first_amount(
            r"(?:variable|direct|making|unit)\s*cost\s*(?:is|at|to|=)?\s*(?:₹|rs\.?|inr)?\s*(\d+(?:\.\d+)?)"
        )
        if new_var is not None and new_var >= 0:
            updated["variable_cost_inr"] = new_var
            changes.append(f"direct cost → ₹{int(new_var) if new_var.is_integer() else new_var}")

    # Monthly fixed overhead update
    new_fixed = _first_amount(
        r"(?:fixed|overhead|rent)\s*(?:cost|overhead)?\s*(?:is|at|to|=)?\s*(?:₹|rs\.?|inr)?\s*(\d+(?:\.\d+)?)"
    )
    if new_fixed is not None and new_fixed >= 0:
        updated["monthly_fixed_overhead_inr"] = new_fixed
        changes.append(f"fixed overhead → ₹{int(new_fixed):,}")

    # Target monthly units update
    new_units = _first_amount(
        r"(?:target|sell|volume)\s*(\d+)\s*(?:units|jars|packs|meals|orders|pcs|pieces)"
    )
    if new_units is not None and new_units >= 1:
        updated["target_monthly_units"] = int(new_units)
        changes.append(f"target volume → {int(new_units)} units/mo")

    # Capital override (prefer amount adjacent to capital/budget keyword so earlier ₹ values aren't misread)
    if any(k in low for k in ("capital", "budget", "investment", "पूंजी", "बजट")):
        new_cap = (
            _first_amount(
                r"(?:capital|budget|investment|पूंजी|बजट)\s*(?:is|of|at|to|=)?\s*(?:₹|rs\.?|inr)?\s*(\d+(?:\.\d+)?)"
            )
            or _first_amount(
                r"(?:₹|rs\.?|inr)\s*(\d+(?:\.\d+)?)\s*(?:capital|budget|investment|पूंजी|बजट)"
            )
            or _extract_capital_inr(text)
        )
        if new_cap is not None and new_cap > 0:
            updated["capital_inr"] = new_cap
            changes.append(f"capital → ₹{int(new_cap):,}")

    # City override
    new_city = _extract_city(text)
    if new_city and new_city != current_ctx.get("city_or_region"):
        updated["city_or_region"] = new_city
        changes.append(f"location → {new_city}")

    if not changes:
        return None
    return updated, changes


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

Audio & Hinglish handling rules:
- Voice notes may include street/kitchen/shop background noise, pauses, regional accents, or Hinglish/regional code-mixing (e.g., "Mera budget 20 hazaar hai, Pune mein boutique kholna chahti hoon"). Focus on the speaker's core business intent and ignore ambient noise.
- Convert spoken Indian number words accurately (e.g., "paanch sau" = 500, "pandra hazaar" = 15000, "dedh lakh" = 150000).
- Write "transcript" cleanly in the speaker's original language/script (or Hinglish if spoken in Hinglish).

First classify the founder's latest message into one of two intents:
1. "idea_analysis": The founder is proposing a NEW business idea, OR updating the city, capital/budget, selling price, volume, fixed overhead, or cost assumptions (e.g. "Actually jar cost is ₹18, not ₹20" or "What if I sell at ₹160?").
   - If updating the CURRENT business, KEEP all unmentioned fields from the active workspace (business_type, city_or_region, capital_inr, unit_name, monthly_fixed_overhead_inr, target_monthly_units, and other cost_breakdown items) unchanged! Update ONLY the mentioned item/price and set variable_cost_inr to the exact sum of cost_breakdown items.
   - If proposing a new business, return realistic unit economics strictly for THAT exact business (e.g., restaurant/cafe -> thali/plate/meal realism, bakery/cake -> 500g cake, pickle -> 500g jar).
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
                types.Part.from_bytes(
                    data=audio_bytes,
                    mime_type=_normalize_audio_mime(audio_mime),
                )
            )

        parsed, retry_err = _generate_json_with_retry(client, contents, temperature=0.3)
        if parsed is not None:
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
        fallback_reason = retry_err
    else:
        fallback_reason = (
            "Demo mode active (running grounded offline fallback)"
            if settings.DEMO_MODE == "true"
            else "GEMINI_API_KEY not configured (running grounded offline demo mode)"
        )

    # Deterministic grounded Demo Fallback with multi-turn override support
    override_result = (
        _extract_demo_override_patch(text, current_unit_economics)
        if text and current_unit_economics
        else None
    )
    if override_result is not None:
        patched_ctx, changes = override_result
        unit_econ = _build_unit_economics(patched_ctx)
        change_str = ", ".join(changes)
        be_label = str(unit_econ.break_even_units) if unit_econ.break_even_units is not None else "N/A"
        demo_update_replies = {
            "hi": (
                f"अपडेट कर दिया ({change_str})! अब प्रति {unit_econ.unit_name} मुनाफा ₹{int(unit_econ.contribution_margin_inr)} है, "
                f"ब्रेक-ईवन {be_label} यूनिट/महीना, और अनुमानित मासिक मुनाफा ₹{int(unit_econ.projected_monthly_profit_inr):,} है।"
            ),
            "ta": (
                f"புதுப்பிக்கப்பட்டது ({change_str})! ஒரு {unit_econ.unit_name} லாபம் ₹{int(unit_econ.contribution_margin_inr)}, "
                f"சமநிலை {be_label} யூனிட்கள்/மாதம், மதிப்பிடப்பட்ட மாத லாபம் ₹{int(unit_econ.projected_monthly_profit_inr):,}."
            ),
            "mr": (
                f"अपडेट केले ({change_str})! आता प्रति {unit_econ.unit_name} नफा ₹{int(unit_econ.contribution_margin_inr)}, "
                f"ब्रेक-ईवन {be_label} युनिट्स/महिना, आणि अंदाजे मासिक नफा ₹{int(unit_econ.projected_monthly_profit_inr):,} आहे."
            ),
            "bn": (
                f"আপডেট হয়েছে ({change_str})! এখন প্রতি {unit_econ.unit_name} লাভ ₹{int(unit_econ.contribution_margin_inr)}, "
                f"ব্রেক-ইভেন {be_label} ইউনিট/মাস, এবং আনুমানিক মাসিক লাভ ₹{int(unit_econ.projected_monthly_profit_inr):,}।"
            ),
            "te": (
                f"అప్‌డేట్ చేయబడింది ({change_str})! ఇప్పుడు ప్రతి {unit_econ.unit_name} లాభం ₹{int(unit_econ.contribution_margin_inr)}, "
                f"బ్రేక్-ఈవెన్ {be_label} యూనిట్లు/నెల, అంచనా నెలవారీ లాభం ₹{int(unit_econ.projected_monthly_profit_inr):,}."
            ),
        }
        reply_eng = (
            f"Updated your numbers ({change_str})! New margin is ₹{int(unit_econ.contribution_margin_inr)} per "
            f"{unit_econ.unit_name}, break-even is {be_label} units/month, and estimated monthly profit is "
            f"₹{int(unit_econ.projected_monthly_profit_inr):,}."
        )
        return {
            "mode": "demo_fallback",
            "fallback_reason": fallback_reason,
            "intent": "idea_analysis",
            "transcript": text or "",
            "english_summary": f"Updated {unit_econ.business_type}: {change_str}",
            "reply_vernacular": demo_update_replies.get(lang_cfg.code, reply_eng),
            "reply_english": reply_eng,
            "unit_economics": unit_econ,
        }

    fallback_benchmark = benchmark or load_benchmarks()["benchmarks"][0]
    cost_items = [
        {"item": k.replace("_", " ").title(), "cost_inr": v}
        for k, v in fallback_benchmark["cost_breakdown"].items()
    ]
    extracted_city = _extract_city(text)
    extracted_capital = _extract_capital_inr(text)
    default_capital = float(
        fallback_benchmark["typical_startup_capex_inr"]
        + fallback_benchmark["typical_working_capital_inr"]
    )
    unit_econ = _build_unit_economics(
        {
            "business_type": fallback_benchmark["business_type"],
            "city_or_region": extracted_city or "India (Tier-2/3)",
            "capital_inr": extracted_capital if extracted_capital is not None else default_capital,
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
  "redaction_boxes": [
    {{"label": "id_number", "box_2d": [720, 150, 860, 850]}}
  ],
  "reply_vernacular": "2-sentence reassuring reply in {lang_cfg.name} confirming ID details are masked safely and pre-filled Mudra/Udyam summary is ready.",
  "reply_english": "English translation of reply_vernacular"
}}
For "redaction_boxes", provide normalized [ymin, xmin, ymax, xmax] bounding boxes on a 0-1000 scale tightly enclosing sensitive ID numbers (Aadhaar/PAN digits), DOB, or QR codes on the card image.
"""
        parsed, retry_err = _generate_json_with_retry(
            client,
            [
                prompt,
                types.Part.from_bytes(
                    data=image_bytes, mime_type=image_mime or "image/jpeg"
                ),
            ],
            temperature=0.1,
        )
        if parsed is not None:
            raw_id = str(parsed.get("raw_id_number", "5432 8765 1290"))
            masked_id = mask_id_number(raw_id, str(parsed.get("doc_type", "")))
            _, hits = mask_pii_text(raw_id)
            redaction_boxes = parsed.get("redaction_boxes")
            if not isinstance(redaction_boxes, list):
                redaction_boxes = []
            extracted = ExtractedDocFields(
                holder_name=str(parsed.get("holder_name", "Sunita Sharma")),
                doc_type=str(parsed.get("doc_type", "Sample ID Card")),
                masked_id_number=masked_id,
                city_or_state=str(parsed.get("city_or_state", state)),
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
                "redaction_boxes": redaction_boxes,
                "reply_vernacular": parsed.get("reply_vernacular", ""),
                "reply_english": parsed.get("reply_english", ""),
            }
        fallback_reason = retry_err
    elif not client:
        fallback_reason = (
            "Demo mode active (running grounded offline fallback)"
            if settings.DEMO_MODE == "true"
            else "GEMINI_API_KEY not configured (running grounded offline demo mode)"
        )
    else:
        fallback_reason = "Sample mock ID used (no image uploaded)"

    # Safe synthetic mock extraction (no real Aadhaar ever used)
    sample_raw_id = "9988 7766 4321"
    masked_id = mask_id_number(sample_raw_id, "Mock Aadhaar")
    extracted_city = _extract_city(notes) or (
        f"Jaipur, {state}" if state.strip().lower() == "rajasthan" else state
    )
    extracted = ExtractedDocFields(
        holder_name="Sunita Devi (Sample)",
        doc_type="Synthetic Mock Aadhaar Card",
        masked_id_number=masked_id,
        city_or_state=extracted_city,
        business_activity=business_name or "Homemade Pickles & Masala Unit",
        pii_redacted=True,
        masked_tokens_count=1,
    )

    eng_msg = (
        f"Done! I masked your ID as {masked_id} for safety, verified Udyam Micro & PM Mudra eligibility, "
        "and prepared your bilingual Mudra/Udyam summary."
    )
    vernacular_map = {
        "hi": f"आपका पहचान नंबर सुरक्षा के लिए {masked_id} के रूप में मास्क कर दिया गया है। आपकी उद्यम माइक्रो और पीएम मुद्रा पात्रता जांचकर द्विभाषी फॉर्म तैयार कर दिया गया है।",
        "ta": f"பாதுகாப்பிற்காக உங்கள் அடையாள எண் {masked_id} என மறைக்கப்பட்டுள்ளது. உத்யம் மற்றும் பிஎம் முத்ரா தகுதி சரிபார்க்கப்பட்டு இருமொழி படிவம் தயாராக உள்ளது.",
        "mr": f"सुरक्षेसाठी तुमचा ओळख क्रमांक {masked_id} असा मास्क केला आहे. उद्यम व पीएम मुद्रा पात्रता तपासून द्विभाषिक फॉर्म तयार केला आहे.",
        "bn": f"নিরাপত্তার জন্য আপনার আইডি নম্বর {masked_id} হিসেবে মাস্ক করা হয়েছে। উদ্যম ও পিএম মুদ্রা যোগ্যতা যাচাই করে দ্বিভাষিক ফর্ম তৈরি হয়েছে।",
        "te": f"భద్రత కోసం మీ ID సంఖ్య {masked_id} గా మాస్క్ చేయబడింది. ఉద్యమ్ & పిఎం ముద్రా అర్హత తనిఖీ చేసి ద్విభాషా ఫారం సిద్ధం చేసాము.",
    }
    return {
        "mode": "demo_fallback",
        "fallback_reason": fallback_reason,
        "extracted": extracted,
        "redaction_boxes": [],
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

Handwritten Khata extraction rules:
- Photos may have messy handwriting, slanted framing, mixed Hindi/regional script + English words, Devanagari/regional digits, and symbols like ₹, Rs., /-, x, pcs, pkt, kg, baki, udhaar, jama, kharch.
- Extract ONLY individual line items (sales, expenses, or inventory). Do NOT extract grand total / summary lines (e.g., "Total", "Grand Total", "कुल योग", "टोटल") as separate rows, otherwise cashflow totals will be double-counted!
- Ignore crossed-out or scribbled-over entries.
- Map customer sales / baki / udhaar given to "sale", raw material / packaging / transport / labor costs to "expense", and stock counts on hand to "inventory".
- Always generate at least 1 shareable WhatsApp product catalog card based on the main product sold or noted.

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
        parsed, retry_err = _generate_json_with_retry(client, contents, temperature=0.2)
        if parsed is not None:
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
        fallback_reason = retry_err or "Could not extract structured rows from input"
    elif not client:
        fallback_reason = (
            "Demo mode active (running grounded offline fallback)"
            if settings.DEMO_MODE == "true"
            else "GEMINI_API_KEY not configured (running grounded offline demo mode)"
        )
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


def run_flow3_message_draft(
    *,
    language_code: str,
    draft_type: str,
    context_text: str | None = None,
    audio_bytes: bytes | None = None,
    audio_mime: str = "audio/webm",
    product_title: str | None = None,
    price_inr: float | None = None,
) -> dict[str, Any]:
    """Generate polite customer follow-up, supplier negotiation, or payment reminder WhatsApp draft."""
    lang_cfg = get_language_config(language_code)
    norm_type = (
        draft_type
        if draft_type in ("customer_followup", "supplier_negotiation", "payment_reminder")
        else "customer_followup"
    )
    client = _get_client()
    fallback_reason: str | None = None

    if client:
        purpose_map = {
            "customer_followup": "a warm, polite WhatsApp message following up with a repeat/interested customer to confirm a fresh order",
            "supplier_negotiation": "a respectful, firm WhatsApp message negotiating a better wholesale rate for bulk raw materials/packaging with a local supplier",
            "payment_reminder": "a gentle, relationship-preserving WhatsApp reminder for a pending khata/udhaar balance",
        }
        prompt = f"""
Write {purpose_map[norm_type]} for a small Indian micro-entrepreneur.
Target language for 'draft_vernacular': {lang_cfg.name} ({lang_cfg.native_name}).
Keep it short (3-4 lines), friendly, WhatsApp-ready (light tasteful emojis ok), and culturally respectful (ji / namaste).
Product context: {product_title or "handmade local products"} (price ₹{int(price_inr) if price_inr else "as discussed"}).
Founder note / voice context: {context_text or "(see audio if attached)"}

Return ONLY valid JSON:
{{
  "draft_vernacular": "Ready-to-send WhatsApp message in {lang_cfg.name}",
  "draft_english": "Accurate English translation of draft_vernacular"
}}
"""
        contents: list[Any] = [prompt]
        if audio_bytes:
            contents.append(
                types.Part.from_bytes(
                    data=audio_bytes,
                    mime_type=_normalize_audio_mime(audio_mime),
                )
            )
        parsed, retry_err = _generate_json_with_retry(client, contents, temperature=0.4)
        if parsed and parsed.get("draft_vernacular"):
            return {
                "mode": "gemini_live",
                "fallback_reason": None,
                "draft_type": norm_type,
                "draft_vernacular": str(parsed["draft_vernacular"]),
                "draft_english": str(parsed.get("draft_english", "")),
            }
        fallback_reason = retry_err
    else:
        fallback_reason = (
            "Demo mode active (running grounded offline fallback)"
            if settings.DEMO_MODE == "true"
            else "GEMINI_API_KEY not configured (running grounded offline demo mode)"
        )

    prod = product_title or "ताज़ा घर का बना अचार"
    price_tag = f"₹{int(price_inr)}" if price_inr else "₹140"
    note_line = f" ({context_text.strip()})" if context_text and context_text.strip() else ""

    templates: dict[str, dict[str, str]] = {
        "customer_followup": {
            "hi": f"नमस्ते जी! 🙏 आशा है आप स्वस्थ होंगे। हमारा ताज़ा बैच ({prod}, {price_tag}) तैयार है{note_line}। क्या इस हफ्ते आपके लिए पैक अलग रख दें? रिप्लाई कर दें, हम समय पर पहुंचा देंगे। धन्यवाद! 😊",
            "ta": f"வணக்கம்! 🙏 எங்கள் புதிய {prod} ({price_tag}) தயாராக உள்ளது{note_line}. இந்த வாரம் உங்களுக்கு ஒன்று எடுத்து வைக்கட்டுமா? பதில் அனுப்புங்கள், நன்றி! 😊",
            "mr": f"नमस्कार जी! 🙏 आमचा ताजा बॅच ({prod}, {price_tag}) तयार आहे{note_line}. या आठवड्यात तुमच्यासाठी पॅक ठेवायचा का? कृपया रिप्लाय करा. धन्यवाद! 😊",
            "bn": f"নমস্কার! 🙏 আমাদের নতুন ব্যাচ ({prod}, {price_tag}) তৈরি আছে{note_line}। এই সপ্তাহে আপনার জন্য আলাদা করে রাখব কি? রিপ্লাই করলে পৌঁছে দেব। ধন্যবাদ! 😊",
            "te": f"నమస్కారం! 🙏 మా తాజా బ్యాచ్ ({prod}, {price_tag}) సిద్ధంగా ఉంది{note_line}. ఈ వారం మీ కోసం పక్కన పెట్టమంటారా? రిప్లై చేయండి. ధన్యవాదాలు! 😊",
            "en": f"Namaste! 🙏 Hope you're doing well. Our fresh batch of {product_title or 'handmade products'} ({price_tag}) is ready{note_line}. Would you like me to reserve a pack for you this week? Just reply and we'll arrange delivery. Thank you! 😊",
        },
        "supplier_negotiation": {
            "hi": f"नमस्ते भैया/जी! 🙏 हम आपसे नियमित रूप से सामान लेते हैं। अगले ऑर्डर के लिए थोक मात्रा बढ़ाना चाहते हैं{note_line}। क्या आप प्रति यूनिट थोड़ा बेहतर दाम दे पाएंगे ताकि हम लंबी साझेदारी जारी रख सकें? धन्यवाद!",
            "ta": f"வணக்கம்! 🙏 நாங்கள் தொடர்ந்து உங்களிடம் பொருட்கள் வாங்கி வருகிறோம். அடுத்த ஆர்டரில் அதிக அளவு தேவை{note_line}. நீண்டகால ஒத்துழைப்புக்காக சிறந்த மொத்த விலை தர முடியுமா? நன்றி!",
            "mr": f"नमस्कार जी! 🙏 आम्ही तुमच्याकडून नियमित माल घेतो. पुढच्या ऑर्डरसाठी जास्त प्रमाणात माल हवा आहे{note_line}. दीर्घकालीन सहकार्यासाठी थोडा चांगला घाऊक दर मिळू शकेल का? धन्यवाद!",
            "bn": f"নমস্কার দাদা/দিদি! 🙏 আমরা নিয়মিত আপনার কাছ থেকে মাল নিই। পরের অর্ডারে বেশি পরিমাণে নিতে চাই{note_line}। দীর্ঘমেয়াদী সম্পর্কের জন্য পাইকারি দরে একটু ছাড় দেওয়া যাবে কি? ধন্যবাদ!",
            "te": f"నమస్కారం! 🙏 మేము మీ వద్ద క్రమం తప్పకుండా సరుకు తీసుకుంటాము. తదుపరి ఆర్డర్‌లో పెద్ద మొత్తంలో కావాలి{note_line}. దీర్ఘకాల సహకారం కోసం మెరుగైన హోల్‌సేల్ ధర ఇవ్వగలరా? ధన్యవాదాలు!",
            "en": f"Namaste! 🙏 We buy from you regularly and plan to increase our next bulk order{note_line}. Could you offer a slightly better wholesale rate so we can continue a long-term partnership? Thank you!",
        },
        "payment_reminder": {
            "hi": f"नमस्ते जी! 🙏 छोटा सा विनम्र रिमाइंडर — खाते में पिछला बकाया{note_line or f' ({price_tag})'} बाकी है। सुविधा अनुसार UPI/कैश से क्लियर कर देंगे तो कच्चे माल की तैयारी में बहुत मदद मिलेगी। धन्यवाद! 😊",
            "ta": f"வணக்கம்! 🙏 ஒரு அன்பான நினைவூட்டல் — கணக்கில் நிலுவைத் தொகை{note_line or f' ({price_tag})'} உள்ளது. வசதிக்கேற்ப UPI/ரொக்கம் மூலம் செலுத்தினால் மிகவும் உதவியாக இருக்கும். நன்றி! 😊",
            "mr": f"नमस्कार जी! 🙏 एक नम्र आठवण — खात्यावर मागील बाकी{note_line or f' ({price_tag})'} आहे. सोयीप्रमाणे UPI/रोखीने जमा केल्यास पुढच्या तयारीसाठी खूप मदत होईल. धन्यवाद! 😊",
            "bn": f"নমস্কার! 🙏 একটি বিনম্র স্মরণ — খাতায় আগের বকেয়া{note_line or f' ({price_tag})'} বাকি আছে। সুবিধামতো UPI/নগদে পরিশোধ করলে খুব উপকার হয়। ধন্যবাদ! 😊",
            "te": f"నమస్కారం! 🙏 ఒక చిన్న వినయపూర్వక గుర్తు — ఖాతాలో పెండింగ్ మొత్తం{note_line or f' ({price_tag})'} ఉంది. మీ వీలును బట్టి UPI/నగదు ద్వారా పంపితే చాలా సహాయంగా ఉంటుంది. ధన్యవాదాలు! 😊",
            "en": f"Namaste! 🙏 A gentle reminder regarding the pending khata balance{note_line or f' ({price_tag})'}. Whenever convenient, please clear via UPI or cash — it really helps with our next batch of supplies. Thank you! 😊",
        },
    }
    pack = templates[norm_type]
    return {
        "mode": "demo_fallback",
        "fallback_reason": fallback_reason,
        "draft_type": norm_type,
        "draft_vernacular": pack.get(lang_cfg.code, pack["en"]),
        "draft_english": pack["en"],
    }


def get_schemes_payload() -> dict[str, Any]:
    return load_schemes()
