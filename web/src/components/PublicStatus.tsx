import { useState } from "react";
import {
  statusApi, type EventState, type PublicImpact, type StatusEvent, type StatusPage,
} from "../api";
import { copyText, Link, useMe, usePoll } from "../app";
import { parseTs, relative } from "../time";
import { Icon } from "./Icon";
import { ErrorNotice, Field } from "./ui";
import { T } from "../i18n/T";
import { language, LANGUAGES, locale, tn, tr } from "../i18n";

/** What customers are told (M7 step 2). Everything typed here is public as written, so nothing is
 *  ever filled in from an alert or an incident. */

const PHASES: { value: EventState; label: string }[] = [
  { value: "investigating", label: tr("Investigating") },
  { value: "identified", label: tr("Identified") },
  { value: "monitoring", label: tr("Monitoring") },
  { value: "resolved", label: tr("Resolved") },
];
const IMPACTS: { value: PublicImpact; label: string }[] = [
  { value: "down", label: tr("Down") },
  { value: "degraded", label: tr("Degraded") },
  { value: "none", label: tr("Working normally") },
];
const label = <T extends string>(list: { value: T; label: string }[], v: T) => list.find((x) => x.value === v)?.label ?? v;

function Select<T extends string>({ name, hint, value, options, onChange }: {
  name: string; hint?: string; value: T; options: { value: T; label: string }[]; onChange: (v: T) => void;
}) {
  return (
    <Field label={name} hint={hint}>
      <select value={value} onChange={(e) => onChange(e.target.value as T)}>
        {options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
      </select>
    </Field>
  );
}

/** Which language customers read the page in, when it is not the one the writer is reading. */
const writeIn = (page: StatusPage) => page.language === language() ? undefined
  : tr("The page is in {language}.", { language: LANGUAGES.find((l) => l.code === page.language)?.name ?? page.language });

function useSave(onDone: () => void) {
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const save = async (fn: () => Promise<unknown>) => {
    setError(null);
    setBusy(true);
    try { await fn(); onDone(); } catch (e) { setError((e as Error).message); setBusy(false); }
  };
  return { error, busy, save };
}

function Affected({ page, value, onChange }: { page: StatusPage; value: string[]; onChange: (ids: string[]) => void }) {
  return (
    <fieldset className="st-affected">
      <legend>{tr("Affected")}</legend>
      {page.components.map((c) => (
        <label key={c.id} className="check">
          <input type="checkbox" checked={value.includes(c.id)}
            onChange={(e) => onChange(e.target.checked ? [...value, c.id] : value.filter((x) => x !== c.id))} /> {c.name}
        </label>
      ))}
    </fieldset>
  );
}

/** A new event (no `event`), or the title, impact and components of one already posted. */
export function EventForm({ pages, event, incidentId, onDone, onCancel }: {
  pages: StatusPage[]; event?: StatusEvent; incidentId?: string; onDone: () => void; onCancel: () => void;
}) {
  const [pageId, setPageId] = useState(event?.page_id ?? pages[0].id);
  const [title, setTitle] = useState(event?.title ?? "");
  const [impact, setImpact] = useState<PublicImpact>(event?.impact ?? "down");
  const [ids, setIds] = useState<string[]>(event?.component_ids ?? []);
  const [state, setState] = useState<EventState>("investigating");
  const [text, setText] = useState("");
  const { error, busy, save } = useSave(onDone);
  const page = pages.find((p) => p.id === pageId) ?? pages[0];
  const ready = title.trim() && (event || text.trim()) && (ids.length > 0 || impact === "none");

  return (
    <form className="form-stack" onSubmit={(e) => {
      e.preventDefault();
      const body = { title, impact, component_ids: ids };
      void save(() => event ? statusApi.updateEvent(event.id, body)
        : statusApi.createEvent(page.id, { ...body, state, text, incident_id: incidentId ?? null }));
    }}>
      {!event && <p className="notice notice--icon"><Icon name="eye" size={15} /><span>{tr("Anyone can read this on the public page. Do not name servers, people or other customers.")}</span></p>}
      {!event && pages.length > 1 && (
        <Select name={tr("Page##status")} value={pageId} options={pages.map((p) => ({ value: p.id, label: p.name }))} onChange={(v) => { setPageId(v); setIds([]); }} />
      )}
      <Field label={tr("Title")}><input required maxLength={200} value={title} onChange={(e) => setTitle(e.target.value)} placeholder={tr("Card payments are failing")} /></Field>
      <Affected page={page} value={ids} onChange={setIds} />
      <div className="form-grid">
        <Select name={tr("They are")} value={impact} options={IMPACTS} onChange={setImpact} />
        {!event && <Select name={tr("Stage")} value={state} options={PHASES} onChange={setState} />}
      </div>
      {!event && (
        <Field label={tr("What to tell customers")} hint={writeIn(page)}><textarea required rows={4} maxLength={4000} value={text} onChange={(e) => setText(e.target.value)}
          placeholder={tr("What they notice, what still works, and when you will say more.")} /></Field>
      )}
      <ErrorNotice>{error}</ErrorNotice>
      <div className="detail-actions">
        <button className="btn-primary" disabled={busy || !ready}>{event ? tr("Save") : tr("Publish update")}</button>
        <button type="button" className="btn-ghost" onClick={onCancel}>{tr("Cancel")}</button>
      </div>
    </form>
  );
}

function UpdateForm({ page, event, onDone, onCancel }: { page: StatusPage; event: StatusEvent; onDone: () => void; onCancel: () => void }) {
  const [state, setState] = useState<EventState>(event.state);
  const [impact, setImpact] = useState<PublicImpact>(event.impact);
  const [text, setText] = useState("");
  const { error, busy, save } = useSave(onDone);
  return (
    <form className="form-stack" onSubmit={(e) => {
      e.preventDefault();
      void save(() => statusApi.postUpdate(event.id, { state, text, impact: state === "resolved" ? null : impact }));
    }}>
      <div className="form-grid">
        <Select name={tr("Stage")} value={state} options={PHASES} onChange={setState} />
        {state !== "resolved" && event.component_ids.length > 0 && <Select name={tr("Affected components are")} value={impact} options={IMPACTS} onChange={setImpact} />}
      </div>
      <Field label={tr("What to tell customers")} hint={writeIn(page)}><textarea required autoFocus rows={3} maxLength={4000} value={text} onChange={(e) => setText(e.target.value)} /></Field>
      <ErrorNotice>{error}</ErrorNotice>
      <div className="detail-actions">
        <button className="btn-primary" disabled={busy || !text.trim()}>{tr("Publish update")}</button>
        <button type="button" className="btn-ghost" onClick={onCancel}>{tr("Cancel")}</button>
      </div>
    </form>
  );
}

function TextForm({ id, text: was, onDone, onCancel }: { id: string; text: string; onDone: () => void; onCancel: () => void }) {
  const [text, setText] = useState(was);
  const { error, busy, save } = useSave(onDone);
  return (
    <form className="form-stack" onSubmit={(e) => { e.preventDefault(); void save(() => statusApi.editUpdate(id, text)); }}>
      <Field label={tr("Text")}><textarea required autoFocus rows={3} maxLength={4000} value={text} onChange={(e) => setText(e.target.value)} /></Field>
      <ErrorNotice>{error}</ErrorNotice>
      <div className="detail-actions">
        <button className="btn-primary" disabled={busy || !text.trim()}>{tr("Save text")}</button>
        <button type="button" className="btn-ghost" onClick={onCancel}>{tr("Cancel")}</button>
      </div>
    </form>
  );
}

/** One event with its updates, and everything that can be done to it. */
export function EventCard({ page, event: e, now, refresh }: { page: StatusPage; event: StatusEvent; now: number; refresh: () => void }) {
  const { can } = useMe();
  const post = can("status:publish");
  const [open, setOpen] = useState<"post" | "edit" | string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const close = () => setOpen(null);
  const done = () => { close(); refresh(); };
  const act = async (question: string, fn: () => Promise<unknown>) => {
    if (!window.confirm(question)) return;
    setError(null);
    try { await fn(); refresh(); } catch (x) { setError((x as Error).message); }
  };
  const names = page.components.filter((c) => e.component_ids.includes(c.id)).map((c) => c.name).join(", ");
  const over = e.incidents.length > 0 && e.incidents.every((i) => i.status === "resolved");
  const tone = e.ended_at ? "neutral" : e.impact === "down" ? "danger" : e.impact === "degraded" ? "warn" : "info";

  return (
    <article className="st-event">
      <div className="st-event-head">
        <div>
          <div className="st-name"><span className={`badge ${tone}`}>{label(PHASES, e.state)}</span> {e.title}</div>
          <div className="small muted">
            {names && <>{names}{!e.ended_at && <>: {label(IMPACTS, e.impact).toLowerCase()}</>}. </>}
            {tr("Started {when}", { when: relative(e.started_at, now) })}
            {e.incidents.map((i) => <span key={i.id}>. <Link to={`/incidents/${i.id}`}>{tr("Incident #{number}", { number: i.number })}</Link></span>)}
          </div>
        </div>
        {post && (
          <div className="row-actions">
            <button className={e.ended_at ? "btn-ghost btn-sm" : "btn-primary btn-sm"} onClick={() => setOpen("post")}>{e.ended_at ? tr("Add update") : tr("Post update")}</button>
            <button className="btn-ghost btn-sm" onClick={() => setOpen("edit")}><Icon name="edit" size={14} />{" "}{tr("Edit")}</button>
            <button className="btn-ghost btn-sm btn-danger" aria-label={tr("Delete {title}", { title: e.title })}
              onClick={() => void act(tr("Delete \"{title}\" and all its updates, also from the public page?", { title: e.title }), () => statusApi.deleteEvent(e.id))}><Icon name="trash" size={14} /></button>
          </div>
        )}
      </div>
      {!e.ended_at && over && (
        <p className="notice notice--warn notice--icon"><Icon name="alert" size={15} />
          <span>{tn(e.incidents.length, "Its incident is resolved, but customers still read \"{state}\". Post an update when it is over for them too.", "Its incidents are resolved, but customers still read \"{state}\". Post an update when it is over for them too.", { state: label(PHASES, e.state) })}</span></p>
      )}
      <ErrorNotice>{error}</ErrorNotice>
      {open === "post" && <UpdateForm page={page} event={e} onDone={done} onCancel={close} />}
      {open === "edit" && <EventForm pages={[page]} event={e} onDone={done} onCancel={close} />}
      <ol className="st-updates">
        {[...e.updates].reverse().map((u) => (
          <li key={u.id}>
            {open === u.id ? <TextForm id={u.id} text={u.text} onDone={done} onCancel={close} /> : (
              <>
                <div className="small muted"><T k="<b>{stage}</b> <s>{when}</s>, by {author}" c={{ b: (kids) => <strong>{kids}</strong>, s: (kids) => <span title={parseTs(u.at).toLocaleString(locale())}>{kids}</span> }} v={{ stage: label(PHASES, u.state), when: relative(u.at, now), author: u.author }} />
                  {post && (
                    <span className="row-actions">
                      <button className="btn-ghost btn-sm" aria-label={tr("Edit this update")} onClick={() => setOpen(u.id)}><Icon name="edit" size={13} /></button>
                      {e.updates.length > 1 && <button className="btn-ghost btn-sm btn-danger" aria-label={tr("Delete this update")}
                        onClick={() => void act(tr("Delete this update from the public page?"), () => statusApi.deleteUpdate(u.id))}><Icon name="trash" size={13} /></button>}
                    </span>
                  )}
                </div>
                <p className="st-text">{u.text}</p>
              </>
            )}
          </li>
        ))}
      </ol>
    </article>
  );
}

/** An address made from the page's name; a suggestion only. */
export const toSlug = (name: string) => name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 40).replace(/-$/, "");
const bare = (url: string) => url.replace("https://", "");

