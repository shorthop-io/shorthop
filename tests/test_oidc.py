"""Single sign-on (app/oidc.py) against a FAKE OIDC provider: discovery, JWKS, token endpoint
and ID tokens are all made here, so every check the module claims to make is exercised —
and the GOOGLE_* shortcut is the same code with a different issuer."""
import base64
import hashlib
import time
from urllib.parse import parse_qs, urlparse

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from app import config as cfg
from app import oidc
from tests.conftest import make_user

ISSUER = "https://idp.example.com/realms/main"
CLIENT = "shorthop-client"


def _rsa():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


class FakeProvider:
    def __init__(self, issuer=ISSUER, auth_methods=("client_secret_basic",)):
        self.issuer = issuer
        self.key, self.kid = _rsa(), "k1"
        self.auth_methods = list(auth_methods)
        self.doc_issuer = issuer
        self.claims_patch: dict = {}
        self.token_calls: list[dict] = []
        self.jwks_fetches = 0
        self.nonce = ""
        self.sign_key = None   # override: sign with a key that is NOT in the JWKS
        self.alg = "RS256"

    # --- what the provider serves -----------------------------------------------------
    def doc(self):
        base = self.issuer.rstrip("/")
        return {"issuer": self.doc_issuer,
                "authorization_endpoint": base + "/authorize",
                "token_endpoint": base + "/token",
                "jwks_uri": base + "/jwks",
                "token_endpoint_auth_methods_supported": self.auth_methods}

    def jwks(self):
        self.jwks_fetches += 1
        k = jwt.algorithms.RSAAlgorithm.to_jwk(self.key.public_key(), as_dict=True)
        k.update({"kid": self.kid, "use": "sig", "alg": "RS256"})
        return {"keys": [k]}

    def id_token(self):
        now = int(time.time())
        claims = {"iss": self.issuer, "aud": CLIENT, "sub": "123", "iat": now,
                  "exp": now + 300, "nonce": self.nonce, "email": "Ann@Example.com",
                  "email_verified": True}
        claims.update(self.claims_patch)
        claims = {k: v for k, v in claims.items() if v is not None}
        if self.alg == "none":
            return jwt.encode(claims, None, algorithm="none")
        return jwt.encode(claims, self.sign_key or self.key, algorithm=self.alg,
                          headers={"kid": self.kid})


class _Resp:
    def __init__(self, data, status=200):
        self._data, self.status_code, self.text = data, status, str(data)

    def json(self):
        return self._data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(self.status_code)


@pytest.fixture()
def idp(monkeypatch):
    p = FakeProvider()
    _install(monkeypatch, p)
    monkeypatch.setattr(cfg, "OIDC_ISSUER", ISSUER)
    monkeypatch.setattr(cfg, "OIDC_CLIENT_ID", CLIENT)
    monkeypatch.setattr(cfg, "OIDC_CLIENT_SECRET", "s3cret")
    monkeypatch.setattr(cfg, "OIDC_REDIRECT_URL", "")
    monkeypatch.setattr(cfg, "OIDC_ALLOWED_DOMAINS", [])
    monkeypatch.setattr(cfg, "OIDC_BUTTON_LABEL", "Sign in with Example SSO")
    return p


def _install(monkeypatch, p):
    oidc._reset_caches()

    def get(url, **kw):
        if url.endswith("/.well-known/openid-configuration"):
            return _Resp(p.doc())
        if url.endswith("/jwks"):
            return _Resp(p.jwks())
        return _Resp({}, 404)

    def post(url, data=None, auth=None, **kw):
        p.token_calls.append({"url": url, "data": dict(data or {}), "auth": auth})
        return _Resp({"id_token": p.id_token(), "access_token": "x"})

    monkeypatch.setattr(oidc.requests, "get", get)
    monkeypatch.setattr(oidc.requests, "post", post)


def _start(client, path="/auth/sso"):
    r = client.get(path + "?next=/incidents")
    assert r.status_code == 302, r.data
    q = {k: v[0] for k, v in parse_qs(urlparse(r.headers["Location"]).query).items()}
    return r.headers["Location"], q


