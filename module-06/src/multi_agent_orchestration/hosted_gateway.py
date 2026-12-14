"""Bounded Gemini Developer API adapter for the supervised child process."""

import asyncio
import json

import httpx

from .hosted_policy import allowed_hosted_target, valid_api_key
from .live_contracts import (
    MAX_TOKEN_COUNT,
    ExecutionClass,
    ModelUsage,
    role_schema,
)
from .live_errors import LiveExecutionError
from .live_errors import LiveFailureCategory as Failure
from .model_gateway import ModelReply, ModelRequest

API_ROOT = "https://generativelanguage.googleapis.com/v1beta/models"
MAX_HTTP_BODY = 64_000


class RunCredential:
    """Single-use transfer between the application action and the worker pipe."""

    def __init__(self, value: str):
        if not valid_api_key(value):
            raise LiveExecutionError(Failure.PROVIDER_AUTHENTICATION_FAILED)
        self._value = value

    def take(self) -> str:
        value, self._value = self._value, ""
        return value

    def clear(self) -> None:
        self._value = ""


def _contains_key(value: object, api_key: str) -> bool:
    if isinstance(value, str):
        return api_key in value
    if isinstance(value, dict):
        return any(
            _contains_key(key, api_key) or _contains_key(item, api_key)
            for key, item in value.items()
        )
    return isinstance(value, list) and any(
        _contains_key(item, api_key) for item in value
    )


def _reply(request: ModelRequest, body: bytearray, api_key: str) -> ModelReply:
    data = json.loads(body)
    if data["modelVersion"] != request.selection.model:
        raise LiveExecutionError(Failure.UNEXPECTED_PROVIDER_FAILURE)
    (candidate,) = data["candidates"]
    if candidate["finishReason"] == "MAX_TOKENS":
        raise LiveExecutionError(Failure.OUTPUT_TOO_LARGE)
    if candidate["finishReason"] != "STOP":
        raise LiveExecutionError(Failure.PROVIDER_SERVICE_FAILED)
    parts = candidate["content"]["parts"]
    # A trailing part may carry only an opaque thought signature and no text.
    text = "".join(
        part["text"]
        for part in parts
        if not part.get("thought") and set(part) != {"thoughtSignature"}
    )
    if len(text.encode()) > request.max_reply_bytes:
        raise LiveExecutionError(Failure.OUTPUT_TOO_LARGE)
    # The key is never sent as content. Also reject literal and JSON-escaped
    # reflections before any content can reach the graph or presentation.
    if api_key in text:
        raise LiveExecutionError(Failure.UNEXPECTED_PROVIDER_FAILURE)
    try:
        parsed = json.loads(text)
    except ValueError:
        parsed = None  # Canonical role validation handles malformed content.
    if _contains_key(parsed, api_key):
        raise LiveExecutionError(Failure.UNEXPECTED_PROVIDER_FAILURE)
    usage = data.get("usageMetadata", {})
    prompt = usage.get("promptTokenCount")
    visible = usage.get("candidatesTokenCount")
    thinking = usage.get("thoughtsTokenCount", 0)
    if any(
        count is not None
        and (type(count) is not int or not 0 <= count <= MAX_TOKEN_COUNT)
        for count in (prompt, visible, thinking)
    ):
        raise LiveExecutionError(Failure.UNEXPECTED_PROVIDER_FAILURE)
    output = None if visible is None or thinking is None else visible + thinking
    if output is not None and output > request.max_output_tokens:
        raise LiveExecutionError(Failure.OUTPUT_TOO_LARGE)
    return ModelReply(
        selection=request.selection,
        text=text,
        usage=ModelUsage(input_tokens=prompt, output_tokens=output),
    )


def _status_category(status: int) -> Failure:
    if status == 401:
        return Failure.PROVIDER_AUTHENTICATION_FAILED
    if status in (402, 403):  # 402: the key's prepaid project has no balance.
        return Failure.PROVIDER_AUTHORIZATION_FAILED
    if status == 429:
        return Failure.RATE_LIMITED
    return Failure.PROVIDER_SERVICE_FAILED


def _bad_request_category(body: bytearray) -> Failure:
    # A 400 can represent an invalid key or a request/configuration error.
    # Only a known machine reason may change the closed category.
    try:
        if any(
            detail.get("reason") == "API_KEY_INVALID"
            for detail in json.loads(body)["error"].get("details", ())
        ):
            return Failure.PROVIDER_AUTHENTICATION_FAILED
    except (ValueError, TypeError, AttributeError, KeyError):
        pass
    return Failure.PROVIDER_SERVICE_FAILED


class GeminiGateway:
    def __init__(
        self, api_key: str, *, transport: httpx.AsyncBaseTransport | None = None
    ):
        if not valid_api_key(api_key):
            raise LiveExecutionError(Failure.PROVIDER_AUTHENTICATION_FAILED)
        self._api_key = api_key
        self._transport = transport

    async def complete(self, request: ModelRequest) -> ModelReply:
        selection = request.selection
        if (
            selection.execution_class != ExecutionClass.HOSTED_MODEL_INFERENCE
            or not allowed_hosted_target(selection.provider, selection.model)
            or self._api_key in request.prompt
        ):
            raise LiveExecutionError(Failure.UNEXPECTED_PROVIDER_FAILURE)
        try:
            async with (
                asyncio.timeout(request.timeout_ms / 1000),
                httpx.AsyncClient(
                    trust_env=False,
                    follow_redirects=False,
                    transport=self._transport,
                    timeout=request.timeout_ms / 1000,
                ) as client,
                client.stream(
                    "POST",
                    f"{API_ROOT}/{selection.model}:generateContent",
                    headers={
                        "x-goog-api-key": self._api_key,
                        "accept-encoding": "identity",
                    },
                    json={
                        "contents": [
                            {"role": "user", "parts": [{"text": request.prompt}]}
                        ],
                        "generationConfig": {
                            "candidateCount": 1,
                            "maxOutputTokens": request.max_output_tokens,
                            "responseMimeType": "application/json",
                            # Same authoritative role schema the local adapter
                            # sends. Application validation still decides.
                            "responseJsonSchema": role_schema(
                                request.role
                            ).model_json_schema(),
                            "thinkingConfig": {"thinkingLevel": "MINIMAL"},
                        },
                    },
                ) as response,
            ):
                if response.status_code not in (200, 400):
                    raise LiveExecutionError(_status_category(response.status_code))
                body = bytearray()
                async for chunk in response.aiter_raw(chunk_size=8192):
                    if len(body) + len(chunk) > MAX_HTTP_BODY:
                        raise LiveExecutionError(Failure.OUTPUT_TOO_LARGE)
                    body.extend(chunk)
                if response.status_code == 400:
                    raise LiveExecutionError(_bad_request_category(body))
                return _reply(request, body, self._api_key)
        except LiveExecutionError as error:
            category = error.category
        except (TimeoutError, httpx.TimeoutException):
            category = Failure.TIMED_OUT
        except httpx.TransportError:
            category = Failure.CONNECTION_FAILED
        except Exception:
            category = Failure.UNEXPECTED_PROVIDER_FAILURE
        raise LiveExecutionError(category) from None


def hosted_gateway(api_key: str) -> GeminiGateway:
    """Reviewed worker entry point. The credential arrives only over stdin."""
    return GeminiGateway(api_key)
