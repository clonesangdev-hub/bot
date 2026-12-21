from app.core.index import *
import time
import threading
des = {
    'version': "1.2.0",
    'credits': "Tuann",
    'description': "Lấy UID + tên toàn bộ thành viên 1 nhóm qua link hoặc UID nhóm",
    'category': "Quản trị",
}
MAX_CHUNK = 1500
NAME_BATCH = 50
SEND_DELAY = 3
def _clean_mem_ver_list(memVerList):
    uids = []
    for x in (memVerList or []):
        try:
            uid = str(x).split("_")[0]
            if uid and uid not in uids:
                uids.append(uid)
        except Exception:
            pass
    return uids
def _resolve_group_id(self, raw):
    raw = raw.strip()
    if raw.isdigit():
        return raw, None
    if "zalo.me" in raw or raw.startswith("http"):
        try:
            info = self.checkGroup(raw)
        except Exception as e:
            return None, f"checkGroup lỗi: {type(e).__name__}: {e}"
        if not info or (hasattr(info, "get") and info.get("error_code")):
            err = info.get("error_message") if info else "Không rõ"
            return None, f"Không resolve được link nhóm: {err}"
        gid = info.get("groupId") or info.get("group_id") or info.get("gridId")
        if gid:
            return str(gid), None
        return None, f"Resolve link thành công nhưng không tìm thấy groupId trong response: {info!r}"
    return None, "Đầu vào không phải UID số cũng không phải link zalo.me hợp lệ"
def _get_group_members(self, group_id):
    try:
        gi = self.fetchGroupInfo(group_id)
    except Exception as e:
        return [], f"fetchGroupInfo lỗi: {type(e).__name__}: {e}"
    gridInfoMap = getattr(gi, "gridInfoMap", None) or {}
    info = gridInfoMap.get(group_id) or gridInfoMap.get(str(group_id)) or {}
    if not isinstance(info, dict):
        info = dict(info) if info else {}
    mem_ver_list = info.get("memVerList")
    uids = _clean_mem_ver_list(mem_ver_list)
    if not uids:
        return [], "fetchGroupInfo không trả về memVerList (nhóm không tồn tại hoặc bot không có quyền xem)"
    return uids, None
def _get_names(self, uids):
    name_map = {}
    for i in range(0, len(uids), NAME_BATCH):
        batch = uids[i:i + NAME_BATCH]
        try:
            info = self.fetchUserInfo(batch)
            profiles = dict(getattr(info, "changed_profiles", {}) or {})
            for uid, p in profiles.items():
                if isinstance(p, dict):
                    name = p.get("zName") or p.get("displayName") or p.get("name") or str(uid)
                else:
                    name = str(getattr(p, "zName", None) or getattr(p, "displayName", None) or uid)
                name_map[str(uid)] = str(name)
        except Exception as e:
            print(f"[gr] Lỗi lấy tên batch {i}-{i+len(batch)}: {type(e).__name__}: {e}")
    return {uid: name_map.get(uid, uid) for uid in uids}
def _get_recent_chatters(self, group_id):
    recent = []
    seen = set()
    try:
        rg = self.getRecentGroup(group_id)
        msgs = getattr(rg, "groupMsgs", None) or []
        for m in msgs:
            uid = m.get("ownerId") if hasattr(m, "get") else getattr(m, "ownerId", None)
            if uid is None:
                continue
            uid = str(uid)
            if uid not in seen:
                seen.add(uid)
                recent.append(uid)
    except Exception as e:
        print(f"[gr] Lỗi lấy thành viên chat gần đây (bỏ qua, không ưu tiên): {type(e).__name__}: {e}")
    return recent
def _prioritize_recent(uids, recent_uids):
    uid_set = set(uids)
    recent_set = set(recent_uids)
    head = [u for u in recent_uids if u in uid_set]
    tail = [u for u in uids if u not in recent_set]
    return head + tail
def _split_chunks(lines, size=MAX_CHUNK):
    chunks = []
    cur = ""
    for ln in lines:
        if len(cur) + len(ln) + 1 > size:
            chunks.append(cur)
            cur = ln
        else:
            cur = cur + "\n" + ln if cur else ln
    if cur:
        chunks.append(cur)
    return chunks or [""]
def handle_gr_command(self, message, data, userId, threadId, thread_type):
    raw = getattr(message, "text", "") or ""
    parts = raw.split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip():
        self.replyMessageStyle(f"Cú pháp: {self.prefix}gr <link nhóm | UID nhóm>", data, threadId, thread_type, color="yl", title="WARNING", userId=userId)
        return
    target = parts[1].strip()
    group_id, err = _resolve_group_id(self, target)
    if not group_id:
        self.replyMessageStyle(f"Không resolve được nhóm.\nChi tiết lỗi: {err}", data, threadId, thread_type, color="r", title="ERROR", userId=userId)
        return
    uids, err = _get_group_members(self, group_id)
    if not uids:
        self.replyMessageStyle(f"Không lấy được danh sách thành viên.\nChi tiết lỗi: {err}", data, threadId, thread_type, color="r", title="ERROR", userId=userId)
        return
    recent_uids = _get_recent_chatters(self, group_id)
    uids = _prioritize_recent(uids, recent_uids)
    names = _get_names(self, uids)
    lines = [f"📋 Danh sách thành viên nhóm {group_id} ({len(uids)} người, ưu tiên chat gần đây):"]
    for i, uid in enumerate(uids, start=1):
        tag = " 🟢" if uid in recent_uids else ""
        lines.append(f"{i}. {names.get(uid, uid)} — {uid}{tag}")
    chunks = _split_chunks(lines)
    total = len(chunks)
    def send_all():
        for i, chunk in enumerate(chunks, start=1):
            header = "" if total == 1 else f"(Phần {i}/{total})\n"
            try:
                self.send(Message(text=header + chunk), threadId, thread_type)
            except Exception as e:
                print(f"[gr] Gửi phần {i}/{total} lỗi: {e}")
            if i < total:
                time.sleep(SEND_DELAY)
    threading.Thread(target=send_all, daemon=True).start()
dependencies = {
    "name": "gr",
    "permission": 2,
    "cooldown": 5,
    "description": "Lấy UID + tên toàn bộ thành viên 1 nhóm qua link hoặc UID nhóm",
    "alias": ["gr"],
    "main": handle_gr_command,
}