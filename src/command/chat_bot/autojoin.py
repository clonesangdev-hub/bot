import os
import re
import json
import time
import threading
import requests
from app.core.index import *
SETTINGS_PATH = "data/config/autojoin_settings.json"
_lock = threading.Lock()
_ERROR_MSG = {
    0: "Đã tham gia nhóm thành công!",
    240: "Đã gửi yêu cầu tham gia, chờ duyệt.",
    178: "Bot đã là thành viên của nhóm này.",
    227: "Link nhóm không tồn tại.",
    175: "Bot bị chặn trong nhóm này.",
    1003: "Nhóm đã đầy thành viên.",
    1004: "Giới hạn thành viên nhóm.",
    1022: "Yêu cầu tham gia đã được gửi trước đó.",
}
def _load():
    with _lock:
        if not os.path.exists(SETTINGS_PATH):
            return {}
        try:
            with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
def _save(data):
    with _lock:
        os.makedirs(os.path.dirname(SETTINGS_PATH), exist_ok=True)
        with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
def _cleanup_invalid_groups(self):
    try:
        all_groups = {str(g) for g in self.fetchAllGroups().gridVerMap.keys()}
        settings = _load()
        removed = [g for g in settings if g not in all_groups]
        for g in removed:
            del settings[g]
        if removed:
            _save(settings)
            logger.info(f"[AUTOJOIN] Đã dọn {len(removed)} nhóm không còn tồn tại")
    except Exception as e:
        logger.error(f"[AUTOJOIN] Lỗi dọn dẹp: {e}")
def _register_new_group(group_id):
    group_id = str(group_id)
    settings = _load()
    if group_id in settings:
        return
    all_off = all(not v for v in settings.values()) if settings else True
    settings[group_id] = not all_off
    _save(settings)
def _check_new_groups(self):
    try:
        for group_id in self.fetchAllGroups().gridVerMap.keys():
            if str(group_id) not in _load():
                _register_new_group(group_id)
    except Exception as e:
        logger.error(f"[AUTOJOIN] Lỗi kiểm tra nhóm mới: {e}")
def _periodic_check_loop(self):
    while True:
        try:
            _check_new_groups(self)
        except Exception as e:
            logger.error(f"[AUTOJOIN] Lỗi kiểm tra định kỳ: {e}")
        time.sleep(300)
def _on_load(self):
    if getattr(self, "_autojoinStarted", False):
        return
    self._autojoinStarted = True
    _cleanup_invalid_groups(self)
    _check_new_groups(self)
    threading.Thread(target=_periodic_check_loop, args=(self,), daemon=True).start()
def _validate_group_link(link):
    m = re.search(r"https://zalo\.me/(g/)?(\S+)", link)
    if not m:
        return None
    code = m.group(2).strip()
    return code, f"https://zalo.me/g/{code}"
def _group_link_reachable(link):
    try:
        return requests.get(link, timeout=5).status_code == 200
    except requests.RequestException as e:
        logger.error(f"[AUTOJOIN] Lỗi kiểm tra link nhóm: {e}")
        return False
def _utf16_len(s: str) -> int:
    return len(s.encode("utf-16-le")) // 2
def _welcome_new_group(self, group_id):
    try:
        info = self.fetchGroupInfo(group_id)
        g = getattr(info, "gridInfoMap", {}).get(str(group_id), {})
        admins = list(g.get("adminIds") or [])
        creator = g.get("creatorId")
        if creator and creator not in admins:
            admins.append(creator)
        admins = list(dict.fromkeys(str(a) for a in admins))
        text = "Em là bot, xin chào các admin ạ"
        if not admins:
            self.send(Message(text=text), group_id, ThreadType.GROUP)
            return
        mentions = []
        offset = _utf16_len(text) + 1
        for uid in admins:
            try:
                name = self.userName(uid)
            except Exception:
                name = str(uid)
            tag = f"@{name}"
            mentions.append(Mention(uid, length=_utf16_len(tag), offset=offset, auto_format=False))
            text += " " + tag
            offset += _utf16_len(tag) + 1
        self.send(Message(text=text, mention=MultiMention(mentions)), group_id, ThreadType.GROUP)
    except Exception as e:
        logger.error(f"[AUTOJOIN] Lỗi gửi tin chào: {e}")
def _parse_error_code(exc: Exception):
    m = re.search(r"Error #(\d+)", str(exc))
    return int(m.group(1)) if m else -1
def _try_join_group(self, group_link):
    result = _validate_group_link(group_link)
    if not result:
        return
    code, std_link = result
    if not _group_link_reachable(std_link):
        return
    try:
        before_ids = {str(g) for g in self.fetchAllGroups().gridVerMap.keys()}
    except Exception:
        before_ids = set()
    try:
        self.joinGroup(std_link)
    except Exception as e:
        error_code = _parse_error_code(e)
        logger.info(f"[AUTOJOIN] {group_link}: {_ERROR_MSG.get(error_code, f'Lỗi {error_code}')}")
        return
    logger.info(f"[AUTOJOIN] {group_link}: {_ERROR_MSG.get(0)}")
    try:
        after_ids = {str(g) for g in self.fetchAllGroups().gridVerMap.keys()}
        for gid in after_ids - before_ids:
            _register_new_group(gid)
            _welcome_new_group(self, gid)
    except Exception as e:
        logger.error(f"[AUTOJOIN] Lỗi cập nhật danh sách nhóm sau khi join: {e}")
def AutoJoinReply(self, message_obj, data, user_id, thread_id, thread_type):
    settings = _load()
    if not settings.get(str(thread_id)):
        return
    text = getattr(message_obj, "text", "") or ""
    m = re.search(r"https://zalo\.me/\S+", text)
    if not m:
        return
    threading.Thread(target=_try_join_group, args=(self, m.group(0).strip()), daemon=True).start()
def AutoJoinCommand(this, message, data, user_id, thread_id, thread_type):
    text  = (getattr(message, "text", None) or "").strip()
    parts = text.split()
    if len(parts) < 2:
        return this.replyMessageStyle(f"Cách dùng: {this.prefix}autojoin <on/off>", data, thread_id, thread_type,
                                      color="or", title="AUTOJOIN", userId=user_id)
    action = parts[1].lower()
    if action not in ("on", "off"):
        return this.replyMessageStyle("Lệnh không hợp lệ. Dùng 'on' hoặc 'off'.", data, thread_id, thread_type,
                                      color="r", title="AUTOJOIN", userId=user_id)
    try:
        all_groups = list(this.fetchAllGroups().gridVerMap.keys())
    except Exception as e:
        return this.replyMessageStyle(f"Lỗi khi lấy danh sách nhóm: {e}", data, thread_id, thread_type,
                                      color="r", title="AUTOJOIN", userId=user_id)
    settings = _load()
    for gid in all_groups:
        settings[str(gid)] = (action == "on")
    _save(settings)
    trang_thai = "bật" if action == "on" else "tắt"
    this.replyMessageStyle(f"✅ Đã {trang_thai} tự động tham gia nhóm cho {len(all_groups)} nhóm.",
                           data, thread_id, thread_type, color="gr", title="AUTOJOIN", userId=user_id)
dependencies = {
    "name":        "autojoin",
    "permission":  4,
    "cooldown":    3,
    "description": "Tự động tham gia nhóm Zalo khi thấy link nhóm trong chat",
    "alias":       [],
    "onLoad":      _on_load,
    "main":        AutoJoinCommand,
}