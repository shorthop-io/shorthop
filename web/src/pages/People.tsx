import { useState } from "react";
import { api, type Team, type User } from "../api";
import { useMe, useNow, usePoll } from "../app";
import { Icon } from "../components/Icon";
import { ErrorNotice, Field } from "../components/ui";
import { relative } from "../time";
import { T } from "../i18n/T";
import { tr } from "../i18n";

const ROLES = [
  { value: "viewer", label: tr("Viewer"), hint: tr("Reads alerts and schedules") },
  { value: "responder", label: tr("Responder"), hint: tr("Acknowledges, resolves, silences") },
  { value: "admin", label: tr("Admin"), hint: tr("Everything, including people and integrations") },
];

export function People() {
  const { me, can } = useMe();
  const now = useNow(60000);
  const users = usePoll(() => api.listUsers(), []);
  const teams = usePoll(() => api.listTeams(), []);
  const [tab, setTab] = useState<"users" | "teams">("users");
  const [error, setError] = useState<string | null>(null);

  const run = async (fn: () => Promise<unknown>, after: () => void) => {
    setError(null);
    try {
      await fn();
      after();
    } catch (e) {
      setError((e as Error).message);
    }
  };

  return (
    <div className="page">
      <div className="section-head"><h2>{tr("People")}</h2></div>
      <div className="section-tabs">
        <button className={`section-tab${tab === "users" ? " active" : ""}`} onClick={() => setTab("users")}>
          <T k="Users <s>{n}</s>" c={{ s: (kids) => <span className="tab-count">{kids}</span> }} v={{ n: users.data?.length ?? "…" }} />
        </button>
        <button className={`section-tab${tab === "teams" ? " active" : ""}`} onClick={() => setTab("teams")}>
          <T k="Teams <s>{n}</s>" c={{ s: (kids) => <span className="tab-count">{kids}</span> }} v={{ n: teams.data?.length ?? "…" }} />
        </button>
      </div>
      <ErrorNotice>{users.error || teams.error}</ErrorNotice>
      <ErrorNotice>{error}</ErrorNotice>
      {tab === "users" ? (
        <Users users={users.data ?? []} meId={me.id} admin={can("admin")} now={now}
          run={(fn) => run(fn, users.refresh)} />
      ) : (
        <Teams teams={teams.data ?? []} users={users.data ?? []} manage={can("config:write")}
          meId={me.id} run={(fn) => run(fn, teams.refresh)} />
      )}
    </div>
  );
}

