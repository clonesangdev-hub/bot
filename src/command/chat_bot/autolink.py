import os
import json
import time
import threading
from datetime import datetime
from app.core.index import *
CONFIG_PATH  = 'data/config/autolink_config.json'
STATUS_PATH  = 'data/config/autolink_status.json'
DISABLE_PATH = 'data/config/autolink_disable.json'
_lock = threading.Lock()
_DAY_MAP = {
    'Monday': 'Thứ Hai', 'Tuesday': 'Thứ Ba', 'Wednesday': 'Thứ Tư',
    'Thursday': 'Thứ Năm', 'Friday': 'Thứ Sáu', 'Saturday': 'Thứ Bảy', 'Sunday': 'Chủ Nhật',
}
def _load(path, default):
    with _lock:
        if not os.path.exists(path):
            return default
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"[ATLK] Lỗi đọc {path}: {e}")
            return default
def _save(path, data):
    with _lock:
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
        except Exception as e:
            logger.error(f"[ATLK] Lỗi ghi {path}: {e}")
def _unesc(v):
    return v.replace('_', ' ') if v != '_' else ''
def autolink_broadcast(this):
    config = _load(CONFIG_PATH, {'links': []})
    status = _load(STATUS_PATH, {'on': False, 'interval_min': 60, 'last_autolink_time': 0})
    disable = _load(DISABLE_PATH, [])
    if not status.get('on') or not config.get('links'):
        return
    try:
        all_groups = list(this.fetchAllGroups().gridVerMap.keys())
    except Exception as e:
        logger.error(f"[ATLK] Lỗi lấy danh sách nhóm: {e}")
        return
    success, failed = [], []
    for gid in all_groups:
        if gid in disable:
            continue
        try:
            for link in config['links']:
                if not link.get('linkUrl'):
                    continue
                this.sendLink(
                    linkUrl=link['linkUrl'], title=link.get('title', ''),
                    thumbnailUrl=link.get('thumbnailUrl', ''), domainUrl=link.get('domainUrl', ''),
                    desc=link.get('desc', ''), thread_id=gid, thread_type="GROUP",
                    message=Message(text=link['message_text']) if link.get('message_text') else None,
                )
                time.sleep(2)
            success.append(gid)
            time.sleep(2)
        except Exception as e:
            failed.append(gid)
            logger.error(f"[ATLK] Lỗi gửi nhóm {gid}: {e}")
    if success:
        status['last_autolink_time'] = int(time.time())
        _save(STATUS_PATH, status)
    logger.info(f"[ATLK] Gửi thành công {len(success)}, thất bại {len(failed)}")
def autolink_scheduler(this):
    while True:
        try:
            status = _load(STATUS_PATH, {'on': False, 'interval_min': 60, 'last_autolink_time': 0})
            if status.get('on'):
                interval = int(status.get('interval_min', 60)) * 60
                elapsed = int(time.time()) - status.get('last_autolink_time', 0)
                if elapsed >= interval:
                    autolink_broadcast(this)
                    time.sleep(interval)
                else:
                    time.sleep(interval - elapsed)
            else:
                time.sleep(10)
        except Exception as e:
            logger.error(f"[ATLK] Scheduler lỗi: {e}")
            time.sleep(30)
def _on_load(self):
    if getattr(self, "_atlkSchedulerStarted", False):
        return
    self._atlkSchedulerStarted = True
    threading.Thread(target=autolink_scheduler, args=(self,), daemon=True).start()
def _help_text(prefix):
    return (
        f"📋 Hướng dẫn lệnh {prefix}atlk:\n"
        f"➜ {prefix}atlk on / off\n"
        f"➜ {prefix}atlk addlink <url> <title> <thumb> <domain> <desc> <tin_nhắn> (dùng '_' để trống)\n"
        f"➜ {prefix}atlk seturl/settitle/setdesc/setdomain/setthumb <giá_trị>\n"
        f"➜ {prefix}atlk removelink <url>\n"
        f"➜ {prefix}atlk listlinks\n"
        f"➜ {prefix}atlk interval <phút>\n"
        f"➜ {prefix}atlk disable/enable [group_id]\n"
        f"➜ {prefix}atlk info"
    )
