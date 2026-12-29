# Sending messages that are not alerts

A weekly report by email, "deploy finished" in Slack: your services can send those through
Shorthop too. It already has the channels, the credentials and the retries, so a service needs one
HTTP call and one key instead of its own SMTP or Slack setup.

A message never pages anyone and never shows among the incidents. Pages always go first: messages
have their own queue, so a pile of reports cannot delay a page.

## Set it up

1. **Channels**: have an email, Slack or webhook channel for it.
2. **Integrations → New**, kind **Messages (send)**. Give it a name (one key per service) and tick the
   channels it may use. Copy the key (`shi_…`, shown once).
3. Send:

```bash
curl -fsS https://oncall.internal.example.com/api/v1/messages \
  -H "Authorization: Bearer shi_…" -H "Content-Type: application/json" \
  -d '{"channels": ["ops-reports"], "subject": "Nightly backup", "text": "312 GB in 41 min",
       "idempotency_key": "backup-2026-12-29"}'
```

The answer is `202` with the message's `id` and one delivery per channel or email address.
`GET /api/v1/messages/<id>` with the same key says what became of each.

The caller names **channels**, never addresses. Where a channel goes is changed in Shorthop, and a leaked
key can only post to the channels it was given.

## Fields

| Field | |
|---|---|
| `channels` | names of the channels, up to 20 |
| `text` | the message; in Slack it may use Slack's own formatting |
| `subject` | optional, one line |
| `html` | optional, for email |
| `blocks` | optional Slack blocks |
| `attachments` | optional, up to 10: `{"name": "report.csv", "content_type": "text/csv", "content_b64": "…"}` |
| `idempotency_key` | optional: sending the same key again returns the first message and sends nothing |

Give an `idempotency_key` to anything that retries, so a report is not mailed twice.

Attachments may be 5 MB together (`MESSAGE_MAX_BYTES`). Email carries them, Slack gets them in the
message's thread, and a webhook gets only their names and sizes. A Slack app made before version 0.3
needs the `files:write` permission added for this: **Settings → Slack** has the current manifest.

## From Python

```python
import base64, os, requests

with open("billing.csv", "rb") as f:
    attachment = {"name": "billing.csv", "content_type": "text/csv",
                  "content_b64": base64.b64encode(f.read()).decode()}

requests.post(
    "https://oncall.internal.example.com/api/v1/messages",
    headers={"Authorization": f"Bearer {os.environ['SHORTHOP_MESSAGES_KEY']}"},
    json={"channels": ["ops-reports"], "subject": "Weekly billing", "text": "Attached.",
          "attachments": [attachment], "idempotency_key": "billing-2026w53"},
    timeout=10,
).raise_for_status()
```

## The log, and limits

*Messages* in the menu lists what was sent, by which key, where it went and why a delivery failed, with
a button to send that one again. Messages are deleted after 30 days (`MESSAGE_RETENTION_DAYS`).

One key may send 60 messages a minute and have 500 deliveries waiting. Past that the answer is `429`
with `Retry-After`. The address is on the private listener (port 8080) only.
