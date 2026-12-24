"""Free-tier guardrails: input size/format validation, ephemeral file cleanup, and preset caching."""

from __future__ import annotations

import copy
import hashlib
import io
import json
import threading
import time
import wave
from collections import OrderedDict
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from PIL import Image, UnidentifiedImageError

from app.config import settings

ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP", "BMP", "GIF", "TIFF"}
MAX_IMAGE_PIXELS = 40_000_000
MAX_IMAGE_DIMENSION = 8000


def validate_text_length(text: str | None, *, field_name: str = "input") -> str | None:
    """Enforce maximum text length for free-tier prompt safety."""
    if text is None:
        return None
    cleaned = text.strip()
    if len(cleaned) > settings.MAX_TEXT_INPUT_CHARS:
        raise HTTPException(
            status_code=400,
            detail=(
                f"{field_name.capitalize()} exceeds {settings.MAX_TEXT_INPUT_CHARS} character limit "
                f"(got {len(cleaned)} chars)."
            ),
        )
    return cleaned or None


def validate_image_upload(image_bytes: bytes, content_type: str | None = None) -> tuple[bytes, str]:
    """
    Validate uploaded image bytes against free-tier size limits and Pillow decoding.
    Returns (image_bytes, normalized_mime).
    """
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Uploaded image file is empty.")

    max_bytes = settings.max_image_upload_bytes
    if len(image_bytes) > max_bytes:
        mb = len(image_bytes) / (1024 * 1024)
        raise HTTPException(
            status_code=413,
            detail=(
                f"Image upload exceeds {settings.MAX_IMAGE_UPLOAD_MB:.1f} MB free-tier limit "
                f"(got {mb:.2f} MB). Please upload a smaller or compressed image."
            ),
        )

    mime_low = (content_type or "").split(";", 1)[0].strip().lower()
    if mime_low and not (mime_low.startswith("image/") or mime_low == "application/octet-stream"):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{mime_low}'. Please upload a PNG, JPG, or WEBP image.",
        )

    try:
        with Image.open(io.BytesIO(image_bytes)) as img:
            fmt = (img.format or "").upper()
            width, height = img.size
            img.verify()
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is not a valid or readable image. Please upload a PNG, JPG, or WEBP file.",
        ) from exc

    if fmt not in ALLOWED_IMAGE_FORMATS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported image format '{fmt or 'unknown'}'. Allowed: PNG, JPEG, WEBP.",
        )

    if width <= 0 or height <= 0 or width > MAX_IMAGE_DIMENSION or height > MAX_IMAGE_DIMENSION or (width * height) > MAX_IMAGE_PIXELS:
        raise HTTPException(
            status_code=400,
            detail="Image dimensions are too large or invalid for free-tier processing.",
        )

    norm_mime = f"image/{'jpeg' if fmt == 'JPEG' else fmt.lower()}"
    return image_bytes, norm_mime


