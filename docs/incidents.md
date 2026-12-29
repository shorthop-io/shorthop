# Incidents

An **alert** is one fault, recognised each time it comes back. An **incident** is what pages people:
one or more alerts that belong together, so ten crash-looping pods page you once. Most incidents hold
a single alert, and then the incident page is that alert's page too.

## The list

*Incidents* shows what is open for **My teams**; choose **All teams** for the rest. Under
**Resolved** and **All** you find the earlier ones. Search by alert name or by number (`#42`), and
narrow the list with labels, such as `namespace=payments`.

**Not paged** holds the alerts that matched no route, so nobody was told. Look there after adding a
new sender. If one of them should page somebody, add a [route](getting-started.md) for it. A search
also says when an alert there matches.

## On an incident

- **Acknowledge** stops the escalation. The others who were paged see who has it.
- **Escalate now** runs the next step at once instead of waiting for it.
- **Silence** keeps it quiet for an hour, until 08:00 or for up to a week. Nothing about it is sent
  meanwhile, and escalation goes on where it was when the silence ends.
- **Move to another team** pages that team from step 1 of its policy. **Add responder** pages one more
  person.
- **What fixed it?** is asked when you resolve, and can be filled in or corrected afterwards. The next
  person paged for the same alert reads it first.
- **Tell customers** posts to your public [status page](status.md#tell-customers), once you have one
  (coming soon).

Below that: the [runbook](connect/runbooks.md), the history (how often it fired before and what fixed
it), the timeline with everybody's notes, and **Who was told**, with whether each page arrived. When an
incident holds several alerts they are listed, and each opens in place with its own history.

Resolving does not mute anything. If the problem is still there, the sender fires it again and a new
incident opens.

## Links and the API

A link to a single alert opens that alert, with a link to its incident. The API has both:
`GET /api/v1/incidents` and `GET /api/v1/alerts`, with the same search as the page (`q`, and `label` as
`key=value`). `GET /api/v1/alerts?routed=false` is the *Not paged* list.
