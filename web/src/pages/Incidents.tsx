import { useState } from "react";
import { api, oncallApi, paging, RESOLUTION_CATEGORIES, runbookApi, type Alert, type Incident, type IncidentDetail as Detail, type Level, type Notification, type TimelineEvent, triage, type TriageJob } from "../api";
import { Link, safeHref, useMe, useNavigate, useNow, usePoll } from "../app";
import { AlertFacts, AlertLabels, AlertSummary, categoryLabel, FiresWith, History, Timeline } from "../components/AlertParts";
import { Icon } from "../components/Icon";
import { IncidentPublic } from "../components/PublicStatus";
import { RunbookCard, SuggestionCheck, type RunbookPrefill } from "../components/Runbook";
import { SilenceActions, SilencedBadge, SilencedNotice } from "../components/Silence";
import { Empty, ErrorNotice, Labels, SeverityBadge, StatusBadge } from "../components/ui";
import { duration, parseTs, relative, wall } from "../time";
import { T } from "../i18n/T";
import { tn, tr, word } from "../i18n";

const STATUSES = [
  { value: "open", label: tr("Open") },
  { value: "triggered", label: tr("Triggered") },
  { value: "acknowledged", label: tr("Acknowledged") },
  { value: "resolved", label: tr("Resolved##incidents") },
  { value: "all", label: tr("All") },
];

/** Not a state of an incident: alerts that matched no route, so there is no incident. */
const UNPAGED = "unpaged";

/** Labels worth showing on a list row: the ones that say WHERE, not the whole set. */
const CONTEXT_LABELS = ["integration", "cluster", "namespace", "service", "job", "job_name", "instance"];
const whereOf = (labels: Record<string, string>) => CONTEXT_LABELS.filter((k) => labels[k]).slice(0, 3);

export function IncidentStatus({ status }: { status: Incident["status"] }) {
  const tone = status === "triggered" ? "danger" : status === "acknowledged" ? "info" : "ok";
  return <span className={`badge ${tone}`}>{word(status)}</span>;
}

/** When the next escalation step is due — the one fact that says "someone else is about to
 *  be woken up" and is otherwise invisible. */
