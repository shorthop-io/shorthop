"""Single sign-on for Shorthop — OpenID Connect against any provider, no broker.

Generalised from the Google-only `google_oidc.py` (copied from dbdeck). Google is now just one
issuer: the GOOGLE_* settings still work and resolve to https://accounts.google.com.

A **confidential** client: the authorization code is exchanged server-side with the client
secret, the ID token is verified once to learn who the caller is and thrown away, and only
Shorthop's own session cookie lives in the browser.

* **Endpoints come from the provider's discovery document** (`<issuer>/.well-known/
  openid-configuration`) and keys from its JWKS — nothing provider-specific is hardcoded, so
  Authentik, Keycloak, Okta, Entra ID, Zitadel … all work with the same four settings.
* **The ID token is checked here, not trusted**: signature against the JWKS (asymmetric
  algorithms only — never `none`, never HS*), `iss`, `aud` (+ `azp` when there are several
  audiences), `exp`/`iat`, and our per-request `nonce`. State + PKCE as before.
* **No auto-provisioning.** The output is a verified email; `auth.find_user_by_email` must
  already know it. The provider answers *who*, the users row answers *what they may do*.
* **The break-glass password stays.** Shorthop is what pages people during an outage; if the
  identity provider — often running on the very platform that is down — breaks, an SSO-only
  paging tool locks everybody out at exactly the wrong moment.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import logging
import secrets as _secrets
import threading
import time
from dataclasses import dataclass
from urllib.parse import urlencode, urlparse

import jwt
import requests
from flask import session, url_for

from . import config as cfg
from .i18n import text

logger = logging.getLogger(__name__)

GOOGLE_ISSUER = "https://accounts.google.com"
# Google signs some ID tokens with the scheme-less issuer; both are Google (OIDC spec §3.1.3.7
# allows exactly this for Google, and google-auth accepted both).
_GOOGLE_ISSUERS = (GOOGLE_ISSUER, "accounts.google.com")

# Minimum that answers "who is this". `profile` is not needed: the user row carries the name.
SCOPES = "openid email"

HTTP_TIMEOUT = 10
DISCOVERY_TTL = 3600
# A token signed with a key we do not hold triggers one JWKS refetch (key rotation) — but not
# more often than this, so a stream of junk tokens cannot make us hammer the provider.
JWKS_MIN_REFETCH = 60
CLOCK_SKEW = 60

# Asymmetric only. `none` would accept an unsigned token; HS* would make the client secret the
# verification key, which the discovery document cannot vouch for.
_ALGORITHMS = ["RS256", "RS384", "RS512", "PS256", "PS384", "PS512",
               "ES256", "ES384", "ES512", "EdDSA"]

# Session keys holding the in-flight flow's one-time values.
_STATE = "oidc_state"
_NONCE = "oidc_nonce"
_VERIFIER = "oidc_verifier"
_NEXT = "oidc_next"
_REDIRECT = "oidc_redirect"


class SSOError(Exception):
    """A caller-safe failure: the message is rendered on the login page verbatim, so it must
    never carry protocol detail. The diagnosis goes to the log instead."""


# Kept for anything that still catches the old name.
GoogleAuthError = SSOError


@dataclass(frozen=True)
class Provider:
    key: str              # "google" | "oidc" — audit action suffix and callback route
    issuer: str
    client_id: str
    client_secret: str
    redirect_url: str     # explicit; "" = derive from the callback route
    allowed_domains: tuple[str, ...]
    label: str

    @property
    def is_google(self) -> bool:
        return self.issuer.rstrip("/") == GOOGLE_ISSUER


def provider() -> Provider | None:
    """The configured provider, or None.

    OIDC_* wins over GOOGLE_* when both are set. Both halves of the client must be present —
    an id with no secret cannot complete the exchange, and a half-configured button that
    always fails is worse than no button."""
    if cfg.OIDC_ISSUER:
        if not (cfg.OIDC_CLIENT_ID and cfg.OIDC_CLIENT_SECRET):
            return None
        issuer = cfg.OIDC_ISSUER
        google = issuer.rstrip("/") == GOOGLE_ISSUER
        return Provider(
            key="oidc",
            issuer=issuer,
            client_id=cfg.OIDC_CLIENT_ID,
            client_secret=cfg.OIDC_CLIENT_SECRET,
            redirect_url=cfg.OIDC_REDIRECT_URL,
            allowed_domains=tuple(cfg.OIDC_ALLOWED_DOMAINS),
            label=cfg.OIDC_BUTTON_LABEL or ("Sign in with Google" if google else "Sign in with SSO"),
        )
    if cfg.GOOGLE_CLIENT_ID and cfg.GOOGLE_CLIENT_SECRET:
        return Provider(
            key="google",
            issuer=GOOGLE_ISSUER,
            client_id=cfg.GOOGLE_CLIENT_ID,
            client_secret=cfg.GOOGLE_CLIENT_SECRET,
            redirect_url=cfg.GOOGLE_REDIRECT_URL,
            allowed_domains=tuple(cfg.GOOGLE_ALLOWED_DOMAINS),
            label=cfg.OIDC_BUTTON_LABEL or "Sign in with Google",
        )
    return None


def enabled() -> bool:
    return provider() is not None


def login_endpoint() -> str:
    """The route that starts the flow (the login button's target)."""
    p = provider()
    return "web.google_login" if p and p.key == "google" else "web.sso_login"


def redirect_uri(p: Provider) -> str:
    """The URI the provider sends the browser back to. Must match a registered one exactly.

    A GOOGLE_* install keeps /auth/google/callback — that is the URI already registered on
    existing Google clients."""
    if p.redirect_url:
        return p.redirect_url
    endpoint = "web.google_callback" if p.key == "google" else "web.sso_callback"
    return url_for(endpoint, _external=True)


# --- discovery + JWKS ---------------------------------------------------------------------

_lock = threading.Lock()
_discovery: dict[str, tuple[float, dict]] = {}
_jwks: dict[str, tuple[float, jwt.PyJWKSet | None]] = {}


def _reset_caches() -> None:
    """Tests, and a changed issuer."""
    with _lock:
        _discovery.clear()
        _jwks.clear()


def _secure(url: str) -> bool:
    """https, or plain http on loopback (a provider running next to Shorthop in dev)."""
    u = urlparse(url)
    if u.scheme == "https":
        return bool(u.netloc)
    return u.scheme == "http" and u.hostname in ("localhost", "127.0.0.1", "::1")


def _get_json(url: str) -> dict:
    resp = requests.get(url, timeout=HTTP_TIMEOUT, headers={"Accept": "application/json"})
    resp.raise_for_status()
    data = resp.json()
    if not isinstance(data, dict):
        raise ValueError("not a JSON object")
    return data


def discovery(p: Provider) -> dict:
    """The provider's discovery document, cached for an hour. A failed refresh serves the
    last good copy — sign-in should not break because the provider blinked once."""
    issuer = p.issuer.rstrip("/")
    now = time.monotonic()
    with _lock:
        hit = _discovery.get(issuer)
    if hit and now - hit[0] < DISCOVERY_TTL:
        return hit[1]

    url = issuer + "/.well-known/openid-configuration"
    try:
        if not _secure(url):
            raise ValueError("issuer must be https")
        doc = _get_json(url)
        # OIDC Discovery §4.3: the document's issuer MUST be the one we asked. Compared
        # without a trailing slash (Authentik's has one; people type it without).
        if str(doc.get("issuer", "")).rstrip("/") != issuer:
            raise ValueError(f"discovery issuer {doc.get('issuer')!r} != configured {issuer!r}")
        for k in ("authorization_endpoint", "token_endpoint", "jwks_uri"):
            if not _secure(str(doc.get(k, ""))):
                raise ValueError(f"discovery {k} missing or not https")
    except Exception:  # noqa: BLE001 — any failure is one answer: use the cache or refuse.
        logger.exception("oidc discovery failed for %s", issuer)
        if hit:
            return hit[1]
        raise SSOError(text("Could not reach the sign-in provider. Use the password sign-in below, or try again shortly.")) from None

    with _lock:
        _discovery[issuer] = (now, doc)
    return doc


def _signing_key(jwks_uri: str, kid: str | None) -> jwt.PyJWK:
    """The JWKS key for `kid`, refetching once (rate-limited) when it is unknown — that is how
    a provider's key rotation reaches us without a restart."""
    def find(ks: jwt.PyJWKSet | None) -> jwt.PyJWK | None:
        if ks is None:
            return None
        keys = [k for k in ks.keys if getattr(k, "public_key_use", None) in (None, "sig")]
        if kid is None:
            return keys[0] if len(keys) == 1 else None
        return next((k for k in keys if k.key_id == kid), None)

    with _lock:
        hit = _jwks.get(jwks_uri)
    key = find(hit[1] if hit else None)
    if key is not None:
        return key
    if hit and time.monotonic() - hit[0] < JWKS_MIN_REFETCH:
        raise SSOError(text("Could not verify the sign-in provider's response."))

    try:
        ks = jwt.PyJWKSet.from_dict(_get_json(jwks_uri))
    except Exception:  # noqa: BLE001
        logger.exception("oidc jwks fetch failed (%s)", jwks_uri)
        ks = hit[1] if hit else None
    with _lock:
        _jwks[jwks_uri] = (time.monotonic(), ks)
    key = find(ks)
    if key is None:
        logger.warning("oidc: no signing key for kid=%s at %s", kid, jwks_uri)
        raise SSOError(text("Could not verify the sign-in provider's response."))
    return key


# --- the flow -----------------------------------------------------------------------------

def begin(next_path: str = "") -> str:
    """Start the flow: stash the one-time values in the session, return the provider URL.

    `state` binds the callback to this browser session (CSRF), `nonce` binds the ID token to
    this request (replay), and PKCE binds the code to this process. PKCE is not strictly
    required for a confidential client, but it is ~6 lines and closes code interception even
    if the client secret ever leaks."""
    p = provider()
    if p is None:
        raise SSOError(text("Single sign-on is not configured."))
    doc = discovery(p)

    verifier = _secrets.token_urlsafe(64)
    # S256 per RFC 7636 — a protocol transform, not password hashing.
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode()).digest()
    ).decode().rstrip("=")

    state = _secrets.token_urlsafe(32)
    nonce = _secrets.token_urlsafe(32)
    redirect = redirect_uri(p)
    session[_STATE] = state
    session[_NONCE] = nonce
    session[_VERIFIER] = verifier
    session[_NEXT] = next_path or ""
    # The exchange must send the SAME redirect_uri the authorization used.
    session[_REDIRECT] = redirect

    params = {
        "client_id": p.client_id,
        "redirect_uri": redirect,
        "response_type": "code",
        "scope": SCOPES,
        "state": state,
        "nonce": nonce,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    }
    if p.is_google:
        # Always ask which account — an admin console is where silently reusing whichever
        # Google session the browser holds is the wrong default. No refresh token wanted.
        # Google-only: other providers either ignore these or reject unknown prompt values.
        params["prompt"] = "select_account"
        params["access_type"] = "online"
    endpoint = str(doc["authorization_endpoint"])
    return endpoint + ("&" if "?" in endpoint else "?") + urlencode(params)


