import { useState } from "react";
import { paging, settingsApi, triage, type TriageAdopted, type TriageLegacy, type TriageProfile, type TriageProfileIn, type TriageProvider } from "../api";
import { McpServers, ToolPicker } from "../components/TriageTools";
import { Link, useMe, usePoll } from "../app";
import { Icon } from "../components/Icon";
import { Empty, ErrorNotice, Field } from "../components/ui";
import { T } from "../i18n/T";
import { tn, tr } from "../i18n";

/* AI triage (triage.md). A PROFILE says how an incident is triaged; a ROUTE switches it on.
   Two modes: "webhook" sends the incident to the operator's own agent, which writes back a
   suggestion; "builtin" (P4) runs the agent here, with a model provider and allowlisted tools. */

interface Draft extends Omit<TriageProfileIn, "merge_labels" | "api_key"> {
  id: string | null; labels: string;
  /** Typed only to set or replace the key; empty = keep what is stored. */
  apiKey: string; hasKey: boolean;
}
const DEFAULT_LABELS = "node, instance, service";
const BUILTIN_DEFAULTS = {
  provider: "anthropic" as TriageProvider, model: null, base_url: null, effort: "medium" as const,
  tool_allowlist: ["shorthop:get_incident", "shorthop:get_runbook", "shorthop:alert_history", "shorthop:related_alerts"],
  instructions: null, max_turns: 8, max_wall_s: 180, max_jobs_per_hour: 30, min_level: null,
};
const blank = (): Draft => ({
  id: null, name: "", mode: "webhook", channel_id: null, enabled: true,
  collection_window_s: 60, max_window_s: 180, labels: DEFAULT_LABELS, related_threshold: 0.5,
  ...BUILTIN_DEFAULTS, apiKey: "", hasKey: false,
});
const fromProfile = (p: TriageProfile): Draft => ({
  id: p.id, name: p.name, mode: p.mode, channel_id: p.channel_id, enabled: p.enabled,
  collection_window_s: p.collection_window_s, max_window_s: p.max_window_s,
  labels: p.merge_labels.join(", "), related_threshold: p.related_threshold,
  provider: p.provider ?? "anthropic", model: p.model, base_url: p.base_url, effort: p.effort ?? "medium",
  tool_allowlist: p.mode === "builtin" ? p.tool_allowlist : BUILTIN_DEFAULTS.tool_allowlist,
  instructions: p.instructions, max_turns: p.max_turns, max_wall_s: p.max_wall_s,
  max_jobs_per_hour: p.max_jobs_per_hour, min_level: p.min_level, apiKey: "", hasKey: p.has_api_key,
});
const PROVIDER_LABEL: Record<TriageProvider, string> = {
  anthropic: "Anthropic (Claude)", openai_compatible: tr("OpenAI-compatible (Azure, vLLM, Ollama, a local model)"),
};

/** "60 s", "3 min", "1 min 30 s": the window in the words a person would say it. */
function secs(n: number): string {
  if (n < 60) return `${n} s`;
  const m = Math.floor(n / 60), r = n % 60;
  return r ? tr("{m} min {r} s", { m, r }) : `${m} min`;
}

