"""Application configuration and supported language metadata."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BASE_DIR.parent

# Load backend/.env first, then fallback to root .env if present
load_dotenv(BASE_DIR / ".env")
load_dotenv(ROOT_DIR / ".env")


@dataclass(frozen=True)
class LanguageConfig:
    code: str
    name: str
    native_name: str
    edge_voice: str
    bilingual_pdf_title: str


SUPPORTED_LANGUAGES: dict[str, LanguageConfig] = {
    "hi": LanguageConfig(
        code="hi",
        name="Hindi",
        native_name="हिन्दी",
        edge_voice="hi-IN-SwaraNeural",
        bilingual_pdf_title="उद्यम पंजीकरण एवं पीएम मुद्रा ऋण सारांश (Udyam & PM Mudra Summary)",
    ),
    "ta": LanguageConfig(
        code="ta",
        name="Tamil",
        native_name="தமிழ்",
        edge_voice="ta-IN-PallaviNeural",
        bilingual_pdf_title="உத்யம் பதிவு மற்றும் பிஎம் முத்ரா கடன் சுருக்கம் (Udyam & PM Mudra Summary)",
    ),
    "mr": LanguageConfig(
        code="mr",
        name="Marathi",
        native_name="मराठी",
        edge_voice="mr-IN-AarohiNeural",
        bilingual_pdf_title="उद्यम नोंदणी व पीएम मुद्रा कर्ज सारांश (Udyam & PM Mudra Summary)",
    ),
    "bn": LanguageConfig(
        code="bn",
        name="Bengali",
        native_name="বাংলা",
        edge_voice="bn-IN-TanishaaNeural",
        bilingual_pdf_title="উদ্যম নিবন্ধন ও পিএম মুদ্রা ঋণ সারাংশ (Udyam & PM Mudra Summary)",
    ),
    "te": LanguageConfig(
        code="te",
        name="Telugu",
        native_name="తెలుగు",
        edge_voice="te-IN-ShrutiNeural",
        bilingual_pdf_title="ఉద్యమ్ నమోదు & పిఎం ముద్రా రుణ సారాంశం (Udyam & PM Mudra Summary)",
    ),
    "en": LanguageConfig(
        code="en",
        name="English",
        native_name="English (India)",
        edge_voice="en-IN-NeerjaNeural",
        bilingual_pdf_title="Udyam Registration & PM Mudra Loan Pre-Fill Summary",
    ),
}


def get_language_config(code: str | None) -> LanguageConfig:
    normalized = (code or "hi").strip().lower()
    return SUPPORTED_LANGUAGES.get(normalized, SUPPORTED_LANGUAGES["hi"])


class Settings:
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
    DEMO_MODE: str = os.getenv("DEMO_MODE", "auto").strip().lower()
    MAX_IMAGE_UPLOAD_MB: float = float(os.getenv("MAX_IMAGE_UPLOAD_MB", "5.0"))
    MAX_AUDIO_UPLOAD_MB: float = float(os.getenv("MAX_AUDIO_UPLOAD_MB", "4.0"))
    MAX_AUDIO_DURATION_SECONDS: int = int(os.getenv("MAX_AUDIO_DURATION_SECONDS", "60"))
    MAX_TEXT_INPUT_CHARS: int = int(os.getenv("MAX_TEXT_INPUT_CHARS", "2000"))
    REDACTED_TTL_SECONDS: int = int(os.getenv("REDACTED_TTL_SECONDS", "900"))
    REDACTED_MAX_FILES: int = int(os.getenv("REDACTED_MAX_FILES", "25"))
    PRESET_CACHE_TTL_SECONDS: int = int(os.getenv("PRESET_CACHE_TTL_SECONDS", "3600"))
    PRESET_CACHE_MAX_ENTRIES: int = int(os.getenv("PRESET_CACHE_MAX_ENTRIES", "64"))
    DATABASE_PATH: Path = (
        Path(os.getenv("DATABASE_URL")[len("sqlite:///"):])
        if os.getenv("DATABASE_URL", "").startswith("sqlite:///")
        else BASE_DIR / "udyam_sathi.db"
    )
    DATA_DIR: Path = BASE_DIR / "data"
    STORAGE_DIR: Path = BASE_DIR / "storage"
    AUDIO_DIR: Path = STORAGE_DIR / "audio"
    PDF_DIR: Path = STORAGE_DIR / "pdfs"
    REDACTED_DIR: Path = STORAGE_DIR / "redacted"
    CATALOG_DIR: Path = STORAGE_DIR / "catalog"
    CORS_ORIGINS: list[str] = [
        origin.strip().rstrip("/")
        for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
        ).split(",")
        if origin.strip()
    ]
    CORS_ALLOW_ORIGIN_REGEX: str = os.getenv("CORS_ALLOW_ORIGIN_REGEX", "").strip()

    @property
    def max_image_upload_bytes(self) -> int:
        return int(self.MAX_IMAGE_UPLOAD_MB * 1024 * 1024)

    @property
    def max_audio_upload_bytes(self) -> int:
        return int(self.MAX_AUDIO_UPLOAD_MB * 1024 * 1024)

    @property
    def use_live_gemini(self) -> bool:
        if self.DEMO_MODE == "true":
            return False
        return bool(self.GEMINI_API_KEY)

    def ensure_directories(self) -> None:
        for path in (
            self.STORAGE_DIR,
            self.AUDIO_DIR,
            self.PDF_DIR,
            self.REDACTED_DIR,
            self.CATALOG_DIR,
        ):
            path.mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.ensure_directories()
