"""WhatsApp-ready square PNG product catalog card generator.

Uses headless Edge/Chrome/Chromium (or Playwright) HTML-to-PNG rendering so Indian scripts
(Devanagari, Tamil, Bengali, Telugu) shape conjuncts and matras accurately.
Falls back to a clean Pillow card if no browser engine is installed.
"""

from __future__ import annotations

import html
import os
import subprocess
import uuid
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from app.config import get_language_config, settings
from app.schemas import CatalogProductOut
from app.services.pdf_service import find_headless_browser

LOCALIZED_CTA: dict[str, tuple[str, str]] = {
    "hi": ("ताज़ा ऑर्डर के लिए अभी REPLY करें!", "100% शुद्ध • घर का बना"),
    "ta": ("ஆர்டர் செய்ய இப்போதே REPLY செய்யவும்!", "100% தூயது • வீட்டு தயாரிப்பு"),
    "mr": ("ऑर्डरसाठी आत्ताच REPLY करा!", "100% शुद्ध • घरगुती"),
    "bn": ("অর্ডার করতে এখনই REPLY করুন!", "100% খাঁটি • ঘরোয়া তৈরি"),
    "te": ("ఆర్డర్ చేయడానికి ఇప్పుడే REPLY చేయండి!", "100% స్వచ్ఛమైన • ఇంటి తయారీ"),
    "en": ("REPLY NOW on WhatsApp to Order!", "100% Fresh • Local Micro-Brand"),
}


def _render_via_browser(html_path: Path, png_path: Path) -> bool:
    browser = find_headless_browser()
    if browser:
        flags = [
            "--headless=new",
            "--disable-gpu",
            "--disable-dev-shm-usage",
            "--hide-scrollbars",
            "--window-size=900,900",
            f"--screenshot={png_path}",
        ]
        if os.name != "nt":
            flags.extend(["--no-sandbox", "--disable-software-rasterizer"])
        try:
            subprocess.run(
                [browser, *flags, html_path.resolve().as_uri()],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=25,
            )
            if png_path.exists() and png_path.stat().st_size > 0:
                return True
        except Exception:
            pass

    try:
        from playwright.sync_api import sync_playwright  # type: ignore[import-not-found]

        with sync_playwright() as p:
            pw_browser = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
            page = pw_browser.new_page(viewport={"width": 900, "height": 900})
            page.goto(html_path.resolve().as_uri(), wait_until="networkidle")
            page.screenshot(path=str(png_path), full_page=False)
            pw_browser.close()
        return png_path.exists() and png_path.stat().st_size > 0
    except Exception:
        return False


def _render_via_pillow(product: CatalogProductOut, png_path: Path) -> bool:
    """Clean fallback PNG card (English-safe when HarfBuzz/raqm is unavailable)."""
    try:
        img = Image.new("RGB", (900, 900), (240, 253, 244))
        draw = ImageDraw.Draw(img)

        def _font(size: int, bold: bool = False):
            candidates = (
                [
                    r"C:\Windows\Fonts\segoeuib.ttf",
                    r"C:\Windows\Fonts\arialbd.ttf",
                    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
                    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                ]
                if bold
                else [
                    r"C:\Windows\Fonts\segoeui.ttf",
                    r"C:\Windows\Fonts\arial.ttf",
                    "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
                    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                ]
            )
            for c in candidates:
                if Path(c).exists():
                    return ImageFont.truetype(c, size=size)
            return ImageFont.load_default()

        draw.rounded_rectangle([(36, 36), (864, 864)], radius=36, fill=(255, 255, 255), outline=(16, 185, 129), width=6)
        draw.rectangle([(36, 36), (864, 210)], fill=(6, 95, 70))
        draw.text((78, 86), "UDYAMSAATHI  •  WHATSAPP CATALOG", fill=(167, 243, 208), font=_font(28, True))
        draw.text((78, 134), "Fresh Local Micro-Enterprise Product", fill=(255, 255, 255), font=_font(26))

        title = product.title_english or product.title_vernacular or "Handmade Product"
        draw.text((78, 280), title[:34], fill=(15, 23, 42), font=_font(46, True))
        draw.text((78, 360), f"Pack Size: {product.unit_label}", fill=(71, 85, 105), font=_font(30))

        draw.rounded_rectangle([(78, 450), (430, 610)], radius=24, fill=(5, 150, 105))
        draw.text((112, 480), "SPECIAL PRICE", fill=(209, 250, 229), font=_font(22, True))
        draw.text((112, 518), f"Rs. {int(product.price_inr)}", fill=(255, 255, 255), font=_font(54, True))

        draw.rounded_rectangle([(78, 680), (822, 800)], radius=20, fill=(236, 253, 245), outline=(16, 185, 129), width=3)
        draw.text((112, 720), "Reply on WhatsApp now to place your order!", fill=(6, 95, 70), font=_font(28, True))

        img.save(png_path, format="PNG")
        return True
    except Exception:
        return False


