# Languages

Shorthop speaks **English**, **French**, **Italian**, **Spanish**, **German** and **Portuguese** (of Brazil).

**Your own language:** **My account → Profile → Language**. It is used for the web, for
the phone app, and for the push notifications, text messages, calls, email and Slack direct messages you get. Until
you choose, the web follows your browser, the app follows your phone, and the rest follows the setting below.

**In the app** the same choice is under **Account → Profile**. Changing it in one place changes it in the other: the
app picks it up the next time it starts. With several Shorthops on one phone, the app is in the language you chose on the
one it is showing. The phone itself asks about notifications in its own language.

**Everybody else's:** an admin sets **Settings → Language** (or `DEFAULT_LANGUAGE`). It is used for shared
channels, such as a Slack channel, an email address, a phone number or Teams, and for people who have not chosen.

| Message | Language |
|---|---|
| Push, text, call, email or Slack message to a person | theirs |
| Slack channel, email channel, phone number channel | Settings → Language |
| Webhook with a body template (Teams, Discord, …) | Settings → Language |
| Error messages, and why a page failed, in the web and the app | that of whoever reads them |
| Webhook without one, Jira comments, the API and MCP | English |
| Slack forms and answers to a command | that of whoever clicked or typed |

Alert names, summaries, notes and runbooks are never translated: they stay as you wrote them. The Slack commands
themselves are English, and so is an incident's timeline. An error can also hold words Shorthop did not write, such as
a phone provider's or Jira's own answer: those stay as they came.

A call is read by a voice of its language. At Sinch, the **Voice** you choose reads English; other languages have a
voice of their own.
