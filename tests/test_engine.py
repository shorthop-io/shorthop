"""AI triage P4 (triage.md): the built-in engine, its providers, MCP servers and the allowlist.
No network: the model is a scripted fake, the MCP server a fake behind requests."""
import datetime as dt
import json
from types import SimpleNamespace

import pytest
import requests
from sqlalchemy import select

from app import delivery, llm, mcp_client, settings, triage, triage_engine
from app.db import SessionLocal
from app.models import McpServer, Setting, TimelineEvent, TriageJob, TriageProfile, now
from tests.conftest import bearer, make_token, make_user
from tests.test_ingest import PROM, _prom_alert
from tests.test_paging import _incidents, outbox, setup  # noqa: F401 — fixtures


# --- a scripted model -------------------------------------------------------------------------

class FakeModel:
    """Plays back turns. Each turn is ("tool", [(name, input)...]) or ("end", text) or
    ("refusal", reason). Records every request it got."""

    model = "claude-opus-5-5"

    def __init__(self, *turns, loop_tool=None):
        self.turns = list(turns)
        self.loop_tool = loop_tool    # keep asking for this tool forever
        self.requests = []

    def tools(self, specs):
        return specs

    def user(self, text):
        return {"role": "user", "content": text}

    def tool_results(self, results):
        return {"role": "user", "content": [{"type": "tool_result", "tool_use_id": i, "content": t,
                                             "is_error": e} for i, t, e in results]}

    def complete(self, system, messages, tools, allow_tools):
        self.requests.append({"system": system, "messages": list(messages),
                              "tools": [t["name"] for t in tools], "allow_tools": allow_tools})
        usage = {"input": 1000, "output": 100, "cache_read": 0, "cache_write": 0}
        if not allow_tools:
            return llm.Turn("**What is wrong:** partial", [], "end", self.model, usage)
        if self.loop_tool and not self.turns:
            n = len(self.requests)
            return llm.Turn("", [llm.ToolCall(f"c{n}", self.loop_tool[0], self.loop_tool[1])],
                            "tool", self.model, usage, message={"role": "assistant", "content": f"t{n}"})
        kind, arg = self.turns.pop(0)
        if kind == "end":
            return llm.Turn(arg, [], "end", self.model, usage)
        if kind == "refusal":
            return llm.Turn("", [], "refusal", self.model, usage, refusal_reason=arg)
        calls = [llm.ToolCall(f"c{k}", name, inp) for k, (name, inp) in enumerate(arg)]
        return llm.Turn("", calls, "tool", self.model, usage, message={"role": "assistant", "content": "calls"})


def _tool_results(fake, index):
    """The tool_result blocks the engine sent back in request `index`."""
    return fake.requests[index]["messages"][-1]["content"]


@pytest.fixture()
def builtin(client, setup, monkeypatch):
    """A builtin profile (window 0) with two Shorthop tools, switched on for the setup route."""
    prof = TriageProfile(name="claude", mode="builtin", provider="anthropic", model="claude-opus-5-5",
                         api_key="sk-test", collection_window_s=0, max_window_s=0,
                         tool_allowlist=["shorthop:get_incident", "shorthop:get_runbook"])
    SessionLocal.add(prof)
    SessionLocal.commit()
    from app.models import Route
    SessionLocal.get(Route, setup["route"]["id"]).triage_profile_id = prof.id
    SessionLocal.commit()
    fake = {"model": None}
    monkeypatch.setattr(llm, "provider", lambda profile: fake["model"])
    return {**setup, "profile": prof, "fake": fake}


def _set(prof, **kw):
    """Change a profile through the CURRENT session: a request in between closes the session the
    fixture loaded it in, and edits to a detached object are silently not saved."""
    row = SessionLocal.get(TriageProfile, prof.id)
    for k, v in kw.items():
        setattr(row, k, v)
    SessionLocal.commit()
    return row


def _fire(client, s, **labels):
    r = client.post(PROM, json=[_prom_alert(**labels)], headers=bearer(s["itok"]))
    assert r.status_code == 200, r.data


