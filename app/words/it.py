"""Italian. "Tu"; the on-call words are those of the glossary in CLAUDE.md, M8: page = avvisare / una
notifica, an alert = "l'alert" (masculine, invariable), acknowledge = prendere in carico, on call =
reperibile, schedule = calendario dei turni, override = sostituzione, silence = silenzio, severity =
gravità, responder = operatore, step = passaggio."""

WORDS = {
    # The sign-in page
    "sign in": "accesso",
    "Alerts and on-call.": "Alert e reperibilità.",
    "Sign in with a password (break-glass)": "Accedi con una password (accesso di emergenza)",
    "Email": "Email",
    "Password": "Password",
    "Sign in": "Accedi",
    "Sign in with {name}": "Accedi con {name}",
    "Too many failed sign-ins — wait 15 minutes and try again.":
        "Troppi tentativi non riusciti. Aspetta 15 minuti e riprova.",
    "Wrong email or password.": "Email o password errata.",
    "{email} has no Shorthop account. Ask an admin to invite you.":
        "{email} non ha un account Shorthop. Chiedi un invito a un amministratore.",

    # Push, texts and calls
    "Firing: {what}": "Attivato: {what}",
    "Still firing: {what}": "Ancora attivo: {what}",
    "Resolved: {what}": "Risolto: {what}",
    "Test: {what}": "Prova: {what}",
    "Resolved.": "Risolto.",
    "Resolved by {who}.": "Risolto da {who}.",
    "All alerts resolved.": "Tutti gli alert sono risolti.",
    "{n} open alerts.": ("{n} alert aperto.", "{n} alert aperti."),
    "This is Shorthop. {title}. {body}": "Qui Shorthop. {title}. {body}",
    "and##spoken": "e",
    "Shorthop: an incident needs your attention": "Shorthop: un incidente richiede la tua attenzione",

    # The history of an alert, and a moved incident
    "First time this alert has fired.": "È la prima volta che scatta questo alert.",
    "Seen {n} times before.": ("Già visto {n} volta.", "Già visto {n} volte."),
    "Last fixed by {who}: {what}": "Ultima correzione di {who}: {what}",
    "Last fixed: {what}": "Ultima correzione: {what}",
    "Moved to this team by {who} from {rest}.": "Passato a questo team da {who}. Prima: {rest}.",
    "Moved to this team by {who}.": "Passato a questo team da {who}.",
    "Moved to this team.": "Passato a questo team.",
    "fixed": "corretto", "restarted": "riavviato", "scaled": "risorse aumentate",
    "config change": "modifica di configurazione", "rollback": "rollback",
    "upstream": "causa esterna", "false positive": "falso positivo", "no action": "nessuna azione",
    "other": "altro",

    # Email about an incident
    "FIRING": "ATTIVATO", "STILL FIRING": "ANCORA ATTIVO", "RESOLVED": "RISOLTO", "TEST": "PROVA",
    "Incident #{n}: {title}": "Incidente #{n}: {title}",
    "Status: {status}": "Stato: {status}",
    "triggered##incident": "attivato", "acknowledged##incident": "preso in carico",
    "resolved##incident": "risolto",
    "firing##alert": "attivo", "acknowledged##alert": "preso in carico", "resolved##alert": "risolto",
    "Acknowledged by {who}": "Preso in carico da {who}",
    "Open in Shorthop: {url}": "Apri in Shorthop: {url}",
    "Alerts ({open} open of {total}):": "Alert (aperti: {open} su {total}):",
    "runbook: {url}": "runbook: {url}",
    "…and {n} more": "…e altri {n}",

    # Other email
    "[ON CALL] You are now on call for {schedule}": "[REPERIBILITÀ] Ora sei reperibile: {schedule}",
    "You are on call for {schedule}.": "Sei reperibile: {schedule}.",
    "You are on call for {schedule} until {when} ({zone}).":
        "Sei reperibile: {schedule}, fino a {when} ({zone}).",
    "Schedule: {url}": "Turni: {url}",
    "[TEST] Shorthop email settings": "[PROVA] Impostazioni email di Shorthop",
    "This is a test from Shorthop, sent by {who}.\nIf you can read it, Shorthop can send email.":
        "Questa è una prova di Shorthop, inviata da {who}.\nSe la leggi, Shorthop può inviare email.",
    "[TEST] Shorthop channel {name}": "[PROVA] Canale Shorthop {name}",
    "A test from Shorthop for channel '{name}'.\nSent by {who}.":
        "Una prova di Shorthop per il canale “{name}”.\nInviata da {who}.",
    "{name}'s phone \"{phone}\"": "Il telefono di {name}, “{phone}”,",
    "A phone, \"{phone}\",": "Un telefono, “{phone}”,",
    "[Shorthop] {phone} will stop receiving pages on {date}":
        "[Shorthop] {phone} non riceverà più notifiche da {date}",
    "[Shorthop] {phone} will stop receiving pages soon":
        "[Shorthop] {phone} tra poco non riceverà più notifiche",
    "{whose} has not been used with Shorthop for a month.":
        "{whose} non viene usato con Shorthop da un mese.",
    "Unless the Shorthop app is opened on it, it is signed out of the push relay on {date} and stops "
    "receiving pages. Opening the app once is enough.":
        "Se non ci apri l'app Shorthop, verrà disconnesso dal relay push ({date}) e non riceverà più "
        "notifiche. Basta aprire l'app una volta.",
    "Unless the Shorthop app is opened on it, it is soon signed out of the push relay and stops "
    "receiving pages. Opening the app once is enough.":
        "Se non ci apri l'app Shorthop, tra poco verrà disconnesso dal relay push e non riceverà più "
        "notifiche. Basta aprire l'app una volta.",
    "If the phone is no longer used, unpair it in Shorthop (My account → Phones) to free its seat now.":
        "Se il telefono non si usa più, dissocialo in Shorthop (Il mio account → Telefoni) per liberare "
        "subito il suo posto.",
    "[Shorthop] {phone} was signed out and no longer receives pages":
        "[Shorthop] {phone} è stato disconnesso e non riceve più notifiche",
    "{whose} no longer has the Shorthop app (or its notifications were reset), so it was signed out of "
    "the push relay.":
        "{whose} non ha più l'app Shorthop (o le sue notifiche sono state reimpostate), quindi è stato "
        "disconnesso dal relay push.",
    "{whose} was signed out on the push relay's account page.":
        "{whose} è stato disconnesso dalla pagina dell'account del relay push.",
    "{whose} went unused for two months and was signed out of the push relay.":
        "{whose} non è stato usato per due mesi ed è stato disconnesso dal relay push.",
    "It receives no pages until the Shorthop app is opened on it again.":
        "Non riceverà notifiche finché non ci riapri l'app Shorthop.",

    # Test messages
    "Test from Shorthop": "Prova di Shorthop",
    "Test from Shorthop channel {name}": "Prova del canale Shorthop {name}",
    "This is a test for {name}.": "Questa è una prova per {name}.",
    "If you can read this, Shorthop can text you.":
        "Se leggi questo messaggio, Shorthop può mandarti SMS.",
    "If you can hear this, Shorthop can call you.": "Se senti questo messaggio, Shorthop può chiamarti.",
    ":wave: A test from Shorthop — this is where its incidents will appear.":
        ":wave: Una prova di Shorthop: i suoi incidenti compariranno qui.",
    "Sent by {who}": "Inviato da {who}",
    ":wave: A test from Shorthop channel *{name}*, sent by {who}. Incidents routed here will appear like "
    "this, with buttons to act on them.":
        ":wave: Una prova del canale Shorthop *{name}*, inviata da {who}. Gli incidenti destinati qui "
        "compariranno così, con i pulsanti per intervenire.",

    # The Slack message
    "Triggered": "Attivato", "Acknowledged": "Preso in carico", "Resolved": "Risolto",
    "Resolved by {who}": "Risolto da {who}",
    "{level} (set by hand)": "{level} (impostato a mano)",
    "team {name}": "team {name}", "no team": "nessun team",
    "{open} of {total} alert(s) open": "alert aperti: {open} su {total}",
    "opened {when}": "aperto {when}",
    "next escalation {when}": "prossima escalation {when}",
    "Silenced until {when} by {who} — nothing is sent and escalation is on hold":
        "Silenziato fino a {when} da {who}: non viene inviato nulla e l'escalation è sospesa",
    "Silenced until {when} by {who} — if it flaps back, nobody is paged":
        "Silenziato fino a {when} da {who}: se si ripresenta, nessuno viene avvisato",
    "Moved by {who} from {rest}": "Spostato da {who}. Prima: {rest}",
    "Moved by {who}": "Spostato da {who}",
    "(resolved)##alert": "(risolto)",
    "runbook": "runbook",
    "Runbook — {title}": "Runbook: {title}",
    "What fixed it?": "Come è stato corretto?", "What fixed it?##title": "Come è stato corretto",
    "Add note": "Aggiungi nota", "Add note…": "Aggiungi nota…",
    "End silence": "Termina il silenzio", "Silence…": "Silenzia…",
    "Open in Shorthop": "Apri in Shorthop",
    "Acknowledge": "Prendi in carico", "Resolve…": "Risolvi…", "Level": "Livello",
    "Move team…": "Cambia team…", "Escalate now": "Escalation immediata",
    "Add responder…": "Aggiungi operatore…",
    ":bell: You are paged about this incident": ":bell: Questo incidente ha bisogno di te",
    ":rotating_light: Still not acknowledged — you are paged again":
        ":rotating_light: Nessuno lo ha ancora preso in carico: nuova notifica per te",

    # Slack threads: what happened
    "{line}: {note}": "{line}: {note}",
    ":white_check_mark: Acknowledged by {who}": ":white_check_mark: Preso in carico da {who}",
    ":arrow_right: Moved by {who}: {change}; {outcome}": ":arrow_right: Spostato da {who}: {change}; {outcome}",
    "paging the new team now": "il nuovo team viene avvisato ora",
    "still acknowledged, nobody paged": "resta preso in carico, nessuno viene avvisato",
    "{line}; {n} queued pages to the old team cancelled": (
        "{line}; annullata {n} notifica in coda per il team precedente",
        "{line}; annullate {n} notifiche in coda per il team precedente"),
    ":wrench: What fixed it ({who}): {what}": ":wrench: Come è stato corretto ({who}): {what}",
    ":label: Level set by {who}: {old} → {new}": ":label: Livello impostato da {who}: {old} → {new}",
    "no level": "nessun livello", "no severity": "senza gravità",
    ":sos: {who} added responder {added}": ":sos: {who} ha aggiunto un operatore: {added}",
    "on call for {schedule}": "reperibile ({schedule})",
    ":robot_face: Suggestion from {who} (unverified): {text}":
        ":robot_face: Suggerimento di {who} (non verificato): {text}",
    ":zzz: Silenced for {span} by {who}": ":zzz: Silenziato per {span} da {who}",
    ":zzz: Alert {alert} silenced for {span} by {who}": ":zzz: Alert {alert} silenziato per {span} da {who}",
    ":bell: Silence ended by {who}": ":bell: Silenzio terminato da {who}",
    ":bell: Silence on alert {alert} ended by {who}": ":bell: Silenzio sull'alert {alert} terminato da {who}",
    "{n} days": ("{n} giorno", "{n} giorni"),
    ":large_green_circle: Resolved by {who}": ":large_green_circle: Risolto da {who}",
    ":large_green_circle: Resolved — every alert cleared":
        ":large_green_circle: Risolto: tutti gli alert sono rientrati",
    ":rotating_light: Escalated — step {n}: {who}": ":rotating_light: Escalation, passaggio {n}: {who}",
    "nobody reachable": "nessuno raggiungibile",
    ":warning: Could not reach {who} by phone — {did}": ":warning: {who}: telefono non raggiunto, {did}",
    "sending their delayed pages now": "le notifiche previste per dopo partono ora",
    "they were told another way": "persona già raggiunta in un altro modo",
    "and email failed too": "e anche l'email non è riuscita",
    "emailing them instead": "viene inviata un'email",
    "texting them instead": "viene inviato un SMS",
    "{did}, and texting them": "{did}, e viene inviato un SMS",
    ":sparkles: Part of a burst of {n} incidents — triage is on #{number}":
        ":sparkles: Fa parte di una raffica di {n} incidenti: il triage è in #{number}",
    ":sparkles: Part of a burst of {n} incidents — triage is on #{number} (owned by {team})":
        ":sparkles: Fa parte di una raffica di {n} incidenti: il triage è in #{number} (team {team})",

    # Slack forms (a form's title and its button hold 24 characters)
    "Cancel": "Annulla", "Save": "Salva", "Choose…": "Scegli…",
    "Resolve incident": "Risolvi l'incidente", "Resolve": "Risolvi",
    "What kind of fix": "Tipo di correzione", "What fixed it": "Come è stato corretto",
    "The next person paged for this alert sees it. Worth two sentences.":
        "Lo vedrà la prossima persona avvisata per questo alert. Bastano due frasi.",
    "Move to another team": "Passa a un altro team", "Move": "Passa",
    "Team": "Team", "Choose a team": "Scegli un team",
    "Escalation policy": "Policy di escalation", "The team's own": "Quella del team",
    "Empty = the team's default policy, or its only one.":
        "Vuoto = la policy predefinita del team, o l'unica che ha.",
    "Why": "Motivo", "Paging": "Notifiche",
    "Page the new team now (even if acknowledged)":
        "Avvisa subito il nuovo team (anche se già preso in carico)",
    "Add a responder": "Aggiungi un operatore", "Page them": "Avvisa",
    "A person": "Una persona", "Choose someone": "Scegli una persona",
    "…or whoever is on call": "…o chi è reperibile", "Choose a schedule": "Scegli un calendario dei turni",
    "Why (in the page)": "Motivo (nella notifica)",
    "Silence incident": "Silenzia l'incidente", "Silence": "Silenzia",
    "For": "Per", "How long": "Durata",
    "{n} minutes": ("{n} minuto", "{n} minuti"), "{n} hours": ("{n} ora", "{n} ore"),
    "{n} weeks": ("{n} settimana", "{n} settimane"),
    "The next person needs to know why this is quiet.":
        "La prossima persona deve sapere perché non arrivano notifiche.",
    "Silences alerts matching `{labels}` — nothing is sent while it lasts, escalation holds and resumes "
    "when the silence ends.":
        "Silenzia gli alert che corrispondono a `{labels}`: finché dura non viene inviato nulla, "
        "l'escalation si sospende e riprende alla fine del silenzio.",
    "(nothing to silence on)": "(niente da silenziare)",
    "Add a note": "Aggiungi una nota", "Add": "Aggiungi", "Note": "Nota",
    "Goes on the incident's timeline in Shorthop and into this thread.":
        "Va nella cronologia dell'incidente in Shorthop e in questo thread.",
    "Choose one person or one schedule": "Scegli una persona o un calendario dei turni",

    # The slash command
    "*{cmd}* — Shorthop in Slack": "*{cmd}*: Shorthop in Slack",
    "• `{cmd} oncall [schedule]` — who is on call now": "• `{cmd} oncall [turni]`: chi è reperibile ora",
    "• `{cmd} ping techops [P2] what you need` — open an incident for a team and page them now":
        "• `{cmd} ping techops [P2] cosa ti serve`: apri un incidente per un team e avvisalo subito",
    "• `{cmd} incidents` — open incidents": "• `{cmd} incidents`: incidenti aperti",
    "• `{cmd} show 42` — post incident #42 here, with its buttons":
        "• `{cmd} show 42`: pubblica qui l'incidente #42, con i suoi pulsanti",
    "• `{cmd} ack 42` · `resolve 42 [what fixed it]` · `level 42 P1` · `escalate 42` · `silence 42 2h` "
    "(up to {days}d) · `unsilence 42` · `note 42 text`":
        "• `{cmd} ack 42` · `resolve 42 [come è stato corretto]` · `level 42 P1` · `escalate 42` · "
        "`silence 42 2h` (al massimo {days}d) · `unsilence 42` · `note 42 testo`",
    "No schedule matches.": "Nessun calendario dei turni corrisponde.",
    "No schedules yet.": "Ancora nessun calendario dei turni.",
    "nobody": "nessuno",
    "• *{schedule}*: {who}": "• *{schedule}*: {who}",
    "• *{schedule}*: {who} until {when}": "• *{schedule}*: {who} fino a {when}",
    ":large_green_circle: No open incidents.": ":large_green_circle: Nessun incidente aperto.",
    "acked by {who}": "preso in carico da {who}",
    "(no teams yet)": "(ancora nessun team)",
    "Which team? `{cmd} ping <team> [level] what you need` — teams: {teams}":
        "Quale team? `{cmd} ping <team> [livello] cosa ti serve`. Team: {teams}",
    "No team `{name}` — teams: {teams}": "Nessun team `{name}`. Team: {teams}",
    "Say what you need: `{cmd} ping {team} the database is down`":
        "Scrivi cosa ti serve: `{cmd} ping {team} il database è fuori servizio`",
    "You already asked: incident {link} is {status}. Nobody was paged again — send a new `{cmd} ping` if "
    "you need them again.":
        "L'hai già chiesto: l'incidente {link} è {status}. Nessuno è stato avvisato di nuovo. "
        "Se serve ancora, invia un nuovo `{cmd} ping`.",
    ":sos: Paging *{team}* now ({level}) — incident {link}.":
        ":sos: Il team *{team}* viene avvisato ora ({level}): incidente {link}.",
    "(Could not post it in this channel — invite the app here to follow it in the channel.)":
        "(Impossibile pubblicarlo in questo canale: invita qui l'app per seguirlo nel canale.)",
    "*Nobody is paged yet.* Which of {team}'s policies should page them?":
        "*Nessuno è stato ancora avvisato.* Quale policy del team {team} va usata?",
    "Make one of them the team's default (Shorthop → Escalation) and this is not asked again.":
        "Rendine una predefinita per il team (Shorthop → Escalation) e non ti verrà più chiesto.",
    "#{n} is already in this channel — it was redrawn.": "#{n} è già in questo canale: è stato aggiornato.",
    "Posted.": "Pubblicato.",
    "Which level? {levels}": "Quale livello? {levels}",
    "For how long? e.g. `{verb} 42 30m`, `{verb} 42 2h` or `{verb} 42 3d`":
        "Per quanto tempo? Ad es. `{verb} 42 30m`, `{verb} 42 2h` o `{verb} 42 3d`",
    "#{n} acknowledged.": "#{n} preso in carico.",
    "#{n} resolved.": "#{n} risolto.",
    "#{n} set to {level}.": "#{n}: livello {level}.",
    "#{n} escalated — the next step runs now.": "#{n}: escalation avviata, il prossimo passaggio parte ora.",
    "#{n} silenced for {span}.": "#{n} silenziato per {span}.",
    "#{n} no longer silenced — escalation picks up where it was.":
        "#{n} non è più silenziato: l'escalation riprende da dov'era.",
    "#{n} noted.": "#{n}: nota aggiunta.",

    # Errors: people, teams and integrations
    "phone: your rules text or call you, which needs the number with its country code (e.g. +46 70 123 45 "
    "67). Remove those rules first to clear it.":
        "telefono: le tue regole ti mandano SMS o ti chiamano, e per questo serve il numero con il prefisso "
        "internazionale (ad es. +46 70 123 45 67). Per cancellarlo, rimuovi prima quelle regole.",
    "a text or call needs your phone number with its country code (My account → Profile, e.g. +46 70 123 "
    "45 67)":
        "per SMS e chiamate serve il tuo numero di telefono con il prefisso internazionale (Il mio "
        "account → Profilo, ad es. +46 70 123 45 67)",
    "a user with that email already exists": "esiste già un utente con questa email",
    "you cannot disable or demote yourself": "non puoi disattivare il tuo account né ridurne il ruolo",
    "a team with that slug already exists": "esiste già un team con questo slug",
    "only an owner of this team (or config:write) may change it":
        "può modificarlo solo un responsabile di questo team (o chi ha config:write)",
    "not a member of this team": "non fa parte di questo team",
    "your role does not include: {names}": "il tuo ruolo non comprende: {names}",
    "token not found": "token non trovato",
    "the built-in integration cannot be changed": "l'integrazione incorporata non può essere modificata",
    "an integration with that name already exists": "esiste già un'integrazione con questo nome",
    "the built-in integration cannot be deleted": "l'integrazione incorporata non può essere eliminata",
    "only a messages integration has allowed channels":
        "solo un'integrazione per i messaggi ha canali autorizzati",
    "a messages integration needs at least one allowed channel":
        "un'integrazione per i messaggi richiede almeno un canale autorizzato",
    "channel {cid} not found": "canale {cid} non trovato",
    "channel {name} is a {kind} channel; messages go to email, Slack or webhook channels":
        "il canale {name} è di tipo {kind}; i messaggi vanno a canali email, Slack o webhook",
    "only a prometheus integration can be compared with a Prometheus":
        "solo un'integrazione prometheus può essere confrontata con un Prometheus",
    "set a Prometheus URL on this integration first":
        "prima imposta un URL di Prometheus su questa integrazione",
    "the built-in integration has no token to rotate":
        "l'integrazione incorporata non ha un token da rinnovare",
    "timezone: '{tz}' is not a time zone (e.g. Europe/Stockholm)":
        "fuso orario: “{tz}” non è un fuso orario (ad es. Europe/Stockholm)",
    "phone: digits, spaces and an optional leading + (e.g. +46 70 123 45 67)":
        "telefono: cifre, spazi e, se vuoi, un + iniziale (ad es. +46 70 123 45 67)",
    "phone: check the number, {why}": "telefono: controlla il numero, {why}",

    # Alerts, silences and scopes
    "alert not found": "alert non trovato",
    "this alert is already resolved": "questo alert è già risolto",
    "unknown category; use one of: {names}": "categoria sconosciuta; usa una di queste: {names}",
    "note is empty": "la nota è vuota",
    "kind must be one of {names}": "kind deve essere uno di questi: {names}",
    "ends_at is in the past": "ends_at è nel passato",
    "a silence may last at most {cap}": "un silenzio può durare al massimo {cap}",
    "this alert has no labels to silence on — make a silence on the Silences page":
        "questo alert non ha etichette su cui basare un silenzio: creane uno nella pagina Silenzi",
    "silence for 1 minute to {max} days": "un silenzio va da 1 minuto a {max} giorni",
    "this is not silenced": "non è silenziato",
    "silence not found": "silenzio non trovato",
    "label filter '{item}' must be key=value":
        "il filtro per etichetta “{item}” deve avere la forma chiave=valore",
    "requires the '{scope}' scope": "richiede lo scope “{scope}”",
    "unknown scope(s): {names}. Valid: {valid}": "scope sconosciuti: {names}. Validi: {valid}",

    # Calendar links and contact rules
    "calendar link not found": "link al calendario non trovato",
    "schedule not found": "calendario dei turni non trovato",
    "at most {max} calendar links — revoke one you no longer use":
        "al massimo {max} link al calendario: revocane uno che non usi più",
    "schedule_id: that schedule does not exist": "schedule_id: questo calendario dei turni non esiste",
    "at least one rule — otherwise nobody can reach you":
        "almeno una regola, altrimenti nessuno può raggiungerti",
    "at most {max} rules": "al massimo {max} regole",
    "rule #{n} must be an object": "regola #{n}: deve essere un oggetto",
    "rule #{n}: method must be one of {names}": "regola #{n}: method deve essere uno di questi: {names}",
    "rule #{n}: delay_minutes must be a number": "regola #{n}: delay_minutes deve essere un numero",
    "rule #{n}: delay must be 0–{max} minutes": "regola #{n}: il ritardo deve essere tra 0 e {max} minuti",
    "rule #{n}: severities must be a list of names, or omitted for all":
        "regola #{n}: severities deve essere un elenco di nomi; omettilo per includerle tutte",

    # Delivery: email, webhooks and push
    "email is not configured (Settings → Email: server and From address)":
        "l'email non è configurata (Impostazioni → Email: server e indirizzo del mittente)",
    "SMTP: {kind}: {value}": "SMTP: {kind}: {value}",
    "the webhook URL": "l'URL del webhook",
    "{what} is not an http(s) URL": "{what} non è un URL http(s)",
    "{host} does not resolve": "{host} non viene risolto dal DNS",
    "{host} points at a private or internal address — add it to WEBHOOK_PRIVATE_HOSTS (Settings) if that "
    "is intended":
        "{host} punta a un indirizzo privato o interno: se è voluto, aggiungilo a WEBHOOK_PRIVATE_HOSTS "
        "(Impostazioni)",
    "unknown placeholder {{{{{key}}}}} — for an alert label use {{{{labels.{key}}}}}":
        "segnaposto sconosciuto {{{{{key}}}}}: per un'etichetta dell'alert usa {{{{labels.{key}}}}}",
    "the body template does not render to valid JSON ({why})":
        "il modello del corpo non produce un JSON valido ({why})",
    "unsupported method {method}": "metodo {method} non supportato",
    "could not reach the webhook ({kind})": "impossibile raggiungere il webhook ({kind})",
    "webhook answered HTTP {code}: {detail}": "il webhook ha risposto HTTP {code}: {detail}",
    "webhook answered HTTP {code}": "il webhook ha risposto HTTP {code}",
    "that phone is unpaired or has no push token":
        "questo telefono è stato dissociato o non ha un token push",
    "could not reach Expo push ({kind})": "impossibile raggiungere Expo push ({kind})",
    "Expo push answered HTTP {code}": "Expo push ha risposto HTTP {code}",
    "Expo push: {err}": "Expo push: {err}",
    "signed out of the push relay": "disconnesso dal relay push",
    "this phone was refused": "questo telefono è stato rifiutato",
    "push relay: {value}": "relay push: {value}",
    "this phone is not registered": "questo telefono non è registrato",
    "push relay: {why}": "relay push: {why}",
    "Expo push: DeviceNotRegistered": "Expo push: DeviceNotRegistered",
    "no reason given": "nessun motivo indicato",
    "push relay: the phone was signed out ({value}); it is signed in again on the next attempt":
        "relay push: il telefono è stato disconnesso ({value}); verrà riconnesso al prossimo tentativo",
    "that person no longer has an account here": "questa persona non ha più un account qui",
    "{hour} texts went there in the last hour already": "SMS già inviati lì nell'ultima ora: {hour}",
    "unknown kind {kind}": "tipo sconosciuto: {kind}",
    "silenced until {until} by {who}": "silenziato fino a {until} da {who}",
    "gone##incident": "non più presente",
    "{state} by {who} before this delayed page was due":
        "{state} da {who} prima dell'invio di questa notifica ritardata",
    "{state} before this delayed page was due": "{state} prima dell'invio di questa notifica ritardata",
    "the channel does not send '{event}' events": "il canale non invia eventi “{event}”",

    # Phones
    "too many pairing attempts — wait a few minutes":
        "troppi tentativi di associazione: aspetta qualche minuto",
    "that code is wrong, used or expired — make a new one on the web":
        "questo codice è errato, già usato o scaduto: creane uno nuovo sul web",
    "device not found": "dispositivo non trovato",
    "not an Expo push token": "non è un token push di Expo",
    "no control characters": "senza caratteri di controllo",
    "not a channel id": "non è un ID di canale",
    "only a paired phone can do this": "può farlo solo un telefono associato",
    "a phone cannot pair another phone": "un telefono non può associarne un altro",

    # Label rules
    "not evaluated — an earlier rule has 'stop'": "non valutata: una regola precedente ha “Fermati qui”",
    "text pattern longer than {max} characters": "pattern di testo più lungo di {max} caratteri",
    "text pattern is not a valid regex: {why}": "il pattern di testo non è una regex valida: {why}",
    "text field '{text_field}' is not a valid annotation name":
        "il campo di testo “{text_field}” non è un nome di annotazione valido",
    "set_labels: at least one label to set": "set_labels: almeno un'etichetta da impostare",
    "set_labels: at most {max}": "set_labels: al massimo {max}",
    "set_labels: '{k}' is not a valid label name": "set_labels: “{k}” non è un nome di etichetta valido",
    "set_labels: '{k}' cannot be changed by a rule":
        "set_labels: “{k}” non può essere modificata da una regola",
    "set_labels: the value of '{k}' is too long or has a line break":
        "set_labels: il valore di “{k}” è troppo lungo o contiene un'interruzione di riga",

    # Incidents
    "team {name} has no escalation policies — choose which one pages them":
        "il team {name} non ha policy di escalation: scegli quale deve avvisarlo",
    "team {name} has {value} escalation policies — choose which one pages them":
        "il team {name} ha {value} policy di escalation: scegli quale deve avvisarlo",
    "the incident is already with that team and policy":
        "l'incidente è già assegnato a quel team e a quella policy",
    "it is acknowledged, so nobody is being paged — add a responder or move it to another team instead":
        "è già preso in carico, quindi nessuno viene avvisato: aggiungi un operatore o passalo a un altro "
        "team",
    "its escalation policy has no further steps — add a responder instead":
        "la sua policy di escalation non ha altri passaggi: aggiungi un operatore",
    "this incident is already resolved": "questo incidente è già risolto",
    "name one person or one schedule": "indica una persona o un calendario dei turni",
    "that person does not exist or is disabled": "questa persona non esiste o il suo account è disattivato",
    "that schedule does not exist": "questo calendario dei turni non esiste",
    "{who} cannot be reached — no email, phone or Slack to page":
        "{who}: impossibile avvisare questa persona, non ha email, telefono né Slack",
    "this incident's alerts share no labels to silence on — make a silence on the Silences page":
        "gli alert di questo incidente non hanno etichette in comune su cui basare un silenzio: creane "
        "uno nella pagina Silenzi",
    "silence for 1 minute to {days} days": "un silenzio va da 1 minuto a {days} giorni",
    "say what you need help with": "scrivi per cosa ti serve aiuto",
    "that team does not exist": "questo team non esiste",
    "that escalation policy does not exist": "questa policy di escalation non esiste",
    "team {name} has no escalation policy — give it one (Escalation), so Shorthop knows who to page":
        "il team {name} non ha una policy di escalation: assegnagliene una (Escalation), così Shorthop sa "
        "chi avvisare",
    "team {name} is paged by {value} escalation policies ({names}) — choose which one":
        "il team {name} viene avvisato da {value} policy di escalation ({names}): scegli quale",
    "unknown level {level}; use one of: {names}":
        "livello sconosciuto: {level}; usa uno di questi: {names}",
    "channel {name}": "canale {name}",
    "user {email}": "utente {email}",
    "on call##target": "reperibile",
    "team##target": "team",
    "call##target": "chiamata",
    "text##target": "SMS",
    "after {n} min": "dopo {n} min",
    "added by {actor}": "operatore aggiunto da {actor}",

    # Jira
    "the account may not do this": "l'account non è autorizzato a farlo",
    "the email/token was refused": "email o token rifiutati",
    "not found (site, project or issue)": "non trovato (sito, progetto o ticket)",
    "Jira answered HTTP {code}": "Jira ha risposto HTTP {code}",
    "{key} has no transition named '{done_transition}' from its current status (available: {names})":
        "{key} non ha una transizione “{done_transition}” dal suo stato attuale (disponibili: {names})",
    "Jira created an issue but did not say its key":
        "Jira ha creato un ticket ma non ne ha comunicato la chiave",
    "project {value} has no issue type '{wanted}' (it has: {names})":
        "il progetto {value} non ha il tipo di ticket “{wanted}” (ha: {names})",
    "the channel was deleted or disabled": "il canale è stato eliminato o disattivato",
    "config.site: your Jira's address, e.g. https://acme.atlassian.net":
        "config.site: l'indirizzo del tuo Jira, ad es. https://acme.atlassian.net",
    "config.site: the site's address only, not a board or issue link":
        "config.site: solo l'indirizzo del sito, non il link a una board o a un ticket",
    "the Jira site": "il sito Jira",
    "config.site: {why}": "config.site: {why}",
    "config.email: the Atlassian account's email (Jira Cloud), or empty for a Data Center personal access "
    "token":
        "config.email: l'email dell'account Atlassian (Jira Cloud), o vuoto per un personal access token "
        "di Data Center",
    "config.api_token: there is no stored token to keep":
        "config.api_token: non c'è un token salvato da mantenere",
    "config.api_token: an Atlassian API token (Cloud) or personal access token (Data Center)":
        "config.api_token: un token API di Atlassian (Cloud) o un personal access token (Data Center)",
    "config.project_key: the project's key, e.g. OPS":
        "config.project_key: la chiave del progetto, ad es. OPS",
    "config.labels: up to 10 labels, without spaces": "config.labels: fino a 10 etichette, senza spazi",
    "the channel has no API token": "il canale non ha un token API",
    "could not reach Jira ({kind})": "impossibile raggiungere Jira ({kind})",

    # Incident levels
    "at least one level": "almeno un livello",
    "at most {max} levels": "al massimo {max} livelli",
    "level #{n} must be an object": "livello #{n}: deve essere un oggetto",
    "level #{n}: a short name — letters, digits, . _ - (e.g. P1, SEV2)":
        "livello #{n}: un nome breve con lettere, cifre, . _ - (ad es. P1, SEV2)",
    "level {name} is listed twice": "il livello {name} compare due volte",
    "level {name}: the severity it maps to (e.g. critical, warning)":
        "livello {name}: la gravità a cui corrisponde (ad es. critical, warning)",

    # The model behind AI triage
    "the model provider refused the API key": "il fornitore del modello ha rifiutato la chiave API",
    "the API key may not use this model": "la chiave API non può usare questo modello",
    "unknown model {model}": "modello sconosciuto: {model}",
    "the model provider rejected the request: {why}":
        "il fornitore del modello ha rifiutato la richiesta: {why}",
    "rate limited by the model provider": "limite di richieste del fornitore del modello raggiunto",
    "model provider error {code}": "errore {code} del fornitore del modello",
    "could not reach the model provider": "impossibile raggiungere il fornitore del modello",
    "an OpenAI-compatible profile needs a base URL":
        "un profilo compatibile con OpenAI richiede un URL di base",
    "an OpenAI-compatible profile needs a model name":
        "un profilo compatibile con OpenAI richiede il nome di un modello",
    "could not reach the model ({kind})": "impossibile raggiungere il modello ({kind})",
    "the model endpoint refused the API key": "l'endpoint del modello ha rifiutato la chiave API",
    "model endpoint error {code}": "errore {code} dell'endpoint del modello",
    "the model endpoint rejected the request ({code}): {value}":
        "l'endpoint del modello ha rifiutato la richiesta ({code}): {value}",
    "the model endpoint answered something that is not a chat completion":
        "la risposta dell'endpoint del modello non è una chat completion",
    "unknown model provider {provider}": "fornitore del modello sconosciuto: {provider}",
    "no API key on the triage profile": "il profilo di triage non ha una chiave API",

    # Matchers
    "matchers must be a list": "matchers deve essere un elenco",
    "at least one matcher is required": "serve almeno una condizione",
    "at most {max} matchers": "al massimo {max} condizioni",
    "matcher #{n} must be an object": "condizione #{n}: deve essere un oggetto",
    "matcher #{n}: '{name}' is not a valid label name":
        "condizione #{n}: “{name}” non è un nome di etichetta valido",
    "matcher #{n}: regex longer than {max} chars": "condizione #{n}: regex più lunga di {max} caratteri",
    "matcher #{n}: invalid regex: {why}": "condizione #{n}: regex non valida: {why}",
    "at least one matcher must require a label value (e.g. alertname=\"X\"); this set would match every "
    "alert":
        "almeno una condizione deve richiedere il valore di un'etichetta (ad es. alertname=\"X\"); queste "
        "corrisponderebbero a ogni alert",

    # MCP servers
    "{name}: no answer within {timeout}s": "{name}: nessuna risposta entro {timeout} s",
    "{name}: could not reach the server ({kind})": "{name}: impossibile raggiungere il server ({kind})",
    "{name}: refused ({code}) — check its credential":
        "{name}: accesso rifiutato ({code}), controlla la credenziale",
    "{name}: HTTP {code} for {method}": "{name}: HTTP {code} per {method}",
    "the server's stream ended without an answer": "lo stream del server è terminato senza una risposta",
    "the server's answer is not JSON-RPC": "la risposta del server non è JSON-RPC",
    "the server's answer is not JSON": "la risposta del server non è JSON",

    # Messages
    "message not found": "messaggio non trovato",
    "the attachments are no longer stored": "gli allegati non sono più conservati",
    "delivery not found": "invio non trovato",
    "pending##delivery": "in attesa",
    "sent##delivery": "inviato",
    "only a failed delivery can be retried; this one is {status}":
        "si può ritentare solo un invio non riuscito; lo stato di questo è {status}",
    "the channel is disabled": "il canale è disattivato",
    "unexpected error — see Shorthop's logs": "errore imprevisto: consulta i log di Shorthop",
    "one line only": "una sola riga",

    # Single sign-on
    "Could not reach the sign-in provider. Use the password sign-in below, or try again shortly.":
        "Impossibile raggiungere il provider di accesso. Accedi con la password qui sotto o riprova tra "
        "poco.",
    "Single sign-on is not configured.": "Il single sign-on non è configurato.",
    "Sign-in was cancelled.": "L'accesso è stato annullato.",
    "Sign-in could not be verified (the request did not match this browser session). Please try again.":
        "Impossibile verificare l'accesso (la richiesta non corrisponde a questa sessione del browser). "
        "Riprova.",
    "The sign-in provider did not return an authorization code.":
        "Il provider di accesso non ha restituito un codice di autorizzazione.",
    "Sign-in could not be verified. Please try again.": "Impossibile verificare l'accesso. Riprova.",
    "That account's email address is not verified.":
        "L'indirizzo email di questo account non è verificato.",
    "The sign-in provider did not return an email address.":
        "Il provider di accesso non ha restituito un indirizzo email.",
    "That email domain may not sign in to Shorthop.":
        "Questo dominio email non è autorizzato ad accedere a Shorthop.",
    "Could not reach the sign-in provider to complete sign-in.":
        "Impossibile raggiungere il provider di accesso per completare l'accesso.",
    "The sign-in provider rejected the sign-in attempt.":
        "Il provider di accesso ha rifiutato il tentativo di accesso.",
    "The sign-in provider's response was incomplete.":
        "La risposta del provider di accesso era incompleta.",
    "Could not verify the sign-in provider's response.":
        "Impossibile verificare la risposta del provider di accesso.",

    # Schedules, routes and policies
    "a schedule needs at least one layer": "un calendario dei turni richiede almeno un livello",
    "at most 10 layers": "al massimo 10 livelli",
    "layer #{n} must be an object": "livello #{n}: deve essere un oggetto",
    "layer #{n}: 1–50 people": "livello #{n}: da 1 a 50 persone",
    "layer #{n}: rotation_hours must be a number": "livello #{n}: rotation_hours deve essere un numero",
    "layer #{n}: rotation between 1 hour and 4 weeks": "livello #{n}: rotazione tra 1 ora e 4 settimane",
    "layer #{n}: start must be a local date-time like 2026-10-19T09:00":
        "livello #{n}: start deve essere una data e ora locale come 2026-10-19T09:00",
    "layer #{n}: restriction needs start and end as HH:MM":
        "livello #{n}: restriction richiede start ed end nel formato HH:MM",
    "layer #{n}: restriction days are 0 (Monday) … 6 (Sunday)":
        "livello #{n}: i giorni di restriction vanno da 0 (lunedì) a 6 (domenica)",
    "ids must list every label rule exactly once":
        "ids deve elencare ogni regola delle etichette esattamente una volta",
    "group_by: not label names: {names}": "group_by: non sono nomi di etichette: {names}",
    "ids must list every route exactly once": "ids deve elencare ogni route esattamente una volta",
    "a policy needs at least one step": "una policy richiede almeno un passaggio",
    "at most {max} steps": "al massimo {max} passaggi",
    "step #{n}: delay_minutes must be a number": "passaggio #{n}: delay_minutes deve essere un numero",
    "step #{n}: delay_minutes must be between 0 and 1440":
        "passaggio #{n}: delay_minutes deve essere tra 0 e 1440",
    "step #{n}: a later step needs a delay, or it is the same step":
        "passaggio #{n}: un passaggio successivo richiede un'attesa, altrimenti è lo stesso passaggio",
    "step #{n}: needs 1–{max} targets": "passaggio #{n}: servono da 1 a {max} destinatari",
    "step #{n}: target type must be user, team, schedule or channel":
        "passaggio #{n}: il tipo di destinatario deve essere user, team, schedule o channel",
    "step #{n}: reach must be one of {names}, or left out":
        "passaggio #{n}: reach deve essere uno di questi, oppure va omesso: {names}",
    "choose the team this policy is the default for":
        "scegli il team per cui questa policy è la predefinita",
    "{field}: replace the placeholder {value} with your own value":
        "{field}: sostituisci il segnaposto {value} con il tuo valore",
    "a policy with that name already exists": "esiste già una policy con questo nome",
    "used by route(s): {names} — change them first": "in uso in queste route: {names}. Prima modificale",

    # Channels
    "only an admin can set up or try a phone number channel":
        "solo un amministratore può configurare o provare un canale di tipo numero di telefono",
    "config.number: a number with its country code, e.g. +46 70 123 45 67":
        "config.number: un numero con il prefisso internazionale, ad es. +46 70 123 45 67",
    "config.number: check the number, {why}": "config.number: controlla il numero, {why}",
    "config.method: voice or sms": "config.method: voice o sms",
    "config.channel_id: a Slack channel id (C… or G…) — pick one from the list":
        "config.channel_id: l'ID di un canale Slack (C… o G…): scegline uno dall'elenco",
    "config.to: 1–20 email addresses": "config.to: da 1 a 20 indirizzi email",
    "config.to: not email addresses: {names}": "config.to: non sono indirizzi email: {names}",
    "config.url must be an http(s) URL": "config.url deve essere un URL http(s)",
    "config.url: {err}": "config.url: {err}",
    "config.method: one of {names}": "config.method: uno di questi: {names}",
    "config.headers: an object of up to 20 name: value pairs":
        "config.headers: un oggetto con al massimo 20 coppie nome: valore",
    "config.headers: '{name}' is not a valid header name":
        "config.headers: “{name}” non è un nome di header valido",
    "config.headers: '{name}' is set by Shorthop": "config.headers: “{name}” viene impostato da Shorthop",
    "config.headers: '{name}' has no stored value to keep":
        "config.headers: “{name}” non ha un valore salvato da mantenere",
    "config.headers: the value of '{name}' is not allowed":
        "config.headers: il valore di “{name}” non è consentito",
    "config.body_template: a string of up to 10000 characters":
        "config.body_template: una stringa di al massimo 10000 caratteri",
    "config.body_template: {why}": "config.body_template: {why}",
    "config.events: a list of {names}": "config.events: un elenco tra {names}",
    "a channel's kind cannot change — create a new one":
        "il tipo di un canale non può cambiare: creane uno nuovo",
    "a channel with that name already exists": "esiste già un canale con questo nome",
    "used by triage profile(s): {names}": "in uso nei profili di triage: {names}",
    "used by messages key(s): {names}": "in uso nelle chiavi per i messaggi: {names}",
    "only webhook channels have a signing secret": "solo i canali webhook hanno un segreto di firma",
    "Slack: {why}": "Slack: {why}",
    "Jira: {why}": "Jira: {why}",
    "equal: not label names: {names}": "equal: non sono nomi di etichette: {names}",
    "{what} {obj_id} does not exist": "non esiste: {what} {obj_id}",

    # Providers of texts and calls: checks
    "{label}: must be text": "{label}: deve essere testo",
    "{label}: {why}": "{label}: {why}",
    "still needed: {names}": "manca ancora: {names}",
    "Account SID: needed with an API key (AC…)": "SID dell'account: serve insieme a una chiave API (AC…)",
    "Texts come from: Twilio does not send texts from Australia (au1). Leave it empty, or use a key from "
    "us1 or ie1":
        "Mittente degli SMS: Twilio non invia SMS dall'Australia (au1). Lascia vuoto, o usa una chiave di "
        "us1 o ie1",
    "it can neither text nor call yet: fill in what texts, or calls, need":
        "non può ancora né mandare SMS né chiamare: compila ciò che serve per gli SMS o per le chiamate",
    "no such provider": "questo fornitore non esiste",
    "name: give it a name": "name: assegna un nome",
    "a provider with that name already exists": "esiste già un fornitore con questo nome",
    "at most {max} providers": "al massimo {max} fornitori",
    "a provider's kind cannot change — add a new one":
        "il tipo di un fornitore non può cambiare: aggiungine uno nuovo",
    "ids must list every provider exactly once": "ids deve elencare ogni fornitore esattamente una volta",
    "a number with its country code, e.g. +46 70 123 45 67":
        "un numero con il prefisso internazionale, ad es. +46 70 123 45 67",
    "check the number, {why}": "controlla il numero, {why}",
    "{why}, or a name of at most 11 letters and digits":
        "{why}, o un nome di al massimo 11 lettere e cifre",
    "an http(s) URL": "un URL http(s)",
    "the whole private.key file, from -----BEGIN to END-----":
        "l'intero file private.key, da -----BEGIN a END-----",
    "letters and digits only, no spaces": "solo lettere e cifre, senza spazi",
    "an ID like 1a2b3c4d-…": "un ID come 1a2b3c4d-…",
    "the Twilio account SID (AC and 32 characters)": "il SID dell'account Twilio (AC e 32 caratteri)",
    "https://… to an MP3, WAV or OGG file": "https://… verso un file MP3, WAV o OGG",

    # Prometheus
    "use an http(s) URL, e.g. http://prometheus.monitoring:9090":
        "usa un URL http(s), ad es. http://prometheus.monitoring:9090",
    "the URL must not carry credentials": "l'URL non deve contenere credenziali",
    "host '{hostname}' is not allowed; allowed: {names} (Settings → Prometheus hosts)":
        "l'host “{hostname}” non è consentito; consentiti: {names} (Impostazioni → Host Prometheus)",
    "Prometheus host is not allowed": "l'host Prometheus non è consentito",
    "could not reach Prometheus ({kind})": "impossibile raggiungere Prometheus ({kind})",
    "Prometheus answered HTTP {code}": "Prometheus ha risposto HTTP {code}",
    "Prometheus response too large": "risposta di Prometheus troppo grande",
    "Prometheus did not answer JSON": "la risposta di Prometheus non è JSON",
    "Prometheus reported an error": "Prometheus ha segnalato un errore",
    "could not read Prometheus's config": "impossibile leggere la configurazione di Prometheus",

    # The push relay
    "the push relay did not answer JSON": "la risposta del relay push non è JSON",
    "the push relay answered without outcomes": "la risposta del relay push non contiene gli esiti",
    "signed out of the push relay after going unused — open the Shorthop app on this phone to sign it in "
    "again":
        "disconnesso dal relay push perché inutilizzato: apri l'app Shorthop su questo telefono per "
        "riconnetterlo",
    "signed out of the push relay on its account page — open the Shorthop app on this phone to sign it in "
    "again":
        "disconnesso dal relay push dalla pagina dell'account: apri l'app Shorthop su questo telefono per "
        "riconnetterlo",
    "no push relay is configured": "nessun relay push configurato",

    # Which route takes an alert
    "disabled##route": "disattivata",
    "not from one of this route's integrations": "non proviene da una delle integrazioni di questa route",
    "{matcher} does not match": "{matcher} non corrisponde",
    "all matchers match": "tutte le condizioni corrispondono",
    "catch-all (no matchers)": "prende tutto (nessuna condizione)",

    # Runbooks and suggestions
    "only the alert's team can edit its runbook": "solo il team dell'alert può modificarne il runbook",
    "that is not a suggestion on this alert": "non è un suggerimento su questo alert",
    "suggestion not found": "suggerimento non trovato",
    "verdict must be right or wrong": "verdict deve essere right o wrong",
    "no runbook for this alert yet": "ancora nessun runbook per questo alert",
    "the title is longer than {max} characters": "il titolo supera i {max} caratteri",
    "the runbook is longer than {max} characters": "il runbook supera i {max} caratteri",
    "a runbook needs some text — what to check, what fixes it":
        "un runbook non può essere vuoto: scrivi cosa controllare e come si corregge",
    "no alert with that signature": "nessun alert con questa firma",

    # Schedules and overrides
    "layer '{name}': user {uid} does not exist": "livello “{name}”: l'utente {uid} non esiste",
    "team does not exist": "il team non esiste",
    "a schedule with that name already exists": "esiste già un calendario dei turni con questo nome",
    "used by escalation policy(ies): {names}": "in uso nelle policy di escalation: {names}",
    "you can take a shift yourself; putting someone else on call needs config:write":
        "puoi prendere un turno tu; per rendere reperibile un'altra persona serve config:write",
    "user does not exist": "l'utente non esiste",
    "ends_at must be after starts_at": "ends_at deve essere successivo a starts_at",
    "that window is already over": "questo periodo è già finito",
    "an override may last at most {max} days": "una sostituzione può durare al massimo {max} giorni",
    "override not found": "sostituzione non trovata",
    "only the person covering, whoever created it, or config:write may remove it":
        "può rimuoverla solo chi copre il turno, chi l'ha creata o chi ha config:write",
    "unknown timezone '{timezone}' — use an IANA name like Europe/Stockholm":
        "fuso orario sconosciuto “{timezone}”: usa un nome IANA come Europe/Stockholm",

    # Settings
    "relay_url: https://host — no path, e.g. https://relay.shorthop.io":
        "relay_url: https://host senza percorso, ad es. https://relay.shorthop.io",
    "relay_key: the installation key from shorthop.io (shr_…)":
        "relay_key: la chiave di installazione da shorthop.io (shr_…)",
    "{key}: the token Slack shows, starting {prefix}":
        "{key}: il token mostrato da Slack, che inizia con {prefix}",
    "incident_levels: {why}": "incident_levels: {why}",
    "smtp_host: a host name, e.g. smtp.example.com (no scheme or port)":
        "smtp_host: un nome host, ad es. smtp.example.com (senza schema né porta)",
    "smtp_from: an address, or 'Name <address>'": "smtp_from: un indirizzo, oppure 'Nome <indirizzo>'",
    "to: an email address": "to: un indirizzo email",
    "'{raw}' — give only a host name or IP, no scheme, port or path":
        "“{raw}”: indica solo un nome host o un IP, senza schema, porta né percorso",
    "{key}: line breaks are not allowed": "{key}: le interruzioni di riga non sono consentite",

    # Slack
    "{why} (needs {scope})": "{why} (serve {scope})",
    "could not reach Slack ({kind})": "impossibile raggiungere Slack ({kind})",
    "Slack is not set up (Settings → Slack: bot token)":
        "Slack non è configurato (Impostazioni → Slack: token del bot)",
    "no Slack user has the email {email}": "nessun utente Slack ha l'email {email}",
    "that person no longer exists or is disabled":
        "questa persona non esiste più o il suo account è disattivato",
    "Slack did not open a DM": "Slack non ha aperto un messaggio diretto",
    "the channel no longer exists": "il canale non esiste più",
    "the channel has no Slack channel set": "nel canale non è impostato alcun canale Slack",
    "Shorthop could not tell who you are in Slack": "Shorthop non è riuscito a capire chi sei in Slack",
    "Shorthop could not look you up in Slack: {why}": "Shorthop non è riuscito a trovarti in Slack: {why}",
    "you are in another Slack workspace — act on this in Shorthop instead":
        "sei in un altro workspace Slack: intervieni invece da Shorthop",
    "bots and deactivated users cannot act on incidents":
        "bot e utenti disattivati non possono intervenire sugli incidenti",
    "Shorthop could not read your Slack email (the app needs the users:read.email scope — see Settings → "
    "Slack)":
        "Shorthop non è riuscito a leggere la tua email di Slack (all'app serve lo scope "
        "users:read.email: vedi Impostazioni → Slack)",
    "{email} is not a Shorthop user — ask an admin to invite you (People → Invite), then try again":
        "{email} non è un utente Shorthop: chiedi un invito a un amministratore (Persone → Invita), poi "
        "riprova",
    "your Shorthop account is disabled": "il tuo account Shorthop è disattivato",
    "your Shorthop role ({role}) may not do that — it needs {scope}":
        "il tuo ruolo in Shorthop ({role}) non può farlo: serve {scope}",
    "give the incident number, e.g. 42": "indica il numero dell'incidente, ad es. 42",
    "no incident #{n}": "l'incidente #{n} non esiste",
    "the app is not in that channel — invite it (/invite @Shorthop), or for a public channel give the app "
    "the chat:write.public scope":
        "l'app non è in quel canale: invitala (/invite @Shorthop) oppure, per un canale pubblico, dalle "
        "lo scope chat:write.public",
    "that channel does not exist, or it is private and the app is not in it":
        "questo canale non esiste, oppure è privato e l'app non ne fa parte",
    "the bot token was refused — check Settings → Slack":
        "il token del bot è stato rifiutato: controlla Impostazioni → Slack",
    "no bot token — check Settings → Slack": "nessun token del bot: controlla Impostazioni → Slack",
    "the bot token belongs to an app that was uninstalled":
        "il token del bot appartiene a un'app che è stata disinstallata",
    "the Slack app is missing a scope — reinstall it from the manifest in Settings → Slack":
        "all'app Slack manca uno scope: reinstallala dal manifest in Impostazioni → Slack",
    "no Slack user has that email": "nessun utente Slack ha questa email",
    "Slack rate-limited the app; it is retried":
        "Slack ha limitato le richieste dell'app; ci sarà un nuovo tentativo",
    "that team does not exist any more": "questo team non esiste più",

    # Status pages
    "3 to 40 lower-case letters, digits and dashes": "da 3 a 40 tra lettere minuscole, cifre e trattini",
    "Watch check": "Controllo Watch",
    "{what} not found": "elemento non trovato: {what}",
    "No source yet": "Ancora nessuna origine",
    "Not checked yet": "Non ancora verificato",
    "Shorthop has stopped checking": "Shorthop ha smesso di verificare",
    "source {value}: {why}": "origine {value}: {why}",
    "source {value}: choose a Watch check": "origine {value}: scegli un controllo Watch",
    "a page with that name already exists": "esiste già una pagina con questo nome",
    "take the public page down first": "prima rimuovi la pagina pubblica",
    "the public page is still being taken down; try again in a moment":
        "la rimozione della pagina pubblica è ancora in corso; riprova tra un momento",
    "ids must list every component of the page exactly once":
        "ids deve elencare ogni componente della pagina esattamente una volta",
    "that status page does not exist": "questa pagina di stato non esiste",
    "this component is named in updates on its page; it cannot move":
        "questo componente è citato in aggiornamenti della sua pagina: non può essere spostato",
    "public pages are hosted through the push relay — set Settings → Push relay first":
        "le pagine pubbliche sono ospitate tramite il relay push: prima configura Impostazioni → Relay "
        "push",
    "add a component first; an empty page tells nobody anything":
        "prima aggiungi un componente: una pagina vuota non dice niente a nessuno",
    "must not be blank": "non può essere vuoto",
    "not read from the push relay yet": "non ancora letto dal relay push",
    "the Watch check no longer exists": "il controllo Watch non esiste più",
    "the push relay could not be asked": "impossibile interrogare il relay push",
    "the check is paused": "il controllo è in pausa",
    "checking in": "i ping arrivano regolarmente",
    "not checking in": "i ping non arrivano più",
    "never pinged": "mai ricevuto un ping",
    "component_ids: not all of them are on this page": "component_ids: non tutti sono in questa pagina",
    "this page is not public, so nobody would see the update":
        "questa pagina non è pubblica, quindi nessuno vedrebbe l'aggiornamento",
    "that incident does not exist": "questo incidente non esiste",
    "choose which components are affected": "scegli quali componenti sono interessati",
    "an event needs at least one update; delete the event instead":
        "un evento richiede almeno un aggiornamento; elimina invece l'evento",

    # Providers of texts and calls: their form and their answers
    "could not reach {name} ({kind})": "impossibile raggiungere {name} ({kind})",
    "it refused the username, password or number": "ha rifiutato il nome utente, la password o il numero",
    "{why}. A key works only in the region it was made in: check Region":
        "{why}. Una chiave funziona solo nella regione in cui è stata creata: controlla Regione",
    "{name} answered HTTP {code}: {why}": "{name} ha risposto HTTP {code}: {why}",
    "{name} answered HTTP {code}": "{name} ha risposto HTTP {code}",
    "Your number with its country code, or a name of at most 11 letters and digits where the country "
    "allows it. Empty = no texts.":
        "Il tuo numero con il prefisso internazionale, o un nome di al massimo 11 lettere e cifre dove il "
        "paese lo permette. Vuoto = niente SMS.",
    "A number your provider lets you call from. Empty = no calls.":
        "Un numero da cui il tuo fornitore ti permette di chiamare. Vuoto = niente chiamate.",
    "Any other provider, or a service of your own: Shorthop sends the number and the text to your URL as "
    "JSON. Any 2xx answer means it was taken.":
        "Qualsiasi altro fornitore, o un tuo servizio: Shorthop invia il numero e il testo al tuo URL in "
        "JSON. Qualsiasi risposta 2xx significa che la richiesta è stata accettata.",
    "Empty = no texts.": "Vuoto = niente SMS.",
    "URL for texts": "URL per gli SMS",
    "Body for texts": "Corpo per gli SMS",
    "JSON with placeholders inside quotes: {{to}} {{to_digits}} (without +) {{from}} {{text}} {{title}} "
    "{{body}} {{url}} {{language}} (en, fr, it, es, de, pt). Empty = Shorthop's own JSON with all of them.":
        "JSON con segnaposto tra virgolette: {{to}} {{to_digits}} (senza +) {{from}} {{text}} {{title}} "
        "{{body}} {{url}} {{language}} (en, fr, it, es, de, pt). Vuoto = il JSON di Shorthop, che li "
        "contiene tutti.",
    "Empty = no calls.": "Vuoto = niente chiamate.",
    "URL for calls": "URL per le chiamate",
    "Body for calls": "Corpo per le chiamate",
    "The same placeholders; {{text}} is what to say.":
        "Gli stessi segnaposto; {{text}} è ciò che va detto.",
    "Headers": "Header",
    "One per line, e.g. your API key.": "Uno per riga, ad es. la tua chiave API.",
    "Texts come from": "Mittente degli SMS",
    "Calls come from": "Mittente delle chiamate",
    "Sent as {{from}}.": "Inviato come {{from}}.",
    "unknown placeholder {{{{{value}}}}}": "segnaposto sconosciuto {{{{{value}}}}}",
    "does not become valid JSON; placeholders belong inside quotes":
        "non produce un JSON valido; i segnaposto vanno tra virgolette",
    "one header per line, as Name: value": "un header per riga, nella forma Nome: valore",
    "{name} is set by Shorthop": "{name} viene impostato da Shorthop",
    "Texts, and calls that read the incident aloud. Worldwide.":
        "SMS, e chiamate che leggono l'incidente ad alta voce. In tutto il mondo.",
    "API key SID": "SID della chiave API",
    "SK…, or the account SID (AC…) with its auth token.":
        "SK…, o il SID dell'account (AC…) con il suo auth token.",
    "API key secret": "Segreto della chiave API",
    "AC… Needed with an API key.": "AC… Serve insieme a una chiave API.",
    "Account SID": "SID dell'account",
    "Where the API key or auth token was made: a key works only in its own region. us1 = United States, "
    "ie1 = Ireland, au1 = Australia (calls only).":
        "Dove è stata creata la chiave API o l'auth token: una chiave funziona solo nella propria "
        "regione. us1 = Stati Uniti, ie1 = Irlanda, au1 = Australia (solo chiamate).",
    "the Twilio account SID is missing (AC…)": "manca il SID dell'account Twilio (AC…)",
    "Texts, and calls that read the incident aloud. Worldwide. Calls need an application with Voice "
    "switched on (Vonage dashboard → Applications), its private key, and your number linked to it.":
        "SMS, e chiamate che leggono l'incidente ad alta voce. In tutto il mondo. Per le chiamate servono "
        "un'applicazione con Voice attivo (dashboard di Vonage → Applications), la sua chiave privata e "
        "il tuo numero collegato a essa.",
    "API key": "Chiave API",
    "API secret": "Segreto API",
    "Application ID": "ID dell'applicazione",
    "For calls.": "Per le chiamate.",
    "Application private key": "Chiave privata dell'applicazione",
    "For calls: the whole private.key file.": "Per le chiamate: l'intero file private.key.",
    "Vonage refused the text (status {why})": "Vonage ha rifiutato l'SMS (stato {why})",
    "Texts, and calls that read the incident aloud. Worldwide. Uses an access key of your Sinch project; "
    "texts also need a Conversation API app with the SMS channel.":
        "SMS, e chiamate che leggono l'incidente ad alta voce. In tutto il mondo. Usa una chiave di "
        "accesso del tuo progetto Sinch; per gli SMS serve anche un'app Conversation API con il canale "
        "SMS.",
    "Project ID": "ID del progetto",
    "Access key ID": "ID della chiave di accesso",
    "Access key secret": "Segreto della chiave di accesso",
    "Region": "Regione",
    "Where your Conversation app was made.": "Dove è stata creata la tua app Conversation.",
    "Conversation app ID": "ID dell'app Conversation",
    "For texts.": "Per gli SMS.",
    "Voice": "Voce",
    "Who reads the incident aloud in English. Empty = Emma. Other languages have a voice of their own.":
        "Chi legge l'incidente ad alta voce in inglese. Vuoto = Emma. Le altre lingue hanno una voce "
        "propria.",
    "Sinch gave no access token": "Sinch non ha fornito un token di accesso",
    "Texts, and calls that ring and play a sound. Swedish. It cannot read text aloud, so let a text say "
    "what happened.":
        "SMS, e chiamate che squillano e riproducono un suono. Fornitore svedese. Non può leggere un "
        "testo ad alta voce, quindi lascia che sia un SMS a dire cosa è successo.",
    "API username": "Nome utente API",
    "From your 46elks dashboard.": "Dalla tua dashboard di 46elks.",
    "API password": "Password API",
    "Sound to play": "Suono da riprodurre",
    "https address of an MP3, WAV or OGG file. Empty = tones.":
        "Indirizzo https di un file MP3, WAV o OGG. Vuoto = toni.",
    "46elks could not send the text": "46elks non è riuscito a inviare l'SMS",
    "46elks could not make the call": "46elks non è riuscito a effettuare la chiamata",
    "unexpected error ({kind})": "errore imprevisto ({kind})",
    "calling##by phone": "chiamate",
    "texting": "SMS",
    "{what} is not set up for {name}": "{what}: non è configurato nulla per {name}",
    "{what} is not set up (Channels → Texts and calls)":
        "{what}: non è configurato nulla (Canali → SMS e chiamate)",
    "there is no phone number with a country code (My account → Profile)":
        "manca un numero di telefono con il prefisso internazionale (Il mio account → Profilo)",
    "it has too few digits for its country": "ha troppo poche cifre per il suo paese",
    "it has too many digits for its country": "ha troppe cifre per il suo paese",
    "it has the wrong number of digits for its country": "ha un numero di cifre sbagliato per il suo paese",
    "its country code does not exist": "il suo prefisso internazionale non esiste",

    # AI triage
    "a built-in profile needs a model provider (anthropic or openai_compatible)":
        "un profilo integrato richiede un fornitore del modello (anthropic o openai_compatible)",
    "an OpenAI-compatible profile needs a base URL and a model name":
        "un profilo compatibile con OpenAI richiede un URL di base e il nome di un modello",
    "the model URL": "l'URL del modello",
    "an Anthropic profile needs an API key": "un profilo Anthropic richiede una chiave API",
    "unknown level {min_level}": "livello sconosciuto: {min_level}",
    "{key}: not one of Shorthop's read tools": "{key}: non è uno degli strumenti di lettura di Shorthop",
    "{key}: no such MCP server": "{key}: questo server MCP non esiste",
    "{name} does not offer a tool named {name2} — refresh its tool list":
        "{name} non offre uno strumento chiamato {name2}: aggiorna il suo elenco di strumenti",
    "a webhook triage profile needs a webhook channel to send to":
        "un profilo di triage webhook richiede un canale webhook a cui inviare",
    "channel {name} is a {kind} channel — triage needs a webhook channel":
        "il canale {name} è di tipo {kind}: il triage richiede un canale webhook",
    "the maximum window must be at least the collection window":
        "l'attesa massima non può essere più breve dell'attesa iniziale",
    "merge labels: not label names: {names}":
        "etichette che uniscono gli incidenti: questi non sono nomi di etichette: {names}",
    "at most {max} merge labels": "al massimo {max} etichette che uniscono gli incidenti",
    "a triage profile with that name already exists": "esiste già un profilo di triage con questo nome",
    "{why}, after the first note (an update)": "{why}, dopo la prima nota (un aggiornamento)",
    "triage profile not found": "profilo di triage non trovato",
    "the triage profile was deleted before this job ran":
        "il profilo di triage è stato eliminato prima di questa esecuzione",
    "unsupported triage mode {mode}": "modalità di triage non supportata: {mode}",
    "triage profile {name} has no channel": "il profilo di triage {name} non ha un canale",
    "channel {name} is switched off": "il canale {name} è disattivato",
    "opened first; #{n} is more urgent, so it carries the triage":
        "aperto per primo; #{n} è più urgente, quindi il triage è lì",
    "policy or channel not found": "policy o canale non trovato",
    "channel {name} is not a webhook channel": "il canale {name} non è un canale webhook",
    "channel {name} is not in the first step of {name2}":
        "il canale {name} non è nel primo passaggio di {name2}",
    "step 1 of {name} pages only {name2} — add a person to it first, or nobody would be paged when it "
    "fires":
        "il passaggio 1 di {name} avvisa solo {name2}: prima aggiungi una persona, altrimenti nessuno "
        "verrebbe avvisato quando scatta",
    "the MCP server URL must be http(s)": "l'URL del server MCP deve essere http(s)",
    "the MCP server URL": "l'URL del server MCP",
    "a header credential needs a valid header name":
        "una credenziale di tipo header richiede un nome di header valido",
    "built-in triage is switched off (AI triage page)":
        "il triage integrato è disattivato (pagina Triage IA)",
    "{value} is below the profile's minimum {min_level}":
        "{value} è sotto il minimo del profilo, {min_level}",
    "the profile's budget of {max_jobs_per_hour} runs an hour is used up":
        "il budget del profilo è esaurito (esecuzioni all'ora: {max_jobs_per_hour})",
    "MCP server not found": "server MCP non trovato",
    "the model declined ({why})": "il modello ha rifiutato di rispondere ({why})",
    "an MCP server with that name already exists": "esiste già un server MCP con questo nome",
    "used by triage profile(s): {names} — take its tools off them first":
        "in uso nei profili di triage: {names}. Prima togli i suoi strumenti da lì",
    "incident not found": "incidente non trovato",
    "its route has no triage profile — pick one": "la sua route non ha un profilo di triage: scegline uno",
    "triage profile {name} is switched off": "il profilo di triage {name} è disattivato",
    "a triage of this incident is already queued": "un triage di questo incidente è già in coda",
    "same alert": "stesso alert",
    "usually fires together ({percent}%)": "di solito scatta insieme ({percent}%)",
    "{why} as #{n}": "{why}, come #{n}",
    "{why} with #{n}": "{why} a #{n}",

    # Watch
    "integration not found": "integrazione non trovata",
    "only a Prometheus integration has a Watchdog to forward":
        "solo un'integrazione Prometheus ha un Watchdog da inoltrare",
    "the push relay returned a ping URL this server does not accept":
        "il relay push ha restituito un URL di ping che questo server non accetta",
    "{name} already forwards its Watchdog to a Watch check":
        "{name} inoltra già il suo Watchdog a un controllo Watch",
    "interval_s: how often the check is pinged, in seconds":
        "interval_s: ogni quanto il controllo riceve un ping, in secondi",
    "that check already receives {name}'s Watchdog": "questo controllo riceve già il Watchdog di {name}",
    "Shorthop Watch runs on the push relay — set Settings → Push relay first":
        "Shorthop Watch funziona sul relay push: prima configura Impostazioni → Relay push",
    "could not reach the push relay ({kind})": "impossibile raggiungere il relay push ({kind})",
    "the push relay rejected this install's key — check Settings → Push relay":
        "il relay push ha rifiutato la chiave di questa installazione: controlla Impostazioni → Relay push",
    "the push relay answered HTTP {code}": "il relay push ha risposto HTTP {code}",

    # The checks of every form
    "Field may not be null.": "Il campo non può essere null.",
    "Invalid input type.": "Tipo di dato non valido.",
    "Invalid input.": "Dati non validi.",
    "Invalid value.": "Valore non valido.",
    "Length must be between {min} and {max}.": "La lunghezza deve essere tra {min} e {max}.",
    "Length must be {equal}.": "La lunghezza deve essere {equal}.",
    "Longer than maximum length {max}.": "Supera la lunghezza massima di {max}.",
    "Missing data for required field.": "Manca un campo obbligatorio.",
    "Must be greater than or equal to {min} and less than or equal to {max}.":
        "Deve essere maggiore o uguale a {min} e minore o uguale a {max}.",
    "Must be greater than or equal to {min}.": "Deve essere maggiore o uguale a {min}.",
    "Must be less than or equal to {max}.": "Deve essere minore o uguale a {max}.",
    "Must be one of: {choices}.": "Deve essere uno di questi: {choices}.",
    "Not a valid URL.": "Non è un URL valido.",
    "Not a valid boolean.": "Non è un valore booleano valido.",
    "Not a valid date.": "Non è una data valida.",
    "Not a valid datetime.": "Non è una data e ora valida.",
    "Not a valid email address.": "Non è un indirizzo email valido.",
    "Not a valid integer.": "Non è un numero intero valido.",
    "Not a valid list.": "Non è un elenco valido.",
    "Not a valid mapping type.": "Non è un oggetto valido.",
    "Not a valid number.": "Non è un numero valido.",
    "Not a valid string.": "Non è una stringa valida.",
    "Shorter than minimum length {min}.": "Non raggiunge la lunghezza minima di {min}.",
    "String does not match expected pattern.": "La stringa non corrisponde al formato previsto.",
    "Unknown field.": "Campo sconosciuto.",

    # Things that can be missing
    "channel##thing": "canale",
    "component##thing": "componente",
    "escalation policy##thing": "policy di escalation",
    "event##thing": "evento",
    "inhibition##thing": "inibizione",
    "integration##thing": "integrazione",
    "label rule##thing": "regola delle etichette",
    "route##thing": "route",
    "schedule##thing": "calendario dei turni",
    "status page##thing": "pagina di stato",
    "team##thing": "team",
    "token##thing": "token",
    "triage profile##thing": "profilo di triage",
    "update##thing": "aggiornamento",
    "user##thing": "utente",
}
