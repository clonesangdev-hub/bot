from app.core.index import *
from src.services.pillow.eventCard import draw_event_card
from app.module.utils import _get_user_avatar
from PIL import Image
import os, json, urllib.parse, requests

EVENT_BG_DIR = "data/assets/cache/event_bg"

def _extract_event_img_url(data) -> str:
    def _from_obj(obj):
        if obj is None:
            return ""
        if isinstance(obj, str):
            s = obj.strip()
            if not s or s[0] not in ("{", "["):
                return ""
            try:
                obj = json.loads(s)
            except Exception:
                return ""
        if isinstance(obj, list):
            for it in obj:
                u = _from_obj(it)
                if u:
                    return u
            return ""
        if isinstance(obj, dict):
            for k in ("hdUrl", "href", "oriUrl", "normalUrl", "rawUrl", "thumbUrl", "thumb"):
                v = obj.get(k)
                if isinstance(v, str) and v.strip().startswith(("http://", "https://")):
                    return v.strip()
        return ""
    msg_type = (getattr(data, "msgType", "") or "").lower()
    url = ""
    if msg_type != "chat.recommended":
        url = _from_obj(getattr(data, "content", None))
    if not url:
        url = _from_obj(getattr(data, "attach", None))
    if not url:
        q = getattr(data, "quote", None)
        if q:
            url = _from_obj(getattr(q, "attach", None)) or _from_obj(getattr(q, "content", None))
    if not url:
        return ""
    url = urllib.parse.unquote(str(url).replace("\\/", "/"))
    return url.replace("/jxl", "/jpg").replace(".jxl", ".jpg")
EVENT_KEYS = {
    "welcome": "welcomeOn",
    "goodbye": "leaveOn",
    "bye":     "leaveOn",
    "leave":   "leaveOn",
    "kick":    "kickOn",
    "block":   "blockOn",
    "admin":   "adminOn",
    "setting": "settingOn",
    "update":  "updateOn",
    "link":    "newLinkOn",
}
EVENT_DISPLAY = {
    "welcomeOn": "Welcome",
    "leaveOn":   "Goodbye",
    "kickOn":    "Kick",
    "blockOn":   "Block",
    "adminOn":   "Admin",
    "settingOn": "Setting",
    "updateOn":  "Update",
    "newLinkOn": "Link",
}
TEST_MODES = ("welcome", "leave", "kick", "kick_block", "add_admin", "remove_admin",
              "update_setting", "join_request", "new_link")
def _get_thread_cfg(uid: str, threadId: str) -> dict:
    s = read_settings(uid)
    return s.get("eventConfig", {}).get(str(threadId), {})
def _save_thread_cfg(uid: str, threadId: str, cfg: dict):
    s = read_settings(uid)
    s.setdefault("eventConfig", {})[str(threadId)] = cfg
    write_settings(uid, s)
def _save_all_threads(uid: str, key: str, value: bool):
    s  = read_settings(uid)
    ec = s.setdefault("eventConfig", {})
    for tid in list(ec.keys()):
        ec[tid][key] = value
    write_settings(uid, s)
def _save_all_keys_all_threads(uid: str, value: bool):
    s  = read_settings(uid)
    ec = s.setdefault("eventConfig", {})
    for tid in list(ec.keys()):
        for k in EVENT_KEYS.values():
            ec[tid][k] = value
    write_settings(uid, s)
def _ok(this, text, threadId, type, userId, data=None):
    if data is not None and hasattr(this, "replyMessageStyle"):
        return this.replyMessageStyle(text, data, threadId, type, color="gr", title="SUCCESS", userId=userId)
    this.sendMessageStyle(text, threadId, type, color="gr", title="SUCCESS", userId=userId)
def _err(this, text, threadId, type, userId, data=None):
    if data is not None and hasattr(this, "replyMessageStyle"):
        return this.replyMessageStyle(text, data, threadId, type, color="r", title="ERROR", userId=userId)
    this.sendMessageStyle(text, threadId, type, color="r", title="ERROR", userId=userId)
def _info(this, text, threadId, type, userId, data=None):
    if data is not None and hasattr(this, "replyMessageStyle"):
        return this.replyMessageStyle(text, data, threadId, type, color="or", title="EVENT CONFIG", userId=userId)
    this.sendMessageStyle(text, threadId, type, color="or", title="EVENT CONFIG", userId=userId)
def _send_test_card(this, target_uid: str, mode: str, threadId: str, type, data):
    name   = this.userName(target_uid) or target_uid
    avatar = _get_user_avatar(this, target_uid)
    count      = 0
    group_name = ""
    try:
        info  = this.fetchGroupInfo(str(threadId))
        gdata = getattr(info, "gridInfoMap", {}) or {}
        g     = gdata.get(str(threadId)) or {}
        count = int(g.get("totalMember") or g.get("memberCount") or 0)
        group_name = str(g.get("name") or g.get("groupName") or "")
    except Exception:
        pass
    cfg = _get_thread_cfg(this.uid, threadId)
    bg_path = cfg.get("bgPath") if isinstance(cfg, dict) else None
    path = f"data/assets/cache/image/event_test_{threadId}.jpg"
    try:
        draw_event_card(
            {
                "name":         name,
                "avatar_url":   avatar,
                "member_count": count,
                "group_name":   group_name,
                "bg_path":      bg_path if bg_path and os.path.isfile(bg_path) else "",
            },
            path,
            mode=mode,
        )
        upload   = this._uploadImage(path, threadId, type)
        image_hd = upload.get("hdUrl") or upload.get("normalUrl")
        if not image_hd:
            return _err(this, "Upload ảnh thất bại.", threadId, type, None)
        with Image.open(path) as img:
            w, h = img.size
        this.sendRemoteImage(
            image_url=image_hd,
            threadId=threadId,
            type=type,
            width=w,
            height=h,
            message=None,
            ttl=86000000,
        )
    except Exception as e:
        print(f"[event._send_test_card] {e}")
        _err(this, f"Lỗi khi vẽ card: {e}", threadId, type, None)
    finally:
        try:
            os.remove(path)
        except Exception:
            pass
