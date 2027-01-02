# Shorthop

**Alerting and on-call, without the hops.** Prometheus sends its alerts straight to Shorthop,
which does what Alertmanager and a paging service do together: routing, grouping, silences,
on-call schedules, escalation, and paging people by app, text, phone call, email, Slack and webhooks. Every
alert keeps its history, so the next time it fires you see what fixed it last time.

You run Shorthop yourself. Your alerts never leave your servers.

## What you need

- A server or Kubernetes cluster to run it on, and **Postgres** (included in the Docker
  Compose setup).
- Prometheus (or anything that can send a webhook).
- Optional: the **Shorthop app** on your team's phones. Pages reach it through our push relay;
  the first 3 phones are free, then €1.99 per phone a month. Email, Slack, webhooks,
  and texts and calls through your own provider need nothing from us. The app is on
  [Google Play](https://play.google.com/store/apps/details?id=io.shorthop.app); the iPhone app is
  coming soon to the App Store.

## Install

- [Docker Compose](install/docker-compose.md) — one machine, five minutes.
- [Kubernetes (Helm)](install/kubernetes.md) — two or more replicas, for production.

Then: [first steps](getting-started.md) → [connect Prometheus](connect/prometheus.md) →
[phones](phones.md). Not in English? See [languages](languages.md).

## How it fits together

```
Prometheus ──alerts──▶ Shorthop (your servers) ──▶ email · Slack · webhooks · texts and calls
                           │
                           └── page + its title ──▶ push relay (shorthop.io) ──▶ the Shorthop app
                                                                                     │
                       the app fetches the details from YOUR Shorthop ◀──────────────┘
```

The notification says what fired — the incident's title and the alert's summary — and the app
asks your own Shorthop for the rest. The relay passes that text to the phone and stores none of
it; to keep alert text on your server entirely, switch it off in Settings → Push relay.

## More

- [Incidents](incidents.md) — working on what fired, and finding what paged nobody.
- [Configuration](configuration.md) — every setting.
- [Running it](operations.md) — upgrades, backups, high availability, monitoring Shorthop itself.
- [Security](security.md) — the two listeners, tokens and what to expose.
- [Shorthop Watch](watch.md) — being paged when Shorthop itself goes quiet.
- [Status](status.md) — the state of each part of your service, from alerts and Watch checks.
- [Claude and MCP](mcp.md) — let an assistant read and act on your alerts.
- [Messages](connect/messages.md) — send reports and notes that are not alerts through the same channels.
- [Jira](connect/jira.md) — one issue per incident, commented as it changes, closed when it resolves.
- [AI triage](connect/ai-triage.md) — an AI agent of your own summarises each new incident.
- [Runbooks](connect/runbooks.md) — how to fix an alert, per alert, shown to people and to the agent.
- [What's new](changelog.md) — changes per version.

Licence: the server is AGPL-3.0, the app Apache-2.0.
