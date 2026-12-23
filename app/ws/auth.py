import base64
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

from aiohttp import web

_DEFAULT_EMAIL = "nguyenhongsang0207@gmail.com"
# PBKDF2-HMAC-SHA256 (200,000 iterations, salted). Never store plaintext password in source.
_DEFAULT_PW_HASH = "pbkdf2_sha256$200000$cmdKquu9IMj5DHxqXqvx3A==$ix5dpcCTBdIid6X9IVmGKqQ9vBxDtEMLUTjpYC7kods="

SESSION_COOKIE_NAME = "zbot_sess"
try:
    SESSION_TTL_SECONDS = max(3600, int(os.environ.get("SESSION_TTL_SECONDS", str(30 * 24 * 3600))))
except Exception:
    SESSION_TTL_SECONDS = 30 * 24 * 3600
_RATE_WINDOW_SECONDS = 300
_RATE_MAX_FAILS = 10

_lock = threading.Lock()
_secret_cache: Optional[bytes] = None
_revoked: Dict[str, int] = {}
_fail_hits: Dict[str, List[float]] = {}


def get_admin_email() -> str:
    return (os.environ.get("ADMIN_EMAIL", "") or _DEFAULT_EMAIL).strip().lower()


def _get_pw_hash() -> str:
    return (os.environ.get("ADMIN_PASSWORD_HASH", "") or _DEFAULT_PW_HASH).strip()


def _portal_auth_path() -> str:
    return os.path.join(os.environ.get("DATA_DIR", "data/config"), "portal_auth.json")


def _get_secret() -> bytes:
    global _secret_cache
    env_sec = os.environ.get("AUTH_SECRET", "").strip()
    if env_sec:
        return hashlib.sha256(env_sec.encode("utf-8")).digest()
    try:
        from .turso_store import _ensure_dotenv
        _ensure_dotenv()
    except Exception:
        pass
    turso_tok = os.environ.get("TURSO_AUTH_TOKEN", "").strip()
    if turso_tok:
        msg = f"zbot-portal-sess-v1:{get_admin_email()}".encode("utf-8")
        return hmac.new(turso_tok.encode("utf-8"), msg, hashlib.sha256).digest()
    with _lock:
        if _secret_cache is not None:
            return _secret_cache
        path = _portal_auth_path()
        try:
            if os.path.isfile(path):
                with open(path, "r", encoding="utf-8") as f:
                    raw = json.load(f)
                sec_hex = str(raw.get("secret") or "").strip() if isinstance(raw, dict) else ""
                if len(sec_hex) >= 32:
                    _secret_cache = bytes.fromhex(sec_hex)
                    return _secret_cache
        except Exception:
            pass
        sec = secrets.token_bytes(32)
        _secret_cache = sec
        sec_obj = {"secret": sec.hex(), "created_at": int(time.time())}
        try:
            parent = os.path.dirname(path)
            if parent:
                os.makedirs(parent, exist_ok=True)
            tmp = f"{path}.tmp.{threading.get_ident()}"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(sec_obj, f, separators=(",", ":"))
            os.replace(tmp, path)
        except Exception:
            pass
        try:
            from .turso_store import turso_store
            turso_store.set_sync("portal_auth", sec_obj)
        except Exception:
            pass
        return _secret_cache


def _b64u_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64u_decode(text: str) -> bytes:
    pad = "=" * ((4 - (len(text) % 4)) % 4)
    return base64.urlsafe_b64decode((text + pad).encode("ascii"))


