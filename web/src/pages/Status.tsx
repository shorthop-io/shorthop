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
import { language as reading, LANGUAGES, tn, tr } from "../i18n";

/** What Shorthop sees, per component — inside only — next to what a person has told customers
 *  (components/PublicStatus.tsx). The two are never the same thing: where they differ, say so. */
const STATE: Record<ObservedState, { tone: string; label: string }> = {
  down: { tone: "danger", label: tr("Down") },
  degraded: { tone: "warn", label: tr("Degraded") },
  unknown: { tone: "neutral", label: tr("Unknown") },
  operational: { tone: "ok", label: tr("Operational") },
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
        <h2>{tr("Status")}</h2>
        {manage && !naming && <button className="btn-primary" onClick={() => setNaming(true)}><Icon name="plus" size={15} />{" "}{tr("New page")}</button>}
      </div>
      <p className="glance">{tr("What Shorthop sees right now, per part of your service, worked out from alerts and Watch checks. Customers never see this: a public page says only what a person posts.")}</p>
      <ErrorNotice>{error}</ErrorNotice>
      {data && data.silent_integrations.length > 0 && (
        <p className="notice notice--warn notice--icon"><Icon name="alert" size={15} />
          <span>{tr("Alerts are not arriving from {list}. A component that relies on them can be broken and still read as operational.", { list: data.silent_integrations.join(", ") })}</span></p>
      )}
      {naming && <PageName host={host} onDone={() => { setNaming(false); refresh(); }} onCancel={() => setNaming(false)} />}
      {data && pages.length === 0 && !naming && (
        <Empty icon="layers" title={tr("No status pages yet")}>{tr("A page is a set of components your customers would recognise, such as Checkout, Login or Search. Start with one page.")}</Empty>
      )}
      {pages.map((p) => <PageCard key={p.id} page={p} pages={pages} host={host} manage={manage} refresh={refresh} />)}
    </div>
  );
}

