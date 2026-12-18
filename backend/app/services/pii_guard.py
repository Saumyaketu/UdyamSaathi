"""PII masking and ephemeral document redaction utilities (DPDP Act mindful)."""

from __future__ import annotations

import io
import re
import uuid
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from app.config import settings

# Matches 12-digit Aadhaar patterns like "1234 5678 9012" or "1234-5678-9012" or "123456789012"
AADHAAR_REGEX = re.compile(r"\b(\d{4})[\s-]?(\d{4})[\s-]?(\d{4})\b")
# Matches 10-character Indian PAN patterns like "ABCDE1234F"
PAN_REGEX = re.compile(r"\b([A-Z]{5})(\d{4})([A-Z])\b", re.IGNORECASE)


def mask_aadhaar(value: str) -> str:
    """Mask first 8 digits of Aadhaar numbers -> XXXX-XXXX-9012."""
    return AADHAAR_REGEX.sub(r"XXXX-XXXX-\3", value)


def mask_pan(value: str) -> str:
    """Mask first 5 characters of PAN -> XXXXX1234F."""
    return PAN_REGEX.sub(lambda m: f"XXXXX{m.group(2)}{m.group(3).upper()}", value)


def mask_pii_text(text: str) -> tuple[str, int]:
    """Redact Aadhaar and PAN occurrences in free text and return (masked_text, count)."""
    if not text:
        return "", 0
    aadhaar_hits = len(AADHAAR_REGEX.findall(text))
    masked = mask_aadhaar(text)
    pan_hits = len(PAN_REGEX.findall(masked))
    masked = mask_pan(masked)
    return masked, aadhaar_hits + pan_hits


def mask_id_number(raw_id: str, doc_type: str = "") -> str:
    """Mask a specific ID string cleanly even if spacing varies."""
    cleaned = (raw_id or "").strip()
    if not cleaned:
        return "XXXX-XXXX-0000"

    masked, hits = mask_pii_text(cleaned)
    if hits > 0:
        return masked

    # Fallback: preserve only last 4 characters
    alnum = re.sub(r"\s+", "", cleaned)
    if len(alnum) <= 4:
        return "XXXX"
    return f"{'X' * (len(alnum) - 4)}{alnum[-4:]}"


def create_redacted_preview(image_bytes: bytes) -> str | None:
    """
    Create an in-memory PII-redacted preview JPEG without ever storing the raw upload.
    Blurs the central ID-number band and overlays a privacy watermark.
    Returns the saved relative URL path (/media/redacted/<name>.jpg) or None on invalid image.
    """
    try:
        with Image.open(io.BytesIO(image_bytes)) as img:
            rgb = img.convert("RGB")
            width, height = rgb.size

            # Resize large uploads so previews are lightweight
            max_dim = 900
            if max(width, height) > max_dim:
                rgb.thumbnail((max_dim, max_dim))
                width, height = rgb.size

            # Blur lower-middle strip where Aadhaar/PAN numbers usually appear on cards
            band_top = int(height * 0.55)
            band_bottom = int(height * 0.85)
            band_left = int(width * 0.08)
            band_right = int(width * 0.92)
            region = rgb.crop((band_left, band_top, band_right, band_bottom))
            blurred = region.filter(ImageFilter.GaussianBlur(radius=14))
            rgb.paste(blurred, (band_left, band_top))

            draw = ImageDraw.Draw(rgb)
            draw.rectangle(
                [(band_left, band_top), (band_right, band_bottom)],
                outline=(16, 185, 129),
                width=3,
            )
            banner_h = max(28, int(height * 0.08))
            draw.rectangle([(0, 0), (width, banner_h)], fill=(6, 95, 70))
            draw.text(
                (12, max(6, banner_h // 4)),
                "PII MASKED PREVIEW • RAW ID NOT STORED",
                fill=(255, 255, 255),
            )

            filename = f"redacted_{uuid.uuid4().hex[:10]}.jpg"
            out_path: Path = settings.REDACTED_DIR / filename
            rgb.save(out_path, format="JPEG", quality=82)
            return f"/media/redacted/{filename}"
    except Exception:
        return None
