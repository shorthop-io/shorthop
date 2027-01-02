/** Checks the translations; part of `npm run build`, so a missing text cannot ship.
 *
 *    node scripts/i18n.mjs              check every catalogue
 *    node scripts/i18n.mjs --missing fr print what French still lacks, as JSON to fill in
 *    node scripts/i18n.mjs --list       every key with the files it is used in
 *
 *    node scripts/i18n.mjs --app <src>  check the phone app: its own <src>/i18n/xx.ts beside the web's
 *                                       words, of which it writes the ones it uses to xx.shared.ts
 *                                       (with --check: fails when that copy is stale)
 *
 *  Reads the source with the TypeScript parser, not a regex: a key built from pieces is an error
 *  here, because nothing could check it. The words the server sends are listed in i18n/words.ts. */
import { readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join, relative, resolve } from "node:path";
import ts from "typescript";

const WEB = new URL("../src", import.meta.url).pathname;
const APP = process.argv.includes("--app");
const SRC = APP ? resolve(process.argv[process.argv.indexOf("--app") + 1]) : WEB;
// The app's own <T> is its text element; there the sentence component is imported as <Say>.
const SENTENCE = APP ? "Say" : "T";
const keys = new Map();     // key -> { files, count }
const problems = [];

function add(key, file, one = null) {
  const k = keys.get(key) ?? { files: new Set(), one: null };
  if (keys.has(key) && (k.one === null) !== (one === null)) problems.push(`"${key}" is used both as a text and as a count`);
  k.files.add(file);
  k.one = one;
  keys.set(key, k);
}
/** Every {placeholder} and <tag> in `key` must be given: tsc cannot see a misspelt one. */
function given(where, key, tags, ...objects) {
  const names = new Set();
  for (const o of objects) {
    if (!o) continue;
    if (typeof o === "string") { names.add(o); continue; }
    if (!ts.isObjectLiteralExpression(o) || o.properties.some(ts.isSpreadAssignment)) return;
    o.properties.forEach((p) => names.add(p.name.text));
  }
  const wanted = [...key.split("##")[0].matchAll(tags ? /<(\w+)>/g : /(?<!\{)\{(\w+)\}(?!\})/g)].map((m) => m[1]);
  for (const w of wanted) if (!names.has(w)) problems.push(`${where}: "${key}" is not given ${tags ? `<${w}>` : `{${w}}`}`);
}
const literal = (n) => (n && (ts.isStringLiteral(n) || ts.isNoSubstitutionTemplateLiteral(n)) ? n.text : null);

/** English written straight into a page: it would stay English in every language. Names, code and
 *  example values are fine; they are listed here, so a new one is a decision. */
const SHOWN = /^(title|label|data-label|placeholder|hint|emptyHint|aria-label|alt|name|accessibilityLabel|promptMessage|cancelLabel)$/;
const SAME_EVERYWHERE = new Set(["silent socket|connection reset", "Shorthop", "Slack", "Jira", "API & MCP", "MCP (Claude)", "Anthropic (Claude)", "URL", "Swagger UI",
  "Discord", "Teams", "Telegram", "Authorization", "Basic <base64 of email:api-token>",
  "shorthop",
  "Task" /* the issue type Jira is sent */, "Primary" /* a new layer's name, saved */]);
function bare(n, at) {
  let text = null;
  if (ts.isJsxText(n)) {
    for (let p = n.parent; p; p = p.parent) if (ts.isJsxElement(p) && /^(code|pre)$/.test(p.openingElement.tagName.getText())) return;
    text = n.text.trim();
  } else if (ts.isJsxAttribute(n) && SHOWN.test(n.name.getText()) && n.initializer && ts.isStringLiteral(n.initializer)) {
    text = n.initializer.text;
    // An example value ("smtp.example.com", "P1") or an icon's name, not a sentence.
    if (/^(placeholder|name)$/.test(n.name.getText()) && !/[a-z] [a-z]/.test(text)) return;
  }
  // In an expression: ({ jira: "Jira", phone: "Phone number" })[kind], [["all", "All"]], empty="…"
  if (!text && (ts.isStringLiteral(n) || ts.isNoSubstitutionTemplateLiteral(n)) && sentence(n)) text = n.text;
  // `${n} measured`: a template that says a word after a value.
  if (!text && ts.isTemplateExpression(n) && n.templateSpans.some((s) => /^ (?!min\b)[a-z]{3,}( |$)/.test(s.literal.text)) && !/<|curl|mcp/.test(n.getText())) {
    let p = n.parent;
    while (p && !ts.isJsxAttribute(p)) p = p.parent;
    if (!p || SHOWN.test(p.name.getText())) text = n.getText();
  }
  if (text && /[A-Za-z]{3}/.test(text) && !SAME_EVERYWHERE.has(text)) problems.push(`${at(n)}: "${text.slice(0, 80)}" is not translated: use tr()`);
}

