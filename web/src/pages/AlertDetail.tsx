import { useEffect, useState } from "react";
import { api, RESOLUTION_CATEGORIES, runbookApi, type AlertDetail as Detail, type TimelineEvent } from "../api";
import { Link, safeHref, useMe, useNavigate, useNow, usePoll } from "../app";
import { AlertFacts, AlertLabels, AlertSummary, categoryLabel, FiresWith, History, Timeline } from "../components/AlertParts";
import { Icon } from "../components/Icon";
import { draftFromFixes, RunbookCard, SuggestionCheck, type RunbookPrefill } from "../components/Runbook";
import { SilenceActions, SilencedNotice } from "../components/Silence";
import { ErrorNotice, SeverityBadge, StatusBadge } from "../components/ui";
import { duration, relative, wall } from "../time";
import { tr } from "../i18n";

export function AlertDetail({ id }: { id: string }) {
  const navigate = useNavigate();
  const { can } = useMe();
  const now = useNow();
  const { data, error, setData } = usePoll(() => api.getAlert(id), [id], 30000);
  const [category, setCategory] = useState("");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const [prefill, setPrefill] = useState<RunbookPrefill | null>(null);
  // ?draft=1 (from Insight's "deserve a runbook"): open the editor with what fixed it before.
  const [drafted, setDrafted] = useState(false);
  useEffect(() => {
    if (drafted || !data || data.runbook || !data.runbook_can_edit) return;
    if (new URLSearchParams(window.location.search).get("draft") !== "1") return;
    setDrafted(true);
    setPrefill({ body: draftFromFixes(data.history.recent_fixes), sourceEventId: null });
  }, [data, drafted]);

  const mark = async (ev: TimelineEvent, verdict: "right" | "wrong") => {
    setActionError(null);
    try {
      const marks = await runbookApi.mark(ev.id, ev.marks?.mine === verdict ? null : verdict);
      setData((d) => d && { ...d, events: d.events.map((e) => (e.id === ev.id ? { ...e, marks } : e)) });
    } catch (e) {
      setActionError((e as Error).message);
    }
  };

  const act = async (fn: () => Promise<Detail>, after?: () => void) => {
    setBusy(true);
    setActionError(null);
    try {
      setData(await fn());
      after?.();
      return true;
    } catch (e) {
      setActionError((e as Error).message);
      return false;
    } finally {
      setBusy(false);
    }
  };

  if (error && !data) {
    return <div className="page"><BackLink incidentId={null} /><ErrorNotice>{error}</ErrorNotice></div>;
  }
  if (!data) return <div className="page"><BackLink incidentId={null} /><p className="muted">{tr("Loading…")}</p></div>;

  const a = data;
  const resolved = a.status === "resolved";
  const runbook = safeHref(a.annotations.runbook_url);
  const source = safeHref(a.generator_url);
  const fixRecorded = Boolean(a.resolution_category || a.resolution_note);
  const promote = (ev: TimelineEvent) => {
    setPrefill({ body: ev.detail, sourceEventId: ev.id });
    document.getElementById("runbook")?.scrollIntoView({ behavior: "smooth" });
  };

  return (
    <div className="page detail-page">
      <BackLink incidentId={a.incident_id} />
      <div className="detail-head">
        <div>
          <h2>{a.alertname}</h2>
          <div className="detail-badges">
            <SeverityBadge severity={a.severity} />
            <StatusBadge alert={a} />
            <span className="muted small">
              {tr("started {when}", { when: wall(a.started_at) })} · {resolved ? tr("lasted {duration}", { duration: duration(a.started_at, a.resolved_at, now) }) : tr("firing for {duration}", { duration: duration(a.started_at, null, now) })}
            </span>
          </div>
        </div>
        <div className="detail-links">
          {runbook && <a className="btn-ghost btn-sm" href={runbook} target="_blank" rel="noreferrer"><Icon name="book" size={14} />{" "}{tr("Runbook")}</a>}
          {source && <a className="btn-ghost btn-sm" href={source} target="_blank" rel="noreferrer"><Icon name="chart" size={14} />{" "}{tr("Source")}</a>}
        </div>
      </div>

      <AlertSummary a={a} />

      <ErrorNotice>{actionError}</ErrorNotice>

      <div className="detail-grid">
        <div className="detail-col">
          {can("alerts:write") && (
            <section className="card pad">
              <h3 className="sub">{resolved ? (fixRecorded ? tr("What fixed it") : tr("Record what fixed it")) : tr("Respond")}</h3>
              {a.silence && <SilencedNotice silence={a.silence} now={now} resolved={resolved} canEnd busy={busy}
                onEnd={() => act(async () => { await api.unsilenceAlert(a.id); return api.getAlert(a.id); })} />}
              {!resolved && a.status === "firing" && (
                <div className="detail-actions">
                  <button className="btn-primary" disabled={busy} onClick={() => act(() => api.ack(a.id))}>
                    <Icon name="check" size={15} />{" "}{tr("Acknowledge")}
                  </button>
                </div>
              )}
              {!resolved && a.status === "acknowledged" && <p className="muted small">{tr("Acknowledged by {acked_by} {when}", { acked_by: a.acked_by, when: relative(a.acked_at, now) })}</p>}
              <SilenceActions busy={busy}
                label={a.silence ? tr("Silence longer") : resolved ? tr("Flapping? Silence") : tr("Silence")}
                onSilence={(minutes, comment) => act(async () => { await api.silenceAlert(a.id, minutes, comment); return api.getAlert(a.id); })}
                hint={a.silence ? undefined : tr("Silences this alert on any pod — its labels without pod and instance.")} />
              {!a.silence && (
                <p className="muted small silence-more">
                  <button type="button" className="link-btn" onClick={() => navigate(`/silences/new?alert=${encodeURIComponent(a.id)}`)}>{tr("Silence a different set of labels…")}</button>
                </p>
              )}
              {resolved && fixRecorded && (
                <p className="fix-line">
                  {a.resolution_category && <span className="badge info">{categoryLabel(a.resolution_category)}</span>}{" "}
                  {a.resolution_note}
                </p>
              )}
              <form className="resolve-form" onSubmit={(e) => {
                e.preventDefault();
                act(() => api.resolve(a.id, { category: category || undefined, note: note.trim() || undefined }),
                  () => { setNote(""); setCategory(""); });
              }}>
                <label>
                  {resolved ? tr("Category") : tr("Resolve as")}
                  <select value={category} onChange={(e) => setCategory(e.target.value)}>
                    <option value="">{tr("— choose —")}</option>
                    {RESOLUTION_CATEGORIES.map((c) => <option key={c.value} value={c.value}>{c.label}</option>)}
                  </select>
                </label>
                {(() => {
                  const sug = [...a.events].reverse().find((e) => e.kind === "suggestion" && e.marks);
                  return sug && (
                    <SuggestionCheck eventId={sug.id} actor={sug.actor} detail={sug.detail} marks={sug.marks!}
                      canMark={can("alerts:write")} onMarked={(m) => setData((d) => d && { ...d, events: d.events.map((e) => (e.id === sug.id ? { ...e, marks: m } : e)) })} />
                  );
                })()}
                <label>
                  {tr("What fixed it?")}
                  <textarea rows={3} value={note} maxLength={4000} onChange={(e) => setNote(e.target.value)}
                    placeholder={tr("The next person paged for this alert reads this.")} />
                </label>
                <div>
                  <button className="btn-primary" disabled={busy || (resolved && !category && !note.trim())}>
                    {resolved ? (fixRecorded ? tr("Update the fix") : tr("Save the fix")) : tr("Resolve")}
                  </button>
                </div>
                {!resolved && <p className="notice">{tr("If the condition is still true, the sender fires it again as a new occurrence.")}</p>}
              </form>
            </section>
          )}

          <RunbookCard signature={a.signature} alertname={a.alertname} runbook={a.runbook} canEdit={a.runbook_can_edit}
            prefill={prefill} now={now} ruleLink={runbook}
            onSaved={(rb) => { setPrefill(null); setData((d) => d && { ...d, runbook: rb }); }} />
          <History history={a.history} now={now} />
          <FiresWith signature={a.signature} />

          <Timeline a={a} now={now} onMark={mark} onPromote={promote} onNote={(text) => act(() => api.note(a.id, text))} busy={busy} />
        </div>

        <div className="detail-col">
          <AlertLabels a={a} />
          <AlertFacts a={a} now={now} />
        </div>
      </div>
    </div>
  );
}

/** Back to the incident this alert paged as; an alert that paged nobody goes back to those. */
function BackLink({ incidentId }: { incidentId: string | null }) {
  return incidentId
    ? <Link to={`/incidents/${incidentId}`} className="back-link"><Icon name="chevronLeft" size={15} />{" "}{tr("Its incident")}</Link>
    : <Link to="/incidents?status=unpaged" className="back-link"><Icon name="chevronLeft" size={15} />{" "}{tr("Not paged")}</Link>;
}
