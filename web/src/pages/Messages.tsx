import { useState } from "react";
import { api, messagesApi, type Message, type MessageDelivery } from "../api";
import { Link, useNow, usePoll } from "../app";
import { Icon } from "../components/Icon";
import { Empty, ErrorNotice } from "../components/ui";
import { relative, wall } from "../time";

const TONE: Record<MessageDelivery["status"], string> = { sent: "ok", pending: "warn", failed: "danger" };

/** What other services sent through Shorthop with a messages key (M6) — reports and notes,
 *  never pages. Their own log, apart from the delivery log of pages. */
export function Messages({ search }: { search: URLSearchParams }) {
  const now = useNow();
  const key = search.get("key") ?? "";
  const [status, setStatus] = useState("");
  const [open, setOpen] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const { data, error, refresh } = usePoll(
    () => messagesApi.list({ status: status || undefined, integration_id: key || undefined }), [status, key], 15000);
  const keys = usePoll(() => api.listIntegrations(), [], 60000);
  const keyName = keys.data?.find((i) => i.id === key)?.name;

  const retry = async (m: Message, d: MessageDelivery) => {
    setActionError(null);
    try {
      await messagesApi.retry(m.id, d.id);
      refresh();
    } catch (e) {
      setActionError((e as Error).message);
    }
  };

  return (
    <div className="page">
      <div className="section-head">
        <h2>Messages</h2>
        <div className="seg">
          {[["", "All"], ["failed", "Failed"], ["pending", "Pending"], ["sent", "Sent"]].map(([v, l]) => (
            <button key={v} className={`seg-btn${status === v ? " active" : ""}`} onClick={() => setStatus(v)}>{l}</button>
          ))}
        </div>
      </div>
      <p className="glance">
        Reports and notes other services sent through Shorthop with a messages key (Integrations → Messages). They never page anyone and are kept for a month.
        {key && <> Showing messages from <strong>{keyName ?? "one key"}</strong> · <Link to="/messages">show all</Link>.</>}
      </p>
      <ErrorNotice>{error}</ErrorNotice>
      <ErrorNotice>{actionError}</ErrorNotice>
      {data && data.length === 0 && (
        <Empty icon="mail" title="No messages">
          {status ? "Nothing with that status." : <>Create a messages key under <Link to="/integrations">Integrations</Link> and send with it.</>}
        </Empty>
      )}
      {data && data.length > 0 && (
        <div className="table-wrap">
          <table>
            <thead><tr><th>When</th><th>From</th><th>Message</th><th>To</th></tr></thead>
            <tbody>
              {data.map((m) => (
                <MessageRow key={m.id} m={m} now={now} open={open === m.id}
                  onToggle={() => setOpen(open === m.id ? null : m.id)} onRetry={(d) => retry(m, d)} />
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function size(n: number) {
  return n < 1024 ? `${n} B` : n < 1024 * 1024 ? `${(n / 1024).toFixed(1)} KB` : `${(n / 1024 / 1024).toFixed(1)} MB`;
}

function MessageRow({ m, now, open, onToggle, onRetry }: {
  m: Message; now: number; open: boolean; onToggle: () => void; onRetry: (d: MessageDelivery) => void;
}) {
  const headline = m.subject || m.text.split("\n")[0];
  const channels = [...new Set(m.deliveries.map((d) => d.channel))];
  return (
    <>
      <tr>
        <td title={wall(m.created_at)}>{relative(m.created_at, now)}</td>
        <td>{m.sender}</td>
        <td className="cell-wrap">
          <button className="link-btn" onClick={onToggle} aria-expanded={open}>
            <Icon name={open ? "chevron" : "chevronRight"} size={13} /> {headline.slice(0, 140)}
          </button>
        </td>
        <td>
          <span className={`badge ${TONE[m.status]}`}>{m.status}</span>
          <span className="muted small"> · {channels.join(", ")}</span>
        </td>
      </tr>
      {open && (
        <tr>
          <td colSpan={4}>
            <pre className="snippet message-text">{m.text}</pre>
            {m.html && <p className="muted small">Sent with an HTML version for email.</p>}
            {m.attachments.length > 0 && (
              <p className="small">
                <Icon name="file" size={13} /> {m.attachments.map((a) => `${a.name} (${size(a.size)})`).join(", ")}
                {m.attachments.some((a) => a.stored === false) && <span className="muted"> · files cleared once everything was sent</span>}
              </p>
            )}
            {m.idempotency_key && <p className="muted small">Idempotency key <code>{m.idempotency_key}</code></p>}
            <table>
              <thead><tr><th>Channel</th><th>To</th><th>Status</th><th /></tr></thead>
              <tbody>
                {m.deliveries.map((d) => (
                  <tr key={d.id}>
                    <td>{d.channel} <span className="muted small">{d.kind}</span></td>
                    <td className="cell-wrap">{d.destination ?? "—"}</td>
                    <td>
                      <span className={`badge ${TONE[d.status]}`}>{d.status}</span>
                      {d.attempts > 1 && <span className="muted small"> · {d.attempts} attempts</span>}
                      {d.status === "pending" && d.attempts > 0 && <span className="muted small"> · next try {relative(d.next_attempt_at, now)}</span>}
                      {d.error && <div className="small delivery-error">{d.error}</div>}
                    </td>
                    <td>
                      {d.status === "failed" && (
                        <button className="btn-ghost btn-sm" onClick={() => onRetry(d)}><Icon name="refresh" size={14} /> Send again</button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </td>
        </tr>
      )}
    </>
  );
}
