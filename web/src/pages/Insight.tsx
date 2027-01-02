import { useState } from "react";
import { insightApi, RESOLUTION_CATEGORIES, type NoiseRow, type ResponseStats, type Times } from "../api";
import { Link, useNow, usePoll } from "../app";
import { Icon } from "../components/Icon";
import { Empty, ErrorNotice, SeverityBadge } from "../components/ui";
import { relative } from "../time";
import { tn, tr } from "../i18n";

/** "4m", "1h 20m", "2d 3h" — a response time is read at a glance, not to the second. */
export function secs(s: number | null | undefined): string {
  if (s == null) return "—";
  const m = Math.round(s / 60);
  if (s < 60) return `${Math.round(s)}s`;
  if (m < 60) return `${m}m`;
  const h = Math.floor(m / 60);
  if (h < 48) return `${h}h${m % 60 ? ` ${m % 60}m` : ""}`;
  return `${Math.floor(h / 24)}d ${h % 24}h`;
}

const FLAG: Record<NoiseRow["flags"][number], { label: string; tone: string; hint: string }> = {
  flapping: { label: tr("flapping"), tone: "warn", hint: tr("Fires again within 15 minutes of resolving, on the same series. Usually a threshold sitting on the noise floor — add a `for:` or hysteresis.") },
  nobody_acts: { label: tr("nobody acts"), tone: "danger", hint: tr("Almost always ends by itself without anybody acknowledging it. Either it should not page, or it is being ignored.") },
  short_lived: { label: tr("short-lived"), tone: "neutral", hint: tr("Usually over in under 5 minutes — likely gone before anybody could look.") },
};

const FIX_LABEL = Object.fromEntries(RESOLUTION_CATEGORIES.map((c) => [c.value, c.label]));
const pct = (a: number, b: number) => (b ? `${Math.round((a / b) * 100)}%` : "—");

