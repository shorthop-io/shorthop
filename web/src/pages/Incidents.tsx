import { useState } from "react";
import { api, oncallApi, paging, RESOLUTION_CATEGORIES, type Incident, type IncidentDetail as Detail, type Level, type Notification, triage, type TriageJob } from "../api";
import { Link, useMe, useNavigate, useNow, usePoll } from "../app";
import { Icon } from "../components/Icon";
import { SuggestionCheck } from "../components/Runbook";
import { SilenceActions, SilencedBadge, SilencedNotice } from "../components/Silence";
import { Empty, ErrorNotice, Labels, SeverityBadge, StatusBadge } from "../components/ui";
import { duration, parseTs, relative, wall } from "../time";

const STATUSES = [
  { value: "open", label: "Open" },
  { value: "triggered", label: "Triggered" },
  { value: "acknowledged", label: "Acknowledged" },
  { value: "resolved", label: "Resolved" },
];

export function IncidentStatus({ status }: { status: Incident["status"] }) {
  const tone = status === "triggered" ? "danger" : status === "acknowledged" ? "info" : "ok";
  return <span className={`badge ${tone}`}>{status}</span>;
}

/** When the next escalation step is due — the one fact that says "someone else is about to
 *  be woken up" and is otherwise invisible. */
function nextStep(i: Incident, now: number): string | null {
  if (i.status !== "triggered" || !i.next_step_at) return null;
  // Overdue means the dispatch loop is about to run it (or is behind) — never "41 min ago".
  if (parseTs(i.next_step_at).getTime() <= now) return "escalating now";
  return `next escalation ${relative(i.next_step_at, now)}`;
}