function Users({ users, meId, admin, now, run }: {
  users: User[]; meId: string; admin: boolean; now: number;
  run: (fn: () => Promise<unknown>) => void;
}) {
  const [email, setEmail] = useState("");
  const [name, setName] = useState("");
  const [role, setRole] = useState("responder");
  const [pwFor, setPwFor] = useState<string | null>(null);
  const [password, setPassword] = useState("");
  const [saved, setSaved] = useState<string | null>(null);

  return (
    <>
      {admin && (
        <form className="card pad inline-form" onSubmit={(e) => {
          e.preventDefault();
          run(async () => { await api.createUser({ email: email.trim(), name: name.trim(), role }); setEmail(""); setName(""); });
        }}>
          <Field label={tr("Invite by email")}><input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="name@example.com" /></Field>
          <Field label={tr("Name")}><input value={name} onChange={(e) => setName(e.target.value)} /></Field>
          <Field label={tr("Role")}>
            <select value={role} onChange={(e) => setRole(e.target.value)}>
              {ROLES.map((r) => <option key={r.value} value={r.value}>{r.label}</option>)}
            </select>
          </Field>
          <button className="btn-primary"><Icon name="plus" size={15} />{" "}{tr("Invite")}</button>
          <p className="notice wide">{tr("They sign in with single sign-on (if configured) using this address, or with a password you set. There is no self-signup.")}</p>
        </form>
      )}
      {saved && <p className="notice notice--ok">{saved}</p>}
      <div className="table-wrap">
        <table>
          <thead><tr><th>{tr("Person")}</th><th>{tr("Role")}</th><th>{tr("Teams")}</th><th>{tr("Last sign-in")}</th>{admin && <th></th>}</tr></thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.id} className={u.disabled ? "row-muted" : ""}>
                <td><div>{u.name || u.email}</div>{u.name && <div className="muted small">{u.email}</div>}
                  {u.disabled && <span className="badge neutral">{tr("disabled")}</span>}
                  {u.has_password && <span className="badge neutral" title={tr("Has a break-glass password")}>{tr("password")}</span>}</td>
                <td>
                  {admin && u.id !== meId ? (
                    <select aria-label={tr("Role for {email}", { email: u.email })} value={u.role}
                      onChange={(e) => run(() => api.updateUser(u.id, { role: e.target.value as User["role"] }))}>
                      {ROLES.map((r) => <option key={r.value} value={r.value}>{r.label}</option>)}
                    </select>
                  ) : ROLES.find((r) => r.value === u.role)?.label}
                </td>
                <td>{u.teams.map((t) => t.name).join(", ") || <span className="muted">—</span>}</td>
                <td>{u.last_login_at ? relative(u.last_login_at, now) : <span className="muted">{tr("never")}</span>}</td>
                {admin && (
                  <td>
                    {u.id !== meId && (
                      <div className="row-actions">
                        <button className="btn-ghost btn-sm" onClick={() => { setPwFor(pwFor === u.id ? null : u.id); setPassword(""); setSaved(null); }}>
                          <Icon name="key" size={14} />{" "}{tr("Password")}
                        </button>
                        <button className="btn-ghost btn-sm" onClick={() => run(() => api.updateUser(u.id, { disabled: !u.disabled }))}>
                          {u.disabled ? tr("Enable") : tr("Disable")}
                        </button>
                      </div>
                    )}
                    {pwFor === u.id && (
                      <form className="pw-form" onSubmit={(e) => {
                        e.preventDefault();
                        run(async () => { await api.setPassword(u.id, password); setPwFor(null); setSaved(tr("Break-glass password set for {email}.", { email: u.email })); });
                      }}>
                        <input type="password" minLength={12} required autoComplete="new-password" value={password}
                          aria-label={tr("New password")} placeholder={tr("12+ characters")} onChange={(e) => setPassword(e.target.value)} />
                        <button className="btn-primary btn-sm">{tr("Set")}</button>
                      </form>
                    )}
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="notice">{tr("A break-glass password is for when single sign-on itself is broken.")}</p>
    </>
  );
}

function Teams({ teams, users, manage, meId, run }: {
  teams: Team[]; users: User[]; manage: boolean; meId: string;
  run: (fn: () => Promise<unknown>) => void;
}) {
  const [slug, setSlug] = useState("");
  const [name, setName] = useState("");
  const [adding, setAdding] = useState<Record<string, string>>({});

  return (
    <>
      {manage && (
        <form className="card pad inline-form" onSubmit={(e) => {
          e.preventDefault();
          run(async () => { await api.createTeam({ slug: slug.trim(), name: name.trim(), description: "" }); setSlug(""); setName(""); });
        }}>
          <Field label={tr("Team name")}><input required value={name} onChange={(e) => {
            setName(e.target.value);
            setSlug(e.target.value.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, ""));
          }} placeholder={tr("Platform")} /></Field>
          <Field label={tr("Slug")}><input required pattern="[a-z][a-z0-9-]{1,62}" value={slug} onChange={(e) => setSlug(e.target.value)} /></Field>
          <button className="btn-primary"><Icon name="plus" size={15} />{" "}{tr("Create team")}</button>
        </form>
      )}
      {teams.length === 0 && <p className="muted">{tr("No teams yet. Teams will own routes and on-call schedules.")}</p>}
      <div className="team-grid">
        {teams.map((t) => {
          const owner = t.members.some((m) => m.user_id === meId && m.role === "owner");
          const canEdit = manage || owner;
          const candidates = users.filter((u) => !t.members.some((m) => m.user_id === u.id) && !u.disabled);
          return (
            <section key={t.id} className="card pad">
              <h3 className="sub">{t.name} <span className="muted small">{t.slug}</span></h3>
              <ul className="member-list">
                {t.members.map((m) => (
                  <li key={m.user_id}>
                    <span>{m.name || m.email}</span>
                    {m.role === "owner" && <span className="badge info">{tr("owner")}</span>}
                    {canEdit && (
                      <button className="btn-ghost btn-sm" aria-label={tr("Remove {email}", { email: m.email })}
                        onClick={() => run(() => api.removeMember(t.id, m.user_id))}><Icon name="x" size={13} /></button>
                    )}
                  </li>
                ))}
                {t.members.length === 0 && <li className="muted small">{tr("No members yet.")}</li>}
              </ul>
              {canEdit && candidates.length > 0 && (
                <div className="form-row">
                  <select aria-label={tr("Add to {name}", { name: t.name })} value={adding[t.id] ?? ""}
                    onChange={(e) => setAdding({ ...adding, [t.id]: e.target.value })}>
                    <option value="">{tr("Add a person…")}</option>
                    {candidates.map((u) => <option key={u.id} value={u.id}>{u.name || u.email}</option>)}
                  </select>
                  <button className="btn-ghost btn-sm" disabled={!adding[t.id]}
                    onClick={() => run(async () => { await api.addMember(t.id, adding[t.id], "member"); setAdding({ ...adding, [t.id]: "" }); })}>{tr("Add")}</button>
                </div>
              )}
            </section>
          );
        })}
      </div>
    </>
  );
}
