"""PII masking and ephemeral document redaction utilities (DPDP Act mindful)."""

from __future__ import annotations

import io
import re
import uuid
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageOps

from app.config import settings
from app.services.guardrails import cleanup_ephemeral_redacted_files

# Matches 12-digit Aadhaar patterns with optional/multiple spaces or hyphens
AADHAAR_REGEX = re.compile(r"\b(\d{4})[\s-]*(\d{4})[\s-]*(\d{4})\b")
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


def _normalize_boxes(
    raw_boxes: list[dict | list[float]] | None,
    width: int,
    height: int,
) -> list[tuple[int, int, int, int]]:
    """Convert normalized [ymin, xmin, ymax, xmax] (0-1000) boxes to padded pixel boxes."""
    if not raw_boxes:
        return []
    pad_x = max(8, int(width * 0.015))
    pad_y = max(6, int(height * 0.015))
    pixel_boxes: list[tuple[int, int, int, int]] = []
    for entry in raw_boxes:
        coords = None
        if isinstance(entry, dict):
            coords = entry.get("box_2d") or entry.get("bbox") or entry.get("coords")
        elif isinstance(entry, (list, tuple)) and len(entry) == 4:
            coords = entry
        if not isinstance(coords, (list, tuple)) or len(coords) != 4:
            continue
        try:
            ymin, xmin, ymax, xmax = (float(v) for v in coords)
        except (TypeError, ValueError):
            continue
        # Handle 0..1 floats gracefully if ever returned
        if max(ymin, xmin, ymax, xmax) <= 1.0:
            ymin, xmin, ymax, xmax = ymin * 1000, xmin * 1000, ymax * 1000, xmax * 1000
        if ymin > ymax:
            ymin, ymax = ymax, ymin
        if xmin > xmax:
            xmin, xmax = xmax, xmin
        ymin, xmin = max(0.0, ymin), max(0.0, xmin)
        ymax, xmax = min(1000.0, ymax), min(1000.0, xmax)
        if (ymax - ymin) < 12 or (xmax - xmin) < 12:
            continue
        left = max(0, int((xmin / 1000.0) * width) - pad_x)
        top = max(0, int((ymin / 1000.0) * height) - pad_y)
        right = min(width, int((xmax / 1000.0) * width) + pad_x)
        bottom = min(height, int((ymax / 1000.0) * height) + pad_y)
        if right > left + 8 and bottom > top + 8:
            pixel_boxes.append((left, top, right, bottom))
    return pixel_boxes[:10]


def create_redacted_preview_detailed(
    image_bytes: bytes,
    redaction_boxes: list[dict | list[float]] | None = None,
) -> tuple[str | None, str, int]:
    """
    Create an in-memory PII-redacted preview JPEG without ever storing the raw upload.
    Uses OCR/Vision-detected bounding boxes when available, falling back to the 55-85% ID band blur.
    Returns (relative_url_or_none, redaction_method, boxes_count).
    """
    try:
        with Image.open(io.BytesIO(image_bytes)) as img:
            oriented = ImageOps.exif_transpose(img)
            rgb = oriented.convert("RGB")
            width, height = rgb.size

            # Resize large uploads so previews are lightweight
            max_dim = 900
            if max(width, height) > max_dim:
                rgb.thumbnail((max_dim, max_dim))
                width, height = rgb.size

            boxes = _normalize_boxes(redaction_boxes, width, height)
            if boxes:
                method = "ocr_boxes"
            else:
                method = "fallback_band"
                boxes = [
                    (
                        int(width * 0.08),
                        int(height * 0.55),
                        int(width * 0.92),
                        int(height * 0.85),
                    )
                ]

            overlay = Image.new("RGBA", rgb.size, (0, 0, 0, 0))
            ov_draw = ImageDraw.Draw(overlay)
            for left, top, right, bottom in boxes:
                region = rgb.crop((left, top, right, bottom))
                blurred = region.filter(ImageFilter.GaussianBlur(radius=16))
                rgb.paste(blurred, (left, top))
                # Translucent dark mask for strong privacy even on high-contrast digits
                ov_draw.rectangle(
                    [(left, top), (right, bottom)],
                    fill=(6, 78, 59, 95),
                    outline=(16, 185, 129, 255),
                    width=3,
                )

            rgb = Image.alpha_composite(rgb.convert("RGBA"), overlay).convert("RGB")
            draw = ImageDraw.Draw(rgb)
            banner_h = max(28, int(height * 0.08))
            draw.rectangle([(0, 0), (width, banner_h)], fill=(6, 95, 70))
            mode_label = (
                f"OCR BOX REDACTED ({len(boxes)})"
                if method == "ocr_boxes"
                else "AUTO-BAND BLURRED"
            )
            draw.text(
                (12, max(6, banner_h // 4)),
                f"PII MASKED ({mode_label}) • RAW ID NOT STORED",
                fill=(255, 255, 255),
            )

            filename = f"redacted_{uuid.uuid4().hex[:10]}.jpg"
            out_path: Path = settings.REDACTED_DIR / filename
            rgb.save(out_path, format="JPEG", quality=82)
            cleanup_ephemeral_redacted_files(settings.REDACTED_DIR)
            return f"/media/redacted/{filename}", method, len(boxes)
    except Exception:
        return None, "none", 0


def create_redacted_preview(
    image_bytes: bytes,
    redaction_boxes: list[dict | list[float]] | None = None,
) -> str | None:
    """Backward-compatible wrapper returning only the redacted preview URL."""
    url, _method, _count = create_redacted_preview_detailed(image_bytes, redaction_boxes)
    return url
