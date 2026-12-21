import os
import json
import time
import threading
import requests
from pathlib import Path
from app.core.index import *
MESSAGE_DELAY   = 0.3
NETWORK_TIMEOUT = 10
rai_state     = {}
rai_all_state = {}
state_lock    = threading.Lock()
def _data_dir(bot_uid):
    d = Path(f"data/rai/{bot_uid}")
    d.mkdir(parents=True, exist_ok=True)
    return d
def _paths(bot_uid):
    d = _data_dir(bot_uid)
    return {
        "disbox": d / "disbox.json", "rai": d / "rai.txt", "card": d / "card.json",
        "time": d / "time.json", "image": d / "image.json", "video": d / "video.json",
    }
def _load_json(path, default):
    try:
        if path.exists():
            content = path.read_text(encoding="utf-8").strip()
            if content:
                return json.loads(content)
    except Exception:
        pass
    return default
def _save_json(path, data):
    try:
        path.write_text(json.dumps(data, indent=4, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass
def _load_disbox(uid):  return _load_json(_paths(uid)["disbox"], [])
def _save_disbox(uid, v): _save_json(_paths(uid)["disbox"], v)
def _load_card(uid):    return _load_json(_paths(uid)["card"], {})
def _save_card(uid, v):  _save_json(_paths(uid)["card"], v)
def _load_time(uid):    return _load_json(_paths(uid)["time"], {"time": 10})["time"]
def _save_time(uid, m):  _save_json(_paths(uid)["time"], {"time": m})
def _load_images(uid):  return _load_json(_paths(uid)["image"], [])
def _save_images(uid, v): _save_json(_paths(uid)["image"], v)
def _load_videos(uid):  return _load_json(_paths(uid)["video"], [])
def _save_videos(uid, v): _save_json(_paths(uid)["video"], v)
def _load_msg(uid):
    p = _paths(uid)["rai"]
    try:
        return p.read_text(encoding="utf-8").strip() if p.exists() else ""
    except Exception:
        return ""
def _save_msg(uid, text):
    try:
        _paths(uid)["rai"].write_text(text, encoding="utf-8")
    except Exception:
        pass
def _download(url, folder="data/rai/_tmp"):
    os.makedirs(folder, exist_ok=True)
    try:
        url = f"https://{url}" if not url.startswith(("http://", "https://")) else url
        res = requests.get(url, timeout=NETWORK_TIMEOUT)
        res.raise_for_status()
        path = f"{folder}/{int(time.time()*1000)}.jpg"
        with open(path, "wb") as f:
            f.write(res.content)
        return path
    except Exception:
        return None
def _broadcast_send_text(self, text, thread_id, thread_type):
    last_err = None
    for name in ("send", "sendMessage", "sendText"):
        fn = getattr(self, name, None)
        if not callable(fn):
            continue
        for build_arg in (lambda: Message(text=text), lambda: text):
            try:
                fn(build_arg(), thread_id, thread_type)
                return True
            except Exception as e:
                last_err = e
    logger.error(f"[RAI] Không gửi được tin TEXT tới {thread_id} (đã thử send/sendMessage/sendText): {last_err}")
    return False
def _send_content(self, bot_uid, thread_id, thread_type=None):
    if thread_type is None:
        thread_type = ThreadType.GROUP
    elif isinstance(thread_type, str):
        thread_type = ThreadType.GROUP if thread_type.upper() == "GROUP" else ThreadType.USER
    text        = _load_msg(bot_uid)
    card_data   = _load_card(bot_uid)
    image_links = _load_images(bot_uid)
    video_list  = _load_videos(bot_uid)
    try:
        for i, link in enumerate(image_links):
            local_path = _download(link)
            if not local_path:
                continue
            try:
                res = self._uploadImage(local_path, thread_id, thread_type)
                url = res.get("normalUrl") or res.get("hdUrl") if isinstance(res, dict) else res
                if url:
                    self.sendRemoteImage(
                        url, thread_id, thread_type,
                        message=Message(text=text if i == 0 else "") if (i == 0 and text) else None
                    )
                    if i == 0 and text:
                        text = None
                    time.sleep(MESSAGE_DELAY)
            finally:
                if os.path.exists(local_path):
                    os.remove(local_path)
        for video_data in video_list:
            video_url = video_data.get("normalUrl", "")
            if not video_url:
                continue
            try:
                requests.head(video_url, timeout=NETWORK_TIMEOUT, allow_redirects=True).raise_for_status()
                self.sendRemoteVideo(
                    video_url, video_data.get("thumb", video_url),
                    int(video_data.get("duration", 1000)), thread_id, thread_type,
                    width=video_data.get("width", 720), height=video_data.get("height", 720),
                )
                time.sleep(MESSAGE_DELAY)
            except Exception:
                continue
        if text:
            _broadcast_send_text(self, text, thread_id, thread_type)
            time.sleep(MESSAGE_DELAY)
        if card_data.get("uid") and card_data.get("content"):
            try:
                info = self.fetchUserInfo(card_data["uid"])
                profile = getattr(info, "changed_profiles", {}).get(str(card_data["uid"]), {})
                self.sendBusinessCard(
                    userId=card_data["uid"], qrCodeUrl=profile.get("avatar", ""),
                    phone=card_data["content"], thread_id=thread_id, thread_type=thread_type,
                )
                time.sleep(MESSAGE_DELAY)
            except Exception as e:
                logger.error(f"[RAI] Lỗi gửi danh thiếp: {e}")
        return True
    except Exception as e:
        logger.error(f"[RAI] Lỗi gửi tới nhóm {thread_id}: {e}")
        return False
def _has_content(bot_uid):
    return bool(_load_msg(bot_uid) or _load_card(bot_uid).get("uid")
                or _load_images(bot_uid) or _load_videos(bot_uid))
def _group_allowed(bot_uid, thread_id):
    wl = read_settings(bot_uid).get("groupWhitelist", {})
    if wl.get("enabled", True) and thread_id not in wl.get("groups", []):
        return False
    return True
def _rai_loop(self, bot_uid, thread_id):
    try:
        while rai_state.get(bot_uid, {}).get(thread_id, {}).get("running", False):
            if _has_content(bot_uid):
                _send_content(self, bot_uid, thread_id)
            time.sleep(_load_time(bot_uid) * 60)
    except Exception as e:
        logger.error(f"[RAI] Lỗi loop nhóm {thread_id}: {e}")
    finally:
        with state_lock:
            rai_state.get(bot_uid, {}).pop(thread_id, None)
def _rai_all_loop(self, bot_uid):
    try:
        while rai_all_state.get(bot_uid, {}).get("running", False):
            if not _has_content(bot_uid):
                time.sleep(_load_time(bot_uid) * 60)
                continue
            try:
                group_ids = list(self.fetchAllGroups().gridVerMap.keys())
            except Exception as e:
                logger.error(f"[RAI] Lỗi lấy danh sách nhóm: {e}")
                group_ids = []
            disbox = _load_disbox(bot_uid)
            for tid in group_ids:
                if (
                    tid not in disbox
                    and _group_allowed(bot_uid, tid)
                    and rai_all_state.get(bot_uid, {}).get("running", False)
                ):
                    _send_content(self, bot_uid, tid)
            time.sleep(_load_time(bot_uid) * 60)
    except Exception as e:
        logger.error(f"[RAI] Lỗi rai_all_loop: {e}")
    finally:
        with state_lock:
            rai_all_state.pop(bot_uid, None)
def _help_text(prefix):
    return (
        "《 HỆ THỐNG RẢI QUẢNG CÁO 》\n"
        f"➤ {prefix}rai on / off / all / status\n"
        f"➤ {prefix}rai disbox / undisbox\n"
        f"➤ {prefix}rai set <nội dung>\n"
        f"➤ {prefix}rai card set <uid> <nội dung> | card clear\n"
        f"➤ {prefix}rai image add|list|remove <số>|clear\n"
        f"➤ {prefix}rai video add|list|remove <số>|clear\n"
        f"➤ {prefix}rai time set <phút>\n"
        f"➤ {prefix}rai test [thread_id] — gửi thử 1 lần để kiểm tra"
    )
def RaiCommand(this, message, data, user_id, thread_id, thread_type):
    checkperm_fn = getattr(this, "checkperm", None)
    if not callable(checkperm_fn):
        return this.replyMessageStyle(
            "⚠️ Không tìm thấy hàm kiểm tra quyền (self.checkperm) trên bot — "
            "cần xác nhận lại tên hàm thật với framework, hiện đang CHẶN lệnh này để an toàn.",
            data, thread_id, thread_type, color="r", title="RẢI", userId=user_id)
    try:
        is_admin = checkperm_fn(2, user_id, thread_id)
    except Exception as e:
        logger.error(f"[RAI] checkperm lỗi: {e}")
        is_admin = False
    if not is_admin:
        return this.replyMessageStyle("🚫 Chỉ Admin Bot mới dùng được lệnh này!", data, thread_id, thread_type,
                                      color="r", title="RẢI", userId=user_id)
    bot_uid = str(getattr(this, "uid", None) or "bot")
    prefix  = getattr(this, "prefix", "/") or "/"
    with state_lock:
        rai_state.setdefault(bot_uid, {})
        rai_all_state.setdefault(bot_uid, {"running": False})
    def _reply(text, color="or"):
        this.replyMessageStyle(text, data, thread_id, thread_type, color=color, title="RẢI", userId=user_id)
    text  = (getattr(message, "text", None) or "").strip()
    parts = text.split(maxsplit=3)
    if len(parts) < 2:
        return _reply(_help_text(prefix))
    action = parts[1].lower()
    if action == "set" and len(parts) >= 3:
        content = " ".join(parts[2:])
        _save_msg(bot_uid, content)
        return _reply(f"✔️ Đã lưu nội dung: {content}", "gr")
    if action == "card":
        if len(parts) < 3:
            return _reply(f"Cú pháp: {prefix}rai card set <uid> <nội dung> hoặc {prefix}rai card clear", "r")
        sub = parts[2].lower()
        if sub == "clear":
            _save_card(bot_uid, {})
            return _reply("✔️ Đã xóa danh thiếp!", "gr")
        if sub == "set" and len(parts) >= 4:
            sub_parts = " ".join(parts[3:]).split(maxsplit=1)
            if len(sub_parts) >= 2 and sub_parts[0].strip().isdigit():
                _save_card(bot_uid, {"uid": sub_parts[0].strip(), "content": sub_parts[1].strip()})
                return _reply(f"✔️ Đã lưu danh thiếp: UID {sub_parts[0]}, Nội dung: {sub_parts[1]}", "gr")
        return _reply(f"Cú pháp: {prefix}rai card set <uid> <nội dung>", "r")
    if action == "image":
        if len(parts) < 3 or parts[2].lower() not in ("add", "clear", "list", "remove"):
            return _reply(f"Cú pháp: {prefix}rai image add <link> hoặc clear/list/remove <số>", "r")
        sub, image_links = parts[2].lower(), _load_images(bot_uid)
        if sub == "clear":
            _save_images(bot_uid, [])
            return _reply("✔️ Đã xóa tất cả ảnh!", "gr")
        if sub == "list":
            if not image_links:
                return _reply("Danh sách ảnh trống!")
            return _reply("📷 Danh sách ảnh:\n" + "\n".join(f"{i+1}. {l}" for i, l in enumerate(image_links)))
        if sub == "remove" and len(parts) >= 4:
            try:
                idx = int(parts[3]) - 1
                if 0 <= idx < len(image_links):
                    removed = image_links.pop(idx)
                    _save_images(bot_uid, image_links)
                    return _reply(f"✔️ Đã xóa ảnh số {idx+1}: {removed}", "gr")
                return _reply("Số thứ tự không hợp lệ!", "r")
            except ValueError:
                return _reply("Số thứ tự phải là số nguyên!", "r")
        if sub == "add" and len(parts) >= 4:
            url = parts[3].strip()
            if url not in image_links:
                image_links.append(url)
                _save_images(bot_uid, image_links)
                return _reply(f"✔️ Đã thêm ảnh: {url}", "gr")
            return _reply("Ảnh đã có trong danh sách!")
        return _reply(f"Cú pháp: {prefix}rai image add <link>", "r")
    if action == "video":
        if len(parts) < 3 or parts[2].lower() not in ("add", "clear", "list", "remove"):
            return _reply(f"Cú pháp: {prefix}rai video add <link> hoặc clear/list/remove <số>", "r")
        sub, video_list = parts[2].lower(), _load_videos(bot_uid)
        if sub == "clear":
            _save_videos(bot_uid, [])
            return _reply("✔️ Đã xóa tất cả video!", "gr")
        if sub == "list":
            if not video_list:
                return _reply("Danh sách video trống!")
            return _reply("🎥 Danh sách video:\n" + "\n".join(f"{i+1}. {v['normalUrl']}" for i, v in enumerate(video_list)))
        if sub == "remove" and len(parts) >= 4:
            try:
                idx = int(parts[3]) - 1
                if 0 <= idx < len(video_list):
                    removed = video_list.pop(idx)["normalUrl"]
                    _save_videos(bot_uid, video_list)
                    return _reply(f"✔️ Đã xóa video số {idx+1}: {removed}", "gr")
                return _reply("Số thứ tự không hợp lệ!", "r")
            except ValueError:
                return _reply("Số thứ tự phải là số nguyên!", "r")
        if sub == "add" and len(parts) >= 4:
            url = parts[3].strip()
            url = f"https://{url}" if not url.startswith(("http://", "https://")) else url
            if url not in [v["normalUrl"] for v in video_list]:
                video_list.append({"normalUrl": url, "thumb": url, "duration": 10000, "width": 720, "height": 720})
                _save_videos(bot_uid, video_list)
                return _reply(f"✔️ Đã thêm video: {url}", "gr")
            return _reply("Video đã có trong danh sách!")
        return _reply(f"Cú pháp: {prefix}rai video add <link>", "r")
    if action == "time" and len(parts) >= 4 and parts[2].lower() == "set":
        if parts[3].isdigit() and int(parts[3]) >= 1:
            _save_time(bot_uid, int(parts[3]))
            return _reply(f"✔️ Đã đặt thời gian rải: {parts[3]} phút", "gr")
        return _reply("Thời gian tối thiểu là 1 phút và phải là số nguyên!", "r")
    if action == "disbox":
        disbox = _load_disbox(bot_uid)
        if thread_id not in disbox:
            disbox.append(thread_id)
            _save_disbox(bot_uid, disbox)
            return _reply("✔️ Đã chặn rải ở nhóm này!", "gr")
        return _reply("Nhóm này đã bị chặn rải từ trước!")
    if action == "undisbox":
        disbox = _load_disbox(bot_uid)
        if thread_id in disbox:
            disbox.remove(thread_id)
            _save_disbox(bot_uid, disbox)
            return _reply("✔️ Đã bỏ chặn rải ở nhóm này!", "gr")
        return _reply("Nhóm này không nằm trong danh sách chặn!")
    if action == "status":
        msg_text, card_data = _load_msg(bot_uid), _load_card(bot_uid)
        status = (
            f"📊 Trạng thái rải:\n"
            f"• Nội dung: {msg_text or 'Chưa thiết lập'}\n"
            f"• Danh thiếp: {'✅ ' + card_data.get('uid', '') if card_data.get('uid') else '❌ Chưa thiết lập'}\n"
            f"• Ảnh: {len(_load_images(bot_uid))} | Video: {len(_load_videos(bot_uid))}\n"
            f"• Thời gian: {_load_time(bot_uid)} phút\n"
            f"• Rải nhóm này: {'✅ Bật' if rai_state.get(bot_uid, {}).get(thread_id, {}).get('running') else '❌ Tắt'}\n"
            f"• Rải ALL: {'✅ Bật' if rai_all_state.get(bot_uid, {}).get('running') else '❌ Tắt'}\n"
            f"• Nhóm bị chặn: {len(_load_disbox(bot_uid))}"
        )
        return _reply(status)
    if action == "on":
        if not _group_allowed(bot_uid, thread_id):
            return _reply(f"⛔ Nhóm này chưa được thêm vào whitelist ({prefix}chatgr add).", "r")
        if thread_id in _load_disbox(bot_uid):
            return _reply("⛔ Nhóm này đang bị chặn rải!", "r")
        if not _has_content(bot_uid):
            return _reply("Chưa có nội dung để rải! Dùng `rai set` / `rai image add` / `rai video add` trước.", "r")
        with state_lock:
            if rai_state[bot_uid].get(thread_id, {}).get("running"):
                return _reply("⛔ Rải đã bật trong nhóm này!", "r")
            rai_state[bot_uid][thread_id] = {"running": True}
        threading.Thread(target=_rai_loop, args=(this, bot_uid, thread_id), daemon=True).start()
        return _reply("✔️ Đã bật rải trong nhóm này!", "gr")
    if action == "all":
        if not _has_content(bot_uid):
            return _reply("Chưa có nội dung để rải!", "r")
        with state_lock:
            if rai_all_state[bot_uid].get("running"):
                return _reply("⛔ Rải ALL đã bật!", "r")
            rai_all_state[bot_uid]["running"] = True
        threading.Thread(target=_rai_all_loop, args=(this, bot_uid), daemon=True).start()
        return _reply("✔️ Đã bật rải TẤT CẢ nhóm!", "gr")
    if action == "off":
        with state_lock:
            if rai_all_state.get(bot_uid, {}).get("running"):
                rai_all_state[bot_uid]["running"] = False
                return _reply("✔️ Đã dừng rải ALL!", "gr")
            if rai_state.get(bot_uid, {}).get(thread_id, {}).get("running"):
                rai_state[bot_uid][thread_id]["running"] = False
                return _reply("✔️ Đã dừng rải trong nhóm này!", "gr")
        return _reply("Rải chưa được bật!", "r")
    if action == "test":
        target = parts[2].strip() if len(parts) >= 3 else thread_id
        if not _has_content(bot_uid):
            return _reply("Chưa có nội dung để test! Dùng `rai set` / `rai image add` trước.", "r")
        ok = _send_content(this, bot_uid, target, thread_type)
        return _reply(
            f"{'✔️ Gửi test THÀNH CÔNG' if ok else '❌ Gửi test THẤT BẠI'} tới nhóm {target}.\n"
            "Xem log console (tìm dòng bắt đầu bằng [RAI]) để biết chi tiết hàm nào lỗi nếu thất bại.",
            "gr" if ok else "r"
        )
    _reply(_help_text(prefix))
dependencies = {
    "name":        "rai",
    "permission":  0,
    "cooldown":    3,
    "description": "Rải nội dung quảng cáo (text/ảnh/video/danh thiếp) theo lịch",
    "alias":       ["rao"],
    "main":        RaiCommand,
}