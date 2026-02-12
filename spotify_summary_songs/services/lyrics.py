from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from ..config import get_settings


@dataclass
class LyricsResult:
    provider: str
    language: Optional[str]
    text: str


class LyricsClient:
    """Fetch lyrics from LRCLIB (unofficial, public) as a practical stand-in for Spotify lyrics.

    Note: Spotify Web API does not expose lyrics. This project uses LRCLIB as a best-effort source.
    """

    def __init__(self) -> None:
        self.settings = get_settings()
        self.base_url = self.settings.LRCLIB_BASE_URL.rstrip("/")
        self.session = httpx.Client(timeout=15.0)

    @retry(wait=wait_exponential(multiplier=0.5, max=6), stop=stop_after_attempt(3))
    def search(self, track_name: str, artist_name: str, album_name: Optional[str] = None, duration_ms: Optional[int] = None) -> Optional[LyricsResult]:
        params = {
            "track_name": track_name,
            "artist_name": artist_name,
        }
        if album_name:
            params["album_name"] = album_name
        if duration_ms:
            # LRCLIB expects seconds
            params["duration"] = int(duration_ms // 1000)

        resp = self.session.get(f"{self.base_url}/search", params=params)
        resp.raise_for_status()
        data = resp.json()
        if not data:
            return None
        # Pick the first result with plainLyrics or syncedLyrics
        for item in data:
            text = item.get("plainLyrics") or item.get("syncedLyrics")
            if text:
                return LyricsResult(provider="lrclib", language=item.get("language") or None, text=text)
        return None
