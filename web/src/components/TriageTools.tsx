import { useState } from "react";
import { triage, type McpServer, type McpServerIn } from "../api";
import { usePoll, useNow } from "../app";
import { relative } from "../time";
import { Icon } from "./Icon";
import { Empty, ErrorNotice, Field } from "./ui";
import { T } from "../i18n/T";
import { tn, tr } from "../i18n";

/* The built-in engine's tools (triage.md P4): which tools a profile may call, and the MCP
   servers they come from. A gateway is one server; direct servers are several. */

/** Checkbox list of every tool, grouped by server. Tools a server does not mark read-only are
 *  flagged: they may change something, and an agent only suggests. */
export function ToolPicker({ value, onChange }: { value: string[]; onChange: (v: string[]) => void }) {
  const tools = usePoll(() => triage.tools(), []);
  const groups = new Map<string, typeof tools.data>();
  for (const t of tools.data ?? []) groups.set(t.server, [...(groups.get(t.server) ?? []), t]);
  const known = new Set((tools.data ?? []).map((t) => t.key));
  const gone = value.filter((k) => tools.data && !known.has(k));
  const toggle = (key: string, on: boolean) => onChange(on ? [...value, key] : value.filter((k) => k !== key));
  return (
    <div className="tool-picker">
      <ErrorNotice>{tools.error}</ErrorNotice>
      {[...groups.entries()].map(([server, list]) => (
        <fieldset key={server} className="tool-group">
          <legend>{server}{list![0].enabled === false ? (" " + tr("(switched off)")) : ""}</legend>
          {list!.map((t) => (
            <label key={t.key} className="check tool-row" title={t.description}>
              <input type="checkbox" checked={value.includes(t.key)} onChange={(e) => toggle(t.key, e.target.checked)} />
              <span>
                <code>{t.name}</code>
                {!t.read_only && <span className="badge warn">{tr("may change things")}</span>}
                {t.description && <span className="muted small tool-desc">{t.description}</span>}
              </span>
            </label>
          ))}
        </fieldset>
      ))}
      {gone.length > 0 && (
        <p className="error small"><T k="No longer offered (refresh the server, or untick): {list} <a>untick them</a>" c={{ a: (kids) => <button type="button" className="link-btn" onClick={() => onChange(value.filter((k) => known.has(k)))}>{kids}</button> }} v={{ list: gone.join(", ") }} /></p>
      )}
    </div>
  );
}

interface Draft extends McpServerIn { id: string | null; secret: string; hasSecret: boolean }
const blank = (): Draft => ({ id: null, name: "", url: "", auth_kind: "bearer", auth_header_name: null, enabled: true, secret: "", hasSecret: false });

