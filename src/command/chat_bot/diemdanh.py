from app.core.index import *
from api.util.Enum import PermissionLevel, MsgStyle
from api.util.msg import Message
import os
import json
import time
import threading
import requests
from datetime import datetime, timedelta, timezone
from src.services.pillow.webProfileCard import render_web_profile_card
from src.command.antimanager.antist import get_user_violation_summary, DAILY_VIOLATION_KEY
from src.services.utils.jsonio import read_settings
from app.module.commandLoader import _reply_rich

CONFIG_PATH = "data/config/web_checkin_config.json"
USERS_PATH = "data/config/web_checkin_users.json"
CARD_CACHE_DIR = "data/assets/cache/image"
WEB_BG_DIR = "data/assets/cache/web_bg"
WEB_BG_META = "data/assets/cache/web_profile_bg.json"
VN_TZ = timezone(timedelta(hours=7))

_LOCK = threading.Lock()
_IN_FLIGHT: set[str] = set()

_DEFAULT_CONFIG = {
    "enabled": True,
    "daily_limit": 1,
    "api_base": "https://sangdev.online",
    "auth_token": "",
    "fixed_amount": None,
    "streak_rewards": [1000, 1500, 2000, 2500, 3000, 4000, 5000],
    "description_template": "Điểm danh Zalo (Ngày {day})",
    "verify_user_on_link": True,
    "timeout_seconds": 15,
}


def _effective_token(cfg: dict) -> str:
    return str((cfg or {}).get("auth_token") or os.environ.get("WEB_CHECKIN_TOKEN", "") or "").strip()


def _load_json_safe(path: str, default: dict) -> dict:
    try:
        if not os.path.exists(path):
            return json.loads(json.dumps(default))
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return json.loads(json.dumps(default))
        return data
    except Exception:
        return json.loads(json.dumps(default))


def _save_json_safe(path: str, data: dict) -> None:
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    tmp = f"{path}.tmp.{os.getpid()}.{threading.get_ident()}"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(tmp, path)
    except Exception:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except Exception:
            pass
        raise


def _sync_turso_async(key: str, data: dict) -> None:
    try:
        from app.ws.turso_store import turso_store
        if turso_store.is_restoring() or not turso_store.is_enabled():
            return
        snap = json.loads(json.dumps(data))
        threading.Thread(
            target=turso_store.set_sync,
            args=(key, snap),
            name=f"turso-dd-{key[-8:]}",
            daemon=True,
        ).start()
    except Exception:
        pass


def _load_config() -> dict:
    with _LOCK:
        cfg = _load_json_safe(CONFIG_PATH, _DEFAULT_CONFIG)
    merged = json.loads(json.dumps(_DEFAULT_CONFIG))
    merged.update(cfg)
    merged["daily_limit"] = 1
    return merged


def _save_config(cfg: dict) -> None:
    with _LOCK:
        _save_json_safe(CONFIG_PATH, cfg)
    _sync_turso_async("cfg:web_checkin_config.json", cfg)


def _load_users() -> dict:
    default = {"links": {}, "zalo_checkins": {}, "web_checkins": {}}
    with _LOCK:
        data = _load_json_safe(USERS_PATH, default)
    for k in ("links", "zalo_checkins", "web_checkins"):
        if not isinstance(data.get(k), dict):
            data[k] = {}
    return data


def _save_users(data: dict) -> None:
    with _LOCK:
        _save_json_safe(USERS_PATH, data)
    _sync_turso_async("cfg:web_checkin_users.json", data)


def _build_headers(cfg: dict) -> dict:
    api_base = str(cfg.get("api_base") or "https://sangdev.online").rstrip("/")
    token = _effective_token(cfg)
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Origin": api_base,
        "Referer": f"{api_base}/",
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/135.0.0.0 Safari/537.36"
        ),
        "x-app-client": "web",
        "x-requested-with": "XMLHttpRequest",
    }
    if token.startswith("sk_"):
        headers["x-api-key"] = token
        headers["Authorization"] = f"Bearer {token}"
    elif token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _extract_error_msg(resp: requests.Response, fallback: str) -> str:
    try:
        body = resp.json()
        if isinstance(body, dict):
            msg = body.get("message") or body.get("error")
            if msg:
                return str(msg)
    except Exception:
        pass
    return f"{fallback} (HTTP {resp.status_code})"


def _inspect_web_user(cfg: dict, web_id: int) -> tuple[bool, dict | None, str | None]:
    api_base = str(cfg.get("api_base") or "https://sangdev.online").rstrip("/")
    token = _effective_token(cfg)
    if not token:
        return (
            False,
            None,
            "Chưa cấu hình token/API Key admin web. Admin dùng ,diemdanh settoken <token> để thiết lập.",
        )
    url = f"{api_base}/api/admin/users/{int(web_id)}/inspect"
    timeout = int(cfg.get("timeout_seconds") or 15)
    try:
        resp = requests.get(url, headers=_build_headers(cfg), timeout=timeout)
    except Exception as e:
        return False, None, f"Không thể kết nối máy chủ web: {e}"

    if resp.status_code == 404:
        return False, None, f"Không tìm thấy tài khoản web có ID #{web_id}."
    if resp.status_code in (401, 403):
        return (
            False,
            None,
            "Token/API Key admin web hết hạn hoặc không có quyền. Admin dùng ,diemdanh settoken <token> để cập nhật.",
        )
    if resp.status_code != 200:
        return False, None, _extract_error_msg(resp, "Kiểm tra tài khoản web thất bại")

    try:
        body = resp.json()
    except Exception:
        return False, None, "Phản hồi từ web không phải JSON hợp lệ."

    if not isinstance(body, dict) or not body.get("success"):
        msg = body.get("message") if isinstance(body, dict) else None
        return False, None, str(msg or f"Không tìm thấy tài khoản web có ID #{web_id}.")

    data = body.get("data") or {}
    user = data.get("user") if isinstance(data, dict) else None
    if not isinstance(user, dict) or not user:
        return False, None, f"Không tìm thấy tài khoản web có ID #{web_id}."
    return True, user, None