export function Triage() {
  const { can } = useMe();
  const manage = can("config:write");
  const admin = can("admin");
  const levels = usePoll(() => paging.listLevels(), []);
  const engine = usePoll(() => admin ? settingsApi.get() : Promise.resolve(null), [admin]);
  const engineOn = engine.data?.settings.find((x) => x.key === "triage_builtin_enabled")?.value !== false;
  const profiles = usePoll(() => triage.listProfiles(), []);
  const legacy = usePoll(() => triage.listLegacy(), []);
  const channels = usePoll(() => paging.listChannels(), []);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [moved, setMoved] = useState<TriageAdopted | null>(null);

  const webhooks = (channels.data ?? []).filter((c) => c.kind === "webhook");

  const save = async () => {
    if (!draft) return;
    setError(null);
    const { id, labels, apiKey, hasKey: _h, ...rest } = draft;
    const body: TriageProfileIn = { ...rest,
      merge_labels: labels.split(",").map((x) => x.trim()).filter(Boolean),
      ...(apiKey.trim() ? { api_key: apiKey.trim() } : {}) };
    try {
      if (id) await triage.updateProfile(id, body);
      else await triage.createProfile(body);
      setDraft(null);
      profiles.refresh();
    } catch (e) {
      setError((e as Error).message);
    }
  };

  const remove = async (p: TriageProfile) => {
    if (!window.confirm(tr("Delete triage profile \"{name}\"? Its channel is kept.", { name: p.name }))) return;
    setError(null);
    try {
      await triage.deleteProfile(p.id);
      profiles.refresh();
    } catch (e) {
      setError((e as Error).message);
    }
  };

  const toggleEngine = async () => {
    if (engineOn && !window.confirm(tr("Switch off built-in triage for every profile? Queued runs are skipped, with the reason, until it is on again."))) return;
    setError(null);
    try {
      await settingsApi.put({ triage_builtin_enabled: !engineOn });
      engine.refresh();
    } catch (e) {
      setError((e as Error).message);
    }
  };

  const adopt = async (l: TriageLegacy) => {
    if (!window.confirm(tr("Take {channel_name} out of step 1 of {policy_name}, and switch triage on for {routes} instead?", {
      channel_name: l.channel_name, policy_name: l.policy_name, routes: l.routes.length ? l.routes.join(", ") : tr("the routes that use it"),
    }))) return;
    setError(null);
    try {
      setMoved(await triage.adopt(l.policy_id, l.channel_id));
      legacy.refresh();
      profiles.refresh();
    } catch (e) {
      setError((e as Error).message);
    }
  };

  return (
    <div className="page">
      <div className="section-head">
        <h2>{tr("AI triage")}</h2>
        {manage && !draft && <button className="btn-primary" onClick={() => { setError(null); setDraft(blank()); }}><Icon name="plus" size={15} />{" "}{tr("New profile")}</button>}
      </div>
      {/* One span: .glance is a flex row, and a bare <strong> would become its own column. */}
      <p className="glance"><span>
        <T k="When a route with triage on opens an incident, Shorthop sends it to your agent. The agent investigates and writes back a note marked <b>suggestion · unverified</b>. Triage runs beside paging and never delays a page." c={{ b: (kids) => <strong>{kids}</strong> }} />
      </span></p>
      <ErrorNotice>{profiles.error || legacy.error || error}</ErrorNotice>

      {moved && (
        <p className="notice">
          <T k="Moved to profile <b>{name}</b>." c={{ b: (kids) => <strong>{kids}</strong> }} v={{ name: moved.profile_name }} />{" "}
          {moved.routes_switched.length ? tr("Triage is on for {list}.", { list: moved.routes_switched.join(", ") }) : tr("Triage is on for no route yet.")}
          {moved.routes_kept_other_profile.length > 0 && <>{" "}{tr("Left alone, already on another profile: {list}.", { list: moved.routes_kept_other_profile.join(", ") })}</>}
        </p>
      )}

      {admin && engine.data && (
        <p className={`notice${engineOn ? "" : " notice--warn"}`}>
          {engineOn ? tr("Built-in triage is on.") : tr("Built-in triage is switched OFF: profiles in built-in mode skip every run, with the reason.")}
          {" "}<button className="link-btn" onClick={toggleEngine}>{engineOn ? tr("Switch it off") : tr("Switch it on")}</button>
        </p>
      )}

      {(legacy.data ?? []).length > 0 && (
        <section className="card pad">
          <h3 className="sub">{tr("Still triaging through escalation")}</h3>
          <p className="muted small">
            {tr("These policies send a triage webhook from their first escalation step. That works, but the route doesn't show it, and it is not the triage queue. Moving it puts the same channel on the routes instead.")}
          </p>
          <ul className="triage-legacy">
            {legacy.data!.map((l) => (
              <li key={`${l.policy_id}-${l.channel_id}`}>
                <span>
                  <strong>{l.channel_name}</strong> <span className="muted">{tr("in step 1 of")}</span> {l.policy_name}
                  <span className="muted small">{" "}{tr("· routes: {list}", { list: l.routes.length ? l.routes.join(", ") : tr("none##route") })}</span>
                  {l.only_target && <span className="error small">{" "}{tr("· step 1 pages only this channel — add a person to it first")}</span>}
                </span>
                {manage && !l.only_target && <button className="btn-ghost btn-sm" onClick={() => adopt(l)}><Icon name="move" size={14} />{" "}{tr("Move to the routes")}</button>}
              </li>
            ))}
          </ul>
        </section>
      )}

      {draft && (
        <form className="card pad form-stack" onSubmit={(e) => { e.preventDefault(); save(); }}>
          <h3 className="sub">{draft.id ? tr("Edit {name}", { name: draft.name }) : tr("New triage profile")}</h3>
          <Field label={tr("Name")}><input required maxLength={200} value={draft.name} onChange={(e) => setDraft({ ...draft, name: e.target.value })} placeholder={tr("our agent")} /></Field>
          <div className="seg" role="radiogroup" aria-label={tr("Who runs the agent")}>
            {(["webhook", "builtin"] as const).map((m) => (
              <button key={m} type="button" role="radio" aria-checked={draft.mode === m}
                className={`seg-btn${draft.mode === m ? " active" : ""}`} onClick={() => setDraft({ ...draft, mode: m })}>
                {m === "webhook" ? tr("My own agent (webhook)") : tr("Shorthop runs it (built-in)")}
              </button>
            ))}
          </div>
          {draft.mode === "webhook" ? (
            <Field label={tr("Send to")} hint={tr("A webhook channel pointing at your agent. The AI triage agent template on Channels is a good start.")}>
              <select required value={draft.channel_id ?? ""} onChange={(e) => setDraft({ ...draft, channel_id: e.target.value || null })}>
                <option value="">{tr("Choose a webhook channel…")}</option>
                {webhooks.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select>
            </Field>
          ) : (
            <fieldset>
              <legend>{tr("The agent")}</legend>
              <div className="form-grid">
                <Field label={tr("Model provider")}>
                  <select value={draft.provider ?? "anthropic"} onChange={(e) => setDraft({ ...draft, provider: e.target.value as TriageProvider })}>
                    {(Object.keys(PROVIDER_LABEL) as TriageProvider[]).map((p) => <option key={p} value={p}>{PROVIDER_LABEL[p]}</option>)}
                  </select>
                </Field>
                <Field label={tr("Model")} hint={draft.provider === "anthropic" ? tr("Empty = claude-opus-5-5.") : tr("The model name your endpoint serves.")}>
                  <input value={draft.model ?? ""} maxLength={100} onChange={(e) => setDraft({ ...draft, model: e.target.value || null })}
                    placeholder={draft.provider === "anthropic" ? "claude-opus-5-5" : "llama3.1:70b"} />
                </Field>
                <Field label={tr("Effort")} hint={tr("How hard the model thinks. Higher is slower and costs more.")}>
                  <select value={draft.effort ?? "medium"} onChange={(e) => setDraft({ ...draft, effort: e.target.value as "low" | "medium" | "high" })}>
                    <option value="low">{tr("low")}</option><option value="medium">{tr("medium")}</option><option value="high">{tr("high")}</option>
                  </select>
                </Field>
              </div>
              <div className="form-grid">
                <Field label={tr("API key")} hint={draft.hasKey ? tr("A key is stored. Leave empty to keep it.") : tr("Never shown again after saving.")}>
                  <input type="password" autoComplete="off" value={draft.apiKey} onChange={(e) => setDraft({ ...draft, apiKey: e.target.value })}
                    placeholder={draft.hasKey ? tr("••••••  stored") : draft.provider === "anthropic" ? "sk-ant-…" : tr("if your endpoint needs one")} />
                </Field>
                <Field label={tr("Base URL")} hint={draft.provider === "anthropic" ? tr("Empty = Anthropic's API.") : tr("Ends before /chat/completions. A private host needs WEBHOOK_PRIVATE_HOSTS.")}>
                  <input value={draft.base_url ?? ""} maxLength={500} onChange={(e) => setDraft({ ...draft, base_url: e.target.value || null })}
                    placeholder={draft.provider === "anthropic" ? "" : "http://ollama.internal:11434/v1"} />
                </Field>
              </div>
              <p className="notice">
                {draft.provider === "anthropic"
                  ? tr("Alert text, labels, history and every tool result go to Anthropic. Use an OpenAI-compatible local model if that is not acceptable.")
                  : tr("Alert text, labels, history and every tool result go to this endpoint.")}
              </p>
              <Field label={tr("Tools it may call")} hint={tr("Checked by Shorthop on every call: the model cannot use a tool that is not ticked, whatever an alert's text tells it. Give it read-only tools.")}>
                <ToolPicker value={draft.tool_allowlist} onChange={(v) => setDraft({ ...draft, tool_allowlist: v })} />
              </Field>
              <Field label={tr("Instructions")} hint={tr("Your own context: where logs live, what the services are, what to check first.")}>
                <textarea rows={3} maxLength={4000} value={draft.instructions ?? ""} onChange={(e) => setDraft({ ...draft, instructions: e.target.value || null })}
                  placeholder={tr("We run on GKE. Logs are in Loki; start with the service's error rate.")} />
              </Field>
              <div className="form-grid">
                <Field label={tr("Model requests, at most")} hint={tr("Per run. Then it writes what it has.")}>
                  <input type="number" min={1} max={30} value={draft.max_turns} onChange={(e) => setDraft({ ...draft, max_turns: Number(e.target.value) })} />
                </Field>
                <Field label={tr("Seconds, at most")} hint={tr("Per run.")}>
                  <input type="number" min={10} max={900} value={draft.max_wall_s} onChange={(e) => setDraft({ ...draft, max_wall_s: Number(e.target.value) })} />
                </Field>
                <Field label={tr("Runs an hour, at most")} hint={tr("The budget. 0 = no limit.")}>
                  <input type="number" min={0} max={1000} value={draft.max_jobs_per_hour} onChange={(e) => setDraft({ ...draft, max_jobs_per_hour: Number(e.target.value) })} />
                </Field>
                <Field label={tr("Only from level")} hint={tr("Skip less urgent incidents.")}>
                  <select value={draft.min_level ?? ""} onChange={(e) => setDraft({ ...draft, min_level: e.target.value || null })}>
                    <option value="">{tr("every level")}</option>
                    {(levels.data?.levels ?? []).map((l) => <option key={l.name} value={l.name}>{tr("{name} and above", { name: l.name })}</option>)}
                  </select>
                </Field>
              </div>
            </fieldset>
          )}
          <fieldset>
            <legend>{tr("One triage per burst")}</legend>
            <p className="muted small" style={{ margin: "0 0 0.5rem" }}>
              {tr("Triage waits a moment so a storm can land. Related incidents opening meanwhile, on any team, on routes with this profile, join it: the agent gets them all at once, and the most urgent incident carries the note.")}
            </p>
            <div className="form-grid">
              <Field label={tr("Wait (seconds)")} hint={tr("Before sending. The page has already gone out.")}>
                <input type="number" min={0} max={600} value={draft.collection_window_s}
                  onChange={(e) => setDraft({ ...draft, collection_window_s: Number(e.target.value) })} />
              </Field>
              <Field label={tr("At most (seconds)")} hint={tr("Each related incident waits a little longer, never past this.")}>
                <input type="number" min={0} max={1800} value={draft.max_window_s}
                  onChange={(e) => setDraft({ ...draft, max_window_s: Number(e.target.value) })} />
              </Field>
              <Field label={tr("Fires together at least")} hint={tr("From history (Insight → related). 0 = do not use history.")}>
                <select value={String(draft.related_threshold)} onChange={(e) => setDraft({ ...draft, related_threshold: Number(e.target.value) })}>
                  {[0, 0.3, 0.5, 0.7, 0.9].map((v) => <option key={v} value={String(v)}>{v === 0 ? tr("off") : tr("{v}% of the time", { v: v * 100 })}</option>)}
                  {![0, 0.3, 0.5, 0.7, 0.9].includes(draft.related_threshold) && <option value={String(draft.related_threshold)}>{Math.round(draft.related_threshold * 100)}%</option>}
                </select>
              </Field>
            </div>
            <Field label={tr("Joined by a shared value of")} hint={tr("Label names, comma-separated. Two incidents with the same value of any of them are one burst. Empty = never by labels.")}>
              <input value={draft.labels} onChange={(e) => setDraft({ ...draft, labels: e.target.value })} placeholder={DEFAULT_LABELS} />
            </Field>
          </fieldset>
          {draft.mode === "webhook" && channels.data && webhooks.length === 0 && (
            <p className="notice"><T k="No webhook channel yet. <a>Create one</a> with the AI triage agent template first." c={{ a: (kids) => <Link to="/channels">{kids}</Link> }} /></p>
          )}
          {draft.id && <label className="check"><input type="checkbox" checked={draft.enabled} onChange={(e) => setDraft({ ...draft, enabled: e.target.checked })} />{" "}{tr("Enabled")}</label>}
          <div className="detail-actions">
            <button className="btn-primary" disabled={!draft.name.trim() || (draft.mode === "webhook" ? !draft.channel_id : !draft.provider)}>{draft.id ? tr("Save") : tr("Create")}</button>
            <button type="button" className="btn-ghost" onClick={() => setDraft(null)}>{tr("Cancel")}</button>
          </div>
        </form>
      )}

      {profiles.data && profiles.data.length === 0 && (
        <Empty icon="sparkle" title={tr("No triage profiles yet")}>
          <T k="Create one, then switch it on per route under <a>Routing</a>." c={{ a: (kids) => <Link to="/routing">{kids}</Link> }} />
        </Empty>
      )}
      <ul className="integration-list">
        {(profiles.data ?? []).map((p) => (
          <li key={p.id} className="card integration-row">
            <div className="integration-main">
              <div className="alert-title">
                <span className="alert-name">{p.name}</span>
                <span className="badge neutral">{p.mode === "builtin" ? tr("built-in") : tr("webhook")}</span>
                {!p.enabled && <span className="badge neutral">{tr("disabled")}</span>}
              </div>
              <p className="small cell-wrap" style={{ margin: "0.3rem 0 0" }}>
                {p.mode === "builtin"
                  ? <><T k="<s>runs</s> {model} <s>with</s> {tools}" c={{ s: (kids) => <span className="muted">{kids}</span> }} v={{ model: p.model ?? "?", tools: tn(p.tool_allowlist.length, "{n} tool", "{n} tools") }} /><span className="muted"> · {p.max_jobs_per_hour ? tr("at most {n} runs an hour", { n: p.max_jobs_per_hour }) : tr("no hourly limit")}{p.min_level ? ` · ${tr("{level} and above", { level: p.min_level })}` : ""}</span></>
                  : <><span className="muted">{tr("sends to")}</span> {p.channel_name ?? <span className="error">{tr("no channel")}</span>}</>}
                <span className="muted">{" "}{tr("· on")}{" "}</span>
                {p.routes.length ? p.routes.join(", ") : <><span className="muted">{tr("no route yet —")}{" "}</span><Link to="/routing">{tr("switch it on")}</Link></>}
              </p>
              <p className="small muted cell-wrap" style={{ margin: "0.2rem 0 0" }}>
                {p.collection_window_s === 0 && p.max_window_s === 0 ? tr("sends at once, one incident at a time")
                  : <>{tr("waits {collection_window_s} (at most {max_window_s}) for related incidents", { collection_window_s: secs(p.collection_window_s), max_window_s: secs(p.max_window_s) })}</>}
                {" "}{tr("· joined by {list}", { list: p.merge_labels.length ? p.merge_labels.join(", ") : tr("no labels") })}{p.related_threshold > 0 ? (" " + tr("or firing together ≥ {n}%", { n: Math.round(p.related_threshold * 100) })) : ""}
              </p>
            </div>
            {manage && (
              <div className="row-actions">
                <button className="btn-ghost btn-sm" onClick={() => { setError(null); setDraft(fromProfile(p)); }}><Icon name="edit" size={14} />{" "}{tr("Edit")}</button>
                <button className="btn-ghost btn-sm btn-danger" aria-label={tr("Delete {name}", { name: p.name })} onClick={() => remove(p)}><Icon name="trash" size={14} /></button>
              </div>
            )}
          </li>
        ))}
      </ul>

      <McpServers manage={manage} />

      <p className="notice">
        <T k="What the agent gets and how it writes back: <code>docs/connect/ai-triage.md</code>. Give it read-only tools: it suggests, people act." c={{ code: (kids) => <code>{kids}</code> }} />
      </p>
    </div>
  );
}
