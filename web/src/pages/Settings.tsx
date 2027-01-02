import { useEffect, useState } from "react";
import { settingsApi, slackApi, type Level, type RelayStatus, type SettingItem, type SettingKey, type SettingsIn, type SlackStatus } from "../api";
import { useMe, useNavigate, useNow } from "../app";
import { Icon } from "../components/Icon";
import { ErrorNotice, Field } from "../components/ui";
import { relative } from "../time";
import { T } from "../i18n/T";
import { LANGUAGES, tn, tr } from "../i18n";

type ByKey = Record<SettingKey, SettingItem>;

const TABS = [
  { key: "levels", label: tr("Incident levels") },
  { key: "slack", label: "Slack" },
  { key: "email", label: tr("Email") },
  { key: "phones", label: tr("Phones") },
  { key: "language", label: tr("Language") },
  { key: "network", label: tr("Network") },
] as const;
type Tab = (typeof TABS)[number]["key"];

/** Where a value comes from, and the way back to the deployment's value. */
function Source({ item, now, onReset }: { item: SettingItem; now: number; onReset: () => void }) {
  if (item.source === "environment") {
    return <span className="field-hint"><T k="From the environment (<code>{env}</code>)" c={{ code: (kids) => <code>{kids}</code> }} v={{ env: item.env }} /></span>;
  }
  return (
    <span className="field-hint">
      {item.updated_by ? tr("Set here by {name} {when}", { name: item.updated_by, when: relative(item.updated_at, now) }) : tr("Set here {when}", { when: relative(item.updated_at, now) })} · <T k="<a>use <code>{env}</code> instead</a>" c={{ a: (kids) => <button type="button" className="link-btn" onClick={onReset}>{kids}</button>, code: (kids) => <code>{kids}</code> }} v={{ env: item.env }} />
    </span>
  );
}

