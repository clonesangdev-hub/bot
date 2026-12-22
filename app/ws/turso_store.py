import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

_TABLE_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,40}$")
_ALLOWED_CFG_FILES = frozenset({
    "adv_status.json",
    "adv_config.json",
    "adv_allow.json",
    "adv_disable.json",
    "adv_card.json",
    "rep_react.json",
    "reactor_burst.json",
    "web_checkin_config.json",
    "web_checkin_users.json",
})
_DOTENV_TRIED = False


def _ensure_dotenv() -> None:
    global _DOTENV_TRIED
    if _DOTENV_TRIED:
        return
    _DOTENV_TRIED = True
    if os.environ.get("TURSO_DATABASE_URL") and os.environ.get("TURSO_AUTH_TOKEN"):
        return
    try:
        from dotenv import load_dotenv
        load_dotenv(override=False)
    except Exception:
        pass


def _normalize_pipeline_url(raw_url: str) -> str:
    url = str(raw_url or "").strip().rstrip("/")
    if not url:
        return ""
    if url.startswith("libsql://"):
        url = "https://" + url[len("libsql://"):]
    elif url.startswith("wss://"):
        url = "https://" + url[len("wss://"):]
    elif url.startswith("ws://"):
        url = "http://" + url[len("ws://"):]
    elif not url.startswith(("https://", "http://")):
        url = "https://" + url
    if not url.endswith("/v2/pipeline"):
        url = url + "/v2/pipeline"
    return url


def _sql_arg(val: Any) -> Dict[str, str]:
    if isinstance(val, int) and not isinstance(val, bool):
        return {"type": "integer", "value": str(val)}
    return {"type": "text", "value": str(val)}


def _has_valid_login(data: Any) -> bool:
    if not isinstance(data, dict):
        return False
    items = data.get("data")
    if not isinstance(items, list):
        return False
    return any(
        isinstance(it, dict)
        and it.get("imei")
        and isinstance(it.get("session_cookies"), dict)
        and it["session_cookies"].get("zpw_sek")
        for it in items
    )


def _atomic_write_json(path: str, obj: Any) -> None:
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    tmp = f"{path}.tmp.{os.getpid()}.{threading.get_ident()}"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(tmp, path)
    except Exception:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except Exception:
            pass
        raise


