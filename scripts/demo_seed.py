"""Fill a LOCAL Shorthop with realistic demo data, for development and the UI render check.

    DATABASE_URL=sqlite:///demo.db python scripts/demo_seed.py

Refuses to run against Postgres (POSTGRES_HOST set): it creates a known password.
"""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

if os.environ.get("POSTGRES_HOST"):
    sys.exit("demo_seed.py is for a local SQLite database only")

os.environ.setdefault("SCHEDULER_ENABLED", "false")

from app import create_app  # noqa: E402
from app import alerts as ops  # noqa: E402
from app.auth import INTEGRATION_TOKEN_PREFIX, hash_password, new_token  # noqa: E402
from app.db import SessionLocal  # noqa: E402
from app.models import (  # noqa: E402
    Channel, EscalationPolicy, PhoneProvider, Incident, Inhibition, Integration, JiraIssue, LabelRule, Notification, Occurrence, Route,
    Schedule,
    McpServer, Message, MessageAttachment, MessageDelivery, Runbook, RunbookVersion, ScheduleOverride, SuggestionMark, Team, TeamMember, TimelineEvent,
    StatusComponent, StatusEvent, StatusPage, StatusSource, StatusUpdate, TriageJob, TriageProfile, User, now,
)

DEMO_PASSWORD = "demo-password-123"

create_app(start_background=False)
db = SessionLocal

if db.query(User).filter(User.email == "admin@example.com").first():
    sys.exit("already seeded")

admin = User(email="admin@example.com", name="Ada Admin", role="admin",
             password_hash=hash_password(DEMO_PASSWORD))
bob = User(email="bob@example.com", name="Bob Responder", role="responder")
vic = User(email="vic@example.com", name="", role="viewer")
db.add_all([admin, bob, vic])
team = Team(slug="platform", name="Platform", description="")
team.members = [TeamMember(user=admin, role="owner"), TeamMember(user=bob)]
db.add(team)
dba = Team(slug="dba", name="Databases", description="")
dba.members = [TeamMember(user=admin, role="owner")]
db.add(dba)


def integ(name, kind, **kw):
    _, digest, prefix = new_token(INTEGRATION_TOKEN_PREFIX)
    row = Integration(name=name, kind=kind, token_hash=digest, prefix=prefix,
                      extra_labels=kw.pop("extra_labels", {}), **kw)
    db.add(row)
    return row


ops_mail = Channel(name="ops mailbox", kind="email", config={"to": ["ops@example.com"]})
slack_ch = Channel(name="ops-alerts (Slack)", kind="slack",
                   config={"channel_id": "C0DEMO0001", "channel_name": "ops-alerts"})
db.add(slack_ch)
hook_ch = Channel(name="team chat", kind="webhook", config={"url": "https://hooks.example.com/shorthop"},
                  secret="shs_demo")
desk_ch = Channel(name="operations desk", kind="phone", config={"number": "+46700000001", "method": "voice"})
jira_ch = Channel(name="ops jira", kind="jira", config={
    "site": "https://acme.atlassian.net", "email": "shorthop@example.com", "api_token": "demo-token",
    "project_key": "OPS", "issue_type": "Incident", "labels": ["prod"]})
# AI triage (triage.md): the agent's channel + a profile switched on for the platform route, and
# an OLD-style setup (a triage webhook in a policy's first step) so the "move it" card shows.
agent_ch = Channel(name="ai triage", kind="webhook", secret="shs_demo_agent", config={
    "url": "https://agent.example.com/triage", "events": ["triggered"],
    "body_template": '{"incident_id": "{{incident_id}}", "title": "{{title}}", "alerts": "{{alerts_text}}", "history": "{{history}}"}'})
old_agent_ch = Channel(name="dba triage bot", kind="webhook", secret="shs_demo_old", config={
    "url": "https://dba-bot.example.com/in", "events": ["triggered"],
    "body_template": '{"incident_id": "{{incident_id}}", "alerts": "{{alerts_text}}"}'})