def _adjust_web_balance(
    cfg: dict, web_id: int, amount: int, description: str
) -> tuple[bool, float | None, str | None]:
    api_base = str(cfg.get("api_base") or "https://sangdev.online").rstrip("/")
    token = _effective_token(cfg)
    if not token:
        return (
            False,
            None,
            "Chưa cấu hình token/API Key admin web. Admin dùng ,diemdanh settoken <token> để thiết lập.",
        )
    url = f"{api_base}/api/admin/balance/adjust"
    timeout = int(cfg.get("timeout_seconds") or 15)
    payload = {
        "user_id": int(web_id),
        "amount": int(amount),
        "description": description,
    }
    try:
        resp = requests.post(
            url, headers=_build_headers(cfg), json=payload, timeout=timeout
        )
    except Exception as e:
        return False, None, f"Không thể kết nối máy chủ web: {e}"

    if resp.status_code in (401, 403):
        return (
            False,
            None,
            "Token/API Key admin web hết hạn hoặc không có quyền. Admin dùng ,diemdanh settoken <token> để cập nhật.",
        )
    if resp.status_code != 200:
        return False, None, _extract_error_msg(resp, "Cộng tiền thất bại")

    try:
        body = resp.json()
    except Exception:
        return False, None, "Phản hồi từ web không phải JSON hợp lệ."

    if not isinstance(body, dict) or not body.get("success"):
        msg = body.get("message") if isinstance(body, dict) else None
        return False, None, str(msg or "Cộng tiền thất bại.")

    data = body.get("data") or {}
    balance = data.get("balance") if isinstance(data, dict) else None
    try:
        balance = float(balance) if balance is not None else None
    except Exception:
        balance = None
    return True, balance, None


_MODULE_LABELS = {
    "url": "Rải link",
    "badword": "Từ cấm",
    "spam": "Spam",
    "qr": "Mã QR",
    "card": "Danh thiếp",
    "file": "Gửi file",
    "forward": "Chuyển tiếp",
    "photo": "Gửi ảnh",
    "voice": "Gửi voice",
    "nude": "Ảnh nhạy cảm",
    "tag": "Tag all",
    "setup": "Phá nhóm",
    "_global": "Khác",
}


def _format_modules_detail(modules_today: dict | None) -> str:
    if not isinstance(modules_today, dict) or not modules_today:
        return ""
    parts = []
    for k, v in sorted(modules_today.items()):
        lbl = _MODULE_LABELS.get(str(k), str(k))
        parts.append(f"{lbl}: {int(v)}")
    return ", ".join(parts)


def _format_warning_status(v_stat: dict | None) -> str:
    if not isinstance(v_stat, dict):
        return "Chưa liên kết Zalo"
    today_c = int(v_stat.get("today_count") or 0)
    mute_lim = int(v_stat.get("mute_limit") or 5)
    ban_lim = int(v_stat.get("ban_limit") or 7)
    if v_stat.get("is_banned"):
        return f"Đã bị CHẶN & XÓA khỏi nhóm (đủ {ban_lim}/{ban_lim})"
    if v_stat.get("is_muted"):
        return f"Đang MUTE toàn bộ tin nhắn hôm nay (còn {max(0, ban_lim - today_c)} lần bị chặn)"
    if today_c > 0:
        return (
            f"Cảnh báo (còn {max(0, mute_lim - today_c)} lần bị Mute, "
            f"{max(0, ban_lim - today_c)} lần bị Chặn)"
        )
    return f"An toàn ({mute_lim} lần: Mute all • {ban_lim} lần: Chặn & xóa)"


def _build_check_caption(
    user_info: dict | None,
    target_web_id: int | None,
    v_stat: dict | None,
    prefix: str,
) -> str:
    if isinstance(v_stat, dict):
        today_c = int(v_stat.get("today_count") or 0)
        ban_lim = int(v_stat.get("ban_limit") or 7)
        detail = _format_modules_detail(v_stat.get("modules_today"))
        viol_line = f"- Số lần vi phạm: {today_c}/{ban_lim} lần hôm nay"
        if detail:
            viol_line += f" ({detail})"
    else:
        viol_line = "- Số lần vi phạm: Chưa liên kết Zalo"

    warn_line = f"- Cảnh báo: {_format_warning_status(v_stat)}"

    if isinstance(user_info, dict) and target_web_id is not None:
        bal = user_info.get("balance")
        name = user_info.get("full_name") or f"User #{target_web_id}"
        bal_str = _format_vnd(bal) if bal is not None else "Ẩn"
        money_line = f"- Số tiền ở web: {bal_str} (ID #{target_web_id} — {name})"
    else:
        money_line = f"- Số tiền ở web: Chưa liên kết (dùng {prefix}loginweb <ID>)"

    return "\n".join([viol_line, warn_line, money_line])