export function McpServers({ manage }: { manage: boolean }) {
  const now = useNow();
  const servers = usePoll(() => triage.listServers(), []);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);

  const save = async () => {
    if (!draft) return;
    setError(null);
    const { id, secret, hasSecret: _h, ...rest } = draft;
    const body: McpServerIn = { ...rest, ...(secret.trim() ? { auth_secret: secret.trim() } : {}) };
    try {
      const row = id ? await triage.updateServer(id, body) : await triage.createServer(body);
      setDraft(null);
      // A new server is no use until its tools are known: read them now.
      if (!id) await triage.refreshServer(row.id);
      servers.refresh();
    } catch (e) {
      setError((e as Error).message);
    }
  };

  const refresh = async (s: McpServer) => {
    setBusy(s.id);
    setError(null);
    try {
      await triage.refreshServer(s.id);
      servers.refresh();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(null);
    }
  };

  const remove = async (s: McpServer) => {
    if (!window.confirm(tr("Remove MCP server \"{name}\"?", { name: s.name }))) return;
    setError(null);
    try {
      await triage.deleteServer(s.id);
      servers.refresh();
    } catch (e) {
      setError((e as Error).message);
    }
  };

  return (
    <section className="card pad">
      <div className="runbook-head">
        <h3 className="sub">{tr("MCP servers")}</h3>
        {manage && !draft && <button className="btn-ghost btn-sm" onClick={() => { setError(null); setDraft(blank()); }}><Icon name="plus" size={14} />{" "}{tr("Add server")}</button>}
      </div>
      <p className="muted small">
        {tr("Where a built-in agent's tools come from. One gateway in front of every system is one entry; without one, add each MCP server. Streamable HTTP only. A server on a private address must be listed in WEBHOOK_PRIVATE_HOSTS.")}
      </p>
      <ErrorNotice>{servers.error || error}</ErrorNotice>
      {draft && (
        <form className="form-stack" onSubmit={(e) => { e.preventDefault(); save(); }}>
          <div className="form-grid">
            <Field label={tr("Name")}><input required maxLength={100} value={draft.name} onChange={(e) => setDraft({ ...draft, name: e.target.value })} placeholder="gateway" /></Field>
            <Field label="URL"><input required maxLength={500} value={draft.url} onChange={(e) => setDraft({ ...draft, url: e.target.value })} placeholder="https://mcp.example.com/mcp" /></Field>
          </div>
          <div className="form-grid">
            <Field label={tr("Credential")}>
              <select value={draft.auth_kind} onChange={(e) => setDraft({ ...draft, auth_kind: e.target.value as Draft["auth_kind"] })}>
                <option value="bearer">{tr("Bearer token")}</option><option value="header">{tr("Custom header")}</option><option value="none">{tr("None")}</option>
              </select>
            </Field>
            {draft.auth_kind === "header" && (
              <Field label={tr("Header name")}><input maxLength={100} value={draft.auth_header_name ?? ""} onChange={(e) => setDraft({ ...draft, auth_header_name: e.target.value || null })} placeholder="X-Api-Key" /></Field>
            )}
            {draft.auth_kind !== "none" && (
              <Field label={draft.auth_kind === "bearer" ? tr("Token") : tr("Value")} hint={draft.hasSecret ? tr("Stored. Leave empty to keep it.") : tr("Never shown again after saving.")}>
                <input type="password" autoComplete="off" value={draft.secret} onChange={(e) => setDraft({ ...draft, secret: e.target.value })}
                  placeholder={draft.hasSecret ? tr("••••••  stored") : ""} />
              </Field>
            )}
          </div>
          {draft.id && <label className="check"><input type="checkbox" checked={draft.enabled} onChange={(e) => setDraft({ ...draft, enabled: e.target.checked })} />{" "}{tr("Enabled")}</label>}
          <div className="detail-actions">
            <button className="btn-primary" disabled={!draft.name.trim() || !draft.url.trim()}>{draft.id ? tr("Save") : tr("Add and read its tools")}</button>
            <button type="button" className="btn-ghost" onClick={() => setDraft(null)}>{tr("Cancel")}</button>
          </div>
        </form>
      )}
      {servers.data && servers.data.length === 0 && !draft && (
        <Empty icon="plug" title={tr("No MCP servers")}>{tr("A built-in agent can still use Shorthop's own tools: the incident, history, runbooks.")}</Empty>
      )}
      <ul className="triage-legacy">
        {(servers.data ?? []).map((s) => (
          <li key={s.id}>
            <span>
              <strong>{s.name}</strong>{!s.enabled && <span className="badge neutral">{tr("disabled")}</span>}{" "}
              <code className="small">{s.url}</code>
              <span className="muted small">{" "}· {tn(s.tools.length, "{n} tool", "{n} tools")} · {s.tools_cached_at ? tr("read {when}", { when: relative(s.tools_cached_at, now) }) : tr("never read")}{s.used_by.length ? ` · ${tr("used by {list}", { list: s.used_by.join(", ") })}` : ""}</span>
              {s.last_error && <span className="error small"> · {s.last_error}</span>}
            </span>
            {manage && (
              <span className="row-actions">
                <button className="btn-ghost btn-sm" disabled={busy === s.id} onClick={() => refresh(s)}><Icon name="refresh" size={14} /> {busy === s.id ? tr("Reading…") : tr("Read tools")}</button>
                <button className="btn-ghost btn-sm" onClick={() => setDraft({ id: s.id, name: s.name, url: s.url, auth_kind: s.auth_kind, auth_header_name: s.auth_header_name, enabled: s.enabled, secret: "", hasSecret: s.has_secret })}><Icon name="edit" size={14} />{" "}{tr("Edit")}</button>
                <button className="btn-ghost btn-sm btn-danger" aria-label={tr("Remove {name}", { name: s.name })} onClick={() => remove(s)}><Icon name="trash" size={14} /></button>
              </span>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}
