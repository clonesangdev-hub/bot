from app.core.index import *
import os
import json
import time
import threading
from src.command.chat_bot.Scold import (
    get_user_name, get_all_members_in_group, notify, resolve_group_id,
    build_hidden_tag_suffix, get_quote_photo_url, download_image,
    TITLE_SUCCESS, TITLE_SUCCESS_COLOR, TITLE_WARNING, TITLE_WARNING_COLOR, TITLE_FAILED, TITLE_FAILED_COLOR,
)
des = {
    'version': "1.0.0",
    'credits': "PhamTai",
    'description': "Spimg - Gửi lặp (spam) 1 ảnh vào nhóm, upload 1 lần rồi gửi lại bằng URL nên rất nhanh.",
    'category': "Quản trị",
}
def _project_root():
    d = os.path.dirname(os.path.abspath(__file__))
    for _ in range(8):
        if os.path.exists(os.path.join(d, "main.py")) or os.path.exists(os.path.join(d, "start.sh")):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    return os.getcwd()
SPIMG_DIR = os.path.join(_project_root(), "modules", "spimg")
GALLERY_FILE = os.path.join(SPIMG_DIR, "gallery.json")
SETTINGS_FILE = os.path.join(SPIMG_DIR, "settings.json")
IMG_CACHE_DIR = os.path.join(SPIMG_DIR, "img_cache")
DEFAULT_DELAY_MS = 800
MENTION_BATCH = 30
active_spimg = {}
_lock = threading.Lock()
active_spimg_bursts = {}
TRIGGERS_FILE = os.path.join(SPIMG_DIR, "triggers.json")
def load_triggers():
    if os.path.exists(TRIGGERS_FILE):
        try:
            with open(TRIGGERS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []
def save_triggers(triggers):
    os.makedirs(SPIMG_DIR, exist_ok=True)
    with open(TRIGGERS_FILE, "w", encoding="utf-8") as f:
        json.dump(triggers, f, ensure_ascii=False, indent=2)
def _norm_trigger_text(s):
    return (s or "").strip().lower()
def load_gallery():
    if os.path.exists(GALLERY_FILE):
        try:
            with open(GALLERY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []
def save_gallery(gallery):
    os.makedirs(SPIMG_DIR, exist_ok=True)
    with open(GALLERY_FILE, "w", encoding="utf-8") as f:
        json.dump(gallery, f, ensure_ascii=False, indent=2)
def load_settings():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                s = json.load(f)
        except Exception:
            s = {}
    else:
        s = {}
    s.setdefault("delay_ms", DEFAULT_DELAY_MS)
    s.setdefault("active_index", -1)
    s.setdefault("tagall", False)
    return s
def save_settings(settings):
    os.makedirs(SPIMG_DIR, exist_ok=True)
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(settings, f, ensure_ascii=False, indent=2)
def _image_size(local_path):
    try:
        from PIL import Image
        with Image.open(local_path) as im:
            return im.size
    except Exception:
        return (0, 0)
def _upload_once(self, threadId, thread_type, local_path):
    try:
        res = self._uploadImage(local_path, threadId, thread_type)
        url = None
        if isinstance(res, dict):
            url = res.get("normalUrl") or res.get("hdUrl")
        elif isinstance(res, str) and res.startswith("http"):
            url = res
        if not url:
            return None, 0, 0
        w, h = _image_size(local_path)
        return url, w, h
    except Exception as e:
        print(f"[Spimg] Lỗi upload ảnh: {e}")
        return None, 0, 0
BURST_STAGGER_MS = 60
def _send_one(self, target_thread_id, target_thread_type, remote_url, w, h, cap_msg, cancel_flag):
    if cancel_flag.get("cancel"):
        return
    try:
        self.sendRemoteImage(remote_url, target_thread_id, target_thread_type, width=w, height=h, message=cap_msg, ttl=0)
    except Exception as e:
        print(f"[Spimg] Lỗi gửi ảnh song song ({target_thread_id}): {e}")
def _spawn_burst(self, target_thread_id, target_thread_type, img_entry, count,
                  notify_thread_id=None, notify_thread_type=None):
    local_path = img_entry["local_path"]
    caption = img_entry.get("caption", "")
    remote_url = img_entry.get("remote_url")
    w, h = img_entry.get("w", 0), img_entry.get("h", 0)
    if not remote_url:
        remote_url, w, h = _upload_once(self, target_thread_id, target_thread_type, local_path)
        if not remote_url:
            if notify_thread_id:
                notify(
                    self, notify_thread_id, notify_thread_type or target_thread_type,
                    "Upload ảnh thất bại, không thể bắn ảnh.",
                    title=TITLE_FAILED, title_color=TITLE_FAILED_COLOR,
                )
            return None
    cap_msg = Message(text=caption) if caption else None
    cancel_flag = {"cancel": False}
    with _lock:
        active_spimg_bursts.setdefault(str(target_thread_id), []).append(cancel_flag)
    def _runner():
        workers = []
        for _ in range(count):
            if cancel_flag.get("cancel"):
                break
            wt = threading.Thread(
                target=_send_one,
                args=(self, target_thread_id, target_thread_type, remote_url, w, h, cap_msg, cancel_flag),
                daemon=True,
            )
            workers.append(wt)
            wt.start()
            if BURST_STAGGER_MS:
                time.sleep(BURST_STAGGER_MS / 1000)
        for wt in workers:
            wt.join()
        with _lock:
            lst = active_spimg_bursts.get(str(target_thread_id))
            if lst and cancel_flag in lst:
                lst.remove(cancel_flag)
                if not lst:
                    active_spimg_bursts.pop(str(target_thread_id), None)
    t = threading.Thread(target=_runner, daemon=True)
    t.start()
    return t
def stop_spimg_bursts(thread_id):
    with _lock:
        lst = active_spimg_bursts.pop(str(thread_id), None)
    if not lst:
        return 0
    for flag in lst:
        flag["cancel"] = True
    return len(lst)
def spimg_check_trigger(self, message, threadId, thread_type):
    raw = (getattr(message, "text", "") or "").strip()
    if not raw:
        return
    text_norm = _norm_trigger_text(raw)
    triggers = load_triggers()
    if not triggers:
        return
    for trg in triggers:
        if _norm_trigger_text(trg.get("text")) == text_norm:
            settings = load_settings()
            gallery = load_gallery()
            active_idx = settings.get("active_index", -1)
            if not (0 <= active_idx < len(gallery)):
                return
            _spawn_burst(self, str(threadId), thread_type, gallery[active_idx], trg.get("count", 1))
            return
def stop_spimg(thread_id):
    with _lock:
        info = active_spimg.get(thread_id)
        if not info or not info.get("running"):
            return False
        info["running"] = False
        info["gen"] = info.get("gen", 0) + 1
    return True
def stop_all_spimg():
    count = 0
    with _lock:
        for tid, info in active_spimg.items():
            if info.get("running"):
                info["running"] = False
                info["gen"] = info.get("gen", 0) + 1
                count += 1
    return count
def start_spimg(self, target_thread_id, target_thread_type, img_entry, delay_ms, target_ids, target_names,
                 notify_thread_id=None, notify_thread_type=None):
    with _lock:
        prev = active_spimg.get(target_thread_id)
        gen = (prev.get("gen", 0) + 1) if prev else 0
        active_spimg[target_thread_id] = {
            "running": True, "gen": gen,
            "delay_ms": delay_ms, "target_ids": target_ids, "target_names": target_names,
        }
    t = threading.Thread(
        target=_spimg_loop,
        args=(self, target_thread_id, target_thread_type, img_entry, gen, notify_thread_id, notify_thread_type),
        daemon=True,
    )
    with _lock:
        active_spimg[target_thread_id]["thread"] = t
    t.start()
def _spimg_loop(self, target_thread_id, target_thread_type, img_entry, gen, notify_thread_id=None, notify_thread_type=None):
    fail_count = 0
    local_path = img_entry["local_path"]
    caption = img_entry.get("caption", "")
    remote_url = img_entry.get("remote_url")
    w, h = img_entry.get("w", 0), img_entry.get("h", 0)
    if not remote_url:
        remote_url, w, h = _upload_once(self, target_thread_id, target_thread_type, local_path)
        if not remote_url:
            if notify_thread_id:
                notify(
                    self, notify_thread_id, notify_thread_type or target_thread_type,
                    "Upload ảnh thất bại, không thể bắt đầu gửi lặp.",
                    title=TITLE_FAILED, title_color=TITLE_FAILED_COLOR,
                )
            stop_spimg(target_thread_id)
            return
    while True:
        with _lock:
            info = active_spimg.get(target_thread_id)
            if not info or not info.get("running") or info.get("gen") != gen:
                return
            delay_ms = info.get("delay_ms", DEFAULT_DELAY_MS)
            target_ids = list(info.get("target_ids") or [])
            target_names = list(info.get("target_names") or [])
        settings = load_settings()
        tagall = settings.get("tagall", False)
        hidden_ids = list(target_ids)
        if tagall:
            member_ids = get_all_members_in_group(self, target_thread_id)
            member_ids = [m for m in member_ids if m != str(self.uid)][:MENTION_BATCH]
            for m in member_ids:
                if m not in hidden_ids:
                    hidden_ids.append(m)
        cap_text, hidden_mentions = build_hidden_tag_suffix(caption or "", hidden_ids)
        cap_mention_field = None
        if hidden_mentions:
            cap_mention_field = MultiMention(hidden_mentions) if len(hidden_mentions) > 1 else hidden_mentions[0]
        cap_msg = Message(text=cap_text, mention=cap_mention_field) if (cap_text or cap_mention_field) else None
        try:
            self.sendRemoteImage(remote_url, target_thread_id, target_thread_type, width=w, height=h, message=cap_msg, ttl=0)
            fail_count = 0
        except Exception as e:
            print(f"[Spimg] Lỗi gửi ảnh ({target_thread_id}): {e}")
            fail_count += 1
            if fail_count == 3 and notify_thread_id:
                notify(
                    self, notify_thread_id, notify_thread_type or target_thread_type,
                    f"Spimg tại nhóm {target_thread_id} đang gửi liên tục thất bại: {e}\n"
                    f"Có thể URL ảnh đã hết hạn hoặc bot không còn quyền gửi tin.",
                    title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR,
                )
                remote_url, w, h = _upload_once(self, target_thread_id, target_thread_type, local_path)
                if not remote_url:
                    stop_spimg(target_thread_id)
                    return
        time.sleep(delay_ms / 1000)
def handle_spimg_command(self, message, data, userId, threadId, thread_type):
    raw = getattr(message, "text", "") or ""
    parts = raw.split()
    settings = load_settings()
    gallery = load_gallery()
    if len(parts) < 2:
        with _lock:
            info = active_spimg.get(str(threadId))
            running_here = bool(info and info.get("running"))
        active_idx = settings.get("active_index", -1)
        has_active = 0 <= active_idx < len(gallery)
        img_status = f"da chon #{active_idx + 1}" if has_active else "chua co"
        noidung_status = (gallery[active_idx].get("caption") or "khong co") if has_active else "chua chon"
        p = self.prefix
        with _lock:
            bursts_here = len(active_spimg_bursts.get(str(threadId), []))
        triggers = load_triggers()
        text = f"""[SPIMG]
Trang thai      : {'dang bat' if running_here else 'da tat'}
Luong ban rieng : {bursts_here}
Tu khoa da dang ky : {len(triggers)}
Anh        : {img_status}
Noi dung   : {noidung_status}
---
{p}spimg setimg <link/reply anh>
{p}spimg noidung         -> xem ds
{p}spimg noidung <so>    -> chon file
{p}spimg delimg
{p}spimg on [@tag]       -> gửi lặp vô hạn tới khi off
{p}spimg on <so>         -> gửi lặp có giới hạn <so> lần rồi tự dừng
{p}spimg <so>            -> bắn ngay 1 luồng <so> ảnh (gọi nhiều lần = nhiều luồng song song)
{p}spimg off             -> dừng vòng lặp + mọi luồng bắn riêng tại nhóm này
{p}spimg z <so> <chu>    -> nhóm NÀO gõ đúng <chu> là tự gửi <so> ảnh vào đó
{p}spimg zlist / zdel <so>
{p}spimg delay <ms>      -> hiện tại {settings['delay_ms']}ms
{p}spimg stopall"""
        notify(self, threadId, thread_type, text, title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    sub = parts[1].lower()
    if sub == "setimg":
        rest = parts[2:]
        typed_caption = " ".join(rest).strip()
        photo_url = get_quote_photo_url(data)
        img_link = None
        if not photo_url and rest and rest[0].startswith(("http://", "https://")):
            img_link = rest[0]
            typed_caption = " ".join(rest[1:]).strip()
        src_url = photo_url or img_link
        if not src_url:
            notify(self, threadId, thread_type, "Vui lòng reply 1 tin ảnh hoặc dán link ảnh. Ví dụ: {}spimg setimg <link>".format(self.prefix), title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        local_path = download_image(src_url, IMG_CACHE_DIR)
        if not local_path:
            notify(self, threadId, thread_type, "Tải ảnh thất bại, thử lại sau.", title=TITLE_FAILED, title_color=TITLE_FAILED_COLOR)
            return
        remote_url, w, h = _upload_once(self, threadId, thread_type, local_path)
        if not remote_url:
            notify(self, threadId, thread_type, "Upload ảnh thất bại, thử lại sau.", title=TITLE_FAILED, title_color=TITLE_FAILED_COLOR)
            return
        gallery.append({"local_path": local_path, "caption": typed_caption, "remote_url": remote_url, "w": w, "h": h})
        save_gallery(gallery)
        settings["active_index"] = len(gallery) - 1
        save_settings(settings)
        notify(self, threadId, thread_type, f"Đã thêm + chọn ảnh #{len(gallery)}{f' (chữ: {typed_caption})' if typed_caption else ''}.", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
        return
    if sub == "noidung":
        if len(parts) >= 3 and parts[2].isdigit():
            idx = int(parts[2]) - 1
            if idx < 0 or idx >= len(gallery):
                notify(self, threadId, thread_type, "Số không hợp lệ. Gõ 'spimg noidung' để xem danh sách.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
                return
            settings["active_index"] = idx
            save_settings(settings)
            if len(parts) >= 4:
                new_caption = " ".join(parts[3:]).strip()
                gallery[idx]["caption"] = new_caption
                save_gallery(gallery)
                cap_show = new_caption or "(không chữ)"
                notify(self, threadId, thread_type, f"Đã chọn ảnh #{idx + 1} và đặt nội dung: {cap_show}", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
                return
            cap = gallery[idx].get("caption") or "(không chữ)"
            notify(self, threadId, thread_type, f"Đã chọn ảnh #{idx + 1} — {cap}", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
            return
        if not gallery:
            notify(self, threadId, thread_type, "Chưa có ảnh nào. Dùng 'spimg setimg <link/reply ảnh>' để thêm.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        active_idx = settings.get("active_index", -1)
        lines = []
        for i, g in enumerate(gallery):
            mark = " (đang chọn)" if i == active_idx else ""
            cap = g.get("caption") or "(không chữ)"
            lines.append(f"   {i + 1}. {cap}{mark}")
        notify(self, threadId, thread_type, f"Danh sách ảnh ({len(gallery)}):\n" + "\n".join(lines), title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    if sub == "delimg":
        active_idx = settings.get("active_index", -1)
        target_idx = active_idx
        if len(parts) >= 3 and parts[2].isdigit():
            target_idx = int(parts[2]) - 1
        if target_idx < 0 or target_idx >= len(gallery):
            notify(self, threadId, thread_type, "Chưa chọn ảnh nào để xoá. Dùng 'spimg noidung <số>' để chọn trước, hoặc 'spimg delimg <số>'.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        removed = gallery.pop(target_idx)
        try:
            if removed.get("local_path") and os.path.exists(removed["local_path"]):
                os.remove(removed["local_path"])
        except Exception:
            pass
        save_gallery(gallery)
        if settings.get("active_index", -1) >= len(gallery):
            settings["active_index"] = len(gallery) - 1
        save_settings(settings)
        notify(self, threadId, thread_type, "Đã xoá ảnh.", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
        return
    if sub == "delay":
        if len(parts) < 3:
            notify(self, threadId, thread_type, f"Cú pháp: spimg delay <ms>. Hiện tại: {settings['delay_ms']}ms", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        try:
            val = int(parts[2])
            if val < 200:
                notify(self, threadId, thread_type, "Delay tối thiểu 200ms (để tránh bị Zalo khoá spam).", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
                return
            settings["delay_ms"] = val
            save_settings(settings)
            notify(self, threadId, thread_type, f"Đã đặt delay: {val}ms.", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
        except ValueError:
            notify(self, threadId, thread_type, "Giá trị delay không hợp lệ.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    if sub == "stopall":
        count = stop_all_spimg()
        notify(self, threadId, thread_type, f"Đã tắt {count} spimg đang chạy." if count else "Không có spimg nào đang chạy.", title=TITLE_SUCCESS if count else TITLE_WARNING, title_color=TITLE_SUCCESS_COLOR if count else TITLE_WARNING_COLOR)
        return
    if sub == "off":
        ok = stop_spimg(str(threadId))
        n_burst = stop_spimg_bursts(str(threadId))
        did_something = ok or n_burst
        msg = []
        if ok:
            msg.append("đã tắt vòng lặp")
        if n_burst:
            msg.append(f"đã dừng {n_burst} luồng bắn riêng")
        text = (", ".join(msg) + " tại nhóm này.") if did_something else "Nhóm này hiện không có spimg nào đang chạy."
        notify(self, threadId, thread_type, text.capitalize(), title=TITLE_SUCCESS if did_something else TITLE_WARNING, title_color=TITLE_SUCCESS_COLOR if did_something else TITLE_WARNING_COLOR)
        return
    if sub == "zlist":
        triggers = load_triggers()
        if not triggers:
            notify(self, threadId, thread_type, "Chưa có từ khoá kích hoạt nào.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        lines = [f"   {i + 1}. \"{t.get('text')}\" -> gửi {t.get('count')} ảnh" for i, t in enumerate(triggers)]
        notify(self, threadId, thread_type, f"Từ khoá kích hoạt ({len(triggers)}):\n" + "\n".join(lines), title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    if sub == "zdel":
        if len(parts) < 3 or not parts[2].isdigit():
            notify(self, threadId, thread_type, "Cú pháp: spimg zdel <số>. Xem số bằng 'spimg zlist'.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        idx = int(parts[2]) - 1
        triggers = load_triggers()
        if idx < 0 or idx >= len(triggers):
            notify(self, threadId, thread_type, "Số không hợp lệ.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        removed = triggers.pop(idx)
        save_triggers(triggers)
        notify(self, threadId, thread_type, f"Đã xoá từ khoá \"{removed.get('text')}\".", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
        return
    if sub == "z":
        if len(parts) < 4 or not parts[2].isdigit():
            notify(self, threadId, thread_type, "Cú pháp: spimg z <số> <nội dung>. Ví dụ: spimg z 10 hi", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        count = int(parts[2])
        if count < 1:
            notify(self, threadId, thread_type, "Số lần phải >= 1.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        content = " ".join(parts[3:]).strip()
        if not content:
            notify(self, threadId, thread_type, "Cú pháp: spimg z <số> <nội dung>. Ví dụ: spimg z 10 hi", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        active_idx = settings.get("active_index", -1)
        if active_idx < 0 or active_idx >= len(gallery):
            notify(self, threadId, thread_type, "Chưa chọn ảnh nào. Dùng 'spimg setimg <link/reply ảnh>' trước.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        triggers = load_triggers()
        for t in triggers:
            if _norm_trigger_text(t.get("text")) == _norm_trigger_text(content):
                t["count"] = count
                save_triggers(triggers)
                notify(self, threadId, thread_type, f"OK — đã cập nhật từ khoá \"{content}\": gửi {count} ảnh khi có nhóm gõ đúng chữ này.", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
                return
        triggers.append({"text": content, "count": count, "created_by": str(userId), "created_thread": str(threadId)})
        save_triggers(triggers)
        notify(self, threadId, thread_type, f"OK — đã đăng ký: hễ nhóm nào gõ đúng \"{content}\" là tự gửi {count} ảnh vào nhóm đó.", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
        return
    if sub == "on":
        if thread_type != ThreadType.GROUP:
            notify(self, threadId, thread_type, "Spimg chỉ hoạt động trong NHÓM, không dùng được ở chat riêng.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        active_idx = settings.get("active_index", -1)
        if active_idx < 0 or active_idx >= len(gallery):
            notify(self, threadId, thread_type, "Chưa chọn ảnh nào. Dùng 'spimg setimg <link/reply ảnh>' trước.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        if len(parts) >= 3 and parts[2].isdigit():
            count = int(parts[2])
            if count < 1:
                notify(self, threadId, thread_type, "Số lần phải >= 1.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
                return
            _spawn_burst(self, str(threadId), thread_type, gallery[active_idx], count,
                         notify_thread_id=str(threadId), notify_thread_type=thread_type)
            with _lock:
                running_now = len(active_spimg_bursts.get(str(threadId), []))
            notify(self, threadId, thread_type, f"Đã bắn luồng gửi {count} ảnh vào nhóm này (đang có {running_now} luồng chạy song song).", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
            return
        tagged_ids = extractUids(data)
        tagged_names = [get_user_name(self, uid) for uid in tagged_ids]
        start_spimg(
            self, str(threadId), thread_type, gallery[active_idx],
            delay_ms=settings["delay_ms"], target_ids=tagged_ids, target_names=tagged_names,
            notify_thread_id=str(threadId), notify_thread_type=thread_type,
        )
        notify(self, threadId, thread_type, f"Đã bật spimg ảnh #{active_idx + 1} tại nhóm này (delay {settings['delay_ms']}ms).", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
        return
    if sub.isdigit():
        count = int(sub)
        if count < 1:
            notify(self, threadId, thread_type, "Số lần phải >= 1.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        active_idx = settings.get("active_index", -1)
        if active_idx < 0 or active_idx >= len(gallery):
            notify(self, threadId, thread_type, "Chưa chọn ảnh nào. Dùng 'spimg setimg <link/reply ảnh>' trước.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        _spawn_burst(self, str(threadId), thread_type, gallery[active_idx], count,
                     notify_thread_id=str(threadId), notify_thread_type=thread_type)
        with _lock:
            running_now = len(active_spimg_bursts.get(str(threadId), []))
        notify(self, threadId, thread_type, f"Đã bắn luồng gửi {count} ảnh vào nhóm này (đang có {running_now} luồng chạy song song).", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
        return
    notify(self, threadId, thread_type, "Lệnh không hợp lệ. Gõ {}spimg để xem hướng dẫn.".format(self.prefix), title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
dependencies = {
    "name": "spimg",
    "permission": PermissionLevel.BOT_ADMIN.value,
    "cooldown": 4,
    "description": "Gửi lặp (spam) 1 ảnh vào nhóm hiện tại, hỗ trợ tag ẩn, upload 1 lần nên gửi rất nhanh. "
                    "Có thêm bắn nhanh N ảnh nhiều luồng song song + đăng ký từ khoá kích hoạt gửi ảnh ở mọi nhóm.",
    "alias": ["spimg"],
    "main": handle_spimg_command,
}