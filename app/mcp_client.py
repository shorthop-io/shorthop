"""A minimal MCP client for the built-in triage engine (triage.md P4): Streamable HTTP only.

Shorthop is a server, so stdio servers are out; what it calls is an MCP gateway (one URL for
every system behind it) or a handful of direct servers. Per call it does initialize →
notifications/initialized → tools/list or tools/call, keeping the `Mcp-Session-Id` a server
hands out for the rest of that exchange. A server may answer with plain JSON or with an SSE
stream; both are read.

Why our own client and not the model provider's built-in MCP connector: an internal gateway is
not reachable from the provider's cloud, and the tool allowlist must be enforced HERE, between
the model and the tool, not requested of the model.

⚠️ The URL goes through the same guard as webhooks (`delivery.webhook_destination_error`): an
internal MCP server must be listed in WEBHOOK_PRIVATE_HOSTS, or Shorthop would be a way into
its own network for anyone who may save a URL.
⚠️ The auth secret is sent, never logged, and never returned over the API.
"""
from __future__ import annotations

import itertools
import json

import requests

from . import config as cfg, i18n
from . import delivery
from .models import McpServer
from .i18n import text

PROTOCOL_VERSION = "2025-06-18"
MAX_RESULT_CHARS = 20_000
_ids = itertools.count(1)


class McpError(Exception):
    """Caller-safe reason (no secret, no full URL)."""


def _headers(server: McpServer, session: str | None) -> dict:
    h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
         "MCP-Protocol-Version": PROTOCOL_VERSION, "User-Agent": "shorthop-triage"}
    if server.auth_kind == "bearer" and server.auth_secret:
        h["Authorization"] = f"Bearer {server.auth_secret}"
    elif server.auth_kind == "header" and server.auth_secret and server.auth_header_name:
        h[server.auth_header_name] = server.auth_secret
    if session:
        h["Mcp-Session-Id"] = session
    return h


def _read(resp: requests.Response, want_id: int | None) -> dict | None:
    """The JSON-RPC message answering `want_id`, from a JSON body or an SSE stream."""
    ctype = (resp.headers.get("Content-Type") or "").split(";")[0].strip()
    if want_id is None:
        return None
    if ctype == "text/event-stream":
        data = []
        # Decoded here, not with decode_unicode=True: that yields BYTES when the server sends
        # no charset, which is the usual case for text/event-stream.
        for raw in resp.iter_lines():
            line = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else (raw or "")
            if line.startswith("data:"):
                data.append(line[5:].lstrip())
            elif not line and data:
                msg = _parse("\n".join(data))
                data = []
                if isinstance(msg, dict) and msg.get("id") == want_id:
                    return msg
        if data:
            msg = _parse("\n".join(data))
            if isinstance(msg, dict) and msg.get("id") == want_id:
                return msg
        raise McpError(text("the server's stream ended without an answer"))
    msg = _parse(resp.text)
    if isinstance(msg, list):   # a batch answer
        msg = next((m for m in msg if isinstance(m, dict) and m.get("id") == want_id), None)
    if not isinstance(msg, dict):
        raise McpError(text("the server's answer is not JSON-RPC"))
    return msg


def _parse(text: str):
    try:
        return json.loads(text)
    except ValueError:
        raise McpError(i18n.text("the server's answer is not JSON")) from None


class Session:
    """One exchange with one server. Use as a context manager."""

    def __init__(self, server: McpServer, timeout: int | None = None):
        self.server = server
        self.timeout = timeout or cfg.TRIAGE_MCP_TIMEOUT_SECONDS
        self.session: str | None = None
        self.http = requests.Session()

    def __enter__(self) -> "Session":
        err = delivery.webhook_destination_error(self.server.url, text("the MCP server URL"))
        if err:
            raise McpError(err)
        self._rpc("initialize", {"protocolVersion": PROTOCOL_VERSION, "capabilities": {},
                                 "clientInfo": {"name": "shorthop-triage", "version": "1"}})
        self._rpc("notifications/initialized", None, notify=True)
        return self

    def __exit__(self, *exc) -> None:
        if self.session:
            try:   # end the session politely; a server that does not care answers 405
                self.http.delete(self.server.url, headers=_headers(self.server, self.session),
                                 timeout=5, allow_redirects=False)
            except requests.RequestException:
                pass
        self.http.close()

    def _rpc(self, method: str, params: dict | None, notify: bool = False):
        msg_id = None if notify else next(_ids)
        body = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            body["params"] = params
        if msg_id is not None:
            body["id"] = msg_id
        try:
            resp = self.http.post(self.server.url, json=body, timeout=self.timeout,
                                  headers=_headers(self.server, self.session),
                                  allow_redirects=False, stream=True)
        except requests.Timeout:
            raise McpError(text("{name}: no answer within {timeout}s", name=self.server.name, timeout=self.timeout)) from None
        except requests.RequestException as e:
            raise McpError(text("{name}: could not reach the server ({kind})", name=self.server.name, kind=type(e).__name__)) from None
        if resp.headers.get("Mcp-Session-Id"):
            self.session = resp.headers["Mcp-Session-Id"]
        if resp.status_code in (401, 403):
            raise McpError(text("{name}: refused ({code}) — check its credential", name=self.server.name, code=resp.status_code))
        if notify:
            return None
        if not 200 <= resp.status_code < 300:
            raise McpError(text("{name}: HTTP {code} for {method}", name=self.server.name, code=resp.status_code, method=method))
        msg = _read(resp, msg_id)
        if msg.get("error"):
            err = msg["error"]
            raise McpError(text("{name}: {value}", name=self.server.name, value=err.get('message') or err.get('code')))
        return msg.get("result") or {}

    def list_tools(self) -> list[dict]:
        tools, cursor = [], None
        for _ in range(20):   # pages; a server that never stops paging is cut off
            res = self._rpc("tools/list", {"cursor": cursor} if cursor else {})
            for t in res.get("tools") or []:
                if isinstance(t, dict) and t.get("name"):
                    tools.append({"name": t["name"], "description": (t.get("description") or "")[:1000],
                                  "input_schema": t.get("inputSchema") or {"type": "object"},
                                  "read_only": bool((t.get("annotations") or {}).get("readOnlyHint"))})
            cursor = res.get("nextCursor")
            if not cursor:
                break
        return tools

    def call(self, name: str, arguments: dict) -> tuple[str, bool]:
        """(text, is_error). Content blocks other than text are summarised, not passed on."""
        res = self._rpc("tools/call", {"name": name, "arguments": arguments or {}})
        parts = []
        for block in res.get("content") or []:
            if block.get("type") == "text":
                parts.append(block.get("text") or "")
            else:
                parts.append(f"[{block.get('type')} content omitted]")
        if not parts and res.get("structuredContent") is not None:
            parts.append(json.dumps(res["structuredContent"], default=str))
        text = "\n".join(parts)
        if len(text) > MAX_RESULT_CHARS:
            text = text[:MAX_RESULT_CHARS] + f"\n[truncated: {len(text)} characters in all]"
        return text, bool(res.get("isError"))


def refresh_tools(server: McpServer) -> list[dict]:
    """Fetch and cache a server's tool list; records success or the reason on the row (the
    caller commits)."""
    from .models import now
    try:
        with Session(server) as s:
            tools = s.list_tools()
    except McpError as e:
        server.last_error = str(e)
        raise
    server.tools_cache, server.tools_cached_at = tools, now()
    server.last_ok_at, server.last_error = now(), None
    return tools
