import { useState } from "react";
import { api, oncallApi, paging, type Policy, type PolicyIn, type Reach, type Step, type Target } from "../api";
import { useMe, usePoll } from "../app";
import { Icon } from "../components/Icon";
import { Empty, ErrorNotice, Field } from "../components/ui";
import { tr, word } from "../i18n";

const REACH: Record<Reach, string> = { push: tr("push to their phones"), sms: tr("text message"), voice: tr("phone call") };

const blank = (): PolicyIn => ({ name: "", team_id: null, repeat: 0, is_default: false, steps: [{ delay_minutes: 0, targets: [] }] });

export function Escalation() {
  const { me, can } = useMe();
  const policies = usePoll(() => paging.listPolicies(), []);
  const users = usePoll(() => api.listUsers(), []);
  const teams = usePoll(() => api.listTeams(), []);
  const channels = usePoll(() => paging.listChannels(), []);
  const schedules = usePoll(() => oncallApi.list(), []);
  const [editing, setEditing] = useState<string | "new" | null>(null);
  const [draft, setDraft] = useState<PolicyIn>(blank());
  const [error, setError] = useState<string | null>(null);
  const manage = can("config:write");

  const label = (t: Target): string => {
    if (t.type === "user") { const u = users.data?.find((x) => x.id === t.id); return u ? (u.name || u.email) : tr("deleted user"); }
    if (t.type === "team") return tr("team {name}", { name: teams.data?.find((x) => x.id === t.id)?.name ?? tr("(deleted)") });
    if (t.type === "schedule") return tr("on call: {name}", { name: schedules.data?.find((x) => x.id === t.id)?.name ?? tr("(deleted)") });
    return tr("channel {name}", { name: channels.data?.find((x) => x.id === t.id)?.name ?? tr("(deleted)") });
  };

  const options: { value: string; label: string }[] = [
    ...(schedules.data ?? []).map((sc) => ({ value: `schedule:${sc.id}`, label: tr("On call: {name}", { name: sc.name }) })),
    ...(users.data ?? []).filter((u) => !u.disabled).map((u) => ({ value: `user:${u.id}`, label: u.name || u.email })),
    ...(teams.data ?? []).map((t) => ({ value: `team:${t.id}`, label: tr("Team: {name}", { name: t.name }) })),
    ...(channels.data ?? []).map((c) => ({ value: `channel:${c.id}`, label: tr("Channel: {name} ({kind})", { name: c.name, kind: word(c.kind) }) })),
  ];

  const setStep = (i: number, s: Step) => setDraft({ ...draft, steps: draft.steps.map((x, j) => (j === i ? s : x)) });

  const save = async () => {
    setError(null);
    try {
      if (editing === "new") await paging.createPolicy(draft);
      else if (editing) await paging.updatePolicy(editing, draft);
      setEditing(null);
      policies.refresh();
    } catch (e) {
      setError((e as Error).message);
    }
  };

  const remove = async (p: Policy) => {
    if (!window.confirm(tr("Delete \"{name}\"?", { name: p.name }))) return;
    try {
      await paging.deletePolicy(p.id);
      policies.refresh();
    } catch (e) {
      setError((e as Error).message);
    }
  };

  return (
    <div className="page">
      <div className="section-head">
        <h2>{tr("Escalation policies")}</h2>
        {manage && editing === null && <button className="btn-primary" onClick={() => { setDraft(blank()); setEditing("new"); setError(null); }}><Icon name="plus" size={15} />{" "}{tr("New policy")}</button>}
      </div>
      <p className="glance">{tr("Who is told, in what order, while an incident stays unacknowledged. Acknowledging stops it; a silence holds it.")}</p>
      <ErrorNotice>{policies.error || error}</ErrorNotice>

      {editing !== null && (
        <form className="card pad form-stack" onSubmit={(e) => { e.preventDefault(); save(); }}>
          <h3 className="sub">{editing === "new" ? tr("New policy") : tr("Edit {name}", { name: draft.name })}</h3>
          <div className="form-grid">
            <Field label={tr("Name")}><input required maxLength={200} value={draft.name} onChange={(e) => setDraft({ ...draft, name: e.target.value })} placeholder={tr("platform on-call")} /></Field>
            <Field label={tr("Team")}>
              <select value={draft.team_id ?? ""} onChange={(e) => setDraft({ ...draft, team_id: e.target.value || null, is_default: false })}>
                <option value="">{tr("None##team")}</option>
                {(teams.data ?? []).map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
              </select>
            </Field>
            <Field label={tr("If nobody acknowledges")} hint={tr("Run the whole list again this many times.")}>
              <select value={draft.repeat} onChange={(e) => setDraft({ ...draft, repeat: Number(e.target.value) })}>
                {[0, 1, 2, 3, 4, 5].map((n) => <option key={n} value={n}>{n === 0 ? tr("stop after the last step") : tr("repeat {n}×", { n })}</option>)}
              </select>
            </Field>
          </div>
          {draft.team_id && <label className="check"><input type="checkbox" checked={draft.is_default} onChange={(e) => setDraft({ ...draft, is_default: e.target.checked })} />{" "}{tr("The team's default, used when nobody chooses a policy (a Slack ping, moving an incident)")}</label>}
          <ol className="step-list">
            {draft.steps.map((s, i) => (
              <li key={i} className="step-card">
                <div className="step-head">
                  <strong>{tr("Step {i}", { i: i + 1 })}</strong>
                  {i === 0 ? <span className="muted small">{tr("immediately when the incident opens")}</span> : (
                    <label className="check">{tr("after")}
                      <input className="in-num" type="number" min={1} max={1440} value={s.delay_minutes || ""}
                        onChange={(e) => setStep(i, { ...s, delay_minutes: Number(e.target.value) })} aria-label={tr("Delay for step {i}", { i: i + 1 })} />
                      {tr("minutes unacknowledged")}
                    </label>
                  )}
                  {draft.steps.length > 1 && (
                    <button type="button" className="btn-ghost btn-sm" aria-label={tr("Remove step {i}", { i: i + 1 })}
                      onClick={() => setDraft({ ...draft, steps: draft.steps.filter((_, j) => j !== i) })}><Icon name="trash" size={14} /></button>
                  )}
                </div>
                <div className="target-chips">
                  {s.targets.map((t, k) => (
                    <span key={k} className="filter-chip">{label(t)}
                      <button type="button" aria-label={tr("Remove target")} className="chip-x"
                        onClick={() => setStep(i, { ...s, targets: s.targets.filter((_, j) => j !== k) })}><Icon name="x" size={12} /></button></span>
                  ))}
                  <select aria-label={tr("Add a target to step {i}", { i: i + 1 })} value="" onChange={(e) => {
                    const [type, id] = e.target.value.split(":") as [Target["type"], string];
                    if (id && !s.targets.some((t) => t.type === type && t.id === id)) setStep(i, { ...s, targets: [...s.targets, { type, id }] });
                  }}>
                    <option value="">{tr("+ add who to notify…")}</option>
                    {options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
                  </select>
                </div>
                {s.targets.some((t) => t.type !== "channel") && (
                  <label className="check step-reach">{tr("Reach them by")}
                    <select value={s.reach ?? ""} onChange={(e) => setStep(i, { ...s, reach: (e.target.value || undefined) as Reach | undefined })}>
                      <option value="">{tr("their own contact rules")}</option>
                      {(Object.keys(REACH) as Reach[]).map((r) => <option key={r} value={r}>{REACH[r]}</option>)}
                    </select>
                  </label>
                )}
                {((s.reach === "sms" && !me?.sms_available) || (s.reach === "voice" && !me?.voice_available)) &&
                  <p className="notice notice--warn">{tr(s.reach === "sms" ? "Nothing here can text people yet, so their own rules are used. An admin adds a provider in Channels → Texts and calls." : "Nothing here can call people yet, so their own rules are used. An admin adds a provider in Channels → Texts and calls.")}</p>}
              </li>
            ))}
          </ol>
          <div><button type="button" className="btn-ghost btn-sm" onClick={() => setDraft({ ...draft, steps: [...draft.steps, { delay_minutes: 10, targets: [] }] })}><Icon name="plus" size={14} />{" "}{tr("Add a step")}</button></div>
          <p className="muted small">{tr("To call somebody who has not reacted: a first step by push, then the same people by phone call some minutes later. Anyone who cannot be reached the chosen way is paged by their own rules.")}</p>
          <div className="detail-actions">
            <button className="btn-primary">{tr("Save policy")}</button>
            <button type="button" className="btn-ghost" onClick={() => setEditing(null)}>{tr("Cancel")}</button>
          </div>
        </form>
      )}

      {policies.data && policies.data.length === 0 && <Empty icon="users" title={tr("No escalation policies yet")}>{tr("Create one, then point a route at it.")}</Empty>}
      <div className="team-grid">
        {(policies.data ?? []).map((p) => (
          <section key={p.id} className="card pad">
            <div className="section-head"><h3 className="sub">{p.name}</h3>
              {manage && <div className="row-actions">
                <button className="btn-ghost btn-sm" onClick={() => { const { id: _i, created_at: _c, reach_gaps: _g, ...rest } = p; setDraft(rest); setEditing(p.id); setError(null); }}><Icon name="edit" size={14} />{" "}{tr("Edit")}</button>
                <button className="btn-ghost btn-sm btn-danger" aria-label={tr("Delete {name}", { name: p.name })} onClick={() => remove(p)}><Icon name="trash" size={14} /></button>
              </div>}
            </div>
            {p.team_id && p.is_default && <p><span className="badge info">{tr("Default for {name}", { name: teams.data?.find((t) => t.id === p.team_id)?.name ?? tr("its team") })}</span></p>}
            <ol className="step-summary">
              {p.steps.map((s, i) => (
                <li key={i}><span className="muted small">{i === 0 ? tr("at once") : tr("+{delay_minutes} min", { delay_minutes: s.delay_minutes })}</span> {s.targets.map(label).join(", ")}
                  {s.reach && <span className="badge neutral step-by">{tr("by {method}", { method: REACH[s.reach] })}</span>}
                  {p.reach_gaps.filter((g) => g.step === i).map((g) => <div key={g.step} className="small warn-ink">{tr("Not by {method}, so by their own rules: {list}", { method: REACH[s.reach!], list: g.who.join(", ") })}</div>)}</li>
              ))}
            </ol>
            {p.repeat > 0 && <p className="muted small">{tr("then repeats {repeat}×", { repeat: p.repeat })}</p>}
          </section>
        ))}
      </div>
    </div>
  );
}
