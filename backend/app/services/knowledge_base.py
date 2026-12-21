"""Grounded Indian MSME, PM Mudra, and GST knowledge retrieval."""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from app.config import settings
from app.schemas import EligibilityAssessment


@lru_cache(maxsize=1)
def load_schemes() -> dict[str, Any]:
    with open(settings.DATA_DIR / "schemes.json", "r", encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def load_benchmarks() -> dict[str, Any]:
    with open(settings.DATA_DIR / "benchmarks.json", "r", encoding="utf-8") as f:
        return json.load(f)


def match_benchmark(query_text: str) -> dict[str, Any] | None:
    """Find the closest micro-business benchmark based on bilingual keyword overlap, or None if no match."""
    cleaned = (query_text or "").strip().lower()
    if not cleaned:
        return None
    data = load_benchmarks()
    benchmarks: list[dict[str, Any]] = data.get("benchmarks", [])

    best_match: dict[str, Any] | None = None
    best_score = 0
    for item in benchmarks:
        score = sum(1 for kw in item.get("keywords", []) if kw.lower() in cleaned)
        if score > best_score:
            best_score = score
            best_match = item
    return best_match


def recommend_mudra_tier(amount_inr: float) -> tuple[str, str]:
    """Determine official PM Mudra tier from requested capital/loan amount."""
    schemes = load_schemes()
    categories = schemes["pm_mudra_yojana"]["categories"]
    amt = max(0.0, float(amount_inr))
    for cat in categories:
        if amt <= cat["max_inr"]:
            return cat["name"], cat["range_label"]
    return "Stand-Up India / Commercial Term Loan", "Above ₹20 Lakh"


FOOD_BUSINESS_KEYWORDS = (
    "food", "pickle", "achar", "achaar", "papad", "masala", "spice", "jam",
    "tiffin", "dabba", "catering", "meal", "lunch", "bakery", "cake", "bake",
    "sweet", "mithai", "snack", "namkeen", "chai", "tea", "coffee", "cafe",
    "restaurant", "dhaba", "kitchen", "dairy", "milk", "paneer", "ghee", "honey",
    "अचार", "पापड़", "मसाला", "टिफिन", "खाना", "नाश्ता", "बेकरी", "केक", "मिठाई",
    "दूध", "डेयरी", "चाय", "रसोई", "खानावळ", "ஊறுகாய்", "உணவு", "தேநீர்",
    "আচার", "খাবার", "মিষ্টি", "ఊరగాయ", "ఆహారం", "టిఫిన్",
)


def is_food_business(business_activity: str) -> bool:
    """Return True if the business activity appears to involve food or beverages."""
    text = (business_activity or "").strip().lower()
    if not text:
        return False
    return any(kw in text for kw in FOOD_BUSINESS_KEYWORDS)


LOCALIZED_CHECKLISTS: dict[str, dict[str, object]] = {
    "hi": {
        "docs": [
            "आधार कार्ड (मोबाइल नंबर से लिंक)",
            "पैन कार्ड (PAN)",
            "बैंक पासबुक / 6 महीने का स्टेटमेंट",
            "पासपोर्ट साइज फोटो और व्यवसाय का पता प्रमाण",
            "सामान्य मशीन/कच्चे माल का कोटेशन (मुद्रा ऋण हेतु)",
        ],
        "bank_steps": [
            "udyamregistration.gov.in पर निःशुल्क उद्यम पंजीकरण पूरा करें",
            "jansamarth.in पर PM मुद्रा योजना चुनें और पात्रता जांचें",
            "नजदीकी बैंक शाखा या SHG/CSC केंद्र पर इस सारांश के साथ आवेदन करें",
            "लेनदेन का डिजिटल खाता (Khata) रखें ताकि भविष्य में किश्त/क्रेडिट आसान हो",
        ],
        "fssai_food": "खाद्य व्यवसाय नोट: पैक्ड/घर के खाने की बिक्री के लिए ₹100/वर्ष का FSSAI बेसिक पंजीकरण (foscos.fssai.gov.in) लें।",
        "fssai_nonfood": "यह गैर-खाद्य व्यवसाय है — सामान्यतः FSSAI की आवश्यकता नहीं है। आवश्यकता होने पर स्थानीय नगर निकाय/शॉप एक्ट देखें।",
        "gst_tip": "यदि बिक्री अंतर-राज्यीय (inter-state) या ऑनलाइन मार्केटप्लेस पर नहीं है, तो सीमा से नीचे GST वैकल्पिक है।",
    },
    "ta": {
        "docs": [
            "ஆதார் அட்டை (மொபைல் எண்ணுடன் இணைக்கப்பட்டது)",
            "பான் அட்டை (PAN)",
            "வங்கி பாஸ்புக் / 6 மாத கணக்கு அறிக்கை",
            "பாஸ்போர்ட் அளவு புகைப்படம் மற்றும் முகவரி சான்று",
            "இயந்திரம் / மூலப்பொருள் விலைப்பட்டியல் (முத்ரா கடனுக்கு)",
        ],
        "bank_steps": [
            "udyamregistration.gov.in இல் இலவச உத்யம் பதிவை முடிக்கவும்",
            "jansamarth.in தளத்தில் PM முத்ரா திட்ட தகுதியை சரிபார்க்கவும்",
            "இந்த சுருக்கத்துடன் அருகிலுள்ள வங்கி கிளை / SHG / CSC மையத்தை அணுகவும்",
            "தினசரி டிஜிட்டல் கணக்கு (Khata) பராமரிக்கவும்",
        ],
        "fssai_food": "உணவுத் தொழில் குறிப்பு: உணவு/ஊறுகாய் விற்பனைக்கு ₹100/ஆண்டு FSSAI அடிப்படை பதிவு (foscos.fssai.gov.in) அவசியம்.",
        "fssai_nonfood": "இது உணவு சாரா தொழில் — பொதுவாக FSSAI தேவையில்லை.",
        "gst_tip": "மாநிலத்திற்குள் வரம்பிற்கு கீழ் GST கட்டாயமில்லை; இணைய/பிற மாநில விற்பனைக்கு GST அவசியம்.",
    },
    "mr": {
        "docs": [
            "आधार कार्ड (मोबाईल लिंक केलेले)",
            "पॅन कार्ड (PAN)",
            "बँक पासबुक / 6 महिन्यांचे स्टेटमेंट",
            "पासपोर्ट साइज फोटो आणि व्यवसायाचा पत्ता पुरावा",
            "मशीनरी/कच्च्या मालाचे कोटेशन (मुद्रा कर्जासाठी)",
        ],
        "bank_steps": [
            "udyamregistration.gov.in वर मोफत उद्यम नोंदणी पूर्ण करा",
            "jansamarth.in वर PM मुद्रा कर्जाची पात्रता तपासा",
            "जवळच्या बँक शाखेत किंवा बचत गट/CSC केंद्रात या सारांशासह अर्ज करा",
            "दररोज डिजिटल खाते (Khata) ठेवा",
        ],
        "fssai_food": "अन्न व्यवसाय सूचना: घरगुती/पॅकेज्ड खाद्यपदार्थांसाठी ₹100/वर्ष FSSAI बेसिक नोंदणी (foscos.fssai.gov.in) आवश्यक आहे.",
        "fssai_nonfood": "हा अन्न-व्यतिरिक्त व्यवसाय आहे — साधारणपणे FSSAI आवश्यक नाही.",
        "gst_tip": "राज्यांतर्गत मर्यादेखाली GST ऐच्छिक आहे; आंतरराज्यीय/ऑनलाइन विक्रीसाठी GST आवश्यक.",
    },
    "bn": {
        "docs": [
            "আধার কার্ড (মোবাইল নম্বর লিংক করা)",
            "প্যান কার্ড (PAN)",
            "ব্যাংক পাসবুক / ৬ মাসের স্টেটমেন্ট",
            "পাসপোর্ট সাইজ ছবি ও ব্যবসার ঠিকানার প্রমাণ",
            "যন্ত্রপাতি/কাঁচামালের কোটেশন (মুদ্রা ঋণের জন্য)",
        ],
        "bank_steps": [
            "udyamregistration.gov.in পোর্টালে বিনামূল্যে উদ্যম নিবন্ধন সম্পন্ন করুন",
            "jansamarth.in পোর্টালে PM মুদ্রা ঋণের যোগ্যতা যাচাই করুন",
            "নিকটস্থ ব্যাংক শাখা বা SHG/CSC কেন্দ্রে এই সারাংশসহ আবেদন করুন",
            "প্রতিদিনের ডিজিটাল খাতা সংরক্ষণ করুন",
        ],
        "fssai_food": "খাদ্য ব্যবসা নোট: প্যাকড/বাড়ির খাবার বিক্রির জন্য ₹100/বছর FSSAI বেসিক রেজিস্ট্রেশন (foscos.fssai.gov.in) নিন।",
        "fssai_nonfood": "এটি অ-খাদ্য ব্যবসা — সাধারণত FSSAI প্রয়োজন নেই।",
        "gst_tip": "রাজ্যের ভেতরে সীমার নিচে GST ঐচ্ছিক; আন্তঃরাজ্য/অনলাইন বিক্রিতে GST বাধ্যতামূলক।",
    },
    "te": {
        "docs": [
            "ఆధార్ కార్డు (మొబైల్ నంబర్‌తో లింక్)",
            "పాన్ కార్డు (PAN)",
            "బ్యాంకు పాస్‌బుక్ / 6 నెలల స్టేట్‌మెంట్",
            "పాస్‌పోర్ట్ సైజు ఫోటో & వ్యాపార చిరునామా రుజువు",
            "యంత్రం / ముడిసరుకు కొటేషన్ (ముద్రా రుణం కోసం)",
        ],
        "bank_steps": [
            "udyamregistration.gov.in లో ఉచిత ఉద్యమ్ నమోదు పూర్తి చేయండి",
            "jansamarth.in లో PM ముద్రా రుణ అర్హతను తనిఖీ చేయండి",
            "సమీప బ్యాంకు శాఖ లేదా SHG/CSC కేంద్రంలో ఈ సారాంశంతో దరఖాస్తు చేయండి",
            "రోజువారీ డిజిటల్ ఖాతాను నిర్వహించండి",
        ],
        "fssai_food": "ఆహార వ్యాపార గమనిక: ఆహార/ఊరగాయల అమ్మకాలకు ₹100/సంవత్సరం FSSAI బేసిక్ రిజిస్ట్రేషన్ (foscos.fssai.gov.in) అవసరం.",
        "fssai_nonfood": "ఇది ఆహారేతర వ్యాపారం — సాధారణంగా FSSAI అవసరం లేదు.",
        "gst_tip": "రాష్ట్రం లోపల పరిమితి కంటే తక్కువ ఉంటే GST ఐచ్ఛికం; అంతర్రాష్ట్ర/ఆన్‌లైన్ అమ్మకాలకు అవసరం.",
    },
    "en": {
        "docs": [
            "Aadhaar Card (linked to active mobile number for OTP)",
            "PAN Card (business/applicant)",
            "Bank Passbook / last 6 months statement",
            "Passport-size photo & business address proof",
            "Simple machinery / raw-material quotation (for Mudra loan)",
        ],
        "bank_steps": [
            "Complete free Udyam Registration on udyamregistration.gov.in",
            "Check PM Mudra eligibility & apply online on jansamarth.in",
            "Visit your nearest bank branch / SHG / CSC with this pre-fill summary",
            "Maintain a simple digital Khata (daily ledger) to build credit readiness",
        ],
        "fssai_food": "Food Business Note: Obtain FSSAI Basic Registration (₹100/year at foscos.fssai.gov.in) for selling food, pickles, or tiffins (turnover < ₹12L/yr).",
        "fssai_nonfood": "Non-food activity detected — FSSAI registration is typically not required (check local Shop & Establishment rules if applicable).",
        "gst_tip": "GST stays optional below threshold for intra-state supply; mandatory for inter-state goods or e-commerce marketplace selling.",
    },
}


def evaluate_eligibility(
    *,
    annual_turnover_inr: float,
    loan_amount_inr: float,
    state: str = "Rajasthan",
    supply_type: str = "goods",
    language_code: str = "en",
    business_activity: str = "",
) -> EligibilityAssessment:
    """Evaluate Udyam, PM Mudra, and GST rules strictly from verified schemes.json."""
    schemes = load_schemes()
    udyam = schemes["udyam_msme_classification"]
    gst = schemes["gst_thresholds"]
    norm_supply = "services" if (supply_type or "").strip().lower() == "services" else "goods"
    lang_key = (language_code or "en").strip().lower()
    checklist_pack = LOCALIZED_CHECKLISTS.get(lang_key, LOCALIZED_CHECKLISTS["en"])

    # Udyam category based on April 1, 2025 limits
    udyam_tier = udyam["tiers"][0]
    for tier in udyam["tiers"]:
        if annual_turnover_inr <= tier["max_turnover_inr"]:
            udyam_tier = tier
            break
    else:
        udyam_tier = udyam["tiers"][-1]

    # Mudra tier
    mudra_name, mudra_range = recommend_mudra_tier(loan_amount_inr)

    # GST threshold evaluation
    norm_state = (state or "").strip().lower()
    special_goods_states = {s.lower() for s in gst["goods_only_special_states"]}
    special_svc_states = {s.lower() for s in gst["services_special_states"]}

    if norm_supply == "services":
        threshold_inr = (
            gst["services_special_states_inr"]
            if norm_state in special_svc_states
            else gst["services_or_mixed_standard_inr"]
        )
        threshold_label = (
            "₹10 Lakh (Special Category State — Services)"
            if norm_state in special_svc_states
            else f"{gst['services_or_mixed_standard_label']} (Services / Mixed)"
        )
    else:
        threshold_inr = (
            gst["goods_only_special_states_inr"]
            if norm_state in special_goods_states
            else gst["goods_only_standard_inr"]
        )
        threshold_label = (
            "₹20 Lakh (Specified State — Goods)"
            if norm_state in special_goods_states
            else f"{gst['goods_only_standard_label']} (Goods)"
        )

    if annual_turnover_inr < threshold_inr:
        gst_status = (
            f"Not mandatory yet at ₹{int(annual_turnover_inr):,}/yr "
            f"(exempt below {threshold_label} for intra-state supply; voluntary registration optional)."
        )
    else:
        gst_status = (
            f"Registration required — estimated turnover ₹{int(annual_turnover_inr):,}/yr "
            f"meets/exceeds {threshold_label}."
        )

    food_flag = is_food_business(business_activity) if business_activity else False
    fssai_note = str(
        checklist_pack["fssai_food"] if food_flag else checklist_pack["fssai_nonfood"]
    )
    doc_list = [str(item) for item in checklist_pack["docs"]]  # type: ignore[index]
    bank_steps = [
        str(item).replace("PM Mudra", f"PM Mudra ({mudra_name})").replace("PM मुद्रा", f"PM मुद्रा ({mudra_name})")
        for item in checklist_pack["bank_steps"]  # type: ignore[index]
    ]
    combined_steps = list(bank_steps)
    combined_steps.append(fssai_note)
    combined_steps.append(str(checklist_pack["gst_tip"]))

    return EligibilityAssessment(
        udyam_category=f"{udyam_tier['category']} Enterprise",
        udyam_rule_summary=(
            f"Eligible under MSME {udyam_tier['category']} tier "
            f"(Investment {udyam_tier['max_investment_label']}, Turnover {udyam_tier['max_turnover_label']}; "
            f"free registration at udyamregistration.gov.in)."
        ),
        mudra_category=f"PMMY {mudra_name}",
        mudra_limit_label=mudra_range,
        mudra_collateral_required=False,
        supply_type=norm_supply,  # type: ignore[arg-type]
        gst_status=gst_status,
        gst_threshold_label=threshold_label,
        fssai_note=fssai_note,
        document_checklist=doc_list,
        bank_steps=bank_steps,
        recommended_next_steps=combined_steps,
        citations=schemes["metadata"]["sources"],
    )