export function Insight() {
  const now = useNow(60000);
  const [days, setDays] = useState(30);
  const { data, error } = usePoll(() => insightApi.report(days), [days], 120000);

  return (
    <div className="page">
      <div className="section-head">
        <h2>{tr("Insight")}</h2>
        <div className="seg">
          {[7, 30, 90].map((d) => (
            <button key={d} className={`seg-btn${days === d ? " active" : ""}`} onClick={() => setDays(d)}>{tr("{d} days", { d })}</button>
          ))}
        </div>
      </div>
      <p className="glance">{tr("What the history says about the alerts themselves: which ones are noise, how fast pages are answered, and which alerts fire together — the reasons people stop trusting a pager.")}</p>
      <ErrorNotice>{error}</ErrorNotice>
      {data?.truncated && <p className="notice notice--warn">{tr("Busy window: only the most recent 50,000 alert episodes are counted.")}</p>}
      {data && (
        <>
          <Tiles r={data.response} pages={data.notifications} episodes={data.episodes} />
          <section className="card pad">
            <h3 className="sub">{tr("Noisiest alerts")}</h3>
            {data.noise.length === 0 ? (
              <Empty icon="chart" title={tr("No alerts in this window")} />
            ) : (
              <>
                <p className="muted small">
                  {tr("{alerts} fired {times}. Flags need at least {min} episodes — fewer is an anecdote.", { alerts: tn(data.noise_total, "{n} alert", "{n} alerts"), times: tn(data.episodes, "{n} time", "{n} times"), min: data.thresholds.min_episodes_for_flag })}
                </p>
                <div className="table-wrap">
                  <table className="insight-table">
                    <thead><tr><th>{tr("Alert")}</th><th className="num">{tr("Fired")}</th><th className="num">{tr("Flaps")}</th><th className="num">{tr("Acked")}</th><th className="num">{tr("Typical length")}</th><th>{tr("Usual fix")}</th><th>{tr("Last")}</th></tr></thead>
                    <tbody>
                      {data.noise.map((r) => (
                        <tr key={r.signature}>
                          <td>
                            <div className="insight-name">
                              <Link to={`/incidents?status=all&team=all&q=${encodeURIComponent(r.alertname)}`}><strong>{r.alertname || tr("(no alertname)")}</strong></Link>
                              <SeverityBadge severity={r.severity} />
                              {r.flags.map((f) => <span key={f} className={`badge ${FLAG[f].tone}`} title={FLAG[f].hint}>{FLAG[f].label}</span>)}
                            </div>
                            <div className="muted small">
                              {r.team ?? tr("no team")}{r.series > 1 ? (" " + tr("· {series} series", { series: r.series })) : ""}{r.open ? (" " + tr("· {open} firing now", { open: r.open })) : ""}
                            </div>
                          </td>
                          <td className="num" data-label={tr("Fired")}>{r.episodes}</td>
                          <td className="num" data-label={tr("Flaps")}>{r.flaps || "—"}</td>
                          <td className="num" data-label={tr("Acked")}>{pct(r.acked, r.episodes)}</td>
                          <td className="num" data-label={tr("Typical length")}>{secs(r.median_duration_s)}</td>
                          <td data-label={tr("Usual fix")}>{r.usual_fix ? FIX_LABEL[r.usual_fix] ?? r.usual_fix : <span className="muted">{tr("not recorded")}</span>}</td>
                          <td className="muted small nowrap" data-label={tr("Last")}>{relative(r.last_started_at, now)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <dl className="flag-legend">
                  {Object.values(FLAG).map((f) => <div key={f.label}><dt><span className={`badge ${f.tone}`}>{f.label}</span></dt><dd>{f.hint}</dd></div>)}
                </dl>
              </>
            )}
          </section>

          <section className="card pad">
            <h3 className="sub">{tr("Fire together")}</h3>
            <p className="muted small">{tr("Alerts whose episodes start within {n} minutes of each other, most consistent first. A pair near 100% is usually one cause and its symptom — group them in one route, or inhibit the symptom.", { n: Math.round(data.thresholds.co_window_s / 60) })}</p>
            {data.correlations.length === 0 ? <p className="muted small">{tr("No alerts consistently fire together in this window.")}</p> : (
              <ul className="pair-list">
                {data.correlations.map((c) => (
                  <li key={`${c.a}-${c.b}`}>
                    <span className="pair-names"><strong>{c.a_alertname}</strong><Icon name="link" size={13} /><strong>{c.b_alertname}</strong></span>
                    <span className="pair-bar" aria-hidden><span style={{ width: `${Math.round(c.ratio * 100)}%` }} /></span>
                    <span className="muted small nowrap">{tr("{n}% · together {together}× ({a_episodes} / {b_episodes})", { n: Math.round(c.ratio * 100), together: c.together, a_episodes: c.a_episodes, b_episodes: c.b_episodes })}</span>
                  </li>
                ))}
              </ul>
            )}
          </section>

          {data.suggestions && (data.suggestions.written > 0 || (data.triage_runs?.runs ?? 0) > 0) && (
            <section className="card pad">
              <h3 className="sub">{tr("AI triage")}</h3>
              <p className="muted small">{tr("Suggestions agents wrote in this window, and how responders marked them on the alert page. Only marks count: a suggestion nobody marked is not counted as right.")}</p>
              <div className="tiles">
                <Tile label={tr("Suggestions")} value={String(data.suggestions.written)} note={tr("{right} mark(s)", { right: data.suggestions.right + data.suggestions.wrong })} />
                <Tile label={tr("Marked right")} value={data.suggestions.hit_rate === null ? "—" : `${Math.round(data.suggestions.hit_rate * 100)}%`}
                  note={data.suggestions.hit_rate === null ? tr("nobody has marked one yet") : tr("{right} right · {wrong} wrong", { right: data.suggestions.right, wrong: data.suggestions.wrong })} />
                {data.triage_runs && data.triage_runs.runs > 0 && (
                  <Tile label={tr("Built-in runs")} value={String(data.triage_runs.runs)}
                    note={tr("about ${amount}", { amount: data.triage_runs.cost.toFixed(2) }) + (data.triage_runs.cost_unknown ? (" " + tr("+ {cost_unknown} of unknown price", { cost_unknown: data.triage_runs.cost_unknown })) : "")} />
                )}
              </div>
            </section>
          )}

          {data.triage_quality && (data.triage_quality.by_route.length > 0 || data.triage_quality.time_to_ack.with.n > 0) && (
            <section className="card pad">
              <h3 className="sub">{tr("Is triage any use?")}</h3>
              <div className="tiles">
                <Tile label={tr("Acknowledged, with a suggestion (p50)")} value={secs(data.triage_quality.time_to_ack.with.p50_s)}
                  note={tr("{n} incident(s)", { n: data.triage_quality.time_to_ack.with.n })} />
                <Tile label={tr("Acknowledged, without (p50)")} value={secs(data.triage_quality.time_to_ack.without.p50_s)}
                  note={tr("{n} incident(s)", { n: data.triage_quality.time_to_ack.without.n })} />
                <Tile label={tr("Cost per useful note")} value={data.triage_quality.cost_per_useful_note === null ? "—" : `$${data.triage_quality.cost_per_useful_note.toFixed(2)}`}
                  note={data.triage_quality.useful_notes ? tr("{useful_notes} built-in note(s) marked right", { useful_notes: data.triage_quality.useful_notes }) : tr("no built-in note marked right yet")} />
              </div>
              <p className="muted small">{tr("Faster acknowledgement with a suggestion is a correlation, not proof: the incidents differ. A useful note is one marked right more often than wrong.")}</p>
              {[[tr("Route"), data.triage_quality.by_route], [tr("Agent"), data.triage_quality.by_agent]].map(([label, rows]) => (rows as typeof data.triage_quality.by_route).length > 0 && (
                <div className="table-wrap" key={label as string}>
                  <table>
                    <thead><tr><th>{label as string}</th><th className="num">{tr("Right")}</th><th className="num">{tr("Wrong")}</th><th className="num">{tr("Hit rate")}</th></tr></thead>
                    <tbody>
                      {(rows as typeof data.triage_quality.by_route).map((r) => (
                        <tr key={r.name}><td>{r.name}</td><td className="num">{r.right}</td><td className="num">{r.wrong}</td>
                          <td className="num">{r.hit_rate === null ? "—" : `${Math.round(r.hit_rate * 100)}%`}</td></tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ))}
            </section>
          )}

          {(data.runbook_candidates ?? []).length > 0 && (
            <section className="card pad">
              <h3 className="sub">{tr("Alerts that deserve a runbook")}</h3>
              <p className="muted small">{tr("They fire often, people wrote down how they fixed them, and there is no runbook yet. Writing one opens with those fix notes as a draft.")}</p>
              <ul className="triage-legacy">
                {data.runbook_candidates!.map((c) => (
                  <li key={c.signature}>
                    <span><strong>{c.alertname}</strong> <span className="muted small">{tr("· fired {fired}× · {fixes} fix notes", { fired: c.fired, fixes: c.fixes })}</span></span>
                    <Link to={`/alerts/${c.alert_id}?draft=1#runbook`} className="btn-ghost btn-sm"><Icon name="note" size={14} />{" "}{tr("Write the runbook")}</Link>
                  </li>
                ))}
              </ul>
            </section>
          )}

          <section className="card pad">
            <h3 className="sub">{tr("Response by team")}</h3>
            {data.response_by_team.length === 0 ? <p className="muted small">{tr("No incidents in this window.")}</p> : (
              <div className="table-wrap">
                <table>
                  <thead><tr><th>{tr("Team")}</th><th className="num">{tr("Incidents")}</th><th className="num">{tr("Ack p50")}</th><th className="num">{tr("Ack p90")}</th><th className="num">{tr("Resolve p50")}</th><th className="num">{tr("Resolve p90")}</th><th className="num">{tr("Never acked")}</th></tr></thead>
                  <tbody>
                    {data.response_by_team.map((t) => (
                      <tr key={t.team_id ?? "none"}>
                        <td>{t.team ?? <span className="muted">{tr("no team")}</span>}</td>
                        <td className="num">{t.incidents}</td>
                        <td className="num">{secs(t.time_to_ack.p50_s)}</td>
                        <td className="num">{secs(t.time_to_ack.p90_s)}</td>
                        <td className="num">{secs(t.time_to_resolve.p50_s)}</td>
                        <td className="num">{secs(t.time_to_resolve.p90_s)}</td>
                        <td className="num">{t.resolved_unacked || "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}

function Tile({ label, value, note }: { label: string; value: string; note?: string }) {
  return (
    <div className="tile">
      <span className="tile-label">{label}</span>
      <span className="tile-value">{value}</span>
      {note && <span className="tile-note">{note}</span>}
    </div>
  );
}

function timesNote(t: Times) {
  return t.n ? tr("p90 {time} · {n} measured", { time: secs(t.p90_s), n: t.n }) : tr("nothing to measure yet");
}

function Tiles({ r, pages, episodes }: { r: ResponseStats; pages: { sent: number; failed: number }; episodes: number }) {
  return (
    <div className="tiles">
      <Tile label={tr("Incidents")} value={String(r.incidents)} note={tr("{open} open · {episodes} alert episodes", { open: r.open, episodes })} />
      <Tile label={tr("Time to acknowledge (p50)")} value={secs(r.time_to_ack.p50_s)} note={timesNote(r.time_to_ack)} />
      <Tile label={tr("Time to resolve (p50)")} value={secs(r.time_to_resolve.p50_s)} note={timesNote(r.time_to_resolve)} />
      <Tile label={tr("Ended unacknowledged")} value={pct(r.resolved_unacked, r.resolved)} note={tr("{resolved_unacked} of {resolved} resolved", { resolved_unacked: r.resolved_unacked, resolved: r.resolved })} />
      <Tile label={tr("Pages sent")} value={String(pages.sent)} note={pages.failed ? tr("and {failed} that failed for good", { failed: pages.failed }) : tr("none failed")} />
    </div>
  );
}
