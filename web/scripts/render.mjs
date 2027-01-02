/**
 * Render check: sign in to a running LOCAL Shorthop, open every page in headless Chrome at
 * desktop and phone width in both themes, MEASURE what is wrong, and save screenshots.
 *
 *   SHORTHOP_URL=http://localhost:8099 OUT=/tmp/shots node scripts/render.mjs
 *
 * SHORTHOP_LANG=fr renders in that language (set on the demo account, as a person would) and also
 * reports English left on a page.
 *
 * Needs a server seeded by scripts/demo_seed.py. Checks per page: horizontal overflow of the
 * page, an element sticking out of its card, text reading "undefined" / "NaN" / "Invalid
 * Date", and that the page actually rendered content (a blank page must fail, not pass).
 */
import { spawn } from "node:child_process";
import { mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const BASE = process.env.SHORTHOP_URL || "http://localhost:8099";
const OUT = process.env.OUT || join(tmpdir(), "shorthop-shots");
const CHROME = process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
mkdirSync(OUT, { recursive: true });

// --- sign in once, with the break-glass form, to get a session cookie -------------------
const login = await fetch(`${BASE}/login`, {
  method: "POST", redirect: "manual",
  headers: { "Content-Type": "application/x-www-form-urlencoded" },
  body: "email=admin%40example.com&password=demo-password-123&next=%2F",
});
const cookie = (login.headers.get("set-cookie") || "").split(";")[0];
if (!cookie.startsWith("shorthop_session=")) throw new Error(`login failed: ${login.status}`);
const [cname, cvalue] = [cookie.slice(0, cookie.indexOf("=")), cookie.slice(cookie.indexOf("=") + 1)];

// The language is the account's own setting, so this also proves that the setting reaches the pages.
const LANG = process.env.SHORTHOP_LANG || "en";
const me = await (await fetch(`${BASE}/api/v1/me`, { headers: { cookie } })).json();
const put = await fetch(`${BASE}/api/v1/me`, { method: "PUT", body: JSON.stringify({ language: LANG }),
  headers: { cookie, "Content-Type": "application/json", "X-CSRF-Token": me.csrf_token } });
if (!put.ok) throw new Error(`language ${LANG}: ${put.status} ${await put.text()}`);
const WORDS = LANG === "en" ? {} : (await import(`../src/i18n/${LANG}.ts`)).default;
/** The clicks below find a button by its English text: the same clicks in the page's language. */
// Inside a "…" string and a '…' selector at once, so both quotes are out of reach of the word.
const inSelector = (w) => `'${w.replace(/['"]/g, (c) => `\\\\${c.codePointAt(0).toString(16)} `)}'`;
const said = (action) => action
  .replace(/^(.*)$/s, (a) => a.replace(/"((?:[^"\\]|\\.)*)"/g, (m, k) => (typeof WORDS[k] === "string" ? JSON.stringify(WORDS[k]) : m)))
  .replace(/placeholder='([^']+)'/g, (m, k) => (WORDS[k] ? `placeholder=${inSelector(WORDS[k])}` : m))
  .replace("aria-label^='Next 14'", (m) => (WORDS["Next {n} days"] ? `aria-label=${inSelector(WORDS["Next {n} days"].replace("{n}", "14"))}` : m));
// Texts that must not be on a translated page: an English key whose translation is different.
// The demo's own names (scripts/demo_seed.py) are data, and two texts come from the server (M8 step 4).
const DATA = new Set(["Platform", "platform primary", "platform on-call", "silent socket is P1", "our agent", "ops mailbox",
  "node down mutes its pods", "Web shop", "Payments", "Checkout", "database alerts", "Weekly", "none", "API key"]);
