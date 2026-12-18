"""Free-tier regional speech synthesis using Microsoft Edge Neural TTS (edge-tts)."""

from __future__ import annotations

import uuid
from pathlib import Path

import edge_tts

from app.config import get_language_config, settings


async def synthesize_speech(text: str, language_code: str) -> str | None:
    """
    Generate an MP3 voice note in the requested Indian regional language via edge-tts.
    Returns the public URL path (/media/audio/<file>.mp3) or None if synthesis fails.
    """
    clean_text = (text or "").strip()
    if not clean_text:
        return None

    lang_cfg = get_language_config(language_code)
    filename = f"reply_{lang_cfg.code}_{uuid.uuid4().hex[:10]}.mp3"
    output_path: Path = settings.AUDIO_DIR / filename

    try:
        communicate = edge_tts.Communicate(clean_text, lang_cfg.edge_voice)
        await communicate.save(str(output_path))
        if output_path.exists() and output_path.stat().st_size > 0:
            return f"/media/audio/{filename}"
    except Exception:
        # Gracefully degrade if offline or TTS service temporarily unreachable
        if output_path.exists():
            output_path.unlink(missing_ok=True)
        return None
    return None
