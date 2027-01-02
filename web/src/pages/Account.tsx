import { useMemo, useState } from "react";
import { api, type ContactRule } from "../api";
import { useMe, useNavigate } from "../app";
import { Icon } from "../components/Icon";
import { ErrorNotice, Field } from "../components/ui";
import { THEME_CHOICES, useTheme } from "../theme";
import { CalendarPanel } from "./Calendar";
import { Phones } from "./Phones";
import { T } from "../i18n/T";
import { LANGUAGES, tr, word } from "../i18n";
import { deviceLanguage } from "../i18n/load";

const TABS = [
  { key: "profile", label: tr("Profile") },
  { key: "paging", label: tr("How I'm paged") },
  { key: "phones", label: tr("Phones") },
  { key: "calendar", label: tr("Calendar") },
  { key: "appearance", label: tr("Appearance") },
] as const;
type Tab = (typeof TABS)[number]["key"];

export function Account({ search }: { search: URLSearchParams }) {
  const navigate = useNavigate();
  const asked = search.get("tab");
  const tab: Tab = (TABS.find((t) => t.key === asked)?.key ?? "profile") as Tab;
  return (
    <div className="page">
      <div className="section-head"><h2>{tr("My account")}</h2></div>
      <div className="seg seg--tabs" role="tablist" aria-label={tr("Account sections")}>
        {TABS.map((t) => (
          <button key={t.key} role="tab" aria-selected={tab === t.key} className={`seg-btn${tab === t.key ? " active" : ""}`}
            onClick={() => navigate(t.key === "profile" ? "/account" : `/account?tab=${t.key}`)}>{t.label}</button>
        ))}
      </div>
      {tab === "profile" && <Profile />}
      {tab === "paging" && <Paging />}
      {tab === "phones" && <Phones />}
      {tab === "calendar" && <CalendarPanel preselect={search.get("schedule")} />}
      {tab === "appearance" && <Appearance />}
    </div>
  );
}

function zones(): string[] {
  try {
    return (Intl as unknown as { supportedValuesOf: (k: string) => string[] }).supportedValuesOf("timeZone");
  } catch {
    return [];
  }
}

function Profile() {
  const { me, reload } = useMe();
  const [name, setName] = useState(me.name);
  const [tz, setTz] = useState(me.timezone ?? "");
  const [lang, setLang] = useState(me.language ?? "");
  const [phone, setPhone] = useState(me.phone ?? "");
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const all = useMemo(zones, []);
  const browserTz = Intl.DateTimeFormat().resolvedOptions().timeZone;

  const save = async () => {
    setError(null); setMsg(null);
    try {
      await api.updateMe({ name: name.trim(), timezone: tz || null, language: lang || null, phone: phone.trim() || null });
      reload();
      setMsg(tr("Saved."));
    } catch (e) {
      setError((e as Error).message);
    }
  };

  return (
    <form className="card pad form-stack narrow" onSubmit={(e) => { e.preventDefault(); save(); }}>
      <Field label={tr("Email")} hint={tr("How you sign in. An admin changes it.")}><input value={me.email} disabled /></Field>
      <Field label={tr("Role")} hint={tr("Set by an admin on People.")}><input value={word(me.role)} disabled /></Field>
      <Field label={tr("Name")}><input maxLength={200} value={name} onChange={(e) => setName(e.target.value)} placeholder="Ada Lovelace" /></Field>
      <Field label={tr("Time zone")} hint={tr("Used where Shorthop states times for you (handovers, your shifts). Empty = this device's ({zone}).", { zone: browserTz })}>
        {all.length ? (
          <select value={tz} onChange={(e) => setTz(e.target.value)}>
            <option value="">{tr("This device's ({zone})", { zone: browserTz })}</option>
            {all.map((z) => <option key={z} value={z}>{z}</option>)}
          </select>
        ) : <input value={tz} onChange={(e) => setTz(e.target.value)} placeholder="Europe/Stockholm" />}
      </Field>
      <Field label={tr("Language")} hint={tr("Of Shorthop on the web and in the phone app, and of the notifications, texts, calls and email you get. Until you choose, those are in the language an admin set.")}>
        <select value={lang} onChange={(e) => setLang(e.target.value)}>
          <option value="">{tr("This device's ({name})", { name: LANGUAGES.find((l) => l.code === deviceLanguage())?.name })}</option>
          {LANGUAGES.map((l) => <option key={l.code} value={l.code} lang={l.code}>{l.name}</option>)}
        </select>
      </Field>
      <Field label={tr("Phone")} hint={me.sms_available || me.voice_available ? tr("With the country code. Shorthop texts you here when a page cannot reach your phone, and as your own rules say.") : tr("With the country code. Used for texts and calls once an admin sets them up.")}>
        <input type="tel" value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="+46 70 123 45 67" />
      </Field>
      <ErrorNotice>{error}</ErrorNotice>
      {msg && <p className="small ok-ink">{msg}</p>}
      <div><button className="btn-primary">{tr("Save")}</button></div>
    </form>
  );
}

const DELAYS = [0, 1, 2, 5, 10, 15, 30, 60];

