"""Bilingual HTML & PDF generator for Udyam Registration & PM Mudra Loan summary."""

from __future__ import annotations

import html
import os
import shutil
import subprocess
import uuid
from datetime import datetime
from pathlib import Path

from app.config import get_language_config, settings
from app.schemas import EligibilityAssessment, ExtractedDocFields

LOCALIZED_SECTION_LABELS: dict[str, dict[str, str]] = {
    "hi": {
        "applicant": "आवेदक का विवरण (Applicant Details)",
        "name": "नाम / Name",
        "doc_type": "पहचान दस्तावेज़ / ID Document",
        "masked_id": "मास्क किया गया नंबर / Masked ID (PII Protected)",
        "location": "शहर व राज्य / City & State",
        "activity": "व्यवसाय / Business Activity",
        "supply": "व्यवसाय प्रकार / GST Supply Type",
        "schemes": "पात्रता एवं योजना अनुशंसा (Scheme Eligibility)",
        "udyam": "उद्यम श्रेणी / Udyam Category",
        "mudra": "पीएम मुद्रा श्रेणी / PM Mudra Tier",
        "gst": "जीएसटी स्थिति / GST Threshold Status",
        "docs": "ज़रूरी दस्तावेज़ चेकलिस्ट (Document Checklist)",
        "steps": "बैंक व JanSamarth कदम (Application Steps)",
        "fssai": "खाद्य सुरक्षा / लाइसेंस नोट (FSSAI Note)",
        "print_btn": "PDF के रूप में प्रिंट / सेव करें (Print / Save PDF)",
        "footer": "उद्यमसाथी द्वारा जनित • संवेदनशील आधार/पैन अंक गोपनीयता हेतु मास्क किए गए हैं।",
        "disclaimer": "केवल मार्गदर्शन हेतु — यह आधिकारिक वित्तीय, कानूनी या कर सलाह नहीं है। अंतिम पात्रता की पुष्टि केवल udyamregistration.gov.in, jansamarth.in और gst.gov.in पर करें।",
    },
    "ta": {
        "applicant": "விண்ணப்பதாரர் விவரம் (Applicant Details)",
        "name": "பெயர் / Name",
        "doc_type": "அடையாள ஆவணம் / ID Document",
        "masked_id": "மறைக்கப்பட்ட எண் / Masked ID (PII Protected)",
        "location": "நகரம் & மாநிலம் / City & State",
        "activity": "தொழில் / Business Activity",
        "supply": "வணிக வகை / GST Supply Type",
        "schemes": "தகுதி மற்றும் திட்ட பரிந்துரை (Scheme Eligibility)",
        "udyam": "உத்யம் பிரிவு / Udyam Category",
        "mudra": "பிஎம் முத்ரா நிலை / PM Mudra Tier",
        "gst": "ஜிஎஸ்டி நிலை / GST Threshold Status",
        "docs": "தேவையான ஆவணங்கள் (Document Checklist)",
        "steps": "வங்கி & JanSamarth படிகள் (Application Steps)",
        "fssai": "உணவுப் பாதுகாப்பு குறிப்பு (FSSAI Note)",
        "print_btn": "PDF ஆக அச்சிடுக / சேமிக்க (Print / Save PDF)",
        "footer": "UdyamSaathi மூலம் உருவாக்கப்பட்டது • தனிநபர் எண்கள் பாதுகாப்பாக மறைக்கப்பட்டுள்ளன.",
        "disclaimer": "வழிகாட்டலுக்கு மட்டுமே — இது அதிகாரப்பூர்வ நிதி, சட்ட அல்லது வரி ஆலோசனை அல்ல. இறுதி தகுதியை udyamregistration.gov.in, jansamarth.in, gst.gov.in ஆகிய தளங்களில் சரிபார்க்கவும்.",
    },
    "mr": {
        "applicant": "अर्जदाराचा तपशील (Applicant Details)",
        "name": "नाव / Name",
        "doc_type": "ओळखपत्र / ID Document",
        "masked_id": "मास्क केलेला क्रमांक / Masked ID (PII Protected)",
        "location": "शहर व राज्य / City & State",
        "activity": "व्यवसाय / Business Activity",
        "supply": "व्यवसाय प्रकार / GST Supply Type",
        "schemes": "पात्रता व योजना शिफारस (Scheme Eligibility)",
        "udyam": "उद्यम श्रेणी / Udyam Category",
        "mudra": "पीएम मुद्रा टप्पा / PM Mudra Tier",
        "gst": "जीएसटी स्थिती / GST Threshold Status",
        "docs": "आवश्यक कागदपत्रे यादी (Document Checklist)",
        "steps": "बँक व JanSamarth टप्पे (Application Steps)",
        "fssai": "अन्न सुरक्षा नोंद (FSSAI Note)",
        "print_btn": "PDF म्हणून प्रिंट / सेव्ह करा (Print / Save PDF)",
        "footer": "UdyamSaathi द्वारे तयार • गोपनीयतेसाठी आधार/पॅन क्रमांक मास्क केले आहेत.",
        "disclaimer": "फक्त मार्गदर्शनासाठी — हा अधिकृत आर्थिक, कायदेशीर किंवा कर सल्ला नाही. अंतिम पात्रता udyamregistration.gov.in, jansamarth.in आणि gst.gov.in वर तपासा.",
    },
    "bn": {
        "applicant": "আবেদনকারীর বিবরণ (Applicant Details)",
        "name": "নাম / Name",
        "doc_type": "পরিচয়পত্র / ID Document",
        "masked_id": "মাস্ক করা নম্বর / Masked ID (PII Protected)",
        "location": "শহর ও রাজ্য / City & State",
        "activity": "ব্যবসা / Business Activity",
        "supply": "ব্যবসার ধরন / GST Supply Type",
        "schemes": "যোগ্যতা ও প্রকল্প সুপারিশ (Scheme Eligibility)",
        "udyam": "উদ্যম শ্রেণি / Udyam Category",
        "mudra": "পিএম মুদ্রা স্তর / PM Mudra Tier",
        "gst": "জিএসটি অবস্থান / GST Threshold Status",
        "docs": "প্রয়োজনীয় নথির তালিকা (Document Checklist)",
        "steps": "ব্যাংক ও JanSamarth ধাপসমূহ (Application Steps)",
        "fssai": "খাদ্য সুরক্ষা নোট (FSSAI Note)",
        "print_btn": "PDF হিসাবে প্রিন্ট / সেভ করুন (Print / Save PDF)",
        "footer": "UdyamSaathi দ্বারা প্রস্তুত • গোপনীয়তার জন্য আইডি নম্বর মাস্ক করা হয়েছে।",
        "disclaimer": "শুধুমাত্র নির্দেশনার জন্য — এটি কোনো সরকারি আর্থিক, আইনি বা কর পরামর্শ নয়। চূড়ান্ত যোগ্যতা udyamregistration.gov.in, jansamarth.in এবং gst.gov.in-এ যাচাই করুন।",
    },
    "te": {
        "applicant": "దరఖాస్తుదారు వివరాలు (Applicant Details)",
        "name": "పేరు / Name",
        "doc_type": "గుర్తింపు పత్రం / ID Document",
        "masked_id": "మాస్క్ చేసిన సంఖ్య / Masked ID (PII Protected)",
        "location": "నగరం & రాష్ట్రం / City & State",
        "activity": "వ్యాపారం / Business Activity",
        "supply": "వ్యాపార రకం / GST Supply Type",
        "schemes": "అర్హత & పథకం సూచనలు (Scheme Eligibility)",
        "udyam": "ఉద్యమ్ వర్గం / Udyam Category",
        "mudra": "పిఎం ముద్రా స్థాయి / PM Mudra Tier",
        "gst": "జిఎస్టీ స్థితి / GST Threshold Status",
        "docs": "అవసరమైన పత్రాల జాబితా (Document Checklist)",
        "steps": "బ్యాంకు & JanSamarth దశలు (Application Steps)",
        "fssai": "ఆహార భద్రతా గమనిక (FSSAI Note)",
        "print_btn": "PDF గా ప్రింట్ / సేవ్ చేయండి (Print / Save PDF)",
        "footer": "UdyamSaathi ద్వారా రూపొందించబడింది • గోప్యత కోసం ID సంఖ్యలు మాస్క్ చేయబడ్డాయి.",
        "disclaimer": "మార్గదర్శనం కోసం మాత్రమే — ఇది అధికారిక ఆర్థిక, చట్టపరమైన లేదా పన్ను సలహా కాదు. తుది అర్హతను udyamregistration.gov.in, jansamarth.in మరియు gst.gov.in లో నిర్ధారించుకోండి.",
    },
    "en": {
        "applicant": "Applicant Details",
        "name": "Applicant Name",
        "doc_type": "ID Document Type",
        "masked_id": "Masked ID Number (PII Protected)",
        "location": "City & State",
        "activity": "Proposed Business Activity",
        "supply": "Supply Type (GST Basis)",
        "schemes": "Scheme Eligibility & Pre-Fill Summary",
        "udyam": "Udyam MSME Category",
        "mudra": "PM Mudra Loan Tier",
        "gst": "GST Threshold Status",
        "docs": "Document Checklist",
        "steps": "Bank & JanSamarth Application Steps",
        "fssai": "License / FSSAI Note",
        "print_btn": "Print / Save as PDF",
        "footer": "Generated by UdyamSaathi • Sensitive Aadhaar/PAN digits are masked for privacy.",
        "disclaimer": "Non-advisory guidance draft only — not official financial, legal, or tax advice. Verify final eligibility on udyamregistration.gov.in, jansamarth.in, and gst.gov.in.",
    },
}


