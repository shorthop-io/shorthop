# Runbooks: how to fix an alert, written by the people who fix it

A runbook says what to check and what fixes an alert. There is one per alert **signature**:
the alert minus the labels that name an instance (`pod`, `instance`, …), the same key that
makes "seen 3 times before, last fixed by …" work. Write it once and it shows on every future
occurrence, whichever pod it is on.

## Where it shows

- **The incident**, above the history, with **Write one** / **Edit**.
- **An incident with several alerts**: the runbook of each alert that has one, and a list of the
  alerts that do not have one yet. There it is edited on the alert's own page, one click away.
- **The incident's Slack message**.
- **MCP**: `get_runbook(alert_id | signature)`, and `runbook` in `get_alert`. Tell your assistant
  to read it first: it is your team's own knowledge, ahead of history and its own guesses.
- **AI triage** ([AI triage](ai-triage.md)): each incident in the payload carries its alerts'
  runbooks FIRST, and `{{runbook_text}}` puts them all in a body template.

## Who may write one

Anyone with `alerts:write` on the alert's **team**. The alert's team is its integration's
team, or else the team of the incident it was routed into. When the alert has no team, anyone
with `alerts:write` can write one, and admins always can. Every save is a new **version**, kept
for good (**earlier versions** under the runbook), and audited as `runbook.save`. Saving the same
text twice adds nothing.

The text is shown as typed, with line breaks kept. Markdown is not rendered, because a runbook
is where people paste commands and links, and showing them as written is the safe choice.

## From an AI suggestion to a runbook

An AI triage agent's note is a **suggestion · unverified**. On the incident, under each
suggestion:

- **Right** / **Wrong**: one mark per person, and you can change it. **Insight → AI triage**
  counts them (only marks count: a suggestion nobody marked is not counted as right).
- **Add to runbook**: opens the runbook editor with the suggestion added below what the
  runbook already says. Nothing is saved until a person reads it and presses **Save runbook**.
  That is the step that turns a guess into the team's knowledge (audited as
  `runbook.promote`).

A suggestion never feeds history or the runbook by itself.

## Which alerts need one

**Insight → Alerts that deserve a runbook** lists alerts that fired at least 5 times in the window,
were fixed by hand with notes at least twice, and still have no runbook. **Write the runbook**
opens the editor with what fixed it before (category, note, who, when) as a draft. Nothing is
guessed: the draft is only what people already wrote. The alert leaves the list once it has a
runbook. The newest suggestion is also shown at resolve time, next to **What fixed it?**, so it
can be marked right or wrong while the answer is fresh.

## API

```bash
curl https://oncall.example.com/api/v1/runbooks?q=crash -H "Authorization: Bearer sh_…"
curl -X PUT https://oncall.example.com/api/v1/runbooks/$SIGNATURE -H "Authorization: Bearer sh_…" \
  -H "Content-Type: application/json" -d '{"title": "Crash loop", "body": "1. kubectl logs --previous …"}'
curl -X POST https://oncall.example.com/api/v1/suggestions/$EVENT_ID/mark -H "Authorization: Bearer sh_…" \
  -H "Content-Type: application/json" -d '{"verdict": "right"}'     # "wrong", or null to take it back
```
