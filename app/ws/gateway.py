import asyncio
import base64
import contextvars
import hashlib
import inspect
import json
import os
import secrets
import threading
import time
from collections import deque
from typing import Any, Dict, Optional, Set
from urllib.parse import urlparse

from aiohttp import WSMsgType, web

from .store import ws_store
from .ui import INDEX_HTML
from . import auth as ws_auth
from . import handlers as ws_handlers
from . import docs as ws_docs

_INDEX_ETAG = f'"{hashlib.md5(INDEX_HTML.encode("utf-8")).hexdigest()[:12]}"'
_WS_MAX_MSG_SIZE = 8 * 1024 * 1024
_BUILTIN_ALLOWED_ORIGINS = frozenset({
    "http://localhost:3000",
    "http://127.0.0.1:3000",
})


def _security_headers(nonce: Optional[str] = None) -> Dict[str, str]:
    hdrs = {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Referrer-Policy": "no-referrer",
        "Permissions-Policy": "clipboard-read=(), camera=(), microphone=(), geolocation=()",
    }
    if nonce:
        hdrs["Content-Security-Policy"] = (
            f"default-src 'self'; "
            f"script-src 'nonce-{nonce}'; "
            f"style-src 'self' 'unsafe-inline'; "
            f"img-src 'self' data: blob:; "
            f"connect-src 'self' ws: wss:; "
            f"frame-ancestors 'none'; "
            f"base-uri 'self'; "
            f"form-action 'self'"
        )
    return hdrs


def _is_origin_allowed(request: web.Request, origin: str) -> bool:
    org = str(origin or "").strip().rstrip("/")
    if not org:
        return False
    org_low = org.lower()
    if org_low in _BUILTIN_ALLOWED_ORIGINS:
        return True
    try:
        parsed = urlparse(org)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            return False
        req_host = (request.headers.get("X-Forwarded-Host") or request.host or "").split(",", 1)[0].strip().lower()
        if req_host and parsed.netloc.lower() == req_host:
            return True
    except Exception:
        return False
    raw_allowed = os.environ.get("WS_ALLOWED_ORIGINS", "").strip()
    if raw_allowed:
        for item in raw_allowed.split(","):
            cand = item.strip().rstrip("/").lower()
            if cand and cand != "*" and cand == org_low:
                return True
    return False


def _cors_headers(request: web.Request) -> Dict[str, str]:
    hdrs = {
        **_security_headers(),
        "Access-Control-Allow-Methods": "GET, POST, HEAD, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type, Authorization, X-WS-Token, X-Session-Token, If-None-Match",
        "Vary": "Origin",
    }
    origin = (request.headers.get("Origin") or "").strip()
    if origin and _is_origin_allowed(request, origin):
        hdrs["Access-Control-Allow-Origin"] = origin
        hdrs["Access-Control-Allow-Credentials"] = "true"
    return hdrs


def _dumps(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), default=str)