db.add_all([ops_mail, hook_ch, desk_ch, jira_ch, agent_ch, old_agent_ch])
db.flush()
agent_profile = TriageProfile(name="our agent", mode="webhook", channel_id=agent_ch.id)
# The built-in engine (P4): a gateway with a cached tool list, and a profile that uses it.
gateway = McpServer(name="ops gateway", url="https://mcp.example.com/mcp", auth_kind="bearer",
                    auth_secret="demo", tools_cached_at=now() - dt.timedelta(hours=2),
                    last_ok_at=now() - dt.timedelta(hours=2), tools_cache=[
                        {"name": "prometheus_query", "description": "Run an instant PromQL query.",
                         "input_schema": {"type": "object"}, "read_only": True},
                        {"name": "loki_search", "description": "Search logs in Loki for a time range.",
                         "input_schema": {"type": "object"}, "read_only": True},
                        {"name": "k8s_rollout_restart", "description": "Restart a deployment.",
                         "input_schema": {"type": "object"}, "read_only": False}])
db.add_all([agent_profile, gateway])
db.flush()
db.add(TriageProfile(name="claude", mode="builtin", provider="anthropic", model="claude-opus-5-5",
                     api_key="demo", effort="medium", max_jobs_per_hour=30, min_level="P2",
                     instructions="We run on GKE; logs are in Loki.",
                     tool_allowlist=["shorthop:get_incident", "shorthop:get_runbook", "shorthop:alert_history",
                                     f"{gateway.id}:prometheus_query", f"{gateway.id}:loki_search"]))
db.flush()
policy = EscalationPolicy(name="platform on-call", team_id=team.id, repeat=1, steps=[
    {"delay_minutes": 0, "targets": [{"type": "user", "id": bob.id}, {"type": "channel", "id": hook_ch.id}]},
    {"delay_minutes": 10, "targets": [{"type": "team", "id": team.id}, {"type": "channel", "id": ops_mail.id}]},
    {"delay_minutes": 10, "targets": [{"type": "team", "id": team.id}, {"type": "channel", "id": desk_ch.id}], "reach": "voice"},
])
# Texts and calls: one in use, a backup, one switched off. Fake keys: nothing can be sent.
db.add_all([
    PhoneProvider(name="46elks Sweden", kind="46elks", position=10, config={
        "user": "u-demo", "sms_from": "Shorthop", "voice_from": "+46700000002"}, secrets={"secret": "demo"}),
    PhoneProvider(name="Twilio global", kind="twilio", position=20, config={
        "user": "AC" + "0" * 32, "sms_from": "+15550000001"}, secrets={"secret": "demo"}),
    PhoneProvider(name="Sinch", kind="sinch", position=30, enabled=False, config={
        "project_id": "demo", "key_id": "demo", "region": "eu", "voice_from": "+46700000003"}, secrets={"key_secret": "demo"}),
])
db.add(policy)
db.add(EscalationPolicy(name="databases on-call", team_id=dba.id, repeat=0, steps=[
    {"delay_minutes": 0, "targets": [{"type": "team", "id": dba.id}, {"type": "channel", "id": old_agent_ch.id}]}]))
db.flush()
db.add_all([
    Route(position=10, name="database", matchers=[{"name": "namespace", "value": "database", "isRegex": False, "isEqual": True}],
          team_id=team.id, escalation_policy_id=policy.id, group_by=["alertname", "instance"]),
    Route(position=20, name="platform", matchers=[{"name": "severity", "value": "critical|warning", "isRegex": True, "isEqual": True}],
          team_id=team.id, escalation_policy_id=policy.id, group_by=["alertname", "namespace"],
          triage_profile_id=agent_profile.id),
    Route(position=30, name="everything else", group_by=["alertname"],
          matchers=[{"name": "severity", "value": "none", "isRegex": False, "isEqual": False}]),
])
# Label rules: the general rule first, the exception below it (a later rule wins).
WARN = {"name": "severity", "value": "warning", "isRegex": False, "isEqual": True}
db.add_all([
    LabelRule(position=10, name="warnings are P2", matchers=[WARN], set_labels={"level": "P2"}),
    LabelRule(position=20, name="silent socket is P1", matchers=[WARN], text_pattern="silent socket",
              set_labels={"level": "P1"}),
])
db.add(Inhibition(name="node down mutes its pods",
                  source_matchers=[{"name": "alertname", "value": "NodeDown", "isRegex": False, "isEqual": True}],
                  target_matchers=[{"name": "severity", "value": "warning", "isRegex": False, "isEqual": True}],
                  equal=["cluster", "node"]))
