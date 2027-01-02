# Status

The *Status* page shows the parts of your service that customers would recognise, such as
Checkout, Login or Search, with the state of each one, why, and for how long. Only people signed
in to your Shorthop can see it. A page can also be made [public](#tell-customers), and
then says only what a person has posted.

A **page** is a set of **components**, listed under optional group headings. Each component reads
its state from one or more **sources**:

- **Alerts** — the open alerts whose labels match, from any integration. By severity, `critical`
  means down, `info` is ignored and everything else means degraded; or choose one state for the
  source. Silenced and inhibited alerts do not count. Acknowledged ones do.
- **A Watch check** — down when the check stops checking in. See [Shorthop Watch](watch.md).

An uptime service you already use can post to a *webhook* integration; its alerts then match like
any other.

| State | Means |
|---|---|
| Operational | every source was read and none is failing |
| Degraded | the worst source is failing, but not down |
| Down | at least one source says so |
| Unknown | nobody has looked: no source yet, a Watch check that is paused, never pinged or deleted, or the push relay could not be asked for 5 minutes |

The worst source decides, and an unknown source is never shown as operational. When a
Prometheus stops sending its Watchdog, the page names it: no alerts from it proves nothing.

## Tell customers

You choose a page's address when you create it, `status.shorthop.io/<address>`. **Make public** puts
the page there, and its card on *Status* then shows the link. An address belongs to the first customer
who makes a page public on it. It is served outside your own
servers, so it stays up when they do not. It needs the [push relay](phones.md#the-push-relay).

The page has a **language** of its own: English, French, Italian, Spanish, German or Portuguese. Choose
it when you create the page, or later with **Edit**. Headings, states, dates and numbers follow it. What
you write is shown as you wrote it, so write it in that language too.

Nothing is published automatically. While nobody has posted anything, every component reads as
operational, and the *Status* page marks where that differs from what Shorthop sees.

Post an update from the *Status* page, or with **Tell customers** on an incident:

- **Affected** and **They are** decide what the public page shows for those components until the
  next update.
- **Stage** goes from investigating to identified, monitoring and resolved. Resolved ends it.
- The text is published as you write it. Nothing is filled in from an alert.

Resolving an incident does not end what you told customers. Shorthop reminds you while the two
differ.

| Public | Stays in your Shorthop |
|---|---|
| the page name, its components and their groups | what Shorthop sees, sources, alerts and labels |
| titles, texts, times and stages you post | who wrote them, and which incident they are about |

An update is out within seconds, and everywhere in the world within about a minute. If it could not
be sent, the *Status* page says why and Shorthop keeps trying. Your Shorthop confirms the page every
hour; after 90 minutes without that, the page shows when it was last confirmed instead of a
state.

The page keeps 90 days of history. Its percentage is the time without a *published* outage, not a
measurement. Visitors can follow it as RSS (`/feed.xml`) or read it as JSON (`/status.json`).

## Who can do what

| | Scope |
|---|---|
| See the *Status* page | `alerts:read` |
| Post, correct and delete updates | `status:publish` (responders and admins) |
| Edit pages, components and sources; make a page public or take it down | `config:write` |
