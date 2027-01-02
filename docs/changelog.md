# What's new

Upgrade as described in [Running it](operations.md#upgrading). The database is migrated on start.

## 0.4.0

- Shorthop in **French, Italian, Spanish, German and Portuguese**. It follows your browser, or choose under **My account → Profile → Language**.
  The phone app, notifications, text messages, calls, email and Slack follow it too. The Android app has them now; the iPhone app gets them in its next version.
- **Settings → Language**: the language of shared channels, and of messages to people who have not chosen
  one. See [Languages](languages.md).
- Error messages, and the reasons in the Delivery log and on status pages, are in your language too. The API answers in
  English as before.
- A public [status page](status.md#tell-customers) has a language of its own, for its headings, states and dates.
- Long text messages with letters like *é* or *ö* are sent in fewer parts through Vonage, so they cost less.
- Push notifications sent through the relay no longer say how often an alert was seen before, who fixed it last
  time, who resolved it, or who moved it to your team and their note. The app shows that.

## 0.3.0

**Reaching people**

- [Text messages and phone calls](phones.md#text-messages-and-phone-calls) through your own account at
  Twilio, Vonage, Sinch or 46elks, or any service that takes a webhook. With several, the next one
  takes over when the first fails.
- **Reach them by** on an escalation step: push first, then a phone call five minutes later.
- [A push that does not arrive](phones.md#when-a-push-does-not-arrive) reaches the person another way,
  and the Delivery log says whether a page got to the phone.
- A team can have a **default escalation policy**, used when nobody chooses one: a ping from Slack, or
  an incident moved to the team.

**Working with alerts**

- [One Incidents page](incidents.md) instead of separate lists for alerts and incidents, with search by
  name, number and label. Alerts that matched no route are under **Not paged**.
- *What fixed it* can be written or corrected after an incident is resolved.
- [Status](status.md): the parts of your service, each with a state read from alerts and Watch checks.

**Also**

- [Messages](connect/messages.md): let other services send reports and notes through Shorthop's channels.
- **API & MCP** has its own page in the menu. It was under *My account*.
- Dark is the default theme. A choice you already made is kept.

## 0.2.0

- [Built-in AI triage](connect/ai-triage.md#built-in-shorthop-runs-the-agent), one run per burst of
  incidents, and [runbooks](connect/runbooks.md).
- Sign-in with any OpenID Connect provider, not only Google.

## 0.1.1

- [Jira issues](connect/jira.md) per incident, AI triage through a webhook, and pages that say what fired.

## 0.1.0

- First public version.
