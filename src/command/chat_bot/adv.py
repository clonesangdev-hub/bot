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
def _reply(this, data, thread_id, thread_type, user_id, text, color="or"):
    this.replyMessageStyle(text, data, thread_id, thread_type, color=color, title="ADV", userId=user_id)
def _group_allowed(bot_uid, thread_id):
    tid = str(thread_id)
    allow_cfg = _load(ALLOW_PATH, {})
    if isinstance(allow_cfg, dict) and allow_cfg.get("mode") == "allow":
        allowed_groups = {str(g) for g in (allow_cfg.get("groups") or []) if g}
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
    config      = _load(CONFIG_PATH, {})
    status      = _load(STATUS_PATH, _STATUS_DEFAULT)
    adv_disable = _load(DISABLE_PATH, [])
    card_config = _load(CARD_PATH, _CARD_DEFAULT)
    text_on  = bool(status.get('text_enabled', False)) and bool((config.get('content') or '').strip())
    card_on  = bool(card_config.get('enabled')) and bool(card_config.get('user_id')) and bool(card_config.get('phone'))
    if not status.get('on', False) or not (text_on or card_on):
        return
    try:
        all_groups = list(this.fetchAllGroups().gridVerMap.keys())
    except Exception as e:
        logger.error(f"[ADV] Lỗi lấy danh sách nhóm: {e}")
        return
    bot_uid = str(getattr(this, "uid", None) or "bot")
    success, failed = [], []
    for group_id in all_groups:
        if group_id in adv_disable:
            continue
        if not _group_allowed(bot_uid, group_id):
            continue
        try:
            sent_something = False
            if text_on:
                ok = _broadcast_send_text(this, config['content'], group_id, ThreadType.GROUP)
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
        status['last_adv_time'] = int(time.time())
        _save(STATUS_PATH, status)
    logger.info(f"[ADV] Gửi thành công {len(success)}, thất bại {len(failed)}")
