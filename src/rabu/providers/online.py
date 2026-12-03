"""Provider-neutral JSON HTTP adapter.

This adapter is intentionally vendor-neutral. A provider may be a free-tier
service, an OpenAI-compatible endpoint, or another user-configured service.
The application must not assume that a consumer chat subscription includes
API access.
"""

from __future__ import annotations

import base64
import json
from collections.abc import Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from rabu.config import ProviderConfig
from rabu.domain.models import AnalysisRequest, AnalysisResponse


class ProviderError(RuntimeError):
    """Raised when an online provider cannot return a valid response."""


Transport = Callable[[Request, float], bytes]


def _default_transport(request: Request, timeout: float) -> bytes:
    with urlopen(request, timeout=timeout) as response:
        return response.read()


class OnlineProvider:
    """Send redacted input to a configured endpoint and validate its response."""

    def __init__(self, config: ProviderConfig, transport: Transport = _default_transport) -> None:
        if not config.endpoint:
            raise ValueError("provider endpoint is required")
        self.config = config
        self.transport = transport

    def analyze(self, request: AnalysisRequest) -> AnalysisResponse:
        payload = {
            "source": request.source,
            "image_base64": base64.b64encode(request.screenshot).decode("ascii"),
        }
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if self.config.api_key:
            headers["Authorization"] = f"Bearer {self.config.api_key}"
        http_request = Request(
            self.config.endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        try:
            raw = self.transport(http_request, self.config.timeout_seconds)
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            raise ProviderError("online provider request failed") from exc
        try:
            decoded = json.loads(raw)
            if not isinstance(decoded, dict):
                raise TypeError("response must be a JSON object")
            return AnalysisResponse.from_mapping(decoded)
        except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
            raise ProviderError("online provider returned an invalid analysis response") from exc