def find_headless_browser() -> str | None:
    """Locate Edge, Chrome, or Chromium executable across Windows and Linux."""
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
        "/usr/bin/google-chrome",
        shutil.which("msedge") or "",
        shutil.which("google-chrome") or "",
        shutil.which("chromium") or "",
        shutil.which("chromium-browser") or "",
    ]
    for path in candidates:
        if path and Path(path).exists():
            return path
    return None


def _browser_common_flags() -> list[str]:
    flags = ["--headless=new", "--disable-gpu", "--disable-dev-shm-usage"]
    if os.name != "nt":
        flags.extend(["--no-sandbox", "--disable-software-rasterizer"])
    return flags


def render_html_to_pdf_with_fallback(html_path: Path, pdf_path: Path) -> tuple[bool, str | None]:
    """
    Convert an HTML file to PDF via Playwright (if installed) or headless Chromium/Edge.
    Returns (success, engine_note).
    """
    # 1. Try headless browser binary (fast, zero extra Python deps)
    browser = find_headless_browser()
    if browser:
        try:
            subprocess.run(
                [
                    browser,
                    *_browser_common_flags(),
                    "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf_path}",
                    html_path.resolve().as_uri(),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=25,
            )
            if pdf_path.exists() and pdf_path.stat().st_size > 0:
                return True, f"Rendered via headless browser ({Path(browser).name})"
        except Exception:
            pass

    # 2. Try Playwright Chromium if installed (e.g. Render/Railway Docker builds)
    try:
        from playwright.sync_api import sync_playwright  # type: ignore[import-not-found]

        with sync_playwright() as p:
            pw_browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
            page = pw_browser.new_page()
            page.goto(html_path.resolve().as_uri(), wait_until="networkidle")
            page.pdf(path=str(pdf_path), format="A4", print_background=True)
            pw_browser.close()
        if pdf_path.exists() and pdf_path.stat().st_size > 0:
            return True, "Rendered via Playwright Chromium"
    except Exception:
        pass

    return (
        False,
        "PDF binary unavailable on this server — open the Printable Bilingual Summary and click 'Print / Save as PDF'.",
    )


def generate_bilingual_form_detailed(
    *,
    language_code: str,
    extracted: ExtractedDocFields,
    eligibility: EligibilityAssessment,
    loan_amount_inr: float,
    annual_turnover_inr: float,
) -> tuple[str | None, str, str | None]:
    """
    Create a bilingual Udyam + PM Mudra pre-fill summary HTML and convert to PDF if available.
    Returns (pdf_url_or_none, html_preview_url, pdf_engine_note).
    """
    lang_cfg = get_language_config(language_code)
    labels = LOCALIZED_SECTION_LABELS.get(lang_cfg.code, LOCALIZED_SECTION_LABELS["en"])
    esc = html.escape
    generated_ts = datetime.now().strftime("%d %b %Y, %I:%M %p")

    docs_items = eligibility.document_checklist or []
    bank_items = eligibility.bank_steps or eligibility.recommended_next_steps
    docs_html = "".join(f"<li>{esc(doc)}</li>" for doc in docs_items)
    steps_html = "".join(f"<li>{esc(step)}</li>" for step in bank_items)
    citations_html = "".join(
        f"<li>{esc(cite)}</li>" for cite in eligibility.citations
    )
    supply_label = (
        "Services / Mixed (₹20L standard GST threshold)"
        if eligibility.supply_type == "services"
        else "Goods Only (₹40L standard GST threshold)"
    )
    fssai_block = (
        f"""<div class="note-box"><strong>{esc(labels['fssai'])}:</strong> {esc(eligibility.fssai_note)}</div>"""
        if eligibility.fssai_note
        else ""
    )

    doc_html = f"""<!DOCTYPE html>
<html lang="{esc(lang_cfg.code)}">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(lang_cfg.bilingual_pdf_title)}</title>
  <style>
    @import url('https://fonts.googleapis.com/css2?family=Noto+Sans:wght@400;600;700&family=Noto+Sans+Bengali:wght@400;600&family=Noto+Sans+Devanagari:wght@400;600;700&family=Noto+Sans+Tamil:wght@400;600&family=Noto+Sans+Telugu:wght@400;600&display=swap');
    body {{
      font-family: 'Noto Sans', 'Noto Sans Devanagari', 'Noto Sans Tamil', 'Noto Sans Bengali', 'Noto Sans Telugu', 'Nirmala UI', sans-serif;
      color: #0f172a;
      margin: 0;
      padding: 28px 34px;
      background: #ffffff;
      line-height: 1.5;
    }}
    .header {{
      border-bottom: 3px solid #047857;
      padding-bottom: 14px;
      margin-bottom: 18px;
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
    }}
    .brand {{
      font-size: 20px;
      font-weight: 700;
      color: #065f46;
    }}
    .subtitle {{
      font-size: 13px;
      color: #334155;
      margin-top: 4px;
    }}
    .badge {{
      background: #ecfdf5;
      color: #065f46;
      border: 1px solid #a7f3d0;
      padding: 4px 10px;
      border-radius: 999px;
      font-size: 11px;
      font-weight: 600;
      white-space: nowrap;
    }}
    h2 {{
      font-size: 14px;
      text-transform: uppercase;
      letter-spacing: 0.4px;
      color: #065f46;
      background: #f0fdf4;
      border-left: 4px solid #059669;
      padding: 6px 10px;
      margin: 18px 0 10px;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
    }}
    td {{
      border: 1px solid #e2e8f0;
      padding: 8px 10px;
      vertical-align: top;
    }}
    td.key {{
      width: 38%;
      font-weight: 600;
      background: #f8fafc;
      color: #1e293b;
    }}
    ul {{
      margin: 8px 0 0 18px;
      padding: 0;
      font-size: 13px;
    }}
    li {{ margin-bottom: 5px; }}
    .footer {{
      margin-top: 24px;
      padding-top: 12px;
      border-top: 1px solid #cbd5e1;
      font-size: 11px;
      color: #475569;
    }}
    .note-box {{
      margin-top: 12px;
      padding: 10px 12px;
      background: #fffbeb;
      border: 1px solid #fde68a;
      border-left: 4px solid #d97706;
      border-radius: 6px;
      font-size: 12.5px;
      color: #78350f;
    }}
    .print-bar {{
      display: flex;
      justify-content: flex-end;
      margin-bottom: 12px;
    }}
    .print-btn {{
      background: #047857;
      color: #ffffff;
      border: none;
      padding: 8px 14px;
      border-radius: 8px;
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
    }}
    @media print {{
      body {{ padding: 12px; }}
      .no-print {{ display: none; }}
    }}
  </style>
</head>
<body>
  <div class="print-bar no-print">
    <button class="print-btn" onclick="window.print()">🖨️ {esc(labels['print_btn'])}</button>
  </div>
  <div class="header">
    <div>
      <div class="brand">UdyamSaathi • उद्यमसाथी</div>
      <div class="subtitle">{esc(lang_cfg.bilingual_pdf_title)}</div>
      <div class="subtitle">Generated: {esc(generated_ts)} | Language: {esc(lang_cfg.native_name)} ({esc(lang_cfg.name)})</div>
    </div>
    <div class="badge">PII Masked • Grounded Rules</div>
  </div>

  <h2>{esc(labels['applicant'])}</h2>
  <table>
    <tr><td class="key">{esc(labels['name'])}</td><td>{esc(extracted.holder_name)}</td></tr>
    <tr><td class="key">{esc(labels['doc_type'])}</td><td>{esc(extracted.doc_type)}</td></tr>
    <tr><td class="key">{esc(labels['masked_id'])}</td><td><strong>{esc(extracted.masked_id_number)}</strong></td></tr>
    <tr><td class="key">{esc(labels['location'])}</td><td>{esc(extracted.city_or_state)}</td></tr>
    <tr><td class="key">{esc(labels['activity'])}</td><td>{esc(extracted.business_activity)}</td></tr>
    <tr><td class="key">{esc(labels['supply'])}</td><td>{esc(supply_label)}</td></tr>
    <tr><td class="key">Requested Loan / Est. Turnover</td><td>Loan: ₹{int(loan_amount_inr):,} | Est. Annual Turnover: ₹{int(annual_turnover_inr):,}</td></tr>
  </table>

  <h2>{esc(labels['schemes'])}</h2>
  <table>
    <tr><td class="key">{esc(labels['udyam'])}</td><td><strong>{esc(eligibility.udyam_category)}</strong><br/>{esc(eligibility.udyam_rule_summary)}</td></tr>
    <tr><td class="key">{esc(labels['mudra'])}</td><td><strong>{esc(eligibility.mudra_category)}</strong> ({esc(eligibility.mudra_limit_label)})<br/>Collateral Required: No (Zero Collateral under PMMY)</td></tr>
    <tr><td class="key">{esc(labels['gst'])}</td><td>{esc(eligibility.gst_status)}</td></tr>
  </table>

  {fssai_block}

  {f"<h2>{esc(labels['docs'])}</h2><ul>{docs_html}</ul>" if docs_html else ""}

  <h2>{esc(labels['steps'])}</h2>
  <ul>{steps_html}</ul>

  <h2>Official Grounding Sources (Anti-Hallucination References)</h2>
  <ul>{citations_html}</ul>

  <div class="footer">
    {esc(labels['footer'])}<br/>
    {esc(labels['disclaimer'])}
  </div>
</body>
</html>
"""

    file_stem = f"udyam_mudra_{lang_cfg.code}_{uuid.uuid4().hex[:10]}"
    html_path: Path = settings.PDF_DIR / f"{file_stem}.html"
    pdf_path: Path = settings.PDF_DIR / f"{file_stem}.pdf"
    html_path.write_text(doc_html, encoding="utf-8")

    ok, engine_note = render_html_to_pdf_with_fallback(html_path, pdf_path)
    pdf_url = f"/media/pdfs/{file_stem}.pdf" if ok else None
    return pdf_url, f"/media/pdfs/{file_stem}.html", engine_note


def generate_bilingual_form(
    *,
    language_code: str,
    extracted: ExtractedDocFields,
    eligibility: EligibilityAssessment,
    loan_amount_inr: float,
    annual_turnover_inr: float,
) -> tuple[str | None, str]:
    """Backward-compatible wrapper returning (pdf_url_or_none, html_preview_url)."""
    pdf_url, html_url, _note = generate_bilingual_form_detailed(
        language_code=language_code,
        extracted=extracted,
        eligibility=eligibility,
        loan_amount_inr=loan_amount_inr,
        annual_turnover_inr=annual_turnover_inr,
    )
    return pdf_url, html_url