export function Settings({ search }: { search: URLSearchParams }) {
  const { me, can } = useMe();
  const navigate = useNavigate();
  const asked = search.get("tab");
  const tab: Tab = (TABS.find((t) => t.key === asked)?.key ?? "levels") as Tab;
  const now = useNow(60000);
  const [items, setItems] = useState<ByKey | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState<string | null>(null);

  const [hosts, setHosts] = useState("");
  const [hookHosts, setHookHosts] = useState("");
  const [host, setHost] = useState("");
  const [port, setPort] = useState("");
  const [user, setUser] = useState("");
  const [password, setPassword] = useState("");
  const [sender, setSender] = useState("");
  const [starttls, setStarttls] = useState(true);
  const [relayUrl, setRelayUrl] = useState("");
  const [relayKey, setRelayKey] = useState("");
  const [relayContent, setRelayContent] = useState(true);
  const [testTo, setTestTo] = useState("");
  const [testResult, setTestResult] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = (list: SettingItem[]) => {
    const m = Object.fromEntries(list.map((s) => [s.key, s])) as ByKey;
    setItems(m);
    setHosts(((m.prometheus_allowed_hosts.value as string[]) ?? []).join("\n"));
    setHookHosts(((m.webhook_private_hosts?.value as string[]) ?? []).join("\n"));
    setHost(String(m.smtp_host.value ?? ""));
    setPort(m.smtp_port.value == null ? "" : String(m.smtp_port.value));
    setUser(String(m.smtp_user.value ?? ""));
    setSender(String(m.smtp_from.value ?? ""));
    setStarttls(Boolean(m.smtp_starttls.value));
    setPassword("");
    setRelayUrl(String(m.relay_url.value ?? ""));
    setRelayKey("");
    setRelayContent(m.relay_send_content?.value !== false);
  };

  useEffect(() => {
    if (!can("admin")) return;
    settingsApi.get().then((r) => load(r.settings)).catch((e) => setError((e as Error).message));
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const [relayStatus, setRelayStatus] = useState<RelayStatus | null>(null);
  const loadRelayStatus = () => settingsApi.relayStatus().then(setRelayStatus).catch(() => setRelayStatus(null));
  useEffect(() => {
    if (can("admin")) loadRelayStatus();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const [slack, setSlack] = useState<SlackStatus | null>(null);
  useEffect(() => {
    if (can("admin")) slackApi.status().then(setSlack).catch(() => undefined);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const put = async (body: SettingsIn, what: string) => {
    setError(null); setSaved(null); setBusy(true);
    try {
      const r = await settingsApi.put(body);
      load(r.settings);
      if (r.slack) setSlack(r.slack);
      let msg = r.changed.length ? tr("{what} saved.", { what }) : tr("Nothing changed.");
      if (r.relay_phones) {
        loadRelayStatus();
        const p = r.relay_phones;
        msg += (" " + tr("Phones signed in at the relay: {registered}", { registered: p.registered }))
          + (p.refused ? tr(", refused: {refused} (see My account → Phones)", { refused: p.refused }) : "")
          + (p.error ? tr(", could not reach the relay for {error} (tried again on the next page)", { error: p.error }) : "") + ".";
      }
      setSaved(msg);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  // Only fields that CHANGED are sent: saving must not turn every value the environment
  // supplies into an override that silently stops following the deployment.
  const changedOnly = (want: SettingsIn): SettingsIn => {
    const out: SettingsIn = {};
    for (const [k, v] of Object.entries(want) as [SettingKey, SettingsIn[SettingKey]][]) {
      const cur = items?.[k]?.value ?? null;
      if (JSON.stringify(cur) !== JSON.stringify(v)) out[k] = v;
    }
    return out;
  };

  const saveHosts = () => put(changedOnly({
    prometheus_allowed_hosts: hosts.split(/[\s,]+/).map((h) => h.trim().toLowerCase()).filter(Boolean),
  }), tr("Prometheus hosts"));

  const saveHookHosts = () => put(changedOnly({
    webhook_private_hosts: hookHosts.split(/[\s,]+/).map((h) => h.trim().toLowerCase()).filter(Boolean),
  }), tr("Internal webhook hosts"));

  const saveSmtp = () => {
    const body = changedOnly({
      smtp_host: host.trim() || null, smtp_port: port.trim() ? Number(port) : null,
      smtp_user: user.trim() || null, smtp_from: sender.trim() || null, smtp_starttls: starttls,
    });
    if (password) body.smtp_password = password; // omitted = keep the stored one
    return put(body, tr("Email settings"));
  };

  const saveRelay = () => {
    const body = changedOnly({ relay_url: relayUrl.trim().replace(/\/+$/, "") || null, relay_send_content: relayContent });
    if (relayKey.trim()) body.relay_key = relayKey.trim(); // omitted = keep the stored one
    return put(body, tr("Push relay"));
  };

  const test = async () => {
    setTestResult(tr("sending…"));
    try {
      const r = await settingsApi.testSmtp(testTo.trim() || undefined);
      setTestResult(r.ok ? tr("✓ sent to {to}", { to: r.to }) : `✗ ${r.error}`);
    } catch (e) {
      setTestResult(`✗ ${(e as Error).message}`);
    }
  };

  if (!can("admin")) {
    return <div className="page"><h2>{tr("Settings")}</h2><p className="notice">{tr("Only admins can see and change settings.")}</p></div>;
  }

  return (
    <div className="page">
      <div className="section-head"><h2>{tr("Settings")}</h2></div>
      <p className="glance">{tr("Values set here override the environment variables the deployment sets. Only fields you change become overrides; “use … instead” hands one back to the environment.")}</p>
      <div className="seg seg--tabs" role="tablist" aria-label={tr("Settings sections")}>
        {TABS.map((t) => (
          <button key={t.key} role="tab" aria-selected={tab === t.key} className={`seg-btn${tab === t.key ? " active" : ""}`}
            onClick={() => { setSaved(null); setError(null); navigate(t.key === "levels" ? "/settings" : `/settings?tab=${t.key}`); }}>{t.label}</button>
        ))}
      </div>
      <ErrorNotice>{error}</ErrorNotice>
      {saved && <p className="small ok-ink">{saved}</p>}

      {items && tab === "levels" && <LevelsCard item={items.incident_levels} busy={busy} now={now} put={put} />}
      {items && tab === "language" && <LanguageCard item={items.default_language} busy={busy} now={now} put={put} />}
      {items && tab === "slack" && <SlackCard items={items} status={slack} busy={busy} now={now} put={put} />}
      {items && tab === "network" && (
        <>
          <form className="card pad form-stack narrow settings-card" onSubmit={(e) => { e.preventDefault(); saveHosts(); }}>
            <h3><Icon name="chart" size={16} />{" "}{tr("Prometheus hosts")}</h3>
            <p className="muted small">{tr("The hosts an integration may be compared with (Integrations → Compare with Prometheus). Shorthop only calls hosts on this list.")}</p>
            <Field label={tr("Allowed hosts")} hint={tr("One per line — host name or IP only, no scheme or port. Example: monitoring-prometheus.monitoring.svc.cluster.local")}>
              <textarea className="mono" rows={4} value={hosts} onChange={(e) => setHosts(e.target.value)} placeholder="prometheus.monitoring.svc.cluster.local" />
            </Field>
            <Source item={items.prometheus_allowed_hosts} now={now} onReset={() => put({ prometheus_allowed_hosts: null }, tr("Prometheus hosts"))} />
            <div className="detail-actions"><button className="btn-primary" disabled={busy}>{tr("Save")}</button></div>
          </form>

          {items.webhook_private_hosts && (
            <form className="card pad form-stack narrow settings-card" onSubmit={(e) => { e.preventDefault(); saveHookHosts(); }}>
              <h3><Icon name="link" size={16} />{" "}{tr("Internal webhook hosts")}</h3>
              <p className="muted small">{tr("Webhook channels may only call public addresses, so a channel cannot be used to reach this server's own network. List a host here to allow it anyway, for example an internal chat server.")}</p>
              <Field label={tr("Allowed internal hosts")} hint={tr("One per line — host name or IP only, no scheme or port. Example: chat.internal.example.com")}>
                <textarea className="mono" rows={3} value={hookHosts} onChange={(e) => setHookHosts(e.target.value)} placeholder="chat.internal.example.com" />
              </Field>
              <Source item={items.webhook_private_hosts} now={now} onReset={() => put({ webhook_private_hosts: null }, tr("Internal webhook hosts"))} />
              <div className="detail-actions"><button className="btn-primary" disabled={busy}>{tr("Save")}</button></div>
            </form>
          )}
        </>
      )}

      {items && tab === "email" && (
        <>
          <form className="card pad form-stack narrow settings-card" onSubmit={(e) => { e.preventDefault(); saveSmtp(); }}>
            <h3><Icon name="mail" size={16} />{" "}{tr("Email (SMTP)")}</h3>
            <p className="muted small">{tr("The server Shorthop sends pages and channel email through.")}</p>
            <div className="smtp-grid">
              <Field label={tr("Server")}><input value={host} onChange={(e) => setHost(e.target.value)} placeholder="smtp.example.com" /></Field>
              <Field label={tr("Port")}><input inputMode="numeric" value={port} onChange={(e) => setPort(e.target.value.replace(/\D/g, ""))} placeholder="587" /></Field>
            </div>
            <Source item={items.smtp_host} now={now} onReset={() => put({ smtp_host: null }, tr("Server"))} />
            <label className="check"><input type="checkbox" checked={starttls} onChange={(e) => setStarttls(e.target.checked)} />{" "}{tr("Use STARTTLS (port 465 always uses TLS)")}</label>
            <Field label={tr("Username")}><input autoComplete="off" value={user} onChange={(e) => setUser(e.target.value)} /></Field>
            <Field label={tr("Password")} hint={items.smtp_password.is_set ? tr("A password is stored — it is never shown. Leave empty to keep it.") : tr("No password stored.")}>
              <input type="password" autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder={items.smtp_password.is_set ? "••••••" : ""} />
            </Field>
            {items.smtp_password.source === "settings" && (
              <span className="field-hint"><T k="<a>Remove the stored password</a> (use <code>SMTP_PASSWORD</code> instead)" c={{ a: (kids) => <button type="button" className="link-btn" onClick={() => put({ smtp_password: null }, tr("Password"))}>{kids}</button>, code: (kids) => <code>{kids}</code> }} /></span>
            )}
            <Field label={tr("From")} hint={tr("An address, or 'Name <address>'.")}><input value={sender} onChange={(e) => setSender(e.target.value)} placeholder="Shorthop <alerts@example.com>" /></Field>
            <Source item={items.smtp_from} now={now} onReset={() => put({ smtp_from: null }, tr("From address"))} />
            <div className="detail-actions"><button className="btn-primary" disabled={busy}>{tr("Save")}</button></div>
          </form>

          <TestEmail me={me?.email} testTo={testTo} setTestTo={setTestTo} testResult={testResult} onTest={test} />
        </>
      )}

      {items && tab === "phones" && (
        <>
          <form className="card pad form-stack narrow settings-card" onSubmit={(e) => { e.preventDefault(); saveRelay(); }}>
            <h3><Icon name="phone" size={16} />{" "}{tr("Push relay")}</h3>
            <p className="muted small">{tr("Pages reach the Shorthop app through the relay at shorthop.io. It receives each phone's push token and name, and for each page the incident id plus — unless you switch it off below — the lock-screen text: the incident title and the alert's summary. The relay passes that text to the phone and never stores or logs it. Leave both empty to push straight to Expo with this install's own credentials.")}</p>
            {relayStatus?.configured && <RelayAccount s={relayStatus} />}
            <Field label={tr("Relay URL")} hint={tr("https:// and the host only, e.g. https://relay.shorthop.io")}>
              <input value={relayUrl} onChange={(e) => setRelayUrl(e.target.value)} placeholder="https://relay.shorthop.io" />
            </Field>
            <Source item={items.relay_url} now={now} onReset={() => put({ relay_url: null }, tr("Relay URL"))} />
            <Field label={tr("Installation key")} hint={items.relay_key.is_set ? tr("A key is stored — it is never shown. Leave empty to keep it.") : tr("From your account at shorthop.io (shr_…).")}>
              <input type="password" autoComplete="off" className="mono" value={relayKey} onChange={(e) => setRelayKey(e.target.value)} placeholder={items.relay_key.is_set ? "••••••" : "shr_…"} />
            </Field>
            {items.relay_key.source === "settings" && (
              <span className="field-hint"><T k="<a>Remove the stored key</a> (use <code>RELAY_KEY</code> instead)" c={{ a: (kids) => <button type="button" className="link-btn" onClick={() => put({ relay_key: null }, tr("Installation key"))}>{kids}</button>, code: (kids) => <code>{kids}</code> }} /></span>
            )}
            <label className="check"><input type="checkbox" checked={relayContent} onChange={(e) => setRelayContent(e.target.checked)} />{" "}{tr("Show what fired on the lock screen")}</label>
            <span className="field-hint">{tr("On: \"Firing: #12 Disk almost full — /var at 94%\". Off: the relay gets only the incident id and the phone shows \"An incident needs your attention\" until the app is opened.")}</span>
            {items.relay_send_content && <Source item={items.relay_send_content} now={now} onReset={() => put({ relay_send_content: null }, tr("Lock-screen text"))} />}
            <p className="muted small">{tr("Saving a new URL or key signs every phone in at the relay again. The first 3 phones are free; past that the relay refuses new phones until a payment method is added — phones already signed in keep receiving pages.")}</p>
            <div className="detail-actions"><button className="btn-primary" disabled={busy}>{tr("Save")}</button></div>
          </form>

        </>
      )}
    </div>
  );
}


type Put = (body: SettingsIn, what: string) => Promise<void>;

function TestEmail({ me, testTo, setTestTo, testResult, onTest }: {
  me: string | undefined; testTo: string; setTestTo: (v: string) => void; testResult: string | null; onTest: () => void;
}) {
  return (
    <form className="card pad form-stack narrow settings-card" onSubmit={(e) => { e.preventDefault(); onTest(); }}>
      <h3><Icon name="megaphone" size={16} />{" "}{tr("Send a test email")}</h3>
      <p className="muted small">{tr("Uses the saved settings above — save first.")}</p>
      <div className="form-row">
        <input aria-label={tr("Send the test to")} value={testTo} onChange={(e) => setTestTo(e.target.value)} placeholder={me ?? "you@example.com"} />
        <button className="btn-ghost">{tr("Send test")}</button>
      </div>
      {testResult && <p className={`small ${testResult.startsWith("✓") ? "ok-ink" : testResult.startsWith("✗") ? "error" : "muted"}`}>{testResult}</p>}
    </form>
  );
}

/** The language of what Shorthop sends when it has no reader's own choice to go by. */
function LanguageCard({ item, busy, now, put }: { item: SettingItem; busy: boolean; now: number; put: Put }) {
  const [lang, setLang] = useState(String(item.value));
  useEffect(() => setLang(String(item.value)), [item.value]);
  return (
    <form className="card pad form-stack narrow settings-card" onSubmit={(e) => { e.preventDefault(); if (lang !== item.value) put({ default_language: lang }, tr("Language")); }}>
      <h3><Icon name="chat" size={16} />{" "}{tr("Language of messages")}</h3>
      <p className="muted small">{tr("For shared channels (Slack, email, Teams, a phone number), and for notifications, texts, calls and email to people who have not chosen a language under My account → Profile. Alert names, summaries and notes stay as they were written.")}</p>
      <Field label={tr("Language")} hint={tr("Webhooks without a body template and Jira comments are always in English.")}>
        <select value={lang} onChange={(e) => setLang(e.target.value)}>
          {LANGUAGES.map((l) => <option key={l.code} value={l.code} lang={l.code}>{l.name}</option>)}
        </select>
      </Field>
      <Source item={item} now={now} onReset={() => put({ default_language: null }, tr("Language"))} />
      <div className="detail-actions"><button className="btn-primary" disabled={busy}>{tr("Save")}</button></div>
    </form>
  );
}

/** The Slack app: two tokens, how to make them, and whether this server is connected. */
function SlackCard({ items, status, busy, now, put }: { items: ByKey; status: SlackStatus | null; busy: boolean; now: number; put: Put }) {
  const [bot, setBot] = useState("");
  const [app, setApp] = useState("");
  const [manifest, setManifest] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const showManifest = async () => {
    const m = await slackApi.manifest();
    setManifest(JSON.stringify(m.manifest, null, 2));
  };
  const save = () => {
    const body: SettingsIn = {};
    if (bot.trim()) body.slack_bot_token = bot.trim();
    if (app.trim()) body.slack_app_token = app.trim();
    return put(body, "Slack").then(() => { setBot(""); setApp(""); });
  };
  const state = !status ? null
    : status.connected ? <span className="badge ok">{tr("Connected to {team} as @{bot_user}", { team: status.team, bot_user: status.bot_user })}</span>
      : status.configured ? <span className="badge danger">{tr("Not connected")}{status.error ? ` — ${status.error}` : ""}</span>
        : <span className="badge neutral">{tr("Not set up")}</span>;
  return (
    <form className="card pad form-stack narrow settings-card" onSubmit={(e) => { e.preventDefault(); save(); }}>
      <h3><Icon name="chat" size={16} /> Slack</h3>
      <p className="muted small"><T k="Incidents appear in Slack as one live message each, with buttons to acknowledge, resolve, set the level, move to another team, escalate, add a responder, snooze and add a note — done as the Shorthop user with the same email as the person who clicks. Shorthop connects <em>out</em> to Slack (Socket Mode), so no public URL is needed." c={{ em: (kids) => <em>{kids}</em> }} /></p>
      <div className="slack-status">{state}{status?.since && <span className="muted small">{tr("since {when} (this server)", { when: relative(status.since, now) })}</span>}</div>
      <ol className="small setup-steps">
        <li><T k="At <a>api.slack.com/apps</a>: <b>Create New App → From a manifest</b>, pick the workspace, paste" c={{ a: (kids) => <a href="https://api.slack.com/apps" target="_blank" rel="noreferrer">{kids}</a>, b: (kids) => <strong>{kids}</strong> }} />{" "}
          {manifest === null
            ? <button type="button" className="link-btn" onClick={showManifest}>{tr("this manifest")}</button>
            : <button type="button" className="link-btn" onClick={() => { navigator.clipboard?.writeText(manifest); setCopied(true); }}>{copied ? tr("copied ✓") : tr("copy the manifest")}</button>}.</li>
        <li><T k="<b>Install to Workspace</b>, then copy the <b>Bot User OAuth Token</b> (xoxb-…)." c={{ b: (kids) => <strong>{kids}</strong> }} /></li>
        <li><T k="<b>Basic Information → App-Level Tokens → Generate</b> with the scope <code>connections:write</code> (xapp-…)." c={{ b: (kids) => <strong>{kids}</strong>, code: (kids) => <code>{kids}</code> }} /></li>
        <li><T k="Paste both here, then add a channel of kind <b>Slack app</b> and use it in an escalation policy. People can also choose “Slack” in My account → How I'm paged." c={{ b: (kids) => <strong>{kids}</strong> }} /></li>
      </ol>
      {manifest !== null && <pre className="manifest-box">{manifest}</pre>}
      <Field label={tr("Bot token")} hint={items.slack_bot_token?.is_set ? tr("A token is stored — it is never shown. Leave empty to keep it.") : "xoxb-…"}>
        <input type="password" autoComplete="off" className="mono" value={bot} onChange={(e) => setBot(e.target.value)} placeholder={items.slack_bot_token?.is_set ? "••••••" : "xoxb-…"} />
      </Field>
      <Field label={tr("App-level token")} hint={items.slack_app_token?.is_set ? tr("A token is stored — it is never shown. Leave empty to keep it.") : "xapp-… (connections:write)"}>
        <input type="password" autoComplete="off" className="mono" value={app} onChange={(e) => setApp(e.target.value)} placeholder={items.slack_app_token?.is_set ? "••••••" : "xapp-…"} />
      </Field>
      {(items.slack_bot_token?.source === "settings" || items.slack_app_token?.source === "settings") && (
        <span className="field-hint"><T k="<a>Remove the stored tokens</a> (use <code>SLACK_BOT_TOKEN</code> / <code>SLACK_APP_TOKEN</code> instead — unset there turns Slack off)" c={{ a: (kids) => <button type="button" className="link-btn" onClick={() => put({ slack_bot_token: null, slack_app_token: null }, "Slack")}>{kids}</button>, code: (kids) => <code>{kids}</code> }} /></span>
      )}
      <p className="muted small"><T k="The command is <code>{command}</code>: <code>oncall</code>, <code>incidents</code>, <code>show 42</code>, <code>ack 42</code>, <code>level 42 P1</code>, <code>snooze 42 2h</code>. Every server connects; Slack delivers each click to one of them." c={{ code: (kids) => <code>{kids}</code> }} v={{ command: status?.command ?? "/shorthop" }} /></p>
      <div className="detail-actions"><button className="btn-primary" disabled={busy || (!bot.trim() && !app.trim())}>{tr("Save and connect")}</button></div>
    </form>
  );
}

/** Incident levels: the list people pick from, most urgent first, each mapped to a severity. */
function LevelsCard({ item, busy, now, put }: { item: SettingItem | undefined; busy: boolean; now: number; put: Put }) {
  const stored = (item?.value as Level[] | null) ?? [];
  const [rows, setRows] = useState<Level[]>(stored);
  useEffect(() => setRows(stored), [JSON.stringify(stored)]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!item) return null;
  const set = (i: number, patch: Partial<Level>) => setRows(rows.map((r, j) => (j === i ? { ...r, ...patch } : r)));
  const move = (i: number, d: number) => {
    const j = i + d;
    if (j < 0 || j >= rows.length) return;
    const next = [...rows];
    [next[i], next[j]] = [next[j], next[i]];
    setRows(next);
  };
  const dirty = JSON.stringify(rows) !== JSON.stringify(stored);
  return (
    <form className="card pad form-stack narrow settings-card" onSubmit={(e) => { e.preventDefault(); put({ incident_levels: rows }, tr("Incident levels")); }}>
      <h3><Icon name="flag" size={16} />{" "}{tr("Incident levels")}</h3>
      <p className="muted small"><T k="What responders pick on an incident (in Shorthop and in Slack), most urgent first. Each level sets the incident's severity, which the contact rules read. Until someone picks one, an incident takes the most urgent <code>level</code> label on its alerts (a label rule can set it), else the level its severity maps to." c={{ code: (kids) => <code>{kids}</code> }} /></p>
      <ul className="contact-rules">
        {rows.map((r, i) => (
          <li key={i} className="level-row">
            <input aria-label={tr("Level name")} maxLength={20} value={r.name} onChange={(e) => set(i, { name: e.target.value })} placeholder="P1" />
            <input aria-label={tr("Description")} maxLength={200} value={r.description} onChange={(e) => set(i, { description: e.target.value })} placeholder={tr("Customers are affected now")} />
            <input aria-label={tr("Severity")} maxLength={40} value={r.severity} onChange={(e) => set(i, { severity: e.target.value.toLowerCase() })} placeholder="critical" />
            <span className="row-actions">
              <button type="button" className="btn-ghost btn-sm" aria-label={tr("Move up")} disabled={i === 0} onClick={() => move(i, -1)}><Icon name="arrowUp" size={13} /></button>
              <button type="button" className="btn-ghost btn-sm" aria-label={tr("Move down")} disabled={i === rows.length - 1} onClick={() => move(i, 1)}><Icon name="arrowDown" size={13} /></button>
              <button type="button" className="btn-ghost btn-sm btn-danger" aria-label={tr("Remove level")} disabled={rows.length === 1} onClick={() => setRows(rows.filter((_, j) => j !== i))}><Icon name="trash" size={13} /></button>
            </span>
          </li>
        ))}
      </ul>
      <div><button type="button" className="btn-ghost btn-sm" disabled={rows.length >= 10} onClick={() => setRows([...rows, { name: "", severity: "", description: "" }])}><Icon name="plus" size={14} />{" "}{tr("Add level")}</button></div>
      <Source item={item} now={now} onReset={() => put({ incident_levels: null }, tr("Incident levels"))} />
      <p className="muted small">{tr("Changing the list does not change incidents that already have a level.")}</p>
      <div className="detail-actions"><button className="btn-primary" disabled={busy || !dirty}>{tr("Save")}</button></div>
    </form>
  );
}


/** SHOR-14: what the relay says about this install, and the way to the customer account page
 * (phones, card, invoices). The link comes from the relay itself, so lab and live each point at
 * their own; the server only passes on an https:// address. */
function RelayAccount({ s }: { s: RelayStatus }) {
  if (!s.ok) {
    return <div className="small notice--inline-warn">{tr("The push relay could not be asked: {error}", { error: s.error })}</div>;
  }
  const over = (s.signed_in ?? 0) >= (s.free ?? 0) && !s.card_on_file;
  return (
    <div className="relay-account">
      <div className="small">
        <strong>{s.name}</strong> · {tn(s.signed_in ?? 0, "{n} phone signed in", "{n} phones signed in")}, {tr("{n} free", { n: s.free })} · {s.card_on_file ? tr("card on file") : tr("no card")}
      </div>
      {over && <div className="small notice--inline-warn">{tr("All free phones are in use. Add a card to sign in another — phones already signed in keep receiving pages.")}</div>}
      {s.account_url && (
        <a className="btn-ghost relay-account-link" href={s.account_url} target="_blank" rel="noopener noreferrer">
          <Icon name="card" size={14} />{" "}{tr("Manage phones, card and invoices")}
        </a>
      )}
      <div className="field-hint">{tr("The account page signs in with the installation's contact email.")}</div>
    </div>
  );
}
