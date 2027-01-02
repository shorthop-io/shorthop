import { useState } from "react";
import { api, paging, type Channel, type Integration, type ShadowStatus } from "../api";
import { Link, useMe, useNow, usePoll } from "../app";
import { Icon } from "../components/Icon";
import { Empty, ErrorNotice, Field, ShowOnce } from "../components/ui";
import { parseTs, relative } from "../time";
import { WatchBox, WatchSection } from "./WatchChecks";
import { T } from "../i18n/T";
import { tr, word } from "../i18n";

const KINDS = [
  { value: "prometheus", label: tr("Prometheus (direct)"), hint: tr("Prometheus sends here instead of, or as well as, an Alertmanager.") },
  { value: "alertmanager", label: tr("Alertmanager webhook"), hint: tr("For an Alertmanager you keep — its webhook_configs payload.") },
  { value: "webhook", label: tr("Generic webhook"), hint: tr("Anything that can POST JSON: Grafana, CI, scripts.") },
  { value: "messages", label: tr("Messages (send)"), hint: tr("Not alerts: a key another service uses to send reports and notes to the channels you allow here. Nothing it sends pages anyone.") },
  { value: "internal", label: tr("Built-in"), hint: tr("Shorthop's own alerts about its inputs.") },
];

/** A Prometheus that delivers nothing for this long is worth a look: it re-sends firing
 *  alerts every minute and the Watchdog alert is always firing. */
const STALE_MIN = 10;

function health(i: Integration, now: number): { tone: string; text: string } {
  if (i.kind === "internal") return { tone: "neutral", text: tr("built-in") };
  if (!i.enabled) return { tone: "neutral", text: tr("disabled##integration") };
  if (!i.last_received_at) return { tone: "warn", text: i.kind === "messages" ? tr("nothing sent yet") : tr("nothing received yet") };
  const ageMin = (now - parseTs(i.last_received_at).getTime()) / 60000;
  if (i.kind === "messages") return ageMin > 24 * 60 ? { tone: "neutral", text: tr("quiet") } : { tone: "ok", text: tr("sending") };
  if (i.kind === "prometheus") {
    if (!i.last_watchdog_at) return { tone: "warn", text: tr("no Watchdog seen") };
    const wd = (now - parseTs(i.last_watchdog_at).getTime()) / 60000;
    if (wd > STALE_MIN) return { tone: "danger", text: tr("Watchdog silent for {wd} min", { wd: Math.round(wd) }) };
    return { tone: "ok", text: tr("healthy") };
  }
  return ageMin > 24 * 60 ? { tone: "neutral", text: tr("quiet") } : { tone: "ok", text: tr("receiving") };
}

function promSnippet(origin: string, token: string) {
  const host = new URL(origin);
  return `alerting:
  alertmanagers:
    - scheme: ${host.protocol.replace(":", "")}
      path_prefix: /ingest/prometheus
      authorization:
        credentials: ${token}
      static_configs:
        - targets: [${host.host}]`;
}

function messagesSnippet(origin: string, token: string, channel: string) {
  return `curl -X POST ${origin}/api/v1/messages \\
  -H 'Authorization: Bearer ${token}' \\
  -H 'Content-Type: application/json' \\
  -d '{"channels": ["${channel}"], "subject": "Weekly report", "text": "Hello from my service",
       "idempotency_key": "weekly-report-2026w51"}'`;
}

/** The channels a message can go to: Jira is incident-shaped, so not offered. */
const MESSAGE_KINDS: Channel["kind"][] = ["email", "slack", "webhook"];

function ChannelPicker({ channels, value, onChange }: { channels: Channel[]; value: string[]; onChange: (v: string[]) => void }) {
  const usable = channels.filter((c) => MESSAGE_KINDS.includes(c.kind));
  if (!usable.length) return <p className="muted small"><T k="No email, Slack or webhook channels yet — <a>create one</a> first." c={{ a: (kids) => <Link to="/channels">{kids}</Link> }} /></p>;
  return (
    <div className="scope-grid">
      {usable.map((c) => (
        <label key={c.id} className="check"><input type="checkbox" checked={value.includes(c.id)}
          onChange={(e) => onChange(e.target.checked ? [...value, c.id] : value.filter((x) => x !== c.id))} />
          {" "}{c.name} <span className="muted small">{word(c.kind)}{c.enabled ? "" : (" " + tr("· disabled"))}</span></label>
      ))}
    </div>
  );
}

