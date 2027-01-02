"""Spanish. "Tú", and the words of the web (web/src/i18n/es.ts): page = avisar / un aviso,
acknowledge = confirmar, on call = de guardia, escalation = escalado, responder = interviniente,
override = sustitución, pair = vincular. An incident is "activado / confirmado / resuelto", an alert
"activa / confirmada / resuelta"."""

WORDS = {
    # The sign-in page
    "sign in": "iniciar sesión",
    "Alerts and on-call.": "Alertas y guardias.",
    "Sign in with a password (break-glass)": "Iniciar sesión con contraseña (acceso de emergencia)",
    "Email": "Correo",
    "Password": "Contraseña",
    "Sign in": "Iniciar sesión",
    "Sign in with {name}": "Iniciar sesión con {name}",
    "Too many failed sign-ins — wait 15 minutes and try again.":
        "Demasiados intentos fallidos. Espera 15 minutos y vuelve a intentarlo.",
    "Wrong email or password.": "Correo o contraseña incorrectos.",
    "{email} has no Shorthop account. Ask an admin to invite you.":
        "{email} no tiene cuenta en Shorthop. Pide a un administrador que te invite.",

    # Push, texts and calls
    "Firing: {what}": "Alerta: {what}",
    "Still firing: {what}": "Sigue activo: {what}",
    "Resolved: {what}": "Resuelto: {what}",
    "Test: {what}": "Prueba: {what}",
    "Resolved.": "Resuelto.",
    "Resolved by {who}.": "Resuelto por {who}.",
    "All alerts resolved.": "Todas las alertas están resueltas.",
    "{n} open alerts.": ("{n} alerta abierta.", "{n} alertas abiertas."),
    "This is Shorthop. {title}. {body}": "Esto es un mensaje de Shorthop. {title}. {body}",
    "and##spoken": "y",
    "Shorthop: an incident needs your attention": "Shorthop: un incidente requiere tu atención",

    # The history of an alert, and a moved incident
    "First time this alert has fired.": "Es la primera vez que se activa esta alerta.",
    "Seen {n} times before.": ("Vista {n} vez antes.", "Vista {n} veces antes."),
    "Last fixed by {who}: {what}": "Última corrección, de {who}: {what}",
    "Last fixed: {what}": "Última corrección: {what}",
    "Moved to this team by {who} from {rest}.": "Reasignado a este equipo por {who}, desde {rest}.",
    "Moved to this team.": "Reasignado a este equipo.",
    "Moved to this team by {who}.": "Reasignado a este equipo por {who}.",
    "fixed": "corregido", "restarted": "reiniciado", "scaled": "capacidad ajustada",
    "config change": "cambio de configuración", "rollback": "reversión",
    "upstream": "causa externa", "false positive": "falso positivo", "no action": "sin intervención",
    "other": "otros",

    # Email about an incident
    "FIRING": "ALERTA", "STILL FIRING": "SIGUE ACTIVO", "RESOLVED": "RESUELTO", "TEST": "PRUEBA",
    "Incident #{n}: {title}": "Incidente #{n}: {title}",
    "Status: {status}": "Estado: {status}",
    "triggered##incident": "activado", "acknowledged##incident": "confirmado",
    "resolved##incident": "resuelto",
    "firing##alert": "activa", "acknowledged##alert": "confirmada", "resolved##alert": "resuelta",
    "Acknowledged by {who}": "Confirmado por {who}",
    "Open in Shorthop: {url}": "Abrir en Shorthop: {url}",
    "Alerts ({open} open of {total}):": "Alertas (abiertas: {open} de {total}):",
    "runbook: {url}": "runbook: {url}",
    "…and {n} more": "…y {n} más",

    # Other email
    "[ON CALL] You are now on call for {schedule}": "[GUARDIA] Ya estás de guardia: {schedule}",
    "You are on call for {schedule}.": "Estás de guardia: {schedule}.",
    "You are on call for {schedule} until {when} ({zone}).":
        "Estás de guardia: {schedule}, hasta el {when} ({zone}).",
    "Schedule: {url}": "Calendario: {url}",
    "[TEST] Shorthop email settings": "[PRUEBA] Ajustes de correo de Shorthop",
    "This is a test from Shorthop, sent by {who}.\nIf you can read it, Shorthop can send email.":
        "Esto es una prueba de Shorthop, enviada por {who}.\nSi puedes leerla, Shorthop puede enviar correos.",
    "[TEST] Shorthop channel {name}": "[PRUEBA] Canal de Shorthop {name}",
    "A test from Shorthop for channel '{name}'.\nSent by {who}.":
        "Una prueba de Shorthop para el canal «{name}».\nEnviada por {who}.",
    "{name}'s phone \"{phone}\"": "El teléfono de {name} («{phone}»)",
    "A phone, \"{phone}\",": "Un teléfono («{phone}»)",
    "[Shorthop] {phone} will stop receiving pages on {date}":
        "[Shorthop] {phone} dejará de recibir avisos el {date}",
    "[Shorthop] {phone} will stop receiving pages soon":
        "[Shorthop] {phone} dejará pronto de recibir avisos",
    "{whose} has not been used with Shorthop for a month.":
        "{whose} lleva un mes sin usarse con Shorthop.",
    "Unless the Shorthop app is opened on it, it is signed out of the push relay on {date} and stops "
    "receiving pages. Opening the app once is enough.":
        "Si no se abre en él la aplicación Shorthop, se desconectará del relay push el {date} y dejará de "
        "recibir avisos. Basta con abrir la aplicación una vez.",
    "Unless the Shorthop app is opened on it, it is soon signed out of the push relay and stops "
    "receiving pages. Opening the app once is enough.":
        "Si no se abre en él la aplicación Shorthop, pronto se desconectará del relay push y dejará de "
        "recibir avisos. Basta con abrir la aplicación una vez.",
    "If the phone is no longer used, unpair it in Shorthop (My account → Phones) to free its seat now.":
        "Si el teléfono ya no se usa, desvincúlalo en Shorthop (Mi cuenta → Teléfonos) para liberar su "
        "plaza ahora.",
    "[Shorthop] {phone} was signed out and no longer receives pages":
        "[Shorthop] {phone} se ha desconectado y ya no recibe avisos",
    "{whose} no longer has the Shorthop app (or its notifications were reset), so it was signed out of "
    "the push relay.":
        "{whose} ya no tiene la aplicación Shorthop (o se restablecieron sus notificaciones), así que se ha "
        "desconectado del relay push.",
    "{whose} was signed out on the push relay's account page.":
        "{whose} se ha desconectado desde la página de la cuenta del relay push.",
    "{whose} went unused for two months and was signed out of the push relay.":
        "{whose} ha estado dos meses sin usarse y se ha desconectado del relay push.",
    "It receives no pages until the Shorthop app is opened on it again.":
        "No recibirá avisos hasta que se vuelva a abrir en él la aplicación Shorthop.",

    # Test messages
    "Test from Shorthop": "Prueba de Shorthop",
    "Test from Shorthop channel {name}": "Prueba del canal de Shorthop {name}",
    "This is a test for {name}.": "Esto es una prueba para {name}.",
    "If you can read this, Shorthop can text you.":
        "Si puedes leer esto, Shorthop puede enviarte SMS.",
    "If you can hear this, Shorthop can call you.": "Si puedes oír esto, Shorthop puede llamarte.",
    ":wave: A test from Shorthop — this is where its incidents will appear.":
        ":wave: Una prueba de Shorthop: aquí aparecerán sus incidentes.",
    "Sent by {who}": "Enviado por {who}",
    ":wave: A test from Shorthop channel *{name}*, sent by {who}. Incidents routed here will appear like "
    "this, with buttons to act on them.":
        ":wave: Una prueba del canal de Shorthop *{name}*, enviada por {who}. Los incidentes dirigidos aquí "
        "aparecerán así, con botones para actuar.",

    # The Slack message
    "Triggered": "Activado", "Acknowledged": "Confirmado", "Resolved": "Resuelto",
    "Resolved by {who}": "Resuelto por {who}",
    "{level} (set by hand)": "{level} (definido a mano)",
    "team {name}": "equipo {name}", "no team": "sin equipo",
    "{open} of {total} alert(s) open": "alertas abiertas: {open} de {total}",
    "opened {when}": "abierto {when}",
    "next escalation {when}": "próximo escalado {when}",
    "Silenced until {when} by {who} — nothing is sent and escalation is on hold":
        "Silenciado hasta: {when}, por {who}. No se envía nada y el escalado está en pausa",
    "Silenced until {when} by {who} — if it flaps back, nobody is paged":
        "Silenciado hasta: {when}, por {who}. Si vuelve a activarse, no se avisa a nadie",
    "Moved by {who} from {rest}": "Reasignado por {who}, desde {rest}",
    "Moved by {who}": "Reasignado por {who}",
    "(resolved)##alert": "(resuelta)",
    "runbook": "runbook",
    "Runbook — {title}": "Runbook: {title}",
    "What fixed it?": "¿Qué lo corrigió?", "What fixed it?##title": "¿Qué lo corrigió?",
    "Add note": "Añadir nota", "Add note…": "Añadir nota…",
    "End silence": "Terminar silencio", "Silence…": "Silenciar…",
    "Open in Shorthop": "Abrir en Shorthop",
    "Acknowledge": "Confirmar", "Resolve…": "Resolver…", "Level": "Nivel",
    "Move team…": "Reasignar…", "Escalate now": "Escalar ahora",
    "Add responder…": "Añadir interviniente…",
    ":bell: You are paged about this incident": ":bell: Este incidente requiere tu atención",
    ":rotating_light: Still not acknowledged — you are paged again":
        ":rotating_light: Sigue sin confirmar: te avisamos de nuevo",

    # Slack threads: what happened
    "{line}: {note}": "{line}: {note}",
    ":white_check_mark: Acknowledged by {who}": ":white_check_mark: Confirmado por {who}",
    ":arrow_right: Moved by {who}: {change}; {outcome}": ":arrow_right: Reasignado por {who}: {change}; {outcome}",
    "paging the new team now": "se avisa ahora al nuevo equipo",
    "still acknowledged, nobody paged": "sigue confirmado, no se avisa a nadie",
    "{line}; {n} queued pages to the old team cancelled": (
        "{line}; {n} aviso pendiente para el equipo anterior, cancelado",
        "{line}; {n} avisos pendientes para el equipo anterior, cancelados"),
    ":wrench: What fixed it ({who}): {what}": ":wrench: Qué lo corrigió ({who}): {what}",
    ":label: Level set by {who}: {old} → {new}": ":label: Nivel definido por {who}: {old} → {new}",
    "no level": "sin nivel", "no severity": "sin gravedad",
    ":sos: {who} added responder {added}": ":sos: {who} ha añadido como interviniente a: {added}",
    "on call for {schedule}": "de guardia ({schedule})",
    ":robot_face: Suggestion from {who} (unverified): {text}":
        ":robot_face: Sugerencia de {who} (sin verificar): {text}",
    ":zzz: Silenced for {span} by {who}": ":zzz: Silenciado durante {span} por {who}",
    ":zzz: Alert {alert} silenced for {span} by {who}": ":zzz: Alerta {alert} silenciada durante {span} por {who}",
    ":bell: Silence ended by {who}": ":bell: Silencio terminado por {who}",
    ":bell: Silence on alert {alert} ended by {who}": ":bell: Silencio de la alerta {alert} terminado por {who}",
    "{n} days": ("{n} día", "{n} días"),
    ":large_green_circle: Resolved by {who}": ":large_green_circle: Resuelto por {who}",
    ":large_green_circle: Resolved — every alert cleared":
        ":large_green_circle: Resuelto: todas las alertas han terminado",
    ":rotating_light: Escalated — step {n}: {who}": ":rotating_light: Escalado, paso {n}: {who}",
    "nobody reachable": "nadie localizable",
    ":warning: Could not reach {who} by phone — {did}": ":warning: No se ha podido contactar por teléfono con {who}: {did}",
    "sending their delayed pages now": "se envían ahora sus avisos aplazados",
    "they were told another way": "ya ha recibido el aviso por otro medio",
    "and email failed too": "y el correo también ha fallado",
    "emailing them instead": "se le envía un correo en su lugar",
    "texting them instead": "se le envía un SMS en su lugar",
    "{did}, and texting them": "{did}, y además un SMS",
    ":sparkles: Part of a burst of {n} incidents — triage is on #{number}":
        ":sparkles: Parte de una ráfaga de {n} incidentes: el triaje está en #{number}",
    ":sparkles: Part of a burst of {n} incidents — triage is on #{number} (owned by {team})":
        ":sparkles: Parte de una ráfaga de {n} incidentes: el triaje está en #{number} (equipo {team})",

    # Slack forms (a form's title and its button hold 24 characters)
    "Cancel": "Cancelar", "Save": "Guardar", "Choose…": "Elegir…",
    "Resolve incident": "Resolver incidente", "Resolve": "Resolver",
    "What kind of fix": "Tipo de corrección", "What fixed it": "Qué lo corrigió",
    "The next person paged for this alert sees it. Worth two sentences.":
        "Lo verá la próxima persona que reciba un aviso de esta alerta. Merece un par de frases.",
    "Move to another team": "Reasignar a otro equipo", "Move": "Reasignar",
    "Team": "Equipo", "Choose a team": "Elige un equipo",
    "Escalation policy": "Política de escalado", "The team's own": "La del equipo",
    "Empty = the team's default policy, or its only one.":
        "Vacío = la política predeterminada del equipo, o la única que tenga.",
    "Why": "Motivo", "Paging": "Avisos",
    "Page the new team now (even if acknowledged)":
        "Avisar ahora al nuevo equipo (aunque esté confirmado)",
    "Add a responder": "Añadir interviniente", "Page them": "Avisar",
    "A person": "Una persona", "Choose someone": "Elige a alguien",
    "…or whoever is on call": "…o quien esté de guardia", "Choose a schedule": "Elige un calendario",
    "Why (in the page)": "Motivo (en el aviso)",
    "Silence incident": "Silenciar incidente", "Silence": "Silenciar",
    "For": "Durante", "How long": "Cuánto tiempo",
    "{n} minutes": ("{n} minuto", "{n} minutos"), "{n} hours": ("{n} hora", "{n} horas"),
    "{n} weeks": ("{n} semana", "{n} semanas"),
    "The next person needs to know why this is quiet.":
        "La próxima persona tiene que saber por qué esto está en silencio.",
    "Silences alerts matching `{labels}` — nothing is sent while it lasts, escalation holds and resumes "
    "when the silence ends.":
        "Silencia las alertas que coinciden con `{labels}`. Mientras dure no se envía nada; el escalado se "
        "detiene y continúa cuando termina el silencio.",
    "(nothing to silence on)": "(nada que silenciar)",
    "Add a note": "Añadir una nota", "Add": "Añadir", "Note": "Nota",
    "Goes on the incident's timeline in Shorthop and into this thread.":
        "Se añade a la cronología del incidente en Shorthop y a este hilo.",
    "Choose one person or one schedule": "Elige una persona o un calendario",

    # The slash command
    "*{cmd}* — Shorthop in Slack": "*{cmd}*: Shorthop en Slack",
    "• `{cmd} oncall [schedule]` — who is on call now": "• `{cmd} oncall [calendario]`: quién está de guardia ahora",
    "• `{cmd} ping techops [P2] what you need` — open an incident for a team and page them now":
        "• `{cmd} ping techops [P2] lo que necesitas`: abrir un incidente para un equipo y avisarle ahora",
    "• `{cmd} incidents` — open incidents": "• `{cmd} incidents`: incidentes abiertos",
    "• `{cmd} show 42` — post incident #42 here, with its buttons":
        "• `{cmd} show 42`: publicar aquí el incidente #42, con sus botones",
    "• `{cmd} ack 42` · `resolve 42 [what fixed it]` · `level 42 P1` · `escalate 42` · `silence 42 2h` "
    "(up to {days}d) · `unsilence 42` · `note 42 text`":
        "• `{cmd} ack 42` · `resolve 42 [qué lo corrigió]` · `level 42 P1` · `escalate 42` · "
        "`silence 42 2h` (hasta {days}d) · `unsilence 42` · `note 42 texto`",
    "No schedule matches.": "No coincide ningún calendario.", "No schedules yet.": "Aún no hay calendarios.",
    "nobody": "nadie",
    "• *{schedule}*: {who}": "• *{schedule}*: {who}",
    "• *{schedule}*: {who} until {when}": "• *{schedule}*: {who}, hasta: {when}",
    ":large_green_circle: No open incidents.": ":large_green_circle: No hay incidentes abiertos.",
    "acked by {who}": "confirmado por {who}",
    "(no teams yet)": "(aún no hay equipos)",
    "Which team? `{cmd} ping <team> [level] what you need` — teams: {teams}":
        "¿Qué equipo? `{cmd} ping <equipo> [nivel] lo que necesitas`. Equipos: {teams}",
    "No team `{name}` — teams: {teams}": "No existe el equipo `{name}`. Equipos: {teams}",
    "Say what you need: `{cmd} ping {team} the database is down`":
        "Di qué necesitas: `{cmd} ping {team} la base de datos está caída`",
    "You already asked: incident {link} is {status}. Nobody was paged again — send a new `{cmd} ping` if "
    "you need them again.":
        "Ya lo habías pedido: el incidente {link} está {status}. No se ha vuelto a avisar a nadie. Envía otro "
        "`{cmd} ping` si necesitas de nuevo al equipo.",
    ":sos: Paging *{team}* now ({level}) — incident {link}.":
        ":sos: Avisando ahora a *{team}* ({level}): incidente {link}.",
    "(Could not post it in this channel — invite the app here to follow it in the channel.)":
        "(No se ha podido publicar en este canal: invita aquí a la aplicación para seguirlo en el canal.)",
    "*Nobody is paged yet.* Which of {team}'s policies should page them?":
        "*Aún no se ha avisado a nadie.* ¿Qué política de {team} se debe usar?",
    "Make one of them the team's default (Shorthop → Escalation) and this is not asked again.":
        "Haz que una sea la predeterminada del equipo (Shorthop → Escalado) y no se volverá a preguntar.",
    "#{n} is already in this channel — it was redrawn.": "#{n} ya está en este canal; se ha actualizado.",
    "Posted.": "Publicado.",
    "Which level? {levels}": "¿Qué nivel? {levels}",
    "For how long? e.g. `{verb} 42 30m`, `{verb} 42 2h` or `{verb} 42 3d`":
        "¿Durante cuánto tiempo? P. ej. `{verb} 42 30m`, `{verb} 42 2h` o `{verb} 42 3d`",
    "#{n} acknowledged.": "#{n} confirmado.",
    "#{n} resolved.": "#{n} resuelto.",
    "#{n} set to {level}.": "#{n}: nivel {level}.",
    "#{n} escalated — the next step runs now.": "#{n} escalado: el siguiente paso se ejecuta ahora.",
    "#{n} silenced for {span}.": "#{n} silenciado durante {span}.",
    "#{n} no longer silenced — escalation picks up where it was.":
        "#{n} ya no está silenciado: el escalado continúa donde estaba.",
    "#{n} noted.": "#{n}: nota añadida.",

    # Errors: account, people and tokens
    "phone: your rules text or call you, which needs the number with its country code (e.g. +46 70 "
    "123 45 67). Remove those rules first to clear it.":
        "teléfono: tus reglas te envían SMS o te llaman, y para eso hace falta el número con el "
        "prefijo del país (p. ej. +46 70 123 45 67). Quita antes esas reglas para borrarlo.",
    "a text or call needs your phone number with its country code (My account → Profile, e.g. +46 "
    "70 123 45 67)":
        "para un SMS o una llamada hace falta tu número de teléfono con el prefijo del país (Mi "
        "cuenta → Perfil, p. ej. +46 70 123 45 67)",
    "a user with that email already exists": "ya existe un usuario con ese correo",
    "you cannot disable or demote yourself": "no puedes desactivarte ni rebajar tu propio rol",
    "a team with that slug already exists": "ya existe un equipo con ese slug",
    "only an owner of this team (or config:write) may change it":
        "solo un propietario de este equipo (o config:write) puede cambiarlo",
    "not a member of this team": "no pertenece a este equipo",
    "your role does not include: {names}": "tu rol no incluye: {names}",
    "token not found": "token no encontrado",

    # Errors: integrations
    "the built-in integration cannot be changed":
        "la integración propia de Shorthop no se puede cambiar",
    "an integration with that name already exists": "ya existe una integración con ese nombre",
    "the built-in integration cannot be deleted":
        "la integración propia de Shorthop no se puede eliminar",
    "only a messages integration has allowed channels":
        "solo una integración de mensajes tiene canales permitidos",
    "a messages integration needs at least one allowed channel":
        "una integración de mensajes necesita al menos un canal permitido",
    "channel {cid} not found": "canal {cid} no encontrado",
    "channel {name} is a {kind} channel; messages go to email, Slack or webhook channels":
        "el canal {name} es de tipo {kind}; los mensajes van a canales de correo, Slack o webhook",
    "only a prometheus integration can be compared with a Prometheus":
        "solo una integración de tipo prometheus se puede comparar con un Prometheus",
    "set a Prometheus URL on this integration first":
        "define antes una URL de Prometheus en esta integración",
    "the built-in integration has no token to rotate":
        "la integración propia de Shorthop no tiene ningún token que renovar",
    "timezone: '{tz}' is not a time zone (e.g. Europe/Stockholm)":
        "zona horaria: «{tz}» no es una zona horaria (p. ej. Europe/Stockholm)",
    "phone: digits, spaces and an optional leading + (e.g. +46 70 123 45 67)":
        "teléfono: cifras, espacios y un + inicial opcional (p. ej. +46 70 123 45 67)",
    "phone: check the number, {why}": "teléfono: revisa el número, {why}",

    # Errors: alerts and silences
    "alert not found": "alerta no encontrada",
    "this alert is already resolved": "esta alerta ya está resuelta",
    "unknown category; use one of: {names}": "categoría desconocida; usa una de estas: {names}",
    "note is empty": "la nota está vacía",
    "kind must be one of {names}": "kind debe ser uno de estos valores: {names}",
    "ends_at is in the past": "ends_at ya ha pasado",
    "a silence may last at most {cap}": "un silencio puede durar como máximo {cap}",
    "this alert has no labels to silence on — make a silence on the Silences page":
        "esta alerta no tiene etiquetas con las que silenciarla: crea un silencio en la página "
        "Silencios",
    "silence for 1 minute to {max} days": "un silencio dura entre 1 minuto y {max} días",
    "this is not silenced": "esto no está silenciado",
    "silence not found": "silencio no encontrado",
    "label filter '{item}' must be key=value":
        "el filtro de etiquetas «{item}» debe tener la forma clave=valor",
    "requires the '{scope}' scope": "requiere el permiso «{scope}»",
    "unknown scope(s): {names}. Valid: {valid}": "permisos desconocidos: {names}. Válidos: {valid}",
    "calendar link not found": "enlace de calendario no encontrado",
    "schedule not found": "calendario no encontrado",
    "at most {max} calendar links — revoke one you no longer use":
        "como máximo {max} enlaces de calendario: revoca uno que ya no uses",
    "schedule_id: that schedule does not exist": "schedule_id: ese calendario no existe",

    # Errors: contact rules
    "at least one rule — otherwise nobody can reach you":
        "al menos una regla; si no, nadie podrá localizarte",
    "at most {max} rules": "como máximo {max} reglas",
    "rule #{n} must be an object": "la regla #{n} debe ser un objeto",
    "rule #{n}: method must be one of {names}":
        "regla #{n}: method debe ser uno de estos valores: {names}",
    "rule #{n}: delay_minutes must be a number": "regla #{n}: delay_minutes debe ser un número",
    "rule #{n}: delay must be 0–{max} minutes": "regla #{n}: el retraso debe ser de 0 a {max} minutos",
    "rule #{n}: severities must be a list of names, or omitted for all":
        "regla #{n}: severities debe ser una lista de nombres, u omitirse para incluirlas todas",

    # Why something was not delivered
    "email is not configured (Settings → Email: server and From address)":
        "el correo no está configurado (Ajustes → Correo: servidor y dirección del remitente)",
    "SMTP: {kind}: {value}": "SMTP: {kind}: {value}",
    "the webhook URL": "la URL del webhook",
    "{what} is not an http(s) URL": "{what} no es una URL http(s)",
    "{host} does not resolve": "no se puede resolver el nombre {host}",
    "{host} points at a private or internal address — add it to WEBHOOK_PRIVATE_HOSTS (Settings) "
    "if that is intended":
        "{host} apunta a una dirección privada o interna: añádelo a WEBHOOK_PRIVATE_HOSTS "
        "(Ajustes) si es lo que quieres",
    "unknown placeholder {{{{{key}}}}} — for an alert label use {{{{labels.{key}}}}}":
        "variable desconocida {{{{{key}}}}}: para una etiqueta de la alerta usa "
        "{{{{labels.{key}}}}}",
    "the body template does not render to valid JSON ({why})":
        "la plantilla del cuerpo no produce un JSON válido ({why})",
    "unsupported method {method}": "método {method} no admitido",
    "could not reach the webhook ({kind})": "no se pudo contactar con el webhook ({kind})",
    "webhook answered HTTP {code}: {detail}": "el webhook respondió HTTP {code}: {detail}",
    "webhook answered HTTP {code}": "el webhook respondió HTTP {code}",
    "that phone is unpaired or has no push token":
        "ese teléfono está desvinculado o no tiene token push",
    "could not reach Expo push ({kind})": "no se pudo contactar con Expo push ({kind})",
    "Expo push answered HTTP {code}": "Expo push respondió HTTP {code}",
    "Expo push: {err}": "Expo push: {err}",
    "signed out of the push relay": "sesión cerrada en el relay push",
    "this phone was refused": "este teléfono fue rechazado",
    "push relay: {value}": "relay push: {value}",
    "this phone is not registered": "este teléfono no está registrado",
    "push relay: {why}": "relay push: {why}",
    "Expo push: DeviceNotRegistered": "Expo push: DeviceNotRegistered",
    "no reason given": "sin motivo indicado",
    "push relay: the phone was signed out ({value}); it is signed in again on the next attempt":
        "relay push: se había cerrado la sesión del teléfono ({value}); se volverá a conectar en "
        "el próximo intento",
    "that person no longer has an account here": "esa persona ya no tiene cuenta aquí",
    "{hour} texts went there in the last hour already":
        "SMS ya enviados a ese número en la última hora: {hour}",
    "unknown kind {kind}": "tipo desconocido: {kind}",
    "silenced until {until} by {who}": "silenciado hasta: {until}, por {who}",
    "gone##incident": "eliminado",
    "{state} by {who} before this delayed page was due":
        "{state} por {who} antes de que tocara enviar este aviso aplazado",
    "{state} before this delayed page was due":
        "{state} antes de que tocara enviar este aviso aplazado",
    "the channel does not send '{event}' events": "el canal no envía eventos «{event}»",

    # Errors: phones
    "too many pairing attempts — wait a few minutes":
        "demasiados intentos de vinculación: espera unos minutos",
    "that code is wrong, used or expired — make a new one on the web":
        "ese código es incorrecto, ya se ha usado o ha caducado: crea uno nuevo en la web",
    "device not found": "dispositivo no encontrado",
    "not an Expo push token": "no es un token push de Expo",
    "no control characters": "sin caracteres de control",
    "not a channel id": "no es un ID de canal",
    "only a paired phone can do this": "solo un teléfono vinculado puede hacer esto",
    "a phone cannot pair another phone": "un teléfono no puede vincular otro teléfono",

    # Errors: label rules
    "not evaluated — an earlier rule has 'stop'": "no evaluada: una regla anterior tiene «parar»",
    "text pattern longer than {max} characters": "el patrón de texto tiene más de {max} caracteres",
    "text pattern is not a valid regex: {why}": "el patrón de texto no es una regex válida: {why}",
    "text field '{text_field}' is not a valid annotation name":
        "el campo de texto «{text_field}» no es un nombre de anotación válido",
    "set_labels: at least one label to set": "set_labels: al menos una etiqueta que definir",
    "set_labels: at most {max}": "set_labels: como máximo {max}",
    "set_labels: '{k}' is not a valid label name":
        "set_labels: «{k}» no es un nombre de etiqueta válido",
    "set_labels: '{k}' cannot be changed by a rule": "set_labels: una regla no puede cambiar «{k}»",
    "set_labels: the value of '{k}' is too long or has a line break":
        "set_labels: el valor de «{k}» es demasiado largo o contiene un salto de línea",

    # Errors: incidents
    "team {name} has no escalation policies — choose which one pages them":
        "el equipo {name} no tiene políticas de escalado: elige cuál se debe usar para avisarle",
    "team {name} has {value} escalation policies — choose which one pages them":
        "el equipo {name} tiene {value} políticas de escalado: elige cuál se debe usar para "
        "avisarle",
    "the incident is already with that team and policy":
        "el incidente ya está asignado a ese equipo y esa política",
    "it is acknowledged, so nobody is being paged — add a responder or move it to another team "
    "instead":
        "está confirmado, así que no se avisa a nadie: añade un interviniente o reasígnalo a otro "
        "equipo",
    "its escalation policy has no further steps — add a responder instead":
        "su política de escalado no tiene más pasos: añade un interviniente",
    "this incident is already resolved": "este incidente ya está resuelto",
    "name one person or one schedule": "indica una persona o un calendario",
    "that person does not exist or is disabled": "esa persona no existe o está desactivada",
    "that schedule does not exist": "ese calendario no existe",
    "{who} cannot be reached — no email, phone or Slack to page":
        "no se puede localizar a {who}: no hay correo, teléfono ni Slack con los que avisar",
    "this incident's alerts share no labels to silence on — make a silence on the Silences page":
        "las alertas de este incidente no comparten etiquetas con las que silenciarlas: crea un "
        "silencio en la página Silencios",
    "silence for 1 minute to {days} days": "un silencio dura entre 1 minuto y {days} días",
    "say what you need help with": "di para qué necesitas ayuda",
    "that team does not exist": "ese equipo no existe",
    "that escalation policy does not exist": "esa política de escalado no existe",
    "team {name} has no escalation policy — give it one (Escalation), so Shorthop knows who to page":
        "el equipo {name} no tiene política de escalado: asígnale una (Escalado) para que Shorthop "
        "sepa a quién avisar",
    "team {name} is paged by {value} escalation policies ({names}) — choose which one":
        "al equipo {name} le avisan {value} políticas de escalado ({names}): elige cuál",
    "unknown level {level}; use one of: {names}":
        "nivel desconocido: {level}; usa uno de estos: {names}",

    # Whom a page went to
    "channel {name}": "canal {name}",
    "user {email}": "usuario {email}",
    "on call##target": "de guardia",
    "team##target": "equipo",
    "call##target": "llamada",
    "text##target": "SMS",
    "after {n} min": "después de {n} min",
    "added by {actor}": "añadido por {actor}",

    # Errors: Jira
    "the account may not do this": "la cuenta no tiene permiso para hacer esto",
    "the email/token was refused": "el correo o el token fueron rechazados",
    "not found (site, project or issue)": "no encontrado (sitio, proyecto o incidencia)",
    "Jira answered HTTP {code}": "Jira respondió HTTP {code}",
    "{key} has no transition named '{done_transition}' from its current status (available: {names})":
        "{key} no tiene ninguna transición llamada «{done_transition}» desde su estado actual "
        "(disponibles: {names})",
    "Jira created an issue but did not say its key":
        "Jira creó una incidencia, pero no indicó su clave",
    "project {value} has no issue type '{wanted}' (it has: {names})":
        "el proyecto {value} no tiene el tipo de incidencia «{wanted}» (tiene: {names})",
    "the channel was deleted or disabled": "el canal se eliminó o se desactivó",
    "config.site: your Jira's address, e.g. https://acme.atlassian.net":
        "config.site: la dirección de tu Jira, p. ej. https://acme.atlassian.net",
    "config.site: the site's address only, not a board or issue link":
        "config.site: solo la dirección del sitio, no un enlace a un tablero o una incidencia",
    "the Jira site": "el sitio de Jira",
    "config.site: {why}": "config.site: {why}",
    "config.email: the Atlassian account's email (Jira Cloud), or empty for a Data Center personal "
    "access token":
        "config.email: el correo de la cuenta de Atlassian (Jira Cloud), o vacío para un token de "
        "acceso personal de Data Center",
    "config.api_token: there is no stored token to keep":
        "config.api_token: no hay ningún token guardado que conservar",
    "config.api_token: an Atlassian API token (Cloud) or personal access token (Data Center)":
        "config.api_token: un token de API de Atlassian (Cloud) o un token de acceso personal "
        "(Data Center)",
    "config.project_key: the project's key, e.g. OPS":
        "config.project_key: la clave del proyecto, p. ej. OPS",
    "config.labels: up to 10 labels, without spaces": "config.labels: hasta 10 etiquetas, sin espacios",
    "the channel has no API token": "el canal no tiene token de API",
    "could not reach Jira ({kind})": "no se pudo contactar con Jira ({kind})",

    # Errors: incident levels
    "at least one level": "al menos un nivel",
    "at most {max} levels": "como máximo {max} niveles",
    "level #{n} must be an object": "el nivel #{n} debe ser un objeto",
    "level #{n}: a short name — letters, digits, . _ - (e.g. P1, SEV2)":
        "nivel #{n}: un nombre corto, con letras, cifras, . _ - (p. ej. P1, SEV2)",
    "level {name} is listed twice": "el nivel {name} aparece dos veces",
    "level {name}: the severity it maps to (e.g. critical, warning)":
        "nivel {name}: la gravedad a la que corresponde (p. ej. critical, warning)",

    # Errors: the model
    "the model provider refused the API key": "el proveedor del modelo rechazó la clave de API",
    "the API key may not use this model": "la clave de API no puede usar este modelo",
    "unknown model {model}": "modelo desconocido: {model}",
    "the model provider rejected the request: {why}":
        "el proveedor del modelo rechazó la petición: {why}",
    "rate limited by the model provider":
        "el proveedor del modelo ha limitado la frecuencia de las peticiones",
    "model provider error {code}": "error {code} del proveedor del modelo",
    "could not reach the model provider": "no se pudo contactar con el proveedor del modelo",
    "an OpenAI-compatible profile needs a base URL":
        "un perfil compatible con OpenAI necesita una URL base",
    "an OpenAI-compatible profile needs a model name":
        "un perfil compatible con OpenAI necesita un nombre de modelo",
    "could not reach the model ({kind})": "no se pudo contactar con el modelo ({kind})",
    "the model endpoint refused the API key": "el endpoint del modelo rechazó la clave de API",
    "model endpoint error {code}": "error {code} del endpoint del modelo",
    "the model endpoint rejected the request ({code}): {value}":
        "el endpoint del modelo rechazó la petición ({code}): {value}",
    "the model endpoint answered something that is not a chat completion":
        "el endpoint del modelo respondió algo que no es un chat completion",
    "unknown model provider {provider}": "proveedor del modelo desconocido: {provider}",
    "no API key on the triage profile": "el perfil de triaje no tiene clave de API",

    # Errors: matchers
    "matchers must be a list": "las condiciones deben ser una lista",
    "at least one matcher is required": "hace falta al menos una condición",
    "at most {max} matchers": "como máximo {max} condiciones",
    "matcher #{n} must be an object": "la condición #{n} debe ser un objeto",
    "matcher #{n}: '{name}' is not a valid label name":
        "condición #{n}: «{name}» no es un nombre de etiqueta válido",
    "matcher #{n}: regex longer than {max} chars":
        "condición #{n}: la regex tiene más de {max} caracteres",
    "matcher #{n}: invalid regex: {why}": "condición #{n}: regex no válida: {why}",
    "at least one matcher must require a label value (e.g. alertname=\"X\"); this set would match "
    "every alert":
        "al menos una condición debe exigir un valor de etiqueta (p. ej. alertname=\"X\"); este "
        "conjunto coincidiría con todas las alertas",

    # Errors: an MCP server's answers
    "{name}: no answer within {timeout}s": "{name}: sin respuesta en {timeout} s",
    "{name}: could not reach the server ({kind})":
        "{name}: no se pudo contactar con el servidor ({kind})",
    "{name}: refused ({code}) — check its credential":
        "{name}: rechazado ({code}); revisa su credencial",
    "{name}: HTTP {code} for {method}": "{name}: HTTP {code} para {method}",
    "the server's stream ended without an answer": "el flujo del servidor terminó sin una respuesta",
    "the server's answer is not JSON-RPC": "la respuesta del servidor no es JSON-RPC",
    "the server's answer is not JSON": "la respuesta del servidor no es JSON",

    # Errors: messages
    "message not found": "mensaje no encontrado",
    "the attachments are no longer stored": "los archivos adjuntos ya no están guardados",
    "delivery not found": "envío no encontrado",
    "pending##delivery": "pendiente",
    "sent##delivery": "enviado",
    "only a failed delivery can be retried; this one is {status}":
        "solo se puede reintentar un envío fallido; el estado de este es {status}",
    "the channel is disabled": "el canal está desactivado",
    "unexpected error — see Shorthop's logs": "error inesperado: consulta los registros de Shorthop",
    "one line only": "una sola línea",

    # Signing in
    "Could not reach the sign-in provider. Use the password sign-in below, or try again shortly.":
        "No se pudo contactar con el proveedor de inicio de sesión. Usa el inicio de sesión con "
        "contraseña de abajo o vuelve a intentarlo en un momento.",
    "Single sign-on is not configured.": "El inicio de sesión único no está configurado.",
    "Sign-in was cancelled.": "Se canceló el inicio de sesión.",
    "Sign-in could not be verified (the request did not match this browser session). Please try "
    "again.":
        "No se pudo verificar el inicio de sesión (la petición no correspondía a esta sesión del "
        "navegador). Vuelve a intentarlo.",
    "The sign-in provider did not return an authorization code.":
        "El proveedor de inicio de sesión no devolvió un código de autorización.",
    "Sign-in could not be verified. Please try again.":
        "No se pudo verificar el inicio de sesión. Vuelve a intentarlo.",
    "That account's email address is not verified.":
        "La dirección de correo de esa cuenta no está verificada.",
    "The sign-in provider did not return an email address.":
        "El proveedor de inicio de sesión no devolvió una dirección de correo.",
    "That email domain may not sign in to Shorthop.":
        "Ese dominio de correo no puede iniciar sesión en Shorthop.",
    "Could not reach the sign-in provider to complete sign-in.":
        "No se pudo contactar con el proveedor de inicio de sesión para completar el inicio de "
        "sesión.",
    "The sign-in provider rejected the sign-in attempt.":
        "El proveedor de inicio de sesión rechazó el intento de iniciar sesión.",
    "The sign-in provider's response was incomplete.":
        "La respuesta del proveedor de inicio de sesión estaba incompleta.",
    "Could not verify the sign-in provider's response.":
        "No se pudo verificar la respuesta del proveedor de inicio de sesión.",

    # Errors: schedules, routes and escalation policies
    "a schedule needs at least one layer": "un calendario necesita al menos una capa",
    "at most 10 layers": "como máximo 10 capas",
    "layer #{n} must be an object": "la capa #{n} debe ser un objeto",
    "layer #{n}: 1–50 people": "capa #{n}: de 1 a 50 personas",
    "layer #{n}: rotation_hours must be a number": "capa #{n}: rotation_hours debe ser un número",
    "layer #{n}: rotation between 1 hour and 4 weeks":
        "capa #{n}: la rotación debe durar entre 1 hora y 4 semanas",
    "layer #{n}: start must be a local date-time like 2026-10-19T09:00":
        "capa #{n}: start debe ser una fecha y hora local como 2026-10-19T09:00",
    "layer #{n}: restriction needs start and end as HH:MM":
        "capa #{n}: la restricción necesita start y end con el formato HH:MM",
    "layer #{n}: restriction days are 0 (Monday) … 6 (Sunday)":
        "capa #{n}: los días de la restricción van de 0 (lunes) a 6 (domingo)",
    "ids must list every label rule exactly once":
        "ids debe contener todas las reglas de etiquetas, cada una exactamente una vez",
    "group_by: not label names: {names}": "group_by: no son nombres de etiquetas: {names}",
    "ids must list every route exactly once":
        "ids debe contener todas las rutas, cada una exactamente una vez",
    "a policy needs at least one step": "una política necesita al menos un paso",
    "at most {max} steps": "como máximo {max} pasos",
    "step #{n}: delay_minutes must be a number": "paso #{n}: delay_minutes debe ser un número",
    "step #{n}: delay_minutes must be between 0 and 1440":
        "paso #{n}: delay_minutes debe estar entre 0 y 1440",
    "step #{n}: a later step needs a delay, or it is the same step":
        "paso #{n}: un paso posterior necesita un retraso; si no, es el mismo paso",
    "step #{n}: needs 1–{max} targets": "paso #{n}: necesita entre 1 y {max} destinatarios",
    "step #{n}: target type must be user, team, schedule or channel":
        "paso #{n}: el tipo de destinatario debe ser user, team, schedule o channel",
    "step #{n}: reach must be one of {names}, or left out":
        "paso #{n}: reach debe ser uno de estos valores: {names}, u omitirse",
    "choose the team this policy is the default for":
        "elige el equipo para el que esta política es la predeterminada",
    "{field}: replace the placeholder {value} with your own value":
        "{field}: sustituye la variable {value} por tu propio valor",
    "a policy with that name already exists": "ya existe una política con ese nombre",
    "used by route(s): {names} — change them first":
        "en uso en estas rutas: {names}; cámbialas primero",

    # Errors: channels
    "only an admin can set up or try a phone number channel":
        "solo un administrador puede configurar o probar un canal de número de teléfono",
    "config.number: a number with its country code, e.g. +46 70 123 45 67":
        "config.number: un número con el prefijo del país, p. ej. +46 70 123 45 67",
    "config.number: check the number, {why}": "config.number: revisa el número, {why}",
    "config.method: voice or sms": "config.method: voice o sms",
    "config.channel_id: a Slack channel id (C… or G…) — pick one from the list":
        "config.channel_id: un ID de canal de Slack (C… o G…); elige uno de la lista",
    "config.to: 1–20 email addresses": "config.to: de 1 a 20 direcciones de correo",
    "config.to: not email addresses: {names}": "config.to: no son direcciones de correo: {names}",
    "config.url must be an http(s) URL": "config.url debe ser una URL http(s)",
    "config.url: {err}": "config.url: {err}",
    "config.method: one of {names}": "config.method: uno de estos valores: {names}",
    "config.headers: an object of up to 20 name: value pairs":
        "config.headers: un objeto con un máximo de 20 pares nombre: valor",
    "config.headers: '{name}' is not a valid header name":
        "config.headers: «{name}» no es un nombre de cabecera válido",
    "config.headers: '{name}' is set by Shorthop": "config.headers: «{name}» lo define Shorthop",
    "config.headers: '{name}' has no stored value to keep":
        "config.headers: «{name}» no tiene ningún valor guardado que conservar",
    "config.headers: the value of '{name}' is not allowed":
        "config.headers: el valor de «{name}» no está permitido",
    "config.body_template: a string of up to 10000 characters":
        "config.body_template: una cadena de 10000 caracteres como máximo",
    "config.body_template: {why}": "config.body_template: {why}",
    "config.events: a list of {names}": "config.events: una lista con estos valores posibles: {names}",
    "a channel's kind cannot change — create a new one":
        "el tipo de un canal no se puede cambiar: crea uno nuevo",
    "a channel with that name already exists": "ya existe un canal con ese nombre",
    "used by triage profile(s): {names}": "en uso en estos perfiles de triaje: {names}",
    "used by messages key(s): {names}": "en uso en estas claves de mensajes: {names}",
    "only webhook channels have a signing secret":
        "solo los canales webhook tienen un secreto de firma",
    "Slack: {why}": "Slack: {why}",
    "Jira: {why}": "Jira: {why}",
    "equal: not label names: {names}": "equal: no son nombres de etiquetas: {names}",
    "{what} {obj_id} does not exist": "no existe: {what} {obj_id}",

    # Errors: providers for texts and calls
    "{label}: must be text": "{label}: debe ser texto",
    "{label}: {why}": "{label}: {why}",
    "still needed: {names}": "aún falta: {names}",
    "Account SID: needed with an API key (AC…)": "Account SID: necesario con una clave de API (AC…)",
    "Texts come from: Twilio does not send texts from Australia (au1). Leave it empty, or use a "
    "key from us1 or ie1":
        "Origen de los SMS: Twilio no envía SMS desde Australia (au1). Déjalo vacío o usa una "
        "clave de us1 o ie1",
    "it can neither text nor call yet: fill in what texts, or calls, need":
        "aún no puede enviar SMS ni llamar: rellena lo que necesitan los SMS o las llamadas",
    "no such provider": "ese proveedor no existe",
    "name: give it a name": "name: ponle un nombre",
    "a provider with that name already exists": "ya existe un proveedor con ese nombre",
    "at most {max} providers": "como máximo {max} proveedores",
    "a provider's kind cannot change — add a new one":
        "el tipo de un proveedor no se puede cambiar: añade uno nuevo",
    "ids must list every provider exactly once":
        "ids debe contener todos los proveedores, cada uno exactamente una vez",
    "a number with its country code, e.g. +46 70 123 45 67":
        "un número con el prefijo del país, p. ej. +46 70 123 45 67",
    "check the number, {why}": "revisa el número, {why}",
    "{why}, or a name of at most 11 letters and digits":
        "{why}, o un nombre de 11 letras y cifras como máximo",
    "an http(s) URL": "una URL http(s)",
    "the whole private.key file, from -----BEGIN to END-----":
        "el archivo private.key completo, desde -----BEGIN hasta END-----",
    "letters and digits only, no spaces": "solo letras y cifras, sin espacios",
    "an ID like 1a2b3c4d-…": "un ID como 1a2b3c4d-…",
    "the Twilio account SID (AC and 32 characters)":
        "el SID de la cuenta de Twilio (AC y 32 caracteres)",
    "https://… to an MP3, WAV or OGG file": "https://… de un archivo MP3, WAV u OGG",

    # Errors: Prometheus
    "use an http(s) URL, e.g. http://prometheus.monitoring:9090":
        "usa una URL http(s), p. ej. http://prometheus.monitoring:9090",
    "the URL must not carry credentials": "la URL no debe contener credenciales",
    "host '{hostname}' is not allowed; allowed: {names} (Settings → Prometheus hosts)":
        "el host «{hostname}» no está permitido; permitidos: {names} (Ajustes → Hosts de "
        "Prometheus)",
    "Prometheus host is not allowed": "el host de Prometheus no está permitido",
    "could not reach Prometheus ({kind})": "no se pudo contactar con Prometheus ({kind})",
    "Prometheus answered HTTP {code}": "Prometheus respondió HTTP {code}",
    "Prometheus response too large": "la respuesta de Prometheus es demasiado grande",
    "Prometheus did not answer JSON": "Prometheus no respondió con JSON",
    "Prometheus reported an error": "Prometheus devolvió un error",
    "could not read Prometheus's config": "no se pudo leer la configuración de Prometheus",

    # Errors: the push relay
    "the push relay did not answer JSON": "el relay push no respondió con JSON",
    "the push relay answered without outcomes": "el relay push respondió sin resultados",
    "signed out of the push relay after going unused — open the Shorthop app on this phone to sign "
    "it in again":
        "sesión cerrada en el relay push por falta de uso: abre la aplicación Shorthop en este "
        "teléfono para volver a conectarlo",
    "signed out of the push relay on its account page — open the Shorthop app on this phone to "
    "sign it in again":
        "sesión cerrada en el relay push desde la página de la cuenta: abre la aplicación Shorthop "
        "en este teléfono para volver a conectarlo",
    "no push relay is configured": "no hay ningún relay push configurado",

    # Why a route matched, or did not
    "disabled##route": "desactivada",
    "not from one of this route's integrations":
        "no viene de ninguna de las integraciones de esta ruta",
    "{matcher} does not match": "{matcher} no coincide",
    "all matchers match": "todas las condiciones coinciden",
    "catch-all (no matchers)": "lo recoge todo (sin condiciones)",

    # Errors: runbooks and suggestions
    "only the alert's team can edit its runbook": "solo el equipo de la alerta puede editar su runbook",
    "that is not a suggestion on this alert": "esa sugerencia no es de esta alerta",
    "suggestion not found": "sugerencia no encontrada",
    "verdict must be right or wrong": "verdict debe ser right o wrong",
    "no runbook for this alert yet": "esta alerta aún no tiene runbook",
    "the title is longer than {max} characters": "el título tiene más de {max} caracteres",
    "the runbook is longer than {max} characters": "el runbook tiene más de {max} caracteres",
    "a runbook needs some text — what to check, what fixes it":
        "un runbook necesita algo de texto: qué comprobar y cómo se corrige",
    "no alert with that signature": "no hay ninguna alerta con esa firma",

    # Errors: schedules and overrides
    "layer '{name}': user {uid} does not exist": "capa «{name}»: el usuario {uid} no existe",
    "team does not exist": "el equipo no existe",
    "a schedule with that name already exists": "ya existe un calendario con ese nombre",
    "used by escalation policy(ies): {names}": "en uso en estas políticas de escalado: {names}",
    "you can take a shift yourself; putting someone else on call needs config:write":
        "puedes hacerte cargo de un turno; para poner de guardia a otra persona hace falta "
        "config:write",
    "user does not exist": "el usuario no existe",
    "ends_at must be after starts_at": "ends_at debe ser posterior a starts_at",
    "that window is already over": "ese periodo ya ha terminado",
    "an override may last at most {max} days": "una sustitución puede durar como máximo {max} días",
    "override not found": "sustitución no encontrada",
    "only the person covering, whoever created it, or config:write may remove it":
        "solo puede quitarla la persona que cubre el turno, quien la creó o config:write",
    "unknown timezone '{timezone}' — use an IANA name like Europe/Stockholm":
        "zona horaria desconocida: «{timezone}»; usa un nombre IANA como Europe/Stockholm",

    # Errors: settings
    "relay_url: https://host — no path, e.g. https://relay.shorthop.io":
        "relay_url: https://host, sin ruta, p. ej. https://relay.shorthop.io",
    "relay_key: the installation key from shorthop.io (shr_…)":
        "relay_key: la clave de instalación de shorthop.io (shr_…)",
    "{key}: the token Slack shows, starting {prefix}":
        "{key}: el token que muestra Slack, que empieza por {prefix}",
    "incident_levels: {why}": "incident_levels: {why}",
    "smtp_host: a host name, e.g. smtp.example.com (no scheme or port)":
        "smtp_host: un nombre de host, p. ej. smtp.example.com (sin esquema ni puerto)",
    "smtp_from: an address, or 'Name <address>'": "smtp_from: una dirección, o «Nombre <dirección>»",
    "to: an email address": "to: una dirección de correo",
    "'{raw}' — give only a host name or IP, no scheme, port or path":
        "«{raw}»: indica solo un nombre de host o una IP, sin esquema, puerto ni ruta",
    "{key}: line breaks are not allowed": "{key}: no se permiten saltos de línea",
    "{why} (needs {scope})": "{why} (requiere {scope})",

    # Errors: Slack
    "could not reach Slack ({kind})": "no se pudo contactar con Slack ({kind})",
    "Slack is not set up (Settings → Slack: bot token)":
        "Slack no está configurado (Ajustes → Slack: token del bot)",
    "no Slack user has the email {email}": "ningún usuario de Slack tiene el correo {email}",
    "that person no longer exists or is disabled": "esa persona ya no existe o está desactivada",
    "Slack did not open a DM": "Slack no abrió un mensaje directo",
    "the channel no longer exists": "el canal ya no existe",
    "the channel has no Slack channel set": "el canal no tiene ningún canal de Slack definido",
    "Shorthop could not tell who you are in Slack": "Shorthop no pudo determinar quién eres en Slack",
    "Shorthop could not look you up in Slack: {why}": "Shorthop no pudo buscarte en Slack: {why}",
    "you are in another Slack workspace — act on this in Shorthop instead":
        "estás en otro espacio de trabajo de Slack: actúa sobre esto en Shorthop",
    "bots and deactivated users cannot act on incidents":
        "los bots y los usuarios desactivados no pueden actuar sobre los incidentes",
    "Shorthop could not read your Slack email (the app needs the users:read.email scope — see "
    "Settings → Slack)":
        "Shorthop no pudo leer tu correo de Slack (la aplicación necesita el permiso "
        "users:read.email; consulta Ajustes → Slack)",
    "{email} is not a Shorthop user — ask an admin to invite you (People → Invite), then try again":
        "{email} no es un usuario de Shorthop: pide a un administrador que te invite (Personas → "
        "Invitar) y vuelve a intentarlo",
    "your Shorthop account is disabled": "tu cuenta de Shorthop está desactivada",
    "your Shorthop role ({role}) may not do that — it needs {scope}":
        "tu rol de Shorthop ({role}) no puede hacer eso: requiere {scope}",
    "give the incident number, e.g. 42": "indica el número del incidente, p. ej. 42",
    "no incident #{n}": "no existe el incidente #{n}",
    "the app is not in that channel — invite it (/invite @Shorthop), or for a public channel give "
    "the app the chat:write.public scope":
        "la aplicación no está en ese canal: invítala (/invite @Shorthop) o, si el canal es "
        "público, dale a la aplicación el permiso chat:write.public",
    "that channel does not exist, or it is private and the app is not in it":
        "ese canal no existe, o es privado y la aplicación no está en él",
    "the bot token was refused — check Settings → Slack":
        "el token del bot fue rechazado: revisa Ajustes → Slack",
    "no bot token — check Settings → Slack": "no hay token del bot: revisa Ajustes → Slack",
    "the bot token belongs to an app that was uninstalled":
        "el token del bot pertenece a una aplicación que se desinstaló",
    "the Slack app is missing a scope — reinstall it from the manifest in Settings → Slack":
        "a la aplicación de Slack le falta un permiso: vuelve a instalarla con el manifiesto de "
        "Ajustes → Slack",
    "no Slack user has that email": "ningún usuario de Slack tiene ese correo",
    "Slack rate-limited the app; it is retried":
        "Slack ha limitado la frecuencia de la aplicación; se vuelve a intentar",
    "that team does not exist any more": "ese equipo ya no existe",

    # Status pages
    "3 to 40 lower-case letters, digits and dashes": "de 3 a 40 letras minúsculas, cifras y guiones",
    "Watch check": "Comprobación de Watch",
    "{what} not found": "no se encuentra: {what}",
    "No source yet": "Aún sin fuente",
    "Not checked yet": "Aún sin comprobar",
    "Shorthop has stopped checking": "Shorthop ha dejado de comprobar",
    "source {value}: {why}": "fuente {value}: {why}",
    "source {value}: choose a Watch check": "fuente {value}: elige una comprobación de Watch",
    "a page with that name already exists": "ya existe una página con ese nombre",
    "take the public page down first": "retira antes la página pública",
    "the public page is still being taken down; try again in a moment":
        "la página pública aún se está retirando; vuelve a intentarlo en un momento",
    "ids must list every component of the page exactly once":
        "ids debe contener todos los componentes de la página, cada uno exactamente una vez",
    "that status page does not exist": "esa página de estado no existe",
    "this component is named in updates on its page; it cannot move":
        "este componente aparece en mensajes de su página; no se puede trasladar",
    "public pages are hosted through the push relay — set Settings → Push relay first":
        "las páginas públicas se alojan a través del relay push: configura antes Ajustes → Relay "
        "push",
    "add a component first; an empty page tells nobody anything":
        "añade antes un componente; una página vacía no le dice nada a nadie",
    "must not be blank": "no puede estar en blanco",
    "not read from the push relay yet": "aún no se ha leído del relay push",
    "the Watch check no longer exists": "la comprobación de Watch ya no existe",
    "the push relay could not be asked": "no se pudo consultar al relay push",
    "the check is paused": "la comprobación está en pausa",
    "checking in": "da señales",
    "not checking in": "no da señales",
    "never pinged": "nunca ha dado señales",
    "component_ids: not all of them are on this page": "component_ids: no todos están en esta página",
    "this page is not public, so nobody would see the update":
        "esta página no es pública, así que nadie vería el mensaje",
    "that incident does not exist": "ese incidente no existe",
    "choose which components are affected": "elige qué componentes están afectados",
    "an event needs at least one update; delete the event instead":
        "un evento necesita al menos un mensaje; en ese caso, elimina el evento",

    # A provider's answers
    "could not reach {name} ({kind})": "no se pudo contactar con {name} ({kind})",
    "it refused the username, password or number": "rechazó el usuario, la contraseña o el número",
    "{why}. A key works only in the region it was made in: check Region":
        "{why}. Una clave solo funciona en la región donde se creó: revisa Región",
    "{name} answered HTTP {code}: {why}": "{name} respondió HTTP {code}: {why}",
    "{name} answered HTTP {code}": "{name} respondió HTTP {code}",

    # A provider's form
    "Your number with its country code, or a name of at most 11 letters and digits where the "
    "country allows it. Empty = no texts.":
        "Tu número con el prefijo del país, o un nombre de 11 letras y cifras como máximo donde el "
        "país lo permita. Vacío = sin SMS.",
    "A number your provider lets you call from. Empty = no calls.":
        "Un número desde el que tu proveedor te permita llamar. Vacío = sin llamadas.",
    "Any other provider, or a service of your own: Shorthop sends the number and the text to your "
    "URL as JSON. Any 2xx answer means it was taken.":
        "Cualquier otro proveedor, o un servicio propio: Shorthop envía el número y el texto a tu "
        "URL como JSON. Cualquier respuesta 2xx significa que se ha aceptado.",
    "Empty = no texts.": "Vacío = sin SMS.",
    "URL for texts": "URL para los SMS",
    "Body for texts": "Cuerpo para los SMS",
    "JSON with placeholders inside quotes: {{to}} {{to_digits}} (without +) {{from}} {{text}} "
    "{{title}} {{body}} {{url}} {{language}} (en, fr, it, es, de, pt). Empty = Shorthop's own JSON "
    "with all of them.":
        "JSON con variables entre comillas: {{to}} {{to_digits}} (sin +) {{from}} {{text}} "
        "{{title}} {{body}} {{url}} {{language}} (en, fr, it, es, de, pt). Vacío = el JSON propio "
        "de Shorthop, con todas ellas.",
    "Empty = no calls.": "Vacío = sin llamadas.",
    "URL for calls": "URL para las llamadas",
    "Body for calls": "Cuerpo para las llamadas",
    "The same placeholders; {{text}} is what to say.":
        "Las mismas variables; {{text}} es lo que hay que decir.",
    "Headers": "Cabeceras",
    "One per line, e.g. your API key.": "Una por línea, p. ej. tu clave de API.",
    "Texts come from": "Origen de los SMS",
    "Calls come from": "Origen de las llamadas",
    "Sent as {{from}}.": "Se envía como {{from}}.",
    "unknown placeholder {{{{{value}}}}}": "variable desconocida {{{{{value}}}}}",
    "does not become valid JSON; placeholders belong inside quotes":
        "no produce un JSON válido; las variables van entre comillas",
    "one header per line, as Name: value": "una cabecera por línea, con la forma Nombre: valor",
    "{name} is set by Shorthop": "{name} lo define Shorthop",
    "Texts, and calls that read the incident aloud. Worldwide.":
        "SMS, y llamadas que leen el incidente en voz alta. En todo el mundo.",
    "API key SID": "SID de la clave de API",
    "SK…, or the account SID (AC…) with its auth token.":
        "SK…, o el SID de la cuenta (AC…) con su auth token.",
    "API key secret": "Secreto de la clave de API",
    "AC… Needed with an API key.": "AC… Necesario con una clave de API.",
    "Account SID": "Account SID",
    "Where the API key or auth token was made: a key works only in its own region. us1 = United "
    "States, ie1 = Ireland, au1 = Australia (calls only).":
        "Dónde se creó la clave de API o el auth token: una clave solo funciona en su propia "
        "región. us1 = Estados Unidos, ie1 = Irlanda, au1 = Australia (solo llamadas).",
    "the Twilio account SID is missing (AC…)": "falta el SID de la cuenta de Twilio (AC…)",
    "Texts, and calls that read the incident aloud. Worldwide. Calls need an application with "
    "Voice switched on (Vonage dashboard → Applications), its private key, and your number linked "
    "to it.":
        "SMS, y llamadas que leen el incidente en voz alta. En todo el mundo. Las llamadas "
        "necesitan una aplicación con Voice activado (panel de Vonage → Applications), su clave "
        "privada y tu número asociado a ella.",
    "API key": "Clave de API",
    "API secret": "Secreto de API",
    "Application ID": "ID de la aplicación",
    "For calls.": "Para las llamadas.",
    "Application private key": "Clave privada de la aplicación",
    "For calls: the whole private.key file.": "Para las llamadas: el archivo private.key completo.",
    "Vonage refused the text (status {why})": "Vonage rechazó el SMS (estado {why})",
    "Texts, and calls that read the incident aloud. Worldwide. Uses an access key of your Sinch "
    "project; texts also need a Conversation API app with the SMS channel.":
        "SMS, y llamadas que leen el incidente en voz alta. En todo el mundo. Usa una clave de "
        "acceso de tu proyecto de Sinch; los SMS también necesitan una aplicación de Conversation "
        "API con el canal SMS.",
    "Project ID": "ID del proyecto",
    "Access key ID": "ID de la clave de acceso",
    "Access key secret": "Secreto de la clave de acceso",
    "Region": "Región",
    "Where your Conversation app was made.": "Dónde se creó tu aplicación de Conversation.",
    "Conversation app ID": "ID de la aplicación de Conversation",
    "For texts.": "Para los SMS.",
    "Voice": "Voz",
    "Who reads the incident aloud in English. Empty = Emma. Other languages have a voice of their "
    "own.":
        "Quién lee el incidente en voz alta en inglés. Vacío = Emma. Los demás idiomas tienen su "
        "propia voz.",
    "Sinch gave no access token": "Sinch no dio ningún token de acceso",
    "Texts, and calls that ring and play a sound. Swedish. It cannot read text aloud, so let a "
    "text say what happened.":
        "SMS, y llamadas que suenan y reproducen un sonido. Servicio sueco. No puede leer texto en "
        "voz alta, así que deja que un SMS diga qué ha pasado.",
    "API username": "Nombre de usuario de la API",
    "From your 46elks dashboard.": "En tu panel de 46elks.",
    "API password": "Contraseña de la API",
    "Sound to play": "Sonido que se reproduce",
    "https address of an MP3, WAV or OGG file. Empty = tones.":
        "Dirección https de un archivo MP3, WAV u OGG. Vacío = tonos.",
    "46elks could not send the text": "46elks no pudo enviar el SMS",
    "46elks could not make the call": "46elks no pudo hacer la llamada",
    "unexpected error ({kind})": "error inesperado ({kind})",

    # Why a text or call did not go out
    "calling##by phone": "las llamadas",
    "texting": "los SMS",
    "{what} is not set up for {name}": "falta configurar {what} en {name}",
    "{what} is not set up (Channels → Texts and calls)":
        "falta configurar {what} (Canales → SMS y llamadas)",
    "there is no phone number with a country code (My account → Profile)":
        "no hay ningún número de teléfono con el prefijo del país (Mi cuenta → Perfil)",
    "it has too few digits for its country": "tiene menos cifras de las que corresponden a su país",
    "it has too many digits for its country": "tiene más cifras de las que corresponden a su país",
    "it has the wrong number of digits for its country":
        "su cantidad de cifras no es la que corresponde a su país",
    "its country code does not exist": "su prefijo de país no existe",

    # Errors: AI triage
    "a built-in profile needs a model provider (anthropic or openai_compatible)":
        "un perfil integrado necesita un proveedor del modelo (anthropic u openai_compatible)",
    "an OpenAI-compatible profile needs a base URL and a model name":
        "un perfil compatible con OpenAI necesita una URL base y un nombre de modelo",
    "the model URL": "la URL del modelo",
    "an Anthropic profile needs an API key": "un perfil de Anthropic necesita una clave de API",
    "unknown level {min_level}": "nivel desconocido: {min_level}",
    "{key}: not one of Shorthop's read tools":
        "{key}: no es una de las herramientas de lectura de Shorthop",
    "{key}: no such MCP server": "{key}: ese servidor MCP no existe",
    "{name} does not offer a tool named {name2} — refresh its tool list":
        "{name} no ofrece ninguna herramienta llamada {name2}: actualiza su lista de herramientas",
    "a webhook triage profile needs a webhook channel to send to":
        "un perfil de triaje por webhook necesita un canal webhook al que enviar",
    "channel {name} is a {kind} channel — triage needs a webhook channel":
        "el canal {name} es de tipo {kind}: el triaje necesita un canal webhook",
    "the maximum window must be at least the collection window":
        "la espera máxima debe ser igual o superior a la espera inicial",
    "merge labels: not label names: {names}":
        "etiquetas de agrupación: no son nombres de etiquetas: {names}",
    "at most {max} merge labels": "como máximo {max} etiquetas de agrupación",
    "a triage profile with that name already exists": "ya existe un perfil de triaje con ese nombre",
    "{why}, after the first note (an update)": "{why}, después de la primera nota (una actualización)",
    "triage profile not found": "perfil de triaje no encontrado",
    "the triage profile was deleted before this job ran":
        "el perfil de triaje se eliminó antes de que se ejecutara esta tarea",
    "unsupported triage mode {mode}": "modo de triaje no admitido: {mode}",
    "triage profile {name} has no channel": "el perfil de triaje {name} no tiene canal",
    "channel {name} is switched off": "el canal {name} está desactivado",
    "opened first; #{n} is more urgent, so it carries the triage":
        "se abrió primero; #{n} es más urgente, así que el triaje va en él",
    "policy or channel not found": "política o canal no encontrados",
    "channel {name} is not a webhook channel": "el canal {name} no es un canal webhook",
    "channel {name} is not in the first step of {name2}":
        "el canal {name} no está en el primer paso de {name2}",
    "step 1 of {name} pages only {name2} — add a person to it first, or nobody would be paged when "
    "it fires":
        "el paso 1 de {name} solo avisa a {name2}: añade antes una persona, o no se avisaría a "
        "nadie cuando se active",
    "the MCP server URL must be http(s)": "la URL del servidor MCP debe ser http(s)",
    "the MCP server URL": "la URL del servidor MCP",
    "a header credential needs a valid header name":
        "una credencial de cabecera necesita un nombre de cabecera válido",
    "built-in triage is switched off (AI triage page)":
        "el triaje integrado está desactivado (página Triaje con IA)",
    "{value} is below the profile's minimum {min_level}":
        "{value} está por debajo del mínimo del perfil, {min_level}",
    "the profile's budget of {max_jobs_per_hour} runs an hour is used up":
        "se ha agotado el presupuesto del perfil: {max_jobs_per_hour} ejecuciones por hora",
    "MCP server not found": "servidor MCP no encontrado",
    "the model declined ({why})": "el modelo se negó a responder ({why})",
    "an MCP server with that name already exists": "ya existe un servidor MCP con ese nombre",
    "used by triage profile(s): {names} — take its tools off them first":
        "en uso en estos perfiles de triaje: {names}; quítales antes sus herramientas",
    "incident not found": "incidente no encontrado",
    "its route has no triage profile — pick one": "su ruta no tiene perfil de triaje: elige uno",
    "triage profile {name} is switched off": "el perfil de triaje {name} está desactivado",
    "a triage of this incident is already queued": "ya hay un triaje de este incidente en cola",
    "same alert": "misma alerta",
    "usually fires together ({percent}%)": "suelen activarse juntas ({percent} %)",
    "{why} as #{n}": "{why}, igual que #{n}",
    "{why} with #{n}": "relacionado con #{n}: {why}",

    # Errors: Shorthop Watch
    "integration not found": "integración no encontrada",
    "only a Prometheus integration has a Watchdog to forward":
        "solo una integración de Prometheus tiene un Watchdog que reenviar",
    "the push relay returned a ping URL this server does not accept":
        "el relay push devolvió una URL de ping que este servidor no acepta",
    "{name} already forwards its Watchdog to a Watch check":
        "{name} ya reenvía su Watchdog a una comprobación de Watch",
    "interval_s: how often the check is pinged, in seconds":
        "interval_s: cada cuánto recibe un ping la comprobación, en segundos",
    "that check already receives {name}'s Watchdog": "esa comprobación ya recibe el Watchdog de {name}",
    "Shorthop Watch runs on the push relay — set Settings → Push relay first":
        "Shorthop Watch funciona en el relay push: configura antes Ajustes → Relay push",
    "could not reach the push relay ({kind})": "no se pudo contactar con el relay push ({kind})",
    "the push relay rejected this install's key — check Settings → Push relay":
        "el relay push rechazó la clave de esta instalación: revisa Ajustes → Relay push",
    "the push relay answered HTTP {code}": "el relay push respondió HTTP {code}",

    # A field that is not valid
    "Field may not be null.": "El campo no puede ser null.",
    "Invalid input type.": "Tipo de entrada no válido.",
    "Invalid input.": "Entrada no válida.",
    "Invalid value.": "Valor no válido.",
    "Length must be between {min} and {max}.": "La longitud debe estar entre {min} y {max}.",
    "Length must be {equal}.": "La longitud debe ser {equal}.",
    "Longer than maximum length {max}.": "Supera la longitud máxima de {max}.",
    "Missing data for required field.": "Falta un campo obligatorio.",
    "Must be greater than or equal to {min} and less than or equal to {max}.":
        "Debe ser mayor o igual que {min} y menor o igual que {max}.",
    "Must be greater than or equal to {min}.": "Debe ser mayor o igual que {min}.",
    "Must be less than or equal to {max}.": "Debe ser menor o igual que {max}.",
    "Must be one of: {choices}.": "Debe ser uno de estos valores: {choices}.",
    "Not a valid URL.": "No es una URL válida.",
    "Not a valid boolean.": "No es un booleano válido.",
    "Not a valid date.": "No es una fecha válida.",
    "Not a valid datetime.": "No es una fecha y hora válida.",
    "Not a valid email address.": "No es una dirección de correo válida.",
    "Not a valid integer.": "No es un número entero válido.",
    "Not a valid list.": "No es una lista válida.",
    "Not a valid mapping type.": "No es un objeto clave-valor válido.",
    "Not a valid number.": "No es un número válido.",
    "Not a valid string.": "No es una cadena de texto válida.",
    "Shorter than minimum length {min}.": "No alcanza la longitud mínima de {min}.",
    "String does not match expected pattern.": "La cadena no coincide con el patrón esperado.",
    "Unknown field.": "Campo desconocido.",

    # What was not found
    "channel##thing": "canal",
    "component##thing": "componente",
    "escalation policy##thing": "política de escalado",
    "event##thing": "evento",
    "inhibition##thing": "inhibición",
    "integration##thing": "integración",
    "label rule##thing": "regla de etiquetas",
    "route##thing": "ruta",
    "schedule##thing": "calendario",
    "status page##thing": "página de estado",
    "team##thing": "equipo",
    "token##thing": "token",
    "triage profile##thing": "perfil de triaje",
    "update##thing": "mensaje",
    "user##thing": "usuario",
}
