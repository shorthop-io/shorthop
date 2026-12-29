import { useEffect, useState } from "react";
import {
  api, statusApi, type Matcher, type ObservedState, type StatusComponent, type StatusPage, type StatusSourceIn,
} from "../api";
import { Link, useMe, useNow, usePoll } from "../app";
import { Icon } from "../components/Icon";
import { blankMatcher, MatcherEditor, matcherText, usable } from "../components/MatcherEditor";
import { AddressField, PublicEvents, Publication, toSlug } from "../components/PublicStatus";
import { Empty, ErrorNotice, Field } from "../components/ui";
import { duration, parseTs } from "../time";

/** What Shorthop sees, per component — inside only — next to what a person has told customers
 *  (components/PublicStatus.tsx). The two are never the same thing: where they differ, say so. */
const STATE: Record<ObservedState, { tone: string; label: string }> = {
  down: { tone: "danger", label: "Down" },
  degraded: { tone: "warn", label: "Degraded" },
  unknown: { tone: "neutral", label: "Unknown" },
  operational: { tone: "ok", label: "Operational" },
};

function StateBadge({ state }: { state: ObservedState }) {
  return <span className={`badge ${STATE[state].tone}`}>{STATE[state].label}</span>;
}

/** Components in the order they are shown: groups by their first component, and inside each
 *  group by position. Ungrouped components are a group of their own. */
function grouped(components: StatusComponent[]): [string, StatusComponent[]][] {
  const out = new Map<string, StatusComponent[]>();
  for (const c of components) out.set(c.group, [...(out.get(c.group) ?? []), c]);
  return [...out];
}

function swap<T>(list: T[], i: number, j: number): T[] {
  const out = [...list];
  [out[i], out[j]] = [out[j], out[i]];
  return out;
}

export function Status() {
  const { can } = useMe();
  const { data, error, refresh } = usePoll(() => statusApi.view(), [], 15000);
  const [naming, setNaming] = useState(false);
  // Where pages are hosted, asked once: it goes to the relay, and the page must not wait for it.
  const [host, setHost] = useState<string | null>(null);
  useEffect(() => { statusApi.hosting().then((r) => setHost(r.url)).catch(() => setHost(null)); }, []);
  const manage = can("config:write");
  const pages = data?.pages ?? [];

  return (
    <div className="page">
      <div className="section-head">
        <h2>Status</h2>
        {manage && !naming && <button className="btn-primary" onClick={() => setNaming(true)}><Icon name="plus" size={15} /> New page</button>}
      </div>
      <p className="glance">What Shorthop sees right now, per part of your service, worked out from alerts and Watch checks. Customers never see this: a public page says only what a person posts.</p>
      <ErrorNotice>{error}</ErrorNotice>
      {data && data.silent_integrations.length > 0 && (
        <p className="notice notice--warn notice--icon"><Icon name="alert" size={15} />
          <span>Alerts are not arriving from {data.silent_integrations.join(", ")}. A component that relies on them can be broken and still read as operational.</span></p>
      )}
      {naming && <PageName host={host} onDone={() => { setNaming(false); refresh(); }} onCancel={() => setNaming(false)} />}
      {data && pages.length === 0 && !naming && (
        <Empty icon="layers" title="No status pages yet">A page is a set of components your customers would recognise, such as Checkout, Login or Search. Start with one page.</Empty>
      )}
      {pages.map((p) => <PageCard key={p.id} page={p} pages={pages} host={host} manage={manage} refresh={refresh} />)}
    </div>
  );
}

