"""Provider-neutral JSON HTTP adapter.

Supports OpenAI-compatible endpoints (Groq, OpenRouter, GitHub Models, Ollama /v1,
LM Studio), native Ollama /api/chat, and Gemini generateContent endpoints, with
automatic retries on transient HTTP 429/503 responses and optional fallback endpoints.
"""

from __future__ import annotations

import base64
import json
import time
from collections.abc import Callable
from typing import Any, cast
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from rabu.config import ProviderConfig, is_local_endpoint
from rabu.domain.models import AnalysisRequest, AnalysisResponse


class ProviderError(RuntimeError):
    """Raised when an online provider cannot return a valid response."""


Transport = Callable[[Request, float], bytes]
Sleeper = Callable[[float], None]

_TRANSIENT_HTTP_CODES = frozenset({429, 500, 502, 503, 504})


def _default_transport(request: Request, timeout: float) -> bytes:
    with urlopen(request, timeout=timeout) as response:
        return cast(bytes, response.read())


class OnlineProvider:
    """Send redacted input to a configured endpoint and validate its response."""

    def __init__(
        self,
        config: ProviderConfig,
        transport: Transport = _default_transport,
        *,
        max_retries: int = 2,
        backoff_seconds: float = 0.8,
        sleeper: Sleeper = time.sleep,
    ) -> None:
        if not config.endpoint:
            raise ValueError("RABU_PROVIDER_ENDPOINT is required")
        if not config.api_key and not is_local_endpoint(config.endpoint):
            raise ValueError("RABU_PROVIDER_API_KEY is required")
        self.config = config
        self.transport = transport
        self.max_retries = max(0, max_retries)
        self.backoff_seconds = max(0.0, backoff_seconds)
        self.sleeper = sleeper

    def analyze(self, request: AnalysisRequest) -> AnalysisResponse:
        targets = [
            (self.config.endpoint, self.config.api_key, self.config.model, self.config.timeout_seconds),
        ]
        if self.config.fallback_endpoint:
            same_host = (
                urlparse(self.config.fallback_endpoint).netloc.lower()
                == urlparse(self.config.endpoint).netloc.lower()
            )
            fallback_key = self.config.fallback_api_key or (
                self.config.api_key if same_host else None
            )
            targets.append(
                (
                    self.config.fallback_endpoint,
                    fallback_key,
                    self.config.fallback_model or self.config.model,
                    self.config.fallback_timeout_seconds,
                )
            )

        errors: list[str] = []
        for endpoint, api_key, model, timeout in targets:
            try:
                return self._analyze_target(request, endpoint, api_key, model, timeout)
            except ProviderError as exc:
                host = urlparse(endpoint).netloc or endpoint
                errors.append(f"{host}: {exc}")
        raise ProviderError("All configured providers failed: " + " | ".join(errors))

    def _analyze_target(
        self,
        request: AnalysisRequest,
        endpoint: str,
        api_key: str | None,
        model: str | None,
        timeout: float,
    ) -> AnalysisResponse:
        http_request = _build_http_request(request, endpoint, api_key, model)
        raw = self._send_with_retries(http_request, timeout)
        try:
            decoded = json.loads(raw)
            text = _extract_response_text(decoded, endpoint)
            return AnalysisResponse.from_mapping(json.loads(_strip_json_fence(text)))
        except (ValueError, TypeError, KeyError, IndexError, json.JSONDecodeError) as exc:
            raise ProviderError("Provider returned an invalid analysis response") from exc

    def _send_with_retries(self, http_request: Request, timeout: float) -> bytes:
        for attempt in range(self.max_retries + 1):
            try:
                return self.transport(http_request, timeout)
            except HTTPError as exc:
                if exc.code in _TRANSIENT_HTTP_CODES and attempt < self.max_retries:
                    if self.backoff_seconds > 0:
                        self.sleeper(self.backoff_seconds * (2**attempt))
                    continue
                raise ProviderError(_http_error_message(exc)) from exc
            except (URLError, TimeoutError, OSError) as exc:
                detail = str(getattr(exc, "reason", exc)).strip()
                raise ProviderError(f"Provider request failed: {detail[:240]}") from exc
        raise ProviderError("Provider request failed after retries")


def _detect_protocol(endpoint: str) -> str:
    lowered = endpoint.lower()
    if "/chat/completions" in lowered:
        return "openai"
    if "/api/chat" in lowered:
        return "ollama"
    return "gemini"


