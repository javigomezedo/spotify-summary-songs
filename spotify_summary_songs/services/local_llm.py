from __future__ import annotations

import json
from typing import Any, Optional
from dataclasses import dataclass

import httpx


@dataclass
class LocalLLMResult:
    text: str
    model_id: Optional[str] = None


class LocalLLMClient:
    """Client for a local LLM server (e.g., LM Studio) exposing POST /api/v1/chat.

    Expected request shape (example provided by user):
        {
          "model": "qwen/qwen3-vl-8b",
          "input": "You are an expert AI analyst generating ...",
          "temperature": 0.3
        }

    Response format can vary by server; we try common fields such as
    'output', 'message.content', or 'choices[0].message.content'.
    """

    def __init__(
        self,
        base_url: str,
        model: str,
        temperature: float = 0.3,
        timeout: float = 120.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.temperature = temperature
        self.timeout = timeout

    def summarize(self, prompt: str) -> LocalLLMResult:
        url = f"{self.base_url}/api/v1/chat"
        payload = {
            "model": self.model,
            "input": prompt,
            "temperature": self.temperature,
        }
        try:
            resp = httpx.post(url, json=payload, timeout=self.timeout)
            resp.raise_for_status()
        except Exception as e:
            raise RuntimeError(f"Local LLM request failed: {e}")

        try:
            data: Any = resp.json()
        except json.JSONDecodeError:
            # Fallback to raw text if server returned plain text
            return LocalLLMResult(text=resp.text.strip(), model_id=None)

        model_id = None
        if isinstance(data, dict):
            model_id = data.get("model_instance_id") or data.get("model")

        text = self._extract_text(data)
        if not text:
            # Last resort: dump JSON to string
            text = json.dumps(data)
        return LocalLLMResult(text=text.strip(), model_id=model_id)

    @staticmethod
    def _extract_text(data: Any) -> str:
        # Common direct field
        if isinstance(data, dict):
            output = data.get("output")
            # Handle output as string
            if isinstance(output, str):
                return LocalLLMClient._flatten_content_str(output)
            # Handle output as list of messages as per provided schema
            if isinstance(output, list) and output:
                # Collect any 'content' strings
                contents: list[str] = []
                for item in output:
                    if isinstance(item, dict) and isinstance(item.get("content"), str):
                        contents.append(
                            LocalLLMClient._flatten_content_str(item["content"])
                        )
                    elif isinstance(item, str):
                        contents.append(LocalLLMClient._flatten_content_str(item))
                if contents:
                    return "\n\n".join(contents)

            # LM Studio sometimes returns {'message': {'role': 'assistant', 'content': '...'}}
            msg = data.get("message")
            if isinstance(msg, dict) and isinstance(msg.get("content"), str):
                return msg["content"]

            # OpenAI-like shape
            choices = data.get("choices")
            if isinstance(choices, list) and choices:
                choice0 = choices[0]
                if isinstance(choice0, dict):
                    message = choice0.get("message")
                    if isinstance(message, dict) and isinstance(
                        message.get("content"), str
                    ):
                        return message["content"]

            # Direct 'content'
            if isinstance(data.get("content"), str):
                return data["content"]

        # If it's a string already
        if isinstance(data, str):
            return data

        # If it's a list of strings
        if isinstance(data, list) and all(isinstance(x, str) for x in data):
            return "\n".join(data)

        return ""

    @staticmethod
    def _flatten_content_str(s: str) -> str:
        """If the server returns JSON-as-string (e.g., with 'intro' and 'items'),
        flatten it into readable plaintext. Otherwise return as-is.
        """
        try:
            obj = json.loads(s)
        except Exception:
            return s

        # Dict with possible 'intro' and 'items' structure
        if isinstance(obj, dict):
            lines: list[str] = []
            intro = obj.get("intro")
            if isinstance(intro, str) and intro.strip():
                lines.append(intro.strip())

            items = obj.get("items")
            if isinstance(items, list):
                for it in items:
                    if isinstance(it, dict):
                        title = it.get("title")
                        if isinstance(title, str) and title.strip():
                            lines.append(title.strip())
                        summary_list = it.get("summary")
                        if isinstance(summary_list, list):
                            for x in summary_list:
                                if isinstance(x, str) and x.strip():
                                    lines.append(f"- {x.strip()}")
            if lines:
                return "\n".join(lines)

            # Generic flatten of string-ish values
            flat: list[str] = []
            for v in obj.values():
                if isinstance(v, str) and v.strip():
                    flat.append(v.strip())
                elif isinstance(v, list) and all(isinstance(x, str) for x in v):
                    flat.extend([x for x in v if x.strip()])
            if flat:
                return "\n".join(flat)

        # List of strings or dicts with 'content'
        if isinstance(obj, list):
            parts: list[str] = []
            for el in obj:
                if isinstance(el, str) and el.strip():
                    parts.append(el.strip())
                elif isinstance(el, dict) and isinstance(el.get("content"), str):
                    parts.append(el["content"].strip())
            if parts:
                return "\n".join(parts)

        # Fallback to original string
        return s
