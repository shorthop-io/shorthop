# Phones

The Shorthop app pages people on their phones — through Do Not Disturb where the phone allows,
with Acknowledge on the lock screen.

Get the app on **[Google Play](https://play.google.com/store/apps/details?id=io.shorthop.app)**.
The iPhone app is coming soon to the App Store. Email, Slack and webhooks need no app and
nothing from us.

## The push relay

A push notification to an app can only be sent with that app's own keys, so pages reach the
Shorthop app through **our push relay**. Your Shorthop sends it the phone, the incident id and
the lock-screen text — the incident title and the alert's summary, e.g. *Firing: #12 Disk
almost full — /var at 94%* — so the page says what happened before you open the app. The relay
forwards that text to the phone and never stores or logs it; labels and history are never sent.
The app fetches the full incident from **your** Shorthop.

Rather keep alert text off the relay entirely? Untick **Settings → Push relay → Show what fired
on the lock screen** (or `RELAY_SEND_CONTENT=false`): the relay then gets only the incident id
and the language to use, and the phone shows a generic "An incident needs your attention".

1. Create an installation at **[account.shorthop.io](https://account.shorthop.io/signup)** —
   free; you get an installation key (`shr_…`), shown once.
2. In Shorthop: **Settings → Phones → Push relay**: URL `https://relay.shorthop.io` and the key
   (or `RELAY_URL` / `RELAY_KEY`).
3. Everyone installs the app and pairs it from **My account → Phones** (a QR code).

The first **3 phones** are free. To sign in more, add a card on your account page: €1.99 per
phone per month, billed on the most phones signed in at the same time. **A page is never
stopped over billing** — a card problem only stops a *new* phone signing in. Signing a phone out
frees its seat at once. The account page shows every phone, the month so far and your invoices;
Settings → Push relay links to it.

Without the relay, Shorthop still pages by email, Slack and webhooks.

## When a push does not arrive

Shorthop asks the relay whether Google or Apple accepted each push, and the Delivery log shows
the answer. If they refused it, or the phone cannot be reached, and nobody has acknowledged yet:

- the person's delayed contact methods ("email me after 5 minutes") are used **at once**;
- someone with no other contact method is **emailed**, even if they chose push only;
- if [texting is set up](#text-messages-and-phone-calls) and they gave a phone number, they are
  **texted** as well;
- if another of their phones was paged, nothing more is sent.

The incident's timeline says what happened. "Accepted" means Google or Apple took the push; it
does not prove that the phone made a sound.

Newer versions of the app also confirm by themselves that a page **arrived**, even while the app is
closed. The Delivery log shows it. If a phone that has done this before stays silent for two
minutes, the person is reached another way, as above. A phone with notifications turned off does not
confirm. Older versions of the app never confirm, and nothing changes for them.

## Text messages and phone calls

These need no app, no push relay and no Google or Apple, so they still work when one of those does
not. Shorthop uses **your own accounts** at providers, which bill you for each text and call:

| Provider | Texts | Calls |
|---|---|---|
| **Generic** | your URL gets the number and the text as JSON | your URL gets the number and what to say |
| **[Twilio](https://www.twilio.com)** | yes | reads the incident aloud |
| **[Vonage](https://www.vonage.com)** | yes, with the API key and secret | reads the incident aloud; needs an application with Voice and its private key |
| **[Sinch](https://www.sinch.com)** | yes, through a Conversation API app with the SMS channel | reads the incident aloud |
| **[46elks](https://46elks.com)** | yes | rings and plays a sound; it cannot read text aloud |

1. An admin adds one or more under **Channels → Texts and calls**, and tries each with **Text me** and
   **Call me**. The first in the list is used. When it fails, the next one takes over, so a second
   provider is a backup. The Delivery log says which one took each text or call.
2. Everyone adds their number, **with its country code**, in **My account → Profile**.
3. Decide who is texted or called, in either place or both:
   - **For a whole team:** in an escalation policy, set **Reach them by** on a step. For example: step 1
     at once by *push*, step 2 after 5 minutes by *phone call*. Acknowledging stops the call.
   - **For yourself:** add rules in **My account → How I'm paged**, e.g. *Phone call, after 6 min*.

**Reach them by** replaces people's own rules for that step. Somebody who cannot be reached that way,
for example because they have no number, is paged by their own rules after all; the policy names them.

**Twilio:** choose the **Region** your API key was made in. A key works only there, and Twilio answers 401
anywhere else. Ireland (`ie1`) also wants your number set to that region in Twilio's console, and Australia
(`au1`) can call but not text. A trial account reaches only numbers you have verified at Twilio.

For a number that is nobody's own, such as an operations desk, add a **Phone number** channel and put it
in a step.

Calls to one person are at least 2 minutes apart, and nobody gets more than 30 texts an hour
(`PHONE_CALL_GAP_SECONDS`, `PHONE_MAX_SMS_PER_HOUR`). "Resolved" is never texted or called.
The Delivery log shows whether a provider took the text or call, not whether it was answered. If a
provider's answer is lost on the way, the next one may send the same page a second time.
A text or call is in the [language](languages.md) of the person it reaches, and a call is read by a voice of
that language. Letters the basic SMS alphabet lacks, such as *ê*, are sent without their accent when that makes the whole
text fit it, because one of them can more than double the price.
Your provider sees the number and the text; untick **Say what fired** to keep the incident out.

### The Generic provider

Without a body of your own, Shorthop sends this, and any 2xx answer means it was taken:

```json
{"type": "sms", "to": "+46701234567", "to_digits": "46701234567", "from": "Shorthop",
 "text": "Firing: #12 Disk full. db-01 https://shorthop.example.com/incidents/…",
 "title": "Firing: #12 Disk full", "body": "db-01", "url": "https://shorthop.example.com/incidents/…",
 "language": "en"}
```

`type` is `sms` or `call`; `language` is `en`, `fr`, `it`, `es`, `de` or `pt`, to choose a voice by. To match a service's own format, write a body with those names as
placeholders inside quotes: `{"recipient": "{{to}}", "message": "{{text}}"}`. The URL must be a public
address, or one of the internal hosts allowed in Settings → Network.

## Reaching your Shorthop

Your Shorthop needs only **outbound HTTPS** to `relay.shorthop.io` — no inbound port for that.

The app talks to *your* Shorthop to show an incident, acknowledge it and show the rota. On the
office network or VPN that just works. For phones to work anywhere, put **port 8081** — the
public listener — on the internet. It answers only what phones and calendar apps need, and only
to phone tokens; the web UI, ingest and API keys stay on port 8080. Any of these works:

- **VPN only.** Simplest. Away from the VPN a phone still gets the page, but cannot open it.
- **A reverse proxy or load balancer** in front of 8081, with HTTPS.
- **A tunnel** such as Cloudflare Tunnel to 8081 — no inbound port at all.

Then set `PUBLIC_API_URL` to that address, so pairing codes and calendar feeds use it. Behind a
proxy, set `TRUSTED_PROXIES` (and `CLIENT_IP_HEADER` if your proxy sets one) so rate limits see
the real client.