export function Integrations() {
  const { can } = useMe();
  const now = useNow();
  const { data, error, refresh } = usePoll(() => api.listIntegrations(), [], 30000);
  // Shorthop Watch lives on the push relay; an unconfigured or unreachable relay is a reason
  // shown in the Watch parts of the page, never an error for the whole page.
  const watch = usePoll(() => api.listWatchChecks(), [], 60000);
  const refreshAll = () => { refresh(); watch.refresh(); };
  const [creating, setCreating] = useState(false);
  const [name, setName] = useState("");
  const [kind, setKind] = useState("prometheus");
  const [labels, setLabels] = useState("");
  const [allowed, setAllowed] = useState<string[]>([]);
  const [created, setCreated] = useState<Integration | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const parseLabels = (s: string): Record<string, string> | null => {
    const out: Record<string, string> = {};
    for (const part of s.split(",").map((p) => p.trim()).filter(Boolean)) {
      const m = /^([a-zA-Z_][a-zA-Z0-9_]*)=(.*)$/.exec(part);
      if (!m) return null;
      out[m[1]] = m[2];
    }
    return out;
  };

  const create = async () => {
    const extra = parseLabels(labels);
    if (!extra) { setFormError(tr("Extra labels must look like cluster=big, env=lab")); return; }
    setFormError(null);
    try {
      const i = await api.createIntegration(kind === "messages"
        ? { name: name.trim(), kind, extra_labels: {}, allowed_channels: allowed }
        : { name: name.trim(), kind, extra_labels: extra });
      setCreated(i);
      setCreating(false);
      setName(""); setLabels(""); setAllowed([]);
      refresh();
    } catch (e) {
      setFormError((e as Error).message);
    }
  };

  const rotate = async (i: Integration) => {
    if (!window.confirm(tr("Issue a new token for {name}? The current one stops working immediately — the sender must be updated.", { name: i.name }))) return;
    try {
      setCreated(await api.rotateIntegration(i.id));
      refresh();
    } catch (e) {
      setActionError((e as Error).message);
    }
  };

  const remove = async (i: Integration) => {
    const msg = i.last_received_at
      ? tr("Delete {name}? Its token stops working now. The alerts it delivered stay in the history (the integration is archived, not erased).", { name: i.name })
      : tr("Delete {name}? Its token stops working now.", { name: i.name });
    if (!window.confirm(msg)) return;
    try {
      await api.deleteIntegration(i.id);
      refresh();
    } catch (e) {
      setActionError((e as Error).message);
    }
  };

  const toggle = async (i: Integration) => {
    try {
      await api.updateIntegration(i.id, { enabled: !i.enabled });
      refresh();
    } catch (e) {
      setActionError((e as Error).message);
    }
  };

  const [editUrl, setEditUrl] = useState<string | null>(null);
  const [urlDraft, setUrlDraft] = useState("");
  const [checking, setChecking] = useState<string | null>(null);

  const saveUrl = async (i: Integration) => {
    setActionError(null);
    try {
      await api.updateIntegration(i.id, { prometheus_url: urlDraft.trim() || null });
      setEditUrl(null);
      if (urlDraft.trim()) await api.checkIntegration(i.id);
      refresh();
    } catch (e) {
      setActionError((e as Error).message);
    }
  };

  const checkNow = async (i: Integration) => {
    setChecking(i.id);
    setActionError(null);
    try {
      await api.checkIntegration(i.id);
      refresh();
    } catch (e) {
      setActionError((e as Error).message);
    } finally {
      setChecking(null);
    }
  };

  const manage = can("config:write");
  // Channel names for messages keys; listing channels needs oncall:read, which viewers have.
  const channels = usePoll(() => paging.listChannels(), [], 60000);
  const channelName = (id: string) => channels.data?.find((c) => c.id === id)?.name ?? tr("(deleted channel)");
  const [editChannels, setEditChannels] = useState<string | null>(null);
  const [channelsDraft, setChannelsDraft] = useState<string[]>([]);

  const saveChannels = async (i: Integration) => {
    setActionError(null);
    try {
      await api.updateIntegration(i.id, { allowed_channels: channelsDraft });
      setEditChannels(null);
      refresh();
    } catch (e) {
      setActionError((e as Error).message);
    }
  };

  return (
    <div className="page">
      <div className="section-head">
        <h2>{tr("Integrations")}</h2>
        {manage && !creating && (
          <button className="btn-primary" onClick={() => { setCreating(true); setCreated(null); }}>
            <Icon name="plus" size={15} />{" "}{tr("New integration")}
          </button>
        )}
      </div>
      <p className="glance">{tr("Each sender has its own door and its own token. A token only works on the door of its kind.")}</p>

      {created?.token && (
        <ShowOnce label={tr("Token for {name}", { name: created.name })} value={created.token}>
          {created.kind === "prometheus" ? (
            <>
              <p className="muted small">{tr("Add to prometheus.yml (beside any Alertmanager you keep):")}</p>
              <pre className="snippet">{promSnippet(window.location.origin, created.token)}</pre>
            </>
          ) : created.kind === "messages" ? (
            <>
              <p className="muted small"><T k="Give it to the service that sends. It may name only the channels allowed here; each message shows up in the <a>message log</a>." c={{ a: (kids) => <Link to="/messages">{kids}</Link> }} /></p>
              <pre className="snippet">{messagesSnippet(window.location.origin, created.token, channelName((created.allowed_channels ?? [])[0] ?? ""))}</pre>
            </>
          ) : (
            <p className="muted small"><T k="Send as <code>Authorization: Bearer …</code> to <code>{origin}{ingest_path}</code>" c={{ code: (kids) => <code>{kids}</code> }} v={{ origin: window.location.origin, ingest_path: created.ingest_path }} /></p>
          )}
        </ShowOnce>
      )}

      {creating && (
        <form className="card pad form-stack narrow" onSubmit={(e) => { e.preventDefault(); create(); }}>
          <Field label={tr("Name")}><input required value={name} maxLength={200} onChange={(e) => setName(e.target.value)} placeholder={kind === "messages" ? "billing-reports" : "prometheus-big"} /></Field>
          <Field label={tr("Kind")} hint={KINDS.find((k) => k.value === kind)?.hint}>
            <select value={kind} onChange={(e) => setKind(e.target.value)}>
              {KINDS.map((k) => <option key={k.value} value={k.value}>{k.label}</option>)}
            </select>
          </Field>
          {kind === "messages" ? (
            <fieldset>
              <legend>{tr("May send to")}</legend>
              <ChannelPicker channels={channels.data ?? []} value={allowed} onChange={setAllowed} />
            </fieldset>
          ) : (
            <Field label={tr("Extra labels (optional)")} hint={tr("Added to every alert from this sender, e.g. when two Prometheus servers set no external_labels.")}>
              <input value={labels} onChange={(e) => setLabels(e.target.value)} placeholder="cluster=big, env=lab" />
            </Field>
          )}
          <ErrorNotice>{formError}</ErrorNotice>
          <div className="detail-actions">
            <button className="btn-primary" disabled={!name.trim() || (kind === "messages" && !allowed.length)}>{tr("Create")}</button>
            <button type="button" className="btn-ghost" onClick={() => setCreating(false)}>{tr("Cancel")}</button>
          </div>
        </form>
      )}

      <ErrorNotice>{error}</ErrorNotice>
      <ErrorNotice>{actionError}</ErrorNotice>
      {data && data.length === 0 && <Empty icon="plug" title={tr("No integrations yet")}>{tr("Create one, then point a sender at it.")}</Empty>}

      <ul className="integration-list">
        {(data ?? []).map((i) => {
          const h = health(i, now);
          return (
            <li key={i.id} className="card integration-row">
              <div className="integration-main">
                <div className="alert-title">
                  <span className="alert-name">{i.name}</span>
                  <span className="badge neutral">{KINDS.find((k) => k.value === i.kind)?.label ?? i.kind}</span>
                  {i.kind !== "internal" && <span className={`badge ${h.tone}`}>{h.text}</span>}
                </div>
                {i.kind === "internal" ? (
                  <p className="muted small">{tr("Shorthop's own alerts about its inputs: a Prometheus whose Watchdog went silent, or one that disagrees with what is open here. No door, no usable token.")}</p>
                ) : (
                <dl className="kv kv-inline">
                  <div><dt>{i.kind === "messages" ? tr("Last message") : tr("Last delivery")}</dt><dd>{relative(i.last_received_at, now)}</dd></div>
                  {i.kind === "prometheus" && <div><dt>{tr("Watchdog")}</dt><dd>{relative(i.last_watchdog_at, now)}</dd></div>}
                  <div><dt>{tr("Door")}</dt><dd><code>{i.ingest_path}</code></dd></div>
                  <div><dt>{tr("Token")}</dt><dd><code>{i.prefix}…</code></dd></div>
                  {i.kind === "messages" && (
                    <div><dt>{tr("Sends to")}</dt><dd>{(i.allowed_channels ?? []).map(channelName).join(", ")}</dd></div>
                  )}
                  {Object.keys(i.extra_labels).length > 0 && (
                    <div><dt>{tr("Adds")}</dt><dd>{Object.entries(i.extra_labels).map(([k, v]) => `${k}=${v}`).join(", ")}</dd></div>
                  )}
                </dl>
                )}
                {i.kind === "prometheus" && (
                  <div className="shadow-box">
                    {editUrl === i.id ? (
                      <form className="form-row" onSubmit={(e) => { e.preventDefault(); saveUrl(i); }}>
                        <input aria-label={tr("Prometheus URL")} value={urlDraft} autoFocus
                          placeholder="http://monitoring-prometheus.monitoring.svc.cluster.local:9090"
                          onChange={(e) => setUrlDraft(e.target.value)} />
                        <button className="btn-primary btn-sm">{tr("Save")}</button>
                        <button type="button" className="btn-ghost btn-sm" onClick={() => setEditUrl(null)}>{tr("Cancel")}</button>
                      </form>
                    ) : i.prometheus_url ? (
                      <Shadow status={i.shadow_status} now={now} />
                    ) : (
                      <p className="muted small">{tr("Not compared with a Prometheus. Give its URL and Shorthop checks every minute that what Prometheus says is firing is what is open here.")}</p>
                    )}
                    {editUrl !== i.id && (
                      <div className="row-actions">
                        {i.prometheus_url && (
                          <button className="btn-ghost btn-sm" disabled={checking === i.id} onClick={() => checkNow(i)}>
                            <Icon name="refresh" size={14} /> {checking === i.id ? tr("Checking…") : tr("Check now")}
                          </button>
                        )}
                        {manage && (
                          <button className="btn-ghost btn-sm" onClick={() => { setEditUrl(i.id); setUrlDraft(i.prometheus_url ?? ""); }}>
                            <Icon name="edit" size={14} /> {i.prometheus_url ? tr("Change Prometheus") : tr("Compare with Prometheus")}
                          </button>
                        )}
                        {i.prometheus_url && <span className="muted small"><code>{i.prometheus_url}</code></span>}
                      </div>
                    )}
                  </div>
                )}
                {i.kind === "messages" && (
                  <div className="shadow-box">
                    {editChannels === i.id ? (
                      <form className="form-stack" onSubmit={(e) => { e.preventDefault(); saveChannels(i); }}>
                        <ChannelPicker channels={channels.data ?? []} value={channelsDraft} onChange={setChannelsDraft} />
                        <div className="row-actions">
                          <button className="btn-primary btn-sm" disabled={!channelsDraft.length}>{tr("Save")}</button>
                          <button type="button" className="btn-ghost btn-sm" onClick={() => setEditChannels(null)}>{tr("Cancel")}</button>
                        </div>
                      </form>
                    ) : (
                      <div className="row-actions">
                        {manage && (
                          <button className="btn-ghost btn-sm" onClick={() => { setEditChannels(i.id); setChannelsDraft(i.allowed_channels ?? []); }}>
                            <Icon name="edit" size={14} />{" "}{tr("Change channels")}
                          </button>
                        )}
                        {manage && <Link to={`/messages?key=${encodeURIComponent(i.id)}`}>{tr("Messages from this key")}</Link>}
                      </div>
                    )}
                  </div>
                )}
                {i.kind === "prometheus" && (
                  <WatchBox integ={i} watch={watch.data} watchError={watch.error} manage={manage} now={now}
                    onChange={refreshAll} onError={setActionError} />
                )}
              </div>
              {manage && i.kind !== "internal" && (
                <div className="row-actions">
                  <button className="btn-ghost btn-sm" onClick={() => rotate(i)}><Icon name="refresh" size={14} />{" "}{tr("New token")}</button>
                  <button className="btn-ghost btn-sm" onClick={() => toggle(i)}>{i.enabled ? tr("Disable") : tr("Enable")}</button>
                  <button className="btn-ghost btn-sm btn-danger" aria-label={tr("Delete {name}", { name: i.name })} onClick={() => remove(i)}><Icon name="trash" size={14} /></button>
                </div>
              )}
            </li>
          );
        })}
      </ul>

      <WatchSection watch={watch.data} watchError={watch.error} manage={manage} now={now} onChange={refreshAll} />
    </div>
  );
}