def _verify_pbkdf2(password: str, encoded: str) -> bool:
    try:
        parts = encoded.split("$")
        if len(parts) != 4 or parts[0] != "pbkdf2_sha256":
            return False
        iters = int(parts[1])
        salt = base64.b64decode(parts[2].encode("ascii"))
        expected = base64.b64decode(parts[3].encode("ascii"))
        if iters < 10000 or not salt or not expected:
            return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iters)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def verify_credentials(email: str, password: str) -> bool:
    em = str(email or "").strip().lower()
    pw = str(password or "")
    if not em or not pw:
        return False
    email_ok = hmac.compare_digest(em.encode("utf-8"), get_admin_email().encode("utf-8"))
    env_plain = os.environ.get("ADMIN_PASSWORD", "")
    if env_plain:
        pw_ok = hmac.compare_digest(pw.encode("utf-8"), env_plain.encode("utf-8"))
    else:
        pw_ok = _verify_pbkdf2(pw, _get_pw_hash())
    return bool(email_ok and pw_ok)


def get_client_ip(request: web.Request) -> str:
    xff = (request.headers.get("X-Forwarded-For") or "").strip()
    if xff:
        return xff.split(",", 1)[0].strip()[:64]
    peer = request.remote or ""
    return str(peer)[:64] or "unknown"


def is_rate_limited(ip: str) -> bool:
    now = time.time()
    cutoff = now - _RATE_WINDOW_SECONDS
    with _lock:
        hits = [t for t in _fail_hits.get(ip, ()) if t >= cutoff]
        if hits:
            _fail_hits[ip] = hits
        else:
            _fail_hits.pop(ip, None)
        return len(hits) >= _RATE_MAX_FAILS


def record_login_fail(ip: str) -> None:
    now = time.time()
    cutoff = now - _RATE_WINDOW_SECONDS
    with _lock:
        hits = [t for t in _fail_hits.get(ip, ()) if t >= cutoff]
        hits.append(now)
        _fail_hits[ip] = hits[-50:]


def clear_login_fails(ip: str) -> None:
    with _lock:
        _fail_hits.pop(ip, None)