db.commit()

prom = integ("prometheus-big", "prometheus")
hook = integ("ci-webhook", "webhook")
integ("old-alertmanager", "alertmanager", enabled=False)
db.commit()
# The screenshot stack runs a demo relay (shorthop-relay scripts/demo_seed.py) and passes its
# fixed check id here, so Integrations shows prometheus-big "watched from outside". The ping
# URL is never called: the stack runs with SCHEDULER_ENABLED=false.
if os.getenv("DEMO_WATCH_CHECK_ID"):
    prom.watch_check_id = os.environ["DEMO_WATCH_CHECK_ID"]
    prom.watch_ping_url = "https://ping.shorthop.io/p/demo-not-a-real-token"
    prom.watch_forwarded_at = now() - dt.timedelta(seconds=40)
    db.commit()

t = now()
A = ops.IncomingAlert


def fire(i, name, sev, labels, summary, started_min, desc="", runbook=""):
    ann = {"summary": summary}
    if desc:
        ann["description"] = desc
    if runbook:
        ann["runbook_url"] = runbook
    ops.ingest(i, [A(labels={"alertname": name, "severity": sev, "cluster": "big", **labels},
                     annotations=ann, starts_at=t - dt.timedelta(minutes=started_min),
                     ends_at=t + dt.timedelta(minutes=4),
                     generator_url="https://prometheus.example.com/graph")])


# History first: the same fault twice before, once with a recorded fix.
for days, pod, fix in ((9, "api-6c9f", ("restarted", "Restarted the consumer; the queue drained in 2 min.")),
                       (3, "api-1b2e", None)):
    fire(prom, "KubePodCrashLooping", "warning", {"namespace": "service", "pod": pod},
         "Pod is crash looping", 0)
    occ = db.query(Occurrence).filter(Occurrence.resolved_at.is_(None)).first()
    occ.started_at = t - dt.timedelta(days=days)
    occ.status, occ.resolved_at = "resolved", t - dt.timedelta(days=days) + dt.timedelta(minutes=37)
    occ.resolved_how = "manual" if fix else "timeout"
    occ.resolved_by = "bob@example.com" if fix else "shorthop"
    if fix:
        occ.resolution_category, occ.resolution_note = fix
    db.commit()

fire(prom, "KubePodCrashLooping", "warning", {"namespace": "service", "pod": "api-7f3a"},
     "Pod service/api-7f3a is crash looping", 12,
     "Container api has restarted 6 times in the last 10 minutes.",
     "https://runbooks.prometheus-operator.dev/runbooks/kubernetes/kubepodcrashlooping")
fire(prom, "KubeJobFailed", "warning", {"namespace": "service", "job_name": "charter-weather-scan-29860333"},
     "Job service/charter-weather-scan-29860333 failed to complete.", 95)
# The same job failing twice more: one incident, three alerts.
for job, minutes in (("charter-weather-scan-29860393", 65), ("invoice-export-29860410", 48)):
    fire(prom, "KubeJobFailed", "warning", {"namespace": "service", "job_name": job},
         f"Job service/{job} failed to complete.", minutes)
# Matches no route: under Incidents → Not paged.
fire(prom, "CertificateRenewalDue", "none", {"namespace": "ingress", "service": "gateway"},
     "The certificate for shop.example.com is renewed in 20 days", 180)
fire(prom, "AisFeedStale", "warning", {"namespace": "service", "org": "msida"},
     "AIS feed: silent socket for 15 min", 6)
fire(prom, "PostgresReplicationLag", "critical", {"namespace": "database", "instance": "postgres-standby:5432"},
     "The standby is 412 s behind the primary", 6)