/** The last part of the address, with the whole link under it as it is typed. */
export function AddressField({ host, value, hint, autoFocus, onChange }: {
  host: string | null; value: string; hint?: string; autoFocus?: boolean; onChange: (v: string) => void;
}) {
  return (
    <div>
      <Field label={tr("Public address")} hint={hint ?? tr("3 to 40 lower-case letters, digits and dashes. The first customer to use an address gets it.")}>
        <input required autoFocus={autoFocus} minLength={3} maxLength={40} pattern="[a-z0-9][a-z0-9\-]*[a-z0-9]" value={value}
          onChange={(e) => onChange(e.target.value.toLowerCase())} placeholder="acme" />
      </Field>
      {host && <p className="small st-preview"><T k="Customers will open <b>{host}/{value}</b>" c={{ b: (kids) => <strong>{kids}</strong> }} v={{ host: bare(host), value: value || "…" }} /></p>}
    </div>
  );
}

/** Whether the page is public, where, and whether the newest version is out. */
export function Publication({ page, host, manage, refresh }: { page: StatusPage; host: string | null; manage: boolean; refresh: () => void }) {
  const [editing, setEditing] = useState(false);
  const [slug, setSlug] = useState(page.slug ?? toSlug(page.name));
  const [copied, setCopied] = useState(false);
  const { error, busy, save } = useSave(() => { setEditing(false); refresh(); });
  const [failed, setFailed] = useState<string | null>(null);
  const withdraw = async () => {
    if (!window.confirm(tr("Take the public page of \"{name}\" down? Visitors will find nothing at its address.", { name: page.name }))) return;
    setFailed(null);
    try { await statusApi.withdraw(page.id); refresh(); } catch (e) { setFailed((e as Error).message); }
  };
  if (!page.published && !page.withdrawing && !manage) return null;
  const empty = page.components.length === 0;
  const planned = host && page.slug ? `${bare(host)}/${page.slug}` : null;

  return (
    <div className="st-public">
      <div className="st-event-head">
        <div>
          {page.published ? (
            <>
              <div className="st-address"><Icon name="link" size={15} /> <span>{tr("Public page:")}</span> {page.public_url
                ? <a href={page.public_url} target="_blank" rel="noreferrer">{bare(page.public_url)}</a>
                : <strong>{planned ?? page.slug}</strong>}</div>
              {page.sending && !page.send_error && <div className="small muted">{tr("Sending the newest version…")}</div>}
            </>
          ) : page.withdrawing ? <span className="small">{tr("Taking the public page down…")}</span> : (
            <span className="small muted">{tr("Not public: only people signed in here can see this page.")}
              {planned && <>{" "}<T k="Its address will be <b>{planned}</b>." c={{ b: (kids) => <strong>{kids}</strong> }} v={{ planned }} /></>}
              {empty && (" " + tr("Add a component, then you can make it public."))}</span>
          )}
        </div>
        {!editing && (
          <div className="row-actions">
            {page.published && page.public_url && <button className="btn-ghost btn-sm" onClick={async () => setCopied(await copyText(page.public_url!))}><Icon name={copied ? "check" : "clipboard"} size={14} /> {copied ? tr("Copied") : tr("Copy link")}</button>}
            {manage && (page.published || !empty) && <button className={page.published ? "btn-ghost btn-sm" : "btn-primary btn-sm"} onClick={() => setEditing(true)}>{page.published ? tr("Change address") : tr("Make public")}</button>}
            {manage && page.published && <button className="btn-ghost btn-sm btn-danger" onClick={() => void withdraw()}>{tr("Take down")}</button>}
          </div>
        )}
      </div>
      {page.send_error && <p className="notice notice--warn notice--icon"><Icon name="alert" size={15} /><span>{tr(page.withdrawing ? "The page is still public: {error}. Trying again automatically." : "The newest version is not public yet: {error}. Trying again automatically.", { error: page.send_error })}</span></p>}
      <ErrorNotice>{failed}</ErrorNotice>
      {editing && (
        <form className="form-stack" onSubmit={(e) => { e.preventDefault(); void save(() => statusApi.publish(page.id, slug)); }}>
          <AddressField host={host} value={slug} autoFocus hint={page.published ? tr("Links to the old address stop working.") : undefined} onChange={setSlug} />
          {!page.published && <p className="muted small">{tr("Everyone will see the page name, the components with their groups, and the updates you post. What Shorthop sees, your alerts and who wrote an update stay here.")}</p>}
          <ErrorNotice>{error}</ErrorNotice>
          <div className="detail-actions">
            <button className="btn-primary" disabled={busy}>{page.published ? tr("Change address") : tr("Make public")}</button>
            <button type="button" className="btn-ghost" onClick={() => setEditing(false)}>{tr("Cancel")}</button>
          </div>
        </form>
      )}
    </div>
  );
}