def eventCommand(this, message, data, userId, threadId, type):
    p     = this.prefix
    c     = this.rawCommand
    text  = (getattr(message, "text", None) or "").strip()
    parts = text.split()
    if len(parts) < 2:
        menu = (
            f"Dùng các tham số dưới đây để sử dụng event trong nhóm này:\n"
            f"📍{p}{c} set welcome - Welcome thành viên mới\n"
            f"📍{p}{c} set goodbye - Tạm biệt thành viên rời nhóm\n"
            f"📍{p}{c} set kick/block/admin/setting/update/link - Bật event tương ứng\n"
            f"📍{p}{c} set <loại> all - Áp dụng ở TẤT CẢ nhóm\n"
            f"📍{p}{c} set all - Bật tất cả loại event nhóm này\n"
            f"📍{p}{c} unset <loại> [all] - Tắt (cú pháp tương tự set)\n"
            f"📍{p}{c} bg - Đặt ảnh nền card Welcome/Event (gửi hoặc reply ảnh)\n"
            f"📍{p}{c} bg off - Gỡ ảnh nền, về nền mặc định\n"
            f"📍{p}{c} test @mention welcome/goodbye/... - Xem thử card"
        )
        return _info(this, menu, threadId, type, userId, data)
    sub = parts[1].lower()
    if sub == "bg":
        if len(parts) >= 3 and parts[2].lower() in ("off", "reset", "clear", "xoa", "xoá"):
            cfg = _get_thread_cfg(this.uid, threadId)
            old_bg = cfg.pop("bgPath", None)
            _save_thread_cfg(this.uid, threadId, cfg)
            if old_bg and os.path.isfile(old_bg):
                try:
                    os.remove(old_bg)
                except Exception:
                    pass
            return _ok(this, "Đã gỡ ảnh nền card Event, trở về nền mặc định.", threadId, type, userId, data)
        img_url = _extract_event_img_url(data)
        if not img_url:
            return _err(
                this,
                f"Hãy gửi ảnh kèm mô tả {p}{c} bg hoặc reply vào 1 ảnh rồi gõ {p}{c} bg.\nDùng {p}{c} bg off để gỡ nền.",
                threadId, type, userId, data,
            )
        try:
            os.makedirs(EVENT_BG_DIR, exist_ok=True)
            dst = os.path.join(EVENT_BG_DIR, f"bg_{threadId}.jpg")
            r = requests.get(img_url, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
            r.raise_for_status()
            from io import BytesIO
            with Image.open(BytesIO(r.content)) as im:
                im.convert("RGB").save(dst, "JPEG", quality=92)
            cfg = _get_thread_cfg(this.uid, threadId)
            cfg["bgPath"] = dst
            _save_thread_cfg(this.uid, threadId, cfg)
            return _ok(this, f"Đã cập nhật ảnh nền card Welcome/Event!\nGõ {p}{c} test @tag welcome để xem thử.", threadId, type, userId, data)
        except Exception as e:
            return _err(this, f"Lưu ảnh nền thất bại: {e}", threadId, type, userId, data)
    if sub == "test":
        uids = extractUids(data)
        if not uids:
            return
        raw_words = [w for w in parts[2:] if not w.startswith("@")]
        mode = raw_words[0].lower() if raw_words else "welcome"
        if mode not in TEST_MODES:
            return
        _send_test_card(this, uids[0], mode, threadId, type, data)
        return
    if sub in ("set", "unset", "on", "off"):
        new_state = sub in ("set", "on")
        if len(parts) < 3:
            return
        type_word = parts[2].lower()
        scope_all = len(parts) > 3 and parts[3].lower() == "all"
        if type_word == "all":
            if scope_all:
                _save_all_keys_all_threads(this.uid, new_state)
                return _ok(
                    this,
                    f"Event tất cả loại đã {'bật' if new_state else 'tắt'} ở TẤT CẢ nhóm.",
                    threadId, type, userId, data,
                )
            cfg = _get_thread_cfg(this.uid, threadId)
            for key in EVENT_KEYS.values():
                cfg[key] = new_state
            _save_thread_cfg(this.uid, threadId, cfg)
            return _ok(
                this,
                f"Event tất cả loại đã {'bật' if new_state else 'tắt'} ở nhóm này.",
                threadId, type, userId, data,
            )
        cfg_key = EVENT_KEYS.get(type_word)
        if not cfg_key:
            return
        display = EVENT_DISPLAY[cfg_key]
        if scope_all:
            _save_all_threads(this.uid, cfg_key, new_state)
            return _ok(
                this,
                f"Event {display} đã {'bật' if new_state else 'tắt'} ở TẤT CẢ nhóm.",
                threadId, type, userId, data,
            )
        cfg = _get_thread_cfg(this.uid, threadId)
        cfg[cfg_key] = new_state
        _save_thread_cfg(this.uid, threadId, cfg)
        return _ok(
            this,
            f"Event {display} đã {'bật' if new_state else 'tắt'} ở nhóm này.",
            threadId, type, userId, data,
        )
dependencies = {
    "name":        "event",
    "permission":  2,
    "description": "Bật/tắt thông báo event nhóm (join, leave, kick, block, admin, setting)",
    "cooldown":    3,
    "main":        eventCommand,
}