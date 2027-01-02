import { useState } from "react";
import { phoneApi, type PhoneField, type PhoneKind, type PhoneProvider, type PhoneProviders as List } from "../api";
import { useMe, usePoll } from "../app";
import { Icon } from "../components/Icon";
import { ErrorNotice, Field } from "../components/ui";
import { T } from "../i18n/T";
import { tr } from "../i18n";

const LONG = new Set(["rsa_key", "template", "headers"]);

/** One setting of a provider. The kinds and their fields come from the server (telephony.KINDS). */
function Setting({ f, value, stored, onChange }: { f: PhoneField; value: string; stored: boolean; onChange: (v: string) => void }) {
  const hint = [f.hint, stored ? tr("Stored, and never shown. Leave empty to keep it.") : ""].filter(Boolean).join(" ");
  const common = { value, required: f.required && !stored, autoComplete: "off", placeholder: stored ? "••••••" : f.placeholder };
  return (
    <Field label={f.label} hint={hint || undefined}>
      {f.options.length ? (
        <select value={value} onChange={(e) => onChange(e.target.value)}>
          {f.options.map((o) => <option key={o}>{o}</option>)}
        </select>
      ) : LONG.has(f.check) ? (
        <textarea className="mono" rows={f.check === "rsa_key" ? 4 : 2} spellCheck={false} {...common} onChange={(e) => onChange(e.target.value)} />
      ) : (
        <input type={f.secret ? "password" : "text"} {...common} autoComplete={f.secret ? "new-password" : "off"} onChange={(e) => onChange(e.target.value)} />
      )}
    </Field>
  );
}

function ProviderForm({ kinds, row, onDone, onCancel }: { kinds: PhoneKind[]; row: PhoneProvider | null; onDone: () => void; onCancel: () => void }) {
  const [kindKey, setKindKey] = useState(row?.kind ?? "");
  const [name, setName] = useState(row?.name ?? "");
  const [enabled, setEnabled] = useState(row?.enabled ?? true);
  const [content, setContent] = useState(row?.config.send_content !== false);
  const [values, setValues] = useState<Record<string, string>>(
    Object.fromEntries(Object.entries(row?.config ?? {}).filter(([, v]) => typeof v === "string")) as Record<string, string>);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const kind = kinds.find((k) => k.key === kindKey);
  const valueOf = (f: PhoneField) => values[f.name] ?? f.options[0] ?? "";

  const save = async () => {
    if (!kind) return;
    setError(null); setBusy(true);
    const sent: Record<string, string | boolean> = { send_content: content };
    for (const f of kind.fields) {
      const v = valueOf(f);
      if (f.secret && !v) continue;   // left out = keep what is stored
      sent[f.name] = v;
    }
    const body = { name: name.trim(), kind: kind.key, enabled, values: sent };
    try {
      if (row) await phoneApi.update(row.id, body); else await phoneApi.create(body);
      onDone();
    } catch (e) {
      setError((e as Error).message);
      setBusy(false);
    }
  };

  return (
    <form className="card pad form-stack narrow" onSubmit={(e) => { e.preventDefault(); save(); }}>
      <h3 className="sub">{row ? tr("Edit {name}", { name: row.name }) : tr("New provider")}</h3>
      {!row && (
        <Field label={tr("Provider")}>
          <select required value={kindKey} onChange={(e) => {
            const next = kinds.find((k) => k.key === e.target.value);
            if (!name || kinds.some((k) => k.label === name)) setName(next?.label ?? "");
            setKindKey(e.target.value); setValues({});
          }}>
            <option value="">{tr("Choose…")}</option>
            {kinds.map((k) => <option key={k.key} value={k.key}>{k.label}</option>)}
          </select>
        </Field>
      )}
      {kind && (
        <>
          <p className="muted small">{kind.about}</p>
          <Field label={tr("Name")} hint={tr("What it is called here and in the Delivery log.")}><input required maxLength={100} value={name} onChange={(e) => setName(e.target.value)} /></Field>
          {kind.fields.map((f) => <Setting key={f.name} f={f} value={valueOf(f)} stored={!!row?.secrets_set.includes(f.name)}
            onChange={(v) => setValues((x) => ({ ...x, [f.name]: v }))} />)}
          <label className="check"><input type="checkbox" checked={content} onChange={(e) => setContent(e.target.checked)} />{" "}{tr("Say what fired")}</label>
          <span className="field-hint">{tr("Off: only that an incident needs attention, and the link.")}</span>
          <label className="check"><input type="checkbox" checked={enabled} onChange={(e) => setEnabled(e.target.checked)} />{" "}{tr("Enabled")}</label>
        </>
      )}
      <ErrorNotice>{error}</ErrorNotice>
      <div className="detail-actions">
        <button className="btn-primary" disabled={!kind || busy}>{row ? tr("Save") : tr("Add provider")}</button>
        <button type="button" className="btn-ghost" onClick={onCancel}>{tr("Cancel")}</button>
      </div>
    </form>
  );
}