function Paging() {
  const { me, reload } = useMe();
  const [rules, setRules] = useState<ContactRule[]>(me.contact_rules.map((r) => ({ ...r })));
  const [error, setError] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const set = (i: number, patch: Partial<ContactRule>) => setRules(rules.map((r, j) => (j === i ? { ...r, ...patch } : r)));

  const save = async (value: ContactRule[] | null) => {
    setError(null); setMsg(null);
    try {
      const m = await api.setContactRules(value);
      setRules(m.contact_rules.map((r) => ({ ...r })));
      reload();
      setMsg(value === null ? tr("Back to the default.") : tr("Saved."));
    } catch (e) {
      setError((e as Error).message);
    }
  };

  const gap = !rules.some((r) => r.delay_minutes === 0 && !r.severities?.length);
  return (
    <div className="form-stack">
      <p className="glance">{tr("When an escalation step reaches you, Shorthop pages you like this. A delayed page is dropped if somebody acknowledges first — \"email me only if I haven't reacted in 5 minutes\".")}</p>
      <div className="card pad form-stack">
        {me.contact_rules_default && <p className="notice">{tr("You are on the default: push to every paired phone and an email, at once.")}</p>}
        <ol className="contact-rules">
          {rules.map((r, i) => (
            <li key={i} className="contact-rule">
              <select aria-label={tr("How")} value={r.method} onChange={(e) => set(i, { method: e.target.value as ContactRule["method"] })}>
                <option value="push">{tr("Push to my phones")}</option>
                <option value="email">{tr("Email")}</option>
                <option value="slack">{tr("Slack DM")}</option>
                {(me.sms_available || r.method === "sms") && <option value="sms">{tr("Text message")}</option>}
                {(me.voice_available || r.method === "voice") && <option value="voice">{tr("Phone call")}</option>}
              </select>
              <select aria-label={tr("When")} value={r.delay_minutes} onChange={(e) => set(i, { delay_minutes: Number(e.target.value) })}>
                {[...new Set([...DELAYS, r.delay_minutes])].sort((a, b) => a - b).map((d) =>
                  <option key={d} value={d}>{d === 0 ? tr("at once") : tr("after {d} min if not acknowledged", { d })}</option>)}
              </select>
              <input aria-label={tr("Only for severities")} value={(r.severities ?? []).join(", ")}
                onChange={(e) => set(i, { severities: e.target.value.split(",").map((x) => x.trim()).filter(Boolean) || null })}
                placeholder={tr("any severity")} />
              <button type="button" className="btn-ghost btn-sm btn-danger" aria-label={tr("Remove rule")}
                disabled={rules.length === 1} onClick={() => setRules(rules.filter((_, j) => j !== i))}><Icon name="trash" size={14} /></button>
            </li>
          ))}
        </ol>
        <div><button type="button" className="btn-ghost btn-sm" onClick={() => setRules([...rules, { method: "email", delay_minutes: 5, severities: null }])}>
          <Icon name="plus" size={14} />{" "}{tr("Add a rule")}</button></div>
        {gap && <p className="notice notice--warn">{tr("No rule pages you at once for every severity — some pages reach you only after a delay, or not at all.")}</p>}
        {me.contact_rules.some((r) => r.method === "push") && <PhonesHint />}
        {rules.some((r) => r.method === "slack") && <p className="muted small">{tr("A Slack DM goes to the Slack account with your email ({email}) in the workspace the Shorthop Slack app is installed in — the message has the same buttons as in a channel. Needs an admin to set up Slack (Settings → Slack).", { email: me.email })}</p>}
        {rules.some((r) => (r.method === "sms" && !me.sms_available) || (r.method === "voice" && !me.voice_available)) &&
          <p className="notice notice--warn">{tr("Texts or calls are not set up here, so those rules reach nobody. An admin does it in Channels → Texts and calls.")}</p>}
        {rules.some((r) => r.method === "sms" || r.method === "voice") && !me.phone &&
          <p className="notice notice--warn">{tr("Add your phone number, with its country code, on Profile first.")}</p>}
        <ErrorNotice>{error}</ErrorNotice>
        {msg && <p className="small ok-ink">{msg}</p>}
        <div className="detail-actions">
          <button className="btn-primary" onClick={() => save(rules.map((r) => ({ ...r, severities: r.severities?.length ? r.severities : null })))}>{tr("Save")}</button>
          {!me.contact_rules_default && <button type="button" className="btn-ghost" onClick={() => save(null)}>{tr("Use the default")}</button>}
        </div>
      </div>
    </div>
  );
}

function PhonesHint() {
  const navigate = useNavigate();
  return <p className="muted small"><T k="Push goes to every phone paired on <a>Phones</a> — with none paired, push rules reach nobody." c={{ a: (kids) => <button type="button" className="link-btn" onClick={() => navigate("/account?tab=phones")}>{kids}</button> }} /></p>;
}

function Appearance() {
  const { choice, setChoice } = useTheme();
  return (
    <div className="card pad form-stack narrow">
      <p className="muted small">{tr("Kept on this device, so a phone at night and a laptop in daylight can differ.")}</p>
      <div className="seg" role="radiogroup" aria-label={tr("Theme")}>
        {THEME_CHOICES.map((c) => (
          <button key={c} type="button" role="radio" aria-checked={choice === c} className={`seg-btn${choice === c ? " active" : ""}`} onClick={() => setChoice(c)}>
            {c === "system" ? tr("Follow the system") : c === "light" ? tr("Light") : tr("Dark")}
          </button>
        ))}
      </div>
    </div>
  );
}
