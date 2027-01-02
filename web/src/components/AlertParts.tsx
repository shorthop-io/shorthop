import { useState } from "react";
import { insightApi, RESOLUTION_CATEGORIES, type Alert, type AlertDetail as Detail, type HistoryItem, type Related, type TimelineEvent } from "../api";
import { Link, useMe, usePoll } from "../app";
import { duration, relative, wall } from "../time";
import { Icon } from "./Icon";
import { Empty, Labels } from "./ui";
import { T } from "../i18n/T";
import { tr, word } from "../i18n";

/* What is known about ONE alert, in sections. Used by the alert's own page and by the incident
   page, which shows them in place: most incidents hold a single alert, and nobody should have to
   open a second page to read what is wrong and what fixed it last time. */

export const categoryLabel = (v: string | null) =>
  RESOLUTION_CATEGORIES.find((c) => c.value === v)?.label ?? v ?? "";

const HOW: Record<string, string> = {
  source: tr("resolved by the sender"),
  timeout: tr("stopped being sent"),
  manual: tr("resolved by hand"),
};

const EVENT_ICON: Record<string, "alert" | "check" | "note" | "user" | "clock" | "sparkle"> = {
  fired: "alert", acknowledged: "user", resolved: "check", note: "note", resolution_noted: "note",
  suggestion: "sparkle",
};
// An automation's note (an AI triage summary) — never to be read as a colleague's finding.
const EVENT_LABEL: Record<string, string> = { suggestion: tr("suggestion · unverified") };

/** The sender's own words: the first thing to read. */
export function AlertSummary({ a }: { a: Pick<Alert, "annotations"> }) {
  const { summary, description } = a.annotations;
  if (!summary && !description) return null;
  return (
    <div className="card detail-summary">
      {summary && <p className="summary-line">{summary}</p>}
      {description && <p className="muted alert-description">{description}</p>}
    </div>
  );
}

/** What happened, in order. Without `onNote` there is no note box (the incident page has its own,
 *  which also reaches Slack); without `onPromote`, no "Add to runbook". */
export function Timeline({ a, now, busy = false, onMark, onPromote, onNote }: {
  a: Detail; now: number; busy?: boolean;
  onMark: (ev: TimelineEvent, verdict: "right" | "wrong") => void;
  onPromote?: (ev: TimelineEvent) => void;
  /** Resolves to whether it was saved: a note that failed stays in the box. */
  onNote?: (text: string) => Promise<boolean>;
}) {
  const { can } = useMe();
  const [comment, setComment] = useState("");
  return (
    <section className="card pad">
      <h3 className="sub">{tr("Timeline")}</h3>
      <ol className="timeline">
        {a.events.map((ev) => (
          <li key={ev.id}>
            <span className={`tl-dot tl-${ev.kind}`}><Icon name={EVENT_ICON[ev.kind] ?? "clock"} size={13} /></span>
            <div>
              <div><strong>{EVENT_LABEL[ev.kind] ?? word(ev.kind.replace("_", " "), "alert")}</strong>{ev.actor && <span className="muted"> · {ev.actor}</span>}</div>
              {ev.detail && <div className={`tl-detail${ev.kind === "suggestion" ? " tl-suggestion-text" : ""}`}>{ev.detail}</div>}
              {ev.kind === "suggestion" && ev.marks && (
                <div className="suggestion-actions">
                  {(["right", "wrong"] as const).map((v) => (
                    <button key={v} className={`btn-ghost btn-sm${ev.marks!.mine === v ? " active" : ""}`}
                      aria-pressed={ev.marks!.mine === v} disabled={!can("alerts:write")} onClick={() => onMark(ev, v)}>
                      <Icon name={v === "right" ? "check" : "x"} size={13} /> {v === "right" ? tr("Right") : tr("Wrong")}{ev.marks![v] ? ` · ${ev.marks![v]}` : ""}
                    </button>
                  ))}
                  {onPromote && a.runbook_can_edit && (
                    <button className="btn-ghost btn-sm" onClick={() => onPromote(ev)}><Icon name="note" size={13} />{" "}{tr("Add to runbook")}</button>
                  )}
                </div>
              )}
              <div className="muted small" title={ev.at}>{wall(ev.at)} · {relative(ev.at, now)}</div>
            </div>
          </li>
        ))}
      </ol>
      {onNote && can("alerts:write") && (
        <form className="note-form" onSubmit={(e) => {
          e.preventDefault();
          if (comment.trim()) onNote(comment.trim()).then((ok) => ok && setComment(""));
        }}>
          <input value={comment} maxLength={4000} placeholder={tr("Add a note — findings, links, what you tried")}
            aria-label={tr("Add a note")} onChange={(e) => setComment(e.target.value)} />
          <button className="btn-ghost" disabled={busy || !comment.trim()}>{tr("Add note")}</button>
        </form>
      )}
    </section>
  );
}