/** The events of a page: open ones in full, the rest behind a fold. */
export function PublicEvents({ page, now, refresh }: { page: StatusPage; now: number; refresh: () => void }) {
  const { can } = useMe();
  const [adding, setAdding] = useState(false);
  const open = page.events.filter((e) => !e.ended_at), past = page.events.filter((e) => e.ended_at);
  if (!page.published && page.events.length === 0) return null;
  const card = (e: StatusEvent) => <EventCard key={e.id} page={page} event={e} now={now} refresh={refresh} />;
  return (
    <div className="st-public">
      <div className="st-event-head">
        <h4 className="sub">{tr("Told to customers")}</h4>
        {page.published && can("status:publish") && !adding && <button className="btn-ghost btn-sm" onClick={() => setAdding(true)}><Icon name="plus" size={14} />{" "}{tr("New update")}</button>}
      </div>
      {adding && <EventForm pages={[page]} onDone={() => { setAdding(false); refresh(); }} onCancel={() => setAdding(false)} />}
      {open.length === 0 && !adding && <p className="muted small">{tr("Nothing open. Customers read that every component works.")}</p>}
      {open.map(card)}
      {past.length > 0 && <details><summary className="small">{tr("Ended in the last 90 days ({n})", { n: past.length })}</summary>{past.map(card)}</details>}
    </div>
  );
}