fire(prom, "DiskSpaceLow", "info", {"instance": "big:9100", "mountpoint": "/opt"},
     "Filesystem /opt has 18% free", 300)
fire(prom, "WebLatencyHigh", "warning", {"namespace": "web", "service": "shop"},
     "p95 latency of shop is 2.4 s", 200)
ops.resolve(db.query(Occurrence).filter(Occurrence.alertname == "WebLatencyHigh").first().id, "bob@example.com",
            category="scaled", note="Two more replicas; the campaign mail had just gone out.")
fire(hook, "NightlyBackupFailed", "critical", {"service": "billing"},
     "Nightly backup of billing failed: upload timed out", 40)

from app import incidents  # noqa: E402
incidents.run_due()
db.expire_all()
for n in db.query(Notification).all():
    n.status, n.attempts, n.sent_at = "sent", 1, now()
    if n.kind == "webhook":
        n.status, n.attempts, n.error = "failed", 5, "webhook answered HTTP 404"
db.commit()

ack = db.query(Occurrence).filter(Occurrence.alertname == "KubeJobFailed").first()
ops.acknowledge(ack.id, "bob@example.com")
ops.add_note(ack.id, "bob@example.com", "Weather API returned 503 — retrying at the next run.")
ops.create_silence([{"name": "alertname", "value": "DiskSpaceLow"}], None,
                   t + dt.timedelta(hours=6), "Volume resize scheduled tonight", "admin@example.com")

prom.last_watchdog_at = t - dt.timedelta(seconds=40)
prom.prometheus_url = "http://monitoring-prometheus.monitoring.svc.cluster.local:9090"
prom.shadow_status = {
    "checked_at": (t - dt.timedelta(seconds=25)).isoformat(), "error": None,
    "prometheus_firing": 5, "shorthop_open": 4, "unconfirmed": 0,
    "missing": [{"alertname": "TargetDown", "labels": {"job": "kube-state-metrics", "namespace": "monitoring", "severity": "warning"}}],
    "extra": [], "missing_keys": [], "extra_keys": []}
db.commit()
from app import selfmon  # noqa: E402
selfmon._raise("ShorthopShadowMismatch", prom, True, "warning",
               "prometheus-big: 1 firing in Prometheus not in Shorthop, 0 the other way",
               "Missing: TargetDown")
monday = (t - dt.timedelta(days=t.weekday() + 7)).strftime("%Y-%m-%dT09:00")
sched = Schedule(name="platform primary", team_id=team.id, timezone="Europe/Stockholm", layers=[
    {"name": "Weekly", "users": [admin.id, bob.id, vic.id], "rotation_hours": 168, "start": monday, "restriction": None},
    {"name": "Office hours", "users": [bob.id], "rotation_hours": 168, "start": monday,
     "restriction": {"days": [0, 1, 2, 3, 4], "start": "08:00", "end": "17:00"}},
])
db.add(sched)
db.flush()
db.add(ScheduleOverride(schedule_id=sched.id, user_id=vic.id, starts_at=t + dt.timedelta(days=2),
                        ends_at=t + dt.timedelta(days=3), reason="Ada at a conference", created_by="admin@example.com"))
db.commit()

# --- three weeks of history, so Insight has something true to say ----------------------------
# A node fault that drags pod crashes with it (correlation), a CPU alert that flaps and ends on
# its own (noise), and incidents answered at varied speeds (MTTA/MTTR). Inserted directly as
# resolved rows: they are the past, and must not page anyone today.
crash = db.query(Occurrence).filter(Occurrence.alertname == "KubePodCrashLooping",
                                    Occurrence.resolved_at.is_(None)).first()
ops.add_note(crash.id, "ai-triage@example.com",
             "OOMKilled 4 times in 10 min (limit 128Mi, peak 131Mi) since image 3f2a1c rolled out "
             "at 09:12. Last time this was fixed by raising the memory limit to 256Mi. Next step: "
             "check the new image's memory use, or roll back.", kind="suggestion")