def _build_http_request(
    request: AnalysisRequest,
    endpoint: str,
    api_key: str | None,
    model: str | None,
) -> Request:
    image_base64 = base64.b64encode(request.screenshot).decode("ascii")
    mime_type = _image_mime(request.screenshot)
    prompt = _ANALYSIS_PROMPT
    if request.uia_metadata:
        prompt += "\nVisible UI Automation controls (use only to improve matching):\n" + json.dumps(
            list(request.uia_metadata), separators=(",", ":")
        )

    protocol = _detect_protocol(endpoint)
    headers = {"Content-Type": "application/json", "Accept": "application/json"}

    if protocol == "openai":
        if not model:
            raise ProviderError("RABU_PROVIDER_MODEL is required for OpenAI-compatible endpoints")
        payload: dict[str, Any] = {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{image_base64}"}},
                    ],
                }
            ],
            "response_format": {"type": "json_object"},
        }
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
    elif protocol == "ollama":
        if not model:
            raise ProviderError("RABU_PROVIDER_MODEL is required for Ollama endpoints")
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt, "images": [image_base64]}],
            "format": "json",
            "stream": False,
        }
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
    else:
        payload = {
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {"text": prompt},
                        {"inlineData": {"mimeType": mime_type, "data": image_base64}},
                    ],
                }
            ],
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseSchema": RESPONSE_SCHEMA,
            },
        }
        if api_key:
            headers["x-goog-api-key"] = api_key

    return Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )


def _extract_response_text(decoded: dict[str, Any], endpoint: str) -> str:
    protocol = _detect_protocol(endpoint)
    if protocol == "openai":
        content = decoded["choices"][0]["message"]["content"]
        if isinstance(content, list):
            return "".join(str(part.get("text", "")) for part in content if isinstance(part, dict))
        return str(content)
    if protocol == "ollama":
        return str(decoded["message"]["content"])
    return str(decoded["candidates"][0]["content"]["parts"][0]["text"])


def _strip_json_fence(value: str) -> str:
    text = value.strip()
    if text.startswith("```") and text.endswith("```"):
        text = text.split("\n", 1)[1].rsplit("\n", 1)[0]
    return text.strip()


def _http_error_message(error: HTTPError) -> str:
    """Return a safe provider diagnostic without including request contents."""
    detail = ""
    try:
        payload = json.loads(error.read())
        err = payload.get("error", {})
        if isinstance(err, dict):
            detail = str(err.get("message", "")).strip()
        elif isinstance(err, str):
            detail = err.strip()
        if not detail and isinstance(payload, dict):
            detail = str(payload.get("message", "")).strip()
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    if detail:
        return f"Provider request failed (HTTP {error.code}): {detail[:240]}"
    return f"Provider request failed (HTTP {error.code})"


def _image_mime(data: bytes) -> str:
    """Identify common screenshot formats from their bytes."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"BM"):
        return "image/bmp"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "image/webp"
    raise ProviderError("selected file is not a supported PNG, JPEG, BMP, GIF, or WebP image")


_ANALYSIS_PROMPT = """Analyze the supplied screenshot as a coding or software-workflow tutor.
Return ONLY valid JSON matching this exact shape:
{
  "mode": "bug" or "workflow",
  "title": "short title",
  "summary": "short summary",
  "hints": [{"level": 1, "title": "...", "text": "..."}, ... four levels ...],
  "steps": [{"number": 1, "title": "...", "explanation": "...", "highlight_target": null or {"x": 0, "y": 0, "width": 1, "height": 1}}, ... 10 to 20 steps ...],
  "ignored_features": ["advanced feature intentionally omitted", ...],
  "highlight_target": null or {"x": 0, "y": 0, "width": 1, "height": 1}
}
For bug mode, provide exactly four hints with levels 1, 2, 3, and 4 and no steps.
For workflow mode, provide 10 to 20 steps and list advanced features intentionally ignored.
For each workflow step, identify a visible UI icon or button by meaning and return
its normalized screenshot rectangle (all values 0..1000); return null when it is
not visible. Match UI Automation controls to exact bounds when metadata is supplied.
Do not include Markdown fences or commentary."""


RESPONSE_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "mode": {"type": "STRING", "enum": ["bug", "workflow"]},
        "title": {"type": "STRING"},
        "summary": {"type": "STRING"},
        "hints": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "level": {"type": "INTEGER"},
                    "title": {"type": "STRING"},
                    "text": {"type": "STRING"},
                },
                "required": ["level", "title", "text"],
            },
        },
        "steps": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "number": {"type": "INTEGER"},
                    "title": {"type": "STRING"},
                    "explanation": {"type": "STRING"},
                    "highlight_target": {
                        "type": "OBJECT",
                        "nullable": True,
                        "properties": {
                            "x": {"type": "INTEGER"}, "y": {"type": "INTEGER"},
                            "width": {"type": "INTEGER"}, "height": {"type": "INTEGER"},
                        },
                        "required": ["x", "y", "width", "height"],
                    },
                },
                "required": ["number", "title", "explanation"],
            },
        },
        "ignored_features": {"type": "ARRAY", "items": {"type": "STRING"}},
        "highlight_target": {
            "type": "OBJECT",
            "nullable": True,
            "properties": {
                "x": {"type": "INTEGER"},
                "y": {"type": "INTEGER"},
                "width": {"type": "INTEGER"},
                "height": {"type": "INTEGER"},
            },
            "required": ["x", "y", "width", "height"],
        },
    },
    "required": ["mode", "title", "summary", "hints", "steps", "ignored_features"],
}
