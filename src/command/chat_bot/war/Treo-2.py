from app.core.index import *
from app.core.compat_forward import sendMessageForward
import os
import json
import time
import random as _random
import threading
import re
from src.command.chat_bot.Scold import (
    get_list_files, load_ngon, save_ngon, get_user_name, get_all_members_in_group, _utf16_len,
    notify, _extract_quote_text, DEFAULT_NGON_FILE, resolve_group_id, build_hidden_tag_suffix,
    encode_image_entry, decode_image_entry, get_quote_photo_url, download_image,
)
try:
    from src.command.chat_bot.Scold import (
        TITLE_SUCCESS, TITLE_SUCCESS_COLOR, TITLE_WARNING, TITLE_WARNING_COLOR, TITLE_FAILED, TITLE_FAILED_COLOR,
    )
except ImportError:
    try:
        from style import (
            TITLE_SUCCESS, TITLE_SUCCESS_COLOR, TITLE_WARNING, TITLE_WARNING_COLOR, TITLE_FAILED, TITLE_FAILED_COLOR,
        )
    except ImportError:
        TITLE_SUCCESS, TITLE_SUCCESS_COLOR = "SUCCESS", "#15a85f"
        TITLE_WARNING, TITLE_WARNING_COLOR = "WARNING", "#f7b503"
        TITLE_FAILED, TITLE_FAILED_COLOR = "FAILED", "#db342e"