def _finish(client, idp, q, path="/auth/sso/callback", **override):
    idp.nonce = q["nonce"]
    args = {"state": q["state"], "code": "the-code", **override}
    return client.get(path, query_string=args)


def test_login_page_shows_the_configured_label(client, idp):
    assert b"Sign in with Example SSO" in client.get("/login").data


def test_no_provider_no_button(client, monkeypatch):
    for k in ("OIDC_ISSUER", "GOOGLE_CLIENT_ID"):
        monkeypatch.setattr(cfg, k, "")
    assert b'class="btn"' not in client.get("/login").data
    assert client.get("/auth/sso").status_code == 302
    assert client.get("/auth/sso").headers["Location"].endswith("/login")


def test_full_flow_signs_in_an_invited_user(client, idp):
    make_user("ann@example.com")
    loc, q = _start(client)
    assert loc.startswith(ISSUER + "/authorize?")
    assert q["client_id"] == CLIENT and q["response_type"] == "code"
    assert q["code_challenge_method"] == "S256"
    assert q["redirect_uri"].endswith("/auth/sso/callback")
    assert "prompt" not in q and "access_type" not in q   # Google-only parameters

    r = _finish(client, idp, q)
    assert r.status_code == 302 and r.headers["Location"].endswith("/incidents")

    call = idp.token_calls[0]
    # client_secret_basic: the secret travels in the Authorization header, not the body.
    assert call["auth"] == (CLIENT, "s3cret") and "client_secret" not in call["data"]
    # The PKCE verifier sent at exchange time hashes to the challenge sent at the start.
    v = call["data"]["code_verifier"].encode()
    assert base64.urlsafe_b64encode(hashlib.sha256(v).digest()).decode().rstrip("=") \
        == q["code_challenge"]
    assert call["data"]["redirect_uri"] == q["redirect_uri"]

    assert client.get("/api/v1/me").json["email"] == "ann@example.com"


def test_client_secret_post_when_the_provider_offers_it(client, idp):
    idp.auth_methods = ["client_secret_post", "client_secret_basic"]
    make_user("ann@example.com")
    _, q = _start(client)
    assert _finish(client, idp, q).status_code == 302
    call = idp.token_calls[0]
    assert call["auth"] is None and call["data"]["client_secret"] == "s3cret"


def test_no_auto_provisioning(client, idp):
    _, q = _start(client)
    r = _finish(client, idp, q)
    assert r.status_code == 403 and b"no Shorthop account" in r.data


@pytest.mark.parametrize("patch", [
    {"email_verified": False},
    {"email_verified": None},          # absent
    {"aud": "someone-else"},
    {"aud": [CLIENT, "other"]},        # several audiences and no azp naming us
    {"iss": "https://evil.example.com"},
    {"exp": int(time.time()) - 3600},
    {"nonce": "replayed"},
])
def test_bad_id_tokens_are_refused(client, idp, patch):
    make_user("ann@example.com")
    _, q = _start(client)
    idp.nonce = q["nonce"]
    idp.claims_patch = patch
    r = client.get("/auth/sso/callback", query_string={"state": q["state"], "code": "c"})
    assert r.status_code == 400
    assert client.get("/api/v1/me").status_code == 401


def test_several_audiences_with_azp_is_accepted(client, idp):
    make_user("ann@example.com")
    idp.claims_patch = {"aud": [CLIENT, "other"], "azp": CLIENT}
    _, q = _start(client)
    assert _finish(client, idp, q).status_code == 302


def test_a_token_signed_with_a_key_not_in_the_jwks_is_refused(client, idp):
    make_user("ann@example.com")
    idp.sign_key = _rsa()
    _, q = _start(client)
    assert _finish(client, idp, q).status_code == 400


def test_unsigned_token_is_refused(client, idp):
    make_user("ann@example.com")
    idp.alg = "none"
    _, q = _start(client)
    assert _finish(client, idp, q).status_code == 400


def test_state_mismatch_is_refused_and_nothing_is_exchanged(client, idp):
    _, q = _start(client)
    r = _finish(client, idp, q, state="forged")
    assert r.status_code == 400 and not idp.token_calls