export function Incidents({ search }: { search: URLSearchParams }) {
  const navigate = useNavigate();
  const { me, can } = useMe();
  const now = useNow();
  const status = search.get("status") || "open";
  // Default to the caller's own teams: an incident handed to another team leaves this list.
  // Someone in no team sees everything, since "mine" would only show unowned incidents.
  const hasTeams = me.teams.length > 0;
  const team = hasTeams ? (search.get("team") === "all" ? "all" : "mine") : "all";
  const { data, error, refresh } = usePoll(() => paging.listIncidents(status, team), [status, team], 15000);
  const go = (st: string, tm: string) => {
    const sp = new URLSearchParams();
    if (st !== "open") sp.set("status", st);
    if (tm === "all" && hasTeams) sp.set("team", "all");
    const qs = sp.toString();
    navigate(qs ? `/incidents?${qs}` : "/incidents");
  };
  const [actionError, setActionError] = useState<string | null>(null);
  const oncall = usePoll(() => oncallApi.now(), [], 60000);

  const ack = async (i: Incident) => {
    setActionError(null);
    try {
      await paging.ackIncident(i.id);
      refresh();
    } catch (e) {
      setActionError((e as Error).message);
    }
  };

  const rows = data ?? [];
  return (
    <div className="page">
      <div className="section-head">
        <h2>Incidents</h2>
        <div className="row-actions">
          {hasTeams && (
            <div className="seg">
              <button className={`seg-btn${team === "mine" ? " active" : ""}`} onClick={() => go(status, "mine")}
                title={`Incidents owned by ${me.teams.map((t) => t.name).join(", ")}, plus any no team owns`}>My teams</button>
              <button className={`seg-btn${team === "all" ? " active" : ""}`} onClick={() => go(status, "all")}>All teams</button>
            </div>
          )}
          <div className="seg">
            {STATUSES.map((s) => (
              <button key={s.value} className={`seg-btn${status === s.value ? " active" : ""}`}
                onClick={() => go(s.value, team)}>{s.label}</button>
            ))}
          </div>
        </div>
      </div>
      {oncall.data && oncall.data.length > 0 && (
        <div className="oncall-strip">
          <Icon name="calendar" size={15} />
          {oncall.data.map((o) => (
            <Link key={o.schedule_id} to={`/schedules/${o.schedule_id}`} className="oncall-chip">
              <span className="muted">{o.schedule}</span> {o.user ? (o.user.name || o.user.email) : <strong className="error">nobody</strong>}
            </Link>
          ))}
        </div>
      )}
      <p className="glance">An incident is what pages people: alerts that matched the same route with the same group labels. Ten crash-looping pods are one incident.</p>
      <ErrorNotice>{error}</ErrorNotice>
      <ErrorNotice>{actionError}</ErrorNotice>
      {data && rows.length === 0 && (
        <Empty icon="check" title={status === "resolved" ? "No resolved incidents" : team === "mine" ? "Nothing is paging your teams" : "Nothing is paging"}>
          {status === "open" && (team === "mine"
            ? "Other teams' incidents are under All teams."
            : "An incident opens when an alert matches a route. Alerts that match no route are recorded but page nobody.")}
        </Empty>
      )}
      <ul className="alert-list">
        {rows.map((i) => {
          const next = nextStep(i, now);
          return (
            <li key={i.id} className={`alert-row card sev-${i.status === "resolved" ? "ok" : i.severity.toLowerCase()}`}>
              <Link to={`/incidents/${i.id}`} className="alert-main">
                <div className="alert-title">
                  <span className="inc-number">#{i.number}</span>
                  <span className="alert-name">{i.title}</span>
                  {i.severity && <SeverityBadge severity={i.severity} />}
                  <IncidentStatus status={i.status} />
                  <SilencedBadge silence={i.silence} now={now} />
                </div>
                <div className="alert-meta">
                  <span className="meta-item">{i.team_name ?? <span className="muted">no team</span>}</span>
                  <span className="meta-item">{i.open_alerts} open of {i.alert_count} alert{i.alert_count === 1 ? "" : "s"}</span>
                  {i.acked_by && <span className="meta-item"><span className="muted">acknowledged by</span> {i.acked_by}</span>}
                  {i.silence && <span className="meta-item"><span className="muted">silenced by</span> {i.silence.by} <span className="muted">until</span> {wall(i.silence.until)}</span>}
                  {next && !i.silence && <span className="meta-item next-step">{next}</span>}
                </div>
              </Link>
              <div className="alert-side">
                <div className="alert-when">
                  {i.status === "resolved" ? <>resolved {relative(i.resolved_at, now)}</> : <>opened {relative(i.opened_at, now)}</>}
                  <span className="muted small">{i.status === "resolved" ? `lasted ${duration(i.opened_at, i.resolved_at, now)}` : `for ${duration(i.opened_at, null, now)}`}</span>
                </div>
                {i.status === "triggered" && can("alerts:write") && (
                  <button className="btn-ghost btn-sm" onClick={() => ack(i)}><Icon name="check" size={14} /> Acknowledge</button>
                )}
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

const DELIVERY_TONE: Record<Notification["status"], string> = {
  sent: "ok", pending: "warn", failed: "danger", suppressed: "neutral",
};

export function DeliveryTable({ rows, now, showIncident = false }: { rows: Notification[]; now: number; showIncident?: boolean }) {
  if (!rows.length) return <p className="muted small">Nothing sent yet.</p>;
  return (
    <div className="table-wrap">
      <table>
        <thead><tr><th>When</th>{showIncident && <th>Incident</th>}<th>Event</th><th>To</th><th>Status</th></tr></thead>
        <tbody>
          {rows.map((n) => (
            <tr key={n.id}>
              <td title={wall(n.created_at)}>{relative(n.created_at, now)}</td>
              {showIncident && <td><Link to={`/incidents/${n.incident_id}`}>open</Link></td>}
              <td>{n.event}{n.step !== null && <span className="muted small"> · step {n.step + 1}</span>}</td>
              <td className="cell-wrap"><div>{n.target}</div><div className="muted small">{n.kind} · {n.destination}</div></td>
              <td>
                <span className={`badge ${DELIVERY_TONE[n.status]}`}>{n.status}</span>
                {n.attempts > 1 && <span className="muted small"> · {n.attempts} attempts</span>}
                {n.error && <div className="small delivery-error">{n.error}</div>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function IncidentDetail({ id }: { id: string }) {
  const { can } = useMe();
  const now = useNow();
  const { data, error, setData, refresh } = usePoll(() => paging.getIncident(id), [id], 15000);
  const [category, setCategory] = useState("");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  const act = async (fn: () => Promise<Detail>) => {
    setBusy(true);
    setActionError(null);
    try {
      setData(await fn());
    } catch (e) {
      setActionError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const back = <Link to="/incidents" className="back-link"><Icon name="chevronLeft" size={15} /> Incidents</Link>;
  if (error && !data) return <div className="page">{back}<ErrorNotice>{error}</ErrorNotice></div>;
  if (!data) return <div className="page">{back}<p className="muted">Loading…</p></div>;
  const i = data;
  const open = i.alerts.filter((a) => !a.resolved_at);
  const next = nextStep(i, now);

  return (
    <div className="page detail-page">
      {back}
      <div className="detail-head">
        <div>
          <h2><span className="inc-number">#{i.number}</span> {i.title}</h2>
          <div className="detail-badges">
            {i.level && <span className={`badge ${i.level_manual ? "neutral" : "info"}`} title={i.level_manual ? `set by ${i.level_set_by}` : "from the alerts"}>{i.level}</span>}
            {i.severity && <SeverityBadge severity={i.severity} />}
            <IncidentStatus status={i.status} />
            <SilencedBadge silence={i.silence} now={now} />
            <span className="muted small">opened {wall(i.opened_at)} · {i.status === "resolved" ? `lasted ${duration(i.opened_at, i.resolved_at, now)}` : `open for ${duration(i.opened_at, null, now)}`}</span>
          </div>
        </div>
      </div>
      <ErrorNotice>{actionError}</ErrorNotice>
      <div className="detail-grid">
        <div className="detail-col">
          {can("alerts:write") && i.status !== "resolved" && (
            <section className="card pad">
              <h3 className="sub">Respond</h3>
              {i.silence && <SilencedNotice silence={i.silence} now={now} resolved={false} canEnd busy={busy}
                onEnd={() => act(() => paging.unsilenceIncident(i.id))} />}
              <div className="detail-actions">
                {i.status === "triggered" && (
                  <button className="btn-primary" disabled={busy} onClick={() => act(() => paging.ackIncident(i.id))}>
                    <Icon name="check" size={15} /> Acknowledge
                  </button>
                )}
                {i.status === "acknowledged" && <span className="muted small">Acknowledged by {i.acked_by} {relative(i.acked_at, now)} — escalation stopped.</span>}
                {next && !i.silence && <span className="notice notice--warn">{next}</span>}
                {i.status === "triggered" && i.next_step_at && parseTs(i.next_step_at).getTime() > now && (
                  <button className="btn-ghost btn-sm" disabled={busy} onClick={() => act(() => paging.escalateIncident(i.id))}
                    title={`Run step ${i.next_step + 1} now instead of waiting`}>
                    <Icon name="arrowUp" size={14} /> Escalate now
                  </button>
                )}
              </div>
              <SilenceActions busy={busy} label={i.silence ? "Silence longer" : "Silence"}
                onSilence={(minutes, comment) => act(() => paging.silenceIncident(i.id, minutes, comment))}
                hint={i.silence ? undefined : "Silences the alerts this incident groups on. Nothing about it is sent while it lasts; escalation holds and resumes where it was. It shows on the Silences page."} />
              <LevelPicker incident={i} busy={busy} onPick={(level) => act(() => paging.setIncidentLevel(i.id, level))} />
              <div className="more-actions">
                <Reassign incident={i} busy={busy} onSubmit={(body) => act(() => paging.reassignIncident(i.id, body))} />
                <AddResponder busy={busy} onSubmit={(body) => act(() => paging.addResponder(i.id, body))} />
                <AddNote busy={busy} onSubmit={(text) => act(() => paging.addIncidentNote(i.id, text))} />
              </div>
              <form className="resolve-form" onSubmit={(e) => {
                e.preventDefault();
                act(() => paging.resolveIncident(i.id, { category: category || undefined, note: note.trim() || undefined }));
              }}>
                <label>Resolve as
                  <select value={category} onChange={(e) => setCategory(e.target.value)}>
                    <option value="">— choose —</option>
                    {RESOLUTION_CATEGORIES.map((c) => <option key={c.value} value={c.value}>{c.label}</option>)}
                  </select>
                </label>
                {i.latest_suggestion && (
                  <SuggestionCheck eventId={i.latest_suggestion.event_id} actor={i.latest_suggestion.actor}
                    detail={i.latest_suggestion.detail} marks={i.latest_suggestion.marks} canMark={can("alerts:write")}
                    onMarked={(m) => setData((d) => d && d.latest_suggestion ? { ...d, latest_suggestion: { ...d.latest_suggestion, marks: m } } : d)} />
                )}
                <label>What fixed it?
                  <textarea rows={3} value={note} maxLength={4000} onChange={(e) => setNote(e.target.value)}
                    placeholder="Recorded on every alert in this incident — the next person paged reads it." />
                </label>
                <div><button className="btn-primary" disabled={busy}>Resolve all {open.length} open alert{open.length === 1 ? "" : "s"}</button></div>
              </form>
            </section>
          )}

          {can("alerts:write") && i.status === "resolved" && (
            <section className="card pad">
              <h3 className="sub">After the fact</h3>
              {i.silence && <SilencedNotice silence={i.silence} now={now} resolved canEnd busy={busy}
                onEnd={() => act(() => paging.unsilenceIncident(i.id))} />}
              <div className="more-actions">
                <AddNote busy={busy} onSubmit={(text) => act(() => paging.addIncidentNote(i.id, text))} />
              </div>
              <SilenceActions busy={busy} label={i.silence ? "Silence longer" : "Flapping? Silence"}
                onSilence={(minutes, comment) => act(() => paging.silenceIncident(i.id, minutes, comment))}
                hint={i.silence ? undefined : "Silencing a resolved incident silences its labels, so the next flap is recorded but pages nobody."} />
              {i.latest_suggestion && (
                  <SuggestionCheck eventId={i.latest_suggestion.event_id} actor={i.latest_suggestion.actor}
                    detail={i.latest_suggestion.detail} marks={i.latest_suggestion.marks} canMark={can("alerts:write")}
                    onMarked={(m) => setData((d) => d && d.latest_suggestion ? { ...d, latest_suggestion: { ...d.latest_suggestion, marks: m } } : d)} />
                )}
            </section>
          )}

          <section className="card pad">
            <h3 className="sub">Alerts in this incident</h3>
            <ul className="incident-alerts">
              {i.alerts.map((a) => (
                <li key={a.id}>
                  <Link to={`/alerts/${a.id}`} className="alert-name">{a.alertname}</Link> <StatusBadge alert={a} />
                  {a.annotations.summary && <div className="small">{a.annotations.summary}</div>}
                  {a.annotations.description && <div className="small muted alert-description">{a.annotations.description}</div>}
                  <Labels labels={a.labels} skip={["alertname", ...Object.keys(i.group_labels)]} />
                </li>
              ))}
            </ul>
          </section>

          <IncidentRunbooks i={i} now={now} />

          <section className="card pad">
            <h3 className="sub">Who was told</h3>
            <DeliveryTable rows={i.notifications} now={now} />
          </section>
        </div>

        <div className="detail-col">
          <section className="card pad">
            <h3 className="sub">Grouped by</h3>
            <Labels labels={i.group_labels} />
            <dl className="kv" style={{ marginTop: "0.75rem" }}>
              <div><dt>Team</dt><dd>{i.team_name ?? <span className="muted">none</span>}</dd></div>
              <div><dt>Level</dt><dd>{i.level ?? <span className="muted">none</span>}{i.level_manual && i.level_set_at ? <span className="muted small"> · set by {i.level_set_by} {relative(i.level_set_at, now)}</span> : i.level ? <span className="muted small"> · from the alerts</span> : null}</dd></div>
              {i.reassigned_at && <div><dt>Moved</dt><dd>{relative(i.reassigned_at, now)} by {i.reassigned_by} — {i.reassign_note}</dd></div>}
              <div><dt>Route</dt><dd>{i.route_name ? <Link to="/routing">{i.route_name}</Link> : <span className="muted">deleted</span>}</dd></div>
              <div><dt>Escalation</dt><dd>{i.policy_name ? <Link to="/escalation">{i.policy_name}</Link> : <span className="muted">none — nobody is paged</span>}</dd></div>
              {i.status === "triggered" && <div><dt>Next step</dt><dd>{i.next_step_at ? `step ${i.next_step + 1}, ${nextStep(i, now)?.replace("next escalation ", "")}` : "none left"}</dd></div>}
              {i.resolved_at && <div><dt>Resolved</dt><dd>{wall(i.resolved_at)}{i.resolved_by ? ` · ${i.resolved_by}` : ""}</dd></div>}
              {(i.triage_jobs ?? []).slice(0, 1).map((t) => (
                <div key={t.id}><dt>AI triage</dt><dd>
                  <TriageLine t={t} now={now} />
                  {t.error && t.status !== "done" && <div className={`small ${t.status === "skipped" ? "muted" : "error"}`}>{t.error}</div>}
                  {t.model && <RunDetails t={t} />}
                </dd></div>
              ))}
              <RunTriageNow i={i} onQueued={refresh} />
              {(i.jira_issues ?? []).map((j) => (
                <div key={j.issue_key}><dt>Jira</dt><dd>
                  <a href={j.issue_url} target="_blank" rel="noreferrer">{j.issue_key}</a>
                  <span className="muted small"> · {j.closed_at ? "closed" : "open"}{j.pending ? ` · ${j.pending} update${j.pending === 1 ? "" : "s"} waiting` : ""}</span>
                  {j.error && <div className="error small">{j.error}</div>}
                </dd></div>
              ))}
            </dl>
          </section>
        </div>
      </div>
    </div>
  );
}


/** Move the incident to another team. Collapsed until asked for: most incidents are where
 *  they belong, and the Respond card's first job is Acknowledge. */
function Reassign({ incident: i, busy, onSubmit }: {
  incident: Detail; busy: boolean;
  onSubmit: (body: { team_id: string; escalation_policy_id: string | null; note: string; page: boolean }) => void;
}) {
  const [open, setOpen] = useState(false);
  const [teamId, setTeamId] = useState("");
  const [policyId, setPolicyId] = useState("");
  const [note, setNote] = useState("");
  const [page, setPage] = useState(true);
  const teams = usePoll(() => (open ? api.listTeams() : Promise.resolve([])), [open]);
  const policies = usePoll(() => (open ? paging.listPolicies() : Promise.resolve([])), [open]);

  if (!open) {
    return <div className="reassign-open"><button type="button" className="btn-ghost btn-sm" onClick={() => setOpen(true)}><Icon name="users" size={14} /> Move to another team</button></div>;
  }
  const own = (policies.data ?? []).filter((p) => p.team_id === teamId);
  const others = (policies.data ?? []).filter((p) => p.team_id !== teamId);
  const pickTeam = (id: string) => {
    setTeamId(id);
    const mine = (policies.data ?? []).filter((p) => p.team_id === id);
    setPolicyId(mine.length === 1 ? mine[0].id : "");
  };
  const teamName = (teams.data ?? []).find((t) => t.id === teamId)?.name;
  return (
    <form className="reassign-form form-stack" onSubmit={(e) => {
      e.preventDefault();
      onSubmit({ team_id: teamId, escalation_policy_id: policyId || null, note: note.trim(), page });
    }}>
      <h4>Move to another team</h4>
      <div className="form-grid">
        <label>Team
          <select required value={teamId} onChange={(e) => pickTeam(e.target.value)}>
            <option value="">— choose —</option>
            {(teams.data ?? []).filter((t) => t.id !== i.team_id).map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
          </select>
        </label>
        <label>Paged by
          <select required value={policyId} onChange={(e) => setPolicyId(e.target.value)} disabled={!teamId}>
            <option value="">— choose —</option>
            {own.length > 0 && <optgroup label={`${teamName ?? "team"}'s policies`}>{own.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</optgroup>}
            {others.length > 0 && <optgroup label="Other policies">{others.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</optgroup>}
          </select>
        </label>
      </div>
      <label>Why (shown to the new team in the page)
        <input value={note} maxLength={2000} onChange={(e) => setNote(e.target.value)} placeholder="replication lag — the database, not the app" />
      </label>
      {i.status === "acknowledged" && (
        <label className="check"><input type="checkbox" checked={page} onChange={(e) => setPage(e.target.checked)} /> Page the new team now (clears the acknowledgement)</label>
      )}
      <p className="muted small">{i.status === "acknowledged" && !page
        ? "Ownership moves; the incident stays acknowledged and nobody is paged."
        : "The new team is paged from step 1 of that policy now. Pages still queued for the current team are cancelled."}</p>
      <div className="detail-actions">
        <button className="btn-primary" disabled={busy || !teamId || !policyId}>Move{teamName ? ` to ${teamName}` : ""}</button>
        <button type="button" className="btn-ghost" onClick={() => setOpen(false)}>Cancel</button>
      </div>
    </form>
  );
}


/** The level (P1 …). Picking one sets the severity it maps to, and both stop following the
 *  alerts — the hint says so, because "why did a new critical alert not raise it?" is the
 *  question that follows. */
function LevelPicker({ incident: i, busy, onPick }: { incident: Detail; busy: boolean; onPick: (level: string) => void }) {
  const levels = usePoll(() => paging.listLevels(), []);
  const list: Level[] = levels.data?.levels ?? [];
  if (!list.length) return null;
  return (
    <div className="level-picker">
      <span className="muted small">Level</span>
      <div className="seg" role="group" aria-label="Level">
        {list.map((l) => (
          <button key={l.name} type="button" className={`seg-btn${i.level === l.name ? " active" : ""}`}
            disabled={busy || i.level === l.name} title={`${l.severity}${l.description ? ` — ${l.description}` : ""}`}
            onClick={() => onPick(l.name)}>{l.name}</button>
        ))}
      </div>
      <span className="muted small">{i.level_manual ? "Set by hand — new alerts no longer change it." : "Follows the alerts until you pick one."}</span>
    </div>
  );
}

function Collapsible({ icon, label, children }: { icon: Parameters<typeof Icon>[0]["name"]; label: string; children: (close: () => void) => React.ReactNode }) {
  const [open, setOpen] = useState(false);
  if (!open) return <button type="button" className="btn-ghost btn-sm" onClick={() => setOpen(true)}><Icon name={icon} size={14} /> {label}</button>;
  return <div className="reassign-form form-stack">{children(() => setOpen(false))}</div>;
}

/** Page one more person — or whoever is on call — now, outside the escalation policy. */
function AddResponder({ busy, onSubmit }: { busy: boolean; onSubmit: (b: { user_id?: string | null; schedule_id?: string | null; note?: string }) => void }) {
  const [pick, setPick] = useState("");
  const [note, setNote] = useState("");
  const users = usePoll(() => api.listUsers(), []);
  const schedules = usePoll(() => oncallApi.list(), []);
  return (
    <Collapsible icon="bell" label="Add responder">{(close) => (
      <form onSubmit={(e) => {
        e.preventDefault();
        const [kind, id] = pick.split(":");
        onSubmit(kind === "user" ? { user_id: id, note: note.trim() } : { schedule_id: id, note: note.trim() });
        close();
      }}>
        <h4>Add a responder</h4>
        <label>Page
          <select required value={pick} onChange={(e) => setPick(e.target.value)}>
            <option value="">— choose —</option>
            <optgroup label="Whoever is on call">{(schedules.data ?? []).map((s) => <option key={s.id} value={`schedule:${s.id}`}>{s.name}</option>)}</optgroup>
            <optgroup label="People">{(users.data ?? []).filter((u) => !u.disabled).map((u) => <option key={u.id} value={`user:${u.id}`}>{u.name || u.email}</option>)}</optgroup>
          </select>
        </label>
        <label>Why (in the page)
          <input value={note} maxLength={2000} onChange={(e) => setNote(e.target.value)} placeholder="need someone who knows the database" />
        </label>
        <p className="muted small">Paged now by every one of their contact rules, outside the escalation policy — acknowledged or not.</p>
        <div className="detail-actions">
          <button className="btn-primary" disabled={busy || !pick}>Page them</button>
          <button type="button" className="btn-ghost" onClick={close}>Cancel</button>
        </div>
      </form>
    )}</Collapsible>
  );
}

function AddNote({ busy, onSubmit }: { busy: boolean; onSubmit: (text: string) => void }) {
  const [text, setText] = useState("");
  return (
    <Collapsible icon="note" label="Add note">{(close) => (
      <form onSubmit={(e) => { e.preventDefault(); if (text.trim()) { onSubmit(text.trim()); setText(""); close(); } }}>
        <h4>Add a note</h4>
        <label>Note
          <textarea rows={3} value={text} maxLength={4000} onChange={(e) => setText(e.target.value)}
            placeholder="Goes on the timeline of every open alert — and into the Slack thread." />
        </label>
        <div className="detail-actions">
          <button className="btn-primary" disabled={busy || !text.trim()}>Add note</button>
          <button type="button" className="btn-ghost" onClick={close}>Cancel</button>
        </div>
      </form>
    )}</Collapsible>
  );
}


/** The incident's latest triage job, in plain words. A merged incident points at the one
 *  whose triage covers it; the primary lists the others in its burst. */
function TriageLine({ t, now }: { t: TriageJob; now: number }) {
  if (t.status === "merged") {
    return t.merged_into_incident_id
      ? <>part of a burst — triaged on <Link to={`/incidents/${t.merged_into_incident_id}`}>#{t.merged_into_number}</Link>
        {t.why && <span className="muted small"> · {t.why}</span>}</>
      : <>part of a burst <span className="muted small">(its triage is gone)</span></>;
  }
  const burst = t.burst.length > 0 && (
    <span className="muted small"> · with {t.burst.map((b, k) => (
      <span key={b.id}>{k ? ", " : ""}<Link to={`/incidents/${b.id}`}>#{b.number}</Link></span>))}</span>
  );
  switch (t.status) {
    case "done":
      if (t.update_of_id) return <>update sent {t.finished_at ? relative(t.finished_at, now) : ""}: the burst grew after the first note{burst}</>;
      return t.model
        ? <>triaged by {t.profile_name} {t.finished_at ? relative(t.finished_at, now) : ""} — its note is on the alerts' timeline{burst}</>
        : <>sent to {t.profile_name} {t.finished_at ? relative(t.finished_at, now) : ""} — its note appears in the timeline{burst}</>;
    case "failed": return <>failed after {t.attempts} tries ({t.profile_name}){burst}</>;
    case "skipped": return <>skipped ({t.profile_name})</>;
    default:
      return t.attempts
        ? <>retrying ({t.profile_name}, try {t.attempts + 1}){burst}</>
        : <>queued for {t.profile_name}, {parseTs(t.not_before).getTime() > now
          ? `waiting for related incidents, sends ${relative(t.not_before, now)}` : "sending now"}{burst}</>;
  }
}


/** The runbooks of the incident's alerts, read-only here: they are written on the alert page,
 *  where the signature (what "the same alert" means) is on screen. Alerts without one are named,
 *  so the gap is visible on the page that is open during an incident. */
function IncidentRunbooks({ i, now }: { i: Detail; now: number }) {
  const books = i.runbooks ?? [];
  const seen = new Set(books.map((b) => b.signature));
  const missing = i.alerts.filter((a, k, all) => !seen.has(a.signature)
    && all.findIndex((x) => x.signature === a.signature) === k);
  if (books.length === 0 && missing.length === 0) return null;
  return (
    <section className="card pad runbook">
      <h3 className="sub">Runbook{books.length > 1 ? "s" : ""}</h3>
      {books.map((rb) => {
        const alert = i.alerts.find((a) => a.signature === rb.signature);
        return (
          <div key={rb.signature} className="runbook-list-item">
            <strong>{rb.title}</strong>
            <div className="runbook-body">{rb.body}</div>
            <p className="muted small runbook-meta">v{rb.version} · {rb.updated_by} {relative(rb.updated_at, now)}
              {alert && <> · <Link to={`/alerts/${alert.id}#runbook`}>edit on the alert</Link></>}</p>
          </div>
        );
      })}
      {missing.length > 0 && (
        <p className="muted small" style={{ marginTop: books.length ? "0.75rem" : 0 }}>
          No runbook yet for {missing.map((a, k) => <span key={a.id}>{k ? ", " : ""}<Link to={`/alerts/${a.id}#runbook`}>{a.alertname}</Link></span>)}.
          {" "}Whoever fixes it can write one there.
        </p>
      )}
    </section>
  );
}


/** What a built-in run did: model, cost, and every tool call Shorthop recorded. */
function RunDetails({ t }: { t: TriageJob }) {
  const calls = t.tool_calls ?? [];
  return (
    <details className="small">
      <summary className="muted">
        {t.model}{t.cost != null ? ` · about $${t.cost.toFixed(4)}` : " · cost unknown"}
        {` · ${calls.length} tool call${calls.length === 1 ? "" : "s"}`}{t.cut_short ? " · cut short" : ""}
        {t.requested_by ? ` · asked by ${t.requested_by}` : ""}
      </summary>
      <ul className="triage-calls">
        {calls.map((c, k) => (
          <li key={k}>
            <Icon name={c.refused ? "ban" : c.ok ? "check" : "x"} size={12} /> <code>{c.tool}</code>{" "}
            <span className="muted">{c.refused ? "refused: not on the allowlist" : `${c.ms} ms`}{c.error && !c.refused ? ` — ${c.error}` : ""}</span>
          </li>
        ))}
      </ul>
    </details>
  );
}

/** Ask for a triage now: again, or for the first time on an incident whose route has none
 *  (the server says so, in words). */
function RunTriageNow({ i, onQueued }: { i: Detail; onQueued: () => void }) {
  const { can } = useMe();
  const [msg, setMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  if (!can("alerts:write")) return null;
  const run = async () => {
    setBusy(true);
    setMsg(null);
    try {
      const r = await triage.runNow(i.id);
      setMsg(`queued for ${r.profile}`);
      onQueued();
    } catch (e) {
      setMsg((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  return (
    <div><dt></dt><dd>
      <button className="btn-ghost btn-sm" disabled={busy} onClick={run}><Icon name="sparkle" size={13} /> {(i.triage_jobs ?? []).length ? "Triage again" : "Run triage now"}</button>
      {msg && <span className="muted small"> {msg}</span>}
    </dd></div>
  );
}
