import os
import json
import time
import threading
from datetime import datetime
from app.core.index import *
CONFIG_PATH  = 'data/config/adv_config.json'
STATUS_PATH  = 'data/config/adv_status.json'
DISABLE_PATH = 'data/config/adv_disable.json'
ALLOW_PATH   = 'data/config/adv_allow.json'
CARD_PATH    = 'data/config/adv_card.json'
json_lock = threading.Lock()
_STATUS_DEFAULT = {'on': False, 'text_enabled': False, 'interval_min': 60, 'last_adv_time': 0}
_CARD_DEFAULT   = {'enabled': False, 'user_id': None, 'phone': None, 'message': None}
_DAY_MAP = {
    'Monday': 'Thứ Hai', 'Tuesday': 'Thứ Ba', 'Wednesday': 'Thứ Tư',
    'Thursday': 'Thứ Năm', 'Friday': 'Thứ Sáu', 'Saturday': 'Thứ Bảy', 'Sunday': 'Chủ Nhật',
}
def _load(path, default):
    with json_lock:
        if not os.path.exists(path):
            return dict(default) if isinstance(default, dict) else default
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"[ADV] Lỗi đọc {path}: {e}")
            return dict(default) if isinstance(default, dict) else default
def _save(path, data):
    with json_lock:
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        except Exception as e:
            logger.error(f"[ADV] Lỗi ghi {path}: {e}")
def _sanitize_uid(uid) -> str:
    s = str(uid or "").strip()
    return "".join(ch for ch in s if ch.isalnum() or ch in ("_", "-"))[:64]
def _adv_bundle_path(uid) -> str:
    safe = _sanitize_uid(uid)
    base = os.environ.get("DATA_DIR", "data/config")
    if not safe:
        return os.path.join(base, "adv", "adv_default.json")
    return os.path.join(base, "adv", f"adv_{safe}.json")
def _default_bundle() -> dict:
    return {
        "on": False,
        "text_enabled": True,
        "interval_min": 60,
        "last_adv_time": 0,
        "content": "",
        "mode": "blacklist",
        "allowGroups": [],
        "disableGroups": [],
        "card": {"enabled": False, "user_id": "", "phone": "", "message": ""},
    }
def _normalize_bundle(raw) -> dict:
    b = _default_bundle()
    if not isinstance(raw, dict):
        return b
    b["on"] = bool(raw.get("on", False))
    b["text_enabled"] = bool(raw.get("text_enabled", True))
    try:
        b["interval_min"] = max(5, min(1440, int(raw.get("interval_min", 60) or 60)))
    except Exception:
        b["interval_min"] = 60
    try:
        b["last_adv_time"] = int(raw.get("last_adv_time", 0) or 0)
    except Exception:
        b["last_adv_time"] = 0
    b["content"] = str(raw.get("content") or "")[:4000]
    b["mode"] = "allow" if raw.get("mode") == "allow" else "blacklist"
    allow_raw = raw.get("allowGroups") if isinstance(raw.get("allowGroups"), list) else []
    dis_raw = raw.get("disableGroups") if isinstance(raw.get("disableGroups"), list) else []
    b["allowGroups"] = list(dict.fromkeys(str(x).strip() for x in allow_raw if str(x).strip()))
    b["disableGroups"] = list(dict.fromkeys(str(x).strip() for x in dis_raw if str(x).strip()))
    c_raw = raw.get("card") if isinstance(raw.get("card"), dict) else {}
    b["card"] = {
        "enabled": bool(c_raw.get("enabled", False)),
        "user_id": str(c_raw.get("user_id") or "").strip(),
        "phone": str(c_raw.get("phone") or "").strip(),
        "message": str(c_raw.get("message") or "")[:1000],
    }
    return b
def _load_legacy_bundle() -> dict:
    cfg = _load(CONFIG_PATH, {})
    st = _load(STATUS_PATH, _STATUS_DEFAULT)
    dis = _load(DISABLE_PATH, [])
    allow_cfg = _load(ALLOW_PATH, {})
    card = _load(CARD_PATH, _CARD_DEFAULT)
    return _normalize_bundle({
        "on": bool(st.get("on", False)) if isinstance(st, dict) else False,
        "text_enabled": bool(st.get("text_enabled", True)) if isinstance(st, dict) else True,
        "interval_min": st.get("interval_min", 60) if isinstance(st, dict) else 60,
        "last_adv_time": st.get("last_adv_time", 0) if isinstance(st, dict) else 0,
        "content": cfg.get("content", "") if isinstance(cfg, dict) else "",
        "mode": allow_cfg.get("mode", "blacklist") if isinstance(allow_cfg, dict) else "blacklist",
        "allowGroups": allow_cfg.get("groups", []) if isinstance(allow_cfg, dict) else [],
        "disableGroups": dis if isinstance(dis, list) else [],
        "card": card if isinstance(card, dict) else {},
    })