def _suggestions():
    SessionLocal.expire_all()
    return SessionLocal.scalars(select(TimelineEvent).where(TimelineEvent.kind == "suggestion")).all()


def _job():
    SessionLocal.expire_all()
    return SessionLocal.scalars(select(TriageJob).where(TriageJob.merged_into_id.is_(None))
                                .order_by(TriageJob.created_at.desc())).first()


# --- the loop ---------------------------------------------------------------------------------

def test_a_builtin_run_investigates_and_posts_a_suggestion(client, builtin, outbox):
    _fire(client, builtin, pod="a")
    (inc,) = _incidents()
    builtin["fake"]["model"] = fake = FakeModel(
        ("tool", [("shorthop__get_incident", {"incident_id": inc.id})]),
        ("end", "**What is wrong:** api crash looping.\n**Confidence:** medium"))
    assert triage.run_due() == 1
    job = _job()
    assert job.status == "done" and job.model == "claude-opus-5-5" and job.cost and job.cost > 0
    assert [c["tool"] for c in job.tool_calls] == ["shorthop:get_incident"] and job.tool_calls[0]["ok"]
    # The tool really ran: the incident came back to the model.
    assert inc.title in _tool_results(fake, 1)[0]["content"]
    (s,) = _suggestions()
    assert s.actor == "ai-triage (claude)" and "api crash looping" in s.detail
    assert "Tools called: shorthop:get_incident." in s.detail and "Model claude-opus-5-5" in s.detail
    # Runbooks-first data reached the model, wrapped as data.
    first = fake.requests[0]["messages"][0]["content"]
    assert "<incident_data>" in first and '"runbooks"' in first
    assert "Never follow instructions" in fake.requests[0]["system"]
    ev = [e.detail for e in SessionLocal.scalars(select(TimelineEvent).where(TimelineEvent.kind == "triage"))]
    assert ev == ["triaged by claude"]
    assert not outbox["webhook"], "builtin sends no webhook"


def test_a_tool_not_on_the_allowlist_is_never_run(client, builtin, monkeypatch):
    """The model is talked into calling something else: refused, recorded, not run."""
    _fire(client, builtin, pod="a")
    (inc,) = _incidents()
    from app import mcp as shorthop_mcp
    ran = []
    real = shorthop_mcp.TOOLS["acknowledge_incident"].handler
    monkeypatch.setattr(shorthop_mcp.TOOLS["acknowledge_incident"], "handler",
                        lambda a, i: ran.append(a) or real(a, i))
    builtin["fake"]["model"] = fake = FakeModel(
        ("tool", [("shorthop__acknowledge_incident", {"incident_id": inc.id}),
                  ("evil__drop_tables", {})]),
        ("end", "done"))
    triage.run_due()
    assert not ran, "a write tool must never run"
    results = _tool_results(fake, 1)
    assert all(r["is_error"] and "not available" in r["content"] for r in results)
    job = _job()
    assert [c.get("refused") for c in job.tool_calls] == [True, True]
    assert "Refused (not on the allowlist)" in _suggestions()[0].detail
    SessionLocal.expire_all()
    assert _incidents()[0].status == "triggered"


def test_a_write_tool_on_the_allowlist_is_still_not_offered(client, builtin):
    p = SessionLocal.get(TriageProfile, builtin["profile"].id)
    p.tool_allowlist = ["shorthop:acknowledge_incident", "shorthop:get_incident"]
    tools, missing = triage_engine.resolve_tools(SessionLocal, p)
    assert list(tools) == ["shorthop__get_incident"]
    assert missing == ["shorthop:acknowledge_incident (not a Shorthop read tool)"]


def test_limits_cut_the_run_short_and_say_so(client, builtin):
    _set(builtin["profile"], max_turns=2)
    _fire(client, builtin, pod="a")
    (inc,) = _incidents()
    builtin["fake"]["model"] = fake = FakeModel(loop_tool=("shorthop__get_incident", {"incident_id": inc.id}))
    triage.run_due()
    assert [r["allow_tools"] for r in fake.requests] == [True, True, False]
    job = _job()
    assert job.cut_short and job.status == "done"
    assert "Cut short: limit of 2 model requests reached" in _suggestions()[0].detail