# The same on an incident of ONE alert, where the incident page shows everything itself.
lag = db.query(Occurrence).filter(Occurrence.alertname == "PostgresReplicationLag").first()
ops.add_note(lag.id, "ai-triage@example.com",
             "The standby stopped replaying at 07:02: a long report query on it holds back the WAL. "
             "Next step: cancel the query, or wait for it to end.", kind="suggestion")
# A runbook that began as an earlier suggestion, and two people's marks on today's one.
sugg = db.query(TimelineEvent).filter(TimelineEvent.kind == "suggestion",
                                      TimelineEvent.occurrence_id == crash.id).first()
rb = Runbook(signature=crash.signature, alertname=crash.alertname, team_id=team.id, version=2,
             title="Pod crash looping", updated_by="bob@example.com",
             updated_at=now() - dt.timedelta(days=4), created_at=now() - dt.timedelta(days=12),
             body="1. kubectl -n <ns> describe pod <pod> — look for OOMKilled in Last State.\n"
                  "2. OOMKilled: raise resources.limits.memory (256Mi fixed it in October).\n"
                  "3. Anything else: kubectl logs --previous, and check the last deploy.\n"
                  "Dashboard: https://grafana.example.com/d/pods")
db.add(rb)
db.flush()
db.add_all([
    RunbookVersion(runbook_id=rb.id, version=1, title="Pod crash looping", edited_by="ada@example.com",
                   edited_at=now() - dt.timedelta(days=12),
                   body="kubectl logs --previous, and check the last deploy."),
    RunbookVersion(runbook_id=rb.id, version=2, title=rb.title, body=rb.body, edited_by="bob@example.com",
                   edited_at=rb.updated_at),
    SuggestionMark(event_id=sugg.id, user_email="bob@example.com", verdict="right"),
])
db.commit()
# Its triage job ran (the note above is the agent's answer); the others stay queued, since the
# screenshot stack runs with the scheduler off.
for job in db.query(TriageJob).filter(TriageJob.incident_id == crash.incident_id).all():
    job.status, job.attempts, job.finished_at = "done", 1, now() - dt.timedelta(minutes=3)
    job.model, job.tokens_in, job.tokens_out, job.cost = "claude-opus-5-5", 18400, 620, 0.0412
    job.profile_name = "claude"
    job.tool_calls = [
        {"tool": "shorthop:get_runbook", "args": "{}", "ok": True, "ms": 12},
        {"tool": "ops gateway:prometheus_query", "args": "{\"q\": \"kube_pod_container_status_restarts_total\"}", "ok": True, "ms": 340},
        {"tool": "ops gateway:loki_search", "args": "{}", "ok": False, "ms": 20000, "error": "ops gateway: no answer within 20s"},
        {"tool": "gateway__k8s_rollout_restart", "args": "{}", "ok": False, "ms": 0, "refused": True}]
db.commit()


def past(name, sig, fp, start, minutes, how="source", sev="warning", acked=None, cat=None, labels=None,
         note=None):
    db.add(Occurrence(integration_id=prom.id, team_id=team.id, fingerprint=fp, signature=sig,
                      alertname=name, severity=sev, labels={"alertname": name, **(labels or {})},
                      signature_labels={"alertname": name, **(labels or {})}, annotations={},
                      started_at=start, last_seen_at=start, expires_at=start,
                      status="resolved", resolved_at=start + dt.timedelta(minutes=minutes),
                      resolved_how=how, acked_at=acked, resolution_category=cat,
                      resolution_note=note, resolved_by="bob@example.com" if how == "manual" else None))


for k in range(5):
    s = t - dt.timedelta(days=18 - k * 4, hours=k)
    # Fixed by hand, with notes, and no runbook: Insight lists it as deserving one (P5).
    past("NodeNotReady", "demo-node", "demo-node-big", s, 25, how="manual", sev="critical",
         acked=s + dt.timedelta(minutes=3 + k * 2), cat="restarted", labels={"node": "big"},
         note=["kubelet hung after a containerd upgrade; restarted kubelet",
               "disk pressure: cleared old images with crictl rmi --prune",
               "kubelet restarted again; it was the containerd bug"][k] if k < 3 else None)
    past("KubePodCrashLooping", crash.signature, f"demo-crash-{k}", s + dt.timedelta(minutes=2), 20,
         labels={"namespace": "service"})