/** On an incident: what customers have been told about it, and a way to tell them. */
export function IncidentPublic({ incidentId, now }: { incidentId: string; now: number }) {
  const { can } = useMe();
  const events = usePoll(() => statusApi.eventsFor(incidentId), [incidentId], 15000);
  const view = usePoll(() => statusApi.view(), [], 60000);
  const [adding, setAdding] = useState(false);
  const pages = (view.data?.pages ?? []).filter((p) => p.published);
  const about = events.data ?? [];
  const refresh = () => { events.refresh(); view.refresh(); };
  const mayPost = can("status:publish") && pages.length > 0;
  if (about.length === 0 && !mayPost) return null;
  return (
    <section className="card pad">
      <div className="st-event-head">
        <h3 className="sub">{tr("Status page")}</h3>
        {mayPost && !adding && <button className="btn-ghost btn-sm" onClick={() => setAdding(true)}><Icon name="plus" size={14} />{" "}{tr("Tell customers")}</button>}
      </div>
      {about.length === 0 && !adding && <p className="muted small">{tr("Customers have not been told about this incident.")}</p>}
      {adding && <EventForm pages={pages} incidentId={incidentId} onDone={() => { setAdding(false); refresh(); }} onCancel={() => setAdding(false)} />}
      {about.map((e) => {
        const page = view.data?.pages.find((p) => p.id === e.page_id);
        return page && <EventCard key={e.id} page={page} event={e} now={now} refresh={refresh} />;
      })}
    </section>
  );
}
