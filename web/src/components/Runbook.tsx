import { useEffect, useState } from "react";
import { runbookApi, type Runbook, type RunbookVersion, type SuggestionMarks } from "../api";
import { relative } from "../time";
import { Icon } from "./Icon";
import { ErrorNotice } from "./ui";
import { T } from "../i18n/T";
import { tr } from "../i18n";

/* Runbooks (triage.md P3): how to fix an alert, one per alert signature, written by the people
   who fix it. Shown as typed (plain text, line breaks kept): rendering markdown would mean an
   HTML sanitiser in the one place people paste commands and links. */

/** Text to open the editor with: an AI suggestion to promote (sourceEventId), or a draft
 *  assembled from earlier fix notes (sourceEventId null). */
export interface RunbookPrefill { body: string; sourceEventId: number | null }

/** The runbook card on an alert page: read it, edit it (when allowed), see its versions.
 *  `prefill` opens the editor with an AI suggestion to promote — a person saves it, or not. */
export function RunbookCard({ signature, alertname, runbook, canEdit, prefill, onSaved, now, ruleLink }: {
  signature: string; alertname: string; runbook: Runbook | null; canEdit: boolean;
  prefill: RunbookPrefill | null; onSaved: (rb: Runbook) => void; now: number;
  /** The alert rule's own runbook_url annotation (already a safe http(s) href), if any. */
  ruleLink?: string | null;
}) {
  const [editing, setEditing] = useState(false);
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [source, setSource] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [versions, setVersions] = useState<RunbookVersion[] | null>(null);

  const open = (b: string, src: number | null) => {
    setTitle(runbook?.title ?? alertname);
    setBody(b);
    setSource(src);
    setError(null);
    setEditing(true);
  };

  useEffect(() => {
    if (!prefill) return;
    // Promoting adds the suggestion BELOW what the runbook already says, never over it.
    open(runbook?.body ? `${runbook.body}\n\n${prefill.body}` : prefill.body, prefill.sourceEventId);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [prefill]);

  const save = async () => {
    setBusy(true);
    setError(null);
    try {
      const rb = await runbookApi.save(signature, { title: title.trim(), body, source_event_id: source });
      setEditing(false);
      setVersions(null);
      onSaved(rb);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  const showVersions = async () => {
    try {
      setVersions((await runbookApi.get(signature)).versions);
    } catch (e) {
      setError((e as Error).message);
    }
  };

  return (
    <section className="card pad runbook" id="runbook">
      <div className="runbook-head">
        <h3 className="sub"><Icon name="note" size={15} />{" "}{tr("Runbook")}{runbook && runbook.title !== alertname ? ` — ${runbook.title}` : ""}</h3>
        {canEdit && !editing && (
          <button className="btn-ghost btn-sm" onClick={() => open(runbook?.body ?? "", null)}>
            <Icon name={runbook ? "edit" : "plus"} size={14} /> {runbook ? tr("Edit") : tr("Write one")}
          </button>
        )}
      </div>
      {!editing && (runbook ? (
        <>
          <div className="runbook-body">{runbook.body}</div>
          <p className="muted small runbook-meta">
            v{runbook.version} · {runbook.updated_by} {relative(runbook.updated_at, now)}
            {runbook.source_event_id !== null && (" " + tr("· began as an AI suggestion"))}
            {runbook.version > 1 && versions === null && <> · <button className="link-btn" onClick={showVersions}>{tr("earlier versions")}</button></>}
          </p>
          {versions && (
            <ol className="runbook-versions">
              {versions.slice(1).map((v) => (
                <li key={v.version}>
                  <details>
                    <summary>v{v.version} · {v.edited_by} {relative(v.edited_at, now)}</summary>
                    <div className="runbook-body">{v.body}</div>
                  </details>
                </li>
              ))}
            </ol>
          )}
        </>
      ) : (
        <p className="muted small">
          {tr("No runbook for this alert yet.")} {canEdit ? tr("Write what to check and what fixes it: everyone paged for it later reads it first, and so does the AI triage agent.")
            : tr("Only its team can write one.") }
        </p>
      ))}
      {editing && (
        <form className="form-stack" onSubmit={(e) => { e.preventDefault(); save(); }}>
          {source !== null && <p className="notice">{tr("From an AI suggestion. Read it before saving — once saved it is the team's runbook, not a guess.")}</p>}
          {prefill && prefill.sourceEventId === null && !runbook && <p className="notice">{tr("A draft from what fixed this alert before. Edit it into what to check and what fixes it, then save.")}</p>}
          <label>{tr("Title")}<input maxLength={200} value={title} onChange={(e) => setTitle(e.target.value)} /></label>
          <label>{tr("What to check, what fixes it")}
            <textarea className="mono" rows={10} maxLength={20000} value={body} onChange={(e) => setBody(e.target.value)}
              placeholder={tr("1. Check …\n2. If …, then …\nLinks: dashboards, docs")} />
          </label>
          <ErrorNotice>{error}</ErrorNotice>
          <div className="detail-actions">
            <button className="btn-primary" disabled={busy || !body.trim()}>{tr("Save runbook")}</button>
            <button type="button" className="btn-ghost" onClick={() => setEditing(false)}>{tr("Cancel")}</button>
          </div>
        </form>
      )}
      {!editing && ruleLink && (
        <p className="muted small runbook-meta">
          <T k="The alert rule links its own runbook too: <a>open it</a>. This one is Shorthop's, written here by your team." c={{ a: (kids) => <a href={ruleLink} target="_blank" rel="noreferrer">{kids}</a> }} />
        </p>
      )}
      {!editing && <ErrorNotice>{error}</ErrorNotice>}
    </section>
  );
}


/** The newest AI suggestion, shown where the fix is recorded (P5): the person resolving is the
 *  one who knows whether it was right, and this is the moment they know it. */
export function SuggestionCheck({ eventId, actor, detail, marks, canMark, onMarked }: {
  eventId: number; actor: string; detail: string; marks: SuggestionMarks; canMark: boolean;
  onMarked: (m: SuggestionMarks) => void;
}) {
  const [error, setError] = useState<string | null>(null);
  const mark = async (v: "right" | "wrong") => {
    setError(null);
    try {
      onMarked(await runbookApi.mark(eventId, marks.mine === v ? null : v));
    } catch (e) {
      setError((e as Error).message);
    }
  };
  return (
    <div className="suggestion-check">
      <div className="muted small"><Icon name="sparkle" size={13} />{" "}{tr("The AI suggestion ({actor}) — was it right?", { actor })}</div>
      <div className="tl-suggestion-text suggestion-check-text">{detail}</div>
      {canMark && (
        <div className="suggestion-actions">
          {(["right", "wrong"] as const).map((v) => (
            <button key={v} type="button" className={`btn-ghost btn-sm${marks.mine === v ? " active" : ""}`}
              aria-pressed={marks.mine === v} onClick={() => mark(v)}>
              <Icon name={v === "right" ? "check" : "x"} size={13} /> {v === "right" ? tr("Right") : tr("Wrong")}{marks[v] ? ` · ${marks[v]}` : ""}
            </button>
          ))}
        </div>
      )}
      <ErrorNotice>{error}</ErrorNotice>
    </div>
  );
}

/** A first runbook draft from what people already wrote when they fixed it — facts, not a guess. */
export function draftFromFixes(fixes: { resolution_category: string | null; resolution_note: string | null; resolved_by: string | null; resolved_at: string | null }[]): string {
  const lines = fixes.filter((f) => f.resolution_note || f.resolution_category).map((f) => {
    const when = f.resolved_at ? f.resolved_at.slice(0, 10) : "";
    const what = [f.resolution_category?.replace("_", " "), f.resolution_note].filter(Boolean).join(": ");
    return `- ${what}${f.resolved_by ? ` (${f.resolved_by}${when ? `, ${when}` : ""})` : ""}`;
  });
  return (tr("What fixed it before:\n{list}\n\nWhat to check first:\n1.", { list: lines.join("\n") }) + " ");
}