for k in range(9):  # flaps: one series, back within minutes, nobody acts
    s = t - dt.timedelta(days=6, minutes=-k * 9)
    past("CPUThrottlingHigh", "demo-cpu", "demo-cpu-1", s, 3, labels={"namespace": "monitoring"})
for k, (ack_min, res_min) in enumerate(((2, 25), (4, 40), (6, 33), (11, 90), (3, 18), (None, 7), (27, 140), (5, 22))):
    o = t - dt.timedelta(days=15 - k * 2)
    db.add(Incident(number=900 + k, team_id=team.id, group_key=f"demo-hist-{k}", title="history",
                    status="resolved", opened_at=o,
                    acked_at=o + dt.timedelta(minutes=ack_min) if ack_min else None,
                    acked_by="bob@example.com" if ack_min else None,
                    resolved_at=o + dt.timedelta(minutes=res_min)))
# Phones in every push-relay state, so My account → Phones renders each one.
from app.models import Device  # noqa: E402
for i, (name, platform, tok, status, msg) in enumerate((
        ("Ada's iPhone", "ios", "ExponentPushToken[demoipho000000000000]", "registered", None),
        ("Work Pixel", "android", "ExponentPushToken[demopixe000000000000]", "refused",
         "3 phones are already signed in, and the first 3 are free. Add a payment method at "
         "https://shorthop.io to sign in more (€1.99 per phone per month), or sign out a phone "
         "you no longer use."),
        ("Old iPad", "ios", "ExponentPushToken[demoipad000000000000]", "error",
         "could not reach the push relay (ConnectTimeout)"),
        ("Spare phone", "android", None, None, None),
        ("Drawer Android", "android", "ExponentPushToken[demodraw000000000000]", "registered", None),
        ("Retired iPhone", "ios", "ExponentPushToken[demoreti000000000000]", "signed_out",
         "signed out of the push relay after going unused"))):
    db.add(Device(user_id=admin.id, name=name, platform=platform, token_hash=f"{i:064d}",
                  prefix=f"shd_dem{i}", push_token=tok, relay_status=status, relay_message=msg,
                  relay_device_id="00000000-0000-0000-0000-00000000000" + str(i) if status == "registered" else None,
                  relay_signs_out_at=t + dt.timedelta(days=9) if name == "Drawer Android" else None,
                  created_at=t - dt.timedelta(days=3 + i), last_seen_at=t - dt.timedelta(hours=i)))
# Every open incident has its Jira issue (one with a comment that could not be posted yet).
for k, inc in enumerate(db.query(Incident).filter(Incident.resolved_at.is_(None)).all()):
    db.add(JiraIssue(incident_id=inc.id, channel_id=jira_ch.id, issue_key=f"OPS-{120 + k}",
                     issue_url=f"https://acme.atlassian.net/browse/OPS-{120 + k}",
                     pending_comments=["boss: looking"] if k == 0 else [],
                     dirty=k == 0, attempts=2 if k == 0 else 0,
                     error="Jira answered HTTP 503: Service Unavailable" if k == 0 else None))
# Messages (M6): a key two services send with, a sent report, one still retrying, one failed.
billing_key = integ("billing reports", "messages", allowed_channels=[ops_mail.id, slack_ch.id],
                    last_received_at=t - dt.timedelta(hours=2))