def _violation_color(v_stat: dict | None) -> str:
    if not isinstance(v_stat, dict):
        return "c_1a73e8"
    if v_stat.get("is_banned"):
        return "c_db342e"
    if v_stat.get("is_muted"):
        return "c_f27806"
    if int(v_stat.get("today_count") or 0) > 0:
        return "c_f7b503"
    return "c_15a85f"


def _build_rich_check_parts(
    user_info: dict | None,
    target_web_id: int | None,
    v_stat: dict | None,
    prefix: str,
    member_name: str | None = None,
) -> list[tuple[str, str | None]]:
    parts: list[tuple[str, str | None]] = []
    if isinstance(user_info, dict) and target_web_id is not None:
        parts.append((f"📌 THÔNG TIN TÀI KHOẢN  •  ID #{target_web_id}\n", "c_1a73e8,b,f_14"))
        name = user_info.get("full_name") or f"User #{target_web_id}"
        parts.append(("👤 Tài khoản: ", "b,f_13"))
        parts.append((f"{name}\n", "c_9370f5,b,f_13"))
        bal = user_info.get("balance")
        bal_str = _format_vnd(bal) if bal is not None else "Ẩn"
        parts.append(("💰 Số tiền ở web: ", "b,f_13"))
        parts.append((f"{bal_str}\n", "c_15a85f,b,f_13"))
    else:
        parts.append((f"📌 THÔNG TIN THÀNH VIÊN ({member_name or 'N/A'})\n", "c_1a73e8,b,f_14"))
        parts.append(("💰 Số tiền ở web: ", "b,f_13"))
        parts.append((f"Chưa liên kết (dùng {prefix}loginweb <ID>)\n", "c_f7b503,f_13"))

    v_col = _violation_color(v_stat)
    parts.append(("⚠️ Số lần vi phạm: ", "b,f_13"))
    if isinstance(v_stat, dict):
        today_c = int(v_stat.get("today_count") or 0)
        ban_lim = int(v_stat.get("ban_limit") or 7)
        detail = _format_modules_detail(v_stat.get("modules_today"))
        parts.append((f"{today_c}/{ban_lim} lần hôm nay", f"{v_col},b,f_13"))
        if detail:
            parts.append((f" ({detail})", "f_13"))
        parts.append(("\n", None))
    else:
        parts.append(("Chưa liên kết Zalo\n", "c_1a73e8,f_13"))

    parts.append(("🛡️ Cảnh báo: ", "b,f_13"))
    parts.append((_format_warning_status(v_stat), f"{v_col},b,f_13"))
    return parts


def _load_web_bg_meta() -> dict:
    try:
        if os.path.exists(WEB_BG_META):
            with open(WEB_BG_META, "r", encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict):
                return d
    except Exception:
        pass
    return {}


def _save_web_bg_meta(meta: dict) -> None:
    os.makedirs(os.path.dirname(WEB_BG_META) or ".", exist_ok=True)
    with open(WEB_BG_META, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)


def _get_web_bg_path(uid) -> str | None:
    entry = _load_web_bg_meta().get(str(uid))
    if isinstance(entry, dict):
        path = entry.get("path")
        if path and os.path.exists(path):
            return path
    return None


def _extract_reply_image_url(data) -> str | None:
    quote = getattr(data, "quote", None)
    if not quote:
        return None
    raw_attach = getattr(quote, "attach", None)
    if not raw_attach:
        return None
    try:
        import urllib.parse
        attach = json.loads(raw_attach) if isinstance(raw_attach, str) else raw_attach
        url = (
            attach.get("hdUrl")
            or attach.get("href")
            or attach.get("normalUrl")
            or attach.get("thumbUrl")
        )
        if not url:
            return None
        url = urllib.parse.unquote(str(url).replace("\\/", "/"))
        return url.replace("/jxl", "/jpg").replace(".jxl", ".jpg")
    except Exception:
        return None


def _download_web_bg(url: str, uid) -> str | None:
    try:
        os.makedirs(WEB_BG_DIR, exist_ok=True)
        ext = ".jpg"
        low = url.lower().split("?")[0]
        for cand in (".png", ".jpeg", ".jpg", ".webp"):
            if low.endswith(cand):
                ext = cand
                break
        dst = os.path.join(WEB_BG_DIR, f"bg_{uid}{ext}")
        resp = requests.get(url, timeout=20, stream=True)
        resp.raise_for_status()
        with open(dst, "wb") as f:
            for chunk in resp.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
        return dst
    except Exception:
        return None


def _safe_user_name(self, zalo_uid: str) -> str:
    try:
        name = self.userName(str(zalo_uid))
        if name:
            return str(name)
    except Exception:
        pass
    return str(zalo_uid)