def _load_account_adv(uid) -> dict:
    path = _adv_bundle_path(uid)
    with json_lock:
        if os.path.isfile(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    return _normalize_bundle(json.load(f))
            except Exception as e:
                logger.error(f"[ADV] Lỗi đọc {path}: {e}")
    return _load_legacy_bundle()
def _save_account_adv(uid, bundle: dict) -> dict:
    clean = _normalize_bundle(bundle)
    safe = _sanitize_uid(uid)
    path = _adv_bundle_path(safe)
    tmp = f"{path}.tmp.{threading.get_ident()}"
    with json_lock:
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(clean, f, ensure_ascii=False, separators=(",", ":"))
            os.replace(tmp, path)
        except Exception as e:
            logger.error(f"[ADV] Lỗi ghi {path}: {e}")
            try:
                if os.path.exists(tmp):
                    os.remove(tmp)
            except Exception:
                pass
            raise
    if safe:
        try:
            from app.ws.turso_store import turso_store
            if not turso_store.is_restoring():
                turso_store.set_debounced(f"adv:{safe}", clean, delay=2.0)
        except Exception:
            pass
    return clean
def _reply(this, data, thread_id, thread_type, user_id, text, color="or"):
    this.replyMessageStyle(text, data, thread_id, thread_type, color=color, title="ADV", userId=user_id)
def _group_allowed(bot_uid, thread_id, bundle=None):
    tid = str(thread_id)
    if bundle is None:
        bundle = _load_account_adv(bot_uid)
    if isinstance(bundle, dict):
        if tid in {str(g) for g in (bundle.get("disableGroups") or []) if g}:
            return False
        if bundle.get("mode") == "allow":
            allowed_groups = {str(g) for g in (bundle.get("allowGroups") or []) if g}
            if tid not in allowed_groups:
                return False
    wl = read_settings(bot_uid).get("groupWhitelist")
    if isinstance(wl, dict) and wl.get("enabled") is True and wl.get("groups"):
        if tid not in {str(g) for g in wl["groups"]}:
            return False
    return True
def _broadcast_send_text(this, text, thread_id, thread_type):
    attempts = []
    candidate_names = ("send", "sendMessage", "sendText", "sendMsg",
                        "sendGroupMessage", "sendThreadMessage", "sendMessageToThread")
    found_any_callable = False
    for name in candidate_names:
        fn = getattr(this, name, None)
        if not callable(fn):
            continue
        found_any_callable = True
        for build_arg, arg_desc in ((lambda: Message(text=text), "Message(text=...)"), (lambda: text, "str")):
            try:
                fn(build_arg(), thread_id, thread_type)
                return True
            except Exception as e:
                attempts.append(f"{name}({arg_desc}, thread_id, thread_type) -> {type(e).__name__}: {e}")
            try:
                fn(build_arg(), threadId=thread_id, type=thread_type)
                return True
            except Exception as e:
                attempts.append(f"{name}({arg_desc}, threadId=, type=) -> {type(e).__name__}: {e}")
    if not found_any_callable:
        logger.error(
            f"[ADV] Không tìm thấy hàm gửi tin chủ động nào trong số {candidate_names} trên "
            f"đối tượng bot — cần bạn cho biết tên hàm thật (kiểm tra code framework hoặc "
            f"tài liệu bot) để mình gọi đúng."
        )
    else:
        logger.error(
            f"[ADV] Không gửi được tin TEXT tới {thread_id}. Đã thử {len(attempts)} cách:\n  "
            + "\n  ".join(attempts)
        )
    return False
def _send_card_with_caption(this, card_config, target, thread_type):
    if not (card_config.get('enabled') and card_config.get('user_id') and card_config.get('phone')):
        return None, None
    card_sent = False
    try:
        info = this.fetchUserInfo(card_config['user_id'])
        profile = (getattr(info, "changed_profiles", None) or {}).get(str(card_config['user_id']), {})
        if not isinstance(profile, dict):
            profile = {}
        if profile.get('avatar'):
            this.sendBusinessCard(
                userId=card_config['user_id'], qrCodeUrl=profile['avatar'],
                phone=card_config['phone'], threadId=target, type=thread_type,
            )
            card_sent = True
    except Exception as e:
        logger.error(f"[ADV] Lỗi gửi danh thiếp tới {target}: {e}")
    caption_sent = None
    caption = card_config.get('message')
    if caption:
        caption_sent = _broadcast_send_text(this, caption, target, thread_type)
        if not caption_sent:
            logger.error(f"[ADV] Lỗi gửi chữ kèm danh thiếp tới {target}")
    return card_sent, caption_sent
def adv_broadcast(this):
    bot_uid     = str(getattr(this, "uid", None) or "")
    bundle      = _load_account_adv(bot_uid)
    card_config = bundle.get("card") or _CARD_DEFAULT
    text_on     = bool(bundle.get('text_enabled', False)) and bool((bundle.get('content') or '').strip())
    card_on     = bool(card_config.get('enabled')) and bool(card_config.get('user_id')) and bool(card_config.get('phone'))
    if not bundle.get('on', False) or not (text_on or card_on):
        return
    try:
        all_groups = list(this.fetchAllGroups().gridVerMap.keys())
    except Exception as e:
        logger.error(f"[ADV] Lỗi lấy danh sách nhóm: {e}")
        return
    success, failed = [], []
    for group_id in all_groups:
        if not _group_allowed(bot_uid, group_id, bundle=bundle):
            continue
        try:
            sent_something = False
            if text_on:
                ok = _broadcast_send_text(this, bundle['content'], group_id, ThreadType.GROUP)
                if ok:
                    sent_something = True
                else:
                    failed.append(group_id)
            if card_on:
                card_sent, _caption_sent = _send_card_with_caption(this, card_config, group_id, ThreadType.GROUP)
                if card_sent:
                    sent_something = True
            if sent_something:
                success.append(group_id)
                time.sleep(2)
            elif group_id not in failed:
                failed.append(group_id)
        except Exception as e:
            failed.append(group_id)
            logger.error(f"[ADV] Lỗi gửi nhóm {group_id}: {e}")
    if success:
        bundle['last_adv_time'] = int(time.time())
        _save_account_adv(bot_uid, bundle)
    logger.info(f"[ADV:{bot_uid}] Gửi thành công {len(success)}, thất bại {len(failed)}")
def adv_scheduler(this):
    while True:
        try:
            bot_uid = str(getattr(this, "uid", None) or "")
            bundle = _load_account_adv(bot_uid)
            if bundle.get('on', False):
                interval = max(5, int(bundle.get('interval_min', 60))) * 60
                elapsed = int(time.time()) - int(bundle.get('last_adv_time', 0) or 0)
                if elapsed >= interval:
                    adv_broadcast(this)
                    time.sleep(interval)
                else:
                    time.sleep(max(10, interval - elapsed))
            else:
                time.sleep(30)
        except Exception as e:
            logger.error(f"[ADV] Scheduler lỗi: {e}")
            time.sleep(30)
def _on_load(self):
    if getattr(self, "_advSchedulerStarted", False):
        return
    self._advSchedulerStarted = True
    threading.Thread(target=adv_scheduler, args=(self,), daemon=True).start()
def _help_text(prefix):
    return (
        f"📋 Hướng dẫn lệnh {prefix}adv:\n"
        f"➜ {prefix}adv on / off\n"
        f"➜ {prefix}adv text — bật/tắt riêng tin nhắn text quảng cáo\n"
        f"➜ {prefix}adv set <nội dung>\n"
        f"➜ {prefix}adv setcard <id user> <phone/text>\n"
        f"➜ {prefix}adv setcardtext <nội dung> — chữ gửi kèm ngay sau danh thiếp\n"
        f"➜ {prefix}adv card\n"
        f"➜ {prefix}adv interval <phút>\n"
        f"➜ {prefix}adv disable [group_id]\n"
        f"➜ {prefix}adv enable [group_id]\n"
        f"➜ {prefix}adv test [group_id] — gửi thử 1 lần để kiểm tra\n"
        f"➜ {prefix}adv info"
    )
def AdvCommand(this, message, data, user_id, thread_id, thread_type):
    text  = (getattr(message, "text", None) or "").strip()
    parts = text.split()
    prefix = getattr(this, "prefix", "/") or "/"
    if len(parts) < 2:
        return _reply(this, data, thread_id, thread_type, user_id, _help_text(prefix))
    cmd         = parts[1].lower()
    bot_uid     = str(getattr(this, "uid", None) or "")
    bundle      = _load_account_adv(bot_uid)
    adv_disable = bundle['disableGroups']
    card_config = bundle['card']
    if cmd == 'set':
        if len(parts) < 3:
            return _reply(this, data, thread_id, thread_type, user_id,
                          f"Cách dùng: {prefix}adv set <nội dung>")
        bundle['content'] = text.split(' ', 2)[2]
        _save_account_adv(bot_uid, bundle)
        return _reply(this, data, thread_id, thread_type, user_id, "✅ Đã cập nhật nội dung quảng cáo riêng cho acc này!", "gr")
    if cmd == 'setcard':
        if len(parts) < 4:
            return _reply(this, data, thread_id, thread_type, user_id,
                          f"Cách dùng: {prefix}adv setcard <id user> <phone/text>")
        uid, phone_content = parts[2], ' '.join(parts[3:])
        try:
            info = this.fetchUserInfo(uid)
            profile = (getattr(info, "changed_profiles", None) or {}).get(str(uid), {})
            if not isinstance(profile, dict):
                profile = {}
            if not profile.get('avatar'):
                return _reply(this, data, thread_id, thread_type, user_id,
                              "Người dùng không tồn tại hoặc không có ảnh đại diện.\n"
                              "⚠️ Lưu ý: <uid> phải là UID Zalo (dãy số ID), không phải số điện thoại.", "r")
            card_config['user_id'], card_config['phone'] = uid, phone_content
            _save_account_adv(bot_uid, bundle)
            return _reply(this, data, thread_id, thread_type, user_id, f"✅ Đã đặt danh thiếp cho user {uid}!", "gr")
        except Exception as e:
            return _reply(this, data, thread_id, thread_type, user_id, f"Lỗi: {e}", "r")
    if cmd == 'setcardtext':
        if len(parts) < 3:
            return _reply(this, data, thread_id, thread_type, user_id,
                          f"Cách dùng: {prefix}adv setcardtext <nội dung>")
        card_config['message'] = text.split(' ', 2)[2]
        _save_account_adv(bot_uid, bundle)
        return _reply(this, data, thread_id, thread_type, user_id,
                      "✅ Đã đặt chữ gửi kèm ngay sau danh thiếp!", "gr")
    if cmd == 'card':
        card_config['enabled'] = not card_config.get('enabled', False)
        _save_account_adv(bot_uid, bundle)
        state = 'bật' if card_config['enabled'] else 'tắt'
        return _reply(this, data, thread_id, thread_type, user_id, f"Đã {state} gửi danh thiếp kèm quảng cáo!", "gr")
    if cmd == 'text':
        bundle['text_enabled'] = not bundle.get('text_enabled', True)
        _save_account_adv(bot_uid, bundle)
        state = 'bật' if bundle['text_enabled'] else 'tắt'
        return _reply(this, data, thread_id, thread_type, user_id, f"Đã {state} gửi tin nhắn TEXT quảng cáo!", "gr")
    if cmd == 'interval':
        if len(parts) != 3 or not parts[2].isdigit() or int(parts[2]) <= 0:
            return _reply(this, data, thread_id, thread_type, user_id,
                          f"Cách dùng: {prefix}adv interval <số phút nguyên dương>", "r")
        bundle['interval_min'] = int(parts[2])
        _save_account_adv(bot_uid, bundle)
        return _reply(this, data, thread_id, thread_type, user_id, f"⏰ Đã đặt khoảng thời gian: {parts[2]} phút!", "gr")
    if cmd == 'disable':
        gid = str(parts[2] if len(parts) >= 3 else thread_id)
        if gid not in adv_disable:
            adv_disable.append(gid)
            _save_account_adv(bot_uid, bundle)
            return _reply(this, data, thread_id, thread_type, user_id, f"🚫 Đã tắt quảng cáo cho nhóm {gid}!", "gr")
        return _reply(this, data, thread_id, thread_type, user_id, f"Nhóm {gid} đã tắt quảng cáo từ trước.")
    if cmd == 'enable':
        gid = str(parts[2] if len(parts) >= 3 else thread_id)
        if gid in adv_disable:
            adv_disable.remove(gid)
            _save_account_adv(bot_uid, bundle)
            return _reply(this, data, thread_id, thread_type, user_id, f"✅ Đã bật lại quảng cáo cho nhóm {gid}!", "gr")
        return _reply(this, data, thread_id, thread_type, user_id, f"Nhóm {gid} chưa từng bị tắt.")
    if cmd == 'on':
        if bundle.get('on', False):
            return _reply(this, data, thread_id, thread_type, user_id, "Quảng cáo tự động đã bật sẵn rồi!")
        bundle['on'] = True
        _save_account_adv(bot_uid, bundle)
        return _reply(this, data, thread_id, thread_type, user_id, "🚀 Đã bật quảng cáo tự động cho acc này!", "gr")
    if cmd == 'off':
        if not bundle.get('on', False):
            return _reply(this, data, thread_id, thread_type, user_id, "Quảng cáo tự động đã tắt sẵn rồi!")
        bundle['on'] = False
        _save_account_adv(bot_uid, bundle)
        return _reply(this, data, thread_id, thread_type, user_id, "💤 Đã tắt quảng cáo tự động cho acc này!", "gr")
    if cmd == 'info':
        try:
            groups = list(this.fetchAllGroups().gridVerMap.keys())
        except Exception:
            groups = []
        last_adv_time = int(bundle.get('last_adv_time', 0) or 0)
        if last_adv_time > 0:
            dt = datetime.fromtimestamp(last_adv_time)
            day_name = _DAY_MAP.get(dt.strftime("%A"), dt.strftime("%A"))
            last_adv_str = dt.strftime(f"%H:%M:%S, {day_name}, ngày %d/%m/%Y")
        else:
            last_adv_str = "Chưa có"
        info_text = (
            f"📊 Cấu hình quảng cáo (Acc {bot_uid}):\n"
            f"➜ Trạng thái chung: {'✅ Bật' if bundle.get('on', False) else '❌ Tắt'}\n"
            f"➜ Chế độ nhóm: {bundle.get('mode', 'blacklist')}\n"
            f"➜ Khoảng thời gian: {bundle.get('interval_min', 60)} phút\n"
            f"➜ Tin nhắn text: {'✅' if bundle.get('text_enabled', True) else '❌'}\n"
            f"➜ Nội dung text: {bundle.get('content') or '[Chưa đặt]'}\n"
            f"➜ Gửi danh thiếp: {'✅' if card_config.get('enabled') else '❌'}\n"
            f"➜ Chữ kèm danh thiếp: {card_config.get('message') or '[Chưa đặt]'}\n"
            f"➜ Số nhóm hiện tại: {len(groups)}\n"
            f"➜ Số nhóm bị tắt: {len(adv_disable)}\n"
            f"➜ Lần cuối gửi: {last_adv_str}"
        )
        return _reply(this, data, thread_id, thread_type, user_id, info_text)
    if cmd == 'test':
        text_on = bundle.get('text_enabled', True) and bool(bundle.get('content'))
        card_on = card_config.get('enabled') and card_config.get('user_id') and card_config.get('phone')
        if not (text_on or card_on):
            return _reply(this, data, thread_id, thread_type, user_id,
                          f"Chưa có gì để gửi! Dùng {prefix}adv set <nội dung> hoặc {prefix}adv setcard trước, "
                          f"và nhớ bật bằng {prefix}adv text / {prefix}adv card.", "r")
        target = parts[2] if len(parts) >= 3 else thread_id
        if not _group_allowed(bot_uid, target, bundle=bundle):
            return _reply(this, data, thread_id, thread_type, user_id,
                          f"⛔ Nhóm {target} chưa được phép gửi ADV (kiểm tra chế độ allow/blacklist).", "r")
        ok = True
        if text_on:
            ok = _broadcast_send_text(this, bundle['content'], target, ThreadType.GROUP)
        card_sent, caption_sent = (None, None)
        if card_on:
            card_sent, caption_sent = _send_card_with_caption(this, card_config, target, ThreadType.GROUP)
        note = ""
        if text_on:
            note += "\n📝 Text: " + ("✅ đã gửi" if ok else "❌ gửi thất bại")
        if card_on:
            note += "\n📇 Danh thiếp: " + ("✅ đã gửi" if card_sent else "❌ gửi thất bại (xem log [ADV])")
            if card_config.get('message'):
                note += "\n💬 Chữ kèm danh thiếp: " + ("✅ đã gửi" if caption_sent else "❌ gửi thất bại")
        overall_ok = (not text_on or ok) and (not card_on or card_sent)
        return _reply(this, data, thread_id, thread_type, user_id,
                      f"{'✅ Gửi test thành công' if overall_ok else '⚠️ Gửi test có phần thất bại'} tới nhóm {target}."
                      f"{note}\n"
                      "Xem log console (dòng bắt đầu [ADV]) để biết chi tiết nếu thất bại.",
                      "gr" if overall_ok else "r")
    _reply(this, data, thread_id, thread_type, user_id, f"❌ Lệnh không hợp lệ: {cmd}\n\n{_help_text(prefix)}", "r")
dependencies = {
    "name":        "adv",
    "permission":  4,
    "cooldown":    3,
    "description": "Tự động gửi quảng cáo tới toàn bộ nhóm bot đang tham gia",
    "alias":       [],
    "onLoad":      _on_load,
    "main":        AdvCommand,
}