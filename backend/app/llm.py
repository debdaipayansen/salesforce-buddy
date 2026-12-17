"""Thin wrapper around the Anthropic (Claude) Messages API.

The rest of the app only calls `generate()`, so the LLM provider can be swapped
here (or mocked in tests) without touching any endpoint.
"""
from typing import Optional

import httpx

from .config import settings

API_URL = "https://api.anthropic.com/v1/messages"
API_VERSION = "2026-10-21"
MAX_TOKENS = 8000  # covers Claude's thinking plus the visible reply

# Current Claude models reject temperature/top_p. Effort is the control instead:
# "low" is fastest and cheapest, "medium" balanced, "high" most thorough.
EFFORT_LEVELS = {"low", "medium", "high"}


class LLMError(Exception):
    """Raised when the LLM cannot produce an answer. `status` is the HTTP code to return."""

    def __init__(self, message: str, status: int = 502):
        super().__init__(message)
        self.status = status


def _headers() -> dict:
    headers = {
        "Authorization": f"Bearer {settings.anthropic_api_key}",
        "anthropic-version": API_VERSION,
        "content-type": "application/json",
    }
    # Only needed for API keys that are not scoped to a single workspace.
    if settings.anthropic_workspace_id:
        headers["anthropic-workspace-id"] = settings.anthropic_workspace_id
    return headers


def generate(
    messages: list[dict],
    system_prompt: Optional[str] = None,
    effort: Optional[str] = None,
) -> str:
    """messages: [{"role": "user" | "assistant", "text": "..."}] in conversation order.

    effort: "low" | "medium" | "high". Defaults to CLAUDE_EFFORT from backend/.env.
    """
    return generate_with_usage(messages, system_prompt, effort)["text"]


def generate_with_usage(
    messages: list[dict],
    system_prompt: Optional[str] = None,
    effort: Optional[str] = None,
    model: Optional[str] = None,
) -> dict:
    """Like generate(), but returns {"text", "usage", "model"} and accepts a model
    override. Used by the evaluation harness (eval/) to log token counts and to
    run a different judge model."""
    if not settings.anthropic_api_key:
        raise LLMError(
            "The assistant is not configured yet: ANTHROPIC_API_KEY is missing in backend/.env.",
            status=503,
        )

    level = effort or settings.claude_effort
    body: dict = {
        "model": model or settings.claude_model,
        "max_tokens": MAX_TOKENS,
        "messages": [
            {"role": "assistant" if m["role"] == "assistant" else "user", "content": m["text"]}
            for m in messages
        ],
    }
    if level in EFFORT_LEVELS:
        body["output_config"] = {"effort": level}
    if system_prompt:
        body["system"] = system_prompt

    try:
        resp = httpx.post(
            API_URL,
            json=body,
            headers=_headers(),
            timeout=120,
        )
    except httpx.HTTPError as exc:
        raise LLMError(f"Could not reach Claude: {exc.__class__.__name__}.") from exc

    if resp.status_code != 200:
        detail = ""
        try:
            detail = resp.json().get("error", {}).get("message", "")
        except (ValueError, AttributeError):
            pass
        hints = {
            401: "Check ANTHROPIC_API_KEY in backend/.env.",
            404: "Check CLAUDE_MODEL in backend/.env.",
            429: "Rate limit reached. Wait a moment and try again.",
            529: "Claude is busy right now. Try again shortly.",
        }
        message = f"Claude returned an error ({resp.status_code}). {detail} {hints.get(resp.status_code, '')}"
        raise LLMError(" ".join(message.split()))

    try:
        data = resp.json()
        # The reply can contain thinking blocks as well as text; show only the text.
        text = "".join(
            block.get("text", "") for block in data["content"] if block.get("type") == "text"
        ).strip()
    except (KeyError, ValueError, TypeError, AttributeError) as exc:
        raise LLMError("Claude returned a response the app could not read.") from exc
    if not text:
        raise LLMError("Claude returned an empty response. Try rephrasing the question.")
    return {"text": text, "usage": data.get("usage", {}), "model": data.get("model", body["model"])}
