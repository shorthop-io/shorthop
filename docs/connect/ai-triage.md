# AI triage: a summary on every new incident

When an incident opens, Shorthop can hand it to an AI agent of your own. The agent looks into
it with whatever tools you give it (logs, metrics, deploys) and writes back **what is wrong,
the likely cause and how to fix it** as a note on the incident. The note appears on the
incident page, on every open alert's timeline, in the incident's Slack thread and as a comment
on its [Jira issue](jira.md).

Two ways to run the agent, chosen per **triage profile**:

- **Your own agent (webhook).** Shorthop sends the incident out and accepts the answer back, so
  the agent, its model and its tools stay yours: an n8n workflow, a small service, anything that
  can receive a webhook. Steps 1–4 below.
- **Built-in.** Shorthop runs the agent itself: a model provider (Anthropic, or any
  OpenAI-compatible endpoint, including a local model), Shorthop's own read tools, and the MCP
  servers you add. See [Built-in: Shorthop runs the agent](#built-in-shorthop-runs-the-agent).

```
route with triage on opens an incident ─▶ triage queue ─▶ webhook channel ─▶ your agent ─▶ your tools
                                                                                 │   (logs, metrics, deploys…)
Shorthop ◀──────────────────────── note, marked "suggestion" ───────────────────┘
```

## 1. A token for the agent

Create a user for the agent (for example `ai-triage@…`) and, under **My account → API & MCP**,
a token with `alerts:read` and `alerts:write`. Nothing more: the agent only reads and writes
notes. Its name is what the note shows as its author.

## 2. A webhook channel to the agent

**Channels → New → Webhook**, pointing at your agent. The **AI triage agent** template fills in
a body that gives the agent what it needs:

```json
{
  "incident_id": "{{incident_id}}",
  "title": "{{title}}",
  "severity": "{{severity}}",
  "url": "{{url}}",
  "alerts": "{{alerts_text}}",
  "history": "{{history}}"
}
```

`history` is the line Shorthop already knows ("Seen 3 times before. Last fixed by …"). Pass it
on: what fixed this alert last time is often the best lead the agent will get.

Without a body template the agent gets Shorthop's own JSON (`event: "triage"`, the incident,
every alert with its labels and annotations, and `triage.job_id`). The request carries
`X-Shorthop-Event: triage` and is signed like every webhook (`X-Shorthop-Signature`).

## 3. A triage profile, switched on per route

**AI triage → New profile**: a name and the channel from step 2. Then, under **Routing**, edit
each route whose incidents should be triaged and pick the profile under **AI triage**.

When such a route opens an incident, a triage job is queued in the same transaction and sent
within seconds by its own loop. That loop is separate from paging: an agent that is slow or
down costs a late note, never a late page. A failed send is retried with backoff and, if it
still fails, the incident's timeline says so. An incident that resolves before its job runs is
skipped. The incident page shows where triage stands (**AI triage: queued / sent / failed**).

Alert text, labels, annotations and history leave Shorthop for your agent and the model behind
it. That is why it is switched on per route, and the route editor says so next to the switch.

### One triage per burst

When something big breaks, several incidents open within seconds: a node goes down, and the
pods on it, the service behind them and its database connection pool page too. Sending those
to the agent one at a time gives it four puzzles and the answer to none. So a triage job
**waits** (the profile's **Wait**, 60 s by default) and incidents that open meanwhile and are
related **join it**, whatever team they belong to:

- they share a value of one of the profile's merge labels (default `node`, `instance`,
  `service`), or
- they are the same alert, or
- history says they fire together at least as often as the profile's threshold (default 50%,
  the same numbers as **Insight → related alerts**).

Each one that joins moves the send a little later, never past the profile's **At most**
(3 min). When it is sent, the most urgent incident (then the oldest) is the **primary**:
`incident` and `incident_id` are its, so the agent writes its note there, and its team owns the
investigation. The payload also carries `incidents` (all of them, primary first, each with
`why` it joined and its history), `related_recent` (this profile's other incidents in the last
15 minutes that did not join) and `burst_text` (one line per incident, also a body-template
placeholder: `{{burst_text}}`, with `{{incident_count}}`). Every other incident in the burst
gets "part of a burst of N incidents — triage is on #P (owned by …)" on its timeline and in its
Slack thread. If it really belongs to someone else, **Move to another team** as usual.

Only the triage is shared. Every incident still pages its own team through its own route
exactly as before. A burst never mixes **profiles**, because a profile is a choice of where
alert text may go: route B's alerts never reach route A's agent. Set **Wait** and **At most**
to 0 to send every incident on its own at once.

### Runbooks come first

Each incident in `incidents` starts with `runbooks`: what your team wrote about fixing its
alerts ([Runbooks](runbooks.md)). `runbook_text` (also `{{runbook_text}}`) has all of them in
the burst as plain text. Tell your agent to start there: a known fix beats a fresh
investigation. When the agent's suggestion turns out right, a responder can add it to the
runbook from the alert page.

### Moving from the old setup

Until November 2026 this page said to put the channel in the **first escalation step**. That
still works, but it is invisible on the route and it is not the triage queue. **AI triage**
lists every policy that still does it, with **Move to the routes**. That button creates a
profile for the channel, switches it on for every route using that policy, and takes the
channel out of step 1 in one go, so nothing is triaged twice. It refuses when the channel is
the only target of step 1, because removing it would leave nobody paged.