def test_a_callback_cannot_be_replayed(client, idp):
    make_user("ann@example.com")
    _, q = _start(client)
    assert _finish(client, idp, q).status_code == 302
    assert _finish(client, idp, q).status_code == 400


def test_cancel_at_the_provider(client, idp):
    _, q = _start(client)
    r = client.get("/auth/sso/callback", query_string={"state": q["state"],
                                                        "error": "access_denied"})
    assert r.status_code == 400 and b"cancelled" in r.data


def test_allowed_domains(client, idp, monkeypatch):
    monkeypatch.setattr(cfg, "OIDC_ALLOWED_DOMAINS", ["corp.example"])
    make_user("ann@example.com")
    _, q = _start(client)
    r = _finish(client, idp, q)
    assert r.status_code == 400 and b"domain" in r.data


def test_discovery_issuer_must_match(client, idp):
    idp.doc_issuer = "https://somewhere-else.example.com"
    r = client.get("/auth/sso")
    assert r.status_code == 503 and b"password" in r.data


def test_insecure_issuer_is_refused(client, idp, monkeypatch):
    monkeypatch.setattr(cfg, "OIDC_ISSUER", "http://idp.example.com")
    assert client.get("/auth/sso").status_code == 503


def test_key_rotation_refetches_the_jwks_once(client, idp, monkeypatch):
    make_user("ann@example.com")
    _, q = _start(client)
    assert _finish(client, idp, q).status_code == 302
    assert idp.jwks_fetches == 1
    client.post("/logout")

    idp.key, idp.kid = _rsa(), "k2"     # the provider rotates its signing key
    monkeypatch.setattr(oidc, "JWKS_MIN_REFETCH", 0)
    _, q = _start(client)
    assert _finish(client, idp, q).status_code == 302
    assert idp.jwks_fetches == 2


def test_unknown_kid_does_not_hammer_the_provider(client, idp):
    make_user("ann@example.com")
    _, q = _start(client)
    assert _finish(client, idp, q).status_code == 302
    idp.kid = "never-published"
    for _ in range(3):
        _, q = _start(client)
        _finish(client, idp, q)
    # The JWKS was fetched under JWKS_MIN_REFETCH ago: junk kids cause no refetch at all.
    assert idp.jwks_fetches == 1


# --- the GOOGLE_* shortcut ------------------------------------------------------------

@pytest.fixture()
def google(monkeypatch):
    p = FakeProvider(issuer=oidc.GOOGLE_ISSUER,
                     auth_methods=("client_secret_post", "client_secret_basic"))
    _install(monkeypatch, p)
    monkeypatch.setattr(cfg, "OIDC_ISSUER", "")
    monkeypatch.setattr(cfg, "OIDC_BUTTON_LABEL", "")
    monkeypatch.setattr(cfg, "GOOGLE_CLIENT_ID", CLIENT)
    monkeypatch.setattr(cfg, "GOOGLE_CLIENT_SECRET", "g-secret")
    monkeypatch.setattr(cfg, "GOOGLE_REDIRECT_URL", "")
    monkeypatch.setattr(cfg, "GOOGLE_ALLOWED_DOMAINS", [])
    return p


def test_google_settings_still_work_on_the_old_paths(client, google):
    make_user("ann@example.com")
    page = client.get("/login").data
    assert b"Sign in with Google" in page and b"/auth/google" in page

    loc, q = _start(client, "/auth/google")
    assert loc.startswith(oidc.GOOGLE_ISSUER + "/authorize?")
    assert q["redirect_uri"].endswith("/auth/google/callback")   # already registered at Google
    assert q["prompt"] == "select_account" and q["access_type"] == "online"

    google.claims_patch = {"iss": "accounts.google.com"}           # Google's scheme-less iss
    r = _finish(client, google, q, path="/auth/google/callback")
    assert r.status_code == 302
    assert google.token_calls[0]["data"]["client_secret"] == "g-secret"


def test_oidc_wins_over_google_when_both_are_set(client, idp, monkeypatch):
    monkeypatch.setattr(cfg, "GOOGLE_CLIENT_ID", "g")
    monkeypatch.setattr(cfg, "GOOGLE_CLIENT_SECRET", "g")
    assert oidc.provider().issuer == ISSUER
