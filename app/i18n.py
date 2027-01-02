"""Languages on the server (M8): what the server itself words for a person. The sign-in page, and
everything that wakes people: push, texts, calls, email and Slack. The web has its own, larger word
list (web/src/i18n/).

As on the web, the English text is the key, and a text with no translation stays English. `##` and
what follows is a note for the translator ("Resolved##alert"), never shown.

Errors are kept in English and said in the reader's language on the way out (`Said`, `stored`).

Whose language:
  * a person: `for_user()` = their own choice, else the installation's default (Settings → Language)
  * a shared channel, a phone channel: `default()`
  * an answer of the API: `of_reader()` = what the web or the app asks for, else English
Stays English: the API for everything else, webhook JSON, Jira, logs, the timeline, and whatever a customer or their
monitoring wrote.
"""
from __future__ import annotations

import datetime as dt
import functools
import re

from flask import has_request_context, request

from .words import de, es, fr, it, pt

# The same codes as LANGUAGES in web/src/i18n/index.ts (tests/test_languages.py compares them).
# Portuguese is that of Brazil.
LANGUAGES = ("en", "fr", "it", "es", "de", "pt")
READER_HEADER = "X-Shorthop-Language"

# English text -> translation, a file per language. A count's translation is a pair, (one, other), under
# the "other" English text.
_WORDS: dict[str, dict[str, str | tuple[str, str]]] = {
    "fr": fr.WORDS, "it": it.WORDS, "es": es.WORDS, "de": de.WORDS, "pt": pt.WORDS,
}

# What marshmallow says of a form it refuses, as this API can provoke it.
FORM_ERRORS = (
    "Missing data for required field.", "Field may not be null.", "Invalid input.", "Invalid input type.",
    "Invalid value.", "Not a valid string.", "Not a valid integer.", "Not a valid number.", "Not a valid boolean.",
    "Not a valid datetime.", "Not a valid date.", "Not a valid list.", "Not a valid mapping type.",
    "Not a valid email address.", "Not a valid URL.", "Unknown field.", "String does not match expected pattern.",
    "Shorter than minimum length {min}.", "Longer than maximum length {max}.",
    "Length must be between {min} and {max}.", "Length must be {equal}.", "Must be one of: {choices}.",
    "Must be greater than or equal to {min}.", "Must be less than or equal to {max}.",
    "Must be greater than or equal to {min} and less than or equal to {max}.",
)