function PageName({ page, host, onDone, onCancel }: { page?: StatusPage; host?: string | null; onDone: () => void; onCancel: () => void }) {
  const [name, setName] = useState(page?.name ?? "");
  const [typed, setTyped] = useState<string | null>(null);   // follows the name until somebody types one
  const slug = typed ?? toSlug(name);
  const [error, setError] = useState<string | null>(null);
  const save = async () => {
    setError(null);
    try {
      if (page) await statusApi.renamePage(page.id, name);
      else await statusApi.createPage(name, host ? slug : null);
      onDone();
    } catch (e) { setError((e as Error).message); }
  };
  return (
    <form className={page ? "st-edit form-stack" : "card pad form-stack narrow"} onSubmit={(e) => { e.preventDefault(); void save(); }}>
      <Field label="Page name" hint={page ? undefined : "The heading customers see."}><input required autoFocus maxLength={120} value={name} onChange={(e) => setName(e.target.value)} placeholder="Web shop" /></Field>
      {!page && host && <AddressField host={host} value={slug} onChange={setTyped} />}
      {!page && host && <p className="muted small">Nothing is public yet: add your components first, then choose Make public.</p>}
      <ErrorNotice>{error}</ErrorNotice>
      <div className="detail-actions">
        <button className="btn-primary" disabled={!name.trim()}>{page ? "Rename page" : "Create page"}</button>
        <button type="button" className="btn-ghost" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  );
}

function PageCard({ page, pages, host, manage, refresh }: {
  page: StatusPage; pages: StatusPage[]; host: string | null; manage: boolean; refresh: () => void;
}) {
  const now = useNow();
  const [editing, setEditing] = useState<string | "new" | "name" | null>(null);
  const [error, setError] = useState<string | null>(null);
  const groups = grouped(page.components);
  const done = () => { setEditing(null); refresh(); };

  const act = async (fn: () => Promise<unknown>) => {
    setError(null);
    try { await fn(); refresh(); } catch (e) { setError((e as Error).message); }
  };
  const reorder = (next: [string, StatusComponent[]][]) =>
    act(() => statusApi.order(page.id, next.flatMap(([, cs]) => cs.map((c) => c.id))));
  const removePage = () => {
    const n = page.components.length;
    if (window.confirm(`Delete the page "${page.name}"${n ? ` and its ${n} component${n === 1 ? "" : "s"}` : ""}?`)) void act(() => statusApi.deletePage(page.id));
  };
  const remove = (c: StatusComponent) => {
    if (window.confirm(`Delete the component "${c.name}"?`)) void act(() => statusApi.deleteComponent(c.id));
  };

  return (
    <section className="card st-page">
      <div className="st-head">
        <div className="st-title"><h3>{page.name}</h3>{page.state && <StateBadge state={page.state} />}</div>
        {manage && (
          <div className="row-actions">
            <button className="btn-ghost btn-sm" onClick={() => setEditing("new")}><Icon name="plus" size={14} /> Add component</button>
            <button className="btn-ghost btn-sm" onClick={() => setEditing("name")}><Icon name="edit" size={14} /> Rename</button>
            <button className="btn-ghost btn-sm btn-danger" aria-label={`Delete page ${page.name}`} onClick={removePage}><Icon name="trash" size={14} /></button>
          </div>
        )}
      </div>
      {error && <div className="st-edit"><ErrorNotice>{error}</ErrorNotice></div>}
      {editing === "name" && <PageName page={page} onDone={done} onCancel={() => setEditing(null)} />}
      <Publication page={page} host={host} manage={manage} refresh={refresh} />
      <PublicEvents page={page} now={now} refresh={refresh} />
      {page.components.length === 0 && editing !== "new" && <p className="st-empty muted small">No components yet.</p>}

      {groups.map(([group, components], gi) => (
        <div key={group}>
          {(group || groups.length > 1) && (
            <h4 className="st-group">{group || "Other"}
              {manage && groups.length > 1 && (
                <span className="row-actions">
                  <button className="btn-ghost btn-sm" aria-label={`Move group ${group || "Other"} up`} disabled={gi === 0} onClick={() => reorder(swap(groups, gi, gi - 1))}><Icon name="arrowUp" size={14} /></button>
                  <button className="btn-ghost btn-sm" aria-label={`Move group ${group || "Other"} down`} disabled={gi === groups.length - 1} onClick={() => reorder(swap(groups, gi, gi + 1))}><Icon name="arrowDown" size={14} /></button>
                </span>
              )}
            </h4>
          )}
          <ul className="st-list">
            {components.map((c, i) => {
              if (editing === c.id) return <li key={c.id}><ComponentForm page={page} pages={pages} component={c} onDone={done} onCancel={() => setEditing(null)} /></li>;
              const move = (j: number) => reorder(groups.map(([g, cs], k) => [g, k === gi ? swap(cs, i, j) : cs]));
              return (
                <li key={c.id} className="st-row">
                  <StateBadge state={c.state} />
                  <div>
                    <div className="st-name">{c.name}{c.since && <span className="st-since" title={`since ${parseTs(c.since).toLocaleString()}`}>for {duration(c.since, null, now)}</span>}</div>
                    {c.differs && c.public_state && <p className="st-differs"><Icon name="alert" size={13} /> The public page says {STATE[c.public_state].label.toLowerCase()}.</p>}
                    {c.why.length > 0 && (
                      <ul className="st-why">
                        {c.why.map((w, k) => <li key={k}>{w.alert_id ? <Link to={`/alerts/${w.alert_id}`}>{w.text}</Link> : w.text}</li>)}
                      </ul>
                    )}
                    <div className="st-sources">
                      {c.sources.map((s) => (
                        <span key={s.id}>
                          {s.kind === "watch" ? <><Icon name="eye" size={13} /> {s.watch_name ?? "Watch check"}</>
                            : <><Icon name="bell" size={13} /> {s.matchers.map((m, k) => <code key={k} className="matcher">{matcherText(m)}</code>)}</>}
                          {s.impact !== "auto" && <> → {STATE[s.impact].label.toLowerCase()}</>}
                        </span>
                      ))}
                    </div>
                  </div>
                  {manage && (
                    <div className="row-actions">
                      <button className="btn-ghost btn-sm" aria-label={`Move ${c.name} up`} disabled={i === 0} onClick={() => move(i - 1)}><Icon name="arrowUp" size={14} /></button>
                      <button className="btn-ghost btn-sm" aria-label={`Move ${c.name} down`} disabled={i === components.length - 1} onClick={() => move(i + 1)}><Icon name="arrowDown" size={14} /></button>
                      <button className="btn-ghost btn-sm" onClick={() => setEditing(c.id)}><Icon name="edit" size={14} /> Edit</button>
                      <button className="btn-ghost btn-sm btn-danger" aria-label={`Delete ${c.name}`} onClick={() => remove(c)}><Icon name="trash" size={14} /></button>
                    </div>
                  )}
                </li>
              );
            })}
          </ul>
        </div>
      ))}
      {editing === "new" && <ComponentForm page={page} pages={pages} onDone={done} onCancel={() => setEditing(null)} />}
    </section>
  );
}