def _get_ram_mb() -> float:
    try:
        import psutil
        return round(psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024), 1)
    except Exception:
        pass
    try:
        with open("/proc/self/status", "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("VmRSS:"):
                    kb = int(line.split()[1])
                    return round(kb / 1024.0, 1)
    except Exception:
        pass
    return 0.0


def _to_jsonable(obj: Any, depth: int = 0) -> Any:
    if depth > 4:
        return str(obj)[:240]
    if obj is None or isinstance(obj, (bool, int, float)):
        return obj
    if isinstance(obj, str):
        return obj if len(obj) <= 4000 else obj[:4000] + "..."
    if isinstance(obj, bytes):
        return f"<bytes:{len(obj)}>"
    if isinstance(obj, dict):
        out = {}
        for k, v in list(obj.items())[:100]:
            out[str(k)] = _to_jsonable(v, depth + 1)
        return out
    if isinstance(obj, (list, tuple, set)):
        return [_to_jsonable(x, depth + 1) for x in list(obj)[:100]]
    if hasattr(obj, "__dict__"):
        return _to_jsonable(vars(obj), depth + 1)
    return str(obj)[:400]


_ALLOWED_ZALO_METHODS = frozenset({
    "fetchAccountInfo",
    "fetchUserInfo",
    "fetchGroupInfo",
    "fetchAllGroups",
    "fetchAllFriends",
    "send",
    "sendMessage",
    "sendReaction",
    "sendMultiReaction",
    "sendSticker",
    "sendBusinessCard",
    "sendLink",
    "sendRemoteImage",
    "undoMessage",
    "deleteMessage",
    "getGroupLinkDetail",
    "addUserToGroup",
    "removeUserFromGroup",
    "changeGroupName",
    "changeGroupSetting",
})


def _get_allowed_zalo_methods() -> Set[str]:
    extra = os.environ.get("ZALO_CALL_EXTRA_METHODS", "").strip()
    if not extra:
        return set(_ALLOWED_ZALO_METHODS)
    return set(_ALLOWED_ZALO_METHODS) | {m.strip() for m in extra.split(",") if m.strip() and not m.strip().startswith("_")}

_DEFAULT_SUBS: Set[str] = {"qr", "status"}

API_GROUPS: Dict[str, tuple] = {
    "bot": (
        "bot.list", "bot.dashboard", "bot.start", "bot.stop", "bot.restart",
        "bot.update", "bot.delete", "bot.logout", "bot.manual_login",
        "bot.commands", "bot.command.toggle", "bot.commands.bulk",
        "bot.command.maintenance", "bot.command.permission",
        "account.settings.get", "account.settings.copy",
    ),
    "features": (
        "features.get", "features.toggle", "bot.style.get", "bot.style.update",
    ),
    "group": (
        "group.list", "group.bot.toggle", "group.dlauto.toggle",
        "group.settings.update", "group.anti.set", "group.anti.toggle_all",
        "group.events.set", "group.events.toggle_all", "group.batch.update",
        "group.settings.copy", "group.badwords.update", "group.sync",
        "group.members.list", "group.members.sync", "group.chat.top",
        "group.messages.list", "group.commands.get", "group.commands.toggle",
        "group.rules.get", "group.rules.set",
        "stats.reset",
    ),
    "moderation": (
        "group.mute.list", "group.mute.set", "group.acl.list", "group.acl.set",
        "anti.threshold.get", "anti.threshold.set", "group.violations.list", "group.violations.clear",
    ),
    "user": ("global.settings.update", "user.role.action", "user.search", "user.friends.sync"),
    "checkin": (
        "checkin.config.get", "checkin.config.update", "checkin.test",
        "checkin.users.list", "checkin.users.manage",
    ),
    "adv": ("adv.get", "adv.update", "adv.broadcast", "adv.groups.list", "adv.groups.update"),
    "bg": ("bg.get", "bg.set", "bg.reset"),
    "icon": ("zalo.react", "zalo.icon", "zalo.sticker", "icon.settings.get", "icon.settings.update"),
    "zalo": ("zalo.send", "zalo.account", "zalo.call"),
    "data": ("data.list", "data.stats", "data.clear", "logs.get"),
    "session": ("session.export", "session.import"),
    "system": ("system.health", "system.cache.clear", "system.turso.sync"),
}

_CORE_OPS: Set[str] = {
    "ping", "auth", "auth.login", "sub", "unsub", "status", "system.status",
    "qr.start", "qr.status", "qr.cancel",
    "api.config.get", "api.config.update", "api.docs",
}

_ADMIN_ONLY_OPS: Set[str] = {
    "api.config.update",
    "session.export",
    "session.import",
    "data.clear",
    "system.health",
    "system.cache.clear",
    "system.turso.sync",
    "checkin.config.get",
    "checkin.config.update",
    "checkin.test",
    "checkin.users.list",
    "checkin.users.manage",
}

_OP_TO_GROUP: Dict[str, str] = {
    op: grp for grp, ops in API_GROUPS.items() for op in ops
}


class WSGateway:
    """Single unified aiohttp WebSocket server for ALL APIs, QR login, and live bot traffic."""

    def __init__(self):
        self._lock = threading.Lock()
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._thread: Optional[threading.Thread] = None
        self._runner: Optional[web.AppRunner] = None
        self._site: Optional[web.TCPSite] = None
        self._stop_async: Optional[asyncio.Event] = None
        self._ready = threading.Event()
        self._clients: Dict[web.WebSocketResponse, Dict[str, Any]] = {}
        self._logs: deque = deque(maxlen=150)
        self._started_at = time.time()
        self._last_inbound_ts = time.time()
        self._last_status_pub = 0.0
        self._detected_url = ""
        self._host = "0.0.0.0"
        self._port = 8080
        self._ws_token = os.environ.get("WS_TOKEN", "").strip()
        self._api_cfg_path = os.path.join(os.environ.get("DATA_DIR", "data/config"), "ws_api_config.json")
        self._api_cfg: Dict[str, Any] = self._load_api_cfg()
        self._ka_state: Dict[str, Any] = {
            "enabled": False,
            "url": "",
            "interval": 480,
            "count": 0,
            "skipped": 0,
            "last_ok": None,
            "last_ts": 0,
        }
        self._runtime_override: Dict[str, Any] = {"mainclient": None, "clientlist": None}

    @property
    def port(self) -> int:
        return self._port

    def is_running(self) -> bool:
        return bool(self._thread and self._thread.is_alive())

    def set_runtime(self, mainclient=None, clientlist=None) -> None:
        self._runtime_override["mainclient"] = mainclient
        self._runtime_override["clientlist"] = clientlist

    def _get_logindb(self) -> str:
        return os.path.join(os.environ.get("DATA_DIR", "data/config"), "login.json")

    def _load_login(self) -> dict:
        from app.login.utils import load_json
        path = self._get_logindb()
        if not os.path.isfile(path):
            return {"data": []}
        data = load_json(path)
        if not isinstance(data, dict) or not isinstance(data.get("data"), list):
            return {"data": []}
        return data

    def _save_login(self, data: dict) -> None:
        from app.login.utils import save_json
        save_json(self._get_logindb(), data)
        try:
            from .turso_store import turso_store
            turso_store.set_sync("login_json", data)
        except Exception:
            pass

    def _resolve_client(self, bot_id: Optional[str] = None):
        from app.login import data as login_data
        c = login_data.get_client_by_id(bot_id)
        if c is not None:
            return c
        mc = self._runtime_override.get("mainclient")
        cl = self._runtime_override.get("clientlist") or {}
        if bot_id and str(bot_id) in cl:
            return cl[str(bot_id)]
        return mc

    def _bot_counts(self) -> Dict[str, Any]:
        from app.login import data as login_data
        cfg = self._load_login()
        items = cfg.get("data", [])
        live = 0
        main_name = None
        for b in items:
            if not isinstance(b, dict):
                continue
            aid = b.get("author_id")
            is_main = bool(b.get("is_main_bot"))
            c = login_data.get_client_by_id(aid if not is_main else "main")
            if c is None and aid:
                c = login_data.get_client_by_id(aid)
            if c is not None and getattr(c, "listening", False):
                live += 1
            if is_main:
                main_name = b.get("username")
        return {"total": len(items), "live": live, "main": main_name}

    def _load_api_cfg(self) -> Dict[str, Any]:
        default_cfg = {"enabled": True, "disabled_ops": [], "disabled_groups": []}
        try:
            if os.path.isfile(self._api_cfg_path):
                with open(self._api_cfg_path, "r", encoding="utf-8") as f:
                    raw = json.load(f)
                if isinstance(raw, dict):
                    return {
                        "enabled": bool(raw.get("enabled", True)),
                        "disabled_ops": sorted({str(x) for x in raw.get("disabled_ops", []) if x}),
                        "disabled_groups": sorted({str(x) for x in raw.get("disabled_groups", []) if x in API_GROUPS}),
                    }
        except Exception:
            pass
        return default_cfg

    def _save_api_cfg(self) -> None:
        tmp = f"{self._api_cfg_path}.tmp.{threading.get_ident()}"
        try:
            parent = os.path.dirname(self._api_cfg_path)
            if parent:
                os.makedirs(parent, exist_ok=True)
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(_dumps(self._api_cfg))
            os.replace(tmp, self._api_cfg_path)
            try:
                from .turso_store import turso_store
                turso_store.set_debounced("ws_api_config", self._api_cfg, delay=1.5)
            except Exception:
                pass
        except Exception:
            try:
                if os.path.exists(tmp):
                    os.remove(tmp)
            except Exception:
                pass

    def _is_op_allowed(self, op: str) -> bool:
        if op in _CORE_OPS:
            return True
        if not self._api_cfg.get("enabled", True):
            return False
        if op in self._api_cfg.get("disabled_ops", ()):
            return False
        grp = _OP_TO_GROUP.get(op)
        if grp and grp in self._api_cfg.get("disabled_groups", ()):
            return False
        return True

    def build_status(self) -> Dict[str, Any]:
        from app.login.qr import qr_manager
        from .turso_store import turso_store
        return {
            "uptime": int(time.time() - self._started_at),
            "ram_mb": _get_ram_mb(),
            "ws_clients": len(self._clients),
            "bots": self._bot_counts(),
            "qr_status": qr_manager.snapshot(include_img=False).get("status", "idle"),
            "api_enabled": bool(self._api_cfg.get("enabled", True)),
            "store": ws_store.stats(),
            "keepalive": dict(self._ka_state),
            "turso": turso_store.status(),
        }

    def add_log(self, level: str, msg: str, bot_uid: str = "") -> None:
        entry = {"t": int(time.time()), "lv": str(level)[:8], "m": str(msg)[:240], "uid": str(bot_uid or "")}
        with self._lock:
            self._logs.append(entry)
        self.publish("log", entry)

    def _list_bots_data(self, owner_id: str = "") -> list:
        from app.login import data as login_data
        clean_owner = str(owner_id or "").strip()
        cfg = self._load_login()
        bots = []
        for b in cfg.get("data", []):
            if not isinstance(b, dict):
                continue
            b_owner = str(b.get("owner_user_id") or "").strip()
            if clean_owner and b_owner != clean_owner:
                continue
            aid = b.get("author_id")
            is_main = bool(b.get("is_main_bot"))
            client = login_data.get_client_by_id("main" if is_main else aid)
            if client is None and aid:
                client = login_data.get_client_by_id(aid)
            cookies = b.get("session_cookies")
            bots.append({
                "username": b.get("username"),
                "author_id": aid,
                "alias_uids": [str(x).strip() for x in (b.get("alias_uids") or []) if str(x).strip()],
                "owner_user_id": b_owner,
                "imei": (str(b.get("imei") or "")[:12] + "...") if b.get("imei") else "",
                "prefix": b.get("prefix") or ",",
                "is_main_bot": is_main,
                "status": bool(b.get("status")),
                "het_han": b.get("het_han"),
                "has_cookie": bool(isinstance(cookies, dict) and cookies.get("zpw_sek")),
                "_live": bool(client is not None and getattr(client, "listening", False)),
            })
        return bots

    def _owned_uids_set(self, owner_id: str) -> Set[str]:
        clean_owner = str(owner_id or "").strip()
        if not clean_owner:
            return set()
        cfg = self._load_login()
        out: Set[str] = set()
        for b in cfg.get("data", []):
            if not isinstance(b, dict):
                continue
            if str(b.get("owner_user_id") or "").strip() != clean_owner:
                continue
            aid = str(b.get("author_id") or "").strip()
            if aid:
                out.add(aid)
            for al in (b.get("alias_uids") or []):
                s = str(al or "").strip()
                if s:
                    out.add(s)
        return out

    def _schedule_broadcast(self, channel: str, payload_obj: Any) -> None:
        asyncio.ensure_future(self._broadcast(channel, payload_obj))

    def publish(self, channel: str, data: Any, force: bool = False) -> None:
        loop = self._loop
        if loop is None or loop.is_closed() or not self._clients:
            return
        if channel == "status" and not force:
            now = time.time()
            if (now - self._last_status_pub) < 2.0:
                return
            self._last_status_pub = now
        elif channel == "status":
            self._last_status_pub = time.time()
        try:
            loop.call_soon_threadsafe(self._schedule_broadcast, channel, {"ev": channel, "d": data})
        except Exception:
            pass

    async def _broadcast(self, channel: str, obj: dict) -> None:
        dead = []
        data = obj.get("d") if isinstance(obj, dict) else None
        payload = _dumps(obj)
        owner_cache: Dict[str, Set[str]] = {}
        for ws, meta in list(self._clients.items()):
            if ws.closed:
                dead.append(ws)
                continue
            if not meta.get("authed"):
                continue
            if channel not in meta.get("subs", ()):
                continue
            if meta.get("role") == "user":
                uid_owner = str(meta.get("owner_user_id") or "").strip()
                if not uid_owner:
                    continue
                if channel == "qr":
                    ev_owner = str((data or {}).get("owner_user_id") or "").strip() if isinstance(data, dict) else ""
                    if ev_owner != uid_owner:
                        continue
                elif channel in ("msg", "out", "event", "log"):
                    ev_bot = str((data or {}).get("bot_uid") or (data or {}).get("uid") or "").strip() if isinstance(data, dict) else ""
                    if uid_owner not in owner_cache:
                        owner_cache[uid_owner] = self._owned_uids_set(uid_owner)
                    if not ev_bot or ev_bot not in owner_cache[uid_owner]:
                        continue
                elif channel == "status":
                    continue
            try:
                await ws.send_str(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self._clients.pop(ws, None)

    async def _send(self, ws: web.WebSocketResponse, obj: dict) -> None:
        if not ws.closed:
            await ws.send_str(_dumps(obj))

    def _maybe_capture_public_url(self, request: web.Request) -> None:
        if self._detected_url:
            return
        if os.environ.get("KEEPALIVE_URL", "").strip() or os.environ.get("RENDER_EXTERNAL_URL", "").strip():
            return
        proto = (request.headers.get("X-Forwarded-Proto") or request.scheme or "http").split(",", 1)[0].strip().lower()
        host = (request.headers.get("X-Forwarded-Host") or request.host or "").split(",", 1)[0].strip().lower()
        host_only = host.split(":", 1)[0]
        if proto == "https" and host and host_only not in ("localhost", "127.0.0.1", "0.0.0.0"):
            self._detected_url = f"https://{host}"

    async def _handle_index(self, request: web.Request) -> web.Response:
        self._last_inbound_ts = time.time()
        self._maybe_capture_public_url(request)
        nonce = secrets.token_urlsafe(16)
        hdrs = {**_security_headers(nonce), "Cache-Control": "no-store"}
        if request.method == "HEAD":
            return web.Response(status=200, headers=hdrs)
        html = INDEX_HTML.replace("__CSP_NONCE__", nonce)
        resp = web.Response(text=html, content_type="text/html", charset="utf-8", headers=hdrs)
        resp.enable_compression()
        return resp

    async def _handle_options(self, request: web.Request) -> web.Response:
        return web.Response(status=204, headers=_cors_headers(request))

    def _build_base_url(self, request: web.Request) -> str:
        proto = (request.headers.get("X-Forwarded-Proto") or request.scheme or "http").split(",", 1)[0].strip().lower()
        host = (request.headers.get("X-Forwarded-Host") or request.host or f"127.0.0.1:{self._port}").split(",", 1)[0].strip()
        return f"{proto}://{host}"

    def _build_ws_url(self, request: web.Request, token: str = "") -> str:
        proto = (request.headers.get("X-Forwarded-Proto") or request.scheme or "http").split(",", 1)[0].strip().lower()
        host = (request.headers.get("X-Forwarded-Host") or request.host or f"127.0.0.1:{self._port}").split(",", 1)[0].strip()
        ws_scheme = "wss" if proto == "https" else "ws"
        # Never embed session tokens in URL query strings; authenticate via HttpOnly cookie or WS first-frame auth.
        return f"{ws_scheme}://{host}/ws"

    async def _handle_api_docs(self, request: web.Request) -> web.Response:
        self._last_inbound_ts = time.time()
        self._maybe_capture_public_url(request)
        headers = {**_cors_headers(request), "Cache-Control": "no-store"}
        authed, _, _ = ws_auth.is_request_authed(request, ws_token=self._ws_token)
        if not authed:
            return web.Response(
                status=401,
                text=_dumps({"ok": False, "e": "unauthorized"}),
                content_type="application/json",
                headers=headers,
            )
        base_url = self._build_base_url(request)
        ws_url = self._build_ws_url(request)
        payload = ws_docs.build_api_docs(base_url, ws_url, API_GROUPS, _CORE_OPS)
        resp = web.Response(
            status=200,
            text=_dumps({"ok": True, "d": payload}),
            content_type="application/json",
            headers=headers,
        )
        resp.enable_compression()
        return resp

    async def _handle_auth_login(self, request: web.Request) -> web.Response:
        self._last_inbound_ts = time.time()
        self._maybe_capture_public_url(request)
        headers = {**_cors_headers(request), "Cache-Control": "no-store"}
        ip = ws_auth.get_client_ip(request)
        if ws_auth.is_rate_limited(ip):
            return web.Response(
                status=429,
                text=_dumps({"ok": False, "e": "Quá nhiều lần đăng nhập sai. Thử lại sau 5 phút."}),
                content_type="application/json",
                headers=headers,
            )
        body: Dict[str, Any] = {}
        if request.can_read_body:
            try:
                raw_json = await request.json()
                if isinstance(raw_json, dict):
                    body = raw_json
            except Exception:
                pass
        email = str(body.get("email") or body.get("username") or "").strip()
        password = str(body.get("password") or "")
        if not ws_auth.verify_credentials(email, password):
            ws_auth.record_login_fail(ip)
            return web.Response(
                status=401,
                text=_dumps({"ok": False, "e": "Sai tài khoản hoặc mật khẩu"}),
                content_type="application/json",
                headers=headers,
            )
        ws_auth.clear_login_fails(ip)
        admin_email = ws_auth.get_admin_email()
        token = ws_auth.create_session_token(admin_email)
        ws_url = self._build_ws_url(request, token=token)
        resp = web.Response(
            status=200,
            text=_dumps({
                "ok": True,
                "email": admin_email,
                "token": token,
                "expires_in": ws_auth.SESSION_TTL_SECONDS,
                "ws_url": ws_url,
            }),
            content_type="application/json",
            headers=headers,
        )
        ws_auth.set_session_cookie(resp, token, request)
        return resp

    async def _handle_auth_logout(self, request: web.Request) -> web.Response:
        self._last_inbound_ts = time.time()
        headers = {**_cors_headers(request), "Cache-Control": "no-store"}
        body = None
        if request.can_read_body:
            try:
                raw_json = await request.json()
                if isinstance(raw_json, dict):
                    body = raw_json
            except Exception:
                pass
        tok = ws_auth.extract_token(request, body=body)
        if tok:
            ws_auth.revoke_token(tok)
        resp = web.Response(
            status=200,
            text=_dumps({"ok": True}),
            content_type="application/json",
            headers=headers,
        )
        ws_auth.clear_session_cookie(resp, request)
        return resp

    async def _handle_auth_me(self, request: web.Request) -> web.Response:
        self._last_inbound_ts = time.time()
        headers = {**_cors_headers(request), "Cache-Control": "no-store"}
        authed, method, email, role, owner_uid = ws_auth.get_request_auth_context(request, ws_token=self._ws_token)
        return web.Response(
            status=200,
            text=_dumps({
                "ok": True,
                "authenticated": bool(authed),
                "method": method or None,
                "email": email if authed else None,
                "role": role if authed else "guest",
                "owner_user_id": owner_uid if (authed and role == "user") else "",
            }),
            content_type="application/json",
            headers=headers,
        )

    async def _handle_web_user_token(self, request: web.Request) -> web.Response:
        """Admin-only endpoint to mint scoped user tokens bound to a single web user_id."""
        self._last_inbound_ts = time.time()
        headers = {**_cors_headers(request), "Cache-Control": "no-store"}
        body: Dict[str, Any] = {}
        if request.can_read_body:
            try:
                raw_json = await request.json()
                if isinstance(raw_json, dict):
                    body = raw_json
            except Exception:
                pass
        authed, _, _, role, _ = ws_auth.get_request_auth_context(request, body=body, ws_token=self._ws_token)
        if not authed or role != "admin":
            return web.Response(status=401 if not authed else 403, text=_dumps({"ok": False, "e": "admin_required"}), content_type="application/json", headers=headers)
        owner_uid = str(body.get("owner_user_id") or body.get("user_id") or "").strip()
        if not owner_uid:
            return web.Response(status=400, text=_dumps({"ok": False, "e": "missing_owner_user_id"}), content_type="application/json", headers=headers)
        ttl = max(300, min(ws_auth.SESSION_TTL_SECONDS, int(body.get("ttl") or 86400)))
        tok = ws_auth.create_session_token(ttl=ttl, role="user", owner_user_id=owner_uid)
        return web.Response(
            status=200,
            text=_dumps({"ok": True, "token": tok, "role": "user", "owner_user_id": owner_uid, "expires_in": ttl}),
            content_type="application/json",
            headers=headers,
        )

    async def _handle_qr_start_http(self, request: web.Request) -> web.Response:
        """Initialize Zalo QR login session via API Server HTTP endpoint."""
        self._last_inbound_ts = time.time()
        self._maybe_capture_public_url(request)
        headers = {**_cors_headers(request), "Cache-Control": "no-store"}
        body: Dict[str, Any] = {}
        if request.can_read_body:
            try:
                raw_json = await request.json()
                if isinstance(raw_json, dict):
                    body = raw_json
            except Exception:
                pass
        authed, _, _, role, token_owner = ws_auth.get_request_auth_context(request, body=body, ws_token=self._ws_token)
        if not authed:
            return web.Response(status=401, text=_dumps({"ok": False, "e": "unauthorized"}), content_type="application/json", headers=headers)
        eff_owner = token_owner if role == "user" else str(body.get("owner_user_id") or "").strip()
        from app.login.qr import qr_manager
        max_att = body.get("max_attempts")
        try:
            snap = qr_manager.start(
                max_attempts=int(max_att) if max_att else None,
                force=bool(body.get("force", True)),
                owner_user_id=eff_owner,
                session_id=str(body.get("session_id") or "").strip(),
                prefix=str(body.get("prefix") or ",").strip()[:5],
                allow_claim_unowned=bool(role == "admin" and not eff_owner),
            )
        except Exception as err:
            return web.Response(status=409, text=_dumps({"ok": False, "e": str(err)}), content_type="application/json", headers=headers)

        wait_sec = min(15.0, max(0.0, float(body.get("wait_sec", 8.0) or 8.0)))
        deadline = time.time() + wait_sec
        while time.time() < deadline:
            cur = qr_manager.snapshot(include_img=True)
            if cur.get("status") in ("waiting_scan", "confirmed", "error", "cancelled") and (cur.get("status") != "waiting_scan" or cur.get("img")):
                snap = cur
                break
            await asyncio.sleep(0.25)
        else:
            snap = qr_manager.snapshot(include_img=True)

        return web.Response(status=200, text=_dumps({"ok": True, "d": snap}), content_type="application/json", headers=headers)

    async def _handle_qr_status_http(self, request: web.Request) -> web.Response:
        self._last_inbound_ts = time.time()
        headers = {**_cors_headers(request), "Cache-Control": "no-store"}
        authed, _, _, role, token_owner = ws_auth.get_request_auth_context(request, ws_token=self._ws_token)
        if not authed:
            return web.Response(status=401, text=_dumps({"ok": False, "e": "unauthorized"}), content_type="application/json", headers=headers)
        from app.login.qr import qr_manager
        include_img = str(request.query.get("include_img") or "1").lower() not in ("0", "false")
        snap = qr_manager.snapshot(include_img=include_img)
        eff_owner = token_owner if role == "user" else str(request.query.get("owner_user_id") or "").strip()
        snap_owner = str(snap.get("owner_user_id") or "").strip()
        if eff_owner and snap_owner and snap_owner != eff_owner:
            snap = {"status": "busy", "msg": "Server đang xử lý phiên QR của người dùng khác.", "img": None, "owner_user_id": ""}
        return web.Response(status=200, text=_dumps({"ok": True, "d": snap}), content_type="application/json", headers=headers)

    async def _handle_qr_cancel_http(self, request: web.Request) -> web.Response:
        self._last_inbound_ts = time.time()
        headers = {**_cors_headers(request), "Cache-Control": "no-store"}
        body: Dict[str, Any] = {}
        if request.can_read_body:
            try:
                raw_json = await request.json()
                if isinstance(raw_json, dict):
                    body = raw_json
            except Exception:
                pass
        authed, _, _, role, token_owner = ws_auth.get_request_auth_context(request, body=body, ws_token=self._ws_token)
        if not authed:
            return web.Response(status=401, text=_dumps({"ok": False, "e": "unauthorized"}), content_type="application/json", headers=headers)
        from app.login.qr import qr_manager
        eff_owner = token_owner if role == "user" else str(body.get("owner_user_id") or "").strip()
        snap = qr_manager.snapshot(include_img=False)
        snap_owner = str(snap.get("owner_user_id") or "").strip()
        if eff_owner and snap_owner and snap_owner != eff_owner:
            return web.Response(status=403, text=_dumps({"ok": False, "e": "forbidden_qr_owner"}), content_type="application/json", headers=headers)
        res = qr_manager.cancel()
        return web.Response(status=200, text=_dumps({"ok": True, "d": res}), content_type="application/json", headers=headers)

    async def _handle_ws_connect(self, request: web.Request) -> web.Response:
        """Ultra-lightweight 1-shot POST handshake returning the WebSocket URL (protected)."""
        self._last_inbound_ts = time.time()
        self._maybe_capture_public_url(request)
        headers = {**_cors_headers(request), "Cache-Control": "no-store"}
        body: Dict[str, Any] = {}
        if request.can_read_body:
            try:
                raw_json = await request.json()
                if isinstance(raw_json, dict):
                    body = raw_json
            except Exception:
                pass

        authed, method, email, role, owner_uid = ws_auth.get_request_auth_context(request, body=body, ws_token=self._ws_token)
        issued_token = ""
        if not authed and (body.get("email") or body.get("username") or body.get("password")):
            ip = ws_auth.get_client_ip(request)
            if ws_auth.is_rate_limited(ip):
                return web.Response(
                    status=429,
                    text=_dumps({"ok": False, "e": "rate_limited"}),
                    content_type="application/json",
                    headers=headers,
                )
            em = str(body.get("email") or body.get("username") or "").strip()
            pw = str(body.get("password") or "")
            if ws_auth.verify_credentials(em, pw):
                ws_auth.clear_login_fails(ip)
                authed = True
                method = "credentials"
                email = ws_auth.get_admin_email()
                role = "admin"
                owner_uid = ""
                issued_token = ws_auth.create_session_token(email, role="admin")
            else:
                ws_auth.record_login_fail(ip)

        if not authed:
            return web.Response(
                status=401,
                text=_dumps({"ok": False, "e": "unauthorized"}),
                content_type="application/json",
                headers=headers,
            )

        tok_for_url = issued_token or ws_auth.extract_token(request, body=body)
        ws_url = self._build_ws_url(request, token=tok_for_url)

        from app.login.qr import qr_manager
        eff_owner = owner_uid if role == "user" else str(body.get("owner_user_id") or "").strip()
        if eff_owner:
            user_bots = self._list_bots_data(owner_id=eff_owner)
            live_bot = next((b for b in user_bots if b.get("_live")), user_bots[0] if user_bots else None)
            qr_snap = qr_manager.snapshot(include_img=False)
            qr_status = qr_snap.get("status", "idle") if str(qr_snap.get("owner_user_id") or "") == eff_owner else "idle"
            payload: Dict[str, Any] = {
                "ok": True,
                "ws_url": ws_url,
                "path": "/ws",
                "port": self._port,
                "email": email,
                "role": "user",
                "owner_user_id": eff_owner,
                "auth_method": method,
                "bot_live": bool(live_bot and live_bot.get("_live")),
                "api_enabled": bool(self._api_cfg.get("enabled", True)),
                "uid": str((live_bot or {}).get("author_id") or ""),
                "qr_status": qr_status,
            }
        else:
            client = self._resolve_client(None)
            payload = {
                "ok": True,
                "ws_url": ws_url,
                "path": "/ws",
                "port": self._port,
                "email": email,
                "role": role,
                "owner_user_id": "",
                "auth_method": method,
                "bot_live": bool(client is not None and getattr(client, "listening", False)),
                "api_enabled": bool(self._api_cfg.get("enabled", True)),
                "uid": str(getattr(client, "uid", "") or ""),
                "qr_status": qr_manager.snapshot(include_img=False).get("status", "idle"),
            }
        if issued_token:
            payload["token"] = issued_token
        resp = web.Response(
            status=200,
            text=_dumps(payload),
            content_type="application/json",
            headers=headers,
        )
        if issued_token:
            ws_auth.set_session_cookie(resp, issued_token, request)
        return resp

    async def _handle_health(self, request: web.Request) -> web.Response:
        # Do NOT update _last_inbound_ts here so Render's internal health probes never suppress public keep-alive pings.
        headers = _cors_headers(request)
        if request.method == "HEAD":
            return web.Response(status=200, headers=headers)
        return web.Response(text="ok", content_type="text/plain", headers=headers)

    async def _handle_bg_preview(self, request: web.Request) -> web.Response:
        self._last_inbound_ts = time.time()
        headers = _cors_headers(request)
        authed, _, _, role, token_owner = ws_auth.get_request_auth_context(request, ws_token=self._ws_token)
        if not authed:
            return web.Response(status=401, text="unauthorized", headers=headers)
        from src.services.pillow.globalBg import get_global_bg_path
        req_uid = (request.query.get("uid") or "").strip()
        req_owner = (request.query.get("owner_user_id") or "").strip()
        eff_owner = token_owner if role == "user" else req_owner
        if eff_owner:
            if not req_uid or req_uid not in self._owned_uids_set(eff_owner):
                return web.Response(status=403, text="forbidden_bot_owner", headers=headers)
        bg_path = get_global_bg_path(req_uid)
        if not bg_path or not os.path.isfile(bg_path):
            return web.Response(status=404, text="no_bg", headers=headers)
        try:
            st = os.stat(bg_path)
            etag = f'"{int(st.st_mtime)}-{st.st_size}"'
        except OSError:
            return web.Response(status=404, text="no_bg", headers=headers)
        headers["ETag"] = etag
        headers["Cache-Control"] = "private, max-age=60"
        if request.headers.get("If-None-Match") == etag:
            return web.Response(status=304, headers=headers)
        if request.method == "HEAD":
            return web.Response(status=200, headers={**headers, "Content-Type": "image/jpeg"})
        with open(bg_path, "rb") as f:
            data = f.read()
        return web.Response(body=data, content_type="image/jpeg", headers=headers)

    async def _handle_ws(self, request: web.Request) -> web.WebSocketResponse:
        self._last_inbound_ts = time.time()
        self._maybe_capture_public_url(request)
        origin = (request.headers.get("Origin") or "").strip()
        if origin and not _is_origin_allowed(request, origin):
            return web.Response(status=403, text="forbidden_origin", headers=_security_headers())
        ws = web.WebSocketResponse(heartbeat=45.0, compress=15, max_msg_size=_WS_MAX_MSG_SIZE)
        await ws.prepare(request)

        authed, _, email, role, owner_uid = ws_auth.get_request_auth_context(request, ws_token=self._ws_token)
        self._clients[ws] = {
            "subs": set(_DEFAULT_SUBS),
            "authed": bool(authed),
            "email": email,
            "role": role,
            "owner_user_id": owner_uid,
            "ip": ws_auth.get_client_ip(request),
            "req_base_url": self._build_base_url(request),
            "req_ws_url": self._build_ws_url(request),
        }

        try:
            if not authed:
                await self._send(ws, {"ev": "auth_required", "d": {"mode": "login"}})
            else:
                await self._send_welcome(ws)

            async for msg in ws:
                if msg.type == WSMsgType.TEXT:
                    await self._dispatch_raw(ws, msg.data)
                elif msg.type == WSMsgType.ERROR:
                    break
        finally:
            self._clients.pop(ws, None)
        return ws

    async def _send_welcome(self, ws: web.WebSocketResponse) -> None:
        from app.login.qr import qr_manager
        meta = self._clients.get(ws) or {}
        role = str(meta.get("role") or "admin")
        owner_uid = str(meta.get("owner_user_id") or "").strip()
        qr_snap = qr_manager.snapshot(include_img=True)
        if role == "user":
            if str(qr_snap.get("owner_user_id") or "").strip() != owner_uid:
                qr_snap = {"status": "idle", "msg": "", "img": None, "owner_user_id": ""}
            bots = self._list_bots_data(owner_id=owner_uid)
            owned_uids = {str(b.get("author_id") or "").strip() for b in bots if b.get("author_id")}
            items = [
                it for it in ws_store.list_items(limit=60)
                if isinstance(it, dict) and str(it.get("bot_uid") or "").strip() in owned_uids
            ][:30]
            welcome_status = {
                "uptime": int(time.time() - self._started_at),
                "bots": {"total": len(bots), "live": sum(1 for b in bots if b.get("_live"))},
                "qr_status": qr_snap.get("status", "idle"),
                "api_enabled": bool(self._api_cfg.get("enabled", True)),
            }
        else:
            bots = self._list_bots_data()
            items = ws_store.list_items(limit=30)
            welcome_status = self.build_status()
        await self._send(ws, {
            "ev": "welcome",
            "d": {
                "role": role,
                "owner_user_id": owner_uid if role == "user" else "",
                "status": welcome_status,
                "qr": qr_snap,
                "bots": bots,
                "items": items,
            },
        })

    async def _exec(self, fn, *args):
        loop = asyncio.get_running_loop()
        ctx = contextvars.copy_context()
        return await loop.run_in_executor(None, ctx.run, fn, *args)

    async def _dispatch_raw(self, ws: web.WebSocketResponse, raw: str) -> None:
        self._last_inbound_ts = time.time()
        try:
            pkt = json.loads(raw)
        except Exception:
            await self._send(ws, {"ok": False, "e": "invalid_json"})
            return
        if not isinstance(pkt, dict):
            await self._send(ws, {"ok": False, "e": "invalid_packet"})
            return

        req_id = pkt.get("id")
        op = str(pkt.get("op") or "").strip()
        data = pkt.get("d") if isinstance(pkt.get("d"), dict) else {}
        meta = self._clients.get(ws)
        if meta is None:
            return

        if not meta.get("authed") and op not in ("auth", "auth.login", "ping"):
            await self._send(ws, {"id": req_id, "ok": False, "e": "unauthorized"})
            return

        meta_role = str(meta.get("role") or "admin")
        meta_owner = str(meta.get("owner_user_id") or "").strip()
        d_owner = str(data.get("owner_user_id") or "").strip()
        if meta_role == "user":
            if not meta_owner:
                await self._send(ws, {"id": req_id, "ok": False, "e": "missing_owner_user_id"})
                return
            if d_owner and d_owner != meta_owner:
                await self._send(ws, {"id": req_id, "ok": False, "e": "forbidden_owner_mismatch"})
                return
            eff_role, eff_owner = "user", meta_owner
        else:
            if d_owner:
                eff_role, eff_owner = "user", d_owner
            else:
                eff_role, eff_owner = "admin", ""

        ctx_tok = ws_handlers.set_owner_context(eff_role, eff_owner)
        try:
            res = await self._handle_op(op, data, meta, ws)
            await self._send(ws, {"id": req_id, "ok": True, "d": res})
        except Exception as e:
            await self._send(ws, {"id": req_id, "ok": False, "e": str(e)[:240]})
        finally:
            ws_handlers.reset_owner_context(ctx_tok)

    async def _handle_op(self, op: str, d: dict, meta: dict, ws: web.WebSocketResponse) -> Any:
        eff_role, eff_owner = ws_handlers.get_effective_owner_id()

        if op == "ping":
            return {"t": int(time.time() * 1000)}

        if op == "auth":
            tok = str(d.get("token") or "").strip()
            sess = ws_auth.verify_session_token(tok)
            if sess is not None:
                meta["authed"] = True
                meta["role"] = str(sess.get("r") or "admin")
                meta["owner_user_id"] = str(sess.get("oid") or "").strip()
                meta["email"] = str(sess.get("u") or ("web_user" if meta["role"] == "user" else ws_auth.get_admin_email()))
                asyncio.ensure_future(self._send_welcome(ws))
                return {
                    "authed": True,
                    "email": meta["email"],
                    "role": meta["role"],
                    "owner_user_id": meta["owner_user_id"] if meta["role"] == "user" else "",
                }
            if self._ws_token and tok and ws_auth.hmac.compare_digest(tok.encode("utf-8"), self._ws_token.encode("utf-8")):
                meta["authed"] = True
                meta["role"] = "admin"
                meta["owner_user_id"] = ""
                meta["email"] = ws_auth.get_admin_email()
                asyncio.ensure_future(self._send_welcome(ws))
                return {"authed": True, "email": meta["email"], "role": "admin", "owner_user_id": ""}
            raise ValueError("invalid_token")

        if op == "auth.login":
            ip = str(meta.get("ip") or "unknown")
            if ws_auth.is_rate_limited(ip):
                raise PermissionError("rate_limited")
            em = str(d.get("email") or d.get("username") or "").strip()
            pw = str(d.get("password") or "")
            if not ws_auth.verify_credentials(em, pw):
                ws_auth.record_login_fail(ip)
                raise ValueError("invalid_credentials")
            ws_auth.clear_login_fails(ip)
            admin_email = ws_auth.get_admin_email()
            tok = ws_auth.create_session_token(admin_email, role="admin")
            meta["authed"] = True
            meta["role"] = "admin"
            meta["owner_user_id"] = ""
            meta["email"] = admin_email
            asyncio.ensure_future(self._send_welcome(ws))
            return {"authed": True, "email": admin_email, "role": "admin", "token": tok, "expires_in": ws_auth.SESSION_TTL_SECONDS}

        if op in _ADMIN_ONLY_OPS and eff_role == "user":
            raise PermissionError(f"admin_only:{op}")

        if op == "api.docs":
            base_url = str(meta.get("req_base_url") or self._detected_url or f"http://127.0.0.1:{self._port}")
            ws_url = str(meta.get("req_ws_url") or (base_url.replace("https://", "wss://").replace("http://", "ws://") + "/ws"))
            return ws_docs.build_api_docs(base_url, ws_url, API_GROUPS, _CORE_OPS)

        if op == "api.config.get":
            return {
                "enabled": bool(self._api_cfg.get("enabled", True)),
                "disabled_ops": list(self._api_cfg.get("disabled_ops", [])),
                "disabled_groups": list(self._api_cfg.get("disabled_groups", [])),
                "groups": {k: list(v) for k, v in API_GROUPS.items()},
            }

        if op == "api.config.update":
            with self._lock:
                if isinstance(d.get("enabled"), bool):
                    self._api_cfg["enabled"] = d["enabled"]
                if isinstance(d.get("disabled_groups"), list):
                    self._api_cfg["disabled_groups"] = sorted({str(x) for x in d["disabled_groups"] if str(x) in API_GROUPS})
                if isinstance(d.get("disabled_ops"), list):
                    self._api_cfg["disabled_ops"] = sorted({str(x) for x in d["disabled_ops"] if x and str(x) not in _CORE_OPS})
                grp = str(d.get("group") or "").strip()
                if grp in API_GROUPS and isinstance(d.get("on"), bool):
                    dg = set(self._api_cfg.get("disabled_groups", []))
                    if d["on"]:
                        dg.discard(grp)
                    else:
                        dg.add(grp)
                    self._api_cfg["disabled_groups"] = sorted(dg)
                op_name = str(d.get("op") or "").strip()
                if op_name and op_name not in _CORE_OPS and isinstance(d.get("on"), bool):
                    do = set(self._api_cfg.get("disabled_ops", []))
                    if d["on"]:
                        do.discard(op_name)
                    else:
                        do.add(op_name)
                    self._api_cfg["disabled_ops"] = sorted(do)
                self._save_api_cfg()
            self.publish("status", self.build_status(), force=True)
            return {
                "enabled": bool(self._api_cfg.get("enabled", True)),
                "disabled_ops": list(self._api_cfg.get("disabled_ops", [])),
                "disabled_groups": list(self._api_cfg.get("disabled_groups", [])),
                "groups": {k: list(v) for k, v in API_GROUPS.items()},
            }

        if not self._is_op_allowed(op):
            raise PermissionError(f"api_disabled:{op}")

        if op == "sub":
            chans = d.get("channels") or ([d["channel"]] if d.get("channel") else [])
            for c in chans:
                meta["subs"].add(str(c))
            return {"subs": sorted(meta["subs"])}

        if op == "unsub":
            chans = d.get("channels") or ([d["channel"]] if d.get("channel") else [])
            for c in chans:
                meta["subs"].discard(str(c))
            return {"subs": sorted(meta["subs"])}

        if op in ("status", "system.status"):
            if eff_owner:
                user_bots = self._list_bots_data(owner_id=eff_owner)
                return {
                    "uptime": int(time.time() - self._started_at),
                    "bots": {"total": len(user_bots), "live": sum(1 for b in user_bots if b.get("_live"))},
                    "qr_status": "idle",
                    "api_enabled": bool(self._api_cfg.get("enabled", True)),
                }
            return self.build_status()

        if op == "qr.start":
            from app.login.qr import qr_manager
            max_att = d.get("max_attempts")
            return qr_manager.start(
                max_attempts=int(max_att) if max_att else None,
                force=bool(d.get("force", False)),
                owner_user_id=eff_owner,
                session_id=str(d.get("session_id") or "").strip(),
                prefix=str(d.get("prefix") or ",").strip()[:5],
                allow_claim_unowned=(eff_role == "admin" and not eff_owner),
            )

        if op == "qr.status":
            from app.login.qr import qr_manager
            snap = qr_manager.snapshot(include_img=bool(d.get("include_img", True)))
            snap_owner = str(snap.get("owner_user_id") or "").strip()
            if eff_owner and snap_owner and snap_owner != eff_owner:
                return {"status": "busy", "msg": "Server đang xử lý phiên QR của người dùng khác.", "img": None, "owner_user_id": ""}
            return snap

        if op == "qr.cancel":
            from app.login.qr import qr_manager
            snap = qr_manager.snapshot(include_img=False)
            snap_owner = str(snap.get("owner_user_id") or "").strip()
            if eff_owner and snap_owner and snap_owner != eff_owner:
                raise PermissionError("forbidden_qr_owner")
            return qr_manager.cancel()

        if op == "bot.list":
            bots = self._list_bots_data(owner_id=eff_owner)
            return {"bots": bots, "count": len(bots)}

        if op == "bot.dashboard":
            return await self._exec(ws_handlers.handle_bot_dashboard, self, d)

        if op == "bot.restart":
            from app.login import data as login_data
            if eff_owner:
                _, aid = ws_handlers._resolve_bot_entry_and_uid(self, d)
            else:
                aid = str(d.get("author_id") or "").strip() or None
            await self._exec(login_data.stop_bot_by_id, aid)
            cfg = self._load_login()
            targets = [
                b for b in cfg.get("data", [])
                if isinstance(b, dict)
                and (not aid or ws_handlers._entry_matches_id(b, aid))
                and (not eff_owner or str(b.get("owner_user_id") or "").strip() == eff_owner)
                and isinstance(b.get("session_cookies"), dict)
                and b["session_cookies"].get("zpw_sek")
            ]
            results = []
            for b in targets:
                b["status"] = True
                ok, msg = await self._exec(login_data.start_bot_item, b)
                results.append({"author_id": b.get("author_id"), "ok": ok, "msg": msg})
            self._save_login(cfg)
            self.publish("status", self.build_status(), force=True)
            return {"restarted": len(results), "results": results}

        if op == "bot.manual_login":
            res = await self._exec(ws_handlers.handle_bot_manual_login, self, d)
            ws_store.record(direction="ws", kind="manual_login", bot_uid=str(res.get("author_id") or ""), text=str(res.get("msg") or ""))
            self.publish("status", self.build_status(), force=True)
            return res

        if op == "group.list":
            return await self._exec(ws_handlers.handle_group_list, self, d)

        if op == "group.members.list":
            return await self._exec(ws_handlers.handle_group_members_list, self, d)

        if op == "group.messages.list":
            return await self._exec(ws_handlers.handle_group_messages_list, self, d)

        if op == "group.commands.get":
            return await self._exec(ws_handlers.handle_group_commands_get, self, d)

        if op == "group.commands.toggle":
            res = await self._exec(ws_handlers.handle_group_commands_toggle, self, d)
            ws_store.record(direction="ws", kind="group.cmd", bot_uid=str(d.get("author_id") or ""), thread_id=str(d.get("groupId") or ""), text=f"off={res.get('offCount')}")
            return res

        if op == "group.rules.get":
            return await self._exec(ws_handlers.handle_group_rules_get, self, d)

        if op == "group.rules.set":
            res = await self._exec(ws_handlers.handle_group_rules_set, self, d)
            ws_store.record(direction="ws", kind="group.rules", bot_uid=str(d.get("author_id") or ""), thread_id=str(d.get("groupId") or ("all" if d.get("scopeAll") else "")), text=f"n={res.get('updated_count', 1)}")
            return res

        if op == "group.anti.toggle_all":
            res = await self._exec(ws_handlers.handle_group_anti_toggle_all, self, d)
            item = ws_store.record(
                direction="ws",
                kind="anti.toggle_all",
                bot_uid=str(d.get("author_id") or ""),
                thread_id=str(d.get("groupId") or ("all" if d.get("scopeAll") else "")),
                text=f"enabled={bool(d.get('enabled'))}",
            )
            self.publish("event", item)
            return res

        if op == "group.events.toggle_all":
            res = await self._exec(ws_handlers.handle_group_events_toggle_all, self, d)
            item = ws_store.record(
                direction="ws",
                kind="events.toggle_all",
                bot_uid=str(d.get("author_id") or ""),
                thread_id=str(d.get("groupId") or ("all" if d.get("scopeAll") else "")),
                text=f"enabled={bool(d.get('enabled'))}",
            )
            self.publish("event", item)
            return res

        if op == "group.badwords.update":
            res = await self._exec(ws_handlers.handle_group_badwords_update, self, d)
            item = ws_store.record(
                direction="ws",
                kind="badwords.update",
                bot_uid=str(d.get("author_id") or ""),
                thread_id=str(d.get("groupId") or ""),
            )
            self.publish("event", item)
            return res

        if op == "group.settings.update":
            res = await self._exec(ws_handlers.handle_group_settings_update, self, d)
            item = ws_store.record(direction="ws", kind="group.settings", bot_uid=str(d.get("author_id") or ""), thread_id=str(d.get("groupId") or ("all" if d.get("scopeAll") else "")))
            self.publish("event", item)
            return res

        if op == "group.anti.set":
            res = await self._exec(ws_handlers.handle_group_anti_set, self, d)
            item = ws_store.record(direction="ws", kind="group.anti", bot_uid=str(d.get("author_id") or ""), thread_id=str(d.get("groupId") or ("all" if d.get("scopeAll") else "")), text=f"{d.get('shield') or 'multi'}={d.get('enabled', '')}")
            self.publish("event", item)
            return res

        if op == "group.events.set":
            res = await self._exec(ws_handlers.handle_group_events_set, self, d)
            item = ws_store.record(direction="ws", kind="group.events", bot_uid=str(d.get("author_id") or ""), thread_id=str(d.get("groupId") or ("all" if d.get("scopeAll") else "")), text=f"{d.get('event') or 'multi'}={d.get('enabled', '')}")
            self.publish("event", item)
            return res

        if op == "group.batch.update":
            res = await self._exec(ws_handlers.handle_group_batch_update, self, d)
            item = ws_store.record(direction="ws", kind="group.batch", bot_uid=str(d.get("author_id") or ""), text=f"n={res.get('updated_count')}")
            self.publish("event", item)
            return res

        if op == "group.settings.copy":
            res = await self._exec(ws_handlers.handle_group_settings_copy, self, d)
            item = ws_store.record(direction="ws", kind="group.copy", bot_uid=str(d.get("author_id") or ""), text=f"from={d.get('fromGroupId')} n={res.get('updated_count')}")
            self.publish("event", item)
            return res

        if op == "account.settings.get":
            return await self._exec(ws_handlers.handle_account_settings_get, self, d)

        if op == "account.settings.copy":
            res = await self._exec(ws_handlers.handle_account_settings_copy, self, d)
            item = ws_store.record(direction="ws", kind="acct.copy", bot_uid=str(res.get("to_author_id") or d.get("author_id") or ""), text=f"{res.get('from_author_id')}->{res.get('to_author_id')}")
            self.publish("event", item)
            return res

        if op == "global.settings.update":
            res = await self._exec(ws_handlers.handle_global_settings_update, self, d)
            ws_store.record(direction="ws", kind="global.settings", bot_uid=str(d.get("author_id") or ""))
            return res

        if op == "user.role.action":
            res = await self._exec(ws_handlers.handle_user_role_action, self, d)
            item = ws_store.record(
                direction="ws",
                kind=f"role.{d.get('action','')}"[:24],
                bot_uid=str(d.get("author_id") or ""),
                user_id=str(d.get("uid") or d.get("targetUid") or ""),
            )
            self.publish("event", item)
            return res

        if op == "user.search":
            return await self._exec(ws_handlers.handle_user_search, self, d)

        if op == "user.friends.sync":
            res = await self._exec(ws_handlers.handle_user_friends_sync, self, d)
            ws_store.record(direction="ws", kind="friends.sync", bot_uid=str(d.get("author_id") or ""), text=f"n={res.get('friends_count')}")
            return res

        if op == "checkin.config.get":
            return await self._exec(ws_handlers.handle_checkin_config_get, self, d)

        if op == "checkin.config.update":
            res = await self._exec(ws_handlers.handle_checkin_config_update, self, d)
            ws_store.record(direction="ws", kind="checkin.cfg", text=f"en={res.get('enabled')} tok={res.get('has_token')}")
            return res

        if op == "checkin.test":
            return await self._exec(ws_handlers.handle_checkin_test, self, d)

        if op == "checkin.users.list":
            return await self._exec(ws_handlers.handle_checkin_users_list, self, d)

        if op == "checkin.users.manage":
            res = await self._exec(ws_handlers.handle_checkin_users_manage, self, d)
            ws_store.record(direction="ws", kind=f"dd.{d.get('action','')}"[:24], user_id=str(d.get("zalo_uid") or ""))
            return res

        if op == "adv.get":
            return await self._exec(ws_handlers.handle_adv_get, self, d)

        if op == "adv.groups.list":
            return await self._exec(ws_handlers.handle_adv_groups_list, self, d)

        if op == "adv.groups.update":
            res = await self._exec(ws_handlers.handle_adv_groups_update, self, d)
            item = ws_store.record(
                direction="ws",
                kind="adv.groups",
                bot_uid=str(d.get("author_id") or ""),
                text=f"mode={res.get('mode')} ok={res.get('allowedCount')}/{res.get('total')}",
            )
            self.publish("event", item)
            return res

        if op == "adv.update":
            res = await self._exec(ws_handlers.handle_adv_update, self, d)
            item = ws_store.record(
                direction="ws",
                kind="adv.update",
                bot_uid=str(d.get("author_id") or ""),
                text=f"on={res.get('adv',{}).get('on')} every={res.get('adv',{}).get('interval_min')}m",
            )
            self.publish("event", item)
            return res

        if op == "adv.broadcast":
            res = await self._exec(ws_handlers.handle_adv_broadcast, self, d)
            ws_store.record(direction="ws", kind="adv.broadcast", bot_uid=str(d.get("author_id") or ""))
            return res

        if op == "bg.get":
            return await self._exec(ws_handlers.handle_bg_get, self, d)

        if op == "bg.set":
            res = await self._exec(ws_handlers.handle_bg_set, self, d)
            item = ws_store.record(
                direction="ws",
                kind="bg.set",
                bot_uid=str(d.get("author_id") or ""),
                text=f"{res.get('width')}x{res.get('height')} {res.get('bytes')}B",
            )
            self.publish("event", item)
            self.publish("status", self.build_status(), force=True)
            return res

        if op == "bg.reset":
            res = await self._exec(ws_handlers.handle_bg_reset, self, d)
            item = ws_store.record(direction="ws", kind="bg.reset", bot_uid=str(d.get("author_id") or ""))
            self.publish("event", item)
            self.publish("status", self.build_status(), force=True)
            return res

        if op == "group.sync":
            res = await self._exec(ws_handlers.handle_group_sync, self, d)
            ws_store.record(direction="ws", kind="group.sync", bot_uid=str(d.get("author_id") or ""), text=f"g={res.get('synced_count')} m={res.get('synced_members')}")
            return res

        if op == "group.members.sync":
            res = await self._exec(ws_handlers.handle_group_members_sync, self, d)
            ws_store.record(direction="ws", kind="members.sync", bot_uid=str(d.get("author_id") or ""), thread_id=str(d.get("groupId") or ""), text=f"m={res.get('synced_members')}")
            return res

        if op == "stats.reset":
            res = await self._exec(ws_handlers.handle_stats_reset, self, d)
            ws_store.record(direction="ws", kind="stats.reset", bot_uid=str(d.get("author_id") or ""))
            return res

        if op == "bot.start":
            from app.login import data as login_data
            if eff_owner:
                _, aid = ws_handlers._resolve_bot_entry_and_uid(self, d)
            else:
                aid = str(d.get("author_id") or "").strip()
            cfg = self._load_login()
            items = cfg.get("data", [])
            targets = [
                b for b in items
                if isinstance(b, dict)
                and (not aid or ws_handlers._entry_matches_id(b, aid))
                and (not eff_owner or str(b.get("owner_user_id") or "").strip() == eff_owner)
                and isinstance(b.get("session_cookies"), dict)
                and b["session_cookies"].get("zpw_sek")
            ]
            if not targets:
                raise ValueError("Không tìm thấy bot hợp lệ để chạy")
            results = []
            for b in targets:
                b["status"] = True
                ok, msg = await self._exec(login_data.start_bot_item, b)
                results.append({"author_id": b.get("author_id"), "ok": ok, "msg": msg})
            self._save_login(cfg)
            self.publish("status", self.build_status())
            return {"results": results}

        if op == "bot.stop":
            from app.login import data as login_data
            if eff_owner:
                _, aid = ws_handlers._resolve_bot_entry_and_uid(self, d)
            else:
                aid = str(d.get("author_id") or "").strip() or None
            stopped = await self._exec(login_data.stop_bot_by_id, aid)
            cfg = self._load_login()
            for b in cfg.get("data", []):
                if isinstance(b, dict) and (aid is None or ws_handlers._entry_matches_id(b, aid)):
                    if not eff_owner or str(b.get("owner_user_id") or "").strip() == eff_owner:
                        b["status"] = False
            self._save_login(cfg)
            self.publish("status", self.build_status())
            return {"stopped": stopped}

        if op == "bot.update":
            from app.login import data as login_data
            if eff_owner:
                _, aid = ws_handlers._resolve_bot_entry_and_uid(self, d)
            else:
                aid = str(d.get("author_id") or "").strip()
            cfg = self._load_login()
            bot = next((
                b for b in cfg.get("data", [])
                if isinstance(b, dict)
                and ws_handlers._entry_matches_id(b, aid)
                and (not eff_owner or str(b.get("owner_user_id") or "").strip() == eff_owner)
            ), None)
            if not bot:
                raise ValueError("Bot not found")
            if "username" in d:
                bot["username"] = str(d["username"])
            if "prefix" in d:
                new_p = str(d["prefix"]) or ","
                bot["prefix"] = new_p
                bot["group_prefix"] = new_p
                bot["private_prefix"] = new_p
                client = login_data.get_client_by_id("main" if bot.get("is_main_bot") else aid)
                if client is not None and hasattr(client, "set_prefix_live"):
                    client.set_prefix_live(new_p)
            if "is_main_bot" in d and meta.get("role") != "user":
                bot["is_main_bot"] = bool(d["is_main_bot"])
            if "het_han" in d and meta.get("role") != "user":
                bot["het_han"] = d["het_han"] or None
            if "status" in d:
                bot["status"] = bool(d["status"])
            self._save_login(cfg)
            self.publish("status", self.build_status())
            return {"updated": True, "author_id": bot.get("author_id"), "prefix": bot.get("prefix")}

        if op == "bot.delete":
            from app.login import data as login_data
            if eff_owner:
                _, aid = ws_handlers._resolve_bot_entry_and_uid(self, d)
            else:
                aid = str(d.get("author_id") or "").strip()
            if not aid:
                raise ValueError("Missing author_id")
            await self._exec(login_data.stop_bot_by_id, aid)
            cfg = self._load_login()
            before = len(cfg.get("data", []))
            cfg["data"] = [
                b for b in cfg.get("data", [])
                if not (
                    isinstance(b, dict)
                    and ws_handlers._entry_matches_id(b, aid)
                    and (not eff_owner or str(b.get("owner_user_id") or "").strip() == eff_owner)
                )
            ]
            if len(cfg["data"]) == before:
                raise ValueError("Bot not found")
            self._save_login(cfg)
            self.publish("status", self.build_status())
            return {"deleted": True}

        if op == "bot.logout":
            from app.login import data as login_data
            from app.login.qr import qr_manager
            if eff_owner:
                _, aid = ws_handlers._resolve_bot_entry_and_uid(self, d)
            else:
                aid = str(d.get("author_id") or "").strip() or None
            await self._exec(login_data.stop_bot_by_id, aid)
            if aid:
                cfg = self._load_login()
                cfg["data"] = [
                    b for b in cfg.get("data", [])
                    if not (
                        isinstance(b, dict)
                        and ws_handlers._entry_matches_id(b, aid)
                        and (not eff_owner or str(b.get("owner_user_id") or "").strip() == eff_owner)
                    )
                ]
                self._save_login(cfg)
            elif not eff_owner:
                self._save_login({"data": []})
            ws_store.record(direction="ws", kind="logout", bot_uid=str(aid or ""), user_id=aid or "all")
            self.publish("status", self.build_status())
            if d.get("start_qr"):
                qr_manager.start(owner_user_id=eff_owner, allow_claim_unowned=(eff_role == "admin" and not eff_owner))
            return {"logged_out": True}

        if op == "bot.commands":
            from src.services.utils.jsonio import read_settings
            _, uid = ws_handlers._resolve_bot_entry_and_uid(self, d)
            if not uid:
                return {"commands": [], "count": 0}
            settings = read_settings(uid)
            raw_cmds = settings.get("command", [])
            maint_set = {str(x) for x in settings.get("maintenance", []) if x} if isinstance(settings.get("maintenance"), list) else set()
            cmds = []
            if isinstance(raw_cmds, list):
                for cm in raw_cmds:
                    if isinstance(cm, dict):
                        cname = cm.get("name")
                        cmds.append({
                            "name": cname,
                            "status": bool(cm.get("status", True)),
                            "permission": cm.get("permission", 0),
                            "alias": cm.get("alias", []),
                            "maintenance": str(cname) in maint_set,
                        })
            elif isinstance(raw_cmds, dict):
                for name, cm in raw_cmds.items():
                    if isinstance(cm, dict):
                        cmds.append({
                            "name": name,
                            "status": bool(cm.get("status", True)),
                            "permission": cm.get("permission", 0),
                            "alias": cm.get("alias", []),
                            "maintenance": str(name) in maint_set,
                        })
            return {"commands": cmds, "count": len(cmds)}

        if op == "bot.commands.bulk":
            res = await self._exec(ws_handlers.handle_bot_commands_bulk, self, d)
            ws_store.record(direction="ws", kind="cmd.bulk", bot_uid=str(d.get("author_id") or ""), text=f"n={res.get('updated')} st={res.get('status')}")
            return res

        if op == "bot.command.maintenance":
            res = await self._exec(ws_handlers.handle_bot_command_maintenance, self, d)
            ws_store.record(direction="ws", kind="cmd.maint", bot_uid=str(d.get("author_id") or ""), text=f"en={res.get('enabled')} n={len(res.get('updated', []))}")
            return res

        if op == "bot.command.permission":
            res = await self._exec(ws_handlers.handle_bot_command_permission, self, d)
            ws_store.record(direction="ws", kind="cmd.perm", bot_uid=str(d.get("author_id") or ""), text=f"{res.get('name')}={res.get('permission')}")
            return res

        if op == "features.get":
            return await self._exec(ws_handlers.handle_features_get, self, d)

        if op == "features.toggle":
            res = await self._exec(ws_handlers.handle_features_toggle, self, d)
            item = ws_store.record(direction="ws", kind="feature.toggle", bot_uid=str(d.get("author_id") or ""), text=f"{d.get('feature')}={d.get('enabled', d.get('value'))}")
            self.publish("event", item)
            return res

        if op == "bot.style.get":
            return await self._exec(ws_handlers.handle_bot_style_get, self, d)

        if op == "bot.style.update":
            res = await self._exec(ws_handlers.handle_bot_style_update, self, d)
            ws_store.record(direction="ws", kind="style.update", bot_uid=str(d.get("author_id") or ""))
            return res

        if op == "group.bot.toggle":
            res = await self._exec(ws_handlers.handle_group_bot_toggle, self, d)
            item = ws_store.record(direction="ws", kind="group.bot", bot_uid=str(d.get("author_id") or ""), thread_id=str(d.get("groupId") or ("all" if d.get("scopeAll") else "")), text=f"en={res.get('enabled')}")
            self.publish("event", item)
            return res

        if op == "group.dlauto.toggle":
            res = await self._exec(ws_handlers.handle_group_dlauto_toggle, self, d)
            ws_store.record(direction="ws", kind="group.dlauto", bot_uid=str(d.get("author_id") or ""), thread_id=str(d.get("groupId") or ""), text=f"en={res.get('enabled')}")
            return res

        if op == "group.mute.list":
            return await self._exec(ws_handlers.handle_group_mute_list, self, d)

        if op == "group.mute.set":
            res = await self._exec(ws_handlers.handle_group_mute_set, self, d)
            item = ws_store.record(direction="ws", kind=f"mute.{d.get('action','')}"[:24], bot_uid=str(d.get("author_id") or ""), thread_id=str(d.get("groupId") or ""), user_id=str(d.get("uid") or ""))
            self.publish("event", item)
            return res

        if op == "group.acl.list":
            return await self._exec(ws_handlers.handle_group_acl_list, self, d)

        if op == "group.acl.set":
            res = await self._exec(ws_handlers.handle_group_acl_set, self, d)
            ws_store.record(direction="ws", kind=f"acl.{d.get('action','')}"[:24], bot_uid=str(d.get("author_id") or ""), user_id=str(d.get("uid") or ""))
            return res

        if op == "anti.threshold.get":
            return await self._exec(ws_handlers.handle_anti_threshold_get, self, d)

        if op == "anti.threshold.set":
            res = await self._exec(ws_handlers.handle_anti_threshold_set, self, d)
            ws_store.record(direction="ws", kind="anti.threshold", bot_uid=str(d.get("author_id") or ""), text=f"{d.get('module') or 'default'}={d.get('threshold')}")
            return res

        if op == "group.violations.list":
            return await self._exec(ws_handlers.handle_group_violations_list, self, d)

        if op == "group.violations.clear":
            res = await self._exec(ws_handlers.handle_group_violations_clear, self, d)
            ws_store.record(direction="ws", kind="violations.clear", bot_uid=str(d.get("author_id") or ""), thread_id=str(d.get("groupId") or ("all" if d.get("all") else "")))
            return res

        if op == "group.chat.top":
            return await self._exec(ws_handlers.handle_group_chat_top, self, d)

        if op == "system.health":
            return await self._exec(ws_handlers.handle_system_health, self, d)

        if op == "system.cache.clear":
            res = await self._exec(ws_handlers.handle_system_cache_clear, self, d)
            self.publish("status", self.build_status(), force=True)
            return res

        if op == "system.turso.sync":
            res = await self._exec(ws_handlers.handle_system_turso_sync, self, d)
            self.publish("status", self.build_status(), force=True)
            return res

        if op == "bot.command.toggle":
            from src.services.utils.jsonio import update_settings
            _, uid = ws_handlers._resolve_bot_entry_and_uid(self, d)
            cmd_name = str(d.get("name") or "").strip()
            status = bool(d.get("status", True))
            if not uid or not cmd_name:
                raise ValueError("Missing author_id or name")
            found = {"ok": False}

            def _mut(settings: dict):
                cmds = settings.get("command")
                if isinstance(cmds, list):
                    for cm in cmds:
                        if isinstance(cm, dict) and cm.get("name") == cmd_name:
                            cm["status"] = status
                            found["ok"] = True
                            break
                elif isinstance(cmds, dict) and cmd_name in cmds:
                    cmds[cmd_name]["status"] = status
                    found["ok"] = True
                return settings

            update_settings(uid, _mut)
            if not found["ok"]:
                raise ValueError("Command not found")
            return {"name": cmd_name, "status": status}

        if op == "session.export":
            ip = str(meta.get("ip") or "unknown")
            if ws_auth.is_rate_limited(ip):
                raise PermissionError("rate_limited")
            pw = str(d.get("password") or "")
            if not pw:
                raise PermissionError("password_required")
            if not ws_auth.verify_credentials(ws_auth.get_admin_email(), pw):
                ws_auth.record_login_fail(ip)
                raise ValueError("invalid_password")
            ws_auth.clear_login_fails(ip)
            cfg = self._load_login()
            raw = _dumps(cfg).encode("utf-8")
            return {"b64": base64.b64encode(raw).decode("ascii"), "count": len(cfg.get("data", []))}

        if op == "session.import":
            from app.login import data as login_data
            raw_in = d.get("b64") or d.get("data")
            if isinstance(raw_in, str):
                s = raw_in.strip()
                if s.startswith("{"):
                    parsed = json.loads(s)
                else:
                    parsed = json.loads(base64.b64decode(s).decode("utf-8"))
            elif isinstance(raw_in, dict):
                parsed = raw_in
            else:
                raise ValueError("Missing session data")
            items = parsed.get("data") if isinstance(parsed, dict) else None
            if not isinstance(items, list):
                raise ValueError("Invalid session format")
            valid = [
                it for it in items
                if isinstance(it, dict)
                and it.get("imei")
                and isinstance(it.get("session_cookies"), dict)
                and it["session_cookies"].get("zpw_sek")
            ]
            if not valid:
                raise ValueError("No valid account with imei + zpw_sek")
            self._save_login({"data": valid})
            started = 0
            if d.get("start", True):
                for it in valid:
                    if it.get("status", True):
                        ok, _ = await loop.run_in_executor(None, login_data.start_bot_item, it)
                        if ok:
                            started += 1
            self.publish("status", self.build_status())
            return {"imported": len(valid), "started": started}

        if op in ("zalo.react", "zalo.icon"):
            res = await self._exec(ws_handlers.handle_zalo_react, self, d)
            item = ws_store.record(direction="out", kind="react", bot_uid=str(d.get("author_id") or ""), thread_id=str(d.get("threadId") or ""), text=str(d.get("icon") or "/-heart"))
            self.publish("out", item)
            return res

        if op == "zalo.sticker":
            res = await self._exec(ws_handlers.handle_zalo_sticker, self, d)
            item = ws_store.record(direction="out", kind="sticker", bot_uid=str(d.get("author_id") or ""), thread_id=str(d.get("threadId") or ""), text=str(d.get("stickerId") or ""))
            self.publish("out", item)
            return res

        if op == "icon.settings.get":
            return await self._exec(ws_handlers.handle_icon_settings_get, self, d)

        if op == "icon.settings.update":
            res = await self._exec(ws_handlers.handle_icon_settings_update, self, d)
            ws_store.record(direction="ws", kind="icon.settings", bot_uid=str(d.get("author_id") or ""), text=f"auto={res.get('cmdAutoReact')}")
            return res

        if op == "zalo.send":
            from api.util.Enum import ThreadType
            from api.util.msg import Message
            req_bot = str(d.get("bot_id") or d.get("author_id") or "").strip()
            if eff_owner:
                _, req_bot = ws_handlers._resolve_bot_entry_and_uid(self, {**d, "author_id": req_bot})
            client = ws_handlers._resolve_client_for_uid(self, req_bot) if req_bot else self._resolve_client(None)
            if client is None:
                raise ValueError("Tài khoản bot này chưa hoạt động")
            tid = str(d.get("threadId") or "").strip()
            text = str(d.get("text") or "")
            tt_raw = str(d.get("threadType") or "GROUP").upper()
            tt = ThreadType.USER if tt_raw == "USER" else ThreadType.GROUP
            if not tid or not text:
                raise ValueError("Thiếu threadId hoặc text")
            sent = await self._exec(lambda: client.send(Message(text=text), tid, tt))
            return {"sent": _to_jsonable(sent)}

        if op == "zalo.account":
            req_bot = str(d.get("bot_id") or d.get("author_id") or "").strip()
            if eff_owner:
                _, req_bot = ws_handlers._resolve_bot_entry_and_uid(self, {**d, "author_id": req_bot})
            client = ws_handlers._resolve_client_for_uid(self, req_bot) if req_bot else self._resolve_client(None)
            if client is None:
                raise ValueError("Tài khoản bot này chưa hoạt động")
            info = await self._exec(client.fetchAccountInfo)
            return _to_jsonable(info)

        if op == "zalo.call":
            req_bot = str(d.get("bot_id") or d.get("author_id") or "").strip()
            if eff_owner:
                _, req_bot = ws_handlers._resolve_bot_entry_and_uid(self, {**d, "author_id": req_bot})
            client = ws_handlers._resolve_client_for_uid(self, req_bot) if req_bot else self._resolve_client(None)
            if client is None:
                raise ValueError("Tài khoản bot này chưa hoạt động")
            method_name = str(d.get("method") or "").strip()
            if not method_name or method_name.startswith("_") or method_name not in _get_allowed_zalo_methods():
                raise PermissionError(f"method_not_allowed:{method_name}")
            fn = getattr(client, method_name, None)
            if not callable(fn):
                raise ValueError(f"Không tìm thấy method: {method_name}")
            args = d.get("args") if isinstance(d.get("args"), list) else []
            kwargs = d.get("kwargs") if isinstance(d.get("kwargs"), dict) else {}

            def _invoke():
                res = fn(*args, **kwargs)
                if inspect.iscoroutine(res):
                    return asyncio.run(res)
                return res

            result = await self._exec(_invoke)
            item = ws_store.record(
                direction="ws",
                kind=f"api.{method_name}"[:24],
                bot_uid=str(getattr(client, "uid", "") or ""),
                text=str(kwargs)[:120] if kwargs else "",
            )
            self.publish("event", item)
            return _to_jsonable(result)

        if op == "data.list":
            lim = int(d.get("limit", 50))
            if eff_owner:
                owned = self._owned_uids_set(eff_owner)
                raw_items = ws_store.list_items(
                    limit=max(50, lim * 3),
                    direction=d.get("dir") or None,
                    kind=d.get("kind") or None,
                )
                items = [
                    it for it in raw_items
                    if isinstance(it, dict) and str(it.get("bot_uid") or "").strip() in owned
                ][:lim]
                return {"items": items, "stats": {"total": len(items)}}
            items = ws_store.list_items(
                limit=lim,
                direction=d.get("dir") or None,
                kind=d.get("kind") or None,
            )
            return {"items": items, "stats": ws_store.stats()}

        if op == "data.stats":
            if eff_owner:
                owned = self._owned_uids_set(eff_owner)
                cnt = sum(
                    1 for it in ws_store.list_items(limit=200)
                    if isinstance(it, dict) and str(it.get("bot_uid") or "").strip() in owned
                )
                return {"total": cnt}
            return ws_store.stats()

        if op == "data.clear":
            ws_store.clear()
            self.publish("status", self.build_status())
            return {"cleared": True}

        if op == "logs.get":
            lim = max(1, min(150, int(d.get("limit", 80))))
            req_uid = str(d.get("author_id") or "").strip()
            if eff_owner:
                owned = self._owned_uids_set(eff_owner)
                if req_uid:
                    _, uid = ws_handlers._resolve_bot_entry_and_uid(self, d)
                    with self._lock:
                        items = [x for x in self._logs if str(x.get("uid") or "") == uid][-lim:]
                else:
                    with self._lock:
                        items = [x for x in self._logs if str(x.get("uid") or "") in owned][-lim:]
                return {"logs": items}
            with self._lock:
                if req_uid:
                    items = [x for x in self._logs if str(x.get("uid") or "") in ("", req_uid)][-lim:]
                else:
                    items = list(self._logs)[-lim:]
            return {"logs": items}

        raise ValueError(f"Unknown op: {op}")

    async def _keepalive_loop(self) -> None:
        if os.environ.get("KEEPALIVE_ENABLED", "1") == "0":
            self._ka_state.update({"enabled": False, "url": "", "last_error": "disabled"})
            return
        try:
            interval = max(1, int(os.environ.get("KEEPALIVE_INTERVAL", "480")))
        except Exception:
            interval = 480
        self._ka_state.update({
            "enabled": True,
            "url": "",
            "interval": interval,
            "last_status": None,
            "last_error": "",
        })
        import aiohttp
        timeout = aiohttp.ClientTimeout(total=10)
        ka_headers = {"User-Agent": "zbot-keepalive/1.0", "Cache-Control": "no-cache"}
        assert self._stop_async is not None
        async with aiohttp.ClientSession(timeout=timeout, headers=ka_headers) as session:
            while not self._stop_async.is_set():
                target = (
                    os.environ.get("KEEPALIVE_URL", "").strip()
                    or os.environ.get("RENDER_EXTERNAL_URL", "").strip()
                    or self._detected_url
                )
                if not target:
                    try:
                        await asyncio.wait_for(self._stop_async.wait(), timeout=30)
                        break
                    except asyncio.TimeoutError:
                        continue
                url = target.rstrip("/") + "/health?ka=1"
                self._ka_state["url"] = url
                try:
                    async with session.get(url) as resp:
                        self._ka_state["last_status"] = resp.status
                        self._ka_state["last_ok"] = 200 <= resp.status < 400
                        self._ka_state["last_error"] = ""
                        self._ka_state["count"] = int(self._ka_state.get("count", 0)) + 1
                        self._ka_state["last_ts"] = int(time.time())
                except Exception as e:
                    self._ka_state["last_ok"] = False
                    self._ka_state["last_error"] = str(e)[:120]
                    self._ka_state["last_ts"] = int(time.time())
                wait_s = interval if self._ka_state.get("last_ok") else min(interval, 60)
                try:
                    await asyncio.wait_for(self._stop_async.wait(), timeout=wait_s)
                    break
                except asyncio.TimeoutError:
                    pass

    async def _serve(self) -> None:
        self._stop_async = asyncio.Event()
        app = web.Application(client_max_size=_WS_MAX_MSG_SIZE)
        app.router.add_route("GET", "/", self._handle_index)
        app.router.add_route("HEAD", "/", self._handle_index)
        app.router.add_route("GET", "/health", self._handle_health)
        app.router.add_route("HEAD", "/health", self._handle_health)
        app.router.add_route("OPTIONS", "/health", self._handle_options)
        app.router.add_route("GET", "/bg/preview", self._handle_bg_preview)
        app.router.add_route("HEAD", "/bg/preview", self._handle_bg_preview)
        app.router.add_route("OPTIONS", "/bg/preview", self._handle_options)
        app.router.add_route("POST", "/api/auth/login", self._handle_auth_login)
        app.router.add_route("OPTIONS", "/api/auth/login", self._handle_options)
        app.router.add_route("POST", "/api/auth/logout", self._handle_auth_logout)
        app.router.add_route("OPTIONS", "/api/auth/logout", self._handle_options)
        app.router.add_route("GET", "/api/auth/me", self._handle_auth_me)
        app.router.add_route("OPTIONS", "/api/auth/me", self._handle_options)
        app.router.add_route("POST", "/api/web-user/token", self._handle_web_user_token)
        app.router.add_route("OPTIONS", "/api/web-user/token", self._handle_options)
        app.router.add_route("POST", "/api/qr/start", self._handle_qr_start_http)
        app.router.add_route("OPTIONS", "/api/qr/start", self._handle_options)
        app.router.add_route("GET", "/api/qr/status", self._handle_qr_status_http)
        app.router.add_route("OPTIONS", "/api/qr/status", self._handle_options)
        app.router.add_route("POST", "/api/qr/cancel", self._handle_qr_cancel_http)
        app.router.add_route("OPTIONS", "/api/qr/cancel", self._handle_options)
        app.router.add_route("POST", "/api/ws/connect", self._handle_ws_connect)
        app.router.add_route("OPTIONS", "/api/ws/connect", self._handle_options)
        app.router.add_route("POST", "/ws/connect", self._handle_ws_connect)
        app.router.add_route("OPTIONS", "/ws/connect", self._handle_options)
        app.router.add_route("GET", "/api/docs", self._handle_api_docs)
        app.router.add_route("OPTIONS", "/api/docs", self._handle_options)
        app.router.add_get("/ws", self._handle_ws)

        self._runner = web.AppRunner(app, access_log=None)
        await self._runner.setup()
        self._site = web.TCPSite(self._runner, self._host, self._port)
        await self._site.start()
        # Capture actual port if port=0 was requested.
        try:
            sockets = self._site._server.sockets
            if sockets:
                self._port = int(sockets[0].getsockname()[1])
        except Exception:
            pass
        self._ready.set()
        print(f"[WS-Gateway] Running on http://{self._host}:{self._port}/ (WS: /ws | Health: /health)", flush=True)

        ka_task = asyncio.create_task(self._keepalive_loop())
        await self._stop_async.wait()
        ka_task.cancel()
        try:
            await ka_task
        except asyncio.CancelledError:
            pass

        for ws in list(self._clients.keys()):
            try:
                await ws.close()
            except Exception:
                pass
        self._clients.clear()
        if self._runner is not None:
            await self._runner.cleanup()

    def start(self, host: str = "0.0.0.0", port: Optional[int] = None) -> int:
        if self.is_running():
            return self._port
        if port is None:
            raw = os.environ.get("PORT", "").strip() or os.environ.get("WS_PORT", "").strip() or "8080"
            try:
                port = int(raw)
            except Exception:
                port = 8080
        self._host = host
        self._port = port
        self._ready.clear()

        def _runner_thread():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            self._loop = loop
            try:
                loop.run_until_complete(self._serve())
            except Exception as e:
                print(f"[WS-Gateway] Server error: {e}", flush=True)
                self._ready.set()
            finally:
                try:
                    loop.close()
                except Exception:
                    pass
                self._loop = None

        self._thread = threading.Thread(target=_runner_thread, name="ws-gateway", daemon=True)
        self._thread.start()
        self._ready.wait(timeout=5.0)
        return self._port

    def stop(self) -> None:
        loop = self._loop
        ev = self._stop_async
        if loop is not None and ev is not None and not loop.is_closed():
            try:
                loop.call_soon_threadsafe(ev.set)
            except Exception:
                pass
        t = self._thread
        if t is not None and t.is_alive():
            t.join(timeout=3.0)
        self._thread = None


ws_hub = WSGateway()


def start_ws_gateway(host: str = "0.0.0.0", port: Optional[int] = None) -> int:
    return ws_hub.start(host=host, port=port)


def stop_ws_gateway() -> None:
    ws_hub.stop()