def _take(key: str) -> str:
    """Pop a one-time session value — consumed whether or not the flow then succeeds, so a
    replayed callback cannot reuse it."""
    return str(session.pop(key, "") or "")


def complete(args) -> tuple[str, str]:
    """Finish the flow from the callback's query args.

    Returns `(verified_lowercased_email, next_path)`; raises `SSOError` with a user-facing
    message on every failure path."""
    state = _take(_STATE)
    nonce = _take(_NONCE)
    verifier = _take(_VERIFIER)
    next_path = _take(_NEXT)
    redirect = _take(_REDIRECT)

    p = provider()
    if p is None:
        raise SSOError(text("Single sign-on is not configured."))

    if args.get("error"):
        # access_denied is the ordinary "user clicked cancel", not an incident.
        logger.info("sso sign-in returned error=%s", args.get("error"))
        raise SSOError(text("Sign-in was cancelled."))

    got_state = str(args.get("state", "") or "")
    if not state or not got_state or not hmac.compare_digest(state, got_state):
        logger.warning("sso callback state mismatch (session=%s, query=%s)",
                       bool(state), bool(got_state))
        raise SSOError(
            text("Sign-in could not be verified (the request did not match this browser session). Please try again.")
        )

    code = str(args.get("code", "") or "")
    if not code:
        raise SSOError(text("The sign-in provider did not return an authorization code."))

    doc = discovery(p)
    claims = _verify_id_token(p, doc, _exchange(p, doc, code, verifier,
                                                redirect or redirect_uri(p)))

    if not nonce or not hmac.compare_digest(str(claims.get("nonce", "") or ""), nonce):
        logger.warning("sso id_token nonce mismatch")
        raise SSOError(text("Sign-in could not be verified. Please try again."))

    # `True` only — some providers send the string "true", which we accept; anything else
    # (absent, false) is an address nobody proved they control.
    if claims.get("email_verified") not in (True, "true"):
        raise SSOError(text("That account's email address is not verified."))

    email = str(claims.get("email", "") or "").strip().lower()
    if "@" not in email:
        raise SSOError(text("The sign-in provider did not return an email address."))

    if p.allowed_domains and email.rsplit("@", 1)[-1] not in p.allowed_domains:
        logger.warning("sso sign-in refused for out-of-domain address")
        raise SSOError(text("That email domain may not sign in to Shorthop."))

    return email, next_path


