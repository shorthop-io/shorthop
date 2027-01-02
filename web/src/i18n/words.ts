/** Words the SERVER sends that the pages show through word(): statuses, roles, kinds. Listed here
 *  because no tr("…") names them, so scripts/i18n.mjs can ask for their translation too.
 *  After ## is what the word is said about: French needs "résolu" for an incident, "résolue" for
 *  an alert. A word that is not listed shows as the server sent it. */
export const WORDS: string[] = [
  // An incident, and what was sent about it.
  "triggered", "acknowledged", "resolved", "escalated",
  // A page in the Delivery log.
  "sent##delivery", "pending##delivery", "failed##delivery", "suppressed##delivery",
  // A message another service sent.
  "sent", "pending", "failed", "partial",
  // A silence.
  "active", "expired",
  // An alert's timeline.
  "fired##alert", "routed##alert", "opened##alert", "triage##alert", "acknowledged##alert", "resolved##alert", "resolution noted##alert", "note##alert",
  "silenced##alert", "unsilenced##alert", "labels##alert", "level##alert", "reassigned##alert",
  "responder##alert", "escalation##alert", "notified##alert",
  // People, channels, the theme.
  "admin", "responder", "viewer",
  "email", "phone", "push", "sms", "voice", "webhook",
  "system", "light", "dark",
];