export function AlertLabels({ a }: { a: Detail }) {
  const other = Object.entries(a.annotations)
    .filter(([k]) => !["summary", "description", "runbook_url"].includes(k));
  return (
    <>
      <section className="card pad">
        <h3 className="sub">{tr("Labels")}</h3>
        <Labels labels={a.labels} highlight={a.signature_labels} ruleSet={a.rule_labels} />
        <p className="notice"><T k={"Highlighted labels form the alert's <em>signature</em> — what makes this \"the same alert\" as last time, whichever pod or instance it was on."} c={{ em: (kids) => <em>{kids}</em> }} /></p>
        {a.rule_labels && Object.keys(a.rule_labels).length > 0 && (
          <p className="notice"><T k="✎ set by a <a>label rule</a>: {list}. Not part of the signature." c={{ a: (kids) => <Link to="/label-rules">{kids}</Link> }} v={{ list: Object.entries(a.rule_labels).map(([k, r]) => `${k} (${r})`).join(", ") }} /></p>
        )}
      </section>
      {other.length > 0 && (
        <section className="card pad">
          <h3 className="sub">{tr("Annotations")}</h3>
          <dl className="kv">
            {other.map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}
          </dl>
        </section>
      )}
    </>
  );
}

/** `onIncident`: shown on its incident's page, where a link to the incident says nothing. */
export function AlertFacts({ a, now, onIncident = false }: { a: Detail; now: number; onIncident?: boolean }) {
  const resolved = a.status === "resolved";
  return (
    <section className="card pad">
      <h3 className="sub">{onIncident ? tr("Alert") : tr("Details")}</h3>
      <dl className="kv">
        <div><dt>{tr("Last received")}</dt><dd>{relative(a.last_seen_at, now)} · {a.send_count}×</dd></div>
        {!resolved && <div><dt>{tr("Expires if not re-sent")}</dt><dd>{relative(a.expires_at, now)}</dd></div>}
        {resolved && <div><dt>{tr("Resolved##alert")}</dt><dd>{wall(a.resolved_at)} · {HOW[a.resolved_how ?? ""] ?? a.resolved_how}{a.resolved_by && a.resolved_how === "manual" ? ` (${a.resolved_by})` : ""}</dd></div>}
        {onIncident
          ? <div><dt>{tr("On its own")}</dt><dd><Link to={`/alerts/${a.id}`}>{tr("open the alert")}</Link></dd></div>
          : <div><dt>{tr("Incident")}</dt><dd>{a.incident_id ? <Link to={`/incidents/${a.incident_id}`}>{tr("open the incident")}</Link> : <span className="muted">{tr("none — matched no route, nobody paged")}</span>}</dd></div>}
        {a.silenced_by.length > 0 && <div><dt>{tr("Silenced by")}</dt><dd>{a.silenced_by.map((s) => <Link key={s} to={`/silences?highlight=${s}`}>{s.slice(0, 8)}</Link>)}</dd></div>}
        <div><dt>{tr("Fingerprint")}</dt><dd><code>{a.fingerprint.slice(0, 12)}</code></dd></div>
      </dl>
    </section>
  );
}

