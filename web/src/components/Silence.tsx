/** Silence — the one verb for "tell nobody about this until X" (it used to be Snooze on an
 *  incident and Silence on an alert: the same silence with two names and two limits).
 *
 *  `SilenceActions` is one click per duration, no form — the 3 am case — plus a date for the
 *  long ones. `SilencedNotice` is how a silenced incident or alert says so, like
 *  "acknowledged": until when, by whom, and End silence. Both are what the server enforces:
 *  nothing about a silenced incident is sent, up to MAX_SILENCE_DAYS. */

import { useState } from "react";
import type { SilenceState } from "../api";
import { Link, useMe } from "../app";
import { fromLocalInput, left, parseTs, relative, toLocalInput, wall } from "../time";
import { Icon } from "./Icon";
import { T } from "../i18n/T";
import { tr } from "../i18n";

export const MORNING_HOUR = 8;

/** Minutes until the next MORNING_HOUR:00 local time — today if still before it, else tomorrow. */
export function minutesUntilMorning(now: Date = new Date()): number {
  const t = new Date(now);
  t.setHours(MORNING_HOUR, 0, 0, 0);
  if (t.getTime() <= now.getTime()) t.setDate(t.getDate() + 1);
  return Math.max(1, Math.round((t.getTime() - now.getTime()) / 60000));
}

const PRESETS: { key: string; label: string; minutes: () => number }[] = [
  { key: "1h", label: tr("1 hour"), minutes: () => 60 },
  { key: "4h", label: tr("4 hours"), minutes: () => 240 },
  { key: "morning", label: tr("Until {time}", { time: `${String(MORNING_HOUR).padStart(2, "0")}:00` }), minutes: () => minutesUntilMorning() },
  { key: "1d", label: tr("1 day"), minutes: () => 1440 },
  { key: "3d", label: tr("3 days"), minutes: () => 3 * 1440 },
  { key: "1w", label: tr("1 week"), minutes: () => 7 * 1440 },
];

export function SilenceActions({ busy, onSilence, label = tr("Silence"), hint }: {
  busy: boolean;
  /** Does the silencing (minutes, optional reason). */
  onSilence: (minutes: number, comment: string) => void;
  label?: string;
  hint?: string;
}) {
  const { me } = useMe();
  const maxDays = me.max_silence_days ?? 30;
  const [custom, setCustom] = useState(false);
  const [until, setUntil] = useState(() => toLocalInput(new Date(Date.now() + 14 * 86400_000)));
  const [comment, setComment] = useState("");
  const now = Date.now();
  const latest = new Date(now + maxDays * 86400_000);
  const chosen = until ? parseTs(fromLocalInput(until)).getTime() : NaN;
  const minutes = Math.round((chosen - now) / 60000);
  const tooLong = minutes > maxDays * 1440;
  return (
    <div className="silence-actions">
      <div className="silence-label"><Icon name="bellOff" size={14} /> {label}</div>
      <div className="silence-picks">
        {PRESETS.filter((p) => p.minutes() <= maxDays * 1440).map((p) => (
          <button key={p.key} type="button" className="btn-ghost btn-sm" disabled={busy}
            onClick={() => onSilence(p.minutes(), comment.trim())}>{p.label}</button>
        ))}
        <button type="button" className={`btn-ghost btn-sm${custom ? " active" : ""}`} disabled={busy}
          onClick={() => setCustom((c) => !c)}>{tr("Until a date…")}</button>
      </div>
      {custom && (
        <form className="silence-custom" onSubmit={(e) => {
          e.preventDefault();
          if (minutes >= 1 && !tooLong) onSilence(minutes, comment.trim());
        }}>
          <label>{tr("Until")}
            <input type="datetime-local" value={until} required min={toLocalInput(new Date(now + 60_000))}
              max={toLocalInput(latest)} onChange={(e) => setUntil(e.target.value)} />
          </label>
          <label><span><T k="Why <s>(optional)</s>" c={{ s: (kids) => <span className="muted small">{kids}</span> }} /></span>
            <input value={comment} maxLength={2000} onChange={(e) => setComment(e.target.value)}
              placeholder={tr("known issue, fix planned Monday")} />
          </label>
          <div className="silence-custom-go">
            <button className="btn-primary btn-sm" disabled={busy || !(minutes >= 1) || tooLong}>{tr("Silence")}</button>
            {tooLong && <span className="small error">{tr("At most {maxDays} days.", { maxDays })}</span>}
          </div>
        </form>
      )}
      {hint && <p className="muted small silence-hint">{hint}</p>}
    </div>
  );
}

export function SilencedNotice({ silence, now, resolved, canEnd, busy, onEnd }: {
  silence: SilenceState;
  now: number;
  /** A resolved incident/alert: the silence is about its next flap. */
  resolved: boolean;
  canEnd: boolean;
  busy: boolean;
  onEnd: () => void;
}) {
  const n = silence.silences.length;
  const end = () => {
    // A silence made on the Silences page for a whole group may be one of them — say so.
    if (n > 1 && !window.confirm(tr("This ends all {n} silences that cover it, including any that cover other alerts too.", { n }))) return;
    onEnd();
  };
  return (
    <div className="notice notice--icon notice--silenced">
      <Icon name="bellOff" size={15} />
      <div className="silenced-text">
        <div>
          <T k="<b>Silenced until {time}</b> <s>({when})</s> by {by}" c={{ b: (kids) => <strong>{kids}</strong>, s: (kids) => <span className="muted">{kids}</span> }} v={{ time: wall(silence.until), when: relative(silence.until, now), by: silence.by }} />
        </div>
        {silence.comment && <div className="small">“{silence.comment}”</div>}
        <div className="small muted">
          {resolved ? tr("If it flaps back, nobody is paged.") : tr("Nothing about it is sent and escalation is on hold.")}
          {n > 1 && (" " + tr("{n} silences cover it.", { n }))}{" "}
          <Link to={`/silences?highlight=${encodeURIComponent(silence.silences[0]?.id ?? "")}`}>{tr("See on Silences")}</Link>
        </div>
      </div>
      {canEnd && (
        <button type="button" className="btn-ghost btn-sm" disabled={busy} onClick={end}>
          <Icon name="bell" size={14} />{" "}{tr("End silence")}
        </button>
      )}
    </div>
  );
}

/** A small "silenced · until Tue 14:00" badge for lists and headers. */
export function SilencedBadge({ silence, now }: { silence: SilenceState | null | undefined; now: number }) {
  if (!silence) return null;
  return (
    <span className="badge neutral" title={tr("Silenced by {by} until {time}", { by: silence.by, time: wall(silence.until) })}>
      {tr("silenced · {time} left", { time: left(silence.until, now) })}
    </span>
  );
}