# (weekdays from Monday, months), as short as they are written in a date.
_DATES = {
    "en": ("Mon Tue Wed Thu Fri Sat Sun".split(),
           "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()),
    "fr": ("lun. mar. mer. jeu. ven. sam. dim.".split(),
           "janv. févr. mars avr. mai juin juil. août sept. oct. nov. déc.".split()),
    "it": ("lun mar mer gio ven sab dom".split(),
           "gen feb mar apr mag giu lug ago set ott nov dic".split()),
    "es": ("lun mar mié jue vie sáb dom".split(),
           "ene feb mar abr may jun jul ago sept oct nov dic".split()),
    "de": ("Mo Di Mi Do Fr Sa So".split(),
           "Jan. Feb. März Apr. Mai Juni Juli Aug. Sept. Okt. Nov. Dez.".split()),
    "pt": ("seg. ter. qua. qui. sex. sáb. dom.".split(),
           "jan. fev. mar. abr. mai. jun. jul. ago. set. out. nov. dez.".split()),
}
# Whether a count takes the first form.
_ONE = {"fr": lambda n: abs(n) < 2, "pt": lambda n: abs(n) < 2}


def tr(lang: str, text: str, /, **values) -> str:
    out = _WORDS.get(lang, {}).get(text, text)
    out = out.partition("##")[0] if out is text else out
    return out.format(**{k: say(lang, v) for k, v in values.items()}) if values else out


def tn(lang: str, one: str, other: str, n: int, /, **values) -> str:
    """A text with a count, which is its {n}."""
    pair = _WORDS.get(lang, {}).get(other)
    is_one = _ONE.get(lang, lambda x: x == 1)(n) if pair else n == 1
    first, second = pair or (one, other)
    return (first if is_one else second).format(n=n, **{k: say(lang, v) for k, v in values.items()})


class Text(str):
    """An English text that can still be said in another language: for what is worded once and
    read by several people, like a line in every Slack thread of an incident. Anywhere else it is
    simply the English string. Its values may be Texts too."""
    say_in = None       # lang -> str


def text(template: str, /, **values) -> Text:
    t = Text(tr("en", template, **values))
    t.say_in = lambda lang: tr(lang, template, **values)
    return t


def thing(name: str) -> Text:
    """What an id names, as in "team not found"."""
    return text(f"{name}##thing")


def count(one: str, other: str, n: int, /, **values) -> Text:
    t = Text(tn("en", one, other, n, **values))
    t.say_in = lambda lang: tn(lang, one, other, n, **values)
    return t


def listed(parts, sep: str = ", ") -> Text:
    """Several texts in a row."""
    t = Text(sep.join(parts))
    t.say_in = lambda lang: sep.join(say(lang, p) for p in parts)
    return t


def say(lang: str, value):
    """`value` in this language when it is a Text; as it is when it is not."""
    if isinstance(value, Text):
        return value.say_in(lang) if value.say_in else str(value)
    return value


def said(e: Exception) -> str:
    """An exception's message, still a Text when it was raised with one: str() would lose that."""
    return e.args[0] if e.args and isinstance(e.args[0], Text) else str(e)


@functools.lru_cache(maxsize=None)
def _patterns(lang: str) -> list[tuple[re.Pattern, str]]:
    """Every text without a count as a pattern, the most specific first."""
    out = []
    for key, words in _WORDS.get(lang, {}).items():
        parts = re.split(r"\{(\w+)\}", key.partition("##")[0].replace("{{", "\0").replace("}}", "\1"))
        plain = [x.replace("\0", "{").replace("\1", "}") for x in parts[::2]]
        if isinstance(words, tuple) or not any(re.search(r"[^\W\d_]{2}", x) for x in plain):
            continue
        body, seen = re.escape(plain[0]), set()
        for name, lit in zip(parts[1::2], plain[1:]):
            body += (f"(?P={name})" if name in seen else f"(?P<{name}>.+?)") + re.escape(lit)
            seen.add(name)
        out.append((sum(map(len, plain)), re.compile(body, re.S), key))
    return [(rx, key) for _, rx, key in sorted(out, key=lambda x: -x[0])]


def stored(lang: str, english: str | None, depth: int = 3) -> str | None:
    """What was stored in English (a delivery's error, a component's reason) in this language, by
    recognising which text it is. What nobody here worded, like a provider's answer, stays as it is."""
    if not english or lang not in _WORDS or not depth:
        return english
    for rx, key in _patterns(lang):
        if m := rx.fullmatch(english):
            return tr(lang, key, **{k: stored(lang, v, depth - 1) for k, v in m.groupdict().items()})
    return english


def deep(lang: str, value):
    """`value` with every text in it said in this language: an answer's errors are nested."""
    if isinstance(value, dict):
        return {k: deep(lang, v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [deep(lang, v) for v in value]
    if isinstance(value, Text) and value.say_in:
        return value.say_in(lang)
    return stored(lang, value) if isinstance(value, str) else value


def date(lang: str, t: dt.datetime, form: str = "{day} {d:02d} {month} {t:%H:%M}") -> str:
    days, months = _DATES.get(lang, _DATES["en"])
    if lang == "de":
        form = form.replace("{d:02d}", "{d}.")       # "Do 31. Dez. 14:30"
    return form.format(day=days[t.weekday()], d=t.day, month=months[t.month - 1], t=t)


def known(lang: str | None) -> str | None:
    return lang if lang in LANGUAGES else None


def default() -> str:
    """The installation's language: shared channels, and people who have not chosen their own."""
    from . import settings
    return known(settings.get("default_language")) or "en"


def for_user(user) -> str:
    return (known(user.language) if user is not None else None) or default()


def of_reader() -> str:
    """The language an API answer is read in: the web and the phone app name it with every request.
    Anything else that calls the API gets English, which is what a script can rely on."""
    return known(request.headers.get(READER_HEADER)) if has_request_context() and known(
        request.headers.get(READER_HEADER)) else "en"


def of_request() -> str:
    """The browser's language: all that is known before somebody has signed in."""
    return request.accept_languages.best_match(LANGUAGES, default="en")