export function History({ history, now }: { history: Detail["history"]; now: number }) {
  if (history.total === 0) {
    return (
      <section className="card pad history">
        <h3 className="sub">{tr("History")}</h3>
        <Empty icon="clock" title={tr("First time this alert has fired")}>
          {tr("When it is resolved, say what fixed it — that is what the next person sees here.")}
        </Empty>
      </section>
    );
  }
  return (
    <section className="card pad history card--subject">
      <h3 className="sub">{tr("History")}</h3>
      <p className="history-glance">
        <T n={history.total} one="Seen <b>{n}</b> time before" k="Seen <b>{n}</b> times before" c={{ b: (kids) => <strong>{kids}</strong> }} />
        {history.last_90_days !== history.total && <>{" "}{tr("· {last_90_days} in the last 90 days", { last_90_days: history.last_90_days })}</>}
        {history.last_started_at && <>{" "}{tr("· last {when}", { when: relative(history.last_started_at, now) })}</>}
      </p>
      {history.recent_fixes.length > 0 ? (
        <ul className="fix-list">
          {history.recent_fixes.map((f) => <Fix key={f.id} item={f} now={now} />)}
        </ul>
      ) : (
        <p className="muted small">{tr("Nobody recorded what fixed it the previous times.")}</p>
      )}
      <details className="history-more">
        <summary>{tr("All earlier occurrences")}</summary>
        <table>
          <thead><tr><th>{tr("Started")}</th><th>{tr("Lasted")}</th><th>{tr("How it ended")}</th></tr></thead>
          <tbody>
            {history.recent.map((o) => (
              <tr key={o.id}>
                <td><Link to={`/alerts/${o.id}`}>{wall(o.started_at)}</Link></td>
                <td>{o.resolved_at ? duration(o.started_at, o.resolved_at, now) : tr("still open")}</td>
                <td>{o.resolution_category ? categoryLabel(o.resolution_category) : HOW[o.resolved_how ?? ""] ?? "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </section>
  );
}

/** Other alerts that start within minutes of this one — the likely shared cause, or what this
 *  one is a symptom of. Shown only when there is something; it is a hint, not a section to fill. */
export function FiresWith({ signature }: { signature: string }) {
  const { data } = usePoll<Related>(() => insightApi.related(signature, 30), [signature], 300000);
  if (!data || data.related.length === 0) return null;
  return (
    <section className="card pad">
      <h3 className="sub">{tr("Usually fires with")}</h3>
      <p className="muted small">{tr("Started within 5 minutes of this alert in the last 30 days. Often one cause behind several pages.")}</p>
      <ul className="pair-list">
        {data.related.map((r) => (
          <li key={r.signature}>
            <span className="pair-names"><Link to={`/incidents?status=all&team=all&q=${encodeURIComponent(r.alertname)}`}><strong>{r.alertname}</strong></Link></span>
            <span className="pair-bar" aria-hidden><span style={{ width: `${Math.round(r.ratio * 100)}%` }} /></span>
            <span className="muted small nowrap">{tr("{n}% · {together}× together", { n: Math.round(r.ratio * 100), together: r.together })}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}

function Fix({ item, now }: { item: HistoryItem; now: number }) {
  return (
    <li>
      <div className="fix-head">
        {item.resolution_category && <span className="badge info">{categoryLabel(item.resolution_category)}</span>}
        <Link to={`/alerts/${item.id}`} className="muted small">
          {relative(item.resolved_at ?? item.started_at, now)}{item.resolved_by ? ` · ${item.resolved_by}` : ""}
        </Link>
      </div>
      {item.resolution_note && <p>{item.resolution_note}</p>}
    </li>
  );
}