def validate_audio_upload(
    audio_bytes: bytes,
    content_type: str | None = None,
    duration_sec: float | None = None,
) -> tuple[bytes, str]:
    """
    Validate uploaded voice note bytes against free-tier size, MIME, and duration limits.
    Returns (audio_bytes, raw_mime).
    """
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="Uploaded voice recording is empty.")

    max_bytes = settings.max_audio_upload_bytes
    if len(audio_bytes) > max_bytes:
        mb = len(audio_bytes) / (1024 * 1024)
        raise HTTPException(
            status_code=413,
            detail=(
                f"Voice recording exceeds {settings.MAX_AUDIO_UPLOAD_MB:.1f} MB free-tier limit "
                f"(got {mb:.2f} MB). Please keep recordings under {settings.MAX_AUDIO_DURATION_SECONDS} seconds."
            ),
        )

    if duration_sec is not None:
        if duration_sec < 0:
            raise HTTPException(status_code=400, detail="Invalid audio duration reported.")
        if duration_sec > settings.MAX_AUDIO_DURATION_SECONDS:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Voice recording is {int(round(duration_sec))}s, exceeding the "
                    f"{settings.MAX_AUDIO_DURATION_SECONDS}s free-tier limit."
                ),
            )

    mime_low = (content_type or "audio/webm").split(";", 1)[0].strip().lower()
    if mime_low and not (
        mime_low.startswith("audio/")
        or mime_low == "video/mp4"
        or mime_low == "application/octet-stream"
    ):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported audio type '{mime_low}'. Please record or upload a valid audio clip.",
        )

    # If WAV audio, verify container integrity and exact duration via stdlib wave
    is_wav = mime_low in {"audio/wav", "audio/x-wav", "audio/wave"} or audio_bytes[:4] == b"RIFF"
    if is_wav:
        try:
            with wave.open(io.BytesIO(audio_bytes), "rb") as wf:
                rate = wf.getframerate()
                frames = wf.getnframes()
                if rate <= 0:
                    raise ValueError("Invalid sample rate")
                actual_sec = frames / float(rate)
        except Exception as exc:
            raise HTTPException(
                status_code=400,
                detail="Uploaded WAV audio appears malformed or corrupted.",
            ) from exc
        if actual_sec > settings.MAX_AUDIO_DURATION_SECONDS:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Voice recording is {int(round(actual_sec))}s, exceeding the "
                    f"{settings.MAX_AUDIO_DURATION_SECONDS}s free-tier limit."
                ),
            )

    return audio_bytes, (content_type or "audio/webm")


def cleanup_ephemeral_redacted_files(directory: Path | None = None) -> int:
    """
    Remove expired or excess ephemeral files in storage/redacted/ to protect privacy
    and bound disk usage. Returns the number of deleted files.
    """
    target_dir = directory or settings.REDACTED_DIR
    if not target_dir.exists():
        return 0

    now = time.time()
    ttl = max(0, int(settings.REDACTED_TTL_SECONDS))
    max_files = max(0, int(settings.REDACTED_MAX_FILES))
    removed = 0

    files: list[tuple[Path, float]] = []
    for entry in target_dir.iterdir():
        if not entry.is_file() or entry.name.startswith("."):
            continue
        try:
            mtime = entry.stat().st_mtime
        except OSError:
            continue
        if ttl > 0 and (now - mtime) > ttl:
            try:
                entry.unlink(missing_ok=True)
                removed += 1
            except OSError:
                pass
        else:
            files.append((entry, mtime))

    if max_files >= 0 and len(files) > max_files:
        # Sort oldest first and trim excess
        files.sort(key=lambda item: item[1])
        excess = len(files) - max_files
        for entry, _ in files[:excess]:
            try:
                entry.unlink(missing_ok=True)
                removed += 1
            except OSError:
                pass

    return removed


class PresetResponseCache:
    """Thread-safe bounded TTL cache for identical deterministic/preset requests."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._store: OrderedDict[str, tuple[float, dict[str, Any]]] = OrderedDict()

    @staticmethod
    def build_key(namespace: str, payload: dict[str, Any]) -> str:
        canonical = json.dumps(
            {
                "ns": namespace,
                "live": settings.use_live_gemini,
                "model": settings.GEMINI_MODEL if settings.use_live_gemini else "demo",
                "payload": payload,
            },
            sort_keys=True,
            ensure_ascii=False,
        )
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def get(self, key: str) -> dict[str, Any] | None:
        now = time.time()
        ttl = max(0, int(settings.PRESET_CACHE_TTL_SECONDS))
        if ttl == 0:
            return None
        with self._lock:
            item = self._store.get(key)
            if item is None:
                return None
            expires_at, value = item
            if now > expires_at:
                del self._store[key]
                return None
            self._store.move_to_end(key)
            return copy.deepcopy(value)

    def set(self, key: str, value: dict[str, Any]) -> None:
        ttl = max(0, int(settings.PRESET_CACHE_TTL_SECONDS))
        max_entries = max(1, int(settings.PRESET_CACHE_MAX_ENTRIES))
        if ttl == 0:
            return
        with self._lock:
            self._store[key] = (time.time() + ttl, copy.deepcopy(value))
            self._store.move_to_end(key)
            while len(self._store) > max_entries:
                self._store.popitem(last=False)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()

    def size(self) -> int:
        with self._lock:
            return len(self._store)


preset_cache = PresetResponseCache()
