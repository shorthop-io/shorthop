/** The reader's language. Pure and platform-free: the phone app copies this file verbatim.
 *
 *  THE ENGLISH TEXT IS THE KEY: `tr("Save")`. English needs no catalogue; the others are one file
 *  each, checked in the build by scripts/i18n.mjs. A text with no translation shows in English.
 *
 *    tr("Silenced until {time}", { time })            a value
 *    tn(n, "{n} alert", "{n} alerts")                a count; `{n}` is filled in
 *    <T k="See <a>Routing</a>." c={{ a: … }} />      a link or bold inside a sentence (T.tsx)
 *    tr("resolved##alert")                            same English, another word elsewhere: what
 *                                                    follows ## is for the translator, never shown
 *    word(alert.status)                              a word the server sent (words.ts)
 *
 *  ⚠️ Whole sentences, never pieces glued together: word order differs between languages.
 *  ⚠️ The language is set BEFORE the app's modules load (main.tsx), so a module-level constant may
 *  call tr(). Changing language therefore reloads the page. The phone app does not reload (a tap on
 *  Acknowledge must not be lost), so in a file it shares (api.ts, schedule.ts) such a constant is a
 *  getter or a function. */

/** Each language by its own name, so somebody lost in the wrong one still finds theirs. */
export const LANGUAGES = [
  { code: "en", name: "English" },
  { code: "fr", name: "Français" },
  { code: "it", name: "Italiano" },
  { code: "es", name: "Español" },
  { code: "de", name: "Deutsch" },
  { code: "pt", name: "Português (Brasil)" },
] as const;
export type Lang = (typeof LANGUAGES)[number]["code"];

/** English → translation; a count → [one, other]. */
export type Catalogue = Record<string, string | [string, string]>;
export type Values = Record<string, string | number | null | undefined>;

let lang: Lang = "en";
let words: Catalogue = {};
let formats: string | undefined;

export const isLang = (v: unknown): v is Lang => LANGUAGES.some((l) => l.code === v);

/** The first of the device's languages we have (["sv-SE", "fr-CH"] → "fr"), else English. */
export function fromDevice(tags: readonly string[]): Lang {
  for (const tag of tags) {
    const code = tag.toLowerCase().split("-")[0];
    if (isLang(code)) return code;
  }
  return "en";
}

export function setLanguage(l: Lang, catalogue: Catalogue, device: readonly string[] = []) {
  lang = l;
  words = catalogue;
  // Dates follow the language, in the device's own flavour of it when it has one (en-GB, fr-CH).
  // Reading English on a Swedish device keeps the device's own date format, as before.
  formats = device.find((d) => d.toLowerCase().split("-")[0] === l) ?? (l === "en" ? undefined : l);
}

export const language = (): Lang => lang;
/** For toLocaleString and friends. undefined = the device's own. */
export const locale = (): string | undefined => formats;

const shown = (key: string) => { const i = key.indexOf("##"); return i < 0 ? key : key.slice(0, i); };

export function fill(text: string, values?: Values): string {
  return values ? text.replace(/\{(\w+)\}/g, (all, k) => (k in values ? String(values[k] ?? "") : all)) : text;
}

/** The translated text with its placeholders still in it (for <T>). */
export function raw(key: string): string {
  const v = words[key];
  return typeof v === "string" ? v : shown(key);
}

export const tr = (key: string, values?: Values): string => fill(raw(key), values);

/** French (and Brazilian Portuguese) say "0 alerte": none counts as one. */
const isOne = (n: number) => (lang === "fr" || lang === "pt" ? Math.abs(n) < 2 : n === 1);

/** The right form of a count, with its placeholders still in it (for <T>). */
export function rawCount(n: number, one: string, other: string): string {
  const v = words[other];
  const [a, b] = Array.isArray(v) ? v : [shown(one), shown(other)];
  return isOne(n) ? a : b;
}

export const tn = (n: number, one: string, other: string, values?: Values): string =>
  fill(rawCount(n, one, other), { n, ...values });

/** A word from the server (a status, a role): translated when words.ts lists it, else as it came. */
export function word(value: string | null | undefined, context = ""): string {
  if (!value) return "";
  const v = words[context ? `${value}##${context}` : value];
  return typeof v === "string" ? v : value;
}