des = {
    'version': "1.0.0",
    'credits': "ductien",
    'description': "Treo (gửi lặp) nội dung từ kho scold vào nhóm hiện tại/nhóm theo link, hỗ trợ tag, chỉnh delay/size/màu.",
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
TREO_DIR = os.path.join(_project_root(), "modules", "treo")
SETTINGS_FILE = os.path.join(TREO_DIR, "settings.json")
IMG_CACHE_DIR = os.path.join(TREO_DIR, "img_cache")
DEFAULT_DELAY_MS = 3000
DEFAULT_FONT_SIZE = 50
DEFAULT_COLOR_MODE = "random"
COLOR_MAP = {
    "1": "#db342e",
    "2": "#f7b503",
    "3": "#15a85f",
    "4": "#f27806",
    "random": "random",
}
active_treo = {}
_lock = threading.Lock()
MAX_PICK_MEMBERS = 50
_pending_picks = {}
_saved_picks = {}
_pick_lock = threading.Lock()
def _onLoad(this):
    if getattr(this, "_treo_hooked_onMessage", False):
        return
    this._treo_hooked_onMessage = True
    original_onMessage = this.onMessage
    def _patched_onMessage(mid, userId, message, data, threadId, type):
        try:
            _maybe_consume_pick(this, userId, message, threadId, type)
        except Exception as e:
            print(f"[Treo] Lỗi xử lý lựa chọn tag: {e}")
        return original_onMessage(mid, userId, message, data, threadId, type)
    this.onMessage = _patched_onMessage
def _maybe_consume_pick(self, userId, message, threadId, type):
    key = (str(threadId), str(userId))
    with _pick_lock:
        pending = _pending_picks.get(key)
    if not pending:
        return
    text = (getattr(message, "text", "") or "").strip()
    if not text:
        return
    if text.lower() in ("huỷ", "huy", "hủy", "cancel"):
        with _pick_lock:
            _pending_picks.pop(key, None)
        notify(self, threadId, type, "Đã huỷ chọn người tag.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    if not re.fullmatch(r"[\d,\s]+", text):
        return
    indices = sorted(set(int(x) for x in re.findall(r"\d+", text)))
    members = pending["members"]
    chosen = [members[i - 1] for i in indices if 1 <= i <= len(members)]
    if not chosen:
        notify(self, threadId, type, "Không có số thứ tự nào hợp lệ. Nhắn lại (vd: 1,2,3) hoặc 'huỷ'.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    target_thread_id = pending["target_thread_id"]
    ids = [uid for uid, _ in chosen]
    names = [name for _, name in chosen]
    with _pick_lock:
        _saved_picks[target_thread_id] = {"ids": ids, "names": names}
        _pending_picks.pop(key, None)
    notify(self, threadId, type, f"Đã chọn {len(chosen)} người để tag ẩn: {', '.join(names)}\nGõ lệnh treo <số> {pending.get('link') or ''} on để bắt đầu.".strip(), title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
def load_settings():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return {
                    "delay_ms": data.get("delay_ms", DEFAULT_DELAY_MS),
                    "font_size": data.get("font_size", DEFAULT_FONT_SIZE),
                    "color_mode": data.get("color_mode", DEFAULT_COLOR_MODE),
                    "tagall": data.get("tagall", False),
                    "forward_mode": data.get("forward_mode", True),
                }
        except Exception:
            pass
    return {"delay_ms": DEFAULT_DELAY_MS, "font_size": DEFAULT_FONT_SIZE, "color_mode": DEFAULT_COLOR_MODE, "tagall": False, "forward_mode": True}
def save_settings(settings):
    os.makedirs(TREO_DIR, exist_ok=True)
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=4, ensure_ascii=False)
def get_random_color():
    return _random.choice(["#db342e", "#f7b503", "#15a85f", "#f27806"])
def get_color(color_mode):
    if color_mode == "random":
        return get_random_color()
    return COLOR_MAP.get(str(color_mode), get_random_color())
def _utf16_len_safe(text):
    if not text:
        return 0
    try:
        return _utf16_len(text)
    except Exception:
        return len(text)
def _normalize_newlines(text):
    if not text:
        return text
    return text.replace("\r\n", "\n").replace("\r", "\n")
def _build_message(noidung, target_ids, target_names, color_mode, font_size):
    noidung = _normalize_newlines(noidung.strip())
    color = get_color(color_mode)
    mention_objs = []
    if target_ids and target_names:
        mention_texts = [f"@{name}" for name in target_names]
        full_text = " ".join(mention_texts) + f" {noidung}"
        cursor = 0
        for uid, name in zip(target_ids, target_names):
            tag = f"@{name}"
            mention_objs.append(Mention(uid, length=_utf16_len_safe(tag), offset=cursor, auto_format=False))
            cursor += _utf16_len_safe(tag) + 1
    else:
        full_text = noidung
    style_len = _utf16_len_safe(full_text)
    styles = [
        MessageStyle(offset=0, length=style_len, style="color", color=color, auto_format=False),
        MessageStyle(offset=0, length=style_len, style="bold", auto_format=False),
        MessageStyle(offset=0, length=style_len, style="font", size=font_size, auto_format=False),
    ]
    return full_text, mention_objs, styles
def _build_forward_text(noidung, target_names):
    noidung = _normalize_newlines(noidung.strip())
    if target_names:
        tag_text = " ".join(f"@{name}" for name in target_names)
        return f"{tag_text} {noidung}"
    return noidung
def _build_tagall_neg1_mention(full_text):
    n = _utf16_len_safe(full_text)
    if n <= 0:
        return None
    return Mention("-1", length=n, offset=0, type=1, auto_format=False)
def _treo_loop(self, target_thread_id, target_thread_type, file_name, gen, notify_thread_id=None, notify_thread_type=None):
    fail_count = 0
    is_first_send = [True]
    def _report_fail(e):
        nonlocal fail_count
        fail_count += 1
        if fail_count == 3 and notify_thread_id:
            notify(
                self, notify_thread_id, notify_thread_type or target_thread_type,
                f"Treo tại nhóm {target_thread_id} đang gửi liên tục thất bại: {e}\n"
                f"Có thể do nhóm chặn nội dung (qr/link) hoặc bot không còn quyền gửi tin.",
                title="Cảnh báo", title_color="#f27806",
            )
    while True:
        with _lock:
            info = active_treo.get(target_thread_id)
            if not info or not info.get("running") or info.get("gen") != gen:
                return
            delay_ms = info.get("delay_ms", DEFAULT_DELAY_MS)
            font_size = info.get("font_size", DEFAULT_FONT_SIZE)
            color_mode = info.get("color_mode", DEFAULT_COLOR_MODE)
            target_ids = list(info.get("target_ids") or [])
            target_names = list(info.get("target_names") or [])
        ngon_list = load_ngon(file_name)
        if not ngon_list:
            stop_treo(target_thread_id)
            return
        for noidung in ngon_list:
            with _lock:
                info = active_treo.get(target_thread_id)
                if not info or not info.get("running") or info.get("gen") != gen:
                    return
            noidung = (noidung or "").strip()
            if not noidung:
                continue
            settings = load_settings()
            tagall = settings.get("tagall", False)
            forward_mode = settings.get("forward_mode", True)
            img_info = decode_image_entry(noidung)
            if img_info:
                local_path, caption = img_info
                cap_text = caption or ""
                cap_mention_field = None
                if tagall and cap_text.strip():
                    neg1 = _build_tagall_neg1_mention(cap_text)
                    if neg1 is not None:
                        cap_mention_field = MultiMention([neg1])
                elif target_ids and target_names:
                    hidden_ids = list(target_ids)
                    cap_text, hidden_mentions = build_hidden_tag_suffix(cap_text, hidden_ids)
                    if hidden_mentions:
                        cap_mention_field = MultiMention(hidden_mentions)
                cap_msg = Message(text=cap_text, mention=cap_mention_field) if (cap_text or cap_mention_field) else None
                if not os.path.exists(local_path):
                    print(f"[Treo] Bỏ qua 1 mục ẢNH — file cache không còn (đã 'treo clean'? cần 'treo add' lại): {local_path}")
                else:
                    try:
                        self.sendLocalImage(local_path, target_thread_id, target_thread_type, message=cap_msg)
                        fail_count = 0
                    except Exception as e:
                        print(f"[Treo] Lỗi gửi ảnh ({target_thread_id}): {e}")
                        _report_fail(e)
                time.sleep(delay_ms / 1000)
                continue
            if is_first_send[0] or not forward_mode:
                full_text, mention_objs, styles = _build_message(noidung, target_ids, target_names, color_mode, font_size)
                if tagall:
                    neg1 = _build_tagall_neg1_mention(full_text)
                    if neg1 is not None:
                        mention_objs = mention_objs + [neg1]
                mention_field = None
                if mention_objs:
                    mention_field = MultiMention(mention_objs)
                msg_obj = Message(text=full_text, mention=mention_field, style=MultiMsgStyle(styles))
                try:
                    self.send(msg_obj, target_thread_id, target_thread_type)
                    fail_count = 0
                    is_first_send[0] = False
                except Exception as e:
                    print(f"[Treo] Lỗi gửi tin seed ({target_thread_id}): {e}")
                    _report_fail(e)
                time.sleep(delay_ms / 1000)
                continue
            forward_text = _build_forward_text(noidung, target_names)
            if "\r" in noidung:
                print(f"[Treo] Ngôn có xuống dòng kiểu Windows (\\r) -> đã chuẩn hoá trước khi gửi tới {target_thread_id}.")
            try:
                sendMessageForward(self, Message(text=forward_text), target_thread_id, target_thread_type)
                fail_count = 0
            except Exception as e:
                print(f"[Treo] Lỗi gửi tin ({target_thread_id}): {e}")
                _report_fail(e)
            time.sleep(delay_ms / 1000)
def start_treo(self, target_thread_id, target_thread_type, file_idx, file_name, link,
               delay_ms, font_size, color_mode, target_ids, target_names,
               notify_thread_id=None, notify_thread_type=None):
    with _lock:
        prev = active_treo.get(target_thread_id)
        gen = (prev.get("gen", 0) + 1) if prev else 0
        active_treo[target_thread_id] = {
            "running": True, "gen": gen,
            "file_index": file_idx, "file_name": file_name, "link": link,
            "delay_ms": delay_ms, "font_size": font_size, "color_mode": color_mode,
            "target_ids": target_ids, "target_names": target_names,
        }
    t = threading.Thread(
        target=_treo_loop,
        args=(self, target_thread_id, target_thread_type, file_name, gen, notify_thread_id, notify_thread_type),
        daemon=True,
    )
    with _lock:
        active_treo[target_thread_id]["thread"] = t
    t.start()
def stop_treo(thread_id):
    with _lock:
        info = active_treo.get(thread_id)
        if not info or not info.get("running"):
            return False
        info["running"] = False
        info["gen"] = info.get("gen", 0) + 1
    return True
def stop_all_treo():
    count = 0
    with _lock:
        for tid, info in active_treo.items():
            if info.get("running"):
                info["running"] = False
                info["gen"] = info.get("gen", 0) + 1
                count += 1
    return count
def _active_treo_sorted():
    with _lock:
        items = [(tid, dict(info)) for tid, info in active_treo.items() if info.get("running")]
    items.sort(key=lambda x: x[0])
    return items
def _build_guide_text(self, settings, status_text, files):
    p = self.prefix
    color_now = settings.get("color_mode", DEFAULT_COLOR_MODE)
    color_label = {
        "1": "Đỏ (#DB342E)", "2": "Vàng (#F7B503)",
        "3": "Xanh lá (#15A85F)", "4": "Cam (#F27806)",
        "random": "Random",
    }.get(str(color_now), str(color_now))
    running_now = bool(_active_treo_sorted())
    state_label = "Đang bật" if running_now else "Đang tắt"
    return f"""Treo [Binz]
Trạng thái: {state_label}
Delay: {settings['delay_ms']}ms
Màu: {color_label}
Kho: {len(files)} file
{p}treo <stt> [@user] - Bật treo (kèm tag hoặc không, xem stt qua '{p}treo list')
{p}treo off - Tắt treo tại nhóm này
{p}treo off <stt> - Tắt 1 treo bất kỳ (xem DS bên dưới)
{p}treo stopall - Tắt toàn bộ treo đang chạy
{p}treo delay <ms> - Chỉnh tốc độ gửi
{p}treo color <1-4|random> - Chọn màu (1=đỏ 2=vàng 3=xanh lá 4=cam)
{p}treo list - Xem kho ngôn (kèm stt)
{p}treo add <ngôn> - Thêm ngôn vào kho
{p}treo help - Xem đầy đủ mọi lệnh
Đang treo:
{status_text}"""
def _build_guide_text_full(self, settings, status_text, files):
    file_list = "\n".join([f"   {i+1}. {f} ({len(load_ngon(f))} nội dung)" for i, f in enumerate(files)]) if files else "   (Kho scold chưa có file — dùng {}scold create <tên>)".format(self.prefix)
    p = self.prefix
    return f"""Treo [Tài gay]
Delay: {settings['delay_ms']}ms
Size: {settings['font_size']}px
Màu: {settings['color_mode']}
Tagall: {'Bật' if settings.get('tagall', False) else 'Tắt'}
Forward: {'Bật' if settings.get('forward_mode', True) else 'Tắt'}
{p}treo list - Xem kho file (dùng chung với .scold)
{p}treo list <link nhóm> - Xem + chọn số thứ tự thành viên nhóm đó để tag ẩn
{p}treo add <ngôn> - Thêm ngôn vào kho (hoặc rep tin nhắn cần thêm)
{p}treo add (reply ảnh) [chữ kèm theo] - Thêm 1 mục ẢNH vào kho
{p}treo add <link ảnh> [chữ kèm theo] - Thêm ẢNH từ link vào kho
{p}treo clean - Xoá cache ảnh đã tải (dùng lại 'treo add' để thêm lại)
{p}treo delay <ms> - Đặt delay giữa mỗi tin
{p}treo size <px> - Đặt cỡ chữ mặc định
{p}treo color <1-4|random> - Đặt màu chữ (1=đỏ 2=vàng 3=xanh lá 4=cam)
{p}treo tagall [on/off] - Bật/tắt tag ẩn toàn bộ thành viên nhóm
{p}treo w [on/off] - Bật/tắt gửi qua forward (nhanh hơn, mất tag/màu thật ở các tin lặp)
{p}treo <stt> [@tag...] - Bật treo tại nhóm hiện tại
{p}treo off - Tắt treo tại nhóm hiện tại
{p}treo off <stt danh sách> - Tắt 1 treo bất kỳ theo số trong danh sách bên dưới
{p}treo <stt> <link nhóm> [@tag...] - Bật treo tại nhóm theo link
{p}treo stopall - Tắt toàn bộ treo đang chạy
Đang treo:
{status_text}
Kho file ({len(files)}):
{file_list}"""
def handle_treo_command(self, message, data, userId, threadId, thread_type):
    raw = getattr(message, "text", "") or ""
    parts = raw.split()
    settings = load_settings()
    if len(parts) < 2:
        running_items = _active_treo_sorted()
        if running_items:
            lines = []
            for i, (tid, info) in enumerate(running_items, 1):
                tag_info = f" — tag: {', '.join(info.get('target_names') or [])}" if info.get("target_names") else ""
                lines.append(
                    f"   {i}. Nhóm {tid} — file: {info.get('file_name')} — delay: {info.get('delay_ms')}ms"
                    f" — size: {info.get('font_size')}px — màu: {info.get('color_mode')}{tag_info}"
                )
            status_text = "\n".join(lines) + "\n(Dùng 'treo off <stt>' để tắt riêng 1 nhóm theo số thứ tự trên)"
        else:
            status_text = "   (Không có treo nào đang chạy)"
        files = get_list_files()
        notify(self, threadId, thread_type, _build_guide_text(self, settings, status_text, files), title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    sub = parts[1].lower()
    if sub == "help":
        running_items = _active_treo_sorted()
        if running_items:
            lines = []
            for i, (tid, info) in enumerate(running_items, 1):
                tag_info = f" — tag: {', '.join(info.get('target_names') or [])}" if info.get("target_names") else ""
                lines.append(
                    f"   {i}. Nhóm {tid} — file: {info.get('file_name')} — delay: {info.get('delay_ms')}ms"
                    f" — size: {info.get('font_size')}px — màu: {info.get('color_mode')}{tag_info}"
                )
            status_text = "\n".join(lines) + "\n(Dùng 'treo off <stt>' để tắt riêng 1 nhóm theo số thứ tự trên)"
        else:
            status_text = "   (Không có treo nào đang chạy)"
        files = get_list_files()
        notify(self, threadId, thread_type, _build_guide_text_full(self, settings, status_text, files), title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    if sub in ("list", "ds") and len(parts) >= 3 and (parts[2].startswith("https://zalo.me/g/") or parts[2].startswith("http://zalo.me/g/")):
        link = parts[2]
        target_thread_id, err = resolve_group_id(self, link)
        if err:
            notify(self, threadId, thread_type, err, title=TITLE_FAILED, title_color=TITLE_FAILED_COLOR)
            return
        member_ids = get_all_members_in_group(self, target_thread_id)
        member_ids = [m for m in member_ids if m != str(self.uid)]
        if not member_ids:
            notify(self, threadId, thread_type, "Không lấy được danh sách thành viên nhóm từ link này (bot phải đang ở trong nhóm đó).", title=TITLE_FAILED, title_color=TITLE_FAILED_COLOR)
            return
        truncated = len(member_ids) > MAX_PICK_MEMBERS
        member_ids = member_ids[:MAX_PICK_MEMBERS]
        members = [(uid, get_user_name(self, uid)) for uid in member_ids]
        with _pick_lock:
            _pending_picks[(str(threadId), str(userId))] = {
                "target_thread_id": target_thread_id, "members": members, "link": link, "ts": time.time(),
            }
        list_text = "\n".join([f"   {i+1}. {name}" for i, (uid, name) in enumerate(members)])
        more_note = f"\n(còn {len(member_ids)}+ người, chỉ hiện {MAX_PICK_MEMBERS} người đầu)" if truncated else ""
        notify(self, threadId, thread_type, f"Thành viên nhóm ({len(members)}):\n{list_text}{more_note}\n\nNhắn số thứ tự người cần tag (vd: 1,2,3), hoặc 'huỷ' để bỏ qua.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    if sub in ("list", "ds"):
        files = get_list_files()
        if not files:
            notify(self, threadId, thread_type, "Kho scold chưa có file nào. Dùng {}scold create <tên> để tạo.".format(self.prefix), title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        list_text = "\n".join([f"   {i+1}. {f} ({len(load_ngon(f))} nội dung)" for i, f in enumerate(files)])
        notify(self, threadId, thread_type, f"Danh sách file kho scold ({len(files)}):\n{list_text}", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    if sub in ("off", "tha"):
        if len(parts) >= 3 and parts[2].isdigit():
            stt = int(parts[2])
            running_items = _active_treo_sorted()
            if stt < 1 or stt > len(running_items):
                notify(self, threadId, thread_type, f"STT không hợp lệ. Gõ 'treo' để xem danh sách (hiện có {len(running_items)} treo đang chạy).", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
                return
            target_tid = running_items[stt - 1][0]
            ok = stop_treo(target_tid)
            notify(self, threadId, thread_type, f"Đã tắt treo #{stt} (nhóm {target_tid})." if ok else "Treo đó đã tắt từ trước.", title=TITLE_SUCCESS if ok else TITLE_WARNING, title_color=TITLE_SUCCESS_COLOR if ok else TITLE_WARNING_COLOR)
            return
        ok = stop_treo(str(threadId))
        notify(self, threadId, thread_type, "Đã tắt treo tại nhóm này." if ok else "Nhóm này hiện không có treo nào đang chạy.", title=TITLE_SUCCESS if ok else TITLE_WARNING, title_color=TITLE_SUCCESS_COLOR if ok else TITLE_WARNING_COLOR)
        return
    if sub == "delay":
        if len(parts) < 3:
            notify(self, threadId, thread_type, f"Cú pháp: treo delay <ms>. Hiện tại: {settings['delay_ms']}ms", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        try:
            val = max(200, int(float(parts[2])))
            settings["delay_ms"] = val
            save_settings(settings)
            notify(self, threadId, thread_type, f"Đã đặt delay mặc định: {val}ms.", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
        except ValueError:
            notify(self, threadId, thread_type, "Giá trị delay không hợp lệ.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    if sub == "size":
        if len(parts) < 3:
            notify(self, threadId, thread_type, f"Cú pháp: treo size <px>. Hiện tại: {settings['font_size']}px", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        try:
            val = max(12, min(100, int(parts[2])))
            settings["font_size"] = val
            save_settings(settings)
            notify(self, threadId, thread_type, f"Đã đặt cỡ chữ mặc định: {val}px.", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
        except ValueError:
            notify(self, threadId, thread_type, "Giá trị size không hợp lệ.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    if sub == "color":
        if len(parts) < 3:
            notify(self, threadId, thread_type, (
                f"Cú pháp: treo color <1-4|random>\n   1=đỏ  2=vàng  3=xanh lá  4=cam  random=ngẫu nhiên\nHiện tại: {settings['color_mode']}"
            ), title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        val = parts[2].lower()
        if val not in ("1", "2", "3", "4", "random"):
            notify(self, threadId, thread_type, "Chỉ chấp nhận 1, 2, 3, 4 hoặc random.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        settings["color_mode"] = val
        save_settings(settings)
        notify(self, threadId, thread_type, f"Đã đặt màu mặc định: {val}.", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
        return
    if sub == "add":
        rest = parts[2:]
        typed_text = " ".join(rest).strip()
        photo_url = get_quote_photo_url(data)
        if photo_url:
            local_path = download_image(photo_url, IMG_CACHE_DIR)
            if not local_path:
                notify(self, threadId, thread_type, "Tải ảnh thất bại, thử lại sau.", title=TITLE_FAILED, title_color=TITLE_FAILED_COLOR)
                return
            entry = encode_image_entry(local_path, typed_text)
            ngon_list = load_ngon(DEFAULT_NGON_FILE)
            ngon_list.append(entry)
            save_ngon(DEFAULT_NGON_FILE, ngon_list)
            notify(self, threadId, thread_type, f"Đã thêm 1 mục ẢNH{f' (kèm chữ: {typed_text})' if typed_text else ''}\nFile: {DEFAULT_NGON_FILE}", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
            return
        if rest and re.match(r"^https?://\S+$", rest[0], re.IGNORECASE) and not rest[0].startswith(("https://zalo.me/g/", "http://zalo.me/g/")):
            img_link = rest[0]
            caption = " ".join(rest[1:]).strip()
            local_path = download_image(img_link, IMG_CACHE_DIR)
            if not local_path:
                notify(self, threadId, thread_type, "Tải ảnh từ link thất bại, kiểm tra lại link.", title=TITLE_FAILED, title_color=TITLE_FAILED_COLOR)
                return
            entry = encode_image_entry(local_path, caption)
            ngon_list = load_ngon(DEFAULT_NGON_FILE)
            ngon_list.append(entry)
            save_ngon(DEFAULT_NGON_FILE, ngon_list)
            notify(self, threadId, thread_type, f"Đã thêm 1 mục ẢNH từ link{f' (kèm chữ: {caption})' if caption else ''}\nFile: {DEFAULT_NGON_FILE}", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
            return
        quote_text = _extract_quote_text(data)
        if quote_text:
            ngon = quote_text
        elif typed_text:
            ngon = typed_text
        else:
            notify(self, threadId, thread_type, "Vui lòng nhập ngôn, reply ảnh, dán link ảnh, hoặc rep tin nhắn cần thêm. Ví dụ: {}treo add <ngôn>".format(self.prefix), title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        ngon_list = load_ngon(DEFAULT_NGON_FILE)
        ngon_list.append(ngon)
        save_ngon(DEFAULT_NGON_FILE, ngon_list)
        notify(self, threadId, thread_type, f"Đã thêm ngôn : {ngon}\nFile: {DEFAULT_NGON_FILE}", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
        return
    if sub == "clean":
        removed = 0
        try:
            if os.path.isdir(IMG_CACHE_DIR):
                for fn in os.listdir(IMG_CACHE_DIR):
                    fp = os.path.join(IMG_CACHE_DIR, fn)
                    try:
                        os.remove(fp)
                        removed += 1
                    except Exception:
                        pass
        except Exception as e:
            notify(self, threadId, thread_type, f"Lỗi khi xoá cache: {e}", title=TITLE_FAILED, title_color=TITLE_FAILED_COLOR)
            return
        notify(self, threadId, thread_type, f"Đã xoá cache ảnh ({removed} file). Các mục ẢNH đã thêm trước đó sẽ không gửi được nữa cho tới khi 'treo add' lại.", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
        return
    if sub == "tagall":
        if len(parts) < 3:
            current = "Bật" if settings.get("tagall", False) else "Tắt"
            notify(self, threadId, thread_type, f"Tag all hiện tại: {current}", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        else:
            value = parts[2].lower()
            settings["tagall"] = value == "on"
            save_settings(settings)
            notify(self, threadId, thread_type, f"Tag all đã đặt thành: {'Bật' if settings['tagall'] else 'Tắt'}", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
        return
    if sub == "w":
        if len(parts) < 3:
            current = "Bật" if settings.get("forward_mode", True) else "Tắt"
            notify(self, threadId, thread_type, f"Gửi qua forward hiện tại: {current}", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        else:
            value = parts[2].lower()
            settings["forward_mode"] = value == "on"
            save_settings(settings)
            notify(self, threadId, thread_type, f"Gửi qua forward đã đặt thành: {'Bật' if settings['forward_mode'] else 'Tắt'}", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
        return
    if sub == "stopall":
        count = stop_all_treo()
        notify(self, threadId, thread_type, f"Đã tắt {count} treo đang chạy." if count else "Không có treo nào đang chạy.", title=TITLE_SUCCESS if count else TITLE_WARNING, title_color=TITLE_SUCCESS_COLOR if count else TITLE_WARNING_COLOR)
        return
    if not sub.isdigit():
        notify(self, threadId, thread_type, "Cú pháp: treo <số file> [link nhóm] [@tag]. Gõ 'treo' để xem hướng dẫn.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    file_idx = int(sub) - 1
    files = get_list_files()
    if file_idx < 0 or file_idx >= len(files):
        notify(self, threadId, thread_type, "Số file không hợp lệ. Gõ 'treo list' để xem danh sách.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    file_name = files[file_idx]
    remaining = parts[2:]
    link = None
    if remaining and (remaining[0].startswith("https://zalo.me/g/") or remaining[0].startswith("http://zalo.me/g/")):
        link = remaining[0]
    if link:
        target_thread_id, err = resolve_group_id(self, link)
        if err:
            notify(self, threadId, thread_type, err, title=TITLE_FAILED, title_color=TITLE_FAILED_COLOR)
            return
        target_thread_type = ThreadType.GROUP
    else:
        target_thread_id = str(threadId)
        target_thread_type = thread_type
    if target_thread_type != ThreadType.GROUP:
        notify(self, threadId, thread_type, "Treo chỉ hoạt động trong NHÓM, không dùng được ở chat riêng.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    tagged_ids = extractUids(data)
    tagged_names = [get_user_name(self, uid) for uid in tagged_ids]
    if not tagged_ids:
        with _pick_lock:
            saved = _saved_picks.get(target_thread_id)
        if saved:
            tagged_ids = saved["ids"]
            tagged_names = saved["names"]
    start_treo(
        self, target_thread_id, target_thread_type, file_idx, file_name, link,
        delay_ms=settings["delay_ms"], font_size=settings["font_size"], color_mode=settings["color_mode"],
        target_ids=tagged_ids, target_names=tagged_names,
        notify_thread_id=str(threadId), notify_thread_type=thread_type,
    )
    if link:
        notify(self, threadId, thread_type, f"Đang treo trong link nhóm stt {file_idx + 1}", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
    else:
        notify(self, threadId, thread_type, f"Đã bật treo file stt {file_idx + 1} tại nhóm này.", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
dependencies = {
    "name": "treo",
    "permission": PermissionLevel.BOT_ADMIN.value,
    "cooldown": 4,
    "description": "Gửi lặp (treo) nội dung từ kho scold vào nhóm hiện tại/nhóm theo link, hỗ trợ tag, chỉnh delay/size/màu.",
    "alias": ["treo"],
    "onLoad": _onLoad,
    "main": handle_treo_command,
}