const ENGLISH = Object.entries(WORDS).filter(([k, v]) => typeof v === "string" && !/[{<#]/.test(k) && v.toLowerCase() !== k.toLowerCase() && !DATA.has(k) && !Object.values(WORDS).includes(k)).map(([k]) => k);

const alerts = await (await fetch(`${BASE}/api/v1/alerts`, { headers: { cookie } })).json();
const incs = await (await fetch(`${BASE}/api/v1/incidents`, { headers: { cookie } })).json();
const scheds = await (await fetch(`${BASE}/api/v1/schedules`, { headers: { cookie } })).json();
const crash = alerts.find((a) => a.alertname === "KubePodCrashLooping");
// An incident whose triage joined another incident's burst (AI triage P2).
let mergedInc = null;
for (const i of incs) {
  const d = await (await fetch(`${BASE}/api/v1/incidents/${i.id}`, { headers: { cookie } })).json();
  if ((d.triage_jobs || [])[0]?.status === "merged") { mergedInc = d; break; }
}
// P5: an alert that deserves a runbook, opened with ?draft=1 (the editor prefilled from fix notes).
const candidate = ((await (await fetch(`${BASE}/api/v1/insight?days=30`, { headers: { cookie } })).json()).runbook_candidates || [])[0];
// An incident whose built-in triage ran (P4): model, cost and the recorded tool calls.
let ranInc = null;
for (const i of await (await fetch(`${BASE}/api/v1/incidents?status=all`, { headers: { cookie } })).json()) {
  const d = await (await fetch(`${BASE}/api/v1/incidents/${i.id}`, { headers: { cookie } })).json();
  if ((d.triage_jobs || []).some((j) => j.model)) { ranInc = d; break; }
}
const lag = alerts.find((a) => a.alertname === "PostgresReplicationLag");
const fixedOne = (await (await fetch(`${BASE}/api/v1/alerts?status=resolved&q=WebLatencyHigh`, { headers: { cookie } })).json())[0];
const several = incs.find((i) => i.alert_count > 1);
const silencedInc = incs.find((i) => i.silence);
const resolvedOne = (await (await fetch(`${BASE}/api/v1/alerts?status=resolved&routed=true`, { headers: { cookie } })).json())[0];
const PAGES = [
  ["incidents", "/incidents"],
  ["incident-detail", `/incidents/${incs[0].id}`],
  // Behind clicks: "Move to another team", with the Databases team picked (its one policy prefills).
  ["incident-reassign", `/incidents/${incs[0].id}`, `(() => { [...document.querySelectorAll("button")].find((b) => b.textContent.includes("Move to another team"))?.click(); setTimeout(() => { const sel = document.querySelector(".reassign-form select"); const opt = [...sel.options].find((o) => o.textContent === "Databases"); const set = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, "value").set; set.call(sel, opt.value); sel.dispatchEvent(new Event("change", { bubbles: true })); }, 400); })()`],
  // Behind clicks: the level row, and "Add responder" + "Until a date…" (silence) opened.
  ["incident-more", `/incidents/${incs[0].id}`, `setTimeout(() => { const b = (t) => [...document.querySelectorAll("button")].find((x) => x.textContent.trim() === t); b("Add responder")?.click(); b("Until a date…")?.click(); }, 400)`],
  // Silenced: "Silenced until … by …" with End silence, like acknowledged.
  ...(silencedInc ? [["incident-silenced", `/incidents/${silencedInc.id}`]] : []),
  ["schedules", "/schedules"],
  ["schedule-detail", `/schedules/${scheds[0].id}`],
  // Behind a click: a stretch picked on the month view opens the override panel pre-filled.
  ["schedule-pick", `/schedules/${scheds[0].id}`, `setTimeout(() => [...document.querySelectorAll("button.mcal-bar")].find((b) => b.textContent.includes("Ada"))?.click(), 400)`],
  // Behind clicks: the Layers view stepped one window ahead, then a shift picked on it.
  ["schedule-layers", `/schedules/${scheds[0].id}`, `(async () => { const w = (ms) => new Promise((r) => setTimeout(r, ms)); [...document.querySelectorAll("button.seg-btn")].find((b) => b.textContent === "Layers")?.click(); await w(400); document.querySelector("button[aria-label^='Next 14']")?.click(); await w(1200); document.querySelector(".tl-final button.tl-seg")?.click(); })()`],
  ["schedule-new-override", `/schedules/${scheds[0].id}`, `setTimeout(() => [...document.querySelectorAll("button")].find((b) => b.textContent.trim() === "New override")?.click(), 400)`],
  // The FIRST bar of the paged-forward window: a shift that began before the window. The
  // panel must offer the whole shift (shift_start), not the part on screen.
  ["schedule-layers-cut", `/schedules/${scheds[0].id}`, `(async () => { const w = (ms) => new Promise((r) => setTimeout(r, ms)); [...document.querySelectorAll("button.seg-btn")].find((b) => b.textContent === "Layers")?.click(); await w(400); document.querySelector("button[aria-label^='Next 14']")?.click(); await w(1200); document.querySelector(".tl-row:not(.tl-final) button.tl-seg")?.click(); })()`],
  ["schedule-edit", `/schedules/${scheds[0].id}/edit`],
  // Behind a drag (real pointer events): the month view with Tue–Thu of one week dragged over.
  ["schedule-drag-days", `/schedules/${scheds[0].id}`, `(async () => { const w = (ms) => new Promise((r) => setTimeout(r, ms)); await w(600); const d = (i) => document.querySelector(\`[data-day="\${i}"]\`); const at = (el, type) => { const r = el.getBoundingClientRect(); el.dispatchEvent(new PointerEvent(type, { bubbles: true, button: 0, pointerId: 1, clientX: r.x + r.width / 2, clientY: r.y + 8 })); }; at(d(15), "pointerdown"); await w(50); at(d(16), "pointermove"); await w(50); at(d(17), "pointermove"); await w(50); at(d(17), "pointerup"); })()`],
  // Behind a drag: the first person in the rotation dragged onto the third.
  ["schedule-edit-reorder", `/schedules/${scheds[0].id}/edit`, `setTimeout(() => { const chips = document.querySelectorAll(".rotation-order")[0].querySelectorAll("[data-pos]"); const at = (el, type, tgt) => { const r = el.getBoundingClientRect(); (tgt || el).dispatchEvent(new PointerEvent(type, { bubbles: true, button: 0, pointerId: 1, clientX: r.x + r.width / 2, clientY: r.y + r.height / 2 })); }; at(chips[0].querySelector(".rot-grip"), "pointerdown"); at(chips[1], "pointermove"); setTimeout(() => { const c2 = document.querySelectorAll(".rotation-order")[0].querySelectorAll("[data-pos]"); at(c2[2], "pointermove"); at(c2[2], "pointerup"); }, 100); }, 600)`],
  ["label-rules", "/label-rules"],
  // Behind a click: the tester run on the seeded example (warning + "silent socket" → P1).
  ["label-rules-test", "/label-rules", `[...document.querySelectorAll("button")].find((b) => b.textContent.includes("Apply the rules"))?.click()`],
  ["label-rules-edit", "/label-rules", `[...document.querySelectorAll("button")].find((b) => b.textContent.trim() === "New rule")?.click()`],
  ["routing", "/routing"],
  ["escalation", "/escalation"],
  ["channels", "/channels"],
  // Behind clicks: the webhook form with the Jira preset (method, headers, template, events).
  ["channels-webhook", "/channels", `(() => { const b = (t) => [...document.querySelectorAll("button")].find((x) => x.textContent.trim().includes(t)); b("New channel")?.click(); setTimeout(() => { b("Webhook")?.click(); setTimeout(() => { const sel = [...document.querySelectorAll("select")].find((x) => [...x.options].some((o) => o.value === "jira")); const set = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, "value").set; set.call(sel, "jira"); sel.dispatchEvent(new Event("change", { bubbles: true })); const n = document.querySelector("input[placeholder='ops mailbox']"); const iset = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set; iset.call(n, "jira ops"); n.dispatchEvent(new Event("input", { bubbles: true })); }, 150); }, 150); })()`],
  ["channels-ai-triage", "/channels", `(() => { const b = (t) => [...document.querySelectorAll("button")].find((x) => x.textContent.trim().includes(t)); b("New channel")?.click(); setTimeout(() => { b("Webhook")?.click(); setTimeout(() => { const sel = [...document.querySelectorAll("select")].find((x) => [...x.options].some((o) => o.value === "ai-triage")); const set = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, "value").set; set.call(sel, "ai-triage"); sel.dispatchEvent(new Event("change", { bubbles: true })); const n = document.querySelector("input[placeholder='ops mailbox']"); const iset = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set; iset.call(n, "ai triage"); n.dispatchEvent(new Event("input", { bubbles: true })); }, 150); }, 150); })()`],
  ["channels-jira", "/channels", `(() => { const b = (t) => [...document.querySelectorAll("button")].find((x) => x.textContent.trim() === t); b("New channel")?.click(); setTimeout(() => b("Jira")?.click(), 150); })()`],
  ["triage", "/triage"],
  // Behind clicks (P4): the profile form in built-in mode, with the tool picker; an MCP server's editor.
  ["triage-builtin", "/triage", `(async () => { const w = (ms) => new Promise((r) => setTimeout(r, ms)); await w(400); [...document.querySelectorAll("button")].find((b) => b.textContent.trim() === "New profile")?.click(); await w(200); [...document.querySelectorAll("button.seg-btn")].find((b) => b.textContent.includes("Shorthop runs it (built-in)"))?.click(); })()`],
  ["triage-mcp-edit", "/triage", `setTimeout(() => [...document.querySelectorAll("button")].find((b) => b.textContent.trim() === "Add server")?.click(), 400)`],
  ...(mergedInc ? [["incident-merged", `/incidents/${mergedInc.id}`]] : []),
  ...(candidate ? [["alert-runbook-draft", `/alerts/${candidate.alert_id}?draft=1`]] : []),
  ...(ranInc ? [["incident-triage-run", `/incidents/${ranInc.id}`, `setTimeout(() => document.querySelector("dd details summary")?.click(), 400)`]] : []),
  // Behind a click: the new-profile form.
  ["triage-new", "/triage", `setTimeout(() => [...document.querySelectorAll("button")].find((b) => b.textContent.trim() === "New profile")?.click(), 400)`],
  // Behind a click: the route editor of the route with triage on (the egress sentence shows).
  ["routing-edit-triage", "/routing", `setTimeout(() => [...document.querySelectorAll(".route-row")].find((r) => r.textContent.includes("triage"))?.querySelector("button:not([aria-label])")?.click(), 400)`],
  ["inhibitions", "/inhibitions"],
  // Behind clicks: a new provider with the most fields (Vonage), and a policy step's "Reach them by".
  ["channels-provider", "/channels", `setTimeout(() => { [...document.querySelectorAll("button")].find((b) => b.textContent.includes("Add provider"))?.click(); setTimeout(() => { const s = document.querySelector(".phone-providers form select"); const set = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, "value").set; set.call(s, "vonage"); s.dispatchEvent(new Event("change", { bubbles: true })); s.scrollIntoView(); }, 200); }, 400)`],
  ["escalation-edit", "/escalation", `setTimeout(() => [...document.querySelectorAll("section.card button")].find((b) => b.textContent.includes("Edit"))?.click(), 400)`],
  ["deliveries", "/deliveries"],
  ["messages", "/messages"],
  ["messages-open", "/messages", `setTimeout(() => document.querySelector("tbody .link-btn")?.click(), 400)`],
  ["status", "/status"],
  // Behind clicks: a component with two sources being edited, with "Which alerts match now?" answered.
  ["status-edit", "/status", `setTimeout(() => { [...document.querySelectorAll(".st-row")].find((r) => r.textContent.includes("Invoices"))?.querySelector("button:not([aria-label])")?.click(); setTimeout(() => [...document.querySelectorAll("button")].find((b) => b.textContent.includes("Which alerts match now?"))?.click(), 200); }, 300)`],
  // The forms for telling customers: a new event, and an update on the open one.
  ["status-tell", "/status", `setTimeout(() => { for (const t of ["New update", "Post update"]) [...document.querySelectorAll("button")].find((b) => b.textContent.includes(t))?.click(); }, 300)`],
  // Behind a click: a new page, with its public address (shown only when a relay says where it hosts).
  ["status-new", "/status", `setTimeout(() => { [...document.querySelectorAll("button")].find((b) => b.textContent.includes("New page"))?.click(); setTimeout(() => { const n = document.querySelector("input[placeholder='Web shop']"); Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(n, "Acme Shop"); n.dispatchEvent(new Event("input", { bubbles: true })); }, 200); }, 300)`],
  ["status-address", "/status", `setTimeout(() => [...document.querySelectorAll("button")].find((b) => b.textContent.includes("Change address"))?.click(), 300)`],
  ["insight", "/insight"],
  // One page for incidents and alerts: the ones nobody was paged for, a search, the old address.
  ["incidents-unpaged", "/incidents?status=unpaged"],
  ["incidents-resolved", "/incidents?status=resolved&team=all"],
  ["incidents-search", "/incidents?status=all&team=all&label=namespace%3Dservice"],
  ["incidents-search-unpaged", "/incidents?status=all&team=all&q=certificate"],
  ["alerts-old-link", "/alerts?status=firing"],
  // One alert: everything about it is on the incident. Several: a list, each opened in place.
  ["incident-single", `/incidents/${lag.incident_id}`],
  ["incident-single-resolved", `/incidents/${fixedOne.incident_id}`],
  ["incident-promote", `/incidents/${lag.incident_id}`, `setTimeout(() => [...document.querySelectorAll(".suggestion-actions button")].find((b) => b.textContent.includes("Add to runbook"))?.click(), 400)`],
  ["incident-several", `/incidents/${several.id}`, `setTimeout(() => document.querySelector(".incident-alert-head")?.click(), 400)`],
  ["alert-detail", `/alerts/${crash.id}`],
  ["alert-detail-resolved", `/alerts/${resolvedOne.id}`],
  // Behind clicks (AI triage P3): the runbook editor, and a suggestion promoted into it.
  ["alert-runbook-edit", `/alerts/${crash.id}`, `setTimeout(() => document.querySelector("#runbook button")?.click(), 400)`],
  ["alert-runbook-promote", `/alerts/${crash.id}`, `setTimeout(() => [...document.querySelectorAll(".suggestion-actions button")].find((b) => b.textContent.includes("Add to runbook"))?.click(), 400)`],
  ["alert-detail-ruled", `/alerts/${alerts.find((a) => a.alertname === "AisFeedStale").id}`],
  ["silences", "/silences"],
  ["silence-new", `/silences/new?alert=${crash.id}`],
  ["integrations", "/integrations"],
  ["integrations-new-messages", "/integrations", `setTimeout(() => { [...document.querySelectorAll("button")].find((b) => b.textContent.includes("New integration"))?.click(); setTimeout(() => { const s = document.querySelector("form select"); const set = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, "value").set; set.call(s, "messages"); s.dispatchEvent(new Event("change", { bubbles: true })); }, 200); }, 400)`],
  ["people", "/people"],
  ["account", "/account"],
  ["account-paging", "/account?tab=paging"],
  ["account-phones", "/account?tab=phones"],
  ["account-appearance", "/account?tab=appearance"],
  ["account-calendar", "/account?tab=calendar"],
  ["account-calendar-created", "/account?tab=calendar", `[...document.querySelectorAll("button")].find((b) => b.textContent.includes("Create subscription link"))?.click()`],
  ["tokens", "/api-mcp"],
  // Behind a click: a token just created — the curl, MCP command and .mcp.json snippets.
  ["tokens-created", "/api-mcp", `(() => { const n = document.querySelector("input[placeholder='claude on my laptop']"); const set = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set; set.call(n, "claude on my laptop"); n.dispatchEvent(new Event("input", { bubbles: true })); setTimeout(() => [...document.querySelectorAll("button")].find((b) => b.textContent.includes("Create token"))?.click(), 100); })()`],
  // Behind a click: the pairing panel (code + QR) only exists after "Add a phone".
  ["tokens-pairing", "/account?tab=phones", `[...document.querySelectorAll("button")].find((b) => b.textContent.includes("Add a phone"))?.click()`],
  ["audit", "/audit"],
  ["settings", "/settings"],
  ["settings-email", "/settings?tab=email"],
  ["settings-phones", "/settings?tab=phones"],
  ["settings-network", "/settings?tab=network"],
  ["settings-language", "/settings?tab=language"],
  // Behind a click: the Slack tab with its manifest shown.
  ["settings-slack", "/settings?tab=slack", `setTimeout(() => [...document.querySelectorAll("button")].find((b) => b.textContent.trim() === "this manifest")?.click(), 400)`],
  ["channels-slack", "/channels", `(() => { const b = (t) => [...document.querySelectorAll("button")].find((x) => x.textContent.trim() === t); b("New channel")?.click(); setTimeout(() => b("Slack app")?.click(), 150); })()`],
];
const ONLY = process.env.ONLY ? new Set(process.env.ONLY.split(",")) : null;
const VIEWPORTS = [["desktop", 1366, 900, false], ["phone", 390, 844, true]];
const THEMES = ["light", "dark"];

// --- CDP plumbing ----------------------------------------------------------------------
const chrome = spawn(CHROME, ["--headless=new", "--disable-gpu", "--remote-debugging-port=0",
  "--no-first-run", `--user-data-dir=${mkdtempSync(join(tmpdir(), "cdp-"))}`, "about:blank"],
  { stdio: ["ignore", "ignore", "pipe"] });
// An interrupted run must not leave a headless Chrome behind: the next run then cannot start.
process.on("exit", () => chrome.kill());
const wsUrl = await new Promise((res, rej) => {
  let buf = "";
  chrome.stderr.on("data", (d) => { buf += d; const m = buf.match(/DevTools listening on (ws:\/\/\S+)/); if (m) res(m[1]); });
  setTimeout(() => rej(new Error("chrome did not start")), 15000);
});
const port = new URL(wsUrl).port;
const target = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((t) => t.type === "page");
const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((r) => ws.addEventListener("open", r));
let seq = 0;
const pending = new Map();
ws.addEventListener("message", (e) => {
  const msg = JSON.parse(e.data);
  if (msg.id && pending.has(msg.id)) { pending.get(msg.id)(msg); pending.delete(msg.id); }
});
// Every call has a deadline: a page that hangs the renderer must FAIL with its name, not
// stall the whole run with nothing printed.
const send = (method, params = {}) => new Promise((res, rej) => {
  const id = ++seq;
  const timer = setTimeout(() => { pending.delete(id); rej(new Error(`${method}: timed out`)); }, 20000);
  pending.set(id, (m) => { clearTimeout(timer); m.error ? rej(new Error(`${method}: ${m.error.message}`)) : res(m.result); });
  ws.send(JSON.stringify({ id, method, params }));
});
const evaluate = async (expr) => {
  const r = await send("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true });
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
  return r.result.value;
};
let late = [];   // what a click's own timers threw, after evaluate() had returned
ws.addEventListener("message", (e) => {
  const m = JSON.parse(e.data);
  if (m.method === "Runtime.exceptionThrown") late.push(m.params.exceptionDetails.exception?.description?.split("\n")[0] || m.params.exceptionDetails.text);
});
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

await send("Page.enable");
await send("Runtime.enable");
await send("Network.enable");
await send("Network.setCookie", { name: cname, value: cvalue, url: BASE });

// "Teams" in a list to choose from is Microsoft's, not our word for teams.
const PROBE = `(() => {
  const problems = [];
  const vw = document.documentElement.clientWidth;
  if (document.documentElement.scrollWidth > vw + 1) problems.push("page scrolls sideways: " + document.documentElement.scrollWidth + " > " + vw);
  const text = document.querySelector(".main")?.innerText || "";
  if (text.trim().length < 40) problems.push("page looks empty");
  for (const bad of ["undefined", "NaN", "Invalid Date", "[object Object]"]) if (text.includes(bad)) problems.push("text contains " + bad);
  const english = new Set(${JSON.stringify(ENGLISH)});
  for (const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); w.nextNode();) if (english.has(w.currentNode.data.trim()) && !w.currentNode.parentElement.closest("code, pre, textarea") && !(w.currentNode.data === "Teams" && w.currentNode.parentElement.tagName === "OPTION")) problems.push("still English: " + w.currentNode.data.trim());
  if (document.documentElement.lang !== ${JSON.stringify(LANG)}) problems.push("page language is " + document.documentElement.lang);
  const inScroll = (el) => { for (let p = el.parentElement; p; p = p.parentElement) { const s = getComputedStyle(p); if (/(auto|scroll|hidden)/.test(s.overflowX) && p.scrollWidth > p.clientWidth) return true; } return false; };
  for (const card of document.querySelectorAll(".card")) {
    const cr = card.getBoundingClientRect();
    for (const el of card.querySelectorAll("*")) {
      const r = el.getBoundingClientRect();
      if (r.width && r.right > cr.right + 2 && !inScroll(el)) { problems.push("sticks out of a card: " + el.tagName.toLowerCase() + "." + (el.className || "")); break; }
    }
  }
  return problems;
})()`;

const report = [];
for (const theme of THEMES) {
  await send("Page.addScriptToEvaluateOnNewDocument", { source: `try { localStorage.setItem("shorthop.theme", "${theme}"); } catch (e) {}` });
  for (const [vp, w, h, mobile] of VIEWPORTS) {
    await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile });
    for (const [name, path, action] of PAGES) {
      if (ONLY && !ONLY.has(name)) continue;
      let problems;
      late = [];
      try {
        await send("Page.navigate", { url: BASE + path });
        await sleep(1400);
        if (action) { await evaluate(said(action)); await sleep(700); }
        problems = [...await evaluate(PROBE), ...late.map((x) => `script error: ${x}`)];
        if (name === "tokens-pairing" && !(await evaluate(`!!document.querySelector("img.pair-qr")?.naturalWidth`))) problems.push("no QR code rendered");
        const shot = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: true });
        writeFileSync(join(OUT, `${name}-${vp}-${theme}.png`), Buffer.from(shot.data, "base64"));
      } catch (e) {
        problems = [`render failed: ${e.message}`];
      }
      report.push({ page: name, vp, theme, problems });
      console.log(`${problems.length ? "FAIL" : "ok  "} ${name} ${vp} ${theme}${problems.length ? "  " + problems.join("; ") : ""}`);
    }
  }
}
ws.close();
chrome.kill();
const failed = report.filter((r) => r.problems.length);
console.log(`\n${report.length - failed.length}/${report.length} pages clean — screenshots in ${OUT}`);
process.exit(failed.length ? 1 : 0);