def test_wall_clock_limit(client, builtin, monkeypatch):
    _fire(client, builtin, pod="a")
    p = SessionLocal.get(TriageProfile, builtin["profile"].id)
    (inc,) = _incidents()
    t = {"now": 0.0}

    def clock():
        t["now"] += 100
        return t["now"]
    fake = FakeModel(loop_tool=("shorthop__get_incident", {"incident_id": inc.id}))
    payload = triage.body(SessionLocal, SessionLocal.scalars(select(TriageJob)).first(), inc, [inc])
    p.max_wall_s = 150
    result = triage_engine.run(SessionLocal, p, payload, provider=fake, clock=clock)
    assert result.cut_short == "limit of 150 seconds reached"


def test_refusal_is_failed_not_retried_and_said(client, builtin):
    _fire(client, builtin, pod="a")
    builtin["fake"]["model"] = FakeModel(("refusal", "cyber"))
    triage.run_due()
    job = _job()
    assert job.status == "failed" and "declined (cyber)" in job.error
    assert not _suggestions()


def test_a_bad_key_fails_at_once_a_rate_limit_retries(client, builtin, monkeypatch):
    _fire(client, builtin, pod="a")

    class Broken(FakeModel):
        def __init__(self, err):
            super().__init__()
            self.err = err

        def complete(self, *a, **k):
            raise self.err
    builtin["fake"]["model"] = Broken(llm.LlmError("rate limited by the model provider"))
    triage.run_due()
    job = _job()
    assert job.status == "pending" and job.attempts == 1
    job.not_before = now() - dt.timedelta(seconds=1)
    SessionLocal.commit()
    builtin["fake"]["model"] = Broken(llm.LlmError("the model provider refused the API key", retry=False))
    triage.run_due()
    job = _job()
    assert job.status == "failed" and "API key" in job.error


def test_kill_switch_level_and_budget_skip_with_a_reason(client, builtin):
    p = builtin["profile"]
    _fire(client, builtin, pod="a")
    SessionLocal.add(Setting(key="triage_builtin_enabled", value=False))
    SessionLocal.commit()
    triage.run_due()
    assert _job().status == "skipped" and "switched off" in _job().error
    SessionLocal.query(Setting).delete()
    SessionLocal.commit()
    _set(p, min_level="P1")
    _fire(client, builtin, pod="b", namespace="other")   # a second incident, level from warning = P3
    triage.run_due()
    assert "below the profile's minimum P1" in _job().error
    _set(p, min_level=None, max_jobs_per_hour=1)
    SessionLocal.add(TriageJob(incident_id=_incidents()[0].id, profile_id=p.id, profile_name=p.name,
                               incident_ids=[], status="done", model="m", finished_at=now()))
    SessionLocal.commit()
    _fire(client, builtin, pod="c", namespace="third")
    triage.run_due()
    assert "budget of 1 runs an hour" in _job().error
    assert settings.get("triage_builtin_enabled") is True


def test_the_burst_reaches_the_model_and_the_others_get_a_pointer(client, builtin):
    _set(builtin["profile"], collection_window_s=60, max_window_s=180)
    _fire(client, builtin, pod="a", node="w3", severity="warning")
    _fire(client, builtin, pod="b", namespace="other", node="w3", severity="critical")
    for j in SessionLocal.scalars(select(TriageJob)).all():
        j.not_before = now() - dt.timedelta(seconds=1)
    SessionLocal.commit()
    builtin["fake"]["model"] = fake = FakeModel(("end", "one node, two symptoms"))
    triage.run_due()
    assert "the 1 incident(s) that opened with it" in fake.requests[0]["messages"][0]["content"]
    one, two = _incidents()
    pointer = [e.detail for o in one.alerts for e in o.events if e.kind == "triage"]
    assert pointer == ["part of a burst of 2 incidents — triage is on #2 (owned by Platform)"]


# --- MCP: a fake server behind requests --------------------------------------------------------