def _read_json_safe(path: str) -> Any:
    if not os.path.isfile(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


class TursoStore:
    """Isolated key-value persistence on Turso (libSQL) via Hrana HTTP v2 API.

    Safety guarantee: ONLY ever creates/reads/upserts inside a single dedicated
    table (default: `zbot_kv`). Never executes DROP, DELETE, TRUNCATE, or ALTER,
    and never touches any other table in the database.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._pending: Dict[str, str] = {}
        self._timer: Optional[threading.Timer] = None
        self._restoring = False
        self._table_ready = False
        self._writes = 0
        self._errors = 0
        self._last_sync = 0
        self._restored = 0

    def _config(self) -> Tuple[str, str, str]:
        _ensure_dotenv()
        url = _normalize_pipeline_url(os.environ.get("TURSO_DATABASE_URL", ""))
        token = os.environ.get("TURSO_AUTH_TOKEN", "").strip()
        raw_table = (os.environ.get("TURSO_ZBOT_TABLE", "zbot_kv") or "zbot_kv").strip()
        table = raw_table if _TABLE_RE.match(raw_table) else "zbot_kv"
        return url, token, table

    def is_enabled(self) -> bool:
        url, token, _ = self._config()
        return bool(url and token)

    def is_restoring(self) -> bool:
        return self._restoring

    def status(self) -> Dict[str, Any]:
        url, token, table = self._config()
        return {
            "enabled": bool(url and token),
            "table": table,
            "writes": self._writes,
            "errors": self._errors,
            "last_sync": self._last_sync,
            "restored": self._restored,
        }

    def _pipeline(self, stmts: List[Dict[str, Any]], timeout: float = 10.0) -> List[Dict[str, Any]]:
        url, token, _ = self._config()
        if not url or not token:
            raise RuntimeError("Turso not configured")
        requests_payload: List[Dict[str, Any]] = [
            {"type": "execute", "stmt": stmt} for stmt in stmts
        ]
        requests_payload.append({"type": "close"})
        body = json.dumps({"requests": requests_payload}, separators=(",", ":")).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=body,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        results = data.get("results") or []
        return results[: len(stmts)]

    def _create_table_stmt(self, table: str) -> Dict[str, Any]:
        return {
            "sql": (
                f"CREATE TABLE IF NOT EXISTS {table} ("
                "k TEXT PRIMARY KEY, "
                "v TEXT NOT NULL, "
                "updated_at INTEGER NOT NULL"
                ")"
            )
        }

    def _upsert_stmt(self, table: str, key: str, val_json: str, ts: Optional[int] = None) -> Dict[str, Any]:
        now = int(time.time() if ts is None else ts)
        return {
            "sql": (
                f"INSERT INTO {table} (k, v, updated_at) VALUES (?, ?, ?) "
                "ON CONFLICT(k) DO UPDATE SET v = excluded.v, updated_at = excluded.updated_at"
            ),
            "args": [_sql_arg(key), _sql_arg(val_json), _sql_arg(now)],
        }

    def ensure_table(self) -> bool:
        if not self.is_enabled():
            return False
        _, _, table = self._config()
        try:
            res = self._pipeline([self._create_table_stmt(table)])
            ok = bool(res and res[0].get("type") == "ok")
            if ok:
                self._table_ready = True
            else:
                self._errors += 1
            return ok
        except Exception:
            self._errors += 1
            return False

    def get_sync(self, key: str) -> Any:
        if not self.is_enabled():
            return None
        _, _, table = self._config()
        try:
            stmts = []
            if not self._table_ready:
                stmts.append(self._create_table_stmt(table))
            stmts.append({
                "sql": f"SELECT v FROM {table} WHERE k = ? LIMIT 1",
                "args": [_sql_arg(key)],
            })
            res = self._pipeline(stmts)
            sel = res[-1]
            if sel.get("type") != "ok":
                self._errors += 1
                return None
            self._table_ready = True
            rows = sel.get("response", {}).get("result", {}).get("rows") or []
            if not rows or not rows[0]:
                return None
            raw = rows[0][0].get("value")
            return json.loads(raw) if isinstance(raw, str) else None
        except Exception:
            self._errors += 1
            return None

    def set_sync(self, key: str, obj: Any) -> bool:
        if self._restoring or not self.is_enabled():
            return False
        _, _, table = self._config()
        try:
            val_json = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
            stmts = []
            if not self._table_ready:
                stmts.append(self._create_table_stmt(table))
            stmts.append(self._upsert_stmt(table, key, val_json))
            res = self._pipeline(stmts)
            ok = all(r.get("type") == "ok" for r in res)
            if ok:
                self._table_ready = True
                self._writes += 1
                self._last_sync = int(time.time())
            else:
                self._errors += 1
            return ok
        except Exception:
            self._errors += 1
            return False

    def set_debounced(self, key: str, obj: Any, delay: float = 3.0) -> None:
        if self._restoring or not self.is_enabled():
            return
        try:
            val_json = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
        except Exception:
            return
        with self._lock:
            self._pending[str(key)] = val_json
            if self._timer is None or not self._timer.is_alive():
                t = threading.Timer(max(0.2, float(delay)), self.flush)
                t.daemon = True
                self._timer = t
                t.start()

    def flush(self) -> bool:
        with self._lock:
            if self._timer is not None:
                try:
                    self._timer.cancel()
                except Exception:
                    pass
                self._timer = None
            if not self._pending:
                return True
            batch = dict(self._pending)
            self._pending.clear()
        if not self.is_enabled():
            return False
        _, _, table = self._config()
        try:
            now = int(time.time())
            stmts: List[Dict[str, Any]] = []
            if not self._table_ready:
                stmts.append(self._create_table_stmt(table))
            for k, v in batch.items():
                stmts.append(self._upsert_stmt(table, k, v, ts=now))
            res = self._pipeline(stmts)
            ok = all(r.get("type") == "ok" for r in res)
            if ok:
                self._table_ready = True
                self._writes += len(batch)
                self._last_sync = now
            else:
                self._errors += 1
                with self._lock:
                    for k, v in batch.items():
                        self._pending.setdefault(k, v)
            return ok
        except Exception:
            self._errors += 1
            with self._lock:
                for k, v in batch.items():
                    self._pending.setdefault(k, v)
            return False

    def restore_all_to_disk(self, data_dir: Optional[str] = None) -> Dict[str, Any]:
        summary: Dict[str, Any] = {"enabled": False, "restored": 0, "seeded": 0, "keys": []}
        if not self.is_enabled():
            return summary
        summary["enabled"] = True
        base_dir = data_dir or os.environ.get("DATA_DIR", "data/config")
        _, _, table = self._config()

        try:
            res = self._pipeline([
                self._create_table_stmt(table),
                {"sql": f"SELECT k, v FROM {table}"},
            ], timeout=12.0)
            if len(res) < 2 or res[0].get("type") != "ok" or res[1].get("type") != "ok":
                self._errors += 1
                return summary
            self._table_ready = True
            raw_rows = res[1].get("response", {}).get("result", {}).get("rows") or []
        except Exception:
            self._errors += 1
            return summary

        remote: Dict[str, Any] = {}
        for row in raw_rows:
            if not row or len(row) < 2:
                continue
            rk = row[0].get("value")
            rv = row[1].get("value")
            if not isinstance(rk, str) or not isinstance(rv, str):
                continue
            try:
                remote[rk] = json.loads(rv)
            except Exception:
                continue

        to_seed: Dict[str, Any] = {}
        self._restoring = True
        try:
            # 1. login.json
            login_path = os.path.join(base_dir, "login.json")
            local_login = _read_json_safe(login_path)
            remote_login = remote.get("login_json")
            if _has_valid_login(remote_login) and not _has_valid_login(local_login):
                _atomic_write_json(login_path, remote_login)
                summary["restored"] += 1
                summary["keys"].append("login_json")
            elif _has_valid_login(local_login) and not _has_valid_login(remote_login):
                to_seed["login_json"] = local_login

            # 2. portal_auth.json
            pa_path = os.path.join(base_dir, "portal_auth.json")
            local_pa = _read_json_safe(pa_path)
            remote_pa = remote.get("portal_auth")
            if isinstance(remote_pa, dict) and remote_pa.get("secret") and not (isinstance(local_pa, dict) and local_pa.get("secret")):
                _atomic_write_json(pa_path, remote_pa)
                summary["restored"] += 1
                summary["keys"].append("portal_auth")
            elif isinstance(local_pa, dict) and local_pa.get("secret") and not isinstance(remote_pa, dict):
                to_seed["portal_auth"] = local_pa

            # 3. ws_api_config.json
            api_path = os.path.join(base_dir, "ws_api_config.json")
            remote_api = remote.get("ws_api_config")
            if isinstance(remote_api, dict):
                _atomic_write_json(api_path, remote_api)
                summary["restored"] += 1
                summary["keys"].append("ws_api_config")

            # 4. bot_settings:<uid> -> <base_dir>/bot/Data-<uid>.json
            bot_dir = os.path.join(base_dir, "bot")
            for k, val in remote.items():
                if not k.startswith("bot_settings:") or not isinstance(val, dict):
                    continue
                uid = k[len("bot_settings:"):].strip()
                if not uid or "/" in uid or "\\" in uid or ".." in uid:
                    continue
                dst = os.path.join(bot_dir, f"Data-{uid}.json")
                local_d = _read_json_safe(dst)
                should_write = False
                if not isinstance(local_d, dict) or not local_d:
                    should_write = True
                else:
                    l_cmds = len(local_d.get("command") or []) if isinstance(local_d.get("command"), list) else 0
                    r_cmds = len(val.get("command") or []) if isinstance(val.get("command"), list) else 0
                    if r_cmds > l_cmds or (r_cmds == l_cmds and len(val) > len(local_d)):
                        should_write = True
                if should_write:
                    _atomic_write_json(dst, val)
                    summary["restored"] += 1
                    summary["keys"].append(k)

            # 5. Allowlisted config JSONs
            for k, val in remote.items():
                if not k.startswith("cfg:"):
                    continue
                fname = k[len("cfg:"):].strip()
                if fname not in _ALLOWED_CFG_FILES:
                    continue
                dst = os.path.join(base_dir, fname)
                _atomic_write_json(dst, val)
                summary["restored"] += 1
                summary["keys"].append(k)

            # 6. Per-account ADV bundles: adv:<uid> -> <base_dir>/adv/adv_<uid>.json
            adv_dir = os.path.join(base_dir, "adv")
            for k, val in remote.items():
                if not k.startswith("adv:") or not isinstance(val, dict):
                    continue
                uid = k[len("adv:"):].strip()
                if not uid or "/" in uid or "\\" in uid or ".." in uid:
                    continue
                dst = os.path.join(adv_dir, f"adv_{uid}.json")
                _atomic_write_json(dst, val)
                summary["restored"] += 1
                summary["keys"].append(k)

            # 7. Per-account group caches: groups_cache:<uid> -> <base_dir>/groups_cache_<uid>.json
            for k, val in remote.items():
                if not k.startswith("groups_cache:") or not isinstance(val, list):
                    continue
                uid = k[len("groups_cache:"):].strip()
                if not uid or "/" in uid or "\\" in uid or ".." in uid:
                    continue
                dst = os.path.join(base_dir, f"groups_cache_{uid}.json")
                local_gc = _read_json_safe(dst)
                local_len = len(local_gc) if isinstance(local_gc, list) else 0
                if not local_gc or len(val) >= local_len:
                    _atomic_write_json(dst, val)
                    summary["restored"] += 1
                    summary["keys"].append(k)

            # 8. Per-account member name caches: members_cache:<uid> -> <base_dir>/members_cache_<uid>.json
            for k, val in remote.items():
                if not k.startswith("members_cache:") or not isinstance(val, dict):
                    continue
                uid = k[len("members_cache:"):].strip()
                if not uid or "/" in uid or "\\" in uid or ".." in uid:
                    continue
                dst = os.path.join(base_dir, f"members_cache_{uid}.json")
                local_mc = _read_json_safe(dst)
                l_named = sum(1 for v in local_mc.values() if isinstance(v, dict) and v.get("name")) if isinstance(local_mc, dict) else 0
                r_named = sum(1 for v in val.values() if isinstance(v, dict) and v.get("name"))
                if not local_mc or r_named > l_named:
                    _atomic_write_json(dst, val)
                    summary["restored"] += 1
                    summary["keys"].append(k)

            # 9. Per-account rep_react configs: rep_react:<uid> -> <base_dir>/rep_react/rep_react_<uid>.json
            rr_dir = os.path.join(base_dir, "rep_react")
            for k, val in remote.items():
                if not k.startswith("rep_react:") or not isinstance(val, dict):
                    continue
                uid = k[len("rep_react:"):].strip()
                if not uid or "/" in uid or "\\" in uid or ".." in uid:
                    continue
                dst = os.path.join(rr_dir, f"rep_react_{uid}.json")
                _atomic_write_json(dst, val)
                summary["restored"] += 1
                summary["keys"].append(k)
        finally:
            self._restoring = False

        if to_seed:
            now = int(time.time())
            try:
                stmts = [
                    self._upsert_stmt(table, k, json.dumps(v, ensure_ascii=False, separators=(",", ":")), ts=now)
                    for k, v in to_seed.items()
                ]
                res_seed = self._pipeline(stmts)
                if all(r.get("type") == "ok" for r in res_seed):
                    summary["seeded"] = len(to_seed)
                    self._writes += len(to_seed)
                    self._last_sync = now
            except Exception:
                self._errors += 1

        self._restored = int(summary["restored"])
        return summary


turso_store = TursoStore()