const alertSource = (): StatusSourceIn => ({ kind: "alerts", impact: "auto", matchers: [blankMatcher()], watch_check_id: null });

function ComponentForm({ page, pages, component, onDone, onCancel }: {
  page: StatusPage; pages: StatusPage[]; component?: StatusComponent; onDone: () => void; onCancel: () => void;
}) {
  const [name, setName] = useState(component?.name ?? "");
  const [group, setGroup] = useState(component?.group ?? "");
  const [pageId, setPageId] = useState(page.id);
  const [sources, setSources] = useState<StatusSourceIn[]>(component
    ? component.sources.map(({ kind, impact, matchers, watch_check_id }) => ({ kind, impact, matchers, watch_check_id }))
    : [alertSource()]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const watch = usePoll(() => api.listWatchChecks(), []);
  const update = (i: number, patch: Partial<StatusSourceIn>) =>
    setSources(sources.map((s, j) => (j === i ? { ...s, ...patch } : s)));
  const groups = [...new Set(page.components.map((c) => c.group).filter(Boolean))];

  const save = async () => {
    setError(null);
    setBusy(true);
    const body = { name, group, page_id: pageId,
      sources: sources.map((s) => ({ ...s, matchers: s.kind === "alerts" ? usable(s.matchers) : [] })) };
    try {
      if (component) await statusApi.updateComponent(component.id, body);
      else await statusApi.createComponent(page.id, body);
      onDone();
    } catch (e) { setError((e as Error).message); setBusy(false); }
  };

  return (
    <form className="st-edit form-stack" onSubmit={(e) => { e.preventDefault(); void save(); }}>
      <h3 className="sub">{component ? `Edit ${component.name}` : "New component"}</h3>
      <div className="form-grid">
        <Field label="Name"><input required maxLength={120} value={name} onChange={(e) => setName(e.target.value)} placeholder="Payments" /></Field>
        <Field label="Group" hint="Optional heading to list it under.">
          <input maxLength={120} list={`st-groups-${page.id}`} value={group} onChange={(e) => setGroup(e.target.value)} placeholder="Checkout" />
          <datalist id={`st-groups-${page.id}`}>{groups.map((g) => <option key={g} value={g} />)}</datalist>
        </Field>
        {component && pages.length > 1 && (
          <Field label="Page"><select value={pageId} onChange={(e) => setPageId(e.target.value)}>
            {pages.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
          </select></Field>
        )}
      </div>
      {sources.length === 0 && <p className="muted small">Without a source the state stays unknown.</p>}
      {sources.map((s, i) => (
        <fieldset key={i}>
          <legend>{s.kind === "alerts" ? "Failing while alerts match" : "Failing while a Watch check is down"}</legend>
          {s.kind === "alerts"
            ? <AlertSource value={s.matchers} onChange={(matchers) => update(i, { matchers })} />
            : (
              <Field label="Watch check" hint={watch.error ?? (watch.data?.checks.length === 0 ? "No checks yet. Create one under Integrations → Shorthop Watch." : undefined)}>
                <select required value={s.watch_check_id ?? ""} onChange={(e) => update(i, { watch_check_id: e.target.value || null })}>
                  <option value="">Choose…</option>
                  {(watch.data?.checks ?? []).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                  {s.watch_check_id && !watch.data?.checks.some((c) => c.id === s.watch_check_id) && (
                    <option value={s.watch_check_id}>{component?.sources.find((x) => x.watch_check_id === s.watch_check_id)?.watch_name ?? "Current check"}</option>
                  )}
                </select>
              </Field>
            )}
          <div className="st-source-foot">
            <Field label="Then the component is" hint={s.kind === "alerts" && s.impact === "auto" ? "Critical is down, info is ignored, anything else is degraded." : undefined}>
              <select value={s.impact} onChange={(e) => update(i, { impact: e.target.value as StatusSourceIn["impact"] })}>
                <option value="auto">{s.kind === "alerts" ? "By severity" : "Down"}</option>
                <option value="degraded">{s.kind === "alerts" ? "Always degraded" : "Degraded"}</option>
                {(s.kind === "alerts" || s.impact === "down") && <option value="down">Always down</option>}
              </select>
            </Field>
            <button type="button" className="btn-ghost btn-sm" onClick={() => setSources(sources.filter((_, j) => j !== i))}><Icon name="trash" size={14} /> Remove source</button>
          </div>
        </fieldset>
      ))}
      <div className="row-actions">
        <button type="button" className="btn-ghost btn-sm" onClick={() => setSources([...sources, alertSource()])}><Icon name="bell" size={14} /> Add alerts</button>
        <button type="button" className="btn-ghost btn-sm" onClick={() => setSources([...sources, { kind: "watch", impact: "auto", matchers: [], watch_check_id: null }])}><Icon name="eye" size={14} /> Add Watch check</button>
      </div>
      <ErrorNotice>{error}</ErrorNotice>
      <div className="detail-actions">
        <button className="btn-primary" disabled={busy || !name.trim()}>{component ? "Save component" : "Add component"}</button>
        <button type="button" className="btn-ghost" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  );
}

/** Matchers, with a way to see what they hit right now before saving. */
function AlertSource({ value, onChange }: { value: Matcher[]; onChange: (m: Matcher[]) => void }) {
  const [hits, setHits] = useState<string | null>(null);
  const preview = async () => {
    try {
      const names = (await api.previewSilence(usable(value))).map((a) => a.alertname);
      setHits(names.length === 0 ? "No open alert matches right now."
        : `Matches ${names.length} open alert${names.length === 1 ? "" : "s"}: ${[...new Set(names)].slice(0, 5).join(", ")}`);
    } catch (e) { setHits((e as Error).message); }
  };
  return (
    <>
      <MatcherEditor value={value} onChange={(m) => { setHits(null); onChange(m); }} />
      <div className="form-row">
        <button type="button" className="btn-ghost btn-sm" disabled={!usable(value).length} onClick={() => void preview()}><Icon name="search" size={14} /> Which alerts match now?</button>
        {hits && <span className="muted small">{hits}</span>}
      </div>
    </>
  );
}
