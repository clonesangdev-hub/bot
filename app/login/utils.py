from .packages import *
import re
_ZPW_KV_RE = re.compile(r'zpw_sek["\']?\s*:\s*["\']([^"\']+)["\']', re.IGNORECASE)
def get_clientlist() -> Dict[str, object]:
    return clientlist
def parse_cookie_input(raw: str) -> Dict[str, str]:
    if raw is None:
        return {}
    text = str(raw).strip()
    if not text:
        return {}
    if len(text) >= 2 and text[0] == text[-1] and text[0] in ("\"", "'"):
        inner = text[1:-1].strip()
        if inner:
            text = inner
    m = _ZPW_KV_RE.search(text)
    if m:
        token = m.group(1).strip()
        if token:
            try:
                candidate = text if text.startswith("{") else "{" + text + "}"
                parsed = json.loads(candidate)
                if isinstance(parsed, dict) and parsed.get("zpw_sek"):
                    return {k: v for k, v in parsed.items() if isinstance(v, str)}
            except Exception:
                pass
            return {"zpw_sek": token}
    def _dig_for_zpw(obj):
        if isinstance(obj, dict):
            if "zpw_sek" in obj and isinstance(obj.get("zpw_sek"), str) and obj.get("zpw_sek"):
                return obj
            for v in obj.values():
                found = _dig_for_zpw(v)
                if found:
                    return found
        elif isinstance(obj, list):
            for it in obj:
                found = _dig_for_zpw(it)
                if found:
                    return found
        return None
    if text[:1] in ("{", "["):
        try:
            parsed = json.loads(text)
        except Exception:
            parsed = None
        if parsed is not None:
            if isinstance(parsed, list) and parsed and isinstance(parsed[0], dict) and "name" in parsed[0]:
                cookies = {}
                for it in parsed:
                    name = it.get("name")
                    value = it.get("value")
                    if name and value is not None:
                        cookies[name] = value
                if "zpw_sek" in cookies:
                    return cookies
            found = _dig_for_zpw(parsed)
            if found:
                return {k: v for k, v in found.items() if isinstance(v, str)}
    if "=" in text and ("; " in text or ";" in text or (text.count("=") >= 1 and " " not in text.split("=")[0])):
        try:
            cookies = {}
            for part in text.split(";"):
                part = part.strip()
                if not part or "=" not in part:
                    continue
                k, v = part.split("=", 1)
                k, v = k.strip(), v.strip()
                if k:
                    cookies[k] = v
            if "zpw_sek" in cookies:
                return cookies
        except Exception:
            pass
    return {"zpw_sek": text}
def save_json(filename: str, data: Dict) -> None:
    with lock:
        tmp_path = f"{filename}.tmp.{threading.get_ident()}"
        try:
            parent = os.path.dirname(filename)
            if parent:
                os.makedirs(parent, exist_ok=True)
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
            os.replace(tmp_path, filename)
        except Exception as e:
            try:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
            except Exception:
                pass
            logger.error(f"Lỗi khi lưu dữ liệu vào {filename}: {e}")
def load_json(filename: str) -> Dict:
    try:
        with open(filename, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        logger.error(f"Lỗi: Không tìm thấy tệp {filename}")
        return {"data": []}
    except json.JSONDecodeError:
        logger.error(f"Lỗi: Không thể giải mã JSON từ {filename}")
        return {"data": []}
def save_config(data: Dict) -> None:
    save_json(logindb, data)
def save_username_to_config(username: str, author_id: str, imei: str) -> None:
    with lock:
        try:
            data = load_json(logindb)
            if "data" not in data:
                data["data"] = []
            updated = False
            new_aid = str(author_id or "").strip()
            for user in data["data"]:
                if user.get("imei") == imei or str(user.get("author_id") or "") == new_aid:
                    old_aid = str(user.get("author_id") or "").strip()
                    aliases = [str(x).strip() for x in (user.get("alias_uids") or []) if str(x).strip()]
                    if old_aid and old_aid != new_aid and old_aid not in aliases:
                        aliases.append(old_aid)
                    if aliases:
                        user["alias_uids"] = aliases[-5:]
                    user["username"] = username
                    user["author_id"] = new_aid or old_aid
                    tmp_path = f"{logindb}.tmp.{threading.get_ident()}"
                    try:
                        parent = os.path.dirname(logindb)
                        if parent:
                            os.makedirs(parent, exist_ok=True)
                        with open(tmp_path, "w", encoding="utf-8") as file:
                            json.dump(data, file, ensure_ascii=False, separators=(",", ":"))
                        os.replace(tmp_path, logindb)
                    except Exception:
                        if os.path.exists(tmp_path):
                            try:
                                os.remove(tmp_path)
                            except Exception:
                                pass
                        raise
                    updated = True
                    try:
                        from app.ws.turso_store import turso_store
                        turso_store.set_debounced("login_json", data, delay=1.5)
                    except Exception:
                        pass
                    break
            if not updated:
                logger.warning(f"Không tìm thấy bot với imei={imei} hoặc author_id={author_id} để update username")
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật username vào login.json: {e}")