/** A string that reads like words for people, outside tr() and outside attributes that hold code. */
function sentence(n) {
  if (!/^[A-Z][a-z]{2,}( |$)|^[A-Z][a-z]+ [a-z]/.test(n.text) || ts.isLiteralTypeNode(n.parent) || ts.isBinaryExpression(n.parent) || /DAYS|^Arrow/.test(n.text)) return false;
  for (let p = n.parent; p; p = p.parent) {
    if (ts.isCallExpression(p) && /^(tr|tn|word|fetch)$/.test(p.expression.getText())) return false;
    // The app's screens are named in code: navigate("Incident"), { screen: "Alert" }, <Stack.Screen name="Alert">.
    if (ts.isCallExpression(p) && /\.navigate$/.test(p.expression.getText()) && p.arguments[0] === n) return false;
    if (ts.isPropertyAssignment(p) && /^(screen|root)$/.test(p.name.getText())) return false;
    if (ts.isJsxAttribute(p) && p.name.getText() === "name" && /\.Screen$/.test(p.parent.parent.tagName.getText())) return false;
    if (ts.isJsxAttribute(p) && !SHOWN.test(p.name.getText()) && p.name.getText() !== "empty") return false;
    if (ts.isJsxAttribute(p) && p.name.getText() === "placeholder" && ts.isStringLiteral(p.initializer)) return false;
  }
  return true;
}

function scan(file) {
  const rel = relative(SRC, file);
  const sf = ts.createSourceFile(file, readFileSync(file, "utf8"), ts.ScriptTarget.Latest, true, file.endsWith("x") ? ts.ScriptKind.TSX : ts.ScriptKind.TS);
  const at = (n) => `${rel}:${sf.getLineAndCharacterOfPosition(n.getStart()).line + 1}`;
  (function visit(n) {
    if (ts.isCallExpression(n) && ts.isIdentifier(n.expression)) {
      if (n.expression.text === "tr") {
        // tr(a ? "x" : "y") is fine: both are checked.
        (function each(a) {
          if (ts.isConditionalExpression(a)) { each(a.whenTrue); each(a.whenFalse); return; }
          if (literal(a) === null) problems.push(`${at(n)}: tr() needs a plain text`);
          else { add(literal(a), rel); given(at(n), literal(a), false, n.arguments[1]); }
        })(n.arguments[0]);
      } else if (n.expression.text === "tn") {
        const [one, other] = [literal(n.arguments[1]), literal(n.arguments[2])];
        if (one === null || other === null) problems.push(`${at(n)}: tn() needs two plain texts`);
        else { add(other, rel, one); given(at(n), other, false, "n", n.arguments[3]); }
      }
    }
    if ((ts.isJsxSelfClosingElement(n) || ts.isJsxOpeningElement(n)) && n.tagName.getText() === SENTENCE) {
      const attr = (name) => {
        const a = n.attributes.properties.find((p) => p.name?.getText() === name)?.initializer;
        return literal(a) ?? literal(a?.expression);
      };
      const text = attr("k");
      if (text === null) problems.push(`${at(n)}: <T k> needs a plain text`);
      else {
        const object = (name) => n.attributes.properties.find((p) => p.name?.getText() === name)?.initializer?.expression;
        add(text, rel, attr("one"));
        given(at(n), text, false, attr("one") === null ? null : "n", object("v"));
        given(at(n), text, true, object("c"));
      }
    }
    bare(n, at);
    ts.forEachChild(n, visit);
  })(sf);
}