def _fetch_web_profile(cfg: dict, web_id: int, timeout_override: int | None = None) -> tuple[bool, dict | None, str | None]:
    api_base = str(cfg.get("api_base") or "https://sangdev.online").rstrip("/")
    url = f"{api_base}/api/users/{int(web_id)}"
    timeout = int(timeout_override if timeout_override is not None else (cfg.get("timeout_seconds") or 15))
    try:
        resp = requests.get(url, headers=_build_headers(cfg), timeout=timeout)
    except Exception as e:
        return False, None, f"Không thể kết nối máy chủ web: {e}"

    if resp.status_code == 404:
        return False, None, f"Không tìm thấy tài khoản web có ID #{web_id}."
    if resp.status_code != 200:
        return False, None, _extract_error_msg(resp, "Không thể lấy thông tin tài khoản web")

    try:
        body = resp.json()
    except Exception:
        return False, None, "Phản hồi từ web không phải JSON hợp lệ."

    if not isinstance(body, dict) or not body.get("success"):
        msg = body.get("message") if isinstance(body, dict) else None
        return False, None, str(msg or f"Không tìm thấy tài khoản web có ID #{web_id}.")

    user = body.get("data")
    if not isinstance(user, dict) or not user:
        return False, None, f"Không tìm thấy tài khoản web có ID #{web_id}."
    return True, user, None


def _reply(self, text: str, data, threadId, type, style: MsgStyle = MsgStyle.INFO):
    return self.replyMessageStyle(
        text, data, threadId, type, color=style.value, title=style.title
    )


def _parse_args(message) -> list[str]:
    text = message.text if hasattr(message, "text") else str(message or "")
    return text.strip().split()


def _format_vnd(amount) -> str:
    try:
        return f"{int(round(float(amount))):,}đ".replace(",", ".")
    except Exception:
        return f"{amount}đ"


def _compute_reward(cfg: dict, streak: int) -> tuple[int, int]:
    fixed = cfg.get("fixed_amount")
    if isinstance(fixed, (int, float)) and fixed > 0:
        return int(fixed), int(streak)
    rewards = cfg.get("streak_rewards") or [1000, 1500, 2000, 2500, 3000, 4000, 5000]
    if not isinstance(rewards, list) or not rewards:
        rewards = [1000, 1500, 2000, 2500, 3000, 4000, 5000]
    idx = (max(1, int(streak)) - 1) % len(rewards)
    return int(rewards[idx]), idx + 1


def loginwebCommand(self, message, data, userId, threadId, type):
    uid = str(userId)
    prefix = getattr(self, "prefix", ",") or ","
    args = _parse_args(message)
    users_data = _load_users()
    links = users_data["links"]

    if len(args) < 2:
        current = links.get(uid)
        if current:
            return _reply(
                self,
                (
                    f"Bạn đang liên kết với tài khoản web:\n"
                    f"• ID Web: #{current.get('web_id')}\n"
                    f"• Tên: {current.get('web_name') or 'N/A'}\n"
                    f"• Liên kết lúc: {current.get('linked_at') or 'N/A'}\n"
                    f"Dùng {prefix}unlockweb nếu muốn huỷ liên kết/đổi ID."
                ),
                data, threadId, type, MsgStyle.INFO,
            )
        return _reply(
            self,
            f"Dùng: {prefix}loginweb <ID trên web> (VD: {prefix}loginweb 1)",
            data, threadId, type, MsgStyle.WARNING,
        )

    raw_id = args[1].strip()
    if not raw_id.isdigit() or int(raw_id) <= 0:
        return _reply(
            self,
            f"ID web không hợp lệ. Vui lòng nhập số nguyên dương (VD: {prefix}loginweb 1).",
            data, threadId, type, MsgStyle.ERROR,
        )
    web_id = int(raw_id)

    current = links.get(uid)
    if current:
        return _reply(
            self,
            (
                f"Bạn đã liên kết với ID web #{current.get('web_id')} ({current.get('web_name') or 'N/A'}).\n"
                f"Hãy dùng {prefix}unlockweb trước nếu muốn đổi sang ID khác."
            ),
            data, threadId, type, MsgStyle.WARNING,
        )

    for z_uid, info in links.items():
        if z_uid != uid and int(info.get("web_id") or 0) == web_id:
            return _reply(
                self,
                f"ID web #{web_id} đang được liên kết bởi tài khoản Zalo khác. Không thể liên kết trùng.",
                data, threadId, type, MsgStyle.ERROR,
            )

    cfg = _load_config()
    web_name = f"User #{web_id}"
    if cfg.get("verify_user_on_link", True):
        ok, user_info, err = _inspect_web_user(cfg, web_id)
        if not ok:
            return _reply(self, err or "Không thể xác minh tài khoản web.", data, threadId, type, MsgStyle.ERROR)
        if str(user_info.get("status") or "").lower() == "banned":
            return _reply(
                self,
                f"Tài khoản web #{web_id} đang bị khóa, không thể liên kết.",
                data, threadId, type, MsgStyle.ERROR,
            )
        web_name = (
            user_info.get("full_name")
            or user_info.get("email")
            or f"User #{web_id}"
        )

    now_vn_str = datetime.now(VN_TZ).strftime("%H:%M:%S %d/%m/%Y")
    users_data["links"][uid] = {
        "web_id": web_id,
        "web_name": web_name,
        "linked_at": now_vn_str,
    }
    _save_users(users_data)

    return _reply(
        self,
        (
            f"Liên kết tài khoản web thành công!\n"
            f"• ID Web: #{web_id}\n"
            f"• Tài khoản: {web_name}\n"
            f"• Thời gian: {now_vn_str}\n"
            f"Dùng {prefix}diemdanh để điểm danh nhận thưởng.\n"
            f"Muốn đổi ID khác? Dùng {prefix}unlockweb."
        ),
        data, threadId, type, MsgStyle.SUCCESS,
    )


