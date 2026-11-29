"""Text-to-speech provider. The browser's own voice is the keyless implementation."""
import base64
import logging

import httpx

from .. import config

log = logging.getLogger("relay.speech")
SARVAM_URL = "https://api.sarvam.ai/text-to-speech"
MAX_CHARS = 2500


def provider() -> str:
    return "sarvam" if config.env("SARVAM_API_KEY") else "browser"


def synthesise(text: str, lang: str) -> bytes | None:
    """WAV audio from Sarvam, or None so the browser speaks instead."""
    if provider() != "sarvam":
        return None
    try:
        res = httpx.post(SARVAM_URL, timeout=15,
                         headers={"api-subscription-key": config.env("SARVAM_API_KEY")},
                         json={"text": text[:MAX_CHARS], "language_code": lang, "model": "bulbul:v3"})
        res.raise_for_status()
        return base64.b64decode(res.json()["audios"][0])
    except (httpx.HTTPError, KeyError, IndexError, ValueError) as error:
        log.warning("Sarvam TTS failed (%s); the browser voice will be used", type(error).__name__)
        return None
