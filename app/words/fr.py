"""French. "Vous"; the on-call words are those of the glossary in CLAUDE.md, M8."""
import re

WORDS = {
    # The sign-in page
    "sign in": "connexion",
    "Alerts and on-call.": "Alertes et astreintes.",
    "Sign in with a password (break-glass)": "Se connecter avec un mot de passe (accès de secours)",
    "Email": "E-mail",
    "Password": "Mot de passe",
    "Sign in": "Se connecter",
    "Sign in with {name}": "Se connecter avec {name}",
    "Too many failed sign-ins — wait 15 minutes and try again.":
        "Trop de tentatives échouées. Attendez 15 minutes, puis réessayez.",
    "Wrong email or password.": "E-mail ou mot de passe incorrect.",
    "{email} has no Shorthop account. Ask an admin to invite you.":
        "{email} n'a pas de compte Shorthop. Demandez une invitation à un administrateur.",

    # Push, texts and calls
    "Firing: {what}": "Déclenché : {what}",
    "Still firing: {what}": "Toujours en cours : {what}",
    "Resolved: {what}": "Résolu : {what}",
    "Test: {what}": "Test : {what}",
    "Resolved.": "Résolu.",
    "Resolved by {who}.": "Résolu par {who}.",
    "All alerts resolved.": "Toutes les alertes sont résolues.",
    "{n} open alerts.": ("{n} alerte ouverte.", "{n} alertes ouvertes."),
    "This is Shorthop. {title}. {body}": "Ici Shorthop. {title}. {body}",
    "and##spoken": "et",
    "Shorthop: an incident needs your attention": "Shorthop : un incident requiert votre attention",

    # The history of an alert, and a moved incident
    "First time this alert has fired.": "Première fois que cette alerte se déclenche.",
    "Seen {n} times before.": ("Déjà vue {n} fois.", "Déjà vue {n} fois."),
    "Last fixed by {who}: {what}": "Dernière correction par {who} : {what}",
    "Last fixed: {what}": "Dernière correction : {what}",
    "Moved to this team by {who} from {rest}.": "Déplacé vers cette équipe par {who}, depuis {rest}.",
    "Moved to this team.": "Déplacé vers cette équipe.",
    "Moved to this team by {who}.": "Déplacé vers cette équipe par {who}.",
    "fixed": "corrigé", "restarted": "redémarré", "scaled": "capacité ajustée",
    "config change": "changement de configuration", "rollback": "retour arrière",
    "upstream": "cause externe", "false positive": "faux positif", "no action": "aucune action",
    "other": "autre",

    # Email about an incident
    "FIRING": "DÉCLENCHÉ", "STILL FIRING": "TOUJOURS EN COURS", "RESOLVED": "RÉSOLU", "TEST": "TEST",
    "Incident #{n}: {title}": "Incident #{n} : {title}",
    "Status: {status}": "État : {status}",
    "triggered##incident": "déclenché", "acknowledged##incident": "pris en charge",
    "resolved##incident": "résolu",
    "firing##alert": "déclenchée", "acknowledged##alert": "prise en charge", "resolved##alert": "résolue",
    "Acknowledged by {who}": "Pris en charge par {who}",
    "Open in Shorthop: {url}": "Ouvrir dans Shorthop : {url}",
    "Alerts ({open} open of {total}):": "Alertes ouvertes : {open} sur {total}",
    "runbook: {url}": "runbook : {url}",
    "…and {n} more": "… et {n} de plus",

    # Other email
    "[ON CALL] You are now on call for {schedule}": "[ASTREINTE] Vous êtes maintenant d'astreinte : {schedule}",
    "You are on call for {schedule}.": "Vous êtes d'astreinte : {schedule}.",
    "You are on call for {schedule} until {when} ({zone}).":
        "Vous êtes d'astreinte : {schedule}, jusqu'au {when} ({zone}).",
    "Schedule: {url}": "Planning : {url}",
    "[TEST] Shorthop email settings": "[TEST] Réglages e-mail de Shorthop",
    "This is a test from Shorthop, sent by {who}.\nIf you can read it, Shorthop can send email.":
        "Ceci est un test de Shorthop, envoyé par {who}.\nSi vous pouvez le lire, Shorthop peut envoyer des e-mails.",
    "[TEST] Shorthop channel {name}": "[TEST] Canal Shorthop {name}",
    "A test from Shorthop for channel '{name}'.\nSent by {who}.":
        "Un test de Shorthop pour le canal « {name} ».\nEnvoyé par {who}.",
    "{name}'s phone \"{phone}\"": "Le téléphone de {name}, « {phone} »,",
    "A phone, \"{phone}\",": "Un téléphone, « {phone} »,",
    "[Shorthop] {phone} will stop receiving pages on {date}":
        "[Shorthop] {phone} ne recevra plus de notifications à partir du {date}",
    "[Shorthop] {phone} will stop receiving pages soon":
        "[Shorthop] {phone} ne recevra bientôt plus de notifications",
    "{whose} has not been used with Shorthop for a month.":
        "{whose} n'a pas été utilisé avec Shorthop depuis un mois.",
    "Unless the Shorthop app is opened on it, it is signed out of the push relay on {date} and stops "
    "receiving pages. Opening the app once is enough.":
        "Si l'application Shorthop n'y est pas ouverte, il sera déconnecté du relais le {date} et ne "
        "recevra plus de notifications. Il suffit d'ouvrir l'application une fois.",
    "Unless the Shorthop app is opened on it, it is soon signed out of the push relay and stops "
    "receiving pages. Opening the app once is enough.":
        "Si l'application Shorthop n'y est pas ouverte, il sera bientôt déconnecté du relais et ne "
        "recevra plus de notifications. Il suffit d'ouvrir l'application une fois.",
    "If the phone is no longer used, unpair it in Shorthop (My account → Phones) to free its seat now.":
        "Si ce téléphone ne sert plus, dissociez-le dans Shorthop (Mon compte → Téléphones) pour libérer "
        "sa place dès maintenant.",
    "[Shorthop] {phone} was signed out and no longer receives pages":
        "[Shorthop] {phone} a été déconnecté et ne reçoit plus de notifications",
    "{whose} no longer has the Shorthop app (or its notifications were reset), so it was signed out of "
    "the push relay.":
        "{whose} n'a plus l'application Shorthop (ou ses notifications ont été réinitialisées) : il a été "
        "déconnecté du relais.",
    "{whose} was signed out on the push relay's account page.":
        "{whose} a été déconnecté depuis la page du compte du relais.",
    "{whose} went unused for two months and was signed out of the push relay.":
        "{whose} n'a pas servi pendant deux mois et a été déconnecté du relais.",
    "It receives no pages until the Shorthop app is opened on it again.":
        "Il ne recevra aucune notification tant que l'application Shorthop n'y sera pas rouverte.",

    # Test messages
    "Test from Shorthop": "Test de Shorthop",
    "Test from Shorthop channel {name}": "Test du canal Shorthop {name}",
    "This is a test for {name}.": "Ceci est un test pour {name}.",
    "If you can read this, Shorthop can text you.":
        "Si vous pouvez lire ceci, Shorthop peut vous envoyer des SMS.",
    "If you can hear this, Shorthop can call you.": "Si vous entendez ceci, Shorthop peut vous appeler.",
    ":wave: A test from Shorthop — this is where its incidents will appear.":
        ":wave: Un test de Shorthop : c'est ici que ses incidents apparaîtront.",
    "Sent by {who}": "Envoyé par {who}",
    ":wave: A test from Shorthop channel *{name}*, sent by {who}. Incidents routed here will appear like "
    "this, with buttons to act on them.":
        ":wave: Un test du canal Shorthop *{name}*, envoyé par {who}. Les incidents dirigés ici "
        "apparaîtront ainsi, avec des boutons pour agir.",

    # The Slack message
    "Triggered": "Déclenché", "Acknowledged": "Pris en charge", "Resolved": "Résolu",
    "Resolved by {who}": "Résolu par {who}",
    "{level} (set by hand)": "{level} (fixé à la main)",
    "team {name}": "équipe {name}", "no team": "sans équipe",
    "{open} of {total} alert(s) open": "alertes ouvertes : {open} sur {total}",
    "opened {when}": "ouvert {when}",
    "next escalation {when}": "prochaine escalade {when}",
    "Silenced until {when} by {who} — nothing is sent and escalation is on hold":
        "En silence jusqu'à : {when}, par {who}. Rien n'est envoyé et l'escalade est en pause",
    "Silenced until {when} by {who} — if it flaps back, nobody is paged":
        "En silence jusqu'à : {when}, par {who}. S'il se redéclenche, personne n'est prévenu",
    "Moved by {who} from {rest}": "Déplacé par {who}, depuis {rest}",
    "Moved by {who}": "Déplacé par {who}",
    "(resolved)##alert": "(résolue)",
    "runbook": "runbook",
    "Runbook — {title}": "Runbook : {title}",
    "What fixed it?": "Qu'est-ce qui l'a corrigé ?", "What fixed it?##title": "Ce qui l'a corrigé",
    "Add note": "Ajouter une note", "Add note…": "Ajouter une note…",
    "End silence": "Mettre fin au silence", "Silence…": "Mettre en silence…",
    "Open in Shorthop": "Ouvrir dans Shorthop",
    "Acknowledge": "Prendre en charge", "Resolve…": "Résoudre…", "Level": "Niveau",
    "Move team…": "Changer d'équipe…", "Escalate now": "Escalader maintenant",
    "Add responder…": "Ajouter un intervenant…",
    ":bell: You are paged about this incident": ":bell: Cet incident a besoin de vous",
    ":rotating_light: Still not acknowledged — you are paged again":
        ":rotating_light: Toujours pas pris en charge : nouvelle notification",

    # Slack threads: what happened
    "{line}: {note}": "{line} : {note}",
    ":white_check_mark: Acknowledged by {who}": ":white_check_mark: Pris en charge par {who}",
    ":arrow_right: Moved by {who}: {change}; {outcome}": ":arrow_right: Déplacé par {who} : {change} ; {outcome}",
    "paging the new team now": "la nouvelle équipe est prévenue",
    "still acknowledged, nobody paged": "toujours pris en charge, personne n'est prévenu",
    "{line}; {n} queued pages to the old team cancelled": (
        "{line} ; {n} notification en attente pour l'ancienne équipe annulée",
        "{line} ; {n} notifications en attente pour l'ancienne équipe annulées"),
    ":wrench: What fixed it ({who}): {what}": ":wrench: Ce qui l'a corrigé ({who}) : {what}",
    ":label: Level set by {who}: {old} → {new}": ":label: Niveau fixé par {who} : {old} → {new}",
    "no level": "sans niveau", "no severity": "sans gravité",
    ":sos: {who} added responder {added}": ":sos: {who} a ajouté un intervenant : {added}",
    "on call for {schedule}": "d'astreinte ({schedule})",
    ":robot_face: Suggestion from {who} (unverified): {text}":
        ":robot_face: Suggestion de {who} (non vérifiée) : {text}",
    ":zzz: Silenced for {span} by {who}": ":zzz: Mis en silence pour {span} par {who}",
    ":zzz: Alert {alert} silenced for {span} by {who}": ":zzz: Alerte {alert} mise en silence pour {span} par {who}",
    ":bell: Silence ended by {who}": ":bell: Silence levé par {who}",
    ":bell: Silence on alert {alert} ended by {who}": ":bell: Silence sur l'alerte {alert} levé par {who}",
    "{n} days": ("{n} jour", "{n} jours"),
    ":large_green_circle: Resolved by {who}": ":large_green_circle: Résolu par {who}",
    ":large_green_circle: Resolved — every alert cleared":
        ":large_green_circle: Résolu : toutes les alertes ont pris fin",
    ":rotating_light: Escalated — step {n}: {who}": ":rotating_light: Escalade, étape {n} : {who}",
    "nobody reachable": "personne de joignable",
    ":warning: Could not reach {who} by phone — {did}": ":warning: {who} : injoignable par téléphone, {did}",
    "sending their delayed pages now": "les notifications prévues plus tard partent maintenant",
    "they were told another way": "déjà prévenu par un autre moyen",
    "and email failed too": "et l'e-mail a échoué aussi",
    "emailing them instead": "un e-mail est envoyé à la place",
    "texting them instead": "un SMS est envoyé à la place",
    "{did}, and texting them": "{did}, ainsi qu'un SMS",
    ":sparkles: Part of a burst of {n} incidents — triage is on #{number}":
        ":sparkles: Fait partie d'une série de {n} incidents : l'analyse est sur #{number}",
    ":sparkles: Part of a burst of {n} incidents — triage is on #{number} (owned by {team})":
        ":sparkles: Fait partie d'une série de {n} incidents : l'analyse est sur #{number} (équipe {team})",

    # Slack forms (a form's title and its button hold 24 characters)
    "Cancel": "Annuler", "Save": "Enregistrer", "Choose…": "Choisir…",
    "Resolve incident": "Résoudre l'incident", "Resolve": "Résoudre",
    "What kind of fix": "Type de correction", "What fixed it": "Ce qui l'a corrigé",
    "The next person paged for this alert sees it. Worth two sentences.":
        "La prochaine personne prévenue pour cette alerte le verra. Deux phrases suffisent.",
    "Move to another team": "Changer d'équipe", "Move": "Déplacer",
    "Team": "Équipe", "Choose a team": "Choisir une équipe",
    "Escalation policy": "Politique d'escalade", "The team's own": "Celle de l'équipe",
    "Empty = the team's default policy, or its only one.":
        "Vide = la politique par défaut de l'équipe, ou la seule qu'elle ait.",
    "Why": "Pourquoi", "Paging": "Notifications",
    "Page the new team now (even if acknowledged)":
        "Prévenir la nouvelle équipe maintenant (même si pris en charge)",
    "Add a responder": "Ajouter un intervenant", "Page them": "Prévenir",
    "A person": "Une personne", "Choose someone": "Choisir quelqu'un",
    "…or whoever is on call": "… ou la personne d'astreinte", "Choose a schedule": "Choisir un planning",
    "Why (in the page)": "Pourquoi (dans la notification)",
    "Silence incident": "Mettre en silence", "Silence": "Mettre en silence",
    "For": "Pendant", "How long": "Durée",
    "{n} minutes": ("{n} minute", "{n} minutes"), "{n} hours": ("{n} heure", "{n} heures"),
    "{n} weeks": ("{n} semaine", "{n} semaines"),
    "The next person needs to know why this is quiet.":
        "La prochaine personne doit savoir pourquoi c'est silencieux.",
    "Silences alerts matching `{labels}` — nothing is sent while it lasts, escalation holds and resumes "
    "when the silence ends.":
        "Met en silence les alertes correspondant à `{labels}` : rien n'est envoyé pendant ce temps, "
        "l'escalade est en pause et reprend à la fin du silence.",
    "(nothing to silence on)": "(rien à mettre en silence)",
    "Add a note": "Ajouter une note", "Add": "Ajouter", "Note": "Note",
    "Goes on the incident's timeline in Shorthop and into this thread.":
        "S'ajoute à la chronologie de l'incident dans Shorthop et à ce fil.",
    "Choose one person or one schedule": "Choisissez une personne ou un planning",

    # The slash command
    "*{cmd}* — Shorthop in Slack": "*{cmd}* : Shorthop dans Slack",
    "• `{cmd} oncall [schedule]` — who is on call now": "• `{cmd} oncall [planning]` : qui est d'astreinte",
    "• `{cmd} ping techops [P2] what you need` — open an incident for a team and page them now":
        "• `{cmd} ping techops [P2] votre besoin` : ouvrir un incident pour une équipe et la prévenir",
    "• `{cmd} incidents` — open incidents": "• `{cmd} incidents` : incidents ouverts",
    "• `{cmd} show 42` — post incident #42 here, with its buttons":
        "• `{cmd} show 42` : publier l'incident #42 ici, avec ses boutons",
    "• `{cmd} ack 42` · `resolve 42 [what fixed it]` · `level 42 P1` · `escalate 42` · `silence 42 2h` "
    "(up to {days}d) · `unsilence 42` · `note 42 text`":
        "• `{cmd} ack 42` · `resolve 42 [ce qui l'a corrigé]` · `level 42 P1` · `escalate 42` · "
        "`silence 42 2h` ({days}d au plus) · `unsilence 42` · `note 42 texte`",
    "No schedule matches.": "Aucun planning ne correspond.", "No schedules yet.": "Aucun planning.",
    "nobody": "personne",
    "• *{schedule}*: {who}": "• *{schedule}* : {who}",
    "• *{schedule}*: {who} until {when}": "• *{schedule}* : {who} jusqu'à : {when}",
    ":large_green_circle: No open incidents.": ":large_green_circle: Aucun incident ouvert.",
    "acked by {who}": "pris en charge par {who}",
    "(no teams yet)": "(aucune équipe)",
    "Which team? `{cmd} ping <team> [level] what you need` — teams: {teams}":
        "Quelle équipe ? `{cmd} ping <équipe> [niveau] votre besoin`. Équipes : {teams}",
    "No team `{name}` — teams: {teams}": "Pas d'équipe `{name}`. Équipes : {teams}",
    "Say what you need: `{cmd} ping {team} the database is down`":
        "Dites ce qu'il vous faut : `{cmd} ping {team} la base de données est en panne`",
    "You already asked: incident {link} is {status}. Nobody was paged again — send a new `{cmd} ping` if "
    "you need them again.":
        "Vous l'avez déjà demandé : l'incident {link} est {status}. Personne n'a été prévenu de nouveau. "
        "Envoyez un nouveau `{cmd} ping` si vous en avez encore besoin.",
    ":sos: Paging *{team}* now ({level}) — incident {link}.":
        ":sos: L'équipe *{team}* est prévenue ({level}) : incident {link}.",
    "(Could not post it in this channel — invite the app here to follow it in the channel.)":
        "(Impossible de le publier dans ce canal : invitez-y l'application pour le suivre ici.)",
    "*Nobody is paged yet.* Which of {team}'s policies should page them?":
        "*Personne n'est encore prévenu.* Quelle politique de l'équipe {team} utiliser ?",
    "Make one of them the team's default (Shorthop → Escalation) and this is not asked again.":
        "Choisissez-en une par défaut pour l'équipe (Shorthop → Escalade) et cette question ne sera plus posée.",
    "#{n} is already in this channel — it was redrawn.": "#{n} est déjà dans ce canal ; il a été mis à jour.",
    "Posted.": "Publié.",
    "Which level? {levels}": "Quel niveau ? {levels}",
    "For how long? e.g. `{verb} 42 30m`, `{verb} 42 2h` or `{verb} 42 3d`":
        "Pour combien de temps ? Par ex. `{verb} 42 30m`, `{verb} 42 2h` ou `{verb} 42 3d`",
    "#{n} acknowledged.": "#{n} pris en charge.",
    "#{n} resolved.": "#{n} résolu.",
    "#{n} set to {level}.": "#{n} : niveau {level}.",
    "#{n} escalated — the next step runs now.": "#{n} escaladé : l'étape suivante s'exécute maintenant.",
    "#{n} silenced for {span}.": "#{n} mis en silence pour {span}.",
    "#{n} no longer silenced — escalation picks up where it was.":
        "#{n} n'est plus en silence : l'escalade reprend où elle en était.",
    "#{n} noted.": "#{n} : note ajoutée.",

    # Errors: people, teams, integrations
    "phone: your rules text or call you, which needs the number with its country code (e.g. +46 70 123 "
    "45 67). Remove those rules first to clear it.":
        "téléphone : vos règles vous envoient un SMS ou vous appellent, ce qui demande le numéro avec "
        "l'indicatif du pays (par ex. +46 70 123 45 67). Pour l'effacer, retirez d'abord ces règles.",
    "a text or call needs your phone number with its country code (My account → Profile, e.g. +46 70 123 "
    "45 67)":
        "un SMS ou un appel demande votre numéro de téléphone avec l'indicatif du pays (Mon compte → "
        "Profil, par ex. +46 70 123 45 67)",
    "a user with that email already exists": "un utilisateur avec cet e-mail existe déjà",
    "you cannot disable or demote yourself":
        "vous ne pouvez ni vous désactiver ni réduire votre propre rôle",
    "a team with that slug already exists": "une équipe avec ce slug existe déjà",
    "only an owner of this team (or config:write) may change it":
        "seul un propriétaire de cette équipe (ou config:write) peut la modifier",
    "not a member of this team": "pas membre de cette équipe",
    "your role does not include: {names}": "votre rôle ne comprend pas : {names}",
    "token not found": "jeton introuvable",
    "the built-in integration cannot be changed":
        "l'intégration interne de Shorthop ne peut pas être modifiée",
    "an integration with that name already exists": "une intégration avec ce nom existe déjà",
    "the built-in integration cannot be deleted":
        "l'intégration interne de Shorthop ne peut pas être supprimée",
    "only a messages integration has allowed channels":
        "seule une intégration de messages a des canaux autorisés",
    "a messages integration needs at least one allowed channel":
        "une intégration de messages demande au moins un canal autorisé",
    "channel {cid} not found": "canal {cid} introuvable",
    "channel {name} is a {kind} channel; messages go to email, Slack or webhook channels":
        "le canal {name} est de type {kind} ; les messages vont vers des canaux e-mail, Slack ou webhook",
    "only a prometheus integration can be compared with a Prometheus":
        "seule une intégration prometheus peut être comparée à un Prometheus",
    "set a Prometheus URL on this integration first":
        "définissez d'abord une URL Prometheus sur cette intégration",
    "the built-in integration has no token to rotate":
        "l'intégration interne de Shorthop n'a pas de jeton à renouveler",
    "timezone: '{tz}' is not a time zone (e.g. Europe/Stockholm)":
        "fuseau horaire : « {tz} » n'est pas un fuseau horaire (par ex. Europe/Stockholm)",
    "phone: digits, spaces and an optional leading + (e.g. +46 70 123 45 67)":
        "téléphone : des chiffres, des espaces et un + facultatif au début (par ex. +46 70 123 45 67)",
    "phone: check the number, {why}": "téléphone : vérifiez le numéro, {why}",

    # Errors: alerts, silences, calendar links
    "alert not found": "alerte introuvable",
    "this alert is already resolved": "cette alerte est déjà résolue",
    "unknown category; use one of: {names}": "catégorie inconnue ; utilisez l'une de celles-ci : {names}",
    "note is empty": "la note est vide",
    "kind must be one of {names}": "kind doit être l'une de ces valeurs : {names}",
    "ends_at is in the past": "ends_at est dans le passé",
    "a silence may last at most {cap}": "un silence peut durer au plus {cap}",
    "this alert has no labels to silence on — make a silence on the Silences page":
        "cette alerte n'a aucun label à mettre en silence ; créez un silence sur la page Silences",
    "silence for 1 minute to {max} days": "un silence dure de 1 minute à {max} jours",
    "this is not silenced": "rien n'est en silence ici",
    "silence not found": "silence introuvable",
    "label filter '{item}' must be key=value":
        "le filtre de labels « {item} » doit être de la forme clé=valeur",
    "requires the '{scope}' scope": "nécessite le droit « {scope} »",
    "unknown scope(s): {names}. Valid: {valid}": "droits inconnus : {names}. Valides : {valid}",
    "calendar link not found": "lien de calendrier introuvable",
    "schedule not found": "planning introuvable",
    "at most {max} calendar links — revoke one you no longer use":
        "au plus {max} liens de calendrier ; révoquez-en un qui ne vous sert plus",
    "schedule_id: that schedule does not exist": "schedule_id : ce planning n'existe pas",

    # Errors: own rules, and why a page was not sent
    "at least one rule — otherwise nobody can reach you":
        "au moins une règle, sinon personne ne peut vous joindre",
    "at most {max} rules": "au plus {max} règles",
    "rule #{n} must be an object": "règle {n} : doit être un objet",
    "rule #{n}: method must be one of {names}":
        "règle {n} : method doit être l'une de ces valeurs : {names}",
    "rule #{n}: delay_minutes must be a number": "règle {n} : delay_minutes doit être un nombre",
    "rule #{n}: delay must be 0–{max} minutes":
        "règle {n} : le délai doit être compris entre 0 et {max} minutes",
    "rule #{n}: severities must be a list of names, or omitted for all":
        "règle {n} : severities doit être une liste de noms, ou être omis pour toutes les gravités",
    "email is not configured (Settings → Email: server and From address)":
        "l'e-mail n'est pas configuré (Paramètres → E-mail : serveur et adresse d'expédition)",
    "SMTP: {kind}: {value}": "SMTP : {kind} : {value}",
    "the webhook URL": "l'URL du webhook",
    "{what} is not an http(s) URL": "{what} n'est pas une URL http(s)",
    "{host} does not resolve": "l'hôte {host} est introuvable dans le DNS",
    "{host} points at a private or internal address — add it to WEBHOOK_PRIVATE_HOSTS (Settings) if that "
    "is intended":
        "{host} pointe vers une adresse privée ou interne ; ajoutez-le à WEBHOOK_PRIVATE_HOSTS "
        "(Paramètres) si c'est voulu",
    "unknown placeholder {{{{{key}}}}} — for an alert label use {{{{labels.{key}}}}}":
        "variable inconnue {{{{{key}}}}} ; pour un label d'alerte, utilisez {{{{labels.{key}}}}}",
    "the body template does not render to valid JSON ({why})":
        "le modèle du corps ne produit pas du JSON valide ({why})",
    "unsupported method {method}": "méthode {method} non prise en charge",
    "could not reach the webhook ({kind})": "impossible de joindre le webhook ({kind})",
    "webhook answered HTTP {code}: {detail}": "le webhook a répondu HTTP {code} : {detail}",
    "webhook answered HTTP {code}": "le webhook a répondu HTTP {code}",
    "that phone is unpaired or has no push token": "ce téléphone est dissocié ou n'a pas de jeton push",
    "could not reach Expo push ({kind})": "impossible de joindre Expo push ({kind})",
    "Expo push answered HTTP {code}": "Expo push a répondu HTTP {code}",
    "Expo push: {err}": "Expo push : {err}",
    "signed out of the push relay": "déconnecté du relais push",
    "this phone was refused": "ce téléphone a été refusé",
    "push relay: {value}": "relais push : {value}",
    "this phone is not registered": "ce téléphone n'est pas enregistré",
    "push relay: {why}": "relais push : {why}",
    "Expo push: DeviceNotRegistered": "Expo push : DeviceNotRegistered",
    "no reason given": "aucune raison donnée",
    "push relay: the phone was signed out ({value}); it is signed in again on the next attempt":
        "relais push : le téléphone a été déconnecté ({value}) ; il sera reconnecté à la prochaine "
        "tentative",
    "that person no longer has an account here": "cette personne n'a plus de compte ici",
    "{hour} texts went there in the last hour already":
        "déjà {hour} SMS envoyés à ce numéro au cours de la dernière heure",
    "unknown kind {kind}": "type inconnu : {kind}",
    "silenced until {until} by {who}": "en silence jusqu'à : {until}, par {who}",
    "gone##incident": "supprimé",
    "{state} by {who} before this delayed page was due":
        "{state} par {who} avant l'heure prévue de cette notification",
    "{state} before this delayed page was due": "{state} avant l'heure prévue de cette notification",
    "the channel does not send '{event}' events": "le canal n'envoie pas les événements « {event} »",

    # Errors: phones, label rules
    "too many pairing attempts — wait a few minutes":
        "trop de tentatives d'association ; attendez quelques minutes",
    "that code is wrong, used or expired — make a new one on the web":
        "ce code est faux, déjà utilisé ou expiré ; créez-en un nouveau sur le web",
    "device not found": "appareil introuvable",
    "not an Expo push token": "ce n'est pas un jeton push Expo",
    "no control characters": "pas de caractères de contrôle",
    "not a channel id": "ce n'est pas un identifiant de canal",
    "only a paired phone can do this": "seul un téléphone associé peut faire cela",
    "a phone cannot pair another phone": "un téléphone ne peut pas en associer un autre",
    "not evaluated — an earlier rule has 'stop'": "non évaluée : une règle précédente a « stop »",
    "text pattern longer than {max} characters": "motif de texte de plus de {max} caractères",
    "text pattern is not a valid regex: {why}": "le motif de texte n'est pas une regex valide : {why}",
    "text field '{text_field}' is not a valid annotation name":
        "champ de texte : « {text_field} » n'est pas un nom d'annotation valide",
    "set_labels: at least one label to set": "set_labels : au moins un label à définir",
    "set_labels: at most {max}": "set_labels : au plus {max}",
    "set_labels: '{k}' is not a valid label name": "set_labels : « {k} » n'est pas un nom de label valide",
    "set_labels: '{k}' cannot be changed by a rule":
        "set_labels : « {k} » ne peut pas être modifié par une règle",
    "set_labels: the value of '{k}' is too long or has a line break":
        "set_labels : la valeur de « {k} » est trop longue ou contient un saut de ligne",

    # Errors: incidents
    "team {name} has no escalation policies — choose which one pages them":
        "l'équipe {name} n'a aucune politique d'escalade ; choisissez celle qui la prévient",
    "team {name} has {value} escalation policies — choose which one pages them":
        "l'équipe {name} a {value} politiques d'escalade ; choisissez celle qui la prévient",
    "the incident is already with that team and policy":
        "l'incident est déjà dans cette équipe avec cette politique",
    "{kind} — {what}": "{kind} : {what}",
    "it is acknowledged, so nobody is being paged — add a responder or move it to another team instead":
        "il est pris en charge, donc personne n'est prévenu ; ajoutez plutôt un intervenant ou "
        "déplacez-le vers une autre équipe",
    "its escalation policy has no further steps — add a responder instead":
        "sa politique d'escalade n'a plus d'étape ; ajoutez plutôt un intervenant",
    "this incident is already resolved": "cet incident est déjà résolu",
    "name one person or one schedule": "indiquez une personne ou un planning",
    "that person does not exist or is disabled": "cette personne n'existe pas ou est désactivée",
    "that schedule does not exist": "ce planning n'existe pas",
    "{who} cannot be reached — no email, phone or Slack to page":
        "{who} : injoignable, ni e-mail, ni téléphone, ni Slack pour prévenir cette personne",
    "this incident's alerts share no labels to silence on — make a silence on the Silences page":
        "les alertes de cet incident n'ont aucun label commun à mettre en silence ; créez un silence sur "
        "la page Silences",
    "silence for 1 minute to {days} days": "un silence dure de 1 minute à {days} jours",
    "say what you need help with": "dites pour quoi vous avez besoin d'aide",
    "that team does not exist": "cette équipe n'existe pas",
    "that escalation policy does not exist": "cette politique d'escalade n'existe pas",
    "team {name} has no escalation policy — give it one (Escalation), so Shorthop knows who to page":
        "l'équipe {name} n'a pas de politique d'escalade ; donnez-lui-en une (Escalade), pour que "
        "Shorthop sache qui prévenir",
    "team {name} is paged by {value} escalation policies ({names}) — choose which one":
        "l'équipe {name} est prévenue par {value} politiques d'escalade ({names}) ; choisissez laquelle",
    "unknown level {level}; use one of: {names}":
        "niveau inconnu {level} ; utilisez l'un de ceux-ci : {names}",

    # Who a step reaches
    "channel {name}": "canal {name}",
    "user {email}": "utilisateur {email}",
    "on call##target": "d'astreinte",
    "team##target": "équipe",
    "call##target": "appel",
    "text##target": "SMS",
    "after {n} min": "après {n} min",
    "added by {actor}": "ajout par {actor}",

    # Errors: Jira
    "the account may not do this": "le compte n'a pas le droit de faire cela",
    "the email/token was refused": "l'e-mail ou le jeton a été refusé",
    "not found (site, project or issue)": "introuvable (site, projet ou ticket)",
    "Jira answered HTTP {code}": "Jira a répondu HTTP {code}",
    "{msg} — {hint}": "{msg} : {hint}",
    "{msg}: {detail}": "{msg} : {detail}",
    "{key} has no transition named '{done_transition}' from its current status (available: {names})":
        "{key} n'a pas de transition nommée « {done_transition} » depuis son état actuel (disponibles : "
        "{names})",
    "Jira created an issue but did not say its key": "Jira a créé un ticket mais n'a pas donné sa clé",
    "project {value} has no issue type '{wanted}' (it has: {names})":
        "le projet {value} n'a pas de type de ticket « {wanted} » (il a : {names})",
    "the channel was deleted or disabled": "le canal a été supprimé ou désactivé",
    "config.site: your Jira's address, e.g. https://acme.atlassian.net":
        "config.site : l'adresse de votre Jira, par ex. https://acme.atlassian.net",
    "config.site: the site's address only, not a board or issue link":
        "config.site : seulement l'adresse du site, pas un lien vers un tableau ou un ticket",
    "the Jira site": "le site Jira",
    "config.site: {why}": "config.site : {why}",
    "config.email: the Atlassian account's email (Jira Cloud), or empty for a Data Center personal "
    "access token":
        "config.email : l'e-mail du compte Atlassian (Jira Cloud), ou vide pour un jeton d'accès "
        "personnel Data Center",
    "config.api_token: there is no stored token to keep":
        "config.api_token : aucun jeton enregistré à conserver",
    "config.api_token: an Atlassian API token (Cloud) or personal access token (Data Center)":
        "config.api_token : un jeton d'API Atlassian (Cloud) ou un jeton d'accès personnel (Data Center)",
    "config.project_key: the project's key, e.g. OPS": "config.project_key : la clé du projet, par ex. OPS",
    "config.labels: up to 10 labels, without spaces": "config.labels : jusqu'à 10 labels, sans espaces",
    "the channel has no API token": "le canal n'a pas de jeton d'API",
    "could not reach Jira ({kind})": "impossible de joindre Jira ({kind})",

    # Errors: levels, the model, matchers, MCP
    "at least one level": "au moins un niveau",
    "at most {max} levels": "au plus {max} niveaux",
    "level #{n} must be an object": "niveau {n} : doit être un objet",
    "level #{n}: a short name — letters, digits, . _ - (e.g. P1, SEV2)":
        "niveau {n} : un nom court, avec des lettres, des chiffres, . _ - (par ex. P1, SEV2)",
    "level {name} is listed twice": "le niveau {name} figure deux fois",
    "level {name}: the severity it maps to (e.g. critical, warning)":
        "niveau {name} : la gravité à laquelle il correspond (par ex. critical, warning)",
    "the model provider refused the API key": "le fournisseur du modèle a refusé la clé d'API",
    "the API key may not use this model": "la clé d'API n'a pas le droit d'utiliser ce modèle",
    "unknown model {model}": "modèle inconnu : {model}",
    "the model provider rejected the request: {why}":
        "le fournisseur du modèle a rejeté la requête : {why}",
    "rate limited by the model provider": "limite de débit atteinte chez le fournisseur du modèle",
    "model provider error {code}": "erreur {code} du fournisseur du modèle",
    "could not reach the model provider": "impossible de joindre le fournisseur du modèle",
    "an OpenAI-compatible profile needs a base URL":
        "un profil compatible OpenAI a besoin d'une URL de base",
    "an OpenAI-compatible profile needs a model name":
        "un profil compatible OpenAI a besoin d'un nom de modèle",
    "could not reach the model ({kind})": "impossible de joindre le modèle ({kind})",
    "the model endpoint refused the API key": "le point d'accès du modèle a refusé la clé d'API",
    "model endpoint error {code}": "erreur {code} du point d'accès du modèle",
    "the model endpoint rejected the request ({code}): {value}":
        "le point d'accès du modèle a rejeté la requête ({code}) : {value}",
    "the model endpoint answered something that is not a chat completion":
        "la réponse du point d'accès du modèle n'est pas une complétion de chat",
    "unknown model provider {provider}": "fournisseur de modèle inconnu : {provider}",
    "no API key on the triage profile": "pas de clé d'API sur le profil de triage",
    "matchers must be a list": "matchers doit être une liste",
    "at least one matcher is required": "il faut au moins une condition",
    "at most {max} matchers": "au plus {max} conditions",
    "matcher #{n} must be an object": "condition {n} : doit être un objet",
    "matcher #{n}: '{name}' is not a valid label name":
        "condition {n} : « {name} » n'est pas un nom de label valide",
    "matcher #{n}: regex longer than {max} chars": "condition {n} : regex de plus de {max} caractères",
    "matcher #{n}: invalid regex: {why}": "condition {n} : regex non valide : {why}",
    "at least one matcher must require a label value (e.g. alertname=\"X\"); this set would match every "
    "alert":
        "au moins une condition doit exiger une valeur de label (par ex. alertname=\"X\") ; cet ensemble "
        "correspondrait à toutes les alertes",
    "{name}: no answer within {timeout}s": "{name} : pas de réponse en {timeout}\u00a0s",
    "{name}: could not reach the server ({kind})": "{name} : impossible de joindre le serveur ({kind})",
    "{name}: refused ({code}) — check its credential":
        "{name} : refusé ({code}) ; vérifiez ses identifiants",
    "{name}: HTTP {code} for {method}": "{name} : HTTP {code} pour {method}",
    "{name}: {value}": "{name} : {value}",
    "the server's stream ended without an answer": "le flux du serveur s'est terminé sans réponse",
    "the server's answer is not JSON-RPC": "la réponse du serveur n'est pas du JSON-RPC",
    "the server's answer is not JSON": "la réponse du serveur n'est pas du JSON",

    # Errors: messages and deliveries
    "message not found": "message introuvable",
    "the attachments are no longer stored": "les pièces jointes ne sont plus conservées",
    "delivery not found": "envoi introuvable",
    "pending##delivery": "en attente",
    "sent##delivery": "envoyé",
    "only a failed delivery can be retried; this one is {status}":
        "seul un envoi échoué peut être relancé ; celui-ci est à l'état {status}",
    "the channel is disabled": "le canal est désactivé",
    "unexpected error — see Shorthop's logs": "erreur inattendue ; consultez les journaux de Shorthop",
    "one line only": "une seule ligne",

    # Errors: signing in
    "Could not reach the sign-in provider. Use the password sign-in below, or try again shortly.":
        "Impossible de joindre le fournisseur de connexion. Utilisez la connexion par mot de passe "
        "ci-dessous, ou réessayez dans un instant.",
    "Single sign-on is not configured.": "L'authentification unique n'est pas configurée.",
    "Sign-in was cancelled.": "La connexion a été annulée.",
    "Sign-in could not be verified (the request did not match this browser session). Please try again.":
        "La connexion n'a pas pu être vérifiée (la requête ne correspondait pas à cette session du "
        "navigateur). Veuillez réessayer.",
    "The sign-in provider did not return an authorization code.":
        "Le fournisseur de connexion n'a pas renvoyé de code d'autorisation.",
    "Sign-in could not be verified. Please try again.":
        "La connexion n'a pas pu être vérifiée. Veuillez réessayer.",
    "That account's email address is not verified.": "L'adresse e-mail de ce compte n'est pas vérifiée.",
    "The sign-in provider did not return an email address.":
        "Le fournisseur de connexion n'a pas renvoyé d'adresse e-mail.",
    "That email domain may not sign in to Shorthop.":
        "Ce domaine d'e-mail n'est pas autorisé à se connecter à Shorthop.",
    "Could not reach the sign-in provider to complete sign-in.":
        "Impossible de joindre le fournisseur de connexion pour terminer la connexion.",
    "The sign-in provider rejected the sign-in attempt.":
        "Le fournisseur de connexion a rejeté la tentative de connexion.",
    "The sign-in provider's response was incomplete.":
        "La réponse du fournisseur de connexion était incomplète.",
    "Could not verify the sign-in provider's response.":
        "Impossible de vérifier la réponse du fournisseur de connexion.",

    # Errors: schedules, routes, escalation policies
    "a schedule needs at least one layer": "un planning a besoin d'au moins une couche",
    "at most 10 layers": "au plus 10 couches",
    "layer #{n} must be an object": "couche {n} : doit être un objet",
    "layer #{n}: 1–50 people": "couche {n} : de 1 à 50 personnes",
    "layer #{n}: rotation_hours must be a number": "couche {n} : rotation_hours doit être un nombre",
    "layer #{n}: rotation between 1 hour and 4 weeks":
        "couche {n} : une rotation entre 1 heure et 4 semaines",
    "layer #{n}: start must be a local date-time like 2026-10-19T09:00":
        "couche {n} : start doit être une date et heure locale comme 2026-10-19T09:00",
    "layer #{n}: restriction needs start and end as HH:MM":
        "couche {n} : la restriction a besoin de start et end au format HH:MM",
    "layer #{n}: restriction days are 0 (Monday) … 6 (Sunday)":
        "couche {n} : les jours de la restriction vont de 0 (lundi) à 6 (dimanche)",
    "ids must list every label rule exactly once":
        "ids doit contenir chaque règle de labels exactement une fois",
    "group_by: not label names: {names}": "group_by : ce ne sont pas des noms de labels : {names}",
    "ids must list every route exactly once": "ids doit contenir chaque route exactement une fois",
    "a policy needs at least one step": "une politique a besoin d'au moins une étape",
    "at most {max} steps": "au plus {max} étapes",
    "step #{n}: delay_minutes must be a number": "étape {n} : delay_minutes doit être un nombre",
    "step #{n}: delay_minutes must be between 0 and 1440":
        "étape {n} : delay_minutes doit être compris entre 0 et 1440",
    "step #{n}: a later step needs a delay, or it is the same step":
        "étape {n} : après la première, une étape a besoin d'un délai, sinon c'est la même étape",
    "step #{n}: needs 1–{max} targets": "étape {n} : il faut de 1 à {max} cibles",
    "step #{n}: target type must be user, team, schedule or channel":
        "étape {n} : le type de cible doit être user, team, schedule ou channel",
    "step #{n}: reach must be one of {names}, or left out":
        "étape {n} : reach doit être l'une de ces valeurs : {names}, ou être omis",
    "choose the team this policy is the default for":
        "choisissez l'équipe dont cette politique est la politique par défaut",
    "{field}: replace the placeholder {value} with your own value":
        "{field} : remplacez l'exemple {value} par votre propre valeur",
    "a policy with that name already exists": "une politique avec ce nom existe déjà",
    "used by route(s): {names} — change them first":
        "utilisé par ces routes : {names} ; modifiez-les d'abord",

    # Errors: channels
    "only an admin can set up or try a phone number channel":
        "seul un administrateur peut configurer ou essayer un canal de type numéro de téléphone",
    "config.number: a number with its country code, e.g. +46 70 123 45 67":
        "config.number : un numéro avec l'indicatif du pays, par ex. +46 70 123 45 67",
    "config.number: check the number, {why}": "config.number : vérifiez le numéro, {why}",
    "config.method: voice or sms": "config.method : voice ou sms",
    "config.channel_id: a Slack channel id (C… or G…) — pick one from the list":
        "config.channel_id : un identifiant de canal Slack (C… ou G…) ; choisissez-en un dans la liste",
    "config.to: 1–20 email addresses": "config.to : de 1 à 20 adresses e-mail",
    "config.to: not email addresses: {names}": "config.to : ce ne sont pas des adresses e-mail : {names}",
    "config.url must be an http(s) URL": "config.url doit être une URL http(s)",
    "config.url: {err}": "config.url : {err}",
    "config.method: one of {names}": "config.method : l'une de ces valeurs : {names}",
    "config.headers: an object of up to 20 name: value pairs":
        "config.headers : un objet de 20 paires nom: valeur au plus",
    "config.headers: '{name}' is not a valid header name":
        "config.headers : « {name} » n'est pas un nom d'en-tête valide",
    "config.headers: '{name}' is set by Shorthop": "config.headers : « {name} » est défini par Shorthop",
    "config.headers: '{name}' has no stored value to keep":
        "config.headers : « {name} » n'a pas de valeur enregistrée à conserver",
    "config.headers: the value of '{name}' is not allowed":
        "config.headers : la valeur de « {name} » n'est pas autorisée",
    "config.body_template: a string of up to 10000 characters":
        "config.body_template : une chaîne de 10000 caractères au plus",
    "config.body_template: {why}": "config.body_template : {why}",
    "config.events: a list of {names}": "config.events : une liste de {names}",
    "a channel's kind cannot change — create a new one":
        "le type d'un canal ne peut pas changer ; créez-en un nouveau",
    "a channel with that name already exists": "un canal avec ce nom existe déjà",
    "used by triage profile(s): {names}": "utilisé par ces profils de triage : {names}",
    "used by messages key(s): {names}": "utilisé par ces clés de messages : {names}",
    "only webhook channels have a signing secret": "seuls les canaux webhook ont un secret de signature",
    "Slack: {why}": "Slack : {why}",
    "Jira: {why}": "Jira : {why}",
    "equal: not label names: {names}": "equal : ce ne sont pas des noms de labels : {names}",

    # Errors: phone providers, Prometheus, the push relay
    "{what} {obj_id} does not exist": "{what} {obj_id} n'existe pas",
    "{label}: must be text": "{label} : doit être du texte",
    "{label}: {why}": "{label} : {why}",
    "still needed: {names}": "il manque encore : {names}",
    "Account SID: needed with an API key (AC…)": "SID du compte : nécessaire avec une clé d'API (AC…)",
    "Texts come from: Twilio does not send texts from Australia (au1). Leave it empty, or use a key from "
    "us1 or ie1":
        "Expéditeur des SMS : Twilio n'envoie pas de SMS depuis l'Australie (au1). Laissez vide, ou "
        "utilisez une clé de us1 ou ie1",
    "it can neither text nor call yet: fill in what texts, or calls, need":
        "il ne peut encore ni envoyer de SMS ni appeler : remplissez ce qu'il faut pour les SMS, ou pour "
        "les appels",
    "no such provider": "ce fournisseur n'existe pas",
    "name: give it a name": "name : donnez-lui un nom",
    "a provider with that name already exists": "un fournisseur avec ce nom existe déjà",
    "at most {max} providers": "au plus {max} fournisseurs",
    "a provider's kind cannot change — add a new one":
        "le type d'un fournisseur ne peut pas changer ; ajoutez-en un nouveau",
    "ids must list every provider exactly once": "ids doit contenir chaque fournisseur exactement une fois",
    "a number with its country code, e.g. +46 70 123 45 67":
        "un numéro avec l'indicatif du pays, par ex. +46 70 123 45 67",
    "check the number, {why}": "vérifiez le numéro, {why}",
    "{why}, or a name of at most 11 letters and digits":
        "{why}, ou un nom de 11 lettres et chiffres au plus",
    "an http(s) URL": "une URL http(s)",
    "the whole private.key file, from -----BEGIN to END-----":
        "le fichier private.key en entier, de -----BEGIN à END-----",
    "letters and digits only, no spaces": "seulement des lettres et des chiffres, sans espaces",
    "an ID like 1a2b3c4d-…": "un identifiant comme 1a2b3c4d-…",
    "the Twilio account SID (AC and 32 characters)": "le SID du compte Twilio (AC et 32 caractères)",
    "https://… to an MP3, WAV or OGG file": "https://… vers un fichier MP3, WAV ou OGG",
    "use an http(s) URL, e.g. http://prometheus.monitoring:9090":
        "utilisez une URL http(s), par ex. http://prometheus.monitoring:9090",
    "the URL must not carry credentials": "l'URL ne doit pas contenir d'identifiants",
    "host '{hostname}' is not allowed; allowed: {names} (Settings → Prometheus hosts)":
        "l'hôte « {hostname} » n'est pas autorisé ; autorisés : {names} (Paramètres → Hôtes Prometheus)",
    "Prometheus host is not allowed": "l'hôte Prometheus n'est pas autorisé",
    "could not reach Prometheus ({kind})": "impossible de joindre Prometheus ({kind})",
    "Prometheus answered HTTP {code}": "Prometheus a répondu HTTP {code}",
    "Prometheus response too large": "réponse de Prometheus trop volumineuse",
    "Prometheus did not answer JSON": "la réponse de Prometheus n'est pas du JSON",
    "Prometheus reported an error": "Prometheus a signalé une erreur",
    "could not read Prometheus's config": "impossible de lire la configuration de Prometheus",
    "the push relay did not answer JSON": "la réponse du relais push n'est pas du JSON",
    "the push relay answered without outcomes": "le relais push a répondu sans donner de résultats",
    "signed out of the push relay after going unused — open the Shorthop app on this phone to sign it in "
    "again":
        "déconnecté du relais push faute d'utilisation ; ouvrez l'application Shorthop sur ce téléphone "
        "pour le reconnecter",
    "signed out of the push relay on its account page — open the Shorthop app on this phone to sign it "
    "in again":
        "déconnecté du relais push depuis la page du compte du relais ; ouvrez l'application Shorthop "
        "sur ce téléphone pour le reconnecter",
    "no push relay is configured": "aucun relais push n'est configuré",

    # Which route an alert takes, and why
    "disabled##route": "désactivée",
    "not from one of this route's integrations": "ne vient pas d'une des intégrations de cette route",
    "{matcher} does not match": "{matcher} ne correspond pas",
    "all matchers match": "toutes les conditions correspondent",
    "catch-all (no matchers)": "prend tout (aucune condition)",

    # Errors: runbooks, schedules, overrides
    "only the alert's team can edit its runbook": "seule l'équipe de l'alerte peut modifier son runbook",
    "that is not a suggestion on this alert": "ce n'est pas une suggestion sur cette alerte",
    "suggestion not found": "suggestion introuvable",
    "verdict must be right or wrong": "verdict doit être right ou wrong",
    "no runbook for this alert yet": "pas encore de runbook pour cette alerte",
    "the title is longer than {max} characters": "le titre dépasse {max} caractères",
    "the runbook is longer than {max} characters": "le runbook dépasse {max} caractères",
    "a runbook needs some text — what to check, what fixes it":
        "un runbook a besoin de texte : ce qu'il faut vérifier, ce qui corrige le problème",
    "no alert with that signature": "aucune alerte avec cette signature",
    "layer '{name}': user {uid} does not exist": "couche « {name} » : l'utilisateur {uid} n'existe pas",
    "team does not exist": "l'équipe n'existe pas",
    "a schedule with that name already exists": "un planning avec ce nom existe déjà",
    "used by escalation policy(ies): {names}": "utilisé par ces politiques d'escalade : {names}",
    "you can take a shift yourself; putting someone else on call needs config:write":
        "vous pouvez prendre une astreinte vous-même ; mettre quelqu'un d'autre d'astreinte nécessite "
        "config:write",
    "user does not exist": "l'utilisateur n'existe pas",
    "ends_at must be after starts_at": "ends_at doit être après starts_at",
    "that window is already over": "cette période est déjà terminée",
    "an override may last at most {max} days": "un remplacement peut durer au plus {max} jours",
    "override not found": "remplacement introuvable",
    "only the person covering, whoever created it, or config:write may remove it":
        "seuls la personne qui remplace, l'auteur du remplacement ou config:write peuvent le retirer",

    # Errors: settings
    "unknown timezone '{timezone}' — use an IANA name like Europe/Stockholm":
        "fuseau horaire inconnu « {timezone} » ; utilisez un nom IANA comme Europe/Stockholm",
    "relay_url: https://host — no path, e.g. https://relay.shorthop.io":
        "relay_url : https://hôte sans chemin, par ex. https://relay.shorthop.io",
    "relay_key: the installation key from shorthop.io (shr_…)":
        "relay_key : la clé d'installation de shorthop.io (shr_…)",
    "{key}: the token Slack shows, starting {prefix}":
        "{key} : le jeton affiché par Slack, qui commence par {prefix}",
    "incident_levels: {why}": "incident_levels : {why}",
    "smtp_host: a host name, e.g. smtp.example.com (no scheme or port)":
        "smtp_host : un nom d'hôte, par ex. smtp.example.com (sans protocole ni port)",
    "smtp_from: an address, or 'Name <address>'": "smtp_from : une adresse, ou 'Nom <adresse>'",
    "to: an email address": "to : une adresse e-mail",
    "'{raw}' — give only a host name or IP, no scheme, port or path":
        "« {raw} » : donnez seulement un nom d'hôte ou une IP, sans protocole, port ni chemin",
    "{key}: line breaks are not allowed": "{key} : les sauts de ligne ne sont pas autorisés",
    "{why} (needs {scope})": "{why} (nécessite {scope})",

    # Errors: Slack
    "could not reach Slack ({kind})": "impossible de joindre Slack ({kind})",
    "Slack is not set up (Settings → Slack: bot token)":
        "Slack n'est pas configuré (Paramètres → Slack : jeton du bot)",
    "no Slack user has the email {email}": "aucun utilisateur Slack n'a l'e-mail {email}",
    "that person no longer exists or is disabled": "cette personne n'existe plus ou est désactivée",
    "Slack did not open a DM": "Slack n'a pas ouvert de message privé",
    "the channel no longer exists": "le canal n'existe plus",
    "the channel has no Slack channel set": "aucun canal Slack n'est défini pour ce canal",
    "Shorthop could not tell who you are in Slack":
        "Shorthop n'a pas pu déterminer qui vous êtes dans Slack",
    "Shorthop could not look you up in Slack: {why}":
        "Shorthop n'a pas pu vous retrouver dans Slack : {why}",
    "you are in another Slack workspace — act on this in Shorthop instead":
        "vous êtes dans un autre espace de travail Slack ; agissez plutôt dans Shorthop",
    "bots and deactivated users cannot act on incidents":
        "les bots et les utilisateurs désactivés ne peuvent pas agir sur les incidents",
    "Shorthop could not read your Slack email (the app needs the users:read.email scope — see Settings → "
    "Slack)":
        "Shorthop n'a pas pu lire votre e-mail Slack (l'application a besoin du scope users:read.email ; "
        "voir Paramètres → Slack)",
    "{email} is not a Shorthop user — ask an admin to invite you (People → Invite), then try again":
        "{email} n'est pas un utilisateur de Shorthop ; demandez à un administrateur de vous inviter "
        "(Personnes → Inviter), puis réessayez",
    "your Shorthop account is disabled": "votre compte Shorthop est désactivé",
    "your Shorthop role ({role}) may not do that — it needs {scope}":
        "votre rôle Shorthop ({role}) ne permet pas cela : il faut {scope}",
    "give the incident number, e.g. 42": "donnez le numéro de l'incident, par ex. 42",
    "no incident #{n}": "pas d'incident #{n}",
    "the app is not in that channel — invite it (/invite @Shorthop), or for a public channel give the "
    "app the chat:write.public scope":
        "l'application n'est pas dans ce canal ; invitez-la (/invite @Shorthop) ou, pour un canal "
        "public, donnez à l'application le scope chat:write.public",
    "that channel does not exist, or it is private and the app is not in it":
        "ce canal n'existe pas, ou il est privé et l'application n'y est pas",
    "the bot token was refused — check Settings → Slack":
        "le jeton du bot a été refusé ; vérifiez Paramètres → Slack",
    "no bot token — check Settings → Slack": "pas de jeton du bot ; vérifiez Paramètres → Slack",
    "the bot token belongs to an app that was uninstalled":
        "le jeton du bot appartient à une application qui a été désinstallée",
    "the Slack app is missing a scope — reinstall it from the manifest in Settings → Slack":
        "il manque un scope à l'application Slack ; réinstallez-la à partir du manifeste dans Paramètres "
        "→ Slack",
    "no Slack user has that email": "aucun utilisateur Slack n'a cet e-mail",
    "Slack rate-limited the app; it is retried":
        "Slack a limité le débit de l'application ; un nouvel essai aura lieu",

    # Status pages
    "that team does not exist any more": "cette équipe n'existe plus",
    "3 to 40 lower-case letters, digits and dashes": "de 3 à 40 lettres minuscules, chiffres et tirets",
    "Watch check": "Contrôle Watch",
    "{what} not found": "introuvable : {what}",
    "No source yet": "Pas encore de source",
    "Not checked yet": "Pas encore vérifié",
    "Shorthop has stopped checking": "Shorthop a cessé de vérifier",
    "source {value}: {why}": "source {value} : {why}",
    "source {value}: choose a Watch check": "source {value} : choisissez un contrôle Watch",
    "a page with that name already exists": "une page avec ce nom existe déjà",
    "take the public page down first": "retirez d'abord la page publique",
    "the public page is still being taken down; try again in a moment":
        "la page publique est encore en cours de retrait ; réessayez dans un instant",
    "ids must list every component of the page exactly once":
        "ids doit contenir chaque composant de la page exactement une fois",
    "that status page does not exist": "cette page de statut n'existe pas",
    "this component is named in updates on its page; it cannot move":
        "ce composant est cité dans des messages de sa page ; il ne peut pas être déplacé",
    "public pages are hosted through the push relay — set Settings → Push relay first":
        "les pages publiques sont hébergées par le relais push ; configurez d'abord Paramètres → Relais "
        "push",
    "add a component first; an empty page tells nobody anything":
        "ajoutez d'abord un composant ; une page vide n'apprend rien à personne",
    "must not be blank": "ne doit pas être vide",
    "not read from the push relay yet": "pas encore lu depuis le relais push",
    "the Watch check no longer exists": "le contrôle Watch n'existe plus",
    "the push relay could not be asked": "impossible d'interroger le relais push",
    "the check is paused": "le contrôle est en pause",
    "checking in": "se signale",
    "not checking in": "ne se signale pas",
    "never pinged": "jamais signalé",
    "component_ids: not all of them are on this page":
        "component_ids : ils ne sont pas tous sur cette page",
    "this page is not public, so nobody would see the update":
        "cette page n'est pas publique, donc personne ne verrait le message",
    "that incident does not exist": "cet incident n'existe pas",
    "choose which components are affected": "choisissez les composants concernés",
    "an event needs at least one update; delete the event instead":
        "un événement a besoin d'au moins un message ; supprimez plutôt l'événement",

    # Phone providers: errors and the form
    "could not reach {name} ({kind})": "impossible de joindre {name} ({kind})",
    "it refused the username, password or number":
        "l'identifiant, le mot de passe ou le numéro a été refusé",
    "{why}. A key works only in the region it was made in: check Region":
        "{why}. Une clé ne marche que dans la région où elle a été créée : vérifiez Région",
    "{name} answered HTTP {code}: {why}": "{name} a répondu HTTP {code} : {why}",
    "{name} answered HTTP {code}": "{name} a répondu HTTP {code}",
    "Your number with its country code, or a name of at most 11 letters and digits where the country "
    "allows it. Empty = no texts.":
        "Votre numéro avec l'indicatif du pays, ou un nom de 11 lettres et chiffres au plus là où le "
        "pays l'autorise. Vide = pas de SMS.",
    "A number your provider lets you call from. Empty = no calls.":
        "Un numéro depuis lequel votre fournisseur vous permet d'appeler. Vide = pas d'appels.",
    "Any other provider, or a service of your own: Shorthop sends the number and the text to your URL as "
    "JSON. Any 2xx answer means it was taken.":
        "Tout autre fournisseur, ou un service à vous : Shorthop envoie le numéro et le texte à votre "
        "URL en JSON. Toute réponse 2xx signifie que c'est accepté.",
    "Empty = no texts.": "Vide = pas de SMS.",
    "URL for texts": "URL pour les SMS",
    "Body for texts": "Corps pour les SMS",
    "JSON with placeholders inside quotes: {{to}} {{to_digits}} (without +) {{from}} {{text}} {{title}} "
    "{{body}} {{url}} {{language}} (en, fr, it, es, de, pt). Empty = Shorthop's own JSON with all of "
    "them.":
        "Du JSON avec des variables entre guillemets : {{to}} {{to_digits}} (sans +) {{from}} {{text}} "
        "{{title}} {{body}} {{url}} {{language}} (en, fr, it, es, de, pt). Vide = le JSON propre à "
        "Shorthop, avec toutes ces variables.",
    "Empty = no calls.": "Vide = pas d'appels.",
    "URL for calls": "URL pour les appels",
    "Body for calls": "Corps pour les appels",
    "The same placeholders; {{text}} is what to say.":
        "Les mêmes variables ; {{text}} est ce qu'il faut dire.",
    "Headers": "En-têtes",
    "One per line, e.g. your API key.": "Un par ligne, par ex. votre clé d'API.",
    "Texts come from": "Expéditeur des SMS",
    "Calls come from": "Numéro appelant",
    "Sent as {{from}}.": "Envoyé dans {{from}}.",
    "unknown placeholder {{{{{value}}}}}": "variable inconnue {{{{{value}}}}}",
    "does not become valid JSON; placeholders belong inside quotes":
        "ne donne pas du JSON valide ; les variables se placent entre guillemets",
    "one header per line, as Name: value": "un en-tête par ligne, sous la forme Nom: valeur",
    "{name} is set by Shorthop": "{name} est défini par Shorthop",
    "Texts, and calls that read the incident aloud. Worldwide.":
        "SMS, et appels qui lisent l'incident à voix haute. Dans le monde entier.",
    "API key SID": "SID de la clé d'API",
    "SK…, or the account SID (AC…) with its auth token.":
        "SK…, ou le SID du compte (AC…) avec son jeton d'authentification.",
    "API key secret": "Secret de la clé d'API",
    "AC… Needed with an API key.": "AC… Nécessaire avec une clé d'API.",
    "Account SID": "SID du compte",
    "Where the API key or auth token was made: a key works only in its own region. us1 = United States, "
    "ie1 = Ireland, au1 = Australia (calls only).":
        "Où la clé d'API ou le jeton d'authentification a été créé : une clé ne marche que dans sa "
        "propre région. us1 = États-Unis, ie1 = Irlande, au1 = Australie (appels seulement).",
    "the Twilio account SID is missing (AC…)": "il manque le SID du compte Twilio (AC…)",
    "Texts, and calls that read the incident aloud. Worldwide. Calls need an application with Voice "
    "switched on (Vonage dashboard → Applications), its private key, and your number linked to it.":
        "SMS, et appels qui lisent l'incident à voix haute. Dans le monde entier. Les appels demandent "
        "une application avec Voice activé (tableau de bord Vonage → Applications), sa clé privée, et "
        "votre numéro associé à cette application.",
    "API key": "Clé d'API",
    "API secret": "Secret d'API",
    "Application ID": "ID de l'application",
    "For calls.": "Pour les appels.",
    "Application private key": "Clé privée de l'application",
    "For calls: the whole private.key file.": "Pour les appels : le fichier private.key en entier.",
    "Vonage refused the text (status {why})": "Vonage a refusé le SMS (statut {why})",
    "Texts, and calls that read the incident aloud. Worldwide. Uses an access key of your Sinch project; "
    "texts also need a Conversation API app with the SMS channel.":
        "SMS, et appels qui lisent l'incident à voix haute. Dans le monde entier. Utilise une clé "
        "d'accès de votre projet Sinch ; les SMS demandent aussi une application Conversation API avec "
        "le canal SMS.",
    "Project ID": "ID du projet",
    "Access key ID": "ID de la clé d'accès",
    "Access key secret": "Secret de la clé d'accès",
    "Region": "Région",
    "Where your Conversation app was made.": "Où votre application Conversation a été créée.",
    "Conversation app ID": "ID de l'application Conversation",
    "For texts.": "Pour les SMS.",
    "Voice": "Voix",
    "Who reads the incident aloud in English. Empty = Emma. Other languages have a voice of their own.":
        "Qui lit l'incident à voix haute en anglais. Vide = Emma. Les autres langues ont leur propre voix.",
    "Sinch gave no access token": "Sinch n'a pas donné de jeton d'accès",
    "Texts, and calls that ring and play a sound. Swedish. It cannot read text aloud, so let a text say "
    "what happened.":
        "SMS, et appels qui sonnent et jouent un son. Suédois. Ne sait pas lire un texte à voix haute : "
        "laissez un SMS dire ce qui s'est passé.",
    "API username": "Nom d'utilisateur API",
    "From your 46elks dashboard.": "Dans votre tableau de bord 46elks.",
    "API password": "Mot de passe API",
    "Sound to play": "Son à jouer",
    "https address of an MP3, WAV or OGG file. Empty = tones.":
        "Adresse https d'un fichier MP3, WAV ou OGG. Vide = des tonalités.",
    "46elks could not send the text": "46elks n'a pas pu envoyer le SMS",
    "46elks could not make the call": "46elks n'a pas pu passer l'appel",
    "unexpected error ({kind})": "erreur inattendue ({kind})",
    "calling##by phone": "l'appel téléphonique",
    "texting": "l'envoi de SMS",
    "{what} is not set up for {name}": "{what} n'est pas configuré pour {name}",
    "{what} is not set up (Channels → Texts and calls)":
        "{what} n'est pas configuré (Canaux → SMS et appels)",
    "there is no phone number with a country code (My account → Profile)":
        "il n'y a pas de numéro de téléphone avec l'indicatif du pays (Mon compte → Profil)",
    "{name}: {why}": "{name} : {why}",
    "{first}; {name}: {why}": "{first} ; {name} : {why}",

    # What is wrong with a number
    "it has too few digits for its country": "il a trop peu de chiffres pour son pays",
    "it has too many digits for its country": "il a trop de chiffres pour son pays",
    "it has the wrong number of digits for its country":
        "il n'a pas le bon nombre de chiffres pour son pays",
    "its country code does not exist": "son indicatif de pays n'existe pas",

    # AI triage
    "a built-in profile needs a model provider (anthropic or openai_compatible)":
        "un profil intégré a besoin d'un fournisseur de modèle (anthropic ou openai_compatible)",
    "an OpenAI-compatible profile needs a base URL and a model name":
        "un profil compatible OpenAI a besoin d'une URL de base et d'un nom de modèle",
    "the model URL": "l'URL du modèle",
    "an Anthropic profile needs an API key": "un profil Anthropic a besoin d'une clé d'API",
    "unknown level {min_level}": "niveau inconnu {min_level}",
    "{key}: not one of Shorthop's read tools":
        "{key} : ne fait pas partie des outils de lecture de Shorthop",
    "{key}: no such MCP server": "{key} : ce serveur MCP n'existe pas",
    "{name} does not offer a tool named {name2} — refresh its tool list":
        "{name} ne propose pas d'outil nommé {name2} ; actualisez sa liste d'outils",
    "a webhook triage profile needs a webhook channel to send to":
        "un profil de triage par webhook a besoin d'un canal webhook où envoyer",
    "channel {name} is a {kind} channel — triage needs a webhook channel":
        "le canal {name} est de type {kind} ; le triage a besoin d'un canal webhook",
    "the maximum window must be at least the collection window":
        "l'attente maximale doit être au moins égale à l'attente",
    "merge labels: not label names: {names}":
        "labels qui réunissent les incidents : noms de labels non valides : {names}",
    "at most {max} merge labels": "au plus {max} labels pour réunir les incidents",
    "a triage profile with that name already exists": "un profil de triage avec ce nom existe déjà",
    "{why}, after the first note (an update)": "{why}, après la première note (une mise à jour)",
    "triage profile not found": "profil de triage introuvable",
    "the triage profile was deleted before this job ran":
        "le profil de triage a été supprimé avant l'exécution de cette tâche",
    "unsupported triage mode {mode}": "mode de triage non pris en charge : {mode}",
    "triage profile {name} has no channel": "le profil de triage {name} n'a pas de canal",
    "channel {name} is switched off": "le canal {name} est désactivé",
    "opened first; #{n} is more urgent, so it carries the triage":
        "ouvert en premier ; #{n} est plus urgent, c'est donc lui qui porte le triage",
    "policy or channel not found": "politique ou canal introuvable",
    "channel {name} is not a webhook channel": "le canal {name} n'est pas un canal webhook",
    "channel {name} is not in the first step of {name2}":
        "le canal {name} n'est pas dans la première étape de {name2}",
    "step 1 of {name} pages only {name2} — add a person to it first, or nobody would be paged when it "
    "fires":
        "l'étape 1 de {name} ne prévient que {name2} ; ajoutez-y d'abord une personne, sinon personne ne "
        "serait prévenu au déclenchement",
    "the MCP server URL must be http(s)": "l'URL du serveur MCP doit être en http(s)",
    "the MCP server URL": "l'URL du serveur MCP",
    "a header credential needs a valid header name":
        "une authentification par en-tête a besoin d'un nom d'en-tête valide",
    "built-in triage is switched off (AI triage page)": "le triage intégré est désactivé (page Triage IA)",
    "{value} is below the profile's minimum {min_level}":
        "{value} est en dessous du minimum du profil, {min_level}",
    "the profile's budget of {max_jobs_per_hour} runs an hour is used up":
        "le budget du profil, {max_jobs_per_hour} exécutions par heure, est épuisé",
    "MCP server not found": "serveur MCP introuvable",
    "the model declined ({why})": "le modèle a refusé ({why})",
    "an MCP server with that name already exists": "un serveur MCP avec ce nom existe déjà",
    "used by triage profile(s): {names} — take its tools off them first":
        "utilisé par ces profils de triage : {names} ; retirez-leur d'abord ses outils",
    "incident not found": "incident introuvable",
    "its route has no triage profile — pick one": "sa route n'a pas de profil de triage ; choisissez-en un",
    "triage profile {name} is switched off": "le profil de triage {name} est désactivé",
    "a triage of this incident is already queued": "un triage de cet incident est déjà en file",
    "same alert": "même alerte",
    "usually fires together ({percent}%)": "se déclenche souvent en même temps ({percent}\u00a0%)",
    "{why} as #{n}": "{why}, comme #{n}",
    "{why} with #{n}": "{why} que #{n}",

    # Errors: Watch
    "integration not found": "intégration introuvable",
    "only a Prometheus integration has a Watchdog to forward":
        "seule une intégration Prometheus a un Watchdog à transmettre",
    "the push relay returned a ping URL this server does not accept":
        "le relais push a renvoyé une URL de ping que ce serveur n'accepte pas",
    "{name} already forwards its Watchdog to a Watch check":
        "{name} transmet déjà son Watchdog à un contrôle Watch",
    "interval_s: how often the check is pinged, in seconds":
        "interval_s : l'intervalle entre deux signaux du contrôle, en secondes",
    "that check already receives {name}'s Watchdog": "ce contrôle reçoit déjà le Watchdog de {name}",
    "Shorthop Watch runs on the push relay — set Settings → Push relay first":
        "Shorthop Watch fonctionne sur le relais push ; configurez d'abord Paramètres → Relais push",
    "could not reach the push relay ({kind})": "impossible de joindre le relais push ({kind})",
    "the push relay rejected this install's key — check Settings → Push relay":
        "le relais push a rejeté la clé de cette installation ; vérifiez Paramètres → Relais push",
    "the push relay answered HTTP {code}": "le relais push a répondu HTTP {code}",

    # What a form refuses
    "Field may not be null.": "Ce champ ne peut pas être nul.",
    "Invalid input type.": "Type de valeur non valide.",
    "Invalid input.": "Saisie non valide.",
    "Invalid value.": "Valeur non valide.",
    "Length must be between {min} and {max}.": "La longueur doit être comprise entre {min} et {max}.",
    "Length must be {equal}.": "La longueur doit être de {equal}.",
    "Longer than maximum length {max}.": "Dépasse la longueur maximale de {max}.",
    "Missing data for required field.": "Ce champ est obligatoire.",
    "Must be greater than or equal to {min} and less than or equal to {max}.":
        "Doit être supérieur ou égal à {min} et inférieur ou égal à {max}.",
    "Must be greater than or equal to {min}.": "Doit être supérieur ou égal à {min}.",
    "Must be less than or equal to {max}.": "Doit être inférieur ou égal à {max}.",
    "Must be one of: {choices}.": "Doit être l'une de ces valeurs : {choices}.",
    "Not a valid URL.": "URL non valide.",
    "Not a valid boolean.": "Booléen non valide.",
    "Not a valid date.": "Date non valide.",
    "Not a valid datetime.": "Date et heure non valides.",
    "Not a valid email address.": "Adresse e-mail non valide.",
    "Not a valid integer.": "Nombre entier non valide.",
    "Not a valid list.": "Liste non valide.",
    "Not a valid mapping type.": "Objet clé-valeur non valide.",
    "Not a valid number.": "Nombre non valide.",
    "Not a valid string.": "Texte non valide.",
    "Shorter than minimum length {min}.": "Plus court que la longueur minimale de {min}.",
    "String does not match expected pattern.": "Le texte n'a pas le format attendu.",
    "Unknown field.": "Champ inconnu.",

    # What an id names: "introuvable : équipe", "équipe 12 n'existe pas"
    "channel##thing": "canal",
    "component##thing": "composant",
    "escalation policy##thing": "politique d'escalade",
    "event##thing": "événement",
    "inhibition##thing": "inhibition",
    "integration##thing": "intégration",
    "label rule##thing": "règle de labels",
    "route##thing": "route",
    "schedule##thing": "planning",
    "status page##thing": "page de statut",
    "team##thing": "équipe",
    "token##thing": "jeton",
    "triage profile##thing": "profil de triage",
    "update##thing": "message",
    "user##thing": "utilisateur",
}

# French puts a space before these, one that must not break the line.
_SPACE = re.compile(r" (?=[:;?!»])|(?<=«) ")


def _spaced(v):
    return tuple(map(_spaced, v)) if isinstance(v, tuple) else _SPACE.sub("\u00a0", v)


WORDS = {k: _spaced(v) for k, v in WORDS.items()}