def _exchange(p: Provider, doc: dict, code: str, verifier: str, redirect: str) -> str:
    """Swap the authorization code for an ID token. Returns the raw JWT."""
    data = {
        "code": code,
        "redirect_uri": redirect,
        "grant_type": "authorization_code",
        "code_verifier": verifier,
    }
    auth = None
    methods = doc.get("token_endpoint_auth_methods_supported") or ["client_secret_basic"]
    if "client_secret_post" in methods:
        data["client_id"] = p.client_id
        data["client_secret"] = p.client_secret
    else:
        # The spec's default. requests form-encodes the pair per RFC 6749 §2.3.1.
        auth = (p.client_id, p.client_secret)
    try:
        resp = requests.post(str(doc["token_endpoint"]), data=data, auth=auth,
                             timeout=HTTP_TIMEOUT, headers={"Accept": "application/json"})
    except requests.RequestException:
        logger.exception("sso token exchange: transport failure")
        raise SSOError(text("Could not reach the sign-in provider to complete sign-in.")) from None

    if resp.status_code != 200:
        # The body names the real cause (redirect_uri_mismatch, invalid_client, …) and is the
        # single most useful line when wiring this up — log it, never show it.
        logger.warning("sso token exchange failed: HTTP %s %s",
                       resp.status_code, resp.text[:500])
        raise SSOError(text("The sign-in provider rejected the sign-in attempt."))

    try:
        raw = (resp.json() or {}).get("id_token", "")
    except ValueError:
        raw = ""
    if not raw:
        logger.warning("sso token response carried no id_token")
        raise SSOError(text("The sign-in provider's response was incomplete."))
    return raw