function PageName({ page, host, onDone, onCancel }: { page?: StatusPage; host?: string | null; onDone: () => void; onCancel: () => void }) {
  const [name, setName] = useState(page?.name ?? "");
  // A new page starts in the language of whoever makes it; it is on the form to be changed.
  const [language, setLanguage] = useState<string>(page?.language ?? reading());
  const [typed, setTyped] = useState<string | null>(null);   // follows the name until somebody types one
  const slug = typed ?? toSlug(name);
  const [error, setError] = useState<string | null>(null);
  const save = async () => {
    setError(null);
    try {
      if (page) await statusApi.updatePage(page.id, name, language);
      else await statusApi.createPage(name, host ? slug : null, language);
      onDone();
    } catch (e) { setError((e as Error).message); }
  };
  return (
    <form className={page ? "st-edit form-stack" : "card pad form-stack narrow"} onSubmit={(e) => { e.preventDefault(); void save(); }}>
      <Field label={tr("Page name")} hint={page ? undefined : tr("The heading customers see.")}><input required autoFocus maxLength={120} value={name} onChange={(e) => setName(e.target.value)} placeholder={tr("Web shop")} /></Field>
      <Field label={tr("Language of the public page")} hint={tr("For its headings, states and dates. What you write yourself is not translated.")}>
        <select value={language} onChange={(e) => setLanguage(e.target.value)}>
          {LANGUAGES.map((l) => <option key={l.code} value={l.code} lang={l.code}>{l.name}</option>)}
        </select>
      </Field>
      {!page && host && <AddressField host={host} value={slug} onChange={setTyped} />}
      {!page && host && <p className="muted small">{tr("Nothing is public yet: add your components first, then choose Make public.")}</p>}
      <ErrorNotice>{error}</ErrorNotice>
      <div className="detail-actions">
        <button className="btn-primary" disabled={!name.trim()}>{page ? tr("Save") : tr("Create page")}</button>
        <button type="button" className="btn-ghost" onClick={onCancel}>{tr("Cancel")}</button>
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
    if (window.confirm(n ? tn(n, "Delete the page \"{name}\" and its component?", "Delete the page \"{name}\" and its {n} components?", { name: page.name }) : tr("Delete the page \"{name}\"?", { name: page.name }))) void act(() => statusApi.deletePage(page.id));
  };
  const remove = (c: StatusComponent) => {
    if (window.confirm(tr("Delete the component \"{name}\"?", { name: c.name }))) void act(() => statusApi.deleteComponent(c.id));
  };

  return (
    <section className="card st-page">
      <div className="st-head">
        <div className="st-title"><h3>{page.name}</h3>{page.state && <StateBadge state={page.state} />}</div>
        {manage && (
          <div className="row-actions">
            <button className="btn-ghost btn-sm" onClick={() => setEditing("new")}><Icon name="plus" size={14} />{" "}{tr("Add component")}</button>
            <button className="btn-ghost btn-sm" onClick={() => setEditing("name")}><Icon name="edit" size={14} />{" "}{tr("Edit")}</button>
            <button className="btn-ghost btn-sm btn-danger" aria-label={tr("Delete page {name}", { name: page.name })} onClick={removePage}><Icon name="trash" size={14} /></button>
          </div>
        )}
      </div>
      {error && <div className="st-edit"><ErrorNotice>{error}</ErrorNotice></div>}
      {editing === "name" && <PageName page={page} onDone={done} onCancel={() => setEditing(null)} />}
      <Publication page={page} host={host} manage={manage} refresh={refresh} />
      <PublicEvents page={page} now={now} refresh={refresh} />
      {page.components.length === 0 && editing !== "new" && <p className="st-empty muted small">{tr("No components yet.")}</p>}

      {groups.map(([group, components], gi) => (
        <div key={group}>
          {(group || groups.length > 1) && (
            <h4 className="st-group">{group || tr("Other")}
              {manage && groups.length > 1 && (
                <span className="row-actions">
                  <button className="btn-ghost btn-sm" aria-label={tr("Move group {group} up", { group: group || tr("Other") })} disabled={gi === 0} onClick={() => reorder(swap(groups, gi, gi - 1))}><Icon name="arrowUp" size={14} /></button>
                  <button className="btn-ghost btn-sm" aria-label={tr("Move group {group} down", { group: group || tr("Other") })} disabled={gi === groups.length - 1} onClick={() => reorder(swap(groups, gi, gi + 1))}><Icon name="arrowDown" size={14} /></button>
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
                    <div className="st-name">{c.name}{c.since && <span className="st-since" title={tr("since {time}", { time: parseTs(c.since).toLocaleString() })}>{tr("for {duration}", { duration: duration(c.since, null, now) })}</span>}</div>
                    {c.differs && c.public_state && <p className="st-differs"><Icon name="alert" size={13} />{" "}{tr("The public page says \"{state}\".", { state: STATE[c.public_state].label })}</p>}
                    {c.why.length > 0 && (
                      <ul className="st-why">
                        {c.why.map((w, k) => <li key={k}>{w.alert_id ? <Link to={`/alerts/${w.alert_id}`}>{w.text}</Link> : w.text}</li>)}
                      </ul>
                    )}
                    <div className="st-sources">
                      {c.sources.map((s) => (
                        <span key={s.id}>
                          {s.kind === "watch" ? <><Icon name="eye" size={13} /> {s.watch_name ?? tr("Watch check")}</>
                            : <><Icon name="bell" size={13} /> {s.matchers.map((m, k) => <code key={k} className="matcher">{matcherText(m)}</code>)}</>}
                          {s.impact !== "auto" && <> → {STATE[s.impact].label.toLowerCase()}</>}
                        </span>
                      ))}
                    </div>
                  </div>
                  {manage && (
                    <div className="row-actions">
                      <button className="btn-ghost btn-sm" aria-label={tr("Move {name} up", { name: c.name })} disabled={i === 0} onClick={() => move(i - 1)}><Icon name="arrowUp" size={14} /></button>
                      <button className="btn-ghost btn-sm" aria-label={tr("Move {name} down", { name: c.name })} disabled={i === components.length - 1} onClick={() => move(i + 1)}><Icon name="arrowDown" size={14} /></button>
                      <button className="btn-ghost btn-sm" onClick={() => setEditing(c.id)}><Icon name="edit" size={14} />{" "}{tr("Edit")}</button>
                      <button className="btn-ghost btn-sm btn-danger" aria-label={tr("Delete {name}", { name: c.name })} onClick={() => remove(c)}><Icon name="trash" size={14} /></button>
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
      <h3 className="sub">{component ? tr("Edit {name}", { name: component.name }) : tr("New component")}</h3>
      <div className="form-grid">
        <Field label={tr("Name")}><input required maxLength={120} value={name} onChange={(e) => setName(e.target.value)} placeholder={tr("Payments")} /></Field>
        <Field label={tr("Group")} hint={tr("Optional heading to list it under.")}>
          <input maxLength={120} list={`st-groups-${page.id}`} value={group} onChange={(e) => setGroup(e.target.value)} placeholder={tr("Checkout")} />
          <datalist id={`st-groups-${page.id}`}>{groups.map((g) => <option key={g} value={g} />)}</datalist>
        </Field>
        {component && pages.length > 1 && (
          <Field label={tr("Page##status")}><select value={pageId} onChange={(e) => setPageId(e.target.value)}>
            {pages.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
          </select></Field>
        )}
      </div>
      {sources.length === 0 && <p className="muted small">{tr("Without a source the state stays unknown.")}</p>}
      {sources.map((s, i) => (
        <fieldset key={i}>
          <legend>{s.kind === "alerts" ? tr("Failing while alerts match") : tr("Failing while a Watch check is down")}</legend>
          {s.kind === "alerts"
            ? <AlertSource value={s.matchers} onChange={(matchers) => update(i, { matchers })} />
            : (
              <Field label={tr("Watch check")} hint={watch.error ?? (watch.data?.checks.length === 0 ? tr("No checks yet. Create one under Integrations → Shorthop Watch.") : undefined)}>
                <select required value={s.watch_check_id ?? ""} onChange={(e) => update(i, { watch_check_id: e.target.value || null })}>
                  <option value="">{tr("Choose…")}</option>
                  {(watch.data?.checks ?? []).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                  {s.watch_check_id && !watch.data?.checks.some((c) => c.id === s.watch_check_id) && (
                    <option value={s.watch_check_id}>{component?.sources.find((x) => x.watch_check_id === s.watch_check_id)?.watch_name ?? tr("Current check")}</option>
                  )}
                </select>
              </Field>
            )}
          <div className="st-source-foot">
            <Field label={tr("Then the component is")} hint={s.kind === "alerts" && s.impact === "auto" ? tr("Critical is down, info is ignored, anything else is degraded.") : undefined}>
              <select value={s.impact} onChange={(e) => update(i, { impact: e.target.value as StatusSourceIn["impact"] })}>
                <option value="auto">{s.kind === "alerts" ? tr("By severity") : tr("Down")}</option>
                <option value="degraded">{s.kind === "alerts" ? tr("Always degraded") : tr("Degraded")}</option>
                {(s.kind === "alerts" || s.impact === "down") && <option value="down">{tr("Always down")}</option>}
              </select>
            </Field>
            <button type="button" className="btn-ghost btn-sm" onClick={() => setSources(sources.filter((_, j) => j !== i))}><Icon name="trash" size={14} />{" "}{tr("Remove source")}</button>
          </div>
        </fieldset>
      ))}
      <div className="row-actions">
        <button type="button" className="btn-ghost btn-sm" onClick={() => setSources([...sources, alertSource()])}><Icon name="bell" size={14} />{" "}{tr("Add alerts")}</button>
        <button type="button" className="btn-ghost btn-sm" onClick={() => setSources([...sources, { kind: "watch", impact: "auto", matchers: [], watch_check_id: null }])}><Icon name="eye" size={14} />{" "}{tr("Add Watch check")}</button>
      </div>
      <ErrorNotice>{error}</ErrorNotice>
      <div className="detail-actions">
        <button className="btn-primary" disabled={busy || !name.trim()}>{component ? tr("Save component") : tr("Add component")}</button>
        <button type="button" className="btn-ghost" onClick={onCancel}>{tr("Cancel")}</button>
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
      setHits(names.length === 0 ? tr("No open alert matches right now.")
        : tn(names.length, "Matches {n} open alert: {list}", "Matches {n} open alerts: {list}", { list: [...new Set(names)].slice(0, 5).join(", ") }));
    } catch (e) { setHits((e as Error).message); }
  };
  return (
    <>
      <MatcherEditor value={value} onChange={(m) => { setHits(null); onChange(m); }} />
      <div className="form-row">
        <button type="button" className="btn-ghost btn-sm" disabled={!usable(value).length} onClick={() => void preview()}><Icon name="search" size={14} />{" "}{tr("Which alerts match now?")}</button>
        {hits && <span className="muted small">{hits}</span>}
      </div>
    </>
  );
}
