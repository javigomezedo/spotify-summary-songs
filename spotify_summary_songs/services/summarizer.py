from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from ..config import get_settings
from .local_llm import LocalLLMClient


try:
    from openai import OpenAI  # type: ignore
except Exception:  # pragma: no cover - optional dependency handling
    OpenAI = None  # type: ignore


@dataclass
class SummaryResult:
    model: str
    summary: str


class Summarizer:
    def __init__(self) -> None:
        s = get_settings()
        self.provider = (s.SUMMARY_PROVIDER or "openai").lower()

        # OpenAI config
        self.api_key = s.OPENAI_API_KEY
        self.model = s.OPENAI_MODEL

        # Local LLM config
        self.local_llm_model = s.LOCAL_LLM_MODEL
        self.local_llm_temperature = s.LOCAL_LLM_TEMPERATURE
        self.local_llm_base_url = s.LOCAL_LLM_BASE_URL

        self._openai_client = None
        self._local_client: Optional[LocalLLMClient] = None

        if self.provider == "openai":
            if self.api_key and OpenAI is not None:
                self._openai_client = OpenAI(api_key=self.api_key)
        elif self.provider == "local":
            self._local_client = LocalLLMClient(
                base_url=self.local_llm_base_url,
                model=self.local_llm_model,
                temperature=self.local_llm_temperature,
            )

    def summarize(
        self, track_name: str, artist_name: str, lyrics_text: str
    ) -> SummaryResult:
        prompt = (
            "You are a music analyst. Given the full lyrics of a song, write a concise, neutral summary "
            "(approx. 120-180 words) in Spanish that captures: 1) main themes, 2) narrative (if any), "
            "3) tone/mood, 4) notable motifs or imagery, and 5) a single-sentence TL;DR at the end. "
            "Avoid quoting long lines. Song: '"
            + track_name
            + "' by "
            + artist_name
            + ".\n\nLyrics:\n"
            + lyrics_text
        )

        # Route based on provider
        if self.provider == "openai" and self._openai_client is not None:
            try:
                resp = self._openai_client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": "You are a helpful assistant."},
                        {"role": "user", "content": prompt},
                    ],
                    temperature=0.4,
                    max_tokens=350,
                )
                content = resp.choices[0].message.content or ""
                return SummaryResult(model=self.model, summary=content.strip())
            except Exception:
                # Fall through to heuristic fallback
                pass

        if self.provider == "local" and self._local_client is not None:
            try:
                res = self._local_client.summarize(prompt)
                model_id = res.model_id or f"local:{self.local_llm_model}"
                return SummaryResult(model=model_id, summary=res.text)
            except Exception:
                # Fall through to heuristic fallback
                pass

        # Fallback summarizer: simple heuristic compressing to key lines
        lines = [ln.strip() for ln in lyrics_text.splitlines() if ln.strip()]
        # Remove bracketed stage directions like [Chorus]
        import re

        cleaned = [re.sub(r"\[[^\]]+\]", "", ln).strip() for ln in lines]
        # Deduplicate while preserving order
        seen = set()
        unique = []
        for ln in cleaned:
            low = ln.lower()
            if low not in seen and len(ln.split()) >= 3:
                seen.add(low)
                unique.append(ln)
        excerpt = unique[:8]
        if not excerpt:
            excerpt = cleaned[:8] or [lyrics_text[:280]]
        summary = (
            f"Song '{track_name}' by {artist_name} centers on recurring themes found in these representative lines: "
            + "; ".join(excerpt)
            + "."
        )
        return SummaryResult(model="fallback-extractive", summary=summary)