/** Texts and calls: the install's own accounts, in the order they are tried. Admins only. */
export function PhoneProviders() {
  const { me, reload } = useMe();
  const { data, error, refresh } = usePoll<List>(() => phoneApi.list(), [], 60000);
  const [editing, setEditing] = useState<PhoneProvider | "new" | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [results, setResults] = useState<Record<string, string>>({});
  const rows = data?.providers ?? [];
  const inUse = rows.filter((r) => r.enabled);
  // Whether anybody can be texted or called is part of `me`, which other pages read.
  const changed = () => { refresh(); reload(); };
  const label = (key: string) => data?.kinds.find((k) => k.key === key)?.label ?? key;

  const act = async (fn: () => Promise<unknown>) => {
    setActionError(null);
    try { await fn(); changed(); } catch (e) { setActionError((e as Error).message); }
  };
  const move = (i: number, by: number) => {
    const ids = rows.map((r) => r.id);
    [ids[i], ids[i + by]] = [ids[i + by], ids[i]];
    act(() => phoneApi.order(ids));
  };
  const test = async (p: PhoneProvider, kind: "sms" | "voice") => {
    const say = (text: string) => setResults((x) => ({ ...x, [p.id]: text }));
    say(kind === "sms" ? tr("sending…") : tr("calling…"));
    try {
      const r = await phoneApi.test(p.id, kind);
      say(r.ok ? `✓ ${kind === "sms" ? tr("sent to") : tr("calling##number")} ${me?.phone}` : `✗ ${r.error}`);
    } catch (e) {
      say(`✗ ${(e as Error).message}`);
    }
  };

  return (
    <section className="phone-providers">
      <div className="section-head">
        <h3>{tr("Texts and calls")}</h3>
        {data && editing === null && <button className="btn-ghost" onClick={() => { setEditing("new"); setActionError(null); }}><Icon name="plus" size={15} />{" "}{tr("Add provider")}</button>}
      </div>
      <p className="glance">{tr("Your own accounts at the services that text and call people; each bills you for what it sends. The first one is used, and the next takes over when it fails. Who is texted or called is decided by the escalation policy, or by people's own contact rules.")}</p>
      <ErrorNotice>{error || actionError}</ErrorNotice>
      {data && editing !== null && (
        <ProviderForm key={editing === "new" ? "new" : editing.id} kinds={data.kinds} row={editing === "new" ? null : editing}
          onDone={() => { setEditing(null); changed(); }} onCancel={() => setEditing(null)} />
      )}
      {data?.environment && <p className="notice"><T k="In use now: {name}, set up by the deployment (<code>PHONE_*</code>). Adding a provider here replaces it." c={{ code: (kids) => <code>{kids}</code> }} v={{ name: data.environment.name }} /></p>}
      {data && !rows.length && !data.environment && editing === null && <p className="muted small">{tr("None yet, so nobody can be texted or called.")}</p>}
      {rows.length > 0 && !me?.phone && <p className="notice">{tr("To try one on yourself, add your number first: My account → Profile.")}</p>}
      <ol className="integration-list phone-list">
        {rows.map((p, i) => (
          <li key={p.id} className="card integration-row">
            <div className="integration-main">
              <div className="alert-title">
                <span className="alert-name">{p.name}</span>
                {p.name !== label(p.kind) && <span className="badge neutral">{label(p.kind)}</span>}
                {!p.enabled ? <span className="badge neutral">{tr("disabled")}</span> : <span className="badge info">{inUse[0] === p ? tr("used first") : tr("backup {p}", { p: inUse.indexOf(p) })}</span>}
              </div>
              <p className="small cell-wrap muted" style={{ margin: "0.3rem 0 0" }}>
                {[p.config.sms_from && tr("texts from {sms_from}", { sms_from: String(p.config.sms_from) }), p.config.voice_from && tr("calls from {voice_from}", { voice_from: String(p.config.voice_from) })].filter(Boolean).join(" · ")}
                {p.enabled && !p.can_text && (" " + tr("· cannot text"))}{p.enabled && !p.can_call && (" " + tr("· cannot call"))}
              </p>
              {results[p.id] && <p className={`small ${results[p.id].startsWith("✓") ? "ok-ink" : results[p.id].startsWith("✗") ? "error" : "muted"}`}>{results[p.id]}</p>}
            </div>
            <div className="row-actions">
              {rows.length > 1 && <>
                <button className="btn-ghost btn-sm" aria-label={tr("Move {name} up", { name: p.name })} disabled={i === 0} onClick={() => move(i, -1)}><Icon name="arrowUp" size={14} /></button>
                <button className="btn-ghost btn-sm" aria-label={tr("Move {name} down", { name: p.name })} disabled={i === rows.length - 1} onClick={() => move(i, 1)}><Icon name="arrowDown" size={14} /></button>
              </>}
              <button className="btn-ghost btn-sm" disabled={!me?.phone || (p.enabled && !p.can_text)} onClick={() => test(p, "sms")}>{tr("Text me")}</button>
              <button className="btn-ghost btn-sm" disabled={!me?.phone || (p.enabled && !p.can_call)} onClick={() => test(p, "voice")}>{tr("Call me")}</button>
              <button className="btn-ghost btn-sm" onClick={() => { setEditing(p); setActionError(null); }}>{tr("Edit")}</button>
              <button className="btn-ghost btn-sm btn-danger" aria-label={tr("Delete {name}", { name: p.name })}
                onClick={() => { if (window.confirm(tr("Delete {name}? Its keys are deleted too.", { name: p.name }))) act(() => phoneApi.remove(p.id)); }}><Icon name="trash" size={14} /></button>
            </div>
          </li>
        ))}
      </ol>
    </section>
  );
}