## 4. The agent writes back

Over MCP (the agent is usually an MCP client already):

```
add_incident_note(incident_id, text, suggestion=true)
```

or over the REST API:

```bash
curl -X POST https://oncall.internal.example.com/api/v1/incidents/$INCIDENT_ID/notes \
  -H "Authorization: Bearer sh_…" -H "Content-Type: application/json" \
  -d '{"text": "…", "kind": "suggestion"}'
```

## Built-in: Shorthop runs the agent

**AI triage → New profile → Shorthop runs it (built-in).**

- **Model provider.**
  - **Anthropic (Claude):** an API key. The model defaults to `claude-opus-5-5`.
  - **OpenAI-compatible:** a base URL ending before `/chat/completions` and a model name. That
    covers Azure OpenAI, vLLM, Ollama and any local model. Use it when alert text must not leave
    your network.
- **Effort.** Low, medium (the default) or high: how hard the model thinks, and so how slow
  and costly a run is.
- **Tools it may call.** A ticked list. **Shorthop checks it on every call:** a tool that is
  not ticked is never run, whatever the model asks for or an alert's text tells it to do. Such
  calls are refused and listed in the note. Shorthop's own tools are read-only (the incident,
  alerts, history, runbooks, related alerts, silences, who is on call), and nothing that
  acknowledges, resolves or silences can be offered. An MCP tool its server does not mark
  read-only is flagged **may change things**. Tick only read-only tools: the agent suggests,
  people act.
- **Instructions.** Your own context: where logs live, what the services are.
- **Limits.**
  - **Per run:** at most N model requests and N seconds. When one is reached, the model is asked
    once, with tools off, to write what it found, and the note says it was cut short.
  - **Budget:** at most N runs an hour per profile.
  - **Level:** optionally, only incidents at or above a level.

  A run skipped for any of these says so on the incident, with the reason.

### MCP servers

Under **AI triage → MCP servers**. Shorthop is a server, so only Streamable HTTP is supported, not
stdio. **Read tools** connects and reads the tool list, which is also the test that the server
works.

- **One gateway** in front of every system (for example IBM ContextForge): add it once. Point it
  at a virtual server that exposes only the tools triage should have, so the list stays short and
  the gateway enforces the boundary as well.
- **No gateway:** add each MCP server (Prometheus, Loki, Kubernetes, …) as its own entry.

The credential is a bearer token or a custom header. It is write-only, so it is never shown again.
A server on a private address must be in `WEBHOOK_PRIVATE_HOSTS`, the same rule as webhooks.

### What it writes

The answer is posted on the primary incident as a **suggestion**, in a fixed shape:

- **What is wrong**
- **Likely cause**
- **Next step**
- **Evidence**
- **Confidence**

Shorthop then adds its own record: the tools it saw the agent call (and any it refused), the
model, and an estimated cost. The incident page shows the run under **AI triage**, with each
call and how long it took. **Run triage now** (or **Triage again**) queues another run of that
incident. Insight counts runs and their estimated cost.

### Safety

- Alert labels, annotations and tool results are untrusted text and can carry instructions
  aimed at the model (prompt injection). The defences are structural: the allowlist is checked
  by Shorthop, Shorthop's own tools are read-only, and the answer is labelled a suggestion. The
  prompt also tells the model to ignore instructions in the data, but nothing relies on that.
- With Anthropic, server-side refusal fallback is on. A run the model still declines is marked
  failed with the reason, not retried.
- An admin can switch the built-in engine off for every profile at once (the line at the top
  of the AI triage page, or `TRIAGE_BUILTIN_ENABLED=false`).

## Learning from it

- **Updates.** When a related incident opens within 15 minutes after a burst's note was written,
  the burst is triaged once more, as an **update**. Built-in agents get their earlier note and
  are asked first whether the new incidents change it. Webhook agents get `triage.update: true`
  and `update_of` (`note`, `new_incident_ids`). There is only one update per burst: a burst still
  growing after that is a new burst.
- **Right or wrong.** The newest suggestion is shown next to **What fixed it?** on the incident
  and alert pages, with **Right** / **Wrong**. Marks there are the same as marks on the timeline.
- **Insight → Is triage any use?**
  - **Time to acknowledge,** for incidents with a suggestion and without (a correlation, not
    proof).
  - **Hit rate,** per route and per agent.
  - **Cost per useful note,** built-in only. A useful note is one marked right more often than
    wrong.
- **Insight → Alerts that deserve a runbook.** Alerts that fired at least 5 times in the window,
  were fixed by hand with notes at least twice, and have no runbook. **Write the runbook** opens
  the editor with those fix notes as a draft ([Runbooks](runbooks.md)).

## Why "suggestion"

A note with `kind: "suggestion"` (or `suggestion=true`) is shown as **suggestion · unverified**,
apart from people's notes, in the web app, the phone app and Slack. It is a guess written by
something that was not there, and a responder should never mistake it for a colleague's
finding. It does not feed an alert's history either: "what fixed it" is only ever what a person
records when resolving.

## Good practice

- Give the agent **read-only** tools. It suggests; people act.
- Keep it short: what is wrong, the likely cause, the next step, and links to the evidence.
- Alert text goes to your agent and to whatever model it uses. Decide whether that is
  acceptable for your alerts before you switch it on.