function Shadow({ status, now }: { status: ShadowStatus | null; now: number }) {
  if (!status) return <p className="muted small">{tr("Not checked yet — the first comparison runs within a minute.")}</p>;
  const checked = <span className="muted small">{" "}{tr("· checked {when}", { when: relative(status.checked_at, now) })}</span>;
  if (status.error) {
    return <p className="notice notice--warn notice--icon"><Icon name="alert" size={15} />
      <span>{tr("Could not compare: {error}", { error: status.error })}{checked}</span></p>;
  }
  const missing = status.missing.length;
  const extra = status.extra.length;
  if (!missing && !extra) {
    return (
      <p className="shadow-ok"><Icon name="check" size={15} />
        <span>{tr("Matches Prometheus — {prometheus_firing} firing there, {shorthop_open} open here", { prometheus_firing: status.prometheus_firing, shorthop_open: status.shorthop_open })}{checked}
          {status.unconfirmed ? <span className="muted small">{" "}{tr("· {unconfirmed} difference(s) being re-checked", { unconfirmed: status.unconfirmed })}</span> : null}</span>
      </p>
    );
  }
  return (
    <div className="notice notice--warn shadow-diff">
      <p className="notice--icon"><Icon name="alert" size={15} />
        <span><strong>{missing ? tr("{missing} firing in Prometheus but not here", { missing }) : ""}{missing && extra ? "; " : ""}{extra ? tr("{extra} open here but not firing in Prometheus", { extra }) : ""}</strong>{checked}</span></p>
      <ul>
        {status.missing.map((d, k) => <li key={`m${k}`}><span className="badge danger">{tr("missing")}</span> {d.alertname} <code>{fmtLabels(d.labels)}</code></li>)}
        {status.extra.map((d, k) => <li key={`e${k}`}><span className="badge neutral">{tr("extra")}</span> {d.alertname} <code>{fmtLabels(d.labels)}</code></li>)}
      </ul>
    </div>
  );
}

function fmtLabels(labels: Record<string, string>) {
  return Object.entries(labels).filter(([k]) => k !== "alertname").slice(0, 4).map(([k, v]) => `${k}=${v}`).join(" ");
}