def unlockwebCommand(self, message, data, userId, threadId, type):
    uid = str(userId)
    prefix = getattr(self, "prefix", ",") or ","
    users_data = _load_users()
    links = users_data["links"]

    if uid not in links:
        return _reply(
            self,
            f"Bạn chưa liên kết tài khoản web nào.\nDùng {prefix}loginweb <ID> để liên kết.",
            data, threadId, type, MsgStyle.WARNING,
        )

    removed = links.pop(uid)
    _save_users(users_data)
    old_id = removed.get("web_id")
    return _reply(
        self,
        (
            f"Đã huỷ liên kết với tài khoản web ID #{old_id}.\n"
            f"Dùng {prefix}loginweb <ID mới> để liên kết tài khoản khác."
        ),
        data, threadId, type, MsgStyle.SUCCESS,
    )


def diemdanhCommand(self, message, data, userId, threadId, type):
    uid = str(userId)
    prefix = getattr(self, "prefix", ",") or ","
    args = _parse_args(message)
    sub = args[1].lower() if len(args) > 1 else ""

    if sub in ("info", "status"):
        cfg = _load_config()
        users_data = _load_users()
        link = users_data["links"].get(uid)
        now_vn = datetime.now(VN_TZ)
        today = now_vn.strftime("%Y-%m-%d")
        yesterday = (now_vn - timedelta(days=1)).strftime("%Y-%m-%d")

        if not link:
            return _reply(
                self,
                (
                    f"Bạn chưa liên kết tài khoản web.\n"
                    f"Dùng: {prefix}loginweb <ID trên web> (VD: {prefix}loginweb 1)"
                ),
                data, threadId, type, MsgStyle.WARNING,
            )
        web_id = int(link["web_id"])
        web_key = str(web_id)
        z_stat = users_data["zalo_checkins"].get(uid, {})
        w_stat = users_data["web_checkins"].get(web_key, {})
        checked_today = z_stat.get("last_date") == today or w_stat.get("last_date") == today
        cur_streak = int(w_stat.get("streak", 0)) if w_stat.get("last_date") in (today, yesterday) else 0
        next_streak = cur_streak + 1 if not checked_today else cur_streak
        next_amount, _ = _compute_reward(cfg, next_streak if next_streak > 0 else 1)
        return _reply(
            self,
            (
                f"Thông tin điểm danh web:\n"
                f"• ID Web: #{web_id} ({link.get('web_name') or 'N/A'})\n"
                f"• Hôm nay: {'Đã điểm danh ✅' if checked_today else 'Chưa điểm danh ⏳'}\n"
                f"• Chuỗi hiện tại: {cur_streak} ngày\n"
                f"• Tổng số ngày: {int(w_stat.get('total_days', 0))} ngày\n"
                f"• Tổng đã nhận: {_format_vnd(w_stat.get('total_earned', 0))}\n"
                f"• Mức thưởng {'tiếp theo' if checked_today else 'hôm nay'}: {_format_vnd(next_amount)}"
            ),
            data, threadId, type, MsgStyle.INFO,
        )

    if sub == "settoken":
        if self.permissionLevel(userId, threadId) < PermissionLevel.DEVELOPER.value:
            return _reply(
                self,
                "Chỉ Developer trở lên mới được cập nhật token web.",
                data, threadId, type, MsgStyle.ERROR,
            )
        if len(args) < 3 or not args[2].strip():
            return _reply(
                self,
                f"Dùng: {prefix}diemdanh settoken <JWT hoặc API Key sk_...>",
                data, threadId, type, MsgStyle.WARNING,
            )
        cfg = _load_config()
        cfg["auth_token"] = args[2].strip()
        _save_config(cfg)
        return _reply(
            self,
            "Đã cập nhật token/API Key web thành công.",
            data, threadId, type, MsgStyle.SUCCESS,
        )

    if sub == "setamount":
        if self.permissionLevel(userId, threadId) < PermissionLevel.DEVELOPER.value:
            return _reply(
                self,
                "Chỉ Developer trở lên mới được chỉnh mức thưởng điểm danh.",
                data, threadId, type, MsgStyle.ERROR,
            )
        if len(args) < 3:
            return _reply(
                self,
                f"Dùng: {prefix}diemdanh setamount <số tiền | streak>",
                data, threadId, type, MsgStyle.WARNING,
            )
        raw_val = args[2].strip().lower()
        cfg = _load_config()
        if raw_val in ("default", "streak", "auto"):
            cfg["fixed_amount"] = None
            _save_config(cfg)
            rewards = cfg.get("streak_rewards") or [1000, 1500, 2000, 2500, 3000, 4000, 5000]
            return _reply(
                self,
                f"Đã chuyển về chế độ thưởng chuỗi 7 ngày: {', '.join(_format_vnd(x) for x in rewards)}",
                data, threadId, type, MsgStyle.SUCCESS,
            )
        if not raw_val.isdigit() or int(raw_val) <= 0:
            return _reply(
                self,
                "Số tiền phải là số nguyên dương (hoặc dùng 'streak').",
                data, threadId, type, MsgStyle.ERROR,
            )
        cfg["fixed_amount"] = int(raw_val)
        _save_config(cfg)
        return _reply(
            self,
            f"Đã đặt mức thưởng cố định mỗi lần điểm danh là {_format_vnd(int(raw_val))}.",
            data, threadId, type, MsgStyle.SUCCESS,
        )

    cfg_chk = _load_config()
    if not cfg_chk.get("enabled", True):
        return _reply(
            self,
            "Tính năng điểm danh web hiện đang tạm tắt.",
            data, threadId, type, MsgStyle.WARNING,
        )

    users_data = _load_users()
    link = users_data["links"].get(uid)
    if not link:
        return _reply(
            self,
            (
                f"Bạn chưa liên kết tài khoản web!\n"
                f"Hãy dùng: {prefix}loginweb <ID trên web> (VD: {prefix}loginweb 1) rồi điểm danh lại nhé."
            ),
            data, threadId, type, MsgStyle.WARNING,
        )

    web_id = int(link["web_id"])
    web_key = str(web_id)
    z_lock_key = f"z:{uid}"
    w_lock_key = f"w:{web_key}"

    with _LOCK:
        if z_lock_key in _IN_FLIGHT or w_lock_key in _IN_FLIGHT:
            return _reply(
                self,
                "Yêu cầu điểm danh trước đó đang được xử lý, vui lòng chờ chút nhé.",
                data, threadId, type, MsgStyle.WARNING,
            )
        _IN_FLIGHT.add(z_lock_key)
        _IN_FLIGHT.add(w_lock_key)

    try:
        users_data = _load_users()
        now_vn = datetime.now(VN_TZ)
        today = now_vn.strftime("%Y-%m-%d")
        yesterday = (now_vn - timedelta(days=1)).strftime("%Y-%m-%d")

        if users_data["zalo_checkins"].get(uid, {}).get("last_date") == today:
            return _reply(
                self,
                "Hôm nay bạn đã điểm danh rồi! Quay lại sau 00:00 ngày mai nhé.",
                data, threadId, type, MsgStyle.WARNING,
            )

        if users_data["web_checkins"].get(web_key, {}).get("last_date") == today:
            return _reply(
                self,
                f"Tài khoản web ID #{web_id} hôm nay đã được điểm danh rồi! Quay lại sau 00:00 ngày mai nhé.",
                data, threadId, type, MsgStyle.WARNING,
            )

        cfg = _load_config()
        prev_web = users_data["web_checkins"].get(web_key, {})
        new_streak = (int(prev_web.get("streak", 0)) + 1) if prev_web.get("last_date") == yesterday else 1
        amount, day_label = _compute_reward(cfg, new_streak)
        template = str(cfg.get("description_template") or "Điểm danh Zalo (Ngày {day})")
        description = template.format(
            day=day_label, streak=new_streak, zalo_uid=uid, web_id=web_id
        )

        ok, new_balance, err = _adjust_web_balance(cfg, web_id, amount, description)
        if not ok:
            return _reply(self, err or "Cộng tiền thất bại.", data, threadId, type, MsgStyle.ERROR)

        prev_zalo = users_data["zalo_checkins"].get(uid, {})
        users_data["zalo_checkins"][uid] = {
            "last_date": today,
            "total_days": int(prev_zalo.get("total_days", 0)) + 1,
            "total_earned": int(prev_zalo.get("total_earned", 0)) + amount,
            "last_web_id": web_id,
        }
        users_data["web_checkins"][web_key] = {
            "last_date": today,
            "streak": new_streak,
            "total_days": int(prev_web.get("total_days", 0)) + 1,
            "total_earned": int(prev_web.get("total_earned", 0)) + amount,
            "last_zalo_uid": uid,
        }
        _save_users(users_data)

        lines = [
            "Điểm danh thành công! 🎉",
            f"• ID Web: #{web_id} ({link.get('web_name') or 'N/A'})",
            f"• Cộng thưởng: +{_format_vnd(amount)}",
            f"• Chuỗi điểm danh: Ngày {new_streak}",
        ]
        if new_balance is not None:
            lines.append(f"• Số dư web mới: {_format_vnd(new_balance)}")
        return _reply(self, "\n".join(lines), data, threadId, type, MsgStyle.SUCCESS)
    finally:
        with _LOCK:
            _IN_FLIGHT.discard(z_lock_key)
            _IN_FLIGHT.discard(w_lock_key)