def AutolinkCommand(this, message, data, user_id, thread_id, thread_type):
    if not this.checkperm(2, user_id, thread_id):
        return this.replyMessageStyle("🚫 Bạn không có quyền sử dụng lệnh này!", data, thread_id, thread_type,
                                      color="r", title="ATLK", userId=user_id)
    text  = (getattr(message, "text", None) or "").strip()
    parts = text.split()
    prefix = this.prefix
    def _reply(msg, color="or", **_):
        this.replyMessageStyle(msg, data, thread_id, thread_type, color=color, title="ATLK", userId=user_id)
    if len(parts) < 2:
        return _reply(_help_text(prefix))
    cmd     = parts[1].lower()
    config  = _load(CONFIG_PATH, {'links': []})
    status  = _load(STATUS_PATH, {'on': False, 'interval_min': 60, 'last_autolink_time': 0})
    disable = _load(DISABLE_PATH, [])
    def primary():
        return config['links'][0] if config.get('links') else None
    def update_primary(field, raw_value, is_url=False):
        p = primary()
        if not p:
            return _reply(f"Chưa có link nào — dùng `{prefix}atlk addlink` trước.", "r")
        value = _unesc(raw_value)
        if is_url and value and not value.startswith(('http://', 'https://', 'zalo://')):
            return _reply("URL không hợp lệ! Phải bắt đầu http://, https:// hoặc zalo:// (hoặc '_' để trống).", "r")
        p[field] = value
        config['links'][0] = p
        _save(CONFIG_PATH, config)
        _reply(f"✅ Đã cập nhật {field}: {value}", "gr")
    if cmd == 'addlink':
        rest = text.split(None, 2)
        rest = rest[2] if len(rest) > 2 else ""
        args = rest.split(' ', 5)
        if len(args) < 6:
            return _reply(f"Cần đủ 6 tham số!\nCách dùng: {prefix}atlk addlink <url> <title> <thumb> <domain> <desc> <tin_nhắn>", "r")
        linkUrl = args[0]
        if not linkUrl.startswith(('http://', 'https://', 'zalo://')):
            return _reply("URL link không hợp lệ! Bắt đầu bằng http://, https:// hoặc zalo://", "r")
        new_link = {
            'linkUrl': linkUrl, 'title': _unesc(args[1]), 'thumbnailUrl': _unesc(args[2]),
            'domainUrl': _unesc(args[3]), 'desc': _unesc(args[4]), 'message_text': _unesc(args[5]),
        }
        found = False
        for i, item in enumerate(config['links']):
            if item.get('linkUrl') == linkUrl:
                config['links'][i] = new_link
                found = True
                break
        if not found:
            config['links'].append(new_link)
        _save(CONFIG_PATH, config)
        return _reply(f"🔗 Đã {'cập nhật' if found else 'thêm'} link: {linkUrl}", "gr")
    if cmd == 'seturl':
        if len(parts) < 3:
            return _reply(f"Cách dùng: {prefix}atlk seturl <url_mới>", "r")
        return update_primary('linkUrl', parts[2], is_url=True)
    if cmd == 'settitle':
        if len(parts) < 3:
            return _reply(f"Cách dùng: {prefix}atlk settitle <tiêu_đề>", "r")
        return update_primary('title', ' '.join(parts[2:]))
    if cmd == 'setdesc':
        if len(parts) < 3:
            return _reply(f"Cách dùng: {prefix}atlk setdesc <mô_tả>", "r")
        return update_primary('desc', ' '.join(parts[2:]))
    if cmd == 'setdomain':
        if len(parts) < 3:
            return _reply(f"Cách dùng: {prefix}atlk setdomain <domain>", "r")
        return update_primary('domainUrl', ' '.join(parts[2:]))
    if cmd == 'setthumb':
        if len(parts) < 3:
            return _reply(f"Cách dùng: {prefix}atlk setthumb <url_ảnh>", "r")
        return update_primary('thumbnailUrl', parts[2], is_url=True)
    if cmd == 'removelink':
        if len(parts) < 3:
            return _reply(f"Cách dùng: {prefix}atlk removelink <link_url>", "r")
        before = len(config['links'])
        config['links'] = [l for l in config['links'] if l.get('linkUrl') != parts[2]]
        if len(config['links']) < before:
            _save(CONFIG_PATH, config)
            return _reply(f"🗑️ Đã xóa link: {parts[2]}", "gr")
        return _reply(f"Không tìm thấy link: {parts[2]}", "r")
    if cmd == 'listlinks':
        if not config['links']:
            return _reply("Chưa có link nào được cấu hình.")
        lines = ["📋 Danh sách link quảng cáo:"]
        for i, l in enumerate(config['links']):
            lines.append(f"{i+1}. {l.get('linkUrl', 'N/A')} — {l.get('title', '[Trống]')}")
        return _reply("\n".join(lines))
    if cmd == 'interval':
        if len(parts) < 3 or not parts[2].isdigit() or int(parts[2]) <= 0:
            return _reply(f"Cách dùng: {prefix}atlk interval <số phút nguyên dương>", "r")
        status['interval_min'] = int(parts[2])
        _save(STATUS_PATH, status)
        return _reply(f"⏰ Đã đặt khoảng thời gian: {parts[2]} phút!", "gr")
    if cmd == 'disable':
        gid = parts[2] if len(parts) >= 3 else thread_id
        if gid not in disable:
            disable.append(gid)
            _save(DISABLE_PATH, disable)
            return _reply(f"🚫 Đã tắt gửi link cho nhóm {gid}!", "gr")
        return _reply(f"Nhóm {gid} đã tắt từ trước.")
    if cmd == 'enable':
        gid = parts[2] if len(parts) >= 3 else thread_id
        if gid in disable:
            disable.remove(gid)
            _save(DISABLE_PATH, disable)
            return _reply(f"✅ Đã bật lại cho nhóm {gid}!", "gr")
        return _reply(f"Nhóm {gid} chưa từng bị tắt.")
    if cmd == 'on':
        if status.get('on'):
            return _reply("Tự động gửi link đã bật sẵn rồi!")
        status['on'] = True
        _save(STATUS_PATH, status)
        return _reply("🚀 Đã bật tự động gửi link!", "gr")
    if cmd == 'off':
        if not status.get('on'):
            return _reply("Tự động gửi link đã tắt sẵn rồi!")
        status['on'] = False
        _save(STATUS_PATH, status)
        return _reply("💤 Đã tắt tự động gửi link!", "gr")
    if cmd == 'info':
        try:
            groups = list(this.fetchAllGroups().gridVerMap.keys())
        except Exception:
            groups = []
        last_time = status.get('last_autolink_time', 0)
        if last_time > 0:
            dt = datetime.fromtimestamp(last_time)
            day = _DAY_MAP.get(dt.strftime("%A"), dt.strftime("%A"))
            last_str = dt.strftime(f"%H:%M:%S, {day}, ngày %d/%m/%Y")
        else:
            last_str = "Chưa có"
        info = (
            f"📊 Cấu hình autolink:\n"
            f"➜ Trạng thái: {'✅ Bật' if status.get('on') else '❌ Tắt'}\n"
            f"➜ Khoảng thời gian: {status.get('interval_min', 60)} phút\n"
            f"➜ Số link đã lưu: {len(config.get('links', []))}\n"
            f"➜ Số nhóm hiện tại: {len(groups)}\n"
            f"➜ Số nhóm bị tắt: {len(disable)}\n"
            f"➜ Lần gửi cuối: {last_str}"
        )
        p = primary()
        if p:
            info += f"\n\n🔗 Link chính: {p.get('linkUrl')}\n   Tiêu đề: {p.get('title', '[Trống]')}"
        return _reply(info)
    _reply(f"❌ Lệnh không hợp lệ: {cmd}\n\n{_help_text(prefix)}", "r")
dependencies = {
    "name":        "atlk",
    "permission":  0,
    "cooldown":    3,
    "description": "Tự động gửi link quảng cáo tới toàn bộ nhóm",
    "alias":       ["autolink"],
    "onLoad":      _on_load,
    "main":        AutolinkCommand,
}