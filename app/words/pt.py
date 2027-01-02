"""Portuguese (Brazil). "Você"; the on-call words are those of the glossary in CLAUDE.md, M8:
page = acionar / acionamento, acknowledge = reconhecer, on call = de plantão, schedule = escala."""

WORDS = {
    # The sign-in page
    "sign in": "entrar",
    "Alerts and on-call.": "Alertas e plantões.",
    "Sign in with a password (break-glass)": "Entrar com uma senha (acesso de emergência)",
    "Email": "E-mail",
    "Password": "Senha",
    "Sign in": "Entrar",
    "Sign in with {name}": "Entrar com {name}",
    "Too many failed sign-ins — wait 15 minutes and try again.":
        "Muitas tentativas sem sucesso. Espere 15 minutos e tente de novo.",
    "Wrong email or password.": "E-mail ou senha incorretos.",
    "{email} has no Shorthop account. Ask an admin to invite you.":
        "{email} não tem conta no Shorthop. Peça um convite a um administrador.",

    # Push, texts and calls
    "Firing: {what}": "Disparado: {what}",
    "Still firing: {what}": "Ainda ativo: {what}",
    "Resolved: {what}": "Resolvido: {what}",
    "Test: {what}": "Teste: {what}",
    "Resolved.": "Resolvido.",
    "Resolved by {who}.": "Resolvido por {who}.",
    "All alerts resolved.": "Todos os alertas foram resolvidos.",
    "{n} open alerts.": ("{n} alerta aberto.", "{n} alertas abertos."),
    "This is Shorthop. {title}. {body}": "Aqui é o Shorthop. {title}. {body}",
    "and##spoken": "e",
    "Shorthop: an incident needs your attention": "Shorthop: um incidente precisa da sua atenção",

    # The history of an alert, and a moved incident
    "First time this alert has fired.": "É a primeira vez que este alerta dispara.",
    "Seen {n} times before.": ("Já visto {n} vez.", "Já visto {n} vezes."),
    "Last fixed by {who}: {what}": "Última correção, por {who}: {what}",
    "Last fixed: {what}": "Última correção: {what}",
    "Moved to this team by {who} from {rest}.": "Movido para esta equipe por {who}, vindo de {rest}.",
    "Moved to this team.": "Movido para esta equipe.",
    "Moved to this team by {who}.": "Movido para esta equipe por {who}.",
    "fixed": "corrigido", "restarted": "reiniciado", "scaled": "capacidade ajustada",
    "config change": "mudança de configuração", "rollback": "rollback",
    "upstream": "causa externa", "false positive": "falso positivo", "no action": "nenhuma ação",
    "other": "outro",

    # Email about an incident
    "FIRING": "DISPARADO", "STILL FIRING": "AINDA ATIVO", "RESOLVED": "RESOLVIDO", "TEST": "TESTE",
    "Incident #{n}: {title}": "Incidente #{n}: {title}",
    "Status: {status}": "Status: {status}",
    "triggered##incident": "disparado", "acknowledged##incident": "reconhecido",
    "resolved##incident": "resolvido",
    "firing##alert": "ativo", "acknowledged##alert": "reconhecido", "resolved##alert": "resolvido",
    "Acknowledged by {who}": "Reconhecido por {who}",
    "Open in Shorthop: {url}": "Abrir no Shorthop: {url}",
    "Alerts ({open} open of {total}):": "Alertas (abertos: {open} de {total}):",
    "runbook: {url}": "runbook: {url}",
    "…and {n} more": "…e mais {n}",

    # Other email
    "[ON CALL] You are now on call for {schedule}": "[PLANTÃO] Você está de plantão agora: {schedule}",
    "You are on call for {schedule}.": "Você está de plantão: {schedule}.",
    "You are on call for {schedule} until {when} ({zone}).":
        "Você está de plantão: {schedule}, até {when} ({zone}).",
    "Schedule: {url}": "Escala: {url}",
    "[TEST] Shorthop email settings": "[TESTE] Configurações de e-mail do Shorthop",
    "This is a test from Shorthop, sent by {who}.\nIf you can read it, Shorthop can send email.":
        "Este é um teste do Shorthop, enviado por {who}.\nSe você consegue ler, o Shorthop pode enviar e-mails.",
    "[TEST] Shorthop channel {name}": "[TESTE] Canal do Shorthop {name}",
    "A test from Shorthop for channel '{name}'.\nSent by {who}.":
        "Um teste do Shorthop para o canal “{name}”.\nEnviado por {who}.",
    "{name}'s phone \"{phone}\"": "O celular “{phone}”, de {name},",
    "A phone, \"{phone}\",": "Um celular, “{phone}”,",
    "[Shorthop] {phone} will stop receiving pages on {date}":
        "[Shorthop] {phone} deixará de receber acionamentos em {date}",
    "[Shorthop] {phone} will stop receiving pages soon":
        "[Shorthop] {phone} deixará de receber acionamentos em breve",
    "{whose} has not been used with Shorthop for a month.":
        "{whose} não é usado com o Shorthop há um mês.",
    "Unless the Shorthop app is opened on it, it is signed out of the push relay on {date} and stops "
    "receiving pages. Opening the app once is enough.":
        "Se o app do Shorthop não for aberto nele, ele será desconectado do relay de push em {date} e "
        "deixará de receber acionamentos. Basta abrir o app uma vez.",
    "Unless the Shorthop app is opened on it, it is soon signed out of the push relay and stops "
    "receiving pages. Opening the app once is enough.":
        "Se o app do Shorthop não for aberto nele, ele será desconectado do relay de push em breve e "
        "deixará de receber acionamentos. Basta abrir o app uma vez.",
    "If the phone is no longer used, unpair it in Shorthop (My account → Phones) to free its seat now.":
        "Se o celular não é mais usado, despareie-o no Shorthop (Minha conta → Celulares) para liberar a "
        "vaga agora.",
    "[Shorthop] {phone} was signed out and no longer receives pages":
        "[Shorthop] {phone} foi desconectado e não recebe mais acionamentos",
    "{whose} no longer has the Shorthop app (or its notifications were reset), so it was signed out of "
    "the push relay.":
        "{whose} não tem mais o app do Shorthop (ou as notificações foram redefinidas), por isso foi "
        "desconectado do relay de push.",
    "{whose} was signed out on the push relay's account page.":
        "{whose} foi desconectado na página da conta do relay de push.",
    "{whose} went unused for two months and was signed out of the push relay.":
        "{whose} ficou dois meses sem uso e foi desconectado do relay de push.",
    "It receives no pages until the Shorthop app is opened on it again.":
        "Ele não receberá acionamentos até que o app do Shorthop seja aberto nele de novo.",

    # Test messages
    "Test from Shorthop": "Teste do Shorthop",
    "Test from Shorthop channel {name}": "Teste do canal do Shorthop {name}",
    "This is a test for {name}.": "Este é um teste para {name}.",
    "If you can read this, Shorthop can text you.":
        "Se você consegue ler isto, o Shorthop pode enviar SMS para você.",
    "If you can hear this, Shorthop can call you.": "Se você está ouvindo isto, o Shorthop pode ligar para você.",
    ":wave: A test from Shorthop — this is where its incidents will appear.":
        ":wave: Um teste do Shorthop: é aqui que os incidentes vão aparecer.",
    "Sent by {who}": "Enviado por {who}",
    ":wave: A test from Shorthop channel *{name}*, sent by {who}. Incidents routed here will appear like "
    "this, with buttons to act on them.":
        ":wave: Um teste do canal do Shorthop *{name}*, enviado por {who}. Os incidentes encaminhados para "
        "cá vão aparecer assim, com botões para agir.",

    # The Slack message
    "Triggered": "Disparado", "Acknowledged": "Reconhecido", "Resolved": "Resolvido",
    "Resolved by {who}": "Resolvido por {who}",
    "{level} (set by hand)": "{level} (definido manualmente)",
    "team {name}": "equipe {name}", "no team": "sem equipe",
    "{open} of {total} alert(s) open": "alertas abertos: {open} de {total}",
    "opened {when}": "aberto {when}",
    "next escalation {when}": "próximo escalonamento {when}",
    "Silenced until {when} by {who} — nothing is sent and escalation is on hold":
        "Silenciado até {when} por {who}. Nada é enviado e o escalonamento está suspenso",
    "Silenced until {when} by {who} — if it flaps back, nobody is paged":
        "Silenciado até {when} por {who}. Se voltar a disparar, ninguém será acionado",
    "Moved by {who} from {rest}": "Movido por {who}, vindo de {rest}",
    "Moved by {who}": "Movido por {who}",
    "(resolved)##alert": "(resolvido)",
    "runbook": "runbook",
    "Runbook — {title}": "Runbook: {title}",
    "What fixed it?": "O que corrigiu?", "What fixed it?##title": "O que corrigiu",
    "Add note": "Adicionar nota", "Add note…": "Adicionar nota…",
    "End silence": "Encerrar silêncio", "Silence…": "Silenciar…",
    "Open in Shorthop": "Abrir no Shorthop",
    "Acknowledge": "Reconhecer", "Resolve…": "Resolver…", "Level": "Nível",
    "Move team…": "Mudar de equipe…", "Escalate now": "Escalonar agora",
    "Add responder…": "Adicionar respondente…",
    ":bell: You are paged about this incident": ":bell: Este incidente precisa de você",
    ":rotating_light: Still not acknowledged — you are paged again":
        ":rotating_light: Ainda sem reconhecimento: novo acionamento para você",

    # Slack threads: what happened
    "{line}: {note}": "{line}: {note}",
    ":white_check_mark: Acknowledged by {who}": ":white_check_mark: Reconhecido por {who}",
    ":arrow_right: Moved by {who}: {change}; {outcome}": ":arrow_right: Movido por {who}: {change}; {outcome}",
    "paging the new team now": "acionando a nova equipe agora",
    "still acknowledged, nobody paged": "continua reconhecido, ninguém foi acionado",
    "{line}; {n} queued pages to the old team cancelled": (
        "{line}; {n} acionamento na fila da equipe anterior cancelado",
        "{line}; {n} acionamentos na fila da equipe anterior cancelados"),
    ":wrench: What fixed it ({who}): {what}": ":wrench: O que corrigiu ({who}): {what}",
    ":label: Level set by {who}: {old} → {new}": ":label: Nível definido por {who}: {old} → {new}",
    "no level": "sem nível", "no severity": "sem gravidade",
    ":sos: {who} added responder {added}": ":sos: {who} adicionou respondente: {added}",
    "on call for {schedule}": "de plantão ({schedule})",
    ":robot_face: Suggestion from {who} (unverified): {text}":
        ":robot_face: Sugestão de {who} (não verificada): {text}",
    ":zzz: Silenced for {span} by {who}": ":zzz: Silenciado por {span} ({who})",
    ":zzz: Alert {alert} silenced for {span} by {who}": ":zzz: Alerta {alert} silenciado por {span} ({who})",
    ":bell: Silence ended by {who}": ":bell: Silêncio encerrado por {who}",
    ":bell: Silence on alert {alert} ended by {who}": ":bell: Silêncio do alerta {alert} encerrado por {who}",
    "{n} days": ("{n} dia", "{n} dias"),
    ":large_green_circle: Resolved by {who}": ":large_green_circle: Resolvido por {who}",
    ":large_green_circle: Resolved — every alert cleared":
        ":large_green_circle: Resolvido: todos os alertas terminaram",
    ":rotating_light: Escalated — step {n}: {who}": ":rotating_light: Escalonado, etapa {n}: {who}",
    "nobody reachable": "ninguém pôde ser contatado",
    ":warning: Could not reach {who} by phone — {did}":
        ":warning: Não foi possível falar com {who} pelo telefone: {did}",
    "sending their delayed pages now": "enviando agora os acionamentos que estavam com atraso",
    "they were told another way": "o aviso já chegou por outro meio",
    "and email failed too": "e o e-mail também falhou",
    "emailing them instead": "enviando um e-mail no lugar",
    "texting them instead": "enviando um SMS no lugar",
    "{did}, and texting them": "{did}, e também um SMS",
    ":sparkles: Part of a burst of {n} incidents — triage is on #{number}":
        ":sparkles: Parte de uma rajada de {n} incidentes: a triagem está em #{number}",
    ":sparkles: Part of a burst of {n} incidents — triage is on #{number} (owned by {team})":
        ":sparkles: Parte de uma rajada de {n} incidentes: a triagem está em #{number} (equipe {team})",

    # Slack forms (a form's title and its button hold 24 characters)
    "Cancel": "Cancelar", "Save": "Salvar", "Choose…": "Escolha…",
    "Resolve incident": "Resolver incidente", "Resolve": "Resolver",
    "What kind of fix": "Tipo de correção", "What fixed it": "O que corrigiu",
    "The next person paged for this alert sees it. Worth two sentences.":
        "A próxima pessoa acionada por este alerta vai ver isto. Vale duas frases.",
    "Move to another team": "Mover para outra equipe", "Move": "Mover",
    "Team": "Equipe", "Choose a team": "Escolha uma equipe",
    "Escalation policy": "Política de escalonamento", "The team's own": "A da equipe",
    "Empty = the team's default policy, or its only one.":
        "Vazio = a política padrão da equipe, ou a única que ela tem.",
    "Why": "Motivo", "Paging": "Acionamento",
    "Page the new team now (even if acknowledged)":
        "Acionar a nova equipe agora (mesmo se reconhecido)",
    "Add a responder": "Adicionar respondente", "Page them": "Acionar",
    "A person": "Uma pessoa", "Choose someone": "Escolha alguém",
    "…or whoever is on call": "…ou quem estiver de plantão", "Choose a schedule": "Escolha uma escala",
    "Why (in the page)": "Motivo (no acionamento)",
    "Silence incident": "Silenciar incidente", "Silence": "Silenciar",
    "For": "Por", "How long": "Duração",
    "{n} minutes": ("{n} minuto", "{n} minutos"), "{n} hours": ("{n} hora", "{n} horas"),
    "{n} weeks": ("{n} semana", "{n} semanas"),
    "The next person needs to know why this is quiet.":
        "A próxima pessoa precisa saber por que isto está em silêncio.",
    "Silences alerts matching `{labels}` — nothing is sent while it lasts, escalation holds and resumes "
    "when the silence ends.":
        "Silencia os alertas que correspondem a `{labels}`: nada é enviado enquanto durar, e o "
        "escalonamento fica suspenso até o silêncio terminar.",
    "(nothing to silence on)": "(nada para silenciar)",
    "Add a note": "Adicionar uma nota", "Add": "Adicionar", "Note": "Nota",
    "Goes on the incident's timeline in Shorthop and into this thread.":
        "Vai para a linha do tempo do incidente no Shorthop e para esta thread.",
    "Choose one person or one schedule": "Escolha uma pessoa ou uma escala",

    # The slash command
    "*{cmd}* — Shorthop in Slack": "*{cmd}*: Shorthop no Slack",
    "• `{cmd} oncall [schedule]` — who is on call now": "• `{cmd} oncall [escala]`: quem está de plantão agora",
    "• `{cmd} ping techops [P2] what you need` — open an incident for a team and page them now":
        "• `{cmd} ping techops [P2] do que você precisa`: abre um incidente para uma equipe e a aciona agora",
    "• `{cmd} incidents` — open incidents": "• `{cmd} incidents`: incidentes abertos",
    "• `{cmd} show 42` — post incident #42 here, with its buttons":
        "• `{cmd} show 42`: publica o incidente #42 aqui, com os botões",
    "• `{cmd} ack 42` · `resolve 42 [what fixed it]` · `level 42 P1` · `escalate 42` · `silence 42 2h` "
    "(up to {days}d) · `unsilence 42` · `note 42 text`":
        "• `{cmd} ack 42` · `resolve 42 [o que corrigiu]` · `level 42 P1` · `escalate 42` · "
        "`silence 42 2h` (até {days}d) · `unsilence 42` · `note 42 texto`",
    "No schedule matches.": "Nenhuma escala corresponde.", "No schedules yet.": "Nenhuma escala ainda.",
    "nobody": "ninguém",
    "• *{schedule}*: {who}": "• *{schedule}*: {who}",
    "• *{schedule}*: {who} until {when}": "• *{schedule}*: {who} até {when}",
    ":large_green_circle: No open incidents.": ":large_green_circle: Nenhum incidente aberto.",
    "acked by {who}": "reconhecido por {who}",
    "(no teams yet)": "(nenhuma equipe ainda)",
    "Which team? `{cmd} ping <team> [level] what you need` — teams: {teams}":
        "Qual equipe? `{cmd} ping <equipe> [nível] do que você precisa`. Equipes: {teams}",
    "No team `{name}` — teams: {teams}": "Não há equipe `{name}`. Equipes: {teams}",
    "Say what you need: `{cmd} ping {team} the database is down`":
        "Diga do que você precisa: `{cmd} ping {team} o banco de dados caiu`",
    "You already asked: incident {link} is {status}. Nobody was paged again — send a new `{cmd} ping` if "
    "you need them again.":
        "Você já pediu: o incidente {link} está {status}. Ninguém foi acionado de novo. Envie um novo "
        "`{cmd} ping` se ainda precisar da equipe.",
    ":sos: Paging *{team}* now ({level}) — incident {link}.":
        ":sos: Acionando *{team}* agora ({level}): incidente {link}.",
    "(Could not post it in this channel — invite the app here to follow it in the channel.)":
        "(Não foi possível publicar neste canal: convide o app para acompanhar por aqui.)",
    "*Nobody is paged yet.* Which of {team}'s policies should page them?":
        "*Ninguém foi acionado ainda.* Qual política da equipe {team} deve ser usada?",
    "Make one of them the team's default (Shorthop → Escalation) and this is not asked again.":
        "Defina uma delas como padrão da equipe (Shorthop → Escalonamento) e esta pergunta não aparecerá mais.",
    "#{n} is already in this channel — it was redrawn.": "#{n} já está neste canal e foi atualizado.",
    "Posted.": "Publicado.",
    "Which level? {levels}": "Qual nível? {levels}",
    "For how long? e.g. `{verb} 42 30m`, `{verb} 42 2h` or `{verb} 42 3d`":
        "Por quanto tempo? Ex.: `{verb} 42 30m`, `{verb} 42 2h` ou `{verb} 42 3d`",
    "#{n} acknowledged.": "#{n} reconhecido.",
    "#{n} resolved.": "#{n} resolvido.",
    "#{n} set to {level}.": "#{n}: nível {level}.",
    "#{n} escalated — the next step runs now.": "#{n} escalonado: a próxima etapa é executada agora.",
    "#{n} silenced for {span}.": "#{n} silenciado por {span}.",
    "#{n} no longer silenced — escalation picks up where it was.":
        "#{n} não está mais silenciado: o escalonamento continua de onde parou.",
    "#{n} noted.": "#{n}: nota adicionada.",

    # People, teams, integrations and tokens
    "phone: your rules text or call you, which needs the number with its country code (e.g. +46 70 123 45 "
    "67). Remove those rules first to clear it.":
        "telefone: suas regras enviam SMS ou ligam para você, e isso exige o número com o código do país "
        "(ex.: +46 70 123 45 67). Para apagar o número, remova antes essas regras.",
    "a text or call needs your phone number with its country code (My account → Profile, e.g. +46 70 123 45 "
    "67)":
        "um SMS ou uma ligação exige seu número de telefone com o código do país (Minha conta → Perfil, "
        "ex.: +46 70 123 45 67)",
    "a user with that email already exists": "já existe um usuário com esse e-mail",
    "you cannot disable or demote yourself":
        "você não pode desativar a própria conta nem reduzir a própria função",
    "a team with that slug already exists": "já existe uma equipe com esse slug",
    "only an owner of this team (or config:write) may change it":
        "só um responsável por esta equipe (ou quem tem config:write) pode alterar isto",
    "not a member of this team": "você não faz parte desta equipe",
    "your role does not include: {names}": "sua função não inclui: {names}",
    "token not found": "token não encontrado",
    "the built-in integration cannot be changed": "a integração do próprio Shorthop não pode ser alterada",
    "an integration with that name already exists": "já existe uma integração com esse nome",
    "the built-in integration cannot be deleted": "a integração do próprio Shorthop não pode ser excluída",
    "only a messages integration has allowed channels":
        "só uma integração de mensagens tem canais permitidos",
    "a messages integration needs at least one allowed channel":
        "uma integração de mensagens precisa de pelo menos um canal permitido",
    "channel {cid} not found": "canal {cid} não encontrado",
    "channel {name} is a {kind} channel; messages go to email, Slack or webhook channels":
        "o canal {name} é do tipo {kind}; as mensagens vão para canais de e-mail, Slack ou webhook",
    "only a prometheus integration can be compared with a Prometheus":
        "só uma integração do tipo prometheus pode ser comparada com um Prometheus",
    "set a Prometheus URL on this integration first": "defina antes uma URL do Prometheus nesta integração",
    "the built-in integration has no token to rotate":
        "a integração do próprio Shorthop não tem token para trocar",
    "timezone: '{tz}' is not a time zone (e.g. Europe/Stockholm)":
        "fuso horário: “{tz}” não é um fuso horário (ex.: Europe/Stockholm)",
    "phone: digits, spaces and an optional leading + (e.g. +46 70 123 45 67)":
        "telefone: dígitos, espaços e um + opcional no início (ex.: +46 70 123 45 67)",
    "phone: check the number, {why}": "telefone: confira o número, {why}",

    # Alerts, silences and the calendar
    "alert not found": "alerta não encontrado",
    "this alert is already resolved": "este alerta já está resolvido",
    "unknown category; use one of: {names}": "categoria desconhecida; use uma destas: {names}",
    "note is empty": "a nota está vazia",
    "kind must be one of {names}": "kind precisa ser um destes: {names}",
    "ends_at is in the past": "ends_at está no passado",
    "a silence may last at most {cap}": "um silêncio pode durar no máximo {cap}",
    "this alert has no labels to silence on — make a silence on the Silences page":
        "este alerta não tem labels para silenciar; crie um silêncio na página Silêncios",
    "silence for 1 minute to {max} days": "silencie por um período de 1 minuto a {max} dias",
    "this is not silenced": "isto não está silenciado",
    "silence not found": "silêncio não encontrado",
    "label filter '{item}' must be key=value": "o filtro de labels “{item}” precisa ter a forma chave=valor",
    "requires the '{scope}' scope": "exige o escopo “{scope}”",
    "unknown scope(s): {names}. Valid: {valid}": "escopo(s) desconhecido(s): {names}. Válidos: {valid}",
    "calendar link not found": "link de calendário não encontrado",
    "schedule not found": "escala não encontrada",
    "at most {max} calendar links — revoke one you no longer use":
        "no máximo {max} links de calendário; revogue um que você não usa mais",
    "schedule_id: that schedule does not exist": "schedule_id: essa escala não existe",

    # How a person is paged
    "at least one rule — otherwise nobody can reach you":
        "pelo menos uma regra; sem nenhuma, ninguém consegue falar com você",
    "at most {max} rules": "no máximo {max} regras",
    "rule #{n} must be an object": "regra nº {n}: precisa ser um objeto",
    "rule #{n}: method must be one of {names}": "regra nº {n}: method precisa ser um destes: {names}",
    "rule #{n}: delay_minutes must be a number": "regra nº {n}: delay_minutes precisa ser um número",
    "rule #{n}: delay must be 0–{max} minutes": "regra nº {n}: o atraso precisa ser de 0 a {max} minutos",
    "rule #{n}: severities must be a list of names, or omitted for all":
        "regra nº {n}: severities precisa ser uma lista de nomes, ou ficar de fora para valer para todas",

    # Delivery
    "email is not configured (Settings → Email: server and From address)":
        "o e-mail não está configurado (Configurações → E-mail: servidor e endereço do remetente)",
    "SMTP: {kind}: {value}": "SMTP: {kind}: {value}",
    "the webhook URL": "a URL do webhook",
    "{what} is not an http(s) URL": "{what} não é uma URL http(s)",
    "{host} does not resolve": "não foi possível resolver o endereço de {host}",
    "{host} points at a private or internal address — add it to WEBHOOK_PRIVATE_HOSTS (Settings) if that is "
    "intended":
        "{host} aponta para um endereço privado ou interno; se for intencional, adicione-o a "
        "WEBHOOK_PRIVATE_HOSTS (Configurações)",
    "unknown placeholder {{{{{key}}}}} — for an alert label use {{{{labels.{key}}}}}":
        "placeholder desconhecido {{{{{key}}}}}; para um label do alerta, use {{{{labels.{key}}}}}",
    "the body template does not render to valid JSON ({why})":
        "o modelo do corpo não gera um JSON válido ({why})",
    "unsupported method {method}": "método sem suporte: {method}",
    "could not reach the webhook ({kind})": "não foi possível acessar o webhook ({kind})",
    "webhook answered HTTP {code}: {detail}": "o webhook respondeu HTTP {code}: {detail}",
    "webhook answered HTTP {code}": "o webhook respondeu HTTP {code}",
    "that phone is unpaired or has no push token": "esse celular foi despareado ou não tem token de push",
    "could not reach Expo push ({kind})": "não foi possível acessar o Expo push ({kind})",
    "Expo push answered HTTP {code}": "o Expo push respondeu HTTP {code}",
    "Expo push: {err}": "Expo push: {err}",
    "signed out of the push relay": "desconectado do relay de push",
    "this phone was refused": "este celular foi recusado",
    "push relay: {value}": "relay de push: {value}",
    "this phone is not registered": "este celular não está registrado",
    "push relay: {why}": "relay de push: {why}",
    "Expo push: DeviceNotRegistered": "Expo push: DeviceNotRegistered",
    "no reason given": "nenhum motivo informado",
    "push relay: the phone was signed out ({value}); it is signed in again on the next attempt":
        "relay de push: o celular foi desconectado ({value}); ele será conectado de novo na próxima "
        "tentativa",
    "that person no longer has an account here": "essa pessoa não tem mais uma conta aqui",
    "{hour} texts went there in the last hour already":
        "limite por hora atingido: {hour} SMS já foram enviados para lá na última hora",
    "unknown kind {kind}": "tipo desconhecido: {kind}",
    "silenced until {until} by {who}": "silenciado até {until} por {who}",
    "gone##incident": "removido",
    "{state} by {who} before this delayed page was due":
        "incidente {state} por {who} antes da hora deste acionamento com atraso",
    "{state} before this delayed page was due":
        "incidente {state} antes da hora deste acionamento com atraso",
    "the channel does not send '{event}' events": "o canal não envia eventos “{event}”",

    # Phones
    "too many pairing attempts — wait a few minutes":
        "muitas tentativas de pareamento; espere alguns minutos",
    "that code is wrong, used or expired — make a new one on the web":
        "esse código está errado, já foi usado ou expirou; gere um novo na web",
    "device not found": "celular não encontrado",
    "not an Expo push token": "não é um token de push do Expo",
    "no control characters": "sem caracteres de controle",
    "not a channel id": "não é um ID de canal",
    "only a paired phone can do this": "só um celular pareado pode fazer isto",
    "a phone cannot pair another phone": "um celular não pode parear outro celular",

    # Label rules
    "not evaluated — an earlier rule has 'stop'": "não avaliada: uma regra anterior tem “stop”",
    "text pattern longer than {max} characters": "o padrão de texto tem mais de {max} caracteres",
    "text pattern is not a valid regex: {why}": "o padrão de texto não é uma regex válida: {why}",
    "text field '{text_field}' is not a valid annotation name":
        "o campo de texto “{text_field}” não é um nome de anotação válido",
    "set_labels: at least one label to set": "set_labels: pelo menos um label a definir",
    "set_labels: at most {max}": "set_labels: no máximo {max}",
    "set_labels: '{k}' is not a valid label name": "set_labels: “{k}” não é um nome de label válido",
    "set_labels: '{k}' cannot be changed by a rule": "set_labels: “{k}” não pode ser alterado por uma regra",
    "set_labels: the value of '{k}' is too long or has a line break":
        "set_labels: o valor de “{k}” é longo demais ou tem uma quebra de linha",

    # Incidents
    "team {name} has no escalation policies — choose which one pages them":
        "a equipe {name} não tem políticas de escalonamento; escolha qual deve acioná-la",
    "team {name} has {value} escalation policies — choose which one pages them":
        "a equipe {name} tem {value} políticas de escalonamento; escolha qual deve acioná-la",
    "the incident is already with that team and policy":
        "o incidente já está com essa equipe e essa política",
    "it is acknowledged, so nobody is being paged — add a responder or move it to another team instead":
        "ele está reconhecido, então ninguém está sendo acionado; adicione um respondente ou mova-o para "
        "outra equipe",
    "its escalation policy has no further steps — add a responder instead":
        "a política de escalonamento dele não tem mais etapas; adicione um respondente",
    "this incident is already resolved": "este incidente já está resolvido",
    "name one person or one schedule": "indique uma pessoa ou uma escala",
    "that person does not exist or is disabled": "essa pessoa não existe ou está com a conta desativada",
    "that schedule does not exist": "essa escala não existe",
    "{who} cannot be reached — no email, phone or Slack to page":
        "não há como contatar {who}: nenhum e-mail, celular ou Slack para acionar",
    "this incident's alerts share no labels to silence on — make a silence on the Silences page":
        "os alertas deste incidente não têm labels em comum para silenciar; crie um silêncio na página "
        "Silêncios",
    "silence for 1 minute to {days} days": "silencie por um período de 1 minuto a {days} dias",
    "say what you need help with": "diga com o que você precisa de ajuda",
    "that team does not exist": "essa equipe não existe",
    "that escalation policy does not exist": "essa política de escalonamento não existe",
    "team {name} has no escalation policy — give it one (Escalation), so Shorthop knows who to page":
        "a equipe {name} não tem política de escalonamento; crie uma para ela (Escalonamento), para que o "
        "Shorthop saiba quem acionar",
    "team {name} is paged by {value} escalation policies ({names}) — choose which one":
        "a equipe {name} é acionada por {value} políticas de escalonamento ({names}); escolha qual",
    "unknown level {level}; use one of: {names}": "nível desconhecido: {level}; use um destes: {names}",
    "channel {name}": "canal {name}",
    "user {email}": "usuário {email}",
    "on call##target": "de plantão",
    "team##target": "equipe",
    "call##target": "ligação",
    "text##target": "SMS",
    "after {n} min": "após {n} min",
    "added by {actor}": "adicionado por {actor}",

    # Jira
    "the account may not do this": "a conta não tem permissão para isto",
    "the email/token was refused": "o e-mail ou o token foi recusado",
    "not found (site, project or issue)": "não encontrado (site, projeto ou ticket)",
    "Jira answered HTTP {code}": "o Jira respondeu HTTP {code}",
    "{key} has no transition named '{done_transition}' from its current status (available: {names})":
        "{key} não tem uma transição chamada “{done_transition}” a partir do status atual (disponíveis: "
        "{names})",
    "Jira created an issue but did not say its key": "o Jira criou um ticket, mas não informou a chave dele",
    "project {value} has no issue type '{wanted}' (it has: {names})":
        "o projeto {value} não tem o tipo de ticket “{wanted}” (tem: {names})",
    "the channel was deleted or disabled": "o canal foi excluído ou desativado",
    "config.site: your Jira's address, e.g. https://acme.atlassian.net":
        "config.site: o endereço do seu Jira, ex.: https://acme.atlassian.net",
    "config.site: the site's address only, not a board or issue link":
        "config.site: só o endereço do site, não o link de um quadro ou ticket",
    "the Jira site": "o site do Jira",
    "config.site: {why}": "config.site: {why}",
    "config.email: the Atlassian account's email (Jira Cloud), or empty for a Data Center personal access "
    "token":
        "config.email: o e-mail da conta Atlassian (Jira Cloud), ou vazio para um token de acesso pessoal "
        "do Data Center",
    "config.api_token: there is no stored token to keep": "config.api_token: não há token salvo para manter",
    "config.api_token: an Atlassian API token (Cloud) or personal access token (Data Center)":
        "config.api_token: um token de API da Atlassian (Cloud) ou um token de acesso pessoal (Data Center)",
    "config.project_key: the project's key, e.g. OPS": "config.project_key: a chave do projeto, ex.: OPS",
    "config.labels: up to 10 labels, without spaces": "config.labels: até 10 labels, sem espaços",
    "the channel has no API token": "o canal não tem token de API",
    "could not reach Jira ({kind})": "não foi possível acessar o Jira ({kind})",

    # Incident levels
    "at least one level": "pelo menos um nível",
    "at most {max} levels": "no máximo {max} níveis",
    "level #{n} must be an object": "nível nº {n}: precisa ser um objeto",
    "level #{n}: a short name — letters, digits, . _ - (e.g. P1, SEV2)":
        "nível nº {n}: um nome curto, com letras, dígitos, . _ - (ex.: P1, SEV2)",
    "level {name} is listed twice": "o nível {name} aparece duas vezes",
    "level {name}: the severity it maps to (e.g. critical, warning)":
        "nível {name}: a gravidade a que ele corresponde (ex.: critical, warning)",

    # The model behind AI triage
    "the model provider refused the API key": "o provedor do modelo recusou a chave de API",
    "the API key may not use this model": "a chave de API não tem permissão para usar este modelo",
    "unknown model {model}": "modelo desconhecido: {model}",
    "the model provider rejected the request: {why}": "o provedor do modelo rejeitou a requisição: {why}",
    "rate limited by the model provider": "limite de requisições do provedor do modelo atingido",
    "model provider error {code}": "erro {code} do provedor do modelo",
    "could not reach the model provider": "não foi possível acessar o provedor do modelo",
    "an OpenAI-compatible profile needs a base URL":
        "um perfil compatível com OpenAI precisa de uma URL base",
    "an OpenAI-compatible profile needs a model name":
        "um perfil compatível com OpenAI precisa de um nome de modelo",
    "could not reach the model ({kind})": "não foi possível acessar o modelo ({kind})",
    "the model endpoint refused the API key": "o endpoint do modelo recusou a chave de API",
    "model endpoint error {code}": "erro {code} do endpoint do modelo",
    "the model endpoint rejected the request ({code}): {value}":
        "o endpoint do modelo rejeitou a requisição ({code}): {value}",
    "the model endpoint answered something that is not a chat completion":
        "a resposta do endpoint do modelo não é um chat completion",
    "unknown model provider {provider}": "provedor de modelo desconhecido: {provider}",
    "no API key on the triage profile": "o perfil de triagem não tem chave de API",

    # Matchers
    "matchers must be a list": "as condições precisam ser uma lista",
    "at least one matcher is required": "é necessária pelo menos uma condição",
    "at most {max} matchers": "no máximo {max} condições",
    "matcher #{n} must be an object": "condição nº {n}: precisa ser um objeto",
    "matcher #{n}: '{name}' is not a valid label name":
        "condição nº {n}: “{name}” não é um nome de label válido",
    "matcher #{n}: regex longer than {max} chars": "condição nº {n}: a regex tem mais de {max} caracteres",
    "matcher #{n}: invalid regex: {why}": "condição nº {n}: regex inválida: {why}",
    "at least one matcher must require a label value (e.g. alertname=\"X\"); this set would match every "
    "alert":
        "pelo menos uma condição precisa exigir um valor de label (ex.: alertname=\"X\"); este conjunto "
        "corresponderia a todos os alertas",

    # MCP servers
    "{name}: no answer within {timeout}s": "{name}: sem resposta em {timeout}s",
    "{name}: could not reach the server ({kind})": "{name}: não foi possível acessar o servidor ({kind})",
    "{name}: refused ({code}) — check its credential":
        "{name}: acesso recusado ({code}); verifique a credencial",
    "{name}: HTTP {code} for {method}": "{name}: HTTP {code} para {method}",
    "the server's stream ended without an answer": "o stream do servidor terminou sem uma resposta",
    "the server's answer is not JSON-RPC": "a resposta do servidor não é JSON-RPC",
    "the server's answer is not JSON": "a resposta do servidor não é JSON",

    # Messages
    "message not found": "mensagem não encontrada",
    "the attachments are no longer stored": "os anexos não estão mais armazenados",
    "delivery not found": "entrega não encontrada",
    "pending##delivery": "pendente",
    "sent##delivery": "enviado",
    "only a failed delivery can be retried; this one is {status}":
        "só uma entrega que falhou pode ser tentada de novo; o status desta é {status}",
    "the channel is disabled": "o canal está desativado",
    "unexpected error — see Shorthop's logs": "erro inesperado; veja os logs do Shorthop",
    "one line only": "só uma linha",

    # Signing in
    "Could not reach the sign-in provider. Use the password sign-in below, or try again shortly.":
        "Não foi possível acessar o provedor de login. Entre com a senha abaixo ou tente de novo daqui a "
        "pouco.",
    "Single sign-on is not configured.": "O login único não está configurado.",
    "Sign-in was cancelled.": "O login foi cancelado.",
    "Sign-in could not be verified (the request did not match this browser session). Please try again.":
        "Não foi possível verificar o login (a requisição não correspondeu a esta sessão do navegador). "
        "Tente de novo.",
    "The sign-in provider did not return an authorization code.":
        "O provedor de login não devolveu um código de autorização.",
    "Sign-in could not be verified. Please try again.": "Não foi possível verificar o login. Tente de novo.",
    "That account's email address is not verified.": "O endereço de e-mail dessa conta não está verificado.",
    "The sign-in provider did not return an email address.":
        "O provedor de login não devolveu um endereço de e-mail.",
    "That email domain may not sign in to Shorthop.":
        "Esse domínio de e-mail não tem permissão para entrar no Shorthop.",
    "Could not reach the sign-in provider to complete sign-in.":
        "Não foi possível acessar o provedor de login para concluir a entrada.",
    "The sign-in provider rejected the sign-in attempt.":
        "O provedor de login rejeitou a tentativa de entrada.",
    "The sign-in provider's response was incomplete.": "A resposta do provedor de login estava incompleta.",
    "Could not verify the sign-in provider's response.":
        "Não foi possível verificar a resposta do provedor de login.",

    # Schedules, as they are saved
    "a schedule needs at least one layer": "uma escala precisa de pelo menos uma camada",
    "at most 10 layers": "no máximo 10 camadas",
    "layer #{n} must be an object": "camada nº {n}: precisa ser um objeto",
    "layer #{n}: 1–50 people": "camada nº {n}: de 1 a 50 pessoas",
    "layer #{n}: rotation_hours must be a number": "camada nº {n}: rotation_hours precisa ser um número",
    "layer #{n}: rotation between 1 hour and 4 weeks": "camada nº {n}: rodízio entre 1 hora e 4 semanas",
    "layer #{n}: start must be a local date-time like 2026-10-19T09:00":
        "camada nº {n}: start precisa ser uma data e hora local, como 2026-10-19T09:00",
    "layer #{n}: restriction needs start and end as HH:MM":
        "camada nº {n}: a restrição precisa de start e end no formato HH:MM",
    "layer #{n}: restriction days are 0 (Monday) … 6 (Sunday)":
        "camada nº {n}: os dias da restrição vão de 0 (segunda-feira) a 6 (domingo)",

    # Routes, escalation policies and channels
    "ids must list every label rule exactly once":
        "ids precisa listar cada regra de labels exatamente uma vez",
    "group_by: not label names: {names}": "group_by: não são nomes de labels: {names}",
    "ids must list every route exactly once": "ids precisa listar cada rota exatamente uma vez",
    "a policy needs at least one step": "uma política precisa de pelo menos uma etapa",
    "at most {max} steps": "no máximo {max} etapas",
    "step #{n}: delay_minutes must be a number": "etapa nº {n}: delay_minutes precisa ser um número",
    "step #{n}: delay_minutes must be between 0 and 1440":
        "etapa nº {n}: delay_minutes precisa estar entre 0 e 1440",
    "step #{n}: a later step needs a delay, or it is the same step":
        "etapa nº {n}: uma etapa posterior precisa de um atraso; sem ele, é a mesma etapa",
    "step #{n}: needs 1–{max} targets": "etapa nº {n}: precisa de 1 a {max} alvos",
    "step #{n}: target type must be user, team, schedule or channel":
        "etapa nº {n}: o tipo do alvo precisa ser user, team, schedule ou channel",
    "step #{n}: reach must be one of {names}, or left out":
        "etapa nº {n}: reach precisa ser um destes: {names}, ou ficar de fora",
    "choose the team this policy is the default for": "escolha a equipe para a qual esta política é a padrão",
    "{field}: replace the placeholder {value} with your own value":
        "{field}: substitua o placeholder {value} pelo seu próprio valor",
    "a policy with that name already exists": "já existe uma política com esse nome",
    "used by route(s): {names} — change them first": "em uso pela(s) rota(s): {names}; altere-as antes",
    "only an admin can set up or try a phone number channel":
        "só um administrador pode configurar ou testar um canal de número de telefone",
    "config.number: a number with its country code, e.g. +46 70 123 45 67":
        "config.number: um número com o código do país, ex.: +46 70 123 45 67",
    "config.number: check the number, {why}": "config.number: confira o número, {why}",
    "config.method: voice or sms": "config.method: voice ou sms",
    "config.channel_id: a Slack channel id (C… or G…) — pick one from the list":
        "config.channel_id: um ID de canal do Slack (C… ou G…); escolha um na lista",
    "config.to: 1–20 email addresses": "config.to: de 1 a 20 endereços de e-mail",
    "config.to: not email addresses: {names}": "config.to: não são endereços de e-mail: {names}",
    "config.url must be an http(s) URL": "config.url precisa ser uma URL http(s)",
    "config.url: {err}": "config.url: {err}",
    "config.method: one of {names}": "config.method: um destes: {names}",
    "config.headers: an object of up to 20 name: value pairs":
        "config.headers: um objeto com até 20 pares nome: valor",
    "config.headers: '{name}' is not a valid header name":
        "config.headers: “{name}” não é um nome de cabeçalho válido",
    "config.headers: '{name}' is set by Shorthop": "config.headers: “{name}” é definido pelo Shorthop",
    "config.headers: '{name}' has no stored value to keep":
        "config.headers: “{name}” não tem um valor salvo para manter",
    "config.headers: the value of '{name}' is not allowed":
        "config.headers: o valor de “{name}” não é permitido",
    "config.body_template: a string of up to 10000 characters":
        "config.body_template: um texto de até 10000 caracteres",
    "config.body_template: {why}": "config.body_template: {why}",
    "config.events: a list of {names}": "config.events: uma lista de {names}",
    "a channel's kind cannot change — create a new one": "o tipo de um canal não pode mudar; crie um novo",
    "a channel with that name already exists": "já existe um canal com esse nome",
    "used by triage profile(s): {names}": "em uso pelo(s) perfil(is) de triagem: {names}",
    "used by messages key(s): {names}": "em uso pela(s) chave(s) de mensagens: {names}",
    "only webhook channels have a signing secret": "só canais de webhook têm um segredo de assinatura",
    "Slack: {why}": "Slack: {why}",
    "Jira: {why}": "Jira: {why}",
    "equal: not label names: {names}": "equal: não são nomes de labels: {names}",
    "{what} {obj_id} does not exist": "não existe: {what} {obj_id}",

    # Providers of texts and calls
    "{label}: must be text": "{label}: precisa ser texto",
    "still needed: {names}": "ainda falta: {names}",
    "Account SID: needed with an API key (AC…)": "SID da conta: necessário com uma chave de API (AC…)",
    "Texts come from: Twilio does not send texts from Australia (au1). Leave it empty, or use a key from "
    "us1 or ie1":
        "Origem dos SMS: a Twilio não envia SMS a partir da Austrália (au1). Deixe vazio ou use uma chave "
        "de us1 ou ie1",
    "it can neither text nor call yet: fill in what texts, or calls, need":
        "ainda não pode enviar SMS nem ligar: preencha o que é necessário para SMS ou para ligações",
    "no such provider": "esse provedor não existe",
    "name: give it a name": "nome: dê um nome",
    "a provider with that name already exists": "já existe um provedor com esse nome",
    "at most {max} providers": "no máximo {max} provedores",
    "a provider's kind cannot change — add a new one":
        "o tipo de um provedor não pode mudar; adicione um novo",
    "ids must list every provider exactly once": "ids precisa listar cada provedor exatamente uma vez",
    "a number with its country code, e.g. +46 70 123 45 67":
        "um número com o código do país, ex.: +46 70 123 45 67",
    "check the number, {why}": "confira o número, {why}",
    "{why}, or a name of at most 11 letters and digits": "{why}, ou um nome de no máximo 11 letras e dígitos",
    "an http(s) URL": "uma URL http(s)",
    "the whole private.key file, from -----BEGIN to END-----":
        "o arquivo private.key inteiro, de -----BEGIN até END-----",
    "letters and digits only, no spaces": "só letras e dígitos, sem espaços",
    "an ID like 1a2b3c4d-…": "um ID como 1a2b3c4d-…",
    "the Twilio account SID (AC and 32 characters)": "o SID da conta da Twilio (AC e 32 caracteres)",
    "https://… to an MP3, WAV or OGG file": "https://… de um arquivo MP3, WAV ou OGG",

    # Prometheus
    "use an http(s) URL, e.g. http://prometheus.monitoring:9090":
        "use uma URL http(s), ex.: http://prometheus.monitoring:9090",
    "the URL must not carry credentials": "a URL não pode conter credenciais",
    "host '{hostname}' is not allowed; allowed: {names} (Settings → Prometheus hosts)":
        "o host “{hostname}” não é permitido; permitidos: {names} (Configurações → Hosts do Prometheus)",
    "Prometheus host is not allowed": "o host do Prometheus não é permitido",
    "could not reach Prometheus ({kind})": "não foi possível acessar o Prometheus ({kind})",
    "Prometheus answered HTTP {code}": "o Prometheus respondeu HTTP {code}",
    "Prometheus response too large": "a resposta do Prometheus é grande demais",
    "Prometheus did not answer JSON": "a resposta do Prometheus não é JSON",
    "Prometheus reported an error": "o Prometheus informou um erro",
    "could not read Prometheus's config": "não foi possível ler a configuração do Prometheus",

    # The push relay
    "the push relay did not answer JSON": "a resposta do relay de push não é JSON",
    "the push relay answered without outcomes": "o relay de push respondeu sem os resultados",
    "signed out of the push relay after going unused — open the Shorthop app on this phone to sign it in "
    "again":
        "desconectado do relay de push por falta de uso; abra o app do Shorthop neste celular para conectar "
        "de novo",
    "signed out of the push relay on its account page — open the Shorthop app on this phone to sign it in "
    "again":
        "desconectado do relay de push na página da conta; abra o app do Shorthop neste celular para "
        "conectar de novo",
    "no push relay is configured": "nenhum relay de push configurado",

    # The routing tester
    "disabled##route": "desativada",
    "not from one of this route's integrations": "não vem de uma das integrações desta rota",
    "{matcher} does not match": "{matcher} não corresponde",
    "all matchers match": "todas as condições correspondem",
    "catch-all (no matchers)": "recebe tudo (sem condições)",

    # Runbooks
    "only the alert's team can edit its runbook": "só a equipe do alerta pode editar o runbook dele",
    "that is not a suggestion on this alert": "essa não é uma sugestão deste alerta",
    "suggestion not found": "sugestão não encontrada",
    "verdict must be right or wrong": "verdict precisa ser right ou wrong",
    "no runbook for this alert yet": "este alerta ainda não tem runbook",
    "the title is longer than {max} characters": "o título tem mais de {max} caracteres",
    "the runbook is longer than {max} characters": "o runbook tem mais de {max} caracteres",
    "a runbook needs some text — what to check, what fixes it":
        "um runbook precisa de algum texto: o que verificar, o que corrige",
    "no alert with that signature": "nenhum alerta com essa assinatura",

    # Schedules and overrides
    "layer '{name}': user {uid} does not exist": "camada “{name}”: o usuário {uid} não existe",
    "team does not exist": "a equipe não existe",
    "a schedule with that name already exists": "já existe uma escala com esse nome",
    "used by escalation policy(ies): {names}": "em uso pela(s) política(s) de escalonamento: {names}",
    "you can take a shift yourself; putting someone else on call needs config:write":
        "você pode assumir um turno; colocar outra pessoa de plantão exige config:write",
    "user does not exist": "o usuário não existe",
    "ends_at must be after starts_at": "ends_at precisa ser depois de starts_at",
    "that window is already over": "esse período já terminou",
    "an override may last at most {max} days": "uma substituição pode durar no máximo {max} dias",
    "override not found": "substituição não encontrada",
    "only the person covering, whoever created it, or config:write may remove it":
        "só quem está cobrindo, quem a criou ou quem tem config:write pode removê-la",
    "unknown timezone '{timezone}' — use an IANA name like Europe/Stockholm":
        "fuso horário desconhecido: “{timezone}”; use um nome IANA, como Europe/Stockholm",

    # Settings
    "relay_url: https://host — no path, e.g. https://relay.shorthop.io":
        "relay_url: https://host, sem caminho, ex.: https://relay.shorthop.io",
    "relay_key: the installation key from shorthop.io (shr_…)":
        "relay_key: a chave da instalação, de shorthop.io (shr_…)",
    "{key}: the token Slack shows, starting {prefix}":
        "{key}: o token que o Slack mostra, começando com {prefix}",
    "incident_levels: {why}": "incident_levels: {why}",
    "smtp_host: a host name, e.g. smtp.example.com (no scheme or port)":
        "smtp_host: um nome de host, ex.: smtp.example.com (sem esquema nem porta)",
    "smtp_from: an address, or 'Name <address>'": "smtp_from: um endereço, ou 'Nome <endereço>'",
    "to: an email address": "para: um endereço de e-mail",
    "'{raw}' — give only a host name or IP, no scheme, port or path":
        "“{raw}”: informe só um nome de host ou IP, sem esquema, porta ou caminho",
    "{key}: line breaks are not allowed": "{key}: quebras de linha não são permitidas",

    # Slack
    "{why} (needs {scope})": "{why} (exige {scope})",
    "could not reach Slack ({kind})": "não foi possível acessar o Slack ({kind})",
    "Slack is not set up (Settings → Slack: bot token)":
        "o Slack não está configurado (Configurações → Slack: token do bot)",
    "no Slack user has the email {email}": "nenhum usuário do Slack tem o e-mail {email}",
    "that person no longer exists or is disabled":
        "essa pessoa não existe mais ou está com a conta desativada",
    "Slack did not open a DM": "o Slack não abriu uma mensagem direta",
    "the channel no longer exists": "o canal não existe mais",
    "the channel has no Slack channel set": "o canal não tem um canal do Slack definido",
    "Shorthop could not tell who you are in Slack": "o Shorthop não conseguiu identificar você no Slack",
    "Shorthop could not look you up in Slack: {why}":
        "o Shorthop não conseguiu consultar seus dados no Slack: {why}",
    "you are in another Slack workspace — act on this in Shorthop instead":
        "você está em outro workspace do Slack; faça isto no Shorthop",
    "bots and deactivated users cannot act on incidents":
        "bots e usuários desativados não podem agir em incidentes",
    "Shorthop could not read your Slack email (the app needs the users:read.email scope — see Settings → "
    "Slack)":
        "o Shorthop não conseguiu ler seu e-mail do Slack (o app precisa do escopo users:read.email; veja "
        "Configurações → Slack)",
    "{email} is not a Shorthop user — ask an admin to invite you (People → Invite), then try again":
        "{email} não tem conta no Shorthop; peça um convite a um administrador (Pessoas → Convidar) e tente "
        "de novo",
    "your Shorthop account is disabled": "sua conta do Shorthop está desativada",
    "your Shorthop role ({role}) may not do that — it needs {scope}":
        "sua função no Shorthop ({role}) não permite isso; é preciso ter {scope}",
    "give the incident number, e.g. 42": "informe o número do incidente, ex.: 42",
    "no incident #{n}": "não há incidente #{n}",
    "the app is not in that channel — invite it (/invite @Shorthop), or for a public channel give the app "
    "the chat:write.public scope":
        "o app não está nesse canal; convide-o (/invite @Shorthop) ou, para um canal público, dê ao app o "
        "escopo chat:write.public",
    "that channel does not exist, or it is private and the app is not in it":
        "esse canal não existe, ou é privado e o app não está nele",
    "the bot token was refused — check Settings → Slack":
        "o token do bot foi recusado; verifique Configurações → Slack",
    "no bot token — check Settings → Slack": "não há token do bot; verifique Configurações → Slack",
    "the bot token belongs to an app that was uninstalled":
        "o token do bot pertence a um app que foi desinstalado",
    "the Slack app is missing a scope — reinstall it from the manifest in Settings → Slack":
        "falta um escopo ao app do Slack; reinstale-o com o manifesto em Configurações → Slack",
    "no Slack user has that email": "nenhum usuário do Slack tem esse e-mail",
    "Slack rate-limited the app; it is retried":
        "o Slack limitou as requisições do app; haverá nova tentativa",
    "that team does not exist any more": "essa equipe não existe mais",
    "3 to 40 lower-case letters, digits and dashes": "de 3 a 40 letras minúsculas, dígitos e hifens",

    # Status pages
    "Watch check": "Verificação do Watch",
    "{what} not found": "não foi possível encontrar: {what}",
    "No source yet": "Nenhuma fonte ainda",
    "Not checked yet": "Ainda não verificado",
    "Shorthop has stopped checking": "O Shorthop parou de verificar",
    "source {value}: {why}": "fonte {value}: {why}",
    "source {value}: choose a Watch check": "fonte {value}: escolha uma verificação do Watch",
    "a page with that name already exists": "já existe uma página com esse nome",
    "take the public page down first": "antes, tire do ar a página pública",
    "the public page is still being taken down; try again in a moment":
        "a página pública ainda está sendo tirada do ar; tente de novo daqui a pouco",
    "ids must list every component of the page exactly once":
        "ids precisa listar cada componente da página exatamente uma vez",
    "that status page does not exist": "essa página de status não existe",
    "this component is named in updates on its page; it cannot move":
        "este componente é citado em atualizações na página dele; não pode ser movido",
    "public pages are hosted through the push relay — set Settings → Push relay first":
        "as páginas públicas são hospedadas pelo relay de push; antes, configure Configurações → Relay de "
        "push",
    "add a component first; an empty page tells nobody anything":
        "adicione antes um componente; uma página vazia não diz nada a ninguém",
    "must not be blank": "não pode ficar em branco",
    "not read from the push relay yet": "ainda não lido do relay de push",
    "the Watch check no longer exists": "a verificação do Watch não existe mais",
    "the push relay could not be asked": "não foi possível consultar o relay de push",
    "the check is paused": "a verificação está pausada",
    "checking in": "dando sinal",
    "not checking in": "sem sinal",
    "never pinged": "nunca recebeu um ping",
    "component_ids: not all of them are on this page": "component_ids: nem todos estão nesta página",
    "this page is not public, so nobody would see the update":
        "esta página não é pública, então ninguém veria a atualização",
    "that incident does not exist": "esse incidente não existe",
    "choose which components are affected": "escolha quais componentes são afetados",
    "an event needs at least one update; delete the event instead":
        "um evento precisa de pelo menos uma atualização; em vez disso, exclua o evento",

    # Texts and calls: what a provider answered, and the form of each provider
    "could not reach {name} ({kind})": "não foi possível acessar {name} ({kind})",
    "it refused the username, password or number": "o nome de usuário, a senha ou o número foi recusado",
    "{why}. A key works only in the region it was made in: check Region":
        "{why}. Uma chave só funciona na região em que foi criada: verifique Região",
    "{name} answered HTTP {code}: {why}": "{name} respondeu HTTP {code}: {why}",
    "{name} answered HTTP {code}": "{name} respondeu HTTP {code}",
    "Your number with its country code, or a name of at most 11 letters and digits where the country allows "
    "it. Empty = no texts.":
        "Seu número com o código do país, ou um nome de no máximo 11 letras e dígitos onde o país permitir. "
        "Vazio = sem SMS.",
    "A number your provider lets you call from. Empty = no calls.":
        "Um número do qual seu provedor permite ligar. Vazio = sem ligações.",
    "Any other provider, or a service of your own: Shorthop sends the number and the text to your URL as "
    "JSON. Any 2xx answer means it was taken.":
        "Qualquer outro provedor, ou um serviço seu: o Shorthop envia o número e o texto para a sua URL em "
        "JSON. Qualquer resposta 2xx significa que foi aceito.",
    "Empty = no texts.": "Vazio = sem SMS.",
    "URL for texts": "URL para SMS",
    "Body for texts": "Corpo para SMS",
    "JSON with placeholders inside quotes: {{to}} {{to_digits}} (without +) {{from}} {{text}} {{title}} "
    "{{body}} {{url}} {{language}} (en, fr, it, es, de, pt). Empty = Shorthop's own JSON with all of them.":
        "JSON com placeholders entre aspas: {{to}} {{to_digits}} (sem o +) {{from}} {{text}} {{title}} "
        "{{body}} {{url}} {{language}} (en, fr, it, es, de, pt). Vazio = o JSON do próprio Shorthop, com "
        "todos eles.",
    "Empty = no calls.": "Vazio = sem ligações.",
    "URL for calls": "URL para ligações",
    "Body for calls": "Corpo para ligações",
    "The same placeholders; {{text}} is what to say.":
        "Os mesmos placeholders; {{text}} é o que deve ser dito.",
    "Headers": "Cabeçalhos",
    "One per line, e.g. your API key.": "Um por linha, ex.: sua chave de API.",
    "Texts come from": "Origem dos SMS",
    "Calls come from": "Origem das ligações",
    "Sent as {{from}}.": "Enviado como {{from}}.",
    "unknown placeholder {{{{{value}}}}}": "placeholder desconhecido {{{{{value}}}}}",
    "does not become valid JSON; placeholders belong inside quotes":
        "não gera um JSON válido; os placeholders devem ficar entre aspas",
    "one header per line, as Name: value": "um cabeçalho por linha, na forma Nome: valor",
    "{name} is set by Shorthop": "{name} é definido pelo Shorthop",
    "Texts, and calls that read the incident aloud. Worldwide.":
        "SMS e ligações que leem o incidente em voz alta. No mundo todo.",
    "API key SID": "SID da chave de API",
    "SK…, or the account SID (AC…) with its auth token.":
        "SK…, ou o SID da conta (AC…) com o auth token dela.",
    "API key secret": "Segredo da chave de API",
    "AC… Needed with an API key.": "AC… Necessário com uma chave de API.",
    "Account SID": "SID da conta",
    "Where the API key or auth token was made: a key works only in its own region. us1 = United States, ie1 "
    "= Ireland, au1 = Australia (calls only).":
        "Onde a chave de API ou o auth token foi criado: uma chave só funciona na própria região. us1 = "
        "Estados Unidos, ie1 = Irlanda, au1 = Austrália (só ligações).",
    "the Twilio account SID is missing (AC…)": "falta o SID da conta da Twilio (AC…)",
    "Texts, and calls that read the incident aloud. Worldwide. Calls need an application with Voice "
    "switched on (Vonage dashboard → Applications), its private key, and your number linked to it.":
        "SMS e ligações que leem o incidente em voz alta. No mundo todo. As ligações exigem um aplicativo "
        "com Voice ativado (painel da Vonage → Applications), a chave privada dele e o seu número vinculado "
        "a ele.",
    "API key": "Chave de API",
    "API secret": "Segredo da API",
    "Application ID": "ID do aplicativo",
    "For calls.": "Para ligações.",
    "Application private key": "Chave privada do aplicativo",
    "For calls: the whole private.key file.": "Para ligações: o arquivo private.key inteiro.",
    "Vonage refused the text (status {why})": "a Vonage recusou o SMS (status {why})",
    "Texts, and calls that read the incident aloud. Worldwide. Uses an access key of your Sinch project; "
    "texts also need a Conversation API app with the SMS channel.":
        "SMS e ligações que leem o incidente em voz alta. No mundo todo. Usa uma chave de acesso do seu "
        "projeto da Sinch; os SMS também exigem um app da Conversation API com o canal SMS.",
    "Project ID": "ID do projeto",
    "Access key ID": "ID da chave de acesso",
    "Access key secret": "Segredo da chave de acesso",
    "Region": "Região",
    "Where your Conversation app was made.": "Onde seu app da Conversation API foi criado.",
    "Conversation app ID": "ID do app da Conversation API",
    "For texts.": "Para SMS.",
    "Voice": "Voz",
    "Who reads the incident aloud in English. Empty = Emma. Other languages have a voice of their own.":
        "Quem lê o incidente em voz alta em inglês. Vazio = Emma. Os outros idiomas têm voz própria.",
    "Sinch gave no access token": "a Sinch não forneceu um token de acesso",
    "Texts, and calls that ring and play a sound. Swedish. It cannot read text aloud, so let a text say "
    "what happened.":
        "SMS e ligações que tocam e reproduzem um som. Empresa sueca. Não lê texto em voz alta, então deixe "
        "que um SMS diga o que aconteceu.",
    "API username": "Nome de usuário da API",
    "From your 46elks dashboard.": "No seu painel da 46elks.",
    "API password": "Senha da API",
    "Sound to play": "Som a reproduzir",
    "https address of an MP3, WAV or OGG file. Empty = tones.":
        "Endereço https de um arquivo MP3, WAV ou OGG. Vazio = tons.",
    "46elks could not send the text": "a 46elks não conseguiu enviar o SMS",
    "46elks could not make the call": "a 46elks não conseguiu fazer a ligação",
    "unexpected error ({kind})": "erro inesperado ({kind})",
    "calling##by phone": "as ligações",
    "texting": "o envio de SMS",
    "{what} is not set up for {name}": "falta configurar {what} em {name}",
    "{what} is not set up (Channels → Texts and calls)": "falta configurar {what} (Canais → SMS e ligações)",
    "there is no phone number with a country code (My account → Profile)":
        "não há número de telefone com o código do país (Minha conta → Perfil)",
    "it has too few digits for its country": "faltam dígitos para o país dele",
    "it has too many digits for its country": "há dígitos demais para o país dele",
    "it has the wrong number of digits for its country": "a quantidade de dígitos não é a do país dele",
    "its country code does not exist": "o código do país não existe",

    # AI triage
    "a built-in profile needs a model provider (anthropic or openai_compatible)":
        "um perfil integrado precisa de um provedor de modelo (anthropic ou openai_compatible)",
    "an OpenAI-compatible profile needs a base URL and a model name":
        "um perfil compatível com OpenAI precisa de uma URL base e de um nome de modelo",
    "the model URL": "a URL do modelo",
    "an Anthropic profile needs an API key": "um perfil da Anthropic precisa de uma chave de API",
    "unknown level {min_level}": "nível desconhecido: {min_level}",
    "{key}: not one of Shorthop's read tools": "{key}: não é uma das ferramentas de leitura do Shorthop",
    "{key}: no such MCP server": "{key}: esse servidor MCP não existe",
    "{name} does not offer a tool named {name2} — refresh its tool list":
        "{name} não oferece uma ferramenta chamada {name2}; atualize a lista de ferramentas",
    "a webhook triage profile needs a webhook channel to send to":
        "um perfil de triagem por webhook precisa de um canal de webhook para o envio",
    "channel {name} is a {kind} channel — triage needs a webhook channel":
        "o canal {name} é do tipo {kind}; a triagem precisa de um canal de webhook",
    "the maximum window must be at least the collection window":
        "a espera máxima não pode ser menor que a espera inicial",
    "merge labels: not label names: {names}": "labels de agrupamento: não são nomes de labels: {names}",
    "at most {max} merge labels": "no máximo {max} labels de agrupamento",
    "a triage profile with that name already exists": "já existe um perfil de triagem com esse nome",
    "{why}, after the first note (an update)": "{why}, depois da primeira nota (uma atualização)",
    "triage profile not found": "perfil de triagem não encontrado",
    "the triage profile was deleted before this job ran":
        "o perfil de triagem foi excluído antes desta execução",
    "unsupported triage mode {mode}": "modo de triagem sem suporte: {mode}",
    "triage profile {name} has no channel": "o perfil de triagem {name} não tem canal",
    "channel {name} is switched off": "o canal {name} está desativado",
    "opened first; #{n} is more urgent, so it carries the triage":
        "abriu primeiro; #{n} é mais urgente, por isso a triagem fica nele",
    "policy or channel not found": "política ou canal não encontrado",
    "channel {name} is not a webhook channel": "o canal {name} não é um canal de webhook",
    "channel {name} is not in the first step of {name2}":
        "o canal {name} não está na primeira etapa de {name2}",
    "step 1 of {name} pages only {name2} — add a person to it first, or nobody would be paged when it fires":
        "a etapa 1 de {name} aciona só {name2}; adicione antes uma pessoa a ela, ou ninguém seria acionado "
        "quando disparasse",
    "the MCP server URL must be http(s)": "a URL do servidor MCP precisa ser http(s)",
    "the MCP server URL": "a URL do servidor MCP",
    "a header credential needs a valid header name":
        "uma credencial por cabeçalho precisa de um nome de cabeçalho válido",
    "built-in triage is switched off (AI triage page)":
        "a triagem integrada está desativada (página Triagem com IA)",
    "{value} is below the profile's minimum {min_level}":
        "{value} está abaixo do mínimo do perfil, {min_level}",
    "the profile's budget of {max_jobs_per_hour} runs an hour is used up":
        "o orçamento do perfil, de {max_jobs_per_hour} execuções por hora, acabou",
    "MCP server not found": "servidor MCP não encontrado",
    "the model declined ({why})": "o modelo se recusou a responder ({why})",
    "an MCP server with that name already exists": "já existe um servidor MCP com esse nome",
    "used by triage profile(s): {names} — take its tools off them first":
        "em uso pelo(s) perfil(is) de triagem: {names}; antes, retire deles as ferramentas deste servidor",
    "incident not found": "incidente não encontrado",
    "its route has no triage profile — pick one": "a rota dele não tem perfil de triagem; escolha um",
    "triage profile {name} is switched off": "o perfil de triagem {name} está desativado",
    "a triage of this incident is already queued": "uma triagem deste incidente já está na fila",
    "same alert": "alerta em comum",
    "usually fires together ({percent}%)": "costuma disparar junto ({percent}%)",
    "{why} as #{n}": "{why}, como em #{n}",
    "{why} with #{n}": "{why} com #{n}",

    # Shorthop Watch
    "integration not found": "integração não encontrada",
    "only a Prometheus integration has a Watchdog to forward":
        "só uma integração do Prometheus tem um Watchdog para encaminhar",
    "the push relay returned a ping URL this server does not accept":
        "o relay de push devolveu uma URL de ping que este servidor não aceita",
    "{name} already forwards its Watchdog to a Watch check":
        "{name} já encaminha seu Watchdog para uma verificação do Watch",
    "interval_s: how often the check is pinged, in seconds":
        "interval_s: de quanto em quanto tempo a verificação recebe um ping, em segundos",
    "that check already receives {name}'s Watchdog": "essa verificação já recebe o Watchdog de {name}",
    "Shorthop Watch runs on the push relay — set Settings → Push relay first":
        "o Shorthop Watch roda no relay de push; antes, configure Configurações → Relay de push",
    "could not reach the push relay ({kind})": "não foi possível acessar o relay de push ({kind})",
    "the push relay rejected this install's key — check Settings → Push relay":
        "o relay de push rejeitou a chave desta instalação; verifique Configurações → Relay de push",
    "the push relay answered HTTP {code}": "o relay de push respondeu HTTP {code}",

    # What a form refuses
    "Field may not be null.": "O campo não pode ser nulo.",
    "Invalid input type.": "Tipo de entrada inválido.",
    "Invalid input.": "Entrada inválida.",
    "Invalid value.": "Valor inválido.",
    "Length must be between {min} and {max}.": "O tamanho precisa estar entre {min} e {max}.",
    "Length must be {equal}.": "O tamanho precisa ser {equal}.",
    "Longer than maximum length {max}.": "Acima do tamanho máximo, {max}.",
    "Missing data for required field.": "Campo obrigatório não preenchido.",
    "Must be greater than or equal to {min} and less than or equal to {max}.":
        "Precisa ser maior ou igual a {min} e menor ou igual a {max}.",
    "Must be greater than or equal to {min}.": "Precisa ser maior ou igual a {min}.",
    "Must be less than or equal to {max}.": "Precisa ser menor ou igual a {max}.",
    "Must be one of: {choices}.": "Precisa ser um destes: {choices}.",
    "Not a valid URL.": "Não é uma URL válida.",
    "Not a valid boolean.": "Não é um booleano válido.",
    "Not a valid date.": "Não é uma data válida.",
    "Not a valid datetime.": "Não é uma data e hora válida.",
    "Not a valid email address.": "Não é um endereço de e-mail válido.",
    "Not a valid integer.": "Não é um número inteiro válido.",
    "Not a valid list.": "Não é uma lista válida.",
    "Not a valid mapping type.": "Não é um objeto válido.",
    "Not a valid number.": "Não é um número válido.",
    "Not a valid string.": "Não é um texto válido.",
    "Shorter than minimum length {min}.": "Abaixo do tamanho mínimo, {min}.",
    "String does not match expected pattern.": "O texto não corresponde ao padrão esperado.",
    "Unknown field.": "Campo desconhecido.",

    # What an id names, as in "not found: ..."
    "channel##thing": "canal",
    "component##thing": "componente",
    "escalation policy##thing": "política de escalonamento",
    "event##thing": "evento",
    "inhibition##thing": "inibição",
    "integration##thing": "integração",
    "label rule##thing": "regra de labels",
    "route##thing": "rota",
    "schedule##thing": "escala",
    "status page##thing": "página de status",
    "team##thing": "equipe",
    "token##thing": "token",
    "triage profile##thing": "perfil de triagem",
    "update##thing": "atualização",
    "user##thing": "usuário",
}