def _verify_id_token(p: Provider, doc: dict, raw: str) -> dict:
    """Signature (JWKS), iss, aud, exp, iat. The nonce is checked by the caller."""
    try:
        header = jwt.get_unverified_header(raw)
        alg = header.get("alg")
        if alg not in _ALGORITHMS:
            raise jwt.InvalidAlgorithmError(f"alg {alg!r} not allowed")
        key = _signing_key(str(doc["jwks_uri"]), header.get("kid"))
        claims = jwt.decode(
            raw, key, algorithms=[alg], audience=p.client_id,
            leeway=CLOCK_SKEW,
            options={"require": ["iss", "aud", "exp", "iat", "sub"], "verify_iss": False},
        )
        iss = str(claims.get("iss", ""))
        accepted = _GOOGLE_ISSUERS if p.is_google else (str(doc["issuer"]),)
        if iss not in accepted:
            raise jwt.InvalidIssuerError(f"iss {iss!r}")
        # Several audiences: OIDC Core §3.1.3.7 — azp must then name us.
        aud = claims.get("aud")
        if isinstance(aud, list) and len(aud) > 1 and claims.get("azp") != p.client_id:
            raise jwt.InvalidAudienceError("azp does not name this client")
        return claims
    except SSOError:
        raise
    except Exception:  # noqa: BLE001 — any verification failure is one answer: refuse.
        logger.exception("sso id_token verification failed")
        raise SSOError(text("Could not verify the sign-in provider's response.")) from None
