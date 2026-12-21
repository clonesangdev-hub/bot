import base64
from .index import *


def _has_valid_account(data: dict) -> bool:
    items = data.get("data") if isinstance(data, dict) else None
    if not isinstance(items, list):
        return False
    return any(
        isinstance(item, dict)
        and item.get("imei")
        and isinstance(item.get("session_cookies"), dict)
        and item.get("session_cookies").get("zpw_sek")
        and item.get("status") is True
        for item in items
    )


def _restore_from_session_env() -> bool:
    """Restore login.json from SESSION_JSON_B64 or ZALO_SESSION_JSON if provided."""
    raw_b64 = os.environ.get("SESSION_JSON_B64", "").strip()
    raw_json = os.environ.get("ZALO_SESSION_JSON", "").strip()
    if not raw_b64 and not raw_json:
        return False
    try:
        if raw_b64:
            decoded = base64.b64decode(raw_b64).decode("utf-8")
            parsed = json.loads(decoded)
        else:
            parsed = json.loads(raw_json)
        items = parsed.get("data") if isinstance(parsed, dict) else (parsed if isinstance(parsed, list) else None)
        if not isinstance(items, list):
            return False
        valid = [
            it for it in items
            if isinstance(it, dict)
            and it.get("imei")
            and isinstance(it.get("session_cookies"), dict)
            and it["session_cookies"].get("zpw_sek")
        ]
        if not valid:
            return False
        save_json(logindb, {"data": valid})
        logger.info(f"Đã khôi phục {len(valid)} tài khoản từ biến môi trường SESSION_JSON_B64/ZALO_SESSION_JSON.")
        return True
    except Exception as e:
        logger.error(f"Lỗi khi khôi phục session từ env: {e}")
        return False


def sync_config_into_logindb() -> None:
    try:
        data = load_json(logindb) if os.path.exists(logindb) else {"data": []}
        if not isinstance(data, dict) or "data" not in data:
            data = {"data": []}
        if _has_valid_account(data):
            return

        if _restore_from_session_env():
            return

        import importlib
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        if base_dir not in sys.path:
            sys.path.insert(0, base_dir)
        try:
            cfg = importlib.import_module("config")
        except ImportError:
            cfg = None
        imei = (getattr(cfg, "IMEI", None) if cfg else None) or os.environ.get("ZALO_IMEI")
        zpw_sek_raw = (
            (getattr(cfg, "ZPW_SEK", None) if cfg else None)
            or os.environ.get("ZALO_COOKIE")
            or os.environ.get("ZALO_ZPW_SEK")
        )
        if not imei or not zpw_sek_raw:
            return
        session_cookies = parse_cookie_input(zpw_sek_raw)
        if not session_cookies.get("zpw_sek"):
            logger.error("config.py / env: ZPW_SEK không hợp lệ, bỏ qua đồng bộ.")
            return
        prefix = (getattr(cfg, "PREFIX", None) if cfg else None) or os.environ.get("ZALO_PREFIX") or ","
        username = (getattr(cfg, "USERNAME", None) if cfg else None) or os.environ.get("ZALO_USERNAME")
        is_main_bot = bool(getattr(cfg, "IS_MAIN_BOT", True)) if cfg else True
        entry = {
            "username": username,
            "author_id": None,
            "imei": imei,
            "prefix": prefix,
            "session_cookies": session_cookies,
            "is_main_bot": is_main_bot,
            "status": True,
            "het_han": None,
            "private_prefix": prefix,
            "group_prefix": prefix,
        }
        items = data["data"]
        existing_idx = next((i for i, it in enumerate(items) if it.get("imei") == imei), None)
        if existing_idx is not None:
            items[existing_idx] = entry
        else:
            items.append(entry)
        save_json(logindb, data)
        logger.info("Đã nạp tài khoản từ config.py/env vào login.json.")
    except Exception as e:
        logger.error(f"Lỗi khi đồng bộ config.py vào login.json: {e}")