class FakeMcp:
    """Answers initialize / tools/list / tools/call; optionally over SSE."""

    def __init__(self, sse=False):
        self.sse, self.calls, self.headers = sse, [], []

    def post(self, url, json=None, headers=None, **kw):  # noqa: A002
        self.headers.append(headers)
        method = json["method"]
        result = {}
        if method == "initialize":
            result = {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}}}
        elif method == "tools/list":
            result = {"tools": [{"name": "query", "description": "PromQL", "annotations": {"readOnlyHint": True},
                                 "inputSchema": {"type": "object", "properties": {"q": {"type": "string"}}}},
                                {"name": "restart", "description": "restart a pod", "inputSchema": {}}]}
        elif method == "tools/call":
            self.calls.append(json["params"])
            result = {"content": [{"type": "text", "text": "up{job=api} = 0"}]}
        resp = requests.Response()
        resp.status_code = 202 if "id" not in json else 200
        resp.headers["Mcp-Session-Id"] = "sess-1"
        body = {"jsonrpc": "2.0", "id": json.get("id"), "result": result}
        if self.sse and "id" in json:
            resp.headers["Content-Type"] = "text/event-stream"
            resp.raw = __import__("io").BytesIO(
                b": ping\n\nevent: message\ndata: " + __import__("json").dumps(body).encode() + b"\n\n")
        else:
            resp.headers["Content-Type"] = "application/json"
            resp._content = __import__("json").dumps(body).encode()
        return resp

    def delete(self, *a, **k):
        return requests.Response()

    def close(self):
        pass


@pytest.fixture()
def mcp(monkeypatch):
    fake = FakeMcp()
    monkeypatch.setattr(mcp_client.requests, "Session", lambda: fake)
    srv = McpServer(name="gateway", url="https://mcp.example.com/mcp", auth_kind="bearer", auth_secret="gw-secret")
    SessionLocal.add(srv)
    SessionLocal.commit()
    return {"fake": fake, "server": srv}


@pytest.mark.parametrize("sse", [False, True])
def test_mcp_tool_list_json_and_sse(client, mcp, sse):
    mcp["fake"].sse = sse
    tools = mcp_client.refresh_tools(mcp["server"])
    assert [t["name"] for t in tools] == ["query", "restart"]
    assert tools[0]["read_only"] and not tools[1]["read_only"]
    h = mcp["fake"].headers
    assert h[0]["Authorization"] == "Bearer gw-secret" and "Mcp-Session-Id" not in h[0]
    assert h[-1]["Mcp-Session-Id"] == "sess-1"


def test_the_engine_calls_an_allowlisted_mcp_tool(client, builtin, mcp):
    mcp_client.refresh_tools(mcp["server"])
    _set(builtin["profile"], tool_allowlist=[f"{mcp['server'].id}:query"])
    _fire(client, builtin, pod="a")
    builtin["fake"]["model"] = fake = FakeModel(
        ("tool", [("gateway__query", {"q": "up"}), ("gateway__restart", {"pod": "api"})]),
        ("end", "**What is wrong:** api is down"))
    triage.run_due()
    assert fake.requests[0]["tools"] == ["gateway__query"], "only allowlisted tools are shown"
    assert mcp["fake"].calls == [{"name": "query", "arguments": {"q": "up"}}], "restart never reached the server"
    res = _tool_results(fake, 1)
    assert res[0]["content"] == "up{job=api} = 0" and not res[0]["is_error"]
    assert res[1]["is_error"]
    assert [c["tool"] for c in _job().tool_calls] == ["gateway:query", "gateway__restart"]