db.flush()
for ago, subject, text, outcome in (
        (2, "Weekly billing — 2026 w51", "Invoices sent: 214\nPaid: 198\nOverdue: 16 (€4 120)", "sent"),
        (5, None, "Nightly berth sync finished in 4 min 12 s. 3 berths changed owner.", "pending"),
        (26, "Monthly payouts", "Payout file for November is attached in the portal.", "failed")):
    msg = Message(integration_id=billing_key.id, sender=billing_key.name, subject=subject, text=text,
                  idempotency_key=f"demo-{ago}", created_at=t - dt.timedelta(hours=ago))
    msg.deliveries = [
        MessageDelivery(channel_id=ops_mail.id, channel_name=ops_mail.name, kind="email",
                        destination="ops@example.com", status=outcome,
                        attempts={"sent": 1, "pending": 2, "failed": 5}[outcome],
                        error={"sent": None, "pending": "SMTP: SMTPServerDisconnected: Connection unexpectedly closed",
                               "failed": "SMTP: SMTPRecipientsRefused: ops@example.com"}[outcome],
                        next_attempt_at=t + dt.timedelta(minutes=1),
                        sent_at=t - dt.timedelta(hours=ago) if outcome == "sent" else None),
        MessageDelivery(channel_id=slack_ch.id, channel_name=slack_ch.name, kind="slack", status="sent",
                        attempts=1, sent_at=t - dt.timedelta(hours=ago))]
    if outcome != "pending":
        msg.attachments = [MessageAttachment(name="billing-w51.csv", content_type="text/csv", size=48213,
                                             data=None if outcome == "sent" else b"demo")]
    db.add(msg)
# Status components (M7): every observed state, grouped and not, one page still empty.
def eq(name, value):
    return [{"name": name, "value": value, "isRegex": False, "isEqual": True}]


shop = StatusPage(name="Web shop")
shop.components = [
    StatusComponent(name=name, group=group, position=(k + 1) * 10,
                    sources=[StatusSource(position=j, **src) for j, src in enumerate(srcs)])
    for k, (name, group, srcs) in enumerate((
        ("Payments", "Checkout", [{"kind": "alerts", "matchers": eq("service", "payments")}]),
        ("Invoices", "Checkout", [{"kind": "alerts", "matchers": eq("service", "billing")},
                                  {"kind": "alerts", "impact": "degraded", "matchers": eq("namespace", "database")}]),
        ("API", "Platform", [{"kind": "alerts", "matchers": eq("namespace", "service")}]),
        ("Search", "Platform", []),
        ("Nightly exports", "Platform", [{"kind": "watch", "watch_check_id": "0" * 36,
                                          "watch_seen": {"name": "nightly exports", "state": "new"},
                                          "watch_seen_at": t}])))]
db.add_all([shop, StatusPage(name="Partner portal")])
db.commit()
# ... and one of them public: an open event about a resolved incident, a past one, and a page that
# says "operational" where Shorthop sees a problem. Never sent: nothing here is due.
shop.slug, shop.published, shop.published_at = "web-shop", True, t - dt.timedelta(days=60)
shop.public_url = "https://status.example.com/web-shop"
shop.revision = shop.sent_revision = 1
for c in shop.components:
    c.created_at = shop.published_at


def told(title, component, incident, *updates):
    e = StatusEvent(page_id=shop.id, title=title, created_by="anna@example.com", components=[component],
                    incidents=[incident] if incident else [], started_at=updates[0][0],
                    impact=updates[-1][2], state=updates[-1][1])
    e.updates = [StatusUpdate(at=at, state=s, impact=i, text=text, author="anna@example.com")
                 for at, s, i, text in updates]
    e.ended_at = e.updates[-1].at if e.state == "resolved" else None
    db.add(e)


closed = db.query(Incident).filter(Incident.status == "resolved").first()
told("Search is slow", shop.components[3], closed,
     (t - dt.timedelta(minutes=50), "investigating", "down", "Search returns errors. Everything else in the shop works.\nNext update within 30 minutes."),
     (t - dt.timedelta(minutes=20), "monitoring", "degraded", "Search is back but slower than usual. We are watching it."))
told("Card payments failed", shop.components[0], None,
     (t - dt.timedelta(days=9), "investigating", "down", "Some card payments fail. Other ways to pay work."),
     (t - dt.timedelta(days=9) + dt.timedelta(minutes=48), "resolved", "down", "All card payments work again."))
db.commit()
from app import status  # noqa: E402
status.evaluate()
print("seeded — sign in as admin@example.com /", DEMO_PASSWORD)
