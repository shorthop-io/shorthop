"""German. "Sie", and the words of the glossary in CLAUDE.md, M8: page = alarmieren / die Alarmierung,
an alert = "der Alert" (never "Alarm"), acknowledge = bestätigen, resolve = lösen, silence = stummschalten,
on call = Rufbereitschaft, schedule = Dienstplan, level = Stufe, responder = Responder."""

WORDS = {
    # The sign-in page
    "sign in": "Anmeldung",
    "Alerts and on-call.": "Alerts und Rufbereitschaft.",
    "Sign in with a password (break-glass)": "Mit Passwort anmelden (Notfallzugang)",
    "Email": "E-Mail",
    "Password": "Passwort",
    "Sign in": "Anmelden",
    "Sign in with {name}": "Mit {name} anmelden",
    "Too many failed sign-ins — wait 15 minutes and try again.":
        "Zu viele fehlgeschlagene Anmeldungen. Warten Sie 15 Minuten und versuchen Sie es dann erneut.",
    "Wrong email or password.": "E-Mail oder Passwort ist falsch.",
    "{email} has no Shorthop account. Ask an admin to invite you.":
        "{email} hat kein Shorthop-Konto. Bitten Sie einen Admin um eine Einladung.",

    # Push, texts and calls
    "Firing: {what}": "Ausgelöst: {what}",
    "Still firing: {what}": "Weiter aktiv: {what}",
    "Resolved: {what}": "Gelöst: {what}",
    "Test: {what}": "Test: {what}",
    "Resolved.": "Gelöst.",
    "Resolved by {who}.": "Gelöst von {who}.",
    "All alerts resolved.": "Alle Alerts sind gelöst.",
    "{n} open alerts.": ("{n} offener Alert.", "{n} offene Alerts."),
    "This is Shorthop. {title}. {body}": "Hier ist Shorthop. {title}. {body}",
    "and##spoken": "und",
    "Shorthop: an incident needs your attention": "Shorthop: Ein Incident braucht Ihre Aufmerksamkeit",

    # The history of an alert, and a moved incident
    "First time this alert has fired.": "Dieser Alert wurde zum ersten Mal ausgelöst.",
    "Seen {n} times before.": ("Schon {n} Mal aufgetreten.", "Schon {n} Mal aufgetreten."),
    "Last fixed by {who}: {what}": "Letzte Lösung von {who}: {what}",
    "Last fixed: {what}": "Letzte Lösung: {what}",
    "Moved to this team by {who} from {rest}.": "An dieses Team übergeben von {who}, bisher {rest}.",
    "Moved to this team.": "An dieses Team übergeben.",
    "Moved to this team by {who}.": "An dieses Team übergeben von {who}.",
    "fixed": "behoben",
    "restarted": "neu gestartet",
    "scaled": "skaliert",
    "config change": "Konfiguration geändert",
    "rollback": "Rollback",
    "upstream": "externe Ursache",
    "false positive": "Fehlalarm",
    "no action": "keine Maßnahme",
    "other": "andere",

    # Email about an incident
    "FIRING": "AUSGELÖST",
    "STILL FIRING": "WEITER AKTIV",
    "RESOLVED": "GELÖST",
    "TEST": "TEST",
    "Incident #{n}: {title}": "Incident #{n}: {title}",
    "Status: {status}": "Status: {status}",
    "triggered##incident": "ausgelöst",
    "acknowledged##incident": "bestätigt",
    "resolved##incident": "gelöst",
    "firing##alert": "aktiv",
    "acknowledged##alert": "bestätigt",
    "resolved##alert": "gelöst",
    "Acknowledged by {who}": "Bestätigt von {who}",
    "Open in Shorthop: {url}": "In Shorthop öffnen: {url}",
    "Alerts ({open} open of {total}):": "Alerts ({open} von {total} offen):",
    "runbook: {url}": "Runbook: {url}",
    "…and {n} more": "…und {n} weitere",

    # Other email
    "[ON CALL] You are now on call for {schedule}":
        "[RUFBEREITSCHAFT] Sie haben jetzt Rufbereitschaft: {schedule}",
    "You are on call for {schedule}.": "Sie haben Rufbereitschaft: {schedule}.",
    "You are on call for {schedule} until {when} ({zone}).":
        "Sie haben Rufbereitschaft: {schedule}, bis {when} ({zone}).",
    "Schedule: {url}": "Dienstplan: {url}",
    "[TEST] Shorthop email settings": "[TEST] E-Mail-Einstellungen von Shorthop",
    "This is a test from Shorthop, sent by {who}.\nIf you can read it, Shorthop can send email.":
        "Das ist ein Test von Shorthop, gesendet von {who}.\nWenn Sie das lesen können, kann Shorthop "
        "E-Mails senden.",
    "[TEST] Shorthop channel {name}": "[TEST] Shorthop-Kanal {name}",
    "A test from Shorthop for channel '{name}'.\nSent by {who}.":
        "Ein Test von Shorthop für den Kanal „{name}“.\nGesendet von {who}.",
    "{name}'s phone \"{phone}\"": "Das Telefon „{phone}“ von {name}",
    "A phone, \"{phone}\",": "Das Telefon „{phone}“",
    "[Shorthop] {phone} will stop receiving pages on {date}":
        "[Shorthop] {phone} erhält ab {date} keine Alarmierungen mehr",
    "[Shorthop] {phone} will stop receiving pages soon":
        "[Shorthop] {phone} erhält bald keine Alarmierungen mehr",
    "{whose} has not been used with Shorthop for a month.":
        "{whose} wurde seit einem Monat nicht mehr mit Shorthop verwendet.",
    "Unless the Shorthop app is opened on it, it is signed out of the push relay on {date} and stops "
    "receiving pages. Opening the app once is enough.":
        "Wenn die Shorthop-App darauf nicht geöffnet wird, wird es am {date} vom Push-Relay abgemeldet "
        "und erhält keine Alarmierungen mehr. Es genügt, die App einmal zu öffnen.",
    "Unless the Shorthop app is opened on it, it is soon signed out of the push relay and stops "
    "receiving pages. Opening the app once is enough.":
        "Wenn die Shorthop-App darauf nicht geöffnet wird, wird es bald vom Push-Relay abgemeldet und "
        "erhält keine Alarmierungen mehr. Es genügt, die App einmal zu öffnen.",
    "If the phone is no longer used, unpair it in Shorthop (My account → Phones) to free its seat now.":
        "Falls das Telefon nicht mehr verwendet wird, entkoppeln Sie es in Shorthop (Mein Konto → "
        "Telefone), um seinen Platz sofort freizugeben.",
    "[Shorthop] {phone} was signed out and no longer receives pages":
        "[Shorthop] {phone} wurde abgemeldet und erhält keine Alarmierungen mehr",
    "{whose} no longer has the Shorthop app (or its notifications were reset), so it was signed out of "
    "the push relay.":
        "{whose} hat die Shorthop-App nicht mehr (oder die Mitteilungen wurden zurückgesetzt) und wurde "
        "deshalb vom Push-Relay abgemeldet.",
    "{whose} was signed out on the push relay's account page.":
        "{whose} wurde auf der Kontoseite des Push-Relays abgemeldet.",
    "{whose} went unused for two months and was signed out of the push relay.":
        "{whose} wurde zwei Monate lang nicht verwendet und deshalb vom Push-Relay abgemeldet.",
    "It receives no pages until the Shorthop app is opened on it again.":
        "Es erhält keine Alarmierungen, bis die Shorthop-App darauf wieder geöffnet wird.",

    # Test messages
    "Test from Shorthop": "Test von Shorthop",
    "Test from Shorthop channel {name}": "Test vom Shorthop-Kanal {name}",
    "This is a test for {name}.": "Das ist ein Test für {name}.",
    "If you can read this, Shorthop can text you.":
        "Wenn Sie das lesen können, kann Shorthop Ihnen SMS senden.",
    "If you can hear this, Shorthop can call you.": "Wenn Sie das hören können, kann Shorthop Sie anrufen.",
    ":wave: A test from Shorthop — this is where its incidents will appear.":
        ":wave: Ein Test von Shorthop: Hier erscheinen künftig die Incidents.",
    "Sent by {who}": "Gesendet von {who}",
    ":wave: A test from Shorthop channel *{name}*, sent by {who}. Incidents routed here will appear "
    "like this, with buttons to act on them.":
        ":wave: Ein Test vom Shorthop-Kanal *{name}*, gesendet von {who}. Incidents, die hierher "
        "geleitet werden, sehen so aus und haben Schaltflächen zum Reagieren.",

    # The Slack message
    "Triggered": "Ausgelöst",
    "Acknowledged": "Bestätigt",
    "Resolved": "Gelöst",
    "Resolved by {who}": "Gelöst von {who}",
    "{level} (set by hand)": "{level} (von Hand gesetzt)",
    "team {name}": "Team {name}",
    "no team": "kein Team",
    "{open} of {total} alert(s) open": "{open} von {total} Alert(s) offen",
    "opened {when}": "eröffnet {when}",
    "next escalation {when}": "nächste Eskalation {when}",
    "Silenced until {when} by {who} — nothing is sent and escalation is on hold":
        "Stumm bis {when}, von {who}. Es wird nichts gesendet, die Eskalation ist angehalten",
    "Silenced until {when} by {who} — if it flaps back, nobody is paged":
        "Stumm bis {when}, von {who}. Bei einem Rückfall wird niemand alarmiert",
    "Moved by {who} from {rest}": "Übergeben von {who}, bisher {rest}",
    "Moved by {who}": "Übergeben von {who}",
    "(resolved)##alert": "(gelöst)",
    "runbook": "Runbook",
    "Runbook — {title}": "Runbook: {title}",
    "What fixed it?": "Was hat geholfen?",
    "What fixed it?##title": "Was hat geholfen?",
    "Add note": "Notiz hinzufügen",
    "Add note…": "Notiz hinzufügen…",
    "End silence": "Stummschaltung beenden",
    "Silence…": "Stummschalten…",
    "Open in Shorthop": "In Shorthop öffnen",
    "Acknowledge": "Bestätigen",
    "Resolve…": "Lösen…",
    "Level": "Stufe",
    "Move team…": "Team wechseln…",
    "Escalate now": "Jetzt eskalieren",
    "Add responder…": "Responder hinzufügen…",
    ":bell: You are paged about this incident": ":bell: Sie werden zu diesem Incident alarmiert",
    ":rotating_light: Still not acknowledged — you are paged again":
        ":rotating_light: Noch immer nicht bestätigt, Sie werden erneut alarmiert",

    # Slack threads: what happened
    "{line}: {note}": "{line}: {note}",
    ":white_check_mark: Acknowledged by {who}": ":white_check_mark: Bestätigt von {who}",
    ":arrow_right: Moved by {who}: {change}; {outcome}":
        ":arrow_right: Übergeben von {who}: {change}; {outcome}",
    "paging the new team now": "das neue Team wird jetzt alarmiert",
    "still acknowledged, nobody paged": "weiterhin bestätigt, niemand alarmiert",
    "{line}; {n} queued pages to the old team cancelled":
        ("{line}; {n} ausstehende Alarmierung an das bisherige Team verworfen",
         "{line}; {n} ausstehende Alarmierungen an das bisherige Team verworfen"),
    ":wrench: What fixed it ({who}): {what}": ":wrench: Was geholfen hat ({who}): {what}",
    ":label: Level set by {who}: {old} → {new}": ":label: Stufe gesetzt von {who}: {old} → {new}",
    "no level": "keine Stufe",
    "no severity": "kein Schweregrad",
    ":sos: {who} added responder {added}": ":sos: {who} hat als Responder hinzugefügt: {added}",
    "on call for {schedule}": "Rufbereitschaft {schedule}",
    ":robot_face: Suggestion from {who} (unverified): {text}":
        ":robot_face: Vorschlag von {who} (ungeprüft): {text}",
    ":zzz: Silenced for {span} by {who}": ":zzz: Für {span} stummgeschaltet von {who}",
    ":zzz: Alert {alert} silenced for {span} by {who}":
        ":zzz: Alert {alert} für {span} stummgeschaltet von {who}",
    ":bell: Silence ended by {who}": ":bell: Stummschaltung beendet von {who}",
    ":bell: Silence on alert {alert} ended by {who}":
        ":bell: Stummschaltung für Alert {alert} beendet von {who}",
    "{n} days": ("{n} Tag", "{n} Tage"),
    ":large_green_circle: Resolved by {who}": ":large_green_circle: Gelöst von {who}",
    ":large_green_circle: Resolved — every alert cleared":
        ":large_green_circle: Gelöst: Kein Alert ist mehr aktiv",
    ":rotating_light: Escalated — step {n}: {who}": ":rotating_light: Eskaliert, Schritt {n}: {who}",
    "nobody reachable": "niemand erreichbar",
    ":warning: Could not reach {who} by phone — {did}":
        ":warning: {who} auf dem Telefon nicht erreicht: {did}",
    "sending their delayed pages now": "verzögerte Alarmierungen gehen jetzt sofort raus",
    "they were told another way": "bereits auf anderem Weg benachrichtigt",
    "and email failed too": "auch die E-Mail ist fehlgeschlagen",
    "emailing them instead": "stattdessen geht eine E-Mail raus",
    "texting them instead": "stattdessen geht eine SMS raus",
    "{did}, and texting them": "{did}, dazu eine SMS",
    ":sparkles: Part of a burst of {n} incidents — triage is on #{number}":
        ":sparkles: Teil einer Welle von {n} Incidents, Triage bei #{number}",
    ":sparkles: Part of a burst of {n} incidents — triage is on #{number} (owned by {team})":
        ":sparkles: Teil einer Welle von {n} Incidents, Triage bei #{number} (Team {team})",

    # Slack forms (a form's title and its button hold 24 characters)
    "Cancel": "Abbrechen",
    "Save": "Speichern",
    "Choose…": "Auswählen…",
    "Resolve incident": "Incident lösen",
    "Resolve": "Lösen",
    "What kind of fix": "Art der Lösung",
    "What fixed it": "Was geholfen hat",
    "The next person paged for this alert sees it. Worth two sentences.":
        "Das sieht die nächste Person, die für diesen Alert alarmiert wird. Zwei Sätze lohnen sich.",
    "Move to another team": "Team wechseln",
    "Move": "Übergeben",
    "Team": "Team",
    "Choose a team": "Team auswählen",
    "Escalation policy": "Eskalationsrichtlinie",
    "The team's own": "Die des Teams",
    "Empty = the team's default policy, or its only one.":
        "Leer = die Standardrichtlinie des Teams oder seine einzige.",
    "Why": "Grund",
    "Paging": "Alarmierung",
    "Page the new team now (even if acknowledged)": "Neues Team sofort alarmieren (auch wenn bestätigt)",
    "Add a responder": "Responder hinzufügen",
    "Page them": "Alarmieren",
    "A person": "Eine Person",
    "Choose someone": "Person auswählen",
    "…or whoever is on call": "…oder wer in Rufbereitschaft ist",
    "Choose a schedule": "Dienstplan auswählen",
    "Why (in the page)": "Grund (steht in der Alarmierung)",
    "Silence incident": "Incident stummschalten",
    "Silence": "Stummschalten",
    "For": "Dauer",
    "How long": "Wie lange",
    "{n} minutes": ("{n} Minute", "{n} Minuten"),
    "{n} hours": ("{n} Stunde", "{n} Stunden"),
    "{n} weeks": ("{n} Woche", "{n} Wochen"),
    "The next person needs to know why this is quiet.":
        "Die nächste Person muss wissen, warum hier Ruhe ist.",
    "Silences alerts matching `{labels}` — nothing is sent while it lasts, escalation holds and resumes "
    "when the silence ends.":
        "Schaltet Alerts mit `{labels}` stumm: Solange wird nichts gesendet, die Eskalation ist "
        "angehalten und läuft danach weiter.",
    "(nothing to silence on)": "(nichts zum Stummschalten)",
    "Add a note": "Notiz hinzufügen",
    "Add": "Hinzufügen",
    "Note": "Notiz",
    "Goes on the incident's timeline in Shorthop and into this thread.":
        "Kommt in die Zeitachse des Incidents in Shorthop und in diesen Thread.",
    "Choose one person or one schedule": "Wählen Sie eine Person oder einen Dienstplan",

    # The slash command
    "*{cmd}* — Shorthop in Slack": "*{cmd}*: Shorthop in Slack",
    "• `{cmd} oncall [schedule]` — who is on call now":
        "• `{cmd} oncall [Dienstplan]`: wer gerade Rufbereitschaft hat",
    "• `{cmd} ping techops [P2] what you need` — open an incident for a team and page them now":
        "• `{cmd} ping techops [P2] Ihr Anliegen`: Incident für ein Team eröffnen und es sofort "
        "alarmieren",
    "• `{cmd} incidents` — open incidents": "• `{cmd} incidents`: offene Incidents",
    "• `{cmd} show 42` — post incident #42 here, with its buttons":
        "• `{cmd} show 42`: Incident #42 mit seinen Schaltflächen hier posten",
    "• `{cmd} ack 42` · `resolve 42 [what fixed it]` · `level 42 P1` · `escalate 42` · `silence 42 2h` "
    "(up to {days}d) · `unsilence 42` · `note 42 text`":
        "• `{cmd} ack 42` · `resolve 42 [was geholfen hat]` · `level 42 P1` · `escalate 42` · `silence "
        "42 2h` (bis zu {days}d) · `unsilence 42` · `note 42 Text`",
    "No schedule matches.": "Kein passender Dienstplan.",
    "No schedules yet.": "Noch keine Dienstpläne.",
    "nobody": "niemand",
    "• *{schedule}*: {who}": "• *{schedule}*: {who}",
    "• *{schedule}*: {who} until {when}": "• *{schedule}*: {who} bis {when}",
    ":large_green_circle: No open incidents.": ":large_green_circle: Keine offenen Incidents.",
    "acked by {who}": "bestätigt von {who}",
    "(no teams yet)": "(noch keine Teams)",
    "Which team? `{cmd} ping <team> [level] what you need` — teams: {teams}":
        "Welches Team? `{cmd} ping <Team> [Stufe] Ihr Anliegen`. Teams: {teams}",
    "No team `{name}` — teams: {teams}": "Kein Team `{name}`. Teams: {teams}",
    "Say what you need: `{cmd} ping {team} the database is down`":
        "Sagen Sie, worum es geht: `{cmd} ping {team} die Datenbank ist ausgefallen`",
    "You already asked: incident {link} is {status}. Nobody was paged again — send a new `{cmd} ping` "
    "if you need them again.":
        "Das haben Sie schon angefordert: Incident {link} ist {status}. Es wurde niemand erneut "
        "alarmiert. Senden Sie einen neuen `{cmd} ping`, wenn Sie das Team noch einmal brauchen.",
    ":sos: Paging *{team}* now ({level}) — incident {link}.":
        ":sos: Team *{team}* wird jetzt alarmiert ({level}): Incident {link}.",
    "(Could not post it in this channel — invite the app here to follow it in the channel.)":
        "(Konnte hier nicht gepostet werden. Laden Sie die App in diesen Kanal ein, um den Incident "
        "hier zu verfolgen.)",
    "*Nobody is paged yet.* Which of {team}'s policies should page them?":
        "*Noch ist niemand alarmiert.* Nach welcher Richtlinie von {team} soll alarmiert werden?",
    "Make one of them the team's default (Shorthop → Escalation) and this is not asked again.":
        "Machen Sie eine davon zum Standard des Teams (Shorthop → Eskalation), dann entfällt diese "
        "Frage.",
    "#{n} is already in this channel — it was redrawn.":
        "#{n} ist schon in diesem Kanal und wurde aktualisiert.",
    "Posted.": "Gepostet.",
    "Which level? {levels}": "Welche Stufe? {levels}",
    "For how long? e.g. `{verb} 42 30m`, `{verb} 42 2h` or `{verb} 42 3d`":
        "Wie lange? Z. B. `{verb} 42 30m`, `{verb} 42 2h` oder `{verb} 42 3d`",
    "#{n} acknowledged.": "#{n} bestätigt.",
    "#{n} resolved.": "#{n} gelöst.",
    "#{n} set to {level}.": "#{n} auf {level} gesetzt.",
    "#{n} escalated — the next step runs now.": "#{n} eskaliert: Der nächste Schritt läuft jetzt.",
    "#{n} silenced for {span}.": "#{n} für {span} stummgeschaltet.",
    "#{n} no longer silenced — escalation picks up where it was.":
        "#{n} nicht mehr stumm: Die Eskalation läuft an derselben Stelle weiter.",
    "#{n} noted.": "#{n}: Notiz hinzugefügt.",

    # Errors: people, teams, integrations, silences
    "phone: your rules text or call you, which needs the number with its country code (e.g. +46 70 123 45 "
    "67). Remove those rules first to clear it.":
        "Telefon: Ihre Regeln schicken Ihnen SMS oder rufen Sie an, dafür ist die Nummer mit Ländervorwahl "
        "nötig (z. B. +46 70 123 45 67). Entfernen Sie zuerst diese Regeln, wenn Sie die Nummer löschen "
        "möchten.",
    "a text or call needs your phone number with its country code (My account → Profile, e.g. +46 70 123 "
    "45 67)":
        "für SMS oder Anrufe ist Ihre Telefonnummer mit Ländervorwahl nötig (Mein Konto → Profil, z. B. "
        "+46 70 123 45 67)",
    "a user with that email already exists": "es gibt bereits eine Person mit dieser E-Mail-Adresse",
    "you cannot disable or demote yourself": "Sie können sich nicht selbst deaktivieren oder herabstufen",
    "a team with that slug already exists": "es gibt bereits ein Team mit diesem Slug",
    "only an owner of this team (or config:write) may change it":
        "nur die Leitung dieses Teams (oder config:write) darf es ändern",
    "not a member of this team": "kein Mitglied dieses Teams",
    "your role does not include: {names}": "nicht in Ihrer Rolle enthalten: {names}",
    "token not found": "Token nicht gefunden",
    "the built-in integration cannot be changed":
        "die Integration vom Typ „Integriert“ kann nicht geändert werden",
    "an integration with that name already exists": "es gibt bereits eine Integration mit diesem Namen",
    "the built-in integration cannot be deleted":
        "die Integration vom Typ „Integriert“ kann nicht gelöscht werden",
    "only a messages integration has allowed channels":
        "nur eine Integration für Nachrichten hat erlaubte Kanäle",
    "a messages integration needs at least one allowed channel":
        "eine Integration für Nachrichten braucht mindestens einen erlaubten Kanal",
    "channel {cid} not found": "Kanal {cid} nicht gefunden",
    "channel {name} is a {kind} channel; messages go to email, Slack or webhook channels":
        "Kanal {name} ist vom Typ {kind}; Nachrichten gehen an E-Mail-, Slack- oder Webhook-Kanäle",
    "only a prometheus integration can be compared with a Prometheus":
        "nur eine Prometheus-Integration kann mit einem Prometheus abgeglichen werden",
    "set a Prometheus URL on this integration first":
        "legen Sie zuerst eine Prometheus-URL für diese Integration fest",
    "the built-in integration has no token to rotate":
        "die Integration vom Typ „Integriert“ hat kein Token, das erneuert werden kann",
    "timezone: '{tz}' is not a time zone (e.g. Europe/Stockholm)":
        "Zeitzone: „{tz}“ ist keine Zeitzone (z. B. Europe/Stockholm)",
    "phone: digits, spaces and an optional leading + (e.g. +46 70 123 45 67)":
        "Telefon: Ziffern, Leerzeichen und optional ein + am Anfang (z. B. +46 70 123 45 67)",
    "phone: check the number, {why}": "Telefon: prüfen Sie die Nummer, {why}",
    "alert not found": "Alert nicht gefunden",
    "this alert is already resolved": "dieser Alert ist bereits gelöst",
    "unknown category; use one of: {names}": "unbekannte Kategorie; möglich sind: {names}",
    "note is empty": "die Notiz ist leer",
    "kind must be one of {names}": "kind muss einer dieser Werte sein: {names}",
    "ends_at is in the past": "ends_at liegt in der Vergangenheit",
    "a silence may last at most {cap}": "eine Stummschaltung darf höchstens {cap} dauern",
    "this alert has no labels to silence on — make a silence on the Silences page":
        "dieser Alert hat keine Labels, nach denen er stummgeschaltet werden kann; erstellen Sie eine "
        "Stummschaltung auf der Seite Stummschaltungen",
    "silence for 1 minute to {max} days": "Stummschalten ist für 1 Minute bis {max} Tage möglich",
    "this is not silenced": "das ist nicht stummgeschaltet",
    "silence not found": "Stummschaltung nicht gefunden",
    "label filter '{item}' must be key=value": "Label-Filter „{item}“ muss die Form key=value haben",
    "requires the '{scope}' scope": "erfordert die Berechtigung „{scope}“",
    "unknown scope(s): {names}. Valid: {valid}": "unbekannte Berechtigung(en): {names}. Gültig: {valid}",
    "calendar link not found": "Kalenderlink nicht gefunden",
    "schedule not found": "Dienstplan nicht gefunden",
    "at most {max} calendar links — revoke one you no longer use":
        "höchstens {max} Kalenderlinks; widerrufen Sie einen, den Sie nicht mehr brauchen",
    "schedule_id: that schedule does not exist": "schedule_id: diesen Dienstplan gibt es nicht",

    # Errors: contact rules
    "at least one rule — otherwise nobody can reach you":
        "mindestens eine Regel, sonst kann Sie niemand erreichen",
    "at most {max} rules": "höchstens {max} Regeln",
    "rule #{n} must be an object": "Regel #{n} muss ein Objekt sein",
    "rule #{n}: method must be one of {names}": "Regel #{n}: method muss einer dieser Werte sein: {names}",
    "rule #{n}: delay_minutes must be a number": "Regel #{n}: delay_minutes muss eine Zahl sein",
    "rule #{n}: delay must be 0–{max} minutes": "Regel #{n}: die Verzögerung muss 0–{max} Minuten betragen",
    "rule #{n}: severities must be a list of names, or omitted for all":
        "Regel #{n}: severities muss eine Liste von Namen sein oder für alle weggelassen werden",

    # Why something could not be sent
    "email is not configured (Settings → Email: server and From address)":
        "E-Mail ist nicht eingerichtet (Einstellungen → E-Mail: Server und Absenderadresse)",
    "SMTP: {kind}: {value}": "SMTP: {kind}: {value}",
    "the webhook URL": "die Webhook-URL",
    "{what} is not an http(s) URL": "{what} ist keine http(s)-URL",
    "{host} does not resolve": "{host} lässt sich nicht auflösen",
    "{host} points at a private or internal address — add it to WEBHOOK_PRIVATE_HOSTS (Settings) if that "
    "is intended":
        "{host} zeigt auf eine private oder interne Adresse; fügen Sie den Host zu WEBHOOK_PRIVATE_HOSTS "
        "hinzu (Einstellungen), wenn das beabsichtigt ist",
    "unknown placeholder {{{{{key}}}}} — for an alert label use {{{{labels.{key}}}}}":
        "unbekannter Platzhalter {{{{{key}}}}}; für ein Alert-Label verwenden Sie {{{{labels.{key}}}}}",
    "the body template does not render to valid JSON ({why})":
        "die Body-Vorlage ergibt kein gültiges JSON ({why})",
    "unsupported method {method}": "nicht unterstützte Methode {method}",
    "could not reach the webhook ({kind})": "Webhook nicht erreichbar ({kind})",
    "webhook answered HTTP {code}: {detail}": "der Webhook antwortete mit HTTP {code}: {detail}",
    "webhook answered HTTP {code}": "der Webhook antwortete mit HTTP {code}",
    "that phone is unpaired or has no push token": "dieses Telefon ist entkoppelt oder hat kein Push-Token",
    "could not reach Expo push ({kind})": "Expo Push nicht erreichbar ({kind})",
    "Expo push answered HTTP {code}": "Expo Push antwortete mit HTTP {code}",
    "Expo push: {err}": "Expo Push: {err}",
    "signed out of the push relay": "vom Push-Relay abgemeldet",
    "this phone was refused": "dieses Telefon wurde abgelehnt",
    "push relay: {value}": "Push-Relay: {value}",
    "this phone is not registered": "dieses Telefon ist nicht registriert",
    "push relay: {why}": "Push-Relay: {why}",
    "Expo push: DeviceNotRegistered": "Expo Push: DeviceNotRegistered",
    "no reason given": "kein Grund angegeben",
    "push relay: the phone was signed out ({value}); it is signed in again on the next attempt":
        "Push-Relay: das Telefon wurde abgemeldet ({value}); beim nächsten Versuch wird es wieder "
        "angemeldet",
    "that person no longer has an account here": "diese Person hat hier kein Konto mehr",
    "{hour} texts went there in the last hour already":
        "dorthin gingen in der letzten Stunde bereits {hour} SMS",
    "unknown kind {kind}": "unbekannter Typ {kind}",
    "silenced until {until} by {who}": "stumm bis {until}, von {who}",
    "gone##incident": "nicht mehr vorhanden",
    "{state} by {who} before this delayed page was due":
        "{state} von {who}, bevor diese verzögerte Alarmierung fällig war",
    "{state} before this delayed page was due": "{state}, bevor diese verzögerte Alarmierung fällig war",
    "the channel does not send '{event}' events": "der Kanal sendet keine Ereignisse vom Typ „{event}“",

    # Errors: phones
    "too many pairing attempts — wait a few minutes": "zu viele Kopplungsversuche; warten Sie einige Minuten",
    "that code is wrong, used or expired — make a new one on the web":
        "dieser Code ist falsch, schon verwendet oder abgelaufen; erstellen Sie im Web einen neuen",
    "device not found": "Gerät nicht gefunden",
    "not an Expo push token": "kein Expo-Push-Token",
    "no control characters": "keine Steuerzeichen",
    "not a channel id": "keine Kanal-ID",
    "only a paired phone can do this": "das kann nur ein gekoppeltes Telefon",
    "a phone cannot pair another phone": "ein Telefon kann kein anderes Telefon koppeln",

    # Errors: label rules
    "not evaluated — an earlier rule has 'stop'": "nicht ausgewertet, eine frühere Regel hat „stop“",
    "text pattern longer than {max} characters": "Textmuster ist länger als {max} Zeichen",
    "text pattern is not a valid regex: {why}": "Textmuster ist kein gültiger Regex: {why}",
    "text field '{text_field}' is not a valid annotation name":
        "Textfeld „{text_field}“ ist kein gültiger Annotationsname",
    "set_labels: at least one label to set": "set_labels: mindestens ein Label, das gesetzt wird",
    "set_labels: at most {max}": "set_labels: höchstens {max}",
    "set_labels: '{k}' is not a valid label name": "set_labels: „{k}“ ist kein gültiger Label-Name",
    "set_labels: '{k}' cannot be changed by a rule":
        "set_labels: „{k}“ kann nicht durch eine Regel geändert werden",
    "set_labels: the value of '{k}' is too long or has a line break":
        "set_labels: der Wert von „{k}“ ist zu lang oder enthält einen Zeilenumbruch",

    # Errors: incidents
    "team {name} has no escalation policies — choose which one pages them":
        "Team {name} hat keine Eskalationsrichtlinien; wählen Sie, nach welcher es alarmiert wird",
    "team {name} has {value} escalation policies — choose which one pages them":
        "Team {name} hat {value} Eskalationsrichtlinien; wählen Sie, nach welcher es alarmiert wird",
    "the incident is already with that team and policy":
        "der Incident liegt bereits bei diesem Team und dieser Richtlinie",
    "it is acknowledged, so nobody is being paged — add a responder or move it to another team instead":
        "er ist bestätigt, deshalb wird niemand alarmiert; fügen Sie stattdessen einen Responder hinzu "
        "oder übergeben Sie ihn an ein anderes Team",
    "its escalation policy has no further steps — add a responder instead":
        "seine Eskalationsrichtlinie hat keine weiteren Schritte; fügen Sie stattdessen einen Responder "
        "hinzu",
    "this incident is already resolved": "dieser Incident ist bereits gelöst",
    "name one person or one schedule": "geben Sie eine Person oder einen Dienstplan an",
    "that person does not exist or is disabled": "diese Person gibt es nicht oder sie ist deaktiviert",
    "that schedule does not exist": "diesen Dienstplan gibt es nicht",
    "{who} cannot be reached — no email, phone or Slack to page":
        "{who} ist nicht erreichbar: weder E-Mail noch Telefon oder Slack für eine Alarmierung",
    "this incident's alerts share no labels to silence on — make a silence on the Silences page":
        "die Alerts dieses Incidents haben keine gemeinsamen Labels zum Stummschalten; erstellen Sie eine "
        "Stummschaltung auf der Seite Stummschaltungen",
    "silence for 1 minute to {days} days": "Stummschalten ist für 1 Minute bis {days} Tage möglich",
    "say what you need help with": "sagen Sie, wobei Sie Hilfe brauchen",
    "that team does not exist": "dieses Team gibt es nicht",
    "that escalation policy does not exist": "diese Eskalationsrichtlinie gibt es nicht",
    "team {name} has no escalation policy — give it one (Escalation), so Shorthop knows who to page":
        "Team {name} hat keine Eskalationsrichtlinie; legen Sie eine an (Eskalation), damit Shorthop "
        "weiß, wer zu alarmieren ist",
    "team {name} is paged by {value} escalation policies ({names}) — choose which one":
        "Team {name} wird von {value} Eskalationsrichtlinien alarmiert ({names}); wählen Sie eine aus",
    "unknown level {level}; use one of: {names}": "unbekannte Stufe {level}; möglich sind: {names}",
    "channel {name}": "Kanal {name}",
    "user {email}": "Person {email}",
    "on call##target": "Rufbereitschaft",
    "team##target": "Team",
    "call##target": "Anruf",
    "text##target": "SMS",
    "after {n} min": "nach {n} min",
    "added by {actor}": "hinzugefügt von {actor}",

    # Jira
    "the account may not do this": "das Konto darf das nicht",
    "the email/token was refused": "E-Mail/Token wurde abgelehnt",
    "not found (site, project or issue)": "nicht gefunden (Site, Projekt oder Ticket)",
    "Jira answered HTTP {code}": "Jira antwortete mit HTTP {code}",
    "{key} has no transition named '{done_transition}' from its current status (available: {names})":
        "{key} hat vom aktuellen Status aus keinen Übergang namens „{done_transition}“ (verfügbar: "
        "{names})",
    "Jira created an issue but did not say its key":
        "Jira hat ein Ticket erstellt, aber dessen Schlüssel nicht mitgeteilt",
    "project {value} has no issue type '{wanted}' (it has: {names})":
        "Projekt {value} hat keinen Vorgangstyp „{wanted}“ (vorhanden: {names})",
    "the channel was deleted or disabled": "der Kanal wurde gelöscht oder deaktiviert",
    "config.site: your Jira's address, e.g. https://acme.atlassian.net":
        "config.site: die Adresse Ihres Jira, z. B. https://acme.atlassian.net",
    "config.site: the site's address only, not a board or issue link":
        "config.site: nur die Adresse der Site, kein Link zu einem Board oder Ticket",
    "the Jira site": "die Jira-Site",
    "config.site: {why}": "config.site: {why}",
    "config.email: the Atlassian account's email (Jira Cloud), or empty for a Data Center personal access "
    "token":
        "config.email: die E-Mail-Adresse des Atlassian-Kontos (Jira Cloud) oder leer bei einem Personal "
        "Access Token von Data Center",
    "config.api_token: there is no stored token to keep":
        "config.api_token: es ist kein Token gespeichert, das behalten werden könnte",
    "config.api_token: an Atlassian API token (Cloud) or personal access token (Data Center)":
        "config.api_token: ein Atlassian-API-Token (Cloud) oder ein Personal Access Token (Data Center)",
    "config.project_key: the project's key, e.g. OPS":
        "config.project_key: der Schlüssel des Projekts, z. B. OPS",
    "config.labels: up to 10 labels, without spaces": "config.labels: bis zu 10 Labels, ohne Leerzeichen",
    "the channel has no API token": "der Kanal hat kein API-Token",
    "could not reach Jira ({kind})": "Jira nicht erreichbar ({kind})",

    # Errors: levels
    "at least one level": "mindestens eine Stufe",
    "at most {max} levels": "höchstens {max} Stufen",
    "level #{n} must be an object": "Stufe #{n} muss ein Objekt sein",
    "level #{n}: a short name — letters, digits, . _ - (e.g. P1, SEV2)":
        "Stufe #{n}: ein kurzer Name aus Buchstaben, Ziffern und . _ - (z. B. P1, SEV2)",
    "level {name} is listed twice": "Stufe {name} ist doppelt aufgeführt",
    "level {name}: the severity it maps to (e.g. critical, warning)":
        "Stufe {name}: der Schweregrad, dem sie entspricht (z. B. critical, warning)",

    # The model of a built-in agent
    "the model provider refused the API key": "der Modellanbieter hat den API-Schlüssel abgelehnt",
    "the API key may not use this model": "der API-Schlüssel darf dieses Modell nicht verwenden",
    "unknown model {model}": "unbekanntes Modell {model}",
    "the model provider rejected the request: {why}": "der Modellanbieter hat die Anfrage abgelehnt: {why}",
    "rate limited by the model provider": "Anfragelimit des Modellanbieters erreicht",
    "model provider error {code}": "Fehler beim Modellanbieter: {code}",
    "could not reach the model provider": "Modellanbieter nicht erreichbar",
    "an OpenAI-compatible profile needs a base URL": "ein OpenAI-kompatibles Profil braucht eine Basis-URL",
    "an OpenAI-compatible profile needs a model name":
        "ein OpenAI-kompatibles Profil braucht einen Modellnamen",
    "could not reach the model ({kind})": "Modell nicht erreichbar ({kind})",
    "the model endpoint refused the API key": "der Modell-Endpunkt hat den API-Schlüssel abgelehnt",
    "model endpoint error {code}": "Fehler beim Modell-Endpunkt: {code}",
    "the model endpoint rejected the request ({code}): {value}":
        "der Modell-Endpunkt hat die Anfrage abgelehnt ({code}): {value}",
    "the model endpoint answered something that is not a chat completion":
        "die Antwort des Modell-Endpunkts ist keine Chat Completion",
    "unknown model provider {provider}": "unbekannter Modellanbieter {provider}",
    "no API key on the triage profile": "im Triage-Profil fehlt der API-Schlüssel",

    # Errors: matchers
    "matchers must be a list": "die Bedingungen müssen eine Liste sein",
    "at least one matcher is required": "mindestens eine Bedingung ist erforderlich",
    "at most {max} matchers": "höchstens {max} Bedingungen",
    "matcher #{n} must be an object": "Bedingung #{n} muss ein Objekt sein",
    "matcher #{n}: '{name}' is not a valid label name": "Bedingung #{n}: „{name}“ ist kein gültiger Label-Name",
    "matcher #{n}: regex longer than {max} chars": "Bedingung #{n}: Regex ist länger als {max} Zeichen",
    "matcher #{n}: invalid regex: {why}": "Bedingung #{n}: ungültiger Regex: {why}",
    "at least one matcher must require a label value (e.g. alertname=\"X\"); this set would match every "
    "alert":
        "mindestens eine Bedingung muss einen Label-Wert verlangen (z. B. alertname=\"X\"); so würden sie "
        "auf jeden Alert passen",

    # MCP servers
    "{name}: no answer within {timeout}s": "{name}: keine Antwort innerhalb von {timeout} s",
    "{name}: could not reach the server ({kind})": "{name}: Server nicht erreichbar ({kind})",
    "{name}: refused ({code}) — check its credential":
        "{name}: abgelehnt ({code}); prüfen Sie die Zugangsdaten",
    "{name}: HTTP {code} for {method}": "{name}: HTTP {code} bei {method}",
    "the server's stream ended without an answer": "der Stream des Servers endete ohne Antwort",
    "the server's answer is not JSON-RPC": "die Antwort des Servers ist kein JSON-RPC",
    "the server's answer is not JSON": "die Antwort des Servers ist kein JSON",

    # Errors: messages
    "message not found": "Nachricht nicht gefunden",
    "the attachments are no longer stored": "die Anhänge sind nicht mehr gespeichert",
    "delivery not found": "Zustellung nicht gefunden",
    "pending##delivery": "ausstehend",
    "sent##delivery": "gesendet",
    "only a failed delivery can be retried; this one is {status}":
        "nur eine fehlgeschlagene Zustellung kann wiederholt werden; diese hat den Status {status}",
    "the channel is disabled": "der Kanal ist deaktiviert",
    "unexpected error — see Shorthop's logs": "unerwarteter Fehler; siehe Logs von Shorthop",
    "one line only": "nur eine Zeile",

    # Single sign-on
    "Could not reach the sign-in provider. Use the password sign-in below, or try again shortly.":
        "Der Anmeldedienst ist nicht erreichbar. Melden Sie sich unten mit Passwort an oder versuchen Sie "
        "es gleich noch einmal.",
    "Single sign-on is not configured.": "Single Sign-on ist nicht eingerichtet.",
    "Sign-in was cancelled.": "Die Anmeldung wurde abgebrochen.",
    "Sign-in could not be verified (the request did not match this browser session). Please try again.":
        "Die Anmeldung konnte nicht überprüft werden (die Anfrage passte nicht zu dieser Browsersitzung). "
        "Bitte versuchen Sie es erneut.",
    "The sign-in provider did not return an authorization code.":
        "Der Anmeldedienst hat keinen Autorisierungscode zurückgegeben.",
    "Sign-in could not be verified. Please try again.":
        "Die Anmeldung konnte nicht überprüft werden. Bitte versuchen Sie es erneut.",
    "That account's email address is not verified.": "Die E-Mail-Adresse dieses Kontos ist nicht verifiziert.",
    "The sign-in provider did not return an email address.":
        "Der Anmeldedienst hat keine E-Mail-Adresse zurückgegeben.",
    "That email domain may not sign in to Shorthop.":
        "Diese E-Mail-Domain darf sich nicht bei Shorthop anmelden.",
    "Could not reach the sign-in provider to complete sign-in.":
        "Der Anmeldedienst war nicht erreichbar, um die Anmeldung abzuschließen.",
    "The sign-in provider rejected the sign-in attempt.": "Der Anmeldedienst hat den Anmeldeversuch abgelehnt.",
    "The sign-in provider's response was incomplete.": "Die Antwort des Anmeldedienstes war unvollständig.",
    "Could not verify the sign-in provider's response.":
        "Die Antwort des Anmeldedienstes konnte nicht überprüft werden.",

    # Errors: schedules, routes and escalation policies
    "a schedule needs at least one layer": "ein Dienstplan braucht mindestens eine Ebene",
    "at most 10 layers": "höchstens 10 Ebenen",
    "layer #{n} must be an object": "Ebene #{n} muss ein Objekt sein",
    "layer #{n}: 1–50 people": "Ebene #{n}: 1–50 Personen",
    "layer #{n}: rotation_hours must be a number": "Ebene #{n}: rotation_hours muss eine Zahl sein",
    "layer #{n}: rotation between 1 hour and 4 weeks": "Ebene #{n}: Rotation zwischen 1 Stunde und 4 Wochen",
    "layer #{n}: start must be a local date-time like 2026-10-19T09:00":
        "Ebene #{n}: start muss Datum und Uhrzeit in Ortszeit sein, z. B. 2026-10-19T09:00",
    "layer #{n}: restriction needs start and end as HH:MM":
        "Ebene #{n}: die Zeiteinschränkung braucht start und end im Format HH:MM",
    "layer #{n}: restriction days are 0 (Monday) … 6 (Sunday)":
        "Ebene #{n}: die Tage der Zeiteinschränkung sind 0 (Montag) … 6 (Sonntag)",
    "ids must list every label rule exactly once": "ids muss jede Label-Regel genau einmal enthalten",
    "group_by: not label names: {names}": "group_by: keine Label-Namen: {names}",
    "ids must list every route exactly once": "ids muss jede Route genau einmal enthalten",
    "a policy needs at least one step": "eine Richtlinie braucht mindestens einen Schritt",
    "at most {max} steps": "höchstens {max} Schritte",
    "step #{n}: delay_minutes must be a number": "Schritt #{n}: delay_minutes muss eine Zahl sein",
    "step #{n}: delay_minutes must be between 0 and 1440":
        "Schritt #{n}: delay_minutes muss zwischen 0 und 1440 liegen",
    "step #{n}: a later step needs a delay, or it is the same step":
        "Schritt #{n}: ein späterer Schritt braucht eine Verzögerung, sonst ist es derselbe Schritt",
    "step #{n}: needs 1–{max} targets": "Schritt #{n}: braucht 1–{max} Ziele",
    "step #{n}: target type must be user, team, schedule or channel":
        "Schritt #{n}: der Typ des Ziels muss user, team, schedule oder channel sein",
    "step #{n}: reach must be one of {names}, or left out":
        "Schritt #{n}: reach muss einer dieser Werte sein: {names}, oder weggelassen werden",
    "choose the team this policy is the default for":
        "wählen Sie das Team, für das diese Richtlinie der Standard ist",
    "{field}: replace the placeholder {value} with your own value":
        "{field}: ersetzen Sie den Platzhalter {value} durch Ihren eigenen Wert",
    "a policy with that name already exists": "es gibt bereits eine Richtlinie mit diesem Namen",
    "used by route(s): {names} — change them first":
        "wird verwendet von Route(n): {names}; ändern Sie diese zuerst",

    # Errors: channels
    "only an admin can set up or try a phone number channel":
        "nur ein Admin kann einen Telefonnummern-Kanal einrichten oder testen",
    "config.number: a number with its country code, e.g. +46 70 123 45 67":
        "config.number: eine Nummer mit Ländervorwahl, z. B. +46 70 123 45 67",
    "config.number: check the number, {why}": "config.number: prüfen Sie die Nummer, {why}",
    "config.method: voice or sms": "config.method: voice oder sms",
    "config.channel_id: a Slack channel id (C… or G…) — pick one from the list":
        "config.channel_id: eine Slack-Kanal-ID (C… oder G…); wählen Sie eine aus der Liste",
    "config.to: 1–20 email addresses": "config.to: 1–20 E-Mail-Adressen",
    "config.to: not email addresses: {names}": "config.to: keine E-Mail-Adressen: {names}",
    "config.url must be an http(s) URL": "config.url muss eine http(s)-URL sein",
    "config.url: {err}": "config.url: {err}",
    "config.method: one of {names}": "config.method: einer dieser Werte: {names}",
    "config.headers: an object of up to 20 name: value pairs":
        "config.headers: ein Objekt mit bis zu 20 Paaren der Form Name: Wert",
    "config.headers: '{name}' is not a valid header name":
        "config.headers: „{name}“ ist kein gültiger Header-Name",
    "config.headers: '{name}' is set by Shorthop": "config.headers: „{name}“ wird von Shorthop gesetzt",
    "config.headers: '{name}' has no stored value to keep":
        "config.headers: „{name}“ hat keinen gespeicherten Wert, der behalten werden könnte",
    "config.headers: the value of '{name}' is not allowed":
        "config.headers: der Wert von „{name}“ ist nicht erlaubt",
    "config.body_template: a string of up to 10000 characters":
        "config.body_template: Text mit bis zu 10000 Zeichen",
    "config.body_template: {why}": "config.body_template: {why}",
    "config.events: a list of {names}": "config.events: eine Liste aus {names}",
    "a channel's kind cannot change — create a new one":
        "der Typ eines Kanals kann nicht geändert werden; erstellen Sie einen neuen",
    "a channel with that name already exists": "es gibt bereits einen Kanal mit diesem Namen",
    "used by triage profile(s): {names}": "wird verwendet von Triage-Profil(en): {names}",
    "used by messages key(s): {names}": "wird verwendet von Nachrichtenschlüssel(n): {names}",
    "only webhook channels have a signing secret": "nur Webhook-Kanäle haben ein Signatur-Secret",
    "Slack: {why}": "Slack: {why}",
    "Jira: {why}": "Jira: {why}",
    "equal: not label names: {names}": "equal: keine Label-Namen: {names}",
    "{what} {obj_id} does not exist": "nicht vorhanden: {what} {obj_id}",

    # Errors: the providers of texts and calls
    "{label}: must be text": "{label}: muss Text sein",
    "still needed: {names}": "noch erforderlich: {names}",
    "Account SID: needed with an API key (AC…)": "Account SID: bei einem API-Schlüssel erforderlich (AC…)",
    "Texts come from: Twilio does not send texts from Australia (au1). Leave it empty, or use a key from "
    "us1 or ie1":
        "Absender der SMS: Twilio sendet keine SMS aus Australien (au1). Lassen Sie das Feld leer oder "
        "verwenden Sie einen Schlüssel aus us1 oder ie1",
    "it can neither text nor call yet: fill in what texts, or calls, need":
        "damit sind noch weder SMS noch Anrufe möglich: Füllen Sie aus, was für SMS oder für Anrufe nötig "
        "ist",
    "no such provider": "diesen Anbieter gibt es nicht",
    "name: give it a name": "name: geben Sie einen Namen an",
    "a provider with that name already exists": "es gibt bereits einen Anbieter mit diesem Namen",
    "at most {max} providers": "höchstens {max} Anbieter",
    "a provider's kind cannot change — add a new one":
        "der Typ eines Anbieters kann nicht geändert werden; fügen Sie einen neuen hinzu",
    "ids must list every provider exactly once": "ids muss jeden Anbieter genau einmal enthalten",
    "a number with its country code, e.g. +46 70 123 45 67":
        "eine Nummer mit Ländervorwahl, z. B. +46 70 123 45 67",
    "check the number, {why}": "prüfen Sie die Nummer, {why}",
    "{why}, or a name of at most 11 letters and digits":
        "{why}, oder ein Name aus höchstens 11 Buchstaben und Ziffern",
    "an http(s) URL": "eine http(s)-URL",
    "the whole private.key file, from -----BEGIN to END-----":
        "die gesamte Datei private.key, von -----BEGIN bis END-----",
    "letters and digits only, no spaces": "nur Buchstaben und Ziffern, keine Leerzeichen",
    "an ID like 1a2b3c4d-…": "eine ID wie 1a2b3c4d-…",
    "the Twilio account SID (AC and 32 characters)": "die Account SID von Twilio (AC und 32 Zeichen)",
    "https://… to an MP3, WAV or OGG file": "https://… zu einer MP3-, WAV- oder OGG-Datei",

    # Comparing with Prometheus
    "use an http(s) URL, e.g. http://prometheus.monitoring:9090":
        "verwenden Sie eine http(s)-URL, z. B. http://prometheus.monitoring:9090",
    "the URL must not carry credentials": "die URL darf keine Zugangsdaten enthalten",
    "host '{hostname}' is not allowed; allowed: {names} (Settings → Prometheus hosts)":
        "Host „{hostname}“ ist nicht erlaubt; erlaubt: {names} (Einstellungen → Prometheus-Hosts)",
    "Prometheus host is not allowed": "Prometheus-Host ist nicht erlaubt",
    "could not reach Prometheus ({kind})": "Prometheus nicht erreichbar ({kind})",
    "Prometheus answered HTTP {code}": "Prometheus antwortete mit HTTP {code}",
    "Prometheus response too large": "die Antwort von Prometheus ist zu groß",
    "Prometheus did not answer JSON": "die Antwort von Prometheus ist kein JSON",
    "Prometheus reported an error": "Prometheus hat einen Fehler gemeldet",
    "could not read Prometheus's config": "die Konfiguration von Prometheus konnte nicht gelesen werden",

    # The push relay
    "the push relay did not answer JSON": "die Antwort des Push-Relays ist kein JSON",
    "the push relay answered without outcomes": "das Push-Relay antwortete ohne Ergebnisse",
    "signed out of the push relay after going unused — open the Shorthop app on this phone to sign it in "
    "again":
        "wegen Nichtnutzung vom Push-Relay abgemeldet; öffnen Sie die Shorthop-App auf diesem Telefon, um "
        "es wieder anzumelden",
    "signed out of the push relay on its account page — open the Shorthop app on this phone to sign it in "
    "again":
        "auf der Kontoseite des Push-Relays abgemeldet; öffnen Sie die Shorthop-App auf diesem Telefon, "
        "um es wieder anzumelden",
    "no push relay is configured": "es ist kein Push-Relay eingerichtet",

    # Why a route does or does not take an alert
    "disabled##route": "deaktiviert",
    "not from one of this route's integrations": "nicht von einer der Integrationen dieser Route",
    "{matcher} does not match": "{matcher} passt nicht",
    "all matchers match": "alle Bedingungen passen",
    "catch-all (no matchers)": "fängt alles auf (keine Bedingungen)",

    # Errors: runbooks and suggestions
    "only the alert's team can edit its runbook": "nur das Team des Alerts kann sein Runbook bearbeiten",
    "that is not a suggestion on this alert": "das ist kein Vorschlag zu diesem Alert",
    "suggestion not found": "Vorschlag nicht gefunden",
    "verdict must be right or wrong": "verdict muss right oder wrong sein",
    "no runbook for this alert yet": "noch kein Runbook für diesen Alert",
    "the title is longer than {max} characters": "der Titel ist länger als {max} Zeichen",
    "the runbook is longer than {max} characters": "das Runbook ist länger als {max} Zeichen",
    "a runbook needs some text — what to check, what fixes it":
        "ein Runbook braucht etwas Text: was zu prüfen ist, was hilft",
    "no alert with that signature": "kein Alert mit dieser Signatur",

    # Errors: schedules and overrides
    "layer '{name}': user {uid} does not exist": "Ebene „{name}“: Person {uid} gibt es nicht",
    "team does not exist": "Team gibt es nicht",
    "a schedule with that name already exists": "es gibt bereits einen Dienstplan mit diesem Namen",
    "used by escalation policy(ies): {names}": "wird verwendet von Eskalationsrichtlinie(n): {names}",
    "you can take a shift yourself; putting someone else on call needs config:write":
        "Sie können selbst eine Schicht übernehmen; um andere für die Rufbereitschaft einzutragen, ist "
        "config:write nötig",
    "user does not exist": "Person gibt es nicht",
    "ends_at must be after starts_at": "ends_at muss nach starts_at liegen",
    "that window is already over": "dieser Zeitraum ist bereits vorbei",
    "an override may last at most {max} days": "eine Vertretung darf höchstens {max} Tage dauern",
    "override not found": "Vertretung nicht gefunden",
    "only the person covering, whoever created it, or config:write may remove it":
        "entfernen darf sie nur, wer die Vertretung übernimmt, wer sie eingetragen hat oder wer "
        "config:write hat",
    "unknown timezone '{timezone}' — use an IANA name like Europe/Stockholm":
        "unbekannte Zeitzone „{timezone}“; verwenden Sie einen IANA-Namen wie Europe/Stockholm",

    # Errors: settings
    "relay_url: https://host — no path, e.g. https://relay.shorthop.io":
        "relay_url: https://host ohne Pfad, z. B. https://relay.shorthop.io",
    "relay_key: the installation key from shorthop.io (shr_…)":
        "relay_key: der Installationsschlüssel von shorthop.io (shr_…)",
    "{key}: the token Slack shows, starting {prefix}":
        "{key}: das Token, das Slack anzeigt, beginnt mit {prefix}",
    "incident_levels: {why}": "incident_levels: {why}",
    "smtp_host: a host name, e.g. smtp.example.com (no scheme or port)":
        "smtp_host: ein Hostname, z. B. smtp.example.com (ohne Schema oder Port)",
    "smtp_from: an address, or 'Name <address>'": "smtp_from: eine Adresse oder „Name <adresse>“",
    "to: an email address": "to: eine E-Mail-Adresse",
    "'{raw}' — give only a host name or IP, no scheme, port or path":
        "„{raw}“: Geben Sie nur einen Hostnamen oder eine IP an, ohne Schema, Port oder Pfad",
    "{key}: line breaks are not allowed": "{key}: Zeilenumbrüche sind nicht erlaubt",

    # Slack
    "{why} (needs {scope})": "{why} (benötigt {scope})",
    "could not reach Slack ({kind})": "Slack nicht erreichbar ({kind})",
    "Slack is not set up (Settings → Slack: bot token)":
        "Slack ist nicht eingerichtet (Einstellungen → Slack: Bot-Token)",
    "no Slack user has the email {email}": "in Slack gibt es niemanden mit der E-Mail-Adresse {email}",
    "that person no longer exists or is disabled": "diese Person gibt es nicht mehr oder sie ist deaktiviert",
    "Slack did not open a DM": "Slack hat keine Direktnachricht geöffnet",
    "the channel no longer exists": "den Kanal gibt es nicht mehr",
    "the channel has no Slack channel set": "für den Kanal ist kein Slack-Kanal festgelegt",
    "Shorthop could not tell who you are in Slack": "Shorthop konnte nicht feststellen, wer Sie in Slack sind",
    "Shorthop could not look you up in Slack: {why}": "Shorthop konnte Sie in Slack nicht nachschlagen: {why}",
    "you are in another Slack workspace — act on this in Shorthop instead":
        "Sie sind in einem anderen Slack-Workspace; reagieren Sie stattdessen in Shorthop",
    "bots and deactivated users cannot act on incidents":
        "Bots und deaktivierte Personen können nicht auf Incidents reagieren",
    "Shorthop could not read your Slack email (the app needs the users:read.email scope — see Settings → "
    "Slack)":
        "Shorthop konnte Ihre E-Mail-Adresse in Slack nicht lesen (die App braucht den Scope "
        "users:read.email, siehe Einstellungen → Slack)",
    "{email} is not a Shorthop user — ask an admin to invite you (People → Invite), then try again":
        "{email} hat kein Shorthop-Konto; bitten Sie einen Admin um eine Einladung (Personen → Einladen) "
        "und versuchen Sie es dann erneut",
    "your Shorthop account is disabled": "Ihr Shorthop-Konto ist deaktiviert",
    "your Shorthop role ({role}) may not do that — it needs {scope}":
        "Ihre Shorthop-Rolle ({role}) darf das nicht; dafür ist {scope} nötig",
    "give the incident number, e.g. 42": "geben Sie die Nummer des Incidents an, z. B. 42",
    "no incident #{n}": "kein Incident #{n}",
    "the app is not in that channel — invite it (/invite @Shorthop), or for a public channel give the app "
    "the chat:write.public scope":
        "die App ist nicht in diesem Kanal; laden Sie sie ein (/invite @Shorthop) oder geben Sie ihr bei "
        "einem öffentlichen Kanal den Scope chat:write.public",
    "that channel does not exist, or it is private and the app is not in it":
        "diesen Kanal gibt es nicht, oder er ist privat und die App ist nicht darin",
    "the bot token was refused — check Settings → Slack":
        "das Bot-Token wurde abgelehnt; prüfen Sie Einstellungen → Slack",
    "no bot token — check Settings → Slack": "kein Bot-Token; prüfen Sie Einstellungen → Slack",
    "the bot token belongs to an app that was uninstalled":
        "das Bot-Token gehört zu einer App, die deinstalliert wurde",
    "the Slack app is missing a scope — reinstall it from the manifest in Settings → Slack":
        "der Slack-App fehlt ein Scope; installieren Sie sie mit dem Manifest unter Einstellungen → Slack "
        "neu",
    "no Slack user has that email": "in Slack gibt es niemanden mit dieser E-Mail-Adresse",
    "Slack rate-limited the app; it is retried": "Slack hat die App gedrosselt; es wird erneut versucht",
    "that team does not exist any more": "dieses Team gibt es nicht mehr",

    # Status pages and Watch checks
    "3 to 40 lower-case letters, digits and dashes": "3 bis 40 Kleinbuchstaben, Ziffern und Bindestriche",
    "Watch check": "Watch-Check",
    "{what} not found": "nicht gefunden: {what}",
    "No source yet": "Noch keine Quelle",
    "Not checked yet": "Noch nicht geprüft",
    "Shorthop has stopped checking": "Shorthop prüft nicht mehr",
    "source {value}: {why}": "Quelle {value}: {why}",
    "source {value}: choose a Watch check": "Quelle {value}: wählen Sie einen Watch-Check",
    "a page with that name already exists": "es gibt bereits eine Seite mit diesem Namen",
    "take the public page down first": "schalten Sie zuerst die öffentliche Seite ab",
    "the public page is still being taken down; try again in a moment":
        "die öffentliche Seite wird noch abgeschaltet; versuchen Sie es gleich noch einmal",
    "ids must list every component of the page exactly once":
        "ids muss jede Komponente der Seite genau einmal enthalten",
    "that status page does not exist": "diese Statusseite gibt es nicht",
    "this component is named in updates on its page; it cannot move":
        "diese Komponente wird in Meldungen auf ihrer Seite genannt und kann nicht verschoben werden",
    "public pages are hosted through the push relay — set Settings → Push relay first":
        "öffentliche Seiten laufen über das Push-Relay; richten Sie zuerst Einstellungen → Push-Relay ein",
    "add a component first; an empty page tells nobody anything":
        "fügen Sie zuerst eine Komponente hinzu; eine leere Seite sagt niemandem etwas",
    "must not be blank": "darf nicht leer sein",
    "not read from the push relay yet": "noch nicht vom Push-Relay gelesen",
    "the Watch check no longer exists": "den Watch-Check gibt es nicht mehr",
    "the push relay could not be asked": "das Push-Relay konnte nicht abgefragt werden",
    "the check is paused": "der Check ist pausiert",
    "checking in": "meldet sich",
    "not checking in": "meldet sich nicht",
    "never pinged": "noch nie angepingt",
    "component_ids: not all of them are on this page": "component_ids: nicht alle gehören zu dieser Seite",
    "this page is not public, so nobody would see the update":
        "diese Seite ist nicht öffentlich, niemand würde die Meldung sehen",
    "that incident does not exist": "diesen Incident gibt es nicht",
    "choose which components are affected": "wählen Sie die betroffenen Komponenten",
    "an event needs at least one update; delete the event instead":
        "ein Ereignis braucht mindestens eine Meldung; löschen Sie stattdessen das Ereignis",

    # The providers of texts and calls: what went wrong, and their forms
    "could not reach {name} ({kind})": "{name} nicht erreichbar ({kind})",
    "it refused the username, password or number": "Benutzername, Passwort oder Nummer wurde abgelehnt",
    "{why}. A key works only in the region it was made in: check Region":
        "{why}. Ein Schlüssel funktioniert nur in der Region, in der er erstellt wurde: Prüfen Sie "
        "„Region“",
    "{name} answered HTTP {code}: {why}": "{name} antwortete mit HTTP {code}: {why}",
    "{name} answered HTTP {code}": "{name} antwortete mit HTTP {code}",
    "Your number with its country code, or a name of at most 11 letters and digits where the country "
    "allows it. Empty = no texts.":
        "Ihre Nummer mit Ländervorwahl oder, wo das Land es erlaubt, ein Name aus höchstens 11 Buchstaben "
        "und Ziffern. Leer = keine SMS.",
    "A number your provider lets you call from. Empty = no calls.":
        "Eine Nummer, von der aus Ihr Anbieter Sie anrufen lässt. Leer = keine Anrufe.",
    "Any other provider, or a service of your own: Shorthop sends the number and the text to your URL as "
    "JSON. Any 2xx answer means it was taken.":
        "Jeder andere Anbieter oder ein eigener Dienst: Shorthop sendet Nummer und Text als JSON an Ihre "
        "URL. Jede 2xx-Antwort gilt als angenommen.",
    "Empty = no texts.": "Leer = keine SMS.",
    "URL for texts": "URL für SMS",
    "Body for texts": "Body für SMS",
    "JSON with placeholders inside quotes: {{to}} {{to_digits}} (without +) {{from}} {{text}} {{title}} "
    "{{body}} {{url}} {{language}} (en, fr, it, es, de, pt). Empty = Shorthop's own JSON with all of them.":
        "JSON mit Platzhaltern in Anführungszeichen: {{to}} {{to_digits}} (ohne +) {{from}} {{text}} "
        "{{title}} {{body}} {{url}} {{language}} (en, fr, it, es, de, pt). Leer = das eigene JSON von "
        "Shorthop mit allen.",
    "Empty = no calls.": "Leer = keine Anrufe.",
    "URL for calls": "URL für Anrufe",
    "Body for calls": "Body für Anrufe",
    "The same placeholders; {{text}} is what to say.":
        "Dieselben Platzhalter; {{text}} ist der Text, der vorgelesen wird.",
    "Headers": "Header",
    "One per line, e.g. your API key.": "Einer pro Zeile, z. B. Ihr API-Schlüssel.",
    "Texts come from": "Absender der SMS",
    "Calls come from": "Absender der Anrufe",
    "Sent as {{from}}.": "Wird als {{from}} gesendet.",
    "unknown placeholder {{{{{value}}}}}": "unbekannter Platzhalter {{{{{value}}}}}",
    "does not become valid JSON; placeholders belong inside quotes":
        "ergibt kein gültiges JSON; Platzhalter gehören in Anführungszeichen",
    "one header per line, as Name: value": "ein Header pro Zeile, in der Form Name: Wert",
    "{name} is set by Shorthop": "{name} wird von Shorthop gesetzt",
    "Texts, and calls that read the incident aloud. Worldwide.":
        "SMS und Anrufe, die den Incident vorlesen. Weltweit.",
    "API key SID": "SID des API-Schlüssels",
    "SK…, or the account SID (AC…) with its auth token.":
        "SK… oder die Account SID (AC…) mit ihrem Auth-Token.",
    "API key secret": "Secret des API-Schlüssels",
    "AC… Needed with an API key.": "AC… Bei einem API-Schlüssel erforderlich.",
    "Account SID": "Account SID",
    "Where the API key or auth token was made: a key works only in its own region. us1 = United States, "
    "ie1 = Ireland, au1 = Australia (calls only).":
        "Wo der API-Schlüssel oder das Auth-Token erstellt wurde: Ein Schlüssel funktioniert nur in "
        "seiner eigenen Region. us1 = USA, ie1 = Irland, au1 = Australien (nur Anrufe).",
    "the Twilio account SID is missing (AC…)": "die Account SID von Twilio fehlt (AC…)",
    "Texts, and calls that read the incident aloud. Worldwide. Calls need an application with Voice "
    "switched on (Vonage dashboard → Applications), its private key, and your number linked to it.":
        "SMS und Anrufe, die den Incident vorlesen. Weltweit. Für Anrufe brauchen Sie eine Application "
        "mit eingeschaltetem Voice (Vonage-Dashboard → Applications), ihren privaten Schlüssel und Ihre "
        "damit verknüpfte Nummer.",
    "API key": "API-Schlüssel",
    "API secret": "API-Secret",
    "Application ID": "Application ID",
    "For calls.": "Für Anrufe.",
    "Application private key": "Privater Schlüssel der Application",
    "For calls: the whole private.key file.": "Für Anrufe: die gesamte Datei private.key.",
    "Vonage refused the text (status {why})": "Vonage hat die SMS abgelehnt (Status {why})",
    "Texts, and calls that read the incident aloud. Worldwide. Uses an access key of your Sinch project; "
    "texts also need a Conversation API app with the SMS channel.":
        "SMS und Anrufe, die den Incident vorlesen. Weltweit. Verwendet einen Access Key Ihres "
        "Sinch-Projekts; für SMS ist außerdem eine App der Conversation API mit dem SMS-Kanal nötig.",
    "Project ID": "Projekt-ID",
    "Access key ID": "Access Key ID",
    "Access key secret": "Access Key Secret",
    "Region": "Region",
    "Where your Conversation app was made.": "Wo Ihre Conversation-App erstellt wurde.",
    "Conversation app ID": "ID der Conversation-App",
    "For texts.": "Für SMS.",
    "Voice": "Stimme",
    "Who reads the incident aloud in English. Empty = Emma. Other languages have a voice of their own.":
        "Wer den Incident auf Englisch vorliest. Leer = Emma. Andere Sprachen haben eine eigene Stimme.",
    "Sinch gave no access token": "Sinch hat kein Access Token ausgestellt",
    "Texts, and calls that ring and play a sound. Swedish. It cannot read text aloud, so let a text say "
    "what happened.":
        "SMS und Anrufe, die klingeln und einen Ton abspielen. Aus Schweden. Text vorlesen ist nicht "
        "möglich, lassen Sie also eine SMS sagen, was passiert ist.",
    "API username": "API-Benutzername",
    "From your 46elks dashboard.": "Aus Ihrem 46elks-Dashboard.",
    "API password": "API-Passwort",
    "Sound to play": "Abzuspielender Ton",
    "https address of an MP3, WAV or OGG file. Empty = tones.":
        "https-Adresse einer MP3-, WAV- oder OGG-Datei. Leer = Signaltöne.",
    "46elks could not send the text": "46elks konnte die SMS nicht senden",
    "46elks could not make the call": "46elks konnte den Anruf nicht tätigen",
    "unexpected error ({kind})": "unerwarteter Fehler ({kind})",
    "calling##by phone": "Anrufe",
    "texting": "SMS",
    "{what} is not set up for {name}": "für {name} nicht eingerichtet: {what}",
    "{what} is not set up (Channels → Texts and calls)": "nicht eingerichtet: {what} (Kanäle → SMS und Anrufe)",
    "there is no phone number with a country code (My account → Profile)":
        "es ist keine Telefonnummer mit Ländervorwahl hinterlegt (Mein Konto → Profil)",
    "it has too few digits for its country": "sie hat zu wenige Ziffern für ihr Land",
    "it has too many digits for its country": "sie hat zu viele Ziffern für ihr Land",
    "it has the wrong number of digits for its country": "sie hat die falsche Anzahl Ziffern für ihr Land",
    "its country code does not exist": "ihre Ländervorwahl gibt es nicht",

    # AI triage
    "a built-in profile needs a model provider (anthropic or openai_compatible)":
        "ein integriertes Profil braucht einen Modellanbieter (anthropic oder openai_compatible)",
    "an OpenAI-compatible profile needs a base URL and a model name":
        "ein OpenAI-kompatibles Profil braucht eine Basis-URL und einen Modellnamen",
    "the model URL": "die Modell-URL",
    "an Anthropic profile needs an API key": "ein Anthropic-Profil braucht einen API-Schlüssel",
    "unknown level {min_level}": "unbekannte Stufe {min_level}",
    "{key}: not one of Shorthop's read tools": "{key}: keines der lesenden Werkzeuge von Shorthop",
    "{key}: no such MCP server": "{key}: diesen MCP-Server gibt es nicht",
    "{name} does not offer a tool named {name2} — refresh its tool list":
        "{name} bietet kein Werkzeug namens {name2} an; aktualisieren Sie die Werkzeugliste",
    "a webhook triage profile needs a webhook channel to send to":
        "ein Webhook-Triage-Profil braucht einen Webhook-Kanal, an den es sendet",
    "channel {name} is a {kind} channel — triage needs a webhook channel":
        "Kanal {name} ist vom Typ {kind}; Triage braucht einen Webhook-Kanal",
    "the maximum window must be at least the collection window":
        "die maximale Wartezeit muss mindestens so lang sein wie die Wartezeit",
    "merge labels: not label names: {names}": "Labels zum Verbinden: keine Label-Namen: {names}",
    "at most {max} merge labels": "höchstens {max} Labels zum Verbinden",
    "a triage profile with that name already exists": "es gibt bereits ein Triage-Profil mit diesem Namen",
    "{why}, after the first note (an update)": "{why}, nach der ersten Notiz (eine Aktualisierung)",
    "triage profile not found": "Triage-Profil nicht gefunden",
    "the triage profile was deleted before this job ran":
        "das Triage-Profil wurde gelöscht, bevor dieser Lauf begann",
    "unsupported triage mode {mode}": "nicht unterstützter Triage-Modus {mode}",
    "triage profile {name} has no channel": "Triage-Profil {name} hat keinen Kanal",
    "channel {name} is switched off": "Kanal {name} ist ausgeschaltet",
    "opened first; #{n} is more urgent, so it carries the triage":
        "zuerst eröffnet; #{n} ist dringender, daher läuft die Triage dort",
    "policy or channel not found": "Richtlinie oder Kanal nicht gefunden",
    "channel {name} is not a webhook channel": "Kanal {name} ist kein Webhook-Kanal",
    "channel {name} is not in the first step of {name2}":
        "Kanal {name} ist nicht im ersten Schritt von {name2}",
    "step 1 of {name} pages only {name2} — add a person to it first, or nobody would be paged when it "
    "fires":
        "Schritt 1 von {name} alarmiert nur {name2}; fügen Sie dort zuerst eine Person hinzu, sonst würde "
        "beim Auslösen niemand alarmiert",
    "the MCP server URL must be http(s)": "die URL des MCP-Servers muss mit http(s) beginnen",
    "the MCP server URL": "die URL des MCP-Servers",
    "a header credential needs a valid header name":
        "Zugangsdaten im Header brauchen einen gültigen Header-Namen",
    "built-in triage is switched off (AI triage page)":
        "die integrierte Triage ist ausgeschaltet (Seite KI-Triage)",
    "{value} is below the profile's minimum {min_level}":
        "{value} liegt unter der Mindeststufe {min_level} des Profils",
    "the profile's budget of {max_jobs_per_hour} runs an hour is used up":
        "das Budget des Profils von {max_jobs_per_hour} Läufen pro Stunde ist aufgebraucht",
    "MCP server not found": "MCP-Server nicht gefunden",
    "the model declined ({why})": "das Modell hat abgelehnt ({why})",
    "an MCP server with that name already exists": "es gibt bereits einen MCP-Server mit diesem Namen",
    "used by triage profile(s): {names} — take its tools off them first":
        "wird verwendet von Triage-Profil(en): {names}; entfernen Sie dort zuerst seine Werkzeuge",
    "incident not found": "Incident nicht gefunden",
    "its route has no triage profile — pick one": "seine Route hat kein Triage-Profil; wählen Sie eines aus",
    "triage profile {name} is switched off": "Triage-Profil {name} ist ausgeschaltet",
    "a triage of this incident is already queued": "eine Triage dieses Incidents ist bereits eingereiht",
    "same alert": "Alert stimmt überein",
    "usually fires together ({percent}%)": "meist gemeinsam ausgelöst ({percent} %)",
    "{why} as #{n}": "{why} wie #{n}",
    "{why} with #{n}": "{why} mit #{n}",

    # Shorthop Watch
    "integration not found": "Integration nicht gefunden",
    "only a Prometheus integration has a Watchdog to forward":
        "nur eine Prometheus-Integration hat einen Watchdog zum Weiterleiten",
    "the push relay returned a ping URL this server does not accept":
        "das Push-Relay hat eine Ping-URL zurückgegeben, die dieser Server nicht akzeptiert",
    "{name} already forwards its Watchdog to a Watch check":
        "{name} leitet seinen Watchdog bereits an einen Watch-Check weiter",
    "interval_s: how often the check is pinged, in seconds":
        "interval_s: wie oft der Check angepingt wird, in Sekunden",
    "that check already receives {name}'s Watchdog": "dieser Check erhält bereits den Watchdog von {name}",
    "Shorthop Watch runs on the push relay — set Settings → Push relay first":
        "Shorthop Watch läuft auf dem Push-Relay; richten Sie zuerst Einstellungen → Push-Relay ein",
    "could not reach the push relay ({kind})": "Push-Relay nicht erreichbar ({kind})",
    "the push relay rejected this install's key — check Settings → Push relay":
        "das Push-Relay hat den Schlüssel dieser Installation abgelehnt; prüfen Sie Einstellungen → "
        "Push-Relay",
    "the push relay answered HTTP {code}": "das Push-Relay antwortete mit HTTP {code}",

    # A form that was filled in wrong
    "Field may not be null.": "Das Feld darf nicht null sein.",
    "Invalid input type.": "Ungültiger Eingabetyp.",
    "Invalid input.": "Ungültige Eingabe.",
    "Invalid value.": "Ungültiger Wert.",
    "Length must be between {min} and {max}.": "Die Länge muss zwischen {min} und {max} liegen.",
    "Length must be {equal}.": "Die Länge muss {equal} sein.",
    "Longer than maximum length {max}.": "Länger als die maximale Länge {max}.",
    "Missing data for required field.": "Pflichtfeld fehlt.",
    "Must be greater than or equal to {min} and less than or equal to {max}.":
        "Muss mindestens {min} und höchstens {max} sein.",
    "Must be greater than or equal to {min}.": "Muss mindestens {min} sein.",
    "Must be less than or equal to {max}.": "Darf höchstens {max} sein.",
    "Must be one of: {choices}.": "Muss einer dieser Werte sein: {choices}.",
    "Not a valid URL.": "Keine gültige URL.",
    "Not a valid boolean.": "Kein gültiger Wahrheitswert.",
    "Not a valid date.": "Kein gültiges Datum.",
    "Not a valid datetime.": "Keine gültige Angabe von Datum und Uhrzeit.",
    "Not a valid email address.": "Keine gültige E-Mail-Adresse.",
    "Not a valid integer.": "Keine gültige ganze Zahl.",
    "Not a valid list.": "Keine gültige Liste.",
    "Not a valid mapping type.": "Kein gültiges Objekt.",
    "Not a valid number.": "Keine gültige Zahl.",
    "Not a valid string.": "Kein gültiger Text.",
    "Shorter than minimum length {min}.": "Kürzer als die Mindestlänge {min}.",
    "String does not match expected pattern.": "Der Text entspricht nicht dem erwarteten Muster.",
    "Unknown field.": "Unbekanntes Feld.",

    # What was not found: "nicht gefunden: {what}"
    "channel##thing": "Kanal",
    "component##thing": "Komponente",
    "escalation policy##thing": "Eskalationsrichtlinie",
    "event##thing": "Ereignis",
    "inhibition##thing": "Unterdrückung",
    "integration##thing": "Integration",
    "label rule##thing": "Label-Regel",
    "route##thing": "Route",
    "schedule##thing": "Dienstplan",
    "status page##thing": "Statusseite",
    "team##thing": "Team",
    "token##thing": "Token",
    "triage profile##thing": "Triage-Profil",
    "update##thing": "Meldung",
    "user##thing": "Person",
}
