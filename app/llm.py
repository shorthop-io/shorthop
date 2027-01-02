"""Model providers for the built-in triage engine (triage.md P4). Two, deliberately:

* `anthropic` — Claude through the official `anthropic` SDK. Default model `claude-opus-5-5`.
  Thinking stays on (adaptive; Opus 5.5 cannot switch it off) and depth is set with
  `output_config.effort`. Tool choice is always `auto` (Opus 5.5 refuses forced tool use), and
  `none` for the closing request after a limit hit. The system prompt and tool list are cached
  (they are the same for every incident, so most of a run's input is a cache read). Server-side
  refusal fallback (`fallbacks: "default"`) is on for the models that support it, on the Claude
  API only: an incident about, say, a security alert must not end in a silent refusal.
* `openai_compatible` — any `/chat/completions` endpoint (Azure OpenAI, vLLM, Ollama, a local
  model). This is how an operator who must not send alert text off-site runs triage at all.

Both are normalised to one `Turn`, so the engine has one loop. Costs are ESTIMATES from a
price table and say so; an unknown model's cost is None, never 0.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

import requests

from . import config as cfg, i18n
from . import delivery
from .i18n import text

DEFAULT_MODELS = {"anthropic": "claude-opus-5-5", "openai_compatible": ""}
PROVIDERS = tuple(DEFAULT_MODELS)
EFFORTS = ("low", "medium", "high")
MAX_OUTPUT_TOKENS = 16_000

# USD per 1M tokens: (input, output, cache read). Cache writes are 1.25x input.
PRICES = {
    "claude-fable-5-1": (10.0, 50.0, 0.25),
    "claude-opus-5-5": (4.0, 20.0, 0.20),
    "claude-opus-5": (5.0, 25.0, 0.50),
    "claude-sonnet-5-5": (2.0, 10.0, 0.20),
    "claude-sonnet-5": (2.0, 10.0, 0.20),
    "claude-haiku-5-5": (0.10, 0.50, 0.01),
}
# Server-side refusal fallback: Claude API only, these models only.
FALLBACK_MODELS = {"claude-fable-5-1", "claude-opus-5-5", "claude-opus-5", "claude-sonnet-5-5"}
FALLBACK_BETA = "server-side-fallback-2026-07-01"


class LlmError(Exception):
    """A request that failed. `retry` says whether trying again later can help."""

    def __init__(self, message: str, retry: bool = True):
        super().__init__(message)
        self.retry = retry


@dataclass
class ToolCall:
    id: str
    name: str
    input: dict


@dataclass
class Turn:
    text: str
    tool_calls: list[ToolCall]
    stop: str                       # end | tool | max_tokens | refusal
    model: str
    usage: dict = field(default_factory=dict)   # input, output, cache_read, cache_write
    message: Any = None             # the assistant message to append, in the provider's shape
    refusal_reason: str | None = None


def estimate_cost(model: str, usage: dict) -> float | None:
    p = PRICES.get(model)
    if p is None:
        return None
    i, o, cr = p
    return round((usage.get("input", 0) * i + usage.get("output", 0) * o
                  + usage.get("cache_read", 0) * cr + usage.get("cache_write", 0) * i * 1.25) / 1e6, 6)


class Anthropic:
    def __init__(self, model: str | None, api_key: str | None, base_url: str | None,
                 effort: str | None):
        import anthropic

        self.sdk = anthropic
        self.model = model or DEFAULT_MODELS["anthropic"]
        self.effort = effort or "medium"
        if base_url:
            err = delivery.webhook_destination_error(base_url, text("the model URL"))
            if err:
                raise LlmError(err, retry=False)
        if not api_key:
            raise LlmError(text("no API key on the triage profile"), retry=False)
        self.client = anthropic.Anthropic(api_key=api_key, base_url=base_url or None,
                                          timeout=cfg.TRIAGE_LLM_TIMEOUT_SECONDS, max_retries=2)
        self.fallbacks = self.model in FALLBACK_MODELS and not base_url

    def tools(self, specs: list[dict]) -> list[dict]:
        out = [{"name": s["name"], "description": s["description"][:1000],
                "input_schema": s["input_schema"]} for s in specs]
        if out:   # the tool list is the same for every incident: cache it with the system prompt
            out[-1] = {**out[-1], "cache_control": {"type": "ephemeral"}}
        return out

    def user(self, text: str) -> dict:
        return {"role": "user", "content": text}

    def tool_results(self, results: list[tuple[str, str, bool]]) -> dict:
        # ALL results in ONE user message, as the API expects for parallel calls.
        return {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": tid, "content": text or "(empty)",
             **({"is_error": True} if err else {})} for tid, text, err in results]}

    def complete(self, system: str, messages: list, tools: list[dict], allow_tools: bool) -> Turn:
        sdk = self.sdk
        kw: dict = dict(model=self.model, max_tokens=MAX_OUTPUT_TOKENS,
                        system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
                        messages=messages, output_config={"effort": self.effort})
        if tools:
            kw["tools"] = tools
            kw["tool_choice"] = {"type": "auto" if allow_tools else "none"}
        try:
            if self.fallbacks:
                resp = self.client.beta.messages.create(betas=[FALLBACK_BETA], fallbacks="default", **kw)
            else:
                resp = self.client.messages.create(**kw)
        except sdk.AuthenticationError:
            raise LlmError(i18n.text("the model provider refused the API key"), retry=False) from None
        except sdk.PermissionDeniedError:
            raise LlmError(i18n.text("the API key may not use this model"), retry=False) from None
        except sdk.NotFoundError:
            raise LlmError(i18n.text("unknown model {model}", model=self.model), retry=False) from None
        except sdk.BadRequestError as e:
            raise LlmError(i18n.text("the model provider rejected the request: {why}", why=e.message[:450]), retry=False) from None
        except sdk.RateLimitError:
            raise LlmError(i18n.text("rate limited by the model provider")) from None
        except sdk.APIStatusError as e:
            raise LlmError(i18n.text("model provider error {code}", code=e.status_code)) from None
        except sdk.APIConnectionError:
            raise LlmError(i18n.text("could not reach the model provider")) from None
        text = "\n".join(b.text for b in resp.content if b.type == "text").strip()
        calls = [ToolCall(b.id, b.name, dict(b.input or {})) for b in resp.content if b.type == "tool_use"]
        u = resp.usage
        usage = {"input": u.input_tokens or 0, "output": u.output_tokens or 0,
                 "cache_read": getattr(u, "cache_read_input_tokens", 0) or 0,
                 "cache_write": getattr(u, "cache_creation_input_tokens", 0) or 0}
        stop = {"tool_use": "tool", "max_tokens": "max_tokens", "refusal": "refusal"}.get(resp.stop_reason, "end")
        reason = None
        if stop == "refusal":
            details = getattr(resp, "stop_details", None)
            reason = getattr(details, "category", None) or "declined"
        # The WHOLE content goes back, thinking blocks included and unchanged.
        return Turn(text=text, tool_calls=calls, stop=stop, model=resp.model or self.model, usage=usage,
                    message={"role": "assistant", "content": resp.content}, refusal_reason=reason)


class OpenAICompatible:
    def __init__(self, model: str | None, api_key: str | None, base_url: str | None,
                 effort: str | None):
        if not base_url:
            raise LlmError(text("an OpenAI-compatible profile needs a base URL"), retry=False)
        if not model:
            raise LlmError(text("an OpenAI-compatible profile needs a model name"), retry=False)
        err = delivery.webhook_destination_error(base_url, text("the model URL"))
        if err:
            raise LlmError(err, retry=False)
        self.model, self.api_key = model, api_key
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.system_message = None

    def tools(self, specs: list[dict]) -> list[dict]:
        return [{"type": "function", "function": {"name": s["name"], "description": s["description"][:1000],
                                                  "parameters": s["input_schema"]}} for s in specs]

    def user(self, text: str) -> dict:
        return {"role": "user", "content": text}

    def tool_results(self, results: list[tuple[str, str, bool]]) -> list[dict]:
        return [{"role": "tool", "tool_call_id": tid,
                 "content": (f"ERROR: {text}" if err else text) or "(empty)"} for tid, text, err in results]

    def complete(self, system: str, messages: list, tools: list[dict], allow_tools: bool) -> Turn:
        body: dict = {"model": self.model, "max_tokens": MAX_OUTPUT_TOKENS,
                      "messages": [{"role": "system", "content": system}, *messages]}
        if tools:
            body["tools"] = tools
            body["tool_choice"] = "auto" if allow_tools else "none"
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        try:
            resp = requests.post(self.url, json=body, headers=headers,
                                 timeout=cfg.TRIAGE_LLM_TIMEOUT_SECONDS, allow_redirects=False)
        except requests.RequestException as e:
            raise LlmError(text("could not reach the model ({kind})", kind=type(e).__name__)) from None
        if resp.status_code in (401, 403):
            raise LlmError(text("the model endpoint refused the API key"), retry=False)
        if resp.status_code == 429 or resp.status_code >= 500:
            raise LlmError(text("model endpoint error {code}", code=resp.status_code))
        if not 200 <= resp.status_code < 300:
            raise LlmError(text("the model endpoint rejected the request ({code}): {value}", code=resp.status_code, value=resp.text[:300]), retry=False)
        try:
            data = resp.json()
            choice = data["choices"][0]
            msg = choice["message"]
        except (ValueError, KeyError, IndexError, TypeError):
            raise LlmError(text("the model endpoint answered something that is not a chat completion"),
                           retry=False) from None
        calls = []
        for tc in msg.get("tool_calls") or []:
            fn = tc.get("function") or {}
            try:
                args = json.loads(fn.get("arguments") or "{}")
            except ValueError:
                args = {"_unparseable": fn.get("arguments")}
            calls.append(ToolCall(tc.get("id") or fn.get("name", ""), fn.get("name", ""),
                                  args if isinstance(args, dict) else {"value": args}))
        usage_raw = data.get("usage") or {}
        usage = {"input": usage_raw.get("prompt_tokens", 0) or 0,
                 "output": usage_raw.get("completion_tokens", 0) or 0}
        finish = choice.get("finish_reason")
        stop = "tool" if calls else {"length": "max_tokens", "content_filter": "refusal"}.get(finish, "end")
        clean = {"role": "assistant", "content": msg.get("content") or ""}
        if msg.get("tool_calls"):
            clean["tool_calls"] = msg["tool_calls"]
        return Turn(text=(msg.get("content") or "").strip(), tool_calls=calls, stop=stop,
                    model=data.get("model") or self.model, usage=usage, message=clean,
                    refusal_reason="content filter" if stop == "refusal" else None)


def provider(profile) -> Anthropic | OpenAICompatible:
    cls = {"anthropic": Anthropic, "openai_compatible": OpenAICompatible}.get(profile.provider or "")
    if cls is None:
        raise LlmError(text("unknown model provider {provider}", provider=repr(profile.provider)), retry=False)
    return cls(profile.model, profile.api_key, profile.base_url, profile.effort)