function nextStep(i: Incident, now: number): string | null {
  if (i.status !== "triggered" || !i.next_step_at) return null;
  // Overdue means the dispatch loop is about to run it (or is behind) — never "41 min ago".
  if (parseTs(i.next_step_at).getTime() <= now) return tr("escalating now");
  return tr("next escalation {when}", { when: relative(i.next_step_at, now) });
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
  const unpaged = status === UNPAGED;
  const find = { q: search.get("q") || "", label: search.getAll("label") };
  const finding = Boolean(find.q || find.label.length);
  const key = search.toString();
  const { data, error, refresh } = usePoll<Incident[]>(
    () => (unpaged ? Promise.resolve([]) : paging.listIncidents(status, team, find)), [status, team, key], 15000);
  // Alerts nobody was paged for. Also asked for while searching the incidents: the alert someone
  // is looking for may be exactly the one that matched no route.
  const quiet = usePoll<Alert[]>(
    () => (unpaged || finding ? api.listAlerts({ status: "all", routed: "false", limit: 200, ...find }) : Promise.resolve([])),
    [unpaged, key], 30000);
  const go = (next: { status?: string; team?: string; q?: string; label?: string[] }) => {
    const sp = new URLSearchParams();
    const st = next.status ?? status;
    if (st !== "open") sp.set("status", st);
    if ((next.team ?? team) === "all" && hasTeams) sp.set("team", "all");
    const text = (next.q ?? find.q).trim();
    if (text) sp.set("q", text);
    (next.label ?? find.label).forEach((l) => sp.append("label", l));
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
        <h2>{tr("Incidents")}</h2>
        <div className="row-actions">
          {hasTeams && !unpaged && (
            <div className="seg">
              <button className={`seg-btn${team === "mine" ? " active" : ""}`} onClick={() => go({ team: "mine" })}
                title={tr("Incidents owned by {list}, plus any no team owns", { list: me.teams.map((t) => t.name).join(", ") })}>{tr("My teams")}</button>
              <button className={`seg-btn${team === "all" ? " active" : ""}`} onClick={() => go({ team: "all" })}>{tr("All teams")}</button>
            </div>
          )}
          <div className="seg seg--states">
            {STATUSES.map((s) => (
              <button key={s.value} className={`seg-btn${status === s.value ? " active" : ""}`}
                onClick={() => go({ status: s.value })}>{s.label}</button>
            ))}
          </div>
          <div className="seg">
            <button className={`seg-btn${unpaged ? " active" : ""}`} onClick={() => go({ status: UNPAGED })}
              title={tr("Alerts that matched no route: recorded, but nobody was told")}>{tr("Not paged")}</button>
          </div>
        </div>
      </div>
      {oncall.data && oncall.data.length > 0 && (
        <div className="oncall-strip">
          <Icon name="calendar" size={15} />
          {oncall.data.map((o) => (
            <Link key={o.schedule_id} to={`/schedules/${o.schedule_id}`} className="oncall-chip">
              <span className="muted">{o.schedule}</span> {o.user ? (o.user.name || o.user.email) : <strong className="error">{tr("nobody")}</strong>}
            </Link>
          ))}
        </div>
      )}
      <Finder key={find.q} q={find.q} labels={find.label} onFind={go} />
      <p className="glance">{unpaged
        ? <span><T k="These alerts matched no route, so nobody was told. If one of them should page somebody, add a route under <a>Routing</a>." c={{ a: (kids) => <Link to="/routing">{kids}</Link> }} /></span>
        : tr("An incident is what pages people. Alerts that belong together, like ten crash-looping pods, are one incident.")}</p>
      <ErrorNotice>{unpaged ? quiet.error : error}</ErrorNotice>
      <ErrorNotice>{actionError}</ErrorNotice>
      {!unpaged && finding && (quiet.data?.length ?? 0) > 0 && (
        <p className="notice notice--icon"><Icon name="bellOff" size={15} />
          <span><T n={quiet.data!.length} one="{n} alert that paged nobody matches too. <a>Show it</a>" k="{n} alerts that paged nobody match too. <a>Show them</a>" c={{ a: (kids) => <button type="button" className="link-btn" onClick={() => go({ status: UNPAGED })}>{kids}</button> }} /></span></p>
      )}
      {unpaged && quiet.data && <UnpagedList rows={quiet.data} finding={finding} now={now} />}
      {!unpaged && data && rows.length === 0 && (finding ? <Empty icon="search" title={tr("No incident matches")}>
        {team === "mine" ? (tr("Only your teams' incidents were searched.") + " ") : ""}{status !== "all" ? tr("Try All to search the resolved ones too.") : tr("Check the name, number or label.")}
      </Empty> : (
        <Empty icon="check" title={status === "resolved" ? tr("No resolved incidents") : team === "mine" ? tr("Nothing is paging your teams") : tr("Nothing is paging")}>
          {status === "open" && (team === "mine"
            ? tr("Other teams' incidents are under All teams.")
            : tr("An incident opens when an alert matches a route. Alerts that match no route are under Not paged."))}
        </Empty>
      ))}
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
                {i.summary && <div className="alert-summary">{i.summary}</div>}
                <div className="alert-meta">
                  {whereOf(i.common_labels).filter((k) => !(k in i.group_labels)).map((k) => <span key={k} className="meta-item"><span className="muted">{k}</span> {i.common_labels[k]}</span>)}
                  <span className="meta-item">{i.team_name ?? <span className="muted">{tr("no team")}</span>}</span>
                  {i.alert_count > 1 && <span className="meta-item">{i.status === "resolved" ? tn(i.alert_count, "{n} alert", "{n} alerts") : tr("{open} open of {n} alerts", { open: i.open_alerts, n: i.alert_count })}</span>}
                  {i.acked_by && <span className="meta-item"><T k="<s>acknowledged by</s> {name}" c={{ s: (kids) => <span className="muted">{kids}</span> }} v={{ name: i.acked_by }} /></span>}
                  {i.silence && <span className="meta-item"><T k="<s>silenced by</s> {name} <s>until</s> {time}" c={{ s: (kids) => <span className="muted">{kids}</span> }} v={{ name: i.silence.by, time: wall(i.silence.until) }} /></span>}
                  {next && !i.silence && <span className="meta-item next-step">{next}</span>}
                </div>
              </Link>
              <div className="alert-side">
                <div className="alert-when">
                  {i.status === "resolved" ? <>{tr("resolved {when}", { when: relative(i.resolved_at, now) })}</> : <>{tr("opened {when}", { when: relative(i.opened_at, now) })}</>}
                  <span className="muted small">{i.status === "resolved" ? tr("lasted {duration}", { duration: duration(i.opened_at, i.resolved_at, now) }) : tr("for {duration}", { duration: duration(i.opened_at, null, now) })}</span>
                </div>
                {i.status === "triggered" && can("alerts:write") && (
                  <button className="btn-ghost btn-sm" onClick={() => ack(i)}><Icon name="check" size={14} />{" "}{tr("Acknowledge")}</button>
                )}
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

/** Search by name, number or label. Remounted (key) when the address changes, so the box always
 *  shows what is being searched for. */
function Finder({ q: initial, labels, onFind }: {
  q: string; labels: string[]; onFind: (next: { q?: string; label?: string[] }) => void;
}) {
  const [q, setQ] = useState(initial);
  const [label, setLabel] = useState("");
  const addLabel = () => {
    const v = label.trim();
    if (!/^[^=\s]+=.*$/.test(v)) return;
    setLabel("");
    onFind({ label: [...labels.filter((l) => l !== v), v] });
  };
  return (
    <div className="filter-bar">
      <form className="search-box" onSubmit={(e) => { e.preventDefault(); onFind({ q }); }}>
        <Icon name="search" size={16} />
        <input type="search" placeholder={tr("Alert name or #number…")} value={q} maxLength={200} aria-label={tr("Search by alert name or incident number")}
          onChange={(e) => setQ(e.target.value)} onBlur={() => { if (q.trim() !== initial) onFind({ q }); }} />
      </form>
      <form className="search-box" onSubmit={(e) => { e.preventDefault(); addLabel(); }}>
        <Icon name="tag" size={16} />
        <input placeholder={tr("label=value, then Enter")} value={label} aria-label={tr("Filter by label")}
          onChange={(e) => setLabel(e.target.value)} />
      </form>
      {labels.map((l) => (
        <button key={l} className="filter-chip" title={tr("Remove this filter")}
          onClick={() => onFind({ label: labels.filter((x) => x !== l) })}>
          {l} <Icon name="x" size={12} />
        </button>
      ))}
    </div>
  );
}

function UnpagedList({ rows, finding, now }: { rows: Alert[]; finding: boolean; now: number }) {
  if (!rows.length) {
    return finding
      ? <Empty icon="search" title={tr("No alert here matches")} />
      : <Empty icon="check" title={tr("Every alert matched a route")}>{tr("Nothing arrived that nobody was told about.")}</Empty>;
  }
  return (
    <ul className="alert-list">
      {rows.map((a) => (
        <li key={a.id} className={`alert-row card sev-${a.status === "resolved" ? "ok" : a.severity.toLowerCase()}`}>
          <Link to={`/alerts/${a.id}`} className="alert-main">
            <div className="alert-title">
              <span className="alert-name">{a.alertname}</span>
              <SeverityBadge severity={a.severity} />
              <StatusBadge alert={a} />
            </div>
            {(a.annotations.summary || a.annotations.description) && <div className="alert-summary">{a.annotations.summary || a.annotations.description}</div>}
            <div className="alert-meta">
              {whereOf(a.labels).map((k) => <span key={k} className="meta-item"><span className="muted">{k}</span> {a.labels[k]}</span>)}
            </div>
          </Link>
          <div className="alert-side">
            <div className="alert-when" title={a.started_at}>
              {a.status === "resolved" ? <>{tr("resolved {when}##alert", { when: relative(a.resolved_at, now) })}</> : <>{tr("started {when}", { when: relative(a.started_at, now) })}</>}
              <span className="muted small">{tr(a.status === "resolved" ? "lasted {duration}" : "for {duration}", { duration: duration(a.started_at, a.resolved_at, now) })}</span>
            </div>
          </div>
        </li>
      ))}
    </ul>
  );
}

const DELIVERY_TONE: Record<Notification["status"], string> = {
  sent: "ok", pending: "warn", failed: "danger", suppressed: "neutral",
};

/** How far a push is known to have come. Only the phone's own word means it arrived. */
function pushNote(n: Notification): string | null {
  if (n.received_at) return tr("reached the phone {time}", { time: wall(n.received_at) });
  if (n.status !== "sent") return null;
  if (n.unconfirmed_at) return tr("the phone has not confirmed it");
  if (n.receipt_status === "ok") return tr("accepted by Google / Apple");
  return n.receipt_status === "pending" ? tr("waiting for Google / Apple") : null;
}

export function DeliveryTable({ rows, now, showIncident = false }: { rows: Notification[]; now: number; showIncident?: boolean }) {
  if (!rows.length) return <p className="muted small">{tr("Nothing sent yet.")}</p>;
  return (
    <div className="table-wrap">
      <table>
        <thead><tr><th>{tr("When")}</th>{showIncident && <th>{tr("Incident")}</th>}<th>{tr("Event")}</th><th>{tr("To")}</th><th>{tr("Status")}</th></tr></thead>
        <tbody>
          {rows.map((n) => (
            <tr key={n.id}>
              <td title={wall(n.created_at)}>{relative(n.created_at, now)}</td>
              {showIncident && <td><Link to={`/incidents/${n.incident_id}`}>{tr("open")}</Link></td>}
              <td>{word(n.event)}{n.step !== null && <span className="muted small">{" "}{tr("· step {step}", { step: n.step + 1 })}</span>}</td>
              <td className="cell-wrap"><div>{n.target}</div><div className="muted small">{word(n.kind)} · {n.destination}</div></td>
              <td>
                <span className={`badge ${DELIVERY_TONE[n.status]}`}>{word(n.status, "delivery")}</span>
                {n.attempts > 1 && <span className="muted small">{" "}{tr("· {attempts} attempts", { attempts: n.attempts })}</span>}
                {pushNote(n) && <span className="muted small"> · {pushNote(n)}</span>}
                {n.via && <div className="small muted">{tr("through {via}", { via: n.via })}</div>}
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
  const [prefill, setPrefill] = useState<RunbookPrefill | null>(null);
  const navigate = useNavigate();
  // Most incidents hold ONE alert: then this page is that alert's page too, and shows its text,
  // runbook, history, labels and timeline in place. `rev` re-reads it after every action here.
  const [rev, setRev] = useState(0);
  const onlyId = data?.alerts.length === 1 ? data.alerts[0].id : null;
  const one = usePoll(() => (onlyId ? api.getAlert(onlyId) : Promise.resolve(null)), [onlyId, rev], 30000);

  const act = async (fn: () => Promise<Detail>) => {
    setBusy(true);
    setActionError(null);
    try {
      setData(await fn());
      setRev((r) => r + 1);
    } catch (e) {
      setActionError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const back = <Link to="/incidents" className="back-link"><Icon name="chevronLeft" size={15} />{" "}{tr("Incidents")}</Link>;
  if (error && !data) return <div className="page">{back}<ErrorNotice>{error}</ErrorNotice></div>;
  if (!data) return <div className="page">{back}<p className="muted">{tr("Loading…")}</p></div>;
  const i = data;
  const open = i.alerts.filter((a) => !a.resolved_at);
  const next = nextStep(i, now);
  const a = one.data && one.data.id === onlyId ? one.data : null;
  const links = onlyId ? i.alerts[0] : null;
  const ruleBook = safeHref(links?.annotations.runbook_url);
  const source = safeHref(links?.generator_url);
  const fixed = i.alerts.find((x) => x.resolution_category || x.resolution_note);
  const mark = async (ev: TimelineEvent, verdict: "right" | "wrong") => {
    setActionError(null);
    try {
      await runbookApi.mark(ev.id, ev.marks?.mine === verdict ? null : verdict);
      setRev((r) => r + 1);
      refresh();   // the same marks are shown beside "What fixed it?"
    } catch (e) {
      setActionError((e as Error).message);
    }
  };
  const suggestion = i.latest_suggestion && (
    <SuggestionCheck eventId={i.latest_suggestion.event_id} actor={i.latest_suggestion.actor}
      detail={i.latest_suggestion.detail} marks={i.latest_suggestion.marks} canMark={can("alerts:write")}
      onMarked={(m) => { setRev((r) => r + 1); setData((d) => d && d.latest_suggestion ? { ...d, latest_suggestion: { ...d.latest_suggestion, marks: m } } : d); }} />
  );
  const fixForm = (
    <form className="resolve-form" onSubmit={(e) => {
      e.preventDefault();
      act(async () => {
        const d = await paging.resolveIncident(i.id, { category: category || undefined, note: note.trim() || undefined });
        setCategory("");
        setNote("");
        return d;
      });
    }}>
      <label>{open.length ? tr("Resolve as") : tr("Category")}
        <select value={category} onChange={(e) => setCategory(e.target.value)}>
          <option value="">{tr("— choose —")}</option>
          {RESOLUTION_CATEGORIES.map((c) => <option key={c.value} value={c.value}>{c.label}</option>)}
        </select>
      </label>
      {suggestion}
      <label>{tr("What fixed it?")}
        <textarea rows={3} value={note} maxLength={4000} onChange={(e) => setNote(e.target.value)}
          placeholder={onlyId ? tr("The next person paged for this alert reads this.") : tr("Recorded on every alert in this incident — the next person paged reads it.")} />
      </label>
      <div><button className="btn-primary" disabled={busy || (!open.length && !category && !note.trim())}>
        {open.length > 1 ? tr("Resolve all {n} open alerts", { n: open.length }) : open.length ? tr("Resolve") : fixed ? tr("Update the fix") : tr("Save the fix")}
      </button></div>
      {open.length > 0 && <p className="notice">{tr("If the condition is still true, the sender fires it again and a new incident opens.")}</p>}
    </form>
  );

  return (
    <div className="page detail-page">
      {back}
      <div className="detail-head">
        <div>
          <h2><span className="inc-number">#{i.number}</span> {i.title}</h2>
          <div className="detail-badges">
            {i.level && <span className={`badge ${i.level_manual ? "neutral" : "info"}`} title={i.level_manual ? tr("set by {level_set_by}", { level_set_by: i.level_set_by }) : tr("from the alerts")}>{i.level}</span>}
            {i.severity && <SeverityBadge severity={i.severity} />}
            <IncidentStatus status={i.status} />
            <SilencedBadge silence={i.silence} now={now} />
            <span className="muted small">{tr("opened {when}", { when: wall(i.opened_at) })} · {i.status === "resolved" ? tr("lasted {duration}", { duration: duration(i.opened_at, i.resolved_at, now) }) : tr("open for {duration}", { duration: duration(i.opened_at, null, now) })}</span>
          </div>
        </div>
        <div className="detail-links">
          {ruleBook && <a className="btn-ghost btn-sm" href={ruleBook} target="_blank" rel="noreferrer"><Icon name="book" size={14} />{" "}{tr("Runbook")}</a>}
          {source && <a className="btn-ghost btn-sm" href={source} target="_blank" rel="noreferrer"><Icon name="chart" size={14} />{" "}{tr("Source")}</a>}
        </div>
      </div>
      {onlyId ? <AlertSummary a={i.alerts[0]} /> : i.summary && (
        <div className="card detail-summary">
          <p className="summary-line">{i.summary}</p>
          <p className="muted">{tr(open.length && open.length < i.alerts.length ? "One of {n} alerts in this incident, {open} still open. They are listed below." : "One of {n} alerts in this incident. They are listed below.", { n: i.alerts.length, open: open.length })}</p>
        </div>
      )}
      <ErrorNotice>{actionError}</ErrorNotice>
      <div className="detail-grid">
        <div className="detail-col">
          {can("alerts:write") && i.status !== "resolved" && (
            <section className="card pad">
              <h3 className="sub">{tr("Respond")}</h3>
              {i.silence && <SilencedNotice silence={i.silence} now={now} resolved={false} canEnd busy={busy}
                onEnd={() => act(() => paging.unsilenceIncident(i.id))} />}
              <div className="detail-actions">
                {i.status === "triggered" && (
                  <button className="btn-primary" disabled={busy} onClick={() => act(() => paging.ackIncident(i.id))}>
                    <Icon name="check" size={15} />{" "}{tr("Acknowledge")}
                  </button>
                )}
                {i.status === "acknowledged" && <span className="muted small">{tr("Acknowledged by {acked_by} {when} — escalation stopped.", { acked_by: i.acked_by, when: relative(i.acked_at, now) })}</span>}
                {next && !i.silence && <span className="notice notice--warn">{next}</span>}
                {i.status === "triggered" && i.next_step_at && parseTs(i.next_step_at).getTime() > now && (
                  <button className="btn-ghost btn-sm" disabled={busy} onClick={() => act(() => paging.escalateIncident(i.id))}
                    title={tr("Run step {next_step} now instead of waiting", { next_step: i.next_step + 1 })}>
                    <Icon name="arrowUp" size={14} />{" "}{tr("Escalate now")}
                  </button>
                )}
              </div>
              <SilenceActions busy={busy} label={i.silence ? tr("Silence longer") : tr("Silence")}
                onSilence={(minutes, comment) => act(() => paging.silenceIncident(i.id, minutes, comment))}
                hint={i.silence ? undefined : tr("Silences the alerts this incident groups on. Nothing about it is sent while it lasts; escalation holds and resumes where it was. It shows on the Silences page.")} />
              {onlyId && !i.silence && (
                <p className="muted small silence-more">
                  <button type="button" className="link-btn" onClick={() => navigate(`/silences/new?alert=${encodeURIComponent(onlyId)}`)}>{tr("Silence a different set of labels…")}</button>
                </p>
              )}
              <LevelPicker incident={i} busy={busy} onPick={(level) => act(() => paging.setIncidentLevel(i.id, level))} />
              <div className="more-actions">
                <Reassign incident={i} busy={busy} onSubmit={(body) => act(() => paging.reassignIncident(i.id, body))} />
                <AddResponder busy={busy} onSubmit={(body) => act(() => paging.addResponder(i.id, body))} />
                <AddNote busy={busy} onSubmit={(text) => act(() => paging.addIncidentNote(i.id, text))} />
              </div>
              {fixForm}
            </section>
          )}

          {can("alerts:write") && i.status === "resolved" && (
            <section className="card pad">
              <h3 className="sub">{fixed ? tr("What fixed it") : tr("Record what fixed it")}</h3>
              {i.silence && <SilencedNotice silence={i.silence} now={now} resolved canEnd busy={busy}
                onEnd={() => act(() => paging.unsilenceIncident(i.id))} />}
              {fixed && (
                <p className="fix-line">
                  {fixed.resolution_category && <span className="badge info">{categoryLabel(fixed.resolution_category)}</span>}{" "}
                  {fixed.resolution_note}
                </p>
              )}
              {fixForm}
              <div className="more-actions">
                <AddNote busy={busy} onSubmit={(text) => act(() => paging.addIncidentNote(i.id, text))} />
              </div>
              <SilenceActions busy={busy} label={i.silence ? tr("Silence longer") : tr("Flapping? Silence")}
                onSilence={(minutes, comment) => act(() => paging.silenceIncident(i.id, minutes, comment))}
                hint={i.silence ? undefined : tr("Silencing a resolved incident silences its labels, so the next flap is recorded but pages nobody.")} />
            </section>
          )}

          {a ? (
            <>
              <RunbookCard signature={a.signature} alertname={a.alertname} runbook={a.runbook} canEdit={a.runbook_can_edit}
                prefill={prefill} now={now} ruleLink={ruleBook}
                onSaved={(rb) => { setPrefill(null); one.setData((d) => d && { ...d, runbook: rb }); }} />
              <History history={a.history} now={now} />
              <FiresWith signature={a.signature} />
            </>
          ) : onlyId ? (one.error ? <ErrorNotice>{one.error}</ErrorNotice> : <p className="muted">{tr("Loading…")}</p>) : i.alerts.length > 1 && (
            <>
              <section className="card pad">
                <h3 className="sub">{tr("{n} alerts in this incident", { n: i.alerts.length })}</h3>
                <ul className="incident-alerts">
                  {[...open, ...i.alerts.filter((x) => x.resolved_at)].map((x) => <AlertInPlace key={x.id} alert={x} skip={["alertname", ...Object.keys(i.common_labels)]} rev={rev} now={now} />)}
                </ul>
              </section>
              <IncidentRunbooks i={i} now={now} />
            </>
          )}

          <IncidentPublic incidentId={i.id} now={now} />

          {a && <Timeline a={a} now={now} onMark={mark} onPromote={(ev) => {
            setPrefill({ body: ev.detail, sourceEventId: ev.id });
            document.getElementById("runbook")?.scrollIntoView({ behavior: "smooth" });
          }} />}

          <section className="card pad">
            <h3 className="sub">{tr("Who was told")}</h3>
            <DeliveryTable rows={i.notifications} now={now} />
          </section>
        </div>

        <div className="detail-col">
          {a && <AlertLabels a={a} />}
          <section className="card pad">
            <h3 className="sub">{tr("Incident")}</h3>
            <dl className="kv">
              {Object.keys(i.group_labels).length > 0 && <div><dt>{tr("Grouped by")}</dt><dd><Labels labels={i.group_labels} /></dd></div>}
              <div><dt>{tr("Team")}</dt><dd>{i.team_name ?? <span className="muted">{tr("none##team")}</span>}</dd></div>
              <div><dt>{tr("Level")}</dt><dd>{i.level ?? <span className="muted">{tr("none")}</span>}{i.level_manual && i.level_set_at ? <span className="muted small">{" "}{tr("· set by {level_set_by} {when}", { level_set_by: i.level_set_by, when: relative(i.level_set_at, now) })}</span> : i.level ? <span className="muted small">{" "}{tr("· from the alerts")}</span> : null}</dd></div>
              {i.reassigned_at && <div><dt>{tr("Moved")}</dt><dd>{tr("{when} by {reassigned_by} — {reassign_note}", { when: relative(i.reassigned_at, now), reassigned_by: i.reassigned_by, reassign_note: i.reassign_note })}</dd></div>}
              <div><dt>{tr("Route")}</dt><dd>{i.route_name ? <Link to="/routing">{i.route_name}</Link> : <span className="muted">{tr("deleted")}</span>}</dd></div>
              <div><dt>{tr("Escalation")}</dt><dd>{i.policy_name ? <Link to="/escalation">{i.policy_name}</Link> : <span className="muted">{tr("none — nobody is paged")}</span>}</dd></div>
              {i.status === "triggered" && <div><dt>{tr("Next step")}</dt><dd>{i.next_step_at ? tr("step {n}, {when}", { n: i.next_step + 1, when: parseTs(i.next_step_at).getTime() <= now ? tr("escalating now") : relative(i.next_step_at, now) }) : tr("none left")}</dd></div>}
              {i.resolved_at && <div><dt>{tr("Resolved")}</dt><dd>{wall(i.resolved_at)}{i.resolved_by ? ` · ${i.resolved_by}` : ""}</dd></div>}
              {(i.triage_jobs ?? []).slice(0, 1).map((t) => (
                <div key={t.id}><dt>{tr("AI triage")}</dt><dd>
                  <TriageLine t={t} now={now} />
                  {t.error && t.status !== "done" && <div className={`small ${t.status === "skipped" ? "muted" : "error"}`}>{t.error}</div>}
                  {t.model && <RunDetails t={t} />}
                </dd></div>
              ))}
              <RunTriageNow i={i} onQueued={refresh} />
              {(i.jira_issues ?? []).map((j) => (
                <div key={j.issue_key}><dt>Jira</dt><dd>
                  <a href={j.issue_url} target="_blank" rel="noreferrer">{j.issue_key}</a>
                  <span className="muted small"> · {j.closed_at ? tr("closed##jira") : tr("open##jira")}{j.pending ? ` · ${tn(j.pending, "{n} update waiting", "{n} updates waiting")}` : ""}</span>
                  {j.error && <div className="error small">{j.error}</div>}
                </dd></div>
              ))}
            </dl>
          </section>
          {a && <AlertFacts a={a} now={now} onIncident />}
        </div>
      </div>
    </div>
  );
}


/** One of several alerts, opened in place: what differs from the others on the row, and its
 *  history, timeline and labels when opened (loaded only then). */
function AlertInPlace({ alert, skip, rev, now }: { alert: Alert; skip: string[]; rev: number; now: number }) {
  const [open, setOpen] = useState(false);
  const { data, error, setData } = usePoll(() => (open ? api.getAlert(alert.id) : Promise.resolve(null)), [open, alert.id, rev], open ? 30000 : 0);
  const [markError, setMarkError] = useState<string | null>(null);
  const mark = async (ev: TimelineEvent, verdict: "right" | "wrong") => {
    setMarkError(null);
    try {
      const marks = await runbookApi.mark(ev.id, ev.marks?.mine === verdict ? null : verdict);
      setData((d) => d && { ...d, events: d.events.map((e) => (e.id === ev.id ? { ...e, marks } : e)) });
    } catch (e) {
      setMarkError((e as Error).message);
    }
  };
  return (
    <li className={open ? "open" : ""}>
      <button type="button" className="incident-alert-head" aria-expanded={open} onClick={() => setOpen(!open)}>
        <Icon name={open ? "chevron" : "chevronRight"} size={15} />
        <span className="alert-name">{alert.alertname}</span> <StatusBadge alert={alert} />
      </button>
      {alert.annotations.summary && <div className="small">{alert.annotations.summary}</div>}
      {alert.annotations.description && <div className="small muted alert-description">{alert.annotations.description}</div>}
      <Labels labels={alert.labels} skip={skip} />
      {open && (
        <div className="incident-alert-body">
          <ErrorNotice>{error || markError}</ErrorNotice>
          {data ? (
            <>
              <History history={data.history} now={now} />
              <Timeline a={data} now={now} onMark={mark} />
              <AlertLabels a={data} />
              <p className="small"><Link to={`/alerts/${alert.id}`}>{tr("Open this alert on its own")}</Link> <span className="muted">{tr("to resolve or silence only this one, or edit its runbook.")}</span></p>
            </>
          ) : !error && <p className="muted small">{tr("Loading…")}</p>}
        </div>
      )}
    </li>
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
    return <div className="reassign-open"><button type="button" className="btn-ghost btn-sm" onClick={() => setOpen(true)}><Icon name="users" size={14} />{" "}{tr("Move to another team")}</button></div>;
  }
  const own = (policies.data ?? []).filter((p) => p.team_id === teamId);
  const others = (policies.data ?? []).filter((p) => p.team_id !== teamId);
  const pickTeam = (id: string) => {
    setTeamId(id);
    const mine = (policies.data ?? []).filter((p) => p.team_id === id);
    setPolicyId((mine.find((p) => p.is_default) ?? (mine.length === 1 ? mine[0] : undefined))?.id ?? "");
  };
  const teamName = (teams.data ?? []).find((t) => t.id === teamId)?.name;
  return (
    <form className="reassign-form form-stack" onSubmit={(e) => {
      e.preventDefault();
      onSubmit({ team_id: teamId, escalation_policy_id: policyId || null, note: note.trim(), page });
    }}>
      <h4>{tr("Move to another team")}</h4>
      <div className="form-grid">
        <label>{tr("Team")}
          <select required value={teamId} onChange={(e) => pickTeam(e.target.value)}>
            <option value="">{tr("— choose —")}</option>
            {(teams.data ?? []).filter((t) => t.id !== i.team_id).map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
          </select>
        </label>
        <label>{tr("Paged by")}
          <select required value={policyId} onChange={(e) => setPolicyId(e.target.value)} disabled={!teamId}>
            <option value="">{tr("— choose —")}</option>
            {own.length > 0 && <optgroup label={teamName ? tr("Policies of {name}", { name: teamName }) : tr("The team's policies")}>{own.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</optgroup>}
            {others.length > 0 && <optgroup label={tr("Other policies")}>{others.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</optgroup>}
          </select>
        </label>
      </div>
      <label>{tr("Why (shown to the new team in the page)")}
        <input value={note} maxLength={2000} onChange={(e) => setNote(e.target.value)} placeholder={tr("replication lag — the database, not the app")} />
      </label>
      {i.status === "acknowledged" && (
        <label className="check"><input type="checkbox" checked={page} onChange={(e) => setPage(e.target.checked)} />{" "}{tr("Page the new team now (clears the acknowledgement)")}</label>
      )}
      <p className="muted small">{i.status === "acknowledged" && !page
        ? tr("Ownership moves; the incident stays acknowledged and nobody is paged.")
        : tr("The new team is paged from step 1 of that policy now. Pages still queued for the current team are cancelled.")}</p>
      <div className="detail-actions">
        <button className="btn-primary" disabled={busy || !teamId || !policyId}>{teamName ? tr("Move to {name}", { name: teamName }) : tr("Move")}</button>
        <button type="button" className="btn-ghost" onClick={() => setOpen(false)}>{tr("Cancel")}</button>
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
      <span className="muted small">{tr("Level")}</span>
      <div className="seg" role="group" aria-label={tr("Level")}>
        {list.map((l) => (
          <button key={l.name} type="button" className={`seg-btn${i.level === l.name ? " active" : ""}`}
            disabled={busy || i.level === l.name} title={`${l.severity}${l.description ? ` — ${l.description}` : ""}`}
            onClick={() => onPick(l.name)}>{l.name}</button>
        ))}
      </div>
      <span className="muted small">{i.level_manual ? tr("Set by hand — new alerts no longer change it.") : tr("Follows the alerts until you pick one.")}</span>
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
    <Collapsible icon="bell" label={tr("Add responder")}>{(close) => (
      <form onSubmit={(e) => {
        e.preventDefault();
        const [kind, id] = pick.split(":");
        onSubmit(kind === "user" ? { user_id: id, note: note.trim() } : { schedule_id: id, note: note.trim() });
        close();
      }}>
        <h4>{tr("Add a responder")}</h4>
        <label>{tr("Page")}
          <select required value={pick} onChange={(e) => setPick(e.target.value)}>
            <option value="">{tr("— choose —")}</option>
            <optgroup label={tr("Whoever is on call")}>{(schedules.data ?? []).map((s) => <option key={s.id} value={`schedule:${s.id}`}>{s.name}</option>)}</optgroup>
            <optgroup label={tr("People")}>{(users.data ?? []).filter((u) => !u.disabled).map((u) => <option key={u.id} value={`user:${u.id}`}>{u.name || u.email}</option>)}</optgroup>
          </select>
        </label>
        <label>{tr("Why (in the page)")}
          <input value={note} maxLength={2000} onChange={(e) => setNote(e.target.value)} placeholder={tr("need someone who knows the database")} />
        </label>
        <p className="muted small">{tr("Paged now by every one of their contact rules, outside the escalation policy — acknowledged or not.")}</p>
        <div className="detail-actions">
          <button className="btn-primary" disabled={busy || !pick}>{tr("Page them")}</button>
          <button type="button" className="btn-ghost" onClick={close}>{tr("Cancel")}</button>
        </div>
      </form>
    )}</Collapsible>
  );
}

function AddNote({ busy, onSubmit }: { busy: boolean; onSubmit: (text: string) => void }) {
  const [text, setText] = useState("");
  return (
    <Collapsible icon="note" label={tr("Add a note")}>{(close) => (
      <form onSubmit={(e) => { e.preventDefault(); if (text.trim()) { onSubmit(text.trim()); setText(""); close(); } }}>
        <h4>{tr("Add a note")}</h4>
        <label>{tr("Note")}
          <textarea rows={3} value={text} maxLength={4000} onChange={(e) => setText(e.target.value)}
            placeholder={tr("Goes on the timeline of every open alert — and into the Slack thread.")} />
        </label>
        <div className="detail-actions">
          <button className="btn-primary" disabled={busy || !text.trim()}>{tr("Add note")}</button>
          <button type="button" className="btn-ghost" onClick={close}>{tr("Cancel")}</button>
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
      ? <><T k="part of a burst — triaged on <a>#{merged_into_number}</a>" c={{ a: (kids) => <Link to={`/incidents/${t.merged_into_incident_id}`}>{kids}</Link> }} v={{ merged_into_number: t.merged_into_number }} />
        {t.why && <span className="muted small"> · {t.why}</span>}</>
      : <><T k="part of a burst <s>(its triage is gone)</s>" c={{ s: (kids) => <span className="muted small">{kids}</span> }} /></>;
  }
  const burst = t.burst.length > 0 && (
    <span className="muted small">{" "}{tr("· with")}{" "}{t.burst.map((b, k) => (
      <span key={b.id}>{k ? ", " : ""}<Link to={`/incidents/${b.id}`}>#{b.number}</Link></span>))}</span>
  );
  switch (t.status) {
    case "done":
      if (t.update_of_id) return <>{tr("update sent {when}: the burst grew after the first note", { when: t.finished_at ? relative(t.finished_at, now) : "" })}{burst}</>;
      return t.model
        ? <>{tr("triaged by {name} {when} — its note is on the alerts' timeline", { name: t.profile_name, when: t.finished_at ? relative(t.finished_at, now) : "" })}{burst}</>
        : <>{tr("sent to {name} {when} — its note appears in the timeline", { name: t.profile_name, when: t.finished_at ? relative(t.finished_at, now) : "" })}{burst}</>;
    case "failed": return <>{tr("failed after {attempts} tries ({profile_name})", { attempts: t.attempts, profile_name: t.profile_name })}{burst}</>;
    case "skipped": return <>{tr("skipped ({profile_name})", { profile_name: t.profile_name })}</>;
    default:
      return t.attempts
        ? <>{tr("retrying ({profile_name}, try {attempts})", { profile_name: t.profile_name, attempts: t.attempts + 1 })}{burst}</>
        : <>{parseTs(t.not_before).getTime() > now
          ? tr("queued for {name}, waiting for related incidents, sends {when}", { name: t.profile_name, when: relative(t.not_before, now) })
          : tr("queued for {name}, sending now", { name: t.profile_name })}{burst}</>;
  }
}


/** The runbooks of the incident's alerts, read-only here: they are written on the alert page,
 *  where the signature (what "the same alert" means) is on screen. Alerts without one are named,
 *  so the gap is visible on the page that is open during an incident. */
function IncidentRunbooks({ i, now }: { i: Detail; now: number }) {
  const books = i.runbooks ?? [];
  const seen = new Set(books.map((b) => b.signature));
  const missing = i.alerts.filter((a, k, all) => !seen.has(a.signature)
    && all.findIndex((x) => x.alertname === a.alertname && !seen.has(x.signature)) === k);
  if (books.length === 0 && missing.length === 0) return null;
  return (
    <section className="card pad runbook">
      <h3 className="sub">{tn(books.length, "Runbook", "Runbooks")}</h3>
      {books.map((rb) => {
        const alert = i.alerts.find((a) => a.signature === rb.signature);
        return (
          <div key={rb.signature} className="runbook-list-item">
            <strong>{rb.title}</strong>
            <div className="runbook-body">{rb.body}</div>
            <p className="muted small runbook-meta">v{rb.version} · {rb.updated_by} {relative(rb.updated_at, now)}
              {alert && <> · <Link to={`/alerts/${alert.id}#runbook`}>{tr("edit on the alert")}</Link></>}</p>
          </div>
        );
      })}
      {missing.length > 0 && (
        <p className="muted small" style={{ marginTop: books.length ? "0.75rem" : 0 }}>
          {tr("No runbook yet for")}{" "}{missing.map((a, k) => <span key={a.id}>{k ? ", " : ""}<Link to={`/alerts/${a.id}#runbook`}>{a.alertname}</Link></span>)}{tr(". Whoever fixes it can write one there.")}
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
        {t.model}{t.cost != null ? (" " + tr("· about ${amount}", { amount: t.cost.toFixed(4) })) : (" " + tr("· cost unknown"))}
        {` · ${tn(calls.length, "{n} tool call", "{n} tool calls")}`}{t.cut_short ? (" " + tr("· cut short")) : ""}
        {t.requested_by ? (" " + tr("· asked by {requested_by}", { requested_by: t.requested_by })) : ""}
      </summary>
      <ul className="triage-calls">
        {calls.map((c, k) => (
          <li key={k}>
            <Icon name={c.refused ? "ban" : c.ok ? "check" : "x"} size={12} /> <code>{c.tool}</code>{" "}
            <span className="muted">{c.refused ? tr("refused: not on the allowlist") : tr("{ms} ms", { ms: c.ms })}{c.error && !c.refused ? ` — ${c.error}` : ""}</span>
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
      setMsg(tr("queued for {profile}", { profile: r.profile }));
      onQueued();
    } catch (e) {
      setMsg((e as Error).message);
    } finally {
      setBusy(false);
    }
  };
  return (
    <div><dt></dt><dd>
      <button className="btn-ghost btn-sm" disabled={busy} onClick={run}><Icon name="sparkle" size={13} /> {(i.triage_jobs ?? []).length ? tr("Triage again") : tr("Run triage now")}</button>
      {msg && <span className="muted small"> {msg}</span>}
    </dd></div>
  );
}