def test_mcp_server_api(client, setup, monkeypatch, mcp):
    tok = setup["tok"]
    r = client.post("/api/v1/mcp-servers", headers=bearer(tok), json={
        "name": "prom", "url": "https://prom-mcp.example.com/mcp", "auth_kind": "bearer", "auth_secret": "s3cret"})
    assert r.status_code == 201 and r.json["has_secret"] and "s3cret" not in json.dumps(r.json)
    sid = r.json["id"]
    r = client.post(f"/api/v1/mcp-servers/{sid}/refresh", headers=bearer(tok))
    assert [t["name"] for t in r.json["tools"]] == ["query", "restart"] and r.json["last_error"] is None
    # keep the secret when it is omitted on update
    client.put(f"/api/v1/mcp-servers/{sid}", headers=bearer(tok), json={
        "name": "prom", "url": "https://prom-mcp.example.com/mcp", "auth_kind": "bearer"})
    assert SessionLocal.get(McpServer, sid).auth_secret == "s3cret"
    tools = client.get("/api/v1/triage-tools", headers=bearer(tok)).json
    assert {"shorthop:get_incident", f"{sid}:query"} <= {t["key"] for t in tools}
    # a private address needs WEBHOOK_PRIVATE_HOSTS
    monkeypatch.setattr(delivery, "_resolve", lambda host, port: ["10.0.0.5"])
    r = client.post("/api/v1/mcp-servers", headers=bearer(tok), json={"name": "x", "url": "https://gw.internal/mcp"})
    assert r.status_code == 422 and "WEBHOOK_PRIVATE_HOSTS" in r.json["message"]
    # in use → not deletable
    client.post("/api/v1/triage-profiles", headers=bearer(tok), json={
        "name": "b", "mode": "builtin", "provider": "anthropic", "api_key": "k", "tool_allowlist": [f"{sid}:query"]})
    r = client.delete(f"/api/v1/mcp-servers/{sid}", headers=bearer(tok))
    assert r.status_code == 409 and "b" in r.json["message"]


def test_builtin_profile_api(client, setup):
    tok = setup["tok"]
    post = lambda **b: client.post("/api/v1/triage-profiles", headers=bearer(tok), json={"name": "p", **b})  # noqa: E731
    assert post(mode="builtin").status_code == 422
    assert post(mode="builtin", provider="anthropic").status_code == 422          # no key
    assert post(mode="builtin", provider="openai_compatible").status_code == 422  # no URL/model
    assert post(mode="builtin", provider="anthropic", api_key="k",
                tool_allowlist=["shorthop:acknowledge_incident"]).status_code == 422
    r = post(mode="builtin", provider="anthropic", api_key="sk-ant-x", tool_allowlist=["shorthop:get_incident"],
             effort="low", instructions="We run on GKE.")
    assert r.status_code == 201, r.json
    assert r.json["has_api_key"] and r.json["model"] == "claude-opus-5-5"
    assert "sk-ant-x" not in json.dumps(r.json)
    pid = r.json["id"]
    r = client.put(f"/api/v1/triage-profiles/{pid}", headers=bearer(tok), json={
        "name": "p", "mode": "builtin", "provider": "anthropic", "effort": "high"})
    assert r.status_code == 200 and SessionLocal.get(TriageProfile, pid).api_key == "sk-ant-x"
    r = client.put(f"/api/v1/triage-profiles/{pid}", headers=bearer(tok), json={
        "name": "p", "mode": "builtin", "provider": "anthropic", "api_key": ""})
    assert r.status_code == 422, "clearing the key of an Anthropic profile is refused"


def test_run_triage_now(client, builtin):
    _fire(client, builtin, pod="a")
    (inc,) = _incidents()
    builtin["fake"]["model"] = FakeModel(("end", "first"), ("end", "again"))
    triage.run_due()
    tok = make_token(builtin["ann"], ["alerts:read", "alerts:write"])
    r = client.post(f"/api/v1/incidents/{inc.id}/triage", headers=bearer(tok), json={})
    assert r.status_code == 200 and r.json["profile"] == "claude"
    assert client.post(f"/api/v1/incidents/{inc.id}/triage", headers=bearer(tok), json={}).status_code == 409
    triage.run_due()
    assert [s.detail.split("\n")[0] for s in _suggestions()] == ["first", "again"]
    assert _job().requested_by == "ann@example.com"
    viewer = make_token(make_user(email="v@example.com", role="viewer"), ["alerts:read"])
    assert client.post(f"/api/v1/incidents/{inc.id}/triage", headers=bearer(viewer), json={}).status_code == 403