def adv_scheduler(this):
    while True:
        try:
            status = _load(STATUS_PATH, _STATUS_DEFAULT)
            if status.get('on', False):
                interval = int(status.get('interval_min', 60)) * 60
                elapsed = int(time.time()) - status.get('last_adv_time', 0)
                if elapsed >= interval:
                    adv_broadcast(this)
                    time.sleep(interval)
                else:
                    time.sleep(interval - elapsed)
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
    config      = _load(CONFIG_PATH, {})
    status      = _load(STATUS_PATH, _STATUS_DEFAULT)
    adv_disable = _load(DISABLE_PATH, [])
    card_config = _load(CARD_PATH, _CARD_DEFAULT)
    if cmd == 'set':
        if len(parts) < 3:
            return _reply(this, data, thread_id, thread_type, user_id,
                          f"Cách dùng: {prefix}adv set <nội dung>")
        config['content'] = text.split(' ', 2)[2]
        _save(CONFIG_PATH, config)
        return _reply(this, data, thread_id, thread_type, user_id, "✅ Đã cập nhật nội dung quảng cáo!", "gr")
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
            _save(CARD_PATH, card_config)
            return _reply(this, data, thread_id, thread_type, user_id, f"✅ Đã đặt danh thiếp cho user {uid}!", "gr")
        except Exception as e:
            return _reply(this, data, thread_id, thread_type, user_id, f"Lỗi: {e}", "r")
    if cmd == 'setcardtext':
        if len(parts) < 3:
            return _reply(this, data, thread_id, thread_type, user_id,
                          f"Cách dùng: {prefix}adv setcardtext <nội dung>")
        card_config['message'] = text.split(' ', 2)[2]
        _save(CARD_PATH, card_config)
        return _reply(this, data, thread_id, thread_type, user_id,
                      "✅ Đã đặt chữ gửi kèm ngay sau danh thiếp!", "gr")
    if cmd == 'card':
        card_config['enabled'] = not card_config.get('enabled', False)
        _save(CARD_PATH, card_config)
        state = 'bật' if card_config['enabled'] else 'tắt'
        return _reply(this, data, thread_id, thread_type, user_id, f"Đã {state} gửi danh thiếp kèm quảng cáo!", "gr")
    if cmd == 'text':
        status['text_enabled'] = not status.get('text_enabled', True)
        _save(STATUS_PATH, status)
        state = 'bật' if status['text_enabled'] else 'tắt'
        return _reply(this, data, thread_id, thread_type, user_id, f"Đã {state} gửi tin nhắn TEXT quảng cáo!", "gr")
    if cmd == 'interval':
        if len(parts) != 3 or not parts[2].isdigit() or int(parts[2]) <= 0:
            return _reply(this, data, thread_id, thread_type, user_id,
                          f"Cách dùng: {prefix}adv interval <số phút nguyên dương>", "r")
        status['interval_min'] = int(parts[2])
        _save(STATUS_PATH, status)
        return _reply(this, data, thread_id, thread_type, user_id, f"⏰ Đã đặt khoảng thời gian: {parts[2]} phút!", "gr")
    if cmd == 'disable':
        gid = parts[2] if len(parts) >= 3 else thread_id
        if gid not in adv_disable:
            adv_disable.append(gid)
            _save(DISABLE_PATH, adv_disable)
            return _reply(this, data, thread_id, thread_type, user_id, f"🚫 Đã tắt quảng cáo cho nhóm {gid}!", "gr")
        return _reply(this, data, thread_id, thread_type, user_id, f"Nhóm {gid} đã tắt quảng cáo từ trước.")
    if cmd == 'enable':
        gid = parts[2] if len(parts) >= 3 else thread_id
        if gid in adv_disable:
            adv_disable.remove(gid)
            _save(DISABLE_PATH, adv_disable)
            return _reply(this, data, thread_id, thread_type, user_id, f"✅ Đã bật lại quảng cáo cho nhóm {gid}!", "gr")
        return _reply(this, data, thread_id, thread_type, user_id, f"Nhóm {gid} chưa từng bị tắt.")
    if cmd == 'on':
        if status.get('on', False):
            return _reply(this, data, thread_id, thread_type, user_id, "Quảng cáo tự động đã bật sẵn rồi!")
        status['on'] = True
        _save(STATUS_PATH, status)
        return _reply(this, data, thread_id, thread_type, user_id, "🚀 Đã bật quảng cáo tự động!", "gr")
    if cmd == 'off':
        if not status.get('on', False):
            return _reply(this, data, thread_id, thread_type, user_id, "Quảng cáo tự động đã tắt sẵn rồi!")
        status['on'] = False
        _save(STATUS_PATH, status)
        return _reply(this, data, thread_id, thread_type, user_id, "💤 Đã tắt quảng cáo tự động!", "gr")
    if cmd == 'info':
        try:
            groups = list(this.fetchAllGroups().gridVerMap.keys())
        except Exception:
            groups = []
        last_adv_time = status.get('last_adv_time', 0)
        if last_adv_time > 0:
            dt = datetime.fromtimestamp(last_adv_time)
            day_name = _DAY_MAP.get(dt.strftime("%A"), dt.strftime("%A"))
            last_adv_str = dt.strftime(f"%H:%M:%S, {day_name}, ngày %d/%m/%Y")
        else:
            last_adv_str = "Chưa có"
        info_text = (
            f"📊 Cấu hình quảng cáo:\n"
            f"➜ Trạng thái chung: {'✅ Bật' if status.get('on', False) else '❌ Tắt'}\n"
            f"➜ Khoảng thời gian: {status.get('interval_min', 60)} phút\n"
            f"➜ Tin nhắn text: {'✅' if status.get('text_enabled', True) else '❌'}\n"
            f"➜ Nội dung text: {config.get('content', '[Chưa đặt]')}\n"
            f"➜ Gửi danh thiếp: {'✅' if card_config.get('enabled') else '❌'}\n"
            f"➜ Chữ kèm danh thiếp: {card_config.get('message') or '[Chưa đặt]'}\n"
            f"➜ Số nhóm hiện tại: {len(groups)}\n"
            f"➜ Số nhóm bị tắt: {len(adv_disable)}\n"
            f"➜ Lần cuối gửi: {last_adv_str}"
        )
        return _reply(this, data, thread_id, thread_type, user_id, info_text)
    if cmd == 'test':
        text_on = status.get('text_enabled', True) and bool(config.get('content'))
        card_on = card_config.get('enabled') and card_config.get('user_id') and card_config.get('phone')
        if not (text_on or card_on):
            return _reply(this, data, thread_id, thread_type, user_id,
                          f"Chưa có gì để gửi! Dùng {prefix}adv set <nội dung> hoặc {prefix}adv setcard trước, "
                          f"và nhớ bật bằng {prefix}adv text / {prefix}adv card.", "r")
        target = parts[2] if len(parts) >= 3 else thread_id
        bot_uid = str(getattr(this, "uid", None) or "bot")
        if not _group_allowed(bot_uid, target):
            return _reply(this, data, thread_id, thread_type, user_id,
                          f"⛔ Nhóm {target} chưa được thêm vào whitelist ({prefix}chatgr add).", "r")
        ok = True
        if text_on:
            ok = _broadcast_send_text(this, config['content'], target, ThreadType.GROUP)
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