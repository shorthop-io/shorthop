/** Which language this browser shows, and fetching its words. Web only.
 *
 *  The choice lives on the person's account (My account → Profile). The browser keeps a copy, so
 *  the page starts in the right language without first asking the server who is signed in. */
import { fromDevice, isLang, language, setLanguage, type Catalogue, type Lang } from ".";

const LS_KEY = "shorthop.language";   // a code, or "" = the device's

/** Each language is a file of its own: nobody downloads the ones they do not read. */
const CATALOGUES: Record<Exclude<Lang, "en">, () => Promise<{ default: Catalogue }>> = {
  fr: () => import("./fr"),
  it: () => import("./it"),
  es: () => import("./es"),
  de: () => import("./de"),
  pt: () => import("./pt"),
};

export const deviceLanguage = (): Lang => fromDevice(navigator.languages ?? [navigator.language]);
const resolve = (choice: string | null | undefined): Lang => (isLang(choice) ? choice : deviceLanguage());

/** Before the app's modules load (main.tsx). A catalogue that cannot be fetched leaves English:
 *  the page must open during an incident whatever happens to its words. */
export async function start(): Promise<void> {
  let lang = resolve(localStorage.getItem(LS_KEY));
  let words: Catalogue = {};
  if (lang !== "en") {
    try { words = (await CATALOGUES[lang]()).default; } catch { lang = "en"; failed = true; }
  }
  setLanguage(lang, words, navigator.languages ?? []);
  document.documentElement.lang = lang;
}
let failed = false;

/** The account's choice is known now: keep it, and start again if this page is in another
 *  language. Never twice for the same reason: only when the copy was really kept, and not when
 *  the words could not be fetched. */
export function follow(choice: string | null | undefined): void {
  localStorage.setItem(LS_KEY, choice ?? "");
  if (failed || localStorage.getItem(LS_KEY) !== (choice ?? "")) return;
  if (resolve(choice) !== language()) window.location.reload();
}