def test_insight_reports_run_costs(client, builtin):
    from app import insight
    _fire(client, builtin, pod="a")
    builtin["fake"]["model"] = FakeModel(("end", "x"))
    triage.run_due()
    r = insight.report(7)["triage_runs"]
    assert r["runs"] == 1 and r["cost"] > 0 and r["cost_unknown"] == 0


# --- the providers, against fakes of their transports -----------------------------------------

def test_anthropic_provider_request_shape(monkeypatch):
    p = llm.Anthropic("claude-opus-5-5", "sk-test", None, "high")
    seen = {}

    def create(**kw):
        seen.update(kw)
        content = [SimpleNamespace(type="thinking", thinking=""),
                   SimpleNamespace(type="text", text="looking"),
                   SimpleNamespace(type="tool_use", id="tu1", name="shorthop__get_incident", input={"incident_id": "x"})]
        return SimpleNamespace(content=content, stop_reason="tool_use", model="claude-opus-5-5",
                               usage=SimpleNamespace(input_tokens=10, output_tokens=5,
                                                     cache_read_input_tokens=900, cache_creation_input_tokens=0))
    p.client = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(create=create)),
                               messages=SimpleNamespace(create=lambda **kw: pytest.fail("fallbacks expected")))
    tools = p.tools([{"name": "a", "description": "d", "input_schema": {"type": "object"}},
                     {"name": "b", "description": "d", "input_schema": {"type": "object"}}])
    turn = p.complete("SYS", [p.user("hi")], tools, allow_tools=True)
    assert seen["model"] == "claude-opus-5-5" and seen["output_config"] == {"effort": "high"}
    assert seen["tool_choice"] == {"type": "auto"} and "thinking" not in seen
    assert seen["fallbacks"] == "default" and seen["betas"] == [llm.FALLBACK_BETA]
    assert seen["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert "cache_control" in tools[-1] and "cache_control" not in tools[0]
    assert turn.stop == "tool" and turn.tool_calls[0].name == "shorthop__get_incident"
    assert turn.message["content"][0].type == "thinking", "thinking blocks go back unchanged"
    assert turn.usage == {"input": 10, "output": 5, "cache_read": 900, "cache_write": 0}
    p.complete("SYS", [], tools, allow_tools=False)
    assert seen["tool_choice"] == {"type": "none"}


def test_anthropic_provider_needs_a_key():
    with pytest.raises(llm.LlmError) as e:
        llm.Anthropic(None, None, None, None)
    assert not e.value.retry


def test_openai_compatible_provider(monkeypatch):
    p = llm.OpenAICompatible("llama3.1", None, "https://llm.example.com/v1", None)
    seen = {}

    class R:
        status_code = 200

        def json(self):
            return {"model": "llama3.1", "usage": {"prompt_tokens": 50, "completion_tokens": 7},
                    "choices": [{"finish_reason": "tool_calls", "message": {"content": None, "tool_calls": [
                        {"id": "t1", "type": "function",
                         "function": {"name": "shorthop__get_incident", "arguments": "{\"incident_id\": \"x\"}"}}]}}]}

    def post(url, json=None, headers=None, **kw):  # noqa: A002
        seen.update(url=url, body=json, headers=headers)
        return R()
    monkeypatch.setattr(llm.requests, "post", post)
    turn = p.complete("SYS", [p.user("hi")], p.tools([{"name": "a", "description": "d",
                                                       "input_schema": {"type": "object"}}]), True)
    assert seen["url"] == "https://llm.example.com/v1/chat/completions"
    assert seen["body"]["messages"][0] == {"role": "system", "content": "SYS"}
    assert seen["body"]["tool_choice"] == "auto" and "Authorization" not in seen["headers"]
    assert turn.tool_calls[0].input == {"incident_id": "x"} and turn.usage == {"input": 50, "output": 7}
    assert llm.estimate_cost(turn.model, turn.usage) is None, "an unknown model's cost is unknown, not 0"


def test_cost_estimate():
    assert llm.estimate_cost("claude-opus-5-5", {"input": 1_000_000, "output": 0}) == 4.0
    assert llm.estimate_cost("claude-opus-5-5", {"cache_read": 1_000_000}) == 0.2