def checkWebCommand(self, message, data, userId, threadId, type):
    uid = str(userId)
    bot_uid = str(getattr(self, "uid", "") or "")
    prefix = getattr(self, "prefix", ",") or ","
    args = _parse_args(message)
    users_data = _load_users()
    links = users_data["links"]

    # Optional subcommands: ,chếch bg (reply ảnh) | ,chếch bg off | ,chếch all | ,chếch text [id]
    text_mode = False
    target_args = args[1:]
    if target_args and target_args[0].lower() == "bg":
        if self.permissionLevel(userId, threadId) < PermissionLevel.BOT_ADMIN.value:
            return _reply(
                self,
                "Chỉ Bot Admin trở lên mới được đổi nền card ,chếch.",
                data, threadId, type, MsgStyle.ERROR,
            )
        bg_arg = target_args[1].lower() if len(target_args) > 1 else ""
        meta = _load_web_bg_meta()
        if bg_arg in ("off", "reset", "clear", "xoa", "xóa"):
            old = meta.pop(str(self.uid), None)
            _save_web_bg_meta(meta)
            if isinstance(old, dict) and old.get("path"):
                try:
                    os.remove(old["path"])
                except Exception:
                    pass
            return _reply(
                self,
                "Đã gỡ nền tuỳ chỉnh, card ,chếch quay về nền mặc định.",
                data, threadId, type, MsgStyle.SUCCESS,
            )
        img_url = _extract_reply_image_url(data)
        if not img_url:
            return _reply(
                self,
                f"Vui lòng reply vào 1 ảnh rồi gõ {prefix}chếch bg để đặt nền.",
                data, threadId, type, MsgStyle.WARNING,
            )
        saved_path = _download_web_bg(img_url, self.uid)
        if not saved_path:
            return _reply(
                self,
                "Tải ảnh nền thất bại, vui lòng thử lại với ảnh khác.",
                data, threadId, type, MsgStyle.ERROR,
            )
        meta[str(self.uid)] = {"path": saved_path, "time": time.time()}
        _save_web_bg_meta(meta)
        return _reply(
            self,
            "Đã cập nhật nền card ,chếch mới thành công!",
            data, threadId, type, MsgStyle.SUCCESS,
        )

    if target_args and target_args[0].lower() == "all":
        cfg = _load_config()
        settings = read_settings(self.uid) or {}
        daily_group = (settings.get(DAILY_VIOLATION_KEY) or {}).get(str(threadId)) or {}
        candidate_uids = set()
        if isinstance(daily_group, dict):
            for z_uid in daily_group.keys():
                candidate_uids.add(str(z_uid))
        for z_uid in links.keys():
            candidate_uids.add(str(z_uid))

        if not candidate_uids:
            return _reply(
                self,
                "Chưa có ai vi phạm hôm nay hoặc liên kết web.",
                data, threadId, type, MsgStyle.INFO,
            )

        rows = []
        for z_uid in candidate_uids:
            try:
                vs = get_user_violation_summary(self.uid, threadId, z_uid)
            except Exception:
                vs = {"today_count": 0, "ban_limit": 7, "status_label": "An toàn"}
            has_link = z_uid in links
            if int(vs.get("today_count") or 0) > 0 or has_link:
                rows.append((int(vs.get("today_count") or 0), z_uid, vs))

        if not rows:
            return _reply(
                self,
                "Chưa có ai vi phạm hôm nay hoặc liên kết web.",
                data, threadId, type, MsgStyle.INFO,
            )

        rows.sort(key=lambda r: (-r[0], r[1]))
        rows = rows[:15]
        rich_parts: list[tuple[str, str | None]] = [
            ("📋 BẢNG CHECK NHÓM (VI PHẠM & TIỀN WEB)\n", "c_1a73e8,b,f_14"),
        ]
        for idx_row, (_, z_uid, vs) in enumerate(rows, 1):
            z_name = _safe_user_name(self, z_uid)
            v_col = _violation_color(vs)
            rich_parts.append((f"{idx_row}. ", "b,f_13"))
            rich_parts.append((f"{z_name}", "b,f_13"))
            rich_parts.append(("  •  Vi phạm: ", "f_13"))
            rich_parts.append((f"{vs.get('today_count', 0)}/{vs.get('ban_limit', 7)}", f"{v_col},b,f_13"))
            rich_parts.append((" (", "f_13"))
            rich_parts.append((f"{vs.get('status_label', 'An toàn')}", f"{v_col},b,f_13"))
            rich_parts.append((")  •  ", "f_13"))
            if z_uid in links:
                wid = int(links[z_uid]["web_id"])
                ok_u, u_info, _ = _fetch_web_profile(cfg, wid, timeout_override=6)
                if ok_u and isinstance(u_info, dict) and u_info.get("balance") is not None:
                    rich_parts.append((f"{_format_vnd(u_info['balance'])}", "c_15a85f,b,f_13"))
                    rich_parts.append((f" (#{wid})\n", "f_13"))
                else:
                    rich_parts.append((f"ID #{wid}\n", "c_9370f5,f_13"))
            else:
                rich_parts.append(("Chưa liên kết\n", "c_f7b503,f_13"))
        return _reply_rich(self, data, threadId, type, rich_parts, quote=True)

    if target_args and target_args[0].lower() == "text":
        text_mode = True
        target_args = target_args[1:]

    target_web_id = None
    target_zalo_uid = None
    if target_args and target_args[0].strip().isdigit() and int(target_args[0].strip()) > 0:
        target_web_id = int(target_args[0].strip())
        for z_uid, info in links.items():
            if int((info or {}).get("web_id") or 0) == target_web_id:
                target_zalo_uid = str(z_uid)
                break
    else:
        mentions = getattr(data, "mentions", None) or []
        mentioned_uid = None
        if isinstance(mentions, list):
            for m in mentions:
                m_uid = str((m.get("uid") if isinstance(m, dict) else "") or "").strip()
                if m_uid and m_uid != bot_uid:
                    mentioned_uid = m_uid
                    break
        if mentioned_uid:
            target_zalo_uid = str(mentioned_uid)
            m_link = links.get(mentioned_uid)
            if not m_link:
                try:
                    v_only = get_user_violation_summary(self.uid, threadId, target_zalo_uid)
                except Exception:
                    v_only = {"today_count": 0, "mute_limit": 5, "ban_limit": 7, "is_muted": False, "is_banned": False, "modules_today": {}, "status_label": "An toàn"}
                parts_only = _build_rich_check_parts(None, None, v_only, prefix, member_name=_safe_user_name(self, target_zalo_uid))
                return _reply_rich(self, data, threadId, type, parts_only, quote=True)
            target_web_id = int(m_link["web_id"])
        elif target_args:
            return _reply(
                self,
                f"ID web không hợp lệ. Dùng: {prefix}chếch | {prefix}chếch <ID> | {prefix}chếch @tag | {prefix}chếch all",
                data, threadId, type, MsgStyle.ERROR,
            )
        else:
            target_zalo_uid = uid
            self_link = links.get(uid)
            if not self_link:
                try:
                    v_only = get_user_violation_summary(self.uid, threadId, target_zalo_uid)
                except Exception:
                    v_only = {"today_count": 0, "mute_limit": 5, "ban_limit": 7, "is_muted": False, "is_banned": False, "modules_today": {}, "status_label": "An toàn"}
                parts_only = _build_rich_check_parts(None, None, v_only, prefix, member_name=_safe_user_name(self, target_zalo_uid))
                return _reply_rich(self, data, threadId, type, parts_only, quote=True)
            target_web_id = int(self_link["web_id"])

    cfg = _load_config()
    ok, u, err = _fetch_web_profile(cfg, target_web_id)
    if not ok:
        return _reply(self, err or "Không thể lấy thông tin tài khoản web.", data, threadId, type, MsgStyle.ERROR)

    w_stat = users_data["web_checkins"].get(str(target_web_id))
    v_stat = None
    if target_zalo_uid:
        try:
            v_stat = get_user_violation_summary(self.uid, threadId, target_zalo_uid)
        except Exception:
            v_stat = None

    caption = _build_check_caption(u, target_web_id, v_stat, prefix)

    if not text_mode:
        out_path = os.path.join(
            CARD_CACHE_DIR, f"web_profile_{target_web_id}_{int(time.time() * 1000)}.png"
        )
        try:
            api_base = str(cfg.get("api_base") or "https://sangdev.online").rstrip("/")
            w, h = render_web_profile_card(
                out_path,
                u,
                api_base=api_base,
                headers=_build_headers(cfg),
                checkin_stat=w_stat if isinstance(w_stat, dict) else None,
                violation_stat=v_stat,
                custom_bg_path=_get_web_bg_path(self.uid),
                prefix=prefix,
            )
            self.sendLocalImage(out_path, threadId, type, width=w, height=h, message=None)
            return _reply_rich(
                self, data, threadId, type,
                _build_rich_check_parts(u, target_web_id, v_stat, prefix),
                quote=True,
            )
        except Exception as e:
            try:
                logger.error(f"[chếch] Lỗi render/gửi ảnh card, fallback về text: {e}")
            except Exception:
                pass
        finally:
            try:
                if os.path.exists(out_path):
                    os.remove(out_path)
            except Exception:
                pass

    role_map = {
        "admin": "Admin",
        "super_admin": "Super Admin",
        "seller": "Seller",
        "user": "Thành viên",
    }
    raw_role = str(u.get("role") or "user").lower()
    role_label = role_map.get(raw_role, str(u.get("role") or "N/A"))

    status_map = {
        "active": "Hoạt động",
        "banned": "Bị khóa",
    }
    raw_status = str(u.get("status") or "").lower()
    status_label = status_map.get(raw_status, str(u.get("status") or "N/A"))
    verified_label = "Đã xác minh ✅" if u.get("is_verified") else "Chưa xác minh"

    lines = [
        "Thông tin tài khoản sangdev.online",
        f"• ID Web: #{u.get('id', target_web_id)}",
        f"• Tên: {u.get('full_name') or f'User #{target_web_id}'}",
        f"• Vai trò: {role_label}",
        f"• Trạng thái: {status_label} ({verified_label})",
    ]
    stats = u.get("stats") or {}
    if isinstance(stats, dict):
        lines.append(f"• Bài đăng: {stats.get('posts', 0)} | Sản phẩm: {stats.get('products', 0)}")
    bio = u.get("bio")
    if bio:
        clean_bio = " ".join(str(bio).split())
        if len(clean_bio) > 150:
            clean_bio = clean_bio[:147] + "..."
        if clean_bio:
            lines.append(f"• Tiểu sử: {clean_bio}")
    if u.get("last_login"):
        lines.append(f"• Đăng nhập cuối: {u['last_login']}")
    if isinstance(w_stat, dict):
        lines.append(f"• Điểm danh Zalo: {int(w_stat.get('total_days', 0))} ngày (chuỗi {int(w_stat.get('streak', 0))})")
    lines.append(caption)

    return _reply(self, "\n".join(lines), data, threadId, type, MsgStyle.SUCCESS)


dependencies = [
    {
        "name": "loginweb",
        "alias": ["linkweb", "webid"],
        "permission": 0,
        "cooldown": 3,
        "description": "Liên kết ID tài khoản web sangdev.online (VD: ,loginweb 1)",
        "main": loginwebCommand,
    },
    {
        "name": "unlockweb",
        "alias": ["unlinkweb", "logoutweb"],
        "permission": 0,
        "cooldown": 3,
        "description": "Hủy liên kết ID web để đổi tài khoản khác",
        "main": unlockwebCommand,
    },
    {
        "name": "diemdanh",
        "alias": ["diendanh", "dd"],
        "permission": 0,
        "cooldown": 5,
        "description": "Điểm danh nhận tiền về web sangdev.online (cần ,loginweb trước)",
        "main": diemdanhCommand,
    },
    {
        "name": "chếch",
        "alias": ["chech", "checkweb", "infoweb"],
        "permission": 0,
        "cooldown": 3,
        "description": "Check all: vi phạm nhóm, cảnh báo & tiền web (chếch bg [reply ảnh] để đổi nền | chếch all)",
        "main": checkWebCommand,
    },
]
