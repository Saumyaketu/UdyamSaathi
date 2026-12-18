"""Generate safe synthetic demo assets (mock ID card & handwritten-style khata note)."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ASSETS_DIR = Path(__file__).resolve().parents[2] / "demo-assets"


def _load_font(size: int):
    for candidate in (
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arial.ttf",
    ):
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default()


def create_mock_id_card() -> Path:
    img = Image.new("RGB", (760, 460), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    title_font = _load_font(26)
    body_font = _load_font(21)
    small_font = _load_font(16)

    draw.rectangle([(18, 18), (742, 442)], outline=(15, 118, 110), width=4)
    draw.rectangle([(18, 18), (742, 86)], fill=(249, 115, 22))
    draw.text((38, 36), "SYNTHETIC DEMO ID (FOR HACKATHON TESTING ONLY)", fill=(255, 255, 255), font=title_font)

    # Avatar box
    draw.rectangle([(42, 118), (192, 288)], fill=(226, 232, 240), outline=(148, 163, 184), width=2)
    draw.text((78, 192), "PHOTO", fill=(71, 85, 105), font=body_font)

    draw.text((224, 122), "Name: Sunita Devi", fill=(15, 23, 42), font=body_font)
    draw.text((224, 162), "DOB: 14/08/1991  |  Gender: Female", fill=(51, 65, 85), font=body_font)
    draw.text((224, 202), "Address: Sanganer, Jaipur, Rajasthan", fill=(51, 65, 85), font=body_font)
    draw.text((224, 242), "Activity: Homemade Pickles & Spices", fill=(51, 65, 85), font=body_font)

    draw.rectangle([(42, 316), (718, 396)], fill=(241, 245, 249), outline=(148, 163, 184), width=2)
    draw.text((175, 342), "9988  7766  4321", fill=(15, 23, 42), font=_load_font(34))
    draw.text((42, 412), "Mock synthetic number — automatically masked by UdyamSaathi PII Guard", fill=(100, 116, 139), font=small_font)

    out = ASSETS_DIR / "sample_mock_id.png"
    img.save(out)
    return out


def create_mock_khata_page() -> Path:
    img = Image.new("RGB", (760, 560), (254, 252, 232))
    draw = ImageDraw.Draw(img)
    title_font = _load_font(26)
    line_font = _load_font(22)

    # Ruled notebook lines
    for y in range(90, 520, 44):
        draw.line([(40, y), (720, y)], fill=(191, 219, 254), width=2)
    draw.line([(96, 30), (96, 530)], fill=(248, 113, 113), width=2)

    draw.text((112, 42), "Daily Khata - Sunita Pickles (18 Dec 2026)", fill=(30, 58, 138), font=title_font)
    entries = [
        "1. Mango Pickle (500g) x 14 jars SOLD   = Rs 1,960",
        "2. Lemon Pickle (250g) x 8 jars SOLD    = Rs 640",
        "3. Mustard Oil & Spices (5 kg) BOUGHT   = Rs 760",
        "4. Glass Jars Stock (40 pcs) INVENTORY  = Rs 800",
        "5. WhatsApp Local Delivery Auto         = Rs 120",
    ]
    y_pos = 104
    for row in entries:
        draw.text((112, y_pos), row, fill=(30, 41, 59), font=line_font)
        y_pos += 88

    out = ASSETS_DIR / "sample_khata_note.png"
    img.save(out)
    return out


if __name__ == "__main__":
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    p1 = create_mock_id_card()
    p2 = create_mock_khata_page()
    print(f"Generated:\n- {p1}\n- {p2}")