function files(dir) {
  return readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
    const p = join(dir, e.name);
    return e.isDirectory() ? files(p) : /\.tsx?$/.test(e.name) ? [p] : [];
  });
}
files(SRC).filter((f) => !f.includes("/i18n/")).forEach(scan);
if (APP) scan(join(SRC, "../App.tsx"));

/** `export const NAME = …` in a file under i18n/, as plain data. */
function data(file, dir = SRC) {
  const text = readFileSync(join(dir, "i18n", file), "utf8");
  const js = ts.transpileModule(text, { compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 } }).outputText;
  return import(`data:text/javascript;base64,${Buffer.from(js).toString("base64")}`);
}
for (const w of (await data("words.ts")).WORDS) if (!keys.has(w)) add(w, "i18n/words.ts");

const marks = (s) => (s.match(/(?<!\{)\{\w+\}(?!\})|<(\w+)>(?=[^]*<\/\1>)|<\/\w+>/g) ?? []).sort().join(" ");
const catalogues = readdirSync(join(SRC, "i18n")).filter((f) => /^[a-z]{2}\.ts$/.test(f));

if (process.argv.includes("--list")) {
  for (const [k, v] of keys) console.log(`${[...v.files].join(",")}\t${v.one === null ? "" : `${v.one} | `}${k}`);
  process.exit(0);
}
for (const f of catalogues) {
  const code = f.slice(0, 2);
  const cat = (await data(f)).default;
  let shared = {};
  if (APP) {
    const web = (await data(f, WEB)).default;
    const used = Object.entries(web).filter(([k]) => keys.has(k));
    for (const [k] of used) if (k in cat) problems.push(`${code}: "${k}" is already in the web's words; remove it here`);
    const copy = `// GENERATED from shorthop/web/src/i18n/${f} by its scripts/i18n.mjs --app — do not edit.\n`
      + `// The web's words for the texts this app shares with it; the app's own are in ${f}.\n`
      + `import type { Catalogue } from ".";\n\nconst words: Catalogue = {\n`
      + used.map(([k, v]) => `  ${JSON.stringify(k)}: ${JSON.stringify(v)},\n`).join("") + "};\nexport default words;\n";
    // ⚠️ Not `.web.ts`: Metro takes that for the web build's version of `xx.ts`.
    const out = join(SRC, "i18n", `${code}.shared.ts`);
    if (!process.argv.includes("--check")) writeFileSync(out, copy);
    else if (readFileSync(out, "utf8") !== copy) problems.push(`i18n/${code}.shared.ts is stale: npm run i18n`);
    shared = web;
  }
  const missing = [...keys].filter(([k]) => !(k in cat) && !(k in shared));
  if (process.argv.includes("--missing")) {
    if (process.argv.at(-1) === code) console.log(JSON.stringify(Object.fromEntries(missing.map(([k, v]) => [k, v.one === null ? "" : [v.one, k]])), null, 1));
    continue;
  }
  missing.forEach(([k, v]) => problems.push(`${code}: missing "${k}" (${[...v.files][0]})`));
  for (const [k, value] of Object.entries(cat)) {
    const use = keys.get(k);
    if (!use) { problems.push(`${code}: "${k}" is not used any more`); continue; }
    if (Array.isArray(value) !== (use.one !== null)) { problems.push(`${code}: "${k}" must be ${use.one === null ? "one text" : "[one, other]"}`); continue; }
    const forms = Array.isArray(value) ? value : [value];
    forms.forEach((v, i) => {
      if (!v.trim()) problems.push(`${code}: "${k}" is empty`);
      // "one" may leave the number out ("1 alert" → "une alerte"), so only the last form is strict.
      if ((i === forms.length - 1) && marks(v) !== marks(k)) problems.push(`${code}: "${k}" has other placeholders or tags: "${v}"`);
    });
  }
}
if (process.argv.includes("--missing")) process.exit(0);
if (problems.length) {
  console.error(problems.join("\n") + `\n\n${problems.length} translation problem(s)`);
  process.exit(1);
}
console.log(`✓ ${keys.size} texts, ${catalogues.length} language(s) beside English`);