def generate_catalog_card_png(
    product: CatalogProductOut,
    language_code: str = "hi",
) -> str | None:
    """Generate a square WhatsApp Product Catalog PNG card and return its /media URL."""
    lang_cfg = get_language_config(language_code)
    cta_text, tagline = LOCALIZED_CTA.get(lang_cfg.code, LOCALIZED_CTA["en"])
    esc = html.escape

    price_display = (
        f"{int(product.price_inr):,}"
        if float(product.price_inr).is_integer()
        else f"{product.price_inr:,.2f}"
    )

    card_html = f"""<!DOCTYPE html>
<html lang="{esc(lang_cfg.code)}">
<head>
  <meta charset="UTF-8" />
  <style>
    @import url('https://fonts.googleapis.com/css2?family=Noto+Sans:wght@500;700;800&family=Noto+Sans+Bengali:wght@500;700&family=Noto+Sans+Devanagari:wght@500;700;800&family=Noto+Sans+Tamil:wght@500;700&family=Noto+Sans+Telugu:wght@500;700&display=swap');
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{
      width: 900px;
      height: 900px;
      overflow: hidden;
      font-family: 'Noto Sans', 'Noto Sans Devanagari', 'Noto Sans Tamil', 'Noto Sans Bengali', 'Noto Sans Telugu', 'Nirmala UI', sans-serif;
      background: linear-gradient(145deg, #064e3b 0%, #047857 42%, #0f766e 100%);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 40px;
    }}
    .card {{
      width: 100%;
      height: 100%;
      background: #ffffff;
      border-radius: 38px;
      overflow: hidden;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      box-shadow: 0 28px 60px rgba(0, 0, 0, 0.28);
    }}
    .top {{
      background: linear-gradient(120deg, #065f46 0%, #059669 100%);
      color: #ffffff;
      padding: 36px 46px 32px;
      display: flex;
      justify-content: space-between;
      align-items: center;
    }}
    .brand {{
      display: flex;
      align-items: center;
      gap: 16px;
    }}
    .logo {{
      width: 58px;
      height: 58px;
      border-radius: 16px;
      background: rgba(255, 255, 255, 0.18);
      border: 2px solid rgba(255, 255, 255, 0.45);
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 30px;
      font-weight: 800;
    }}
    .brand-title {{ font-size: 24px; font-weight: 800; letter-spacing: 0.4px; }}
    .brand-sub {{ font-size: 16px; color: #d1fae5; margin-top: 2px; }}
    .pill {{
      background: #fef3c7;
      color: #92400e;
      font-size: 16px;
      font-weight: 800;
      padding: 10px 20px;
      border-radius: 999px;
      white-space: nowrap;
    }}
    .body {{
      padding: 44px 50px 30px;
      flex: 1;
      display: flex;
      flex-direction: column;
      justify-content: center;
      gap: 20px;
    }}
    .title-v {{
      font-size: 46px;
      font-weight: 800;
      color: #0f172a;
      line-height: 1.25;
    }}
    .title-e {{
      font-size: 26px;
      font-weight: 600;
      color: #475569;
    }}
    .desc {{
      font-size: 24px;
      color: #334155;
      line-height: 1.5;
      background: #f8fafc;
      border-left: 6px solid #059669;
      padding: 18px 22px;
      border-radius: 12px;
    }}
    .price-row {{
      display: flex;
      align-items: center;
      gap: 24px;
      margin-top: 10px;
    }}
    .price-box {{
      background: linear-gradient(135deg, #059669, #047857);
      color: #ffffff;
      border-radius: 24px;
      padding: 18px 36px;
      display: inline-flex;
      flex-direction: column;
      min-width: 240px;
    }}
    .price-lbl {{ font-size: 16px; color: #d1fae5; font-weight: 600; text-transform: uppercase; letter-spacing: 0.8px; }}
    .price-val {{ font-size: 58px; font-weight: 800; line-height: 1.1; }}
    .unit-box {{
      border: 2px dashed #6ee7b7;
      background: #ecfdf5;
      color: #065f46;
      border-radius: 20px;
      padding: 18px 26px;
      font-size: 24px;
      font-weight: 700;
    }}
    .footer {{
      background: #ecfdf5;
      border-top: 2px solid #a7f3d0;
      padding: 28px 46px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 20px;
    }}
    .cta {{
      font-size: 26px;
      font-weight: 800;
      color: #065f46;
    }}
    .wa-badge {{
      background: #16a34a;
      color: #ffffff;
      font-size: 20px;
      font-weight: 800;
      padding: 14px 26px;
      border-radius: 999px;
      white-space: nowrap;
    }}
  </style>
</head>
<body>
  <div class="card">
    <div class="top">
      <div class="brand">
        <div class="logo">उ</div>
        <div>
          <div class="brand-title">UdyamSaathi Catalog</div>
          <div class="brand-sub">{esc(tagline)}</div>
        </div>
      </div>
      <div class="pill">READY TO ORDER</div>
    </div>

    <div class="body">
      <div class="title-v">{esc(product.title_vernacular)}</div>
      <div class="title-e">{esc(product.title_english)}</div>
      <div class="desc">{esc(product.description_vernacular or product.title_english)}</div>
      <div class="price-row">
        <div class="price-box">
          <span class="price-lbl">Best Price</span>
          <span class="price-val">₹{esc(price_display)}</span>
        </div>
        <div class="unit-box">📦 {esc(product.unit_label)}</div>
      </div>
    </div>

    <div class="footer">
      <div class="cta">{esc(cta_text)}</div>
      <div class="wa-badge">WhatsApp Order</div>
    </div>
  </div>
</body>
</html>
"""

    file_stem = f"catalog_{lang_cfg.code}_{uuid.uuid4().hex[:10]}"
    html_path: Path = settings.CATALOG_DIR / f"{file_stem}.html"
    png_path: Path = settings.CATALOG_DIR / f"{file_stem}.png"
    html_path.write_text(card_html, encoding="utf-8")

    ok = _render_via_browser(html_path, png_path)
    if not ok:
        ok = _render_via_pillow(product, png_path)

    # Clean up ephemeral HTML after PNG is rendered
    html_path.unlink(missing_ok=True)

    if ok and png_path.exists():
        return f"/media/catalog/{file_stem}.png"
    return None