def create_session_token(
    email: Optional[str] = None,
    ttl: int = SESSION_TTL_SECONDS,
    role: str = "admin",
    owner_user_id: str = "",
) -> str:
    now = int(time.time())
    clean_role = "user" if str(role or "").strip().lower() == "user" else "admin"
    clean_oid = str(owner_user_id or "").strip() if clean_role == "user" else ""
    if clean_role == "user" and not clean_oid:
        raise ValueError("owner_user_id_required_for_user_token")
    payload = {
        "u": (f"web_user:{clean_oid}" if clean_role == "user" else (email or get_admin_email()).strip().lower()),
        "r": clean_role,
        "oid": clean_oid,
        "iat": now,
        "exp": now + max(60, int(ttl)),
        "jti": secrets.token_hex(12),
    }
    body = _b64u_encode(json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
    sig = hmac.new(_get_secret(), f"v1.{body}".encode("ascii"), hashlib.sha256).digest()
    return f"v1.{body}.{_b64u_encode(sig)}"


def _prune_revoked_locked(now: int) -> None:
    if len(_revoked) < 64:
        return
    dead = [k for k, exp in _revoked.items() if exp < now]
    for k in dead:
        _revoked.pop(k, None)
    if len(_revoked) > 2048:
        for k in list(_revoked.keys())[:512]:
            _revoked.pop(k, None)


def verify_session_token(token: str) -> Optional[Dict[str, Any]]:
    tok = str(token or "").strip()
    if not tok or not tok.startswith("v1."):
        return None
    parts = tok.split(".")
    if len(parts) != 3:
        return None
    _, body_b64, sig_b64 = parts
    try:
        expected_sig = hmac.new(_get_secret(), f"v1.{body_b64}".encode("ascii"), hashlib.sha256).digest()
        provided_sig = _b64u_decode(sig_b64)
        if not hmac.compare_digest(expected_sig, provided_sig):
            return None
        payload = json.loads(_b64u_decode(body_b64).decode("utf-8"))
        if not isinstance(payload, dict):
            return None
        now = int(time.time())
        exp = int(payload.get("exp") or 0)
        if exp < now:
            return None
        u = str(payload.get("u") or "").strip().lower()
        r = "user" if str(payload.get("r") or "").strip().lower() == "user" else "admin"
        oid = str(payload.get("oid") or "").strip()
        if r == "user":
            if not oid or u != f"web_user:{oid.lower()}":
                return None
        elif not hmac.compare_digest(u.encode("utf-8"), get_admin_email().encode("utf-8")):
            return None
        jti = str(payload.get("jti") or "")
        with _lock:
            _prune_revoked_locked(now)
            if jti and jti in _revoked:
                return None
        return payload
    except Exception:
        return None


def revoke_token(token: str) -> None:
    payload = verify_session_token(token)
    if not payload:
        return
    jti = str(payload.get("jti") or "")
    exp = int(payload.get("exp") or 0)
    if not jti:
        return
    with _lock:
        _prune_revoked_locked(int(time.time()))
        _revoked[jti] = exp


def is_https_request(request: web.Request) -> bool:
    proto = (request.headers.get("X-Forwarded-Proto") or request.scheme or "http").split(",", 1)[0].strip().lower()
    return proto == "https"


def _cookie_samesite() -> str:
    raw = (os.environ.get("AUTH_COOKIE_SAMESITE", "Lax") or "Lax").strip().capitalize()
    return raw if raw in ("Lax", "Strict") else "Lax"


def set_session_cookie(resp: web.StreamResponse, token: str, request: web.Request) -> None:
    resp.set_cookie(
        SESSION_COOKIE_NAME,
        token,
        max_age=SESSION_TTL_SECONDS,
        httponly=True,
        secure=is_https_request(request),
        samesite=_cookie_samesite(),
        path="/",
    )


def clear_session_cookie(resp: web.StreamResponse, request: web.Request) -> None:
    resp.del_cookie(
        SESSION_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=is_https_request(request),
        samesite=_cookie_samesite(),
    )


def extract_token(request: web.Request, body: Optional[dict] = None) -> str:
    if isinstance(body, dict) and body.get("token"):
        t = str(body.get("token") or "").strip()
        if t:
            return t
    auth_hdr = (request.headers.get("Authorization") or "").strip()
    if auth_hdr.lower().startswith("bearer "):
        t = auth_hdr[7:].strip()
        if t:
            return t
    for hdr in ("X-Session-Token", "X-WS-Token"):
        t = (request.headers.get(hdr) or "").strip()
        if t:
            return t
    if os.environ.get("ALLOW_QUERY_TOKEN") == "1":
        qt = (request.query.get("token") or "").strip()
        if qt:
            return qt
    ct = (request.cookies.get(SESSION_COOKIE_NAME) or "").strip()
    if ct:
        return ct
    return ""


def get_request_auth_context(
    request: web.Request,
    body: Optional[dict] = None,
    ws_token: str = "",
) -> Tuple[bool, str, Optional[str], str, str]:
    """Return (authed, method, email, role, owner_user_id)."""
    tok = extract_token(request, body=body)
    if tok:
        sess = verify_session_token(tok)
        if sess is not None:
            role = "user" if str(sess.get("r") or "").strip().lower() == "user" else "admin"
            oid = str(sess.get("oid") or "").strip() if role == "user" else ""
            return True, ("user_session" if role == "user" else "session"), str(sess.get("u") or get_admin_email()), role, oid
        if ws_token and hmac.compare_digest(tok.encode("utf-8"), ws_token.encode("utf-8")):
            return True, "ws_token", get_admin_email(), "admin", ""
    return False, "", None, "guest", ""


def is_request_authed(
    request: web.Request,
    body: Optional[dict] = None,
    ws_token: str = "",
) -> Tuple[bool, str, Optional[str]]:
    """Return (authed, method, email) for session token or optional WS_TOKEN."""
    authed, method, email, _, _ = get_request_auth_context(request, body=body, ws_token=ws_token)
    return authed, method, email
