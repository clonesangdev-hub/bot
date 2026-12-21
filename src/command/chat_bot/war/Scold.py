from app.core.index import *
import os
import time
import threading
import json
import random
des = {
    'version': "3.0.0",
    'credits': "ductien",
    'description': "Scold - Tag và spam nội dung lặp lại từ kho file, hỗ trợ nhiều nhóm cùng lúc qua link.",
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
SCOLD_DIR = os.path.join(_project_root(), "modules", "scold")
SETTINGS_FILE = os.path.join(SCOLD_DIR, "settings.json")
MENTION_BATCH = 30
COLOR_MAP = {
    "1": "#db342e",
    "2": "#f7b503",
    "3": "#15a85f",
    "4": "#f27806",
    "random": "random"
}
active_scold = {}
_lock = threading.Lock()
def load_settings():
    if os.path.exists(SETTINGS_FILE):
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "color_mode": "random",
        "font_size": 50,
        "delay": 0.3,
        "tagall": False,
        "bold": False
    }
def save_settings(settings):
    os.makedirs(SCOLD_DIR, exist_ok=True)
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=4, ensure_ascii=False)
def get_user_name(self, uid):
    try:
        return self.userName(uid) or "Không xác định"
    except Exception as e:
        print(f"[Scold] Lỗi lấy tên: {e}")
        return 'Không xác định'
def get_list_files():
    os.makedirs(SCOLD_DIR, exist_ok=True)
    files = [f for f in os.listdir(SCOLD_DIR) if f.endswith(('.json', '.txt')) and f != "settings.json"]
    files.sort()
    return files
def load_ngon(file_name):
    file_path = os.path.join(SCOLD_DIR, file_name)
    if os.path.exists(file_path):
        if file_name.endswith('.json'):
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
                elif isinstance(data, dict) and "ngon" in data:
                    return data["ngon"]
        elif file_name.endswith('.txt'):
            with open(file_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
                return [line.strip() for line in lines if line.strip()]
    return []
def save_ngon(file_name, ngon_list):
    file_path = os.path.join(SCOLD_DIR, file_name)
    os.makedirs(SCOLD_DIR, exist_ok=True)
    if file_name.endswith('.json'):
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(ngon_list, f, indent=4, ensure_ascii=False)
    elif file_name.endswith('.txt'):
        with open(file_path, "w", encoding="utf-8") as f:
            for item in ngon_list:
                f.write(item + "\n")
def get_random_color():
    colors = ["#db342e", "#f7b503", "#15a85f", "#f27806"]
    return random.choice(colors)
def _extract_quote_text(data):
    quote = data.get("quote") if isinstance(data, dict) else getattr(data, "quote", None)
    if not quote:
        return None
    getter = quote.get if isinstance(quote, dict) else lambda k: getattr(quote, k, None)
    for key in ("msg", "text", "content"):
        val = getter(key)
        if val:
            return str(val).strip()
    return None
DEFAULT_NGON_FILE = "ngon.json"
def notify(self, threadId, thread_type, text, title=None, title_color=None):
    if not title:
        self.send(Message(text=text), threadId, thread_type)
        return
    uid = getattr(self, "uid", None)
    display_title, styles = _title_style_objects(uid, title, offset=0)
    if not styles:
        title_len = _utf16_len(display_title)
        styles = [
            MessageStyle(offset=0, length=title_len, style="color",
                         color=title_color or "#15a85f", auto_format=False),
            MessageStyle(offset=0, length=title_len, style="bold", auto_format=False),
        ]
    full_text = f"{display_title}\n{text}" if text else display_title
    self.send(Message(text=full_text, style=MultiMsgStyle(styles)), threadId, thread_type)
try:
    from src.command.chat_bot.style import get_title_style, build_mix_styles, COLOR_GREEN, COLOR_YELLOW, COLOR_RED
except ImportError:
    try:
        from style import get_title_style, build_mix_styles, COLOR_GREEN, COLOR_YELLOW, COLOR_RED
    except ImportError:
        get_title_style = None
        build_mix_styles = None
        COLOR_GREEN = "c_15a85f"
        COLOR_YELLOW = "c_f7b503"
        COLOR_RED = "c_db342e"
def _c2hex(c):
    return ("#" + c[2:]) if isinstance(c, str) and c.startswith("c_") else c
TITLE_SUCCESS, TITLE_SUCCESS_COLOR = "SUCCESS", _c2hex(COLOR_GREEN)
TITLE_WARNING, TITLE_WARNING_COLOR = "WARNING", _c2hex(COLOR_YELLOW)
TITLE_FAILED, TITLE_FAILED_COLOR = "FAILED", _c2hex(COLOR_RED)
def _title_style_objects(uid, title_key, offset=0, font_size=16):
    display_title = title_key
    style_objs = []
    if get_title_style is None:
        return display_title, style_objs
    try:
        info = get_title_style(uid, title_key)
        display_title = info["text"]
        title_len = _utf16_len(display_title)
        if info.get("mix") and build_mix_styles is not None:
            for part in build_mix_styles(
                uid, display_title, start_cursor=offset, size=font_size,
                bold=info["bold"], underline=info["underline"],
                strike=info["strike"], italic=info["italic"],
            ):
                tags = part["st"].split(",")
                style_objs.append(MessageStyle(offset=part["start"], length=part["len"],
                                                style="color", color=_c2hex(tags[0]), auto_format=False))
                if "b" in tags:
                    style_objs.append(MessageStyle(offset=part["start"], length=part["len"], style="bold", auto_format=False))
                if "u" in tags:
                    style_objs.append(MessageStyle(offset=part["start"], length=part["len"], style="underline", auto_format=False))
                if "s" in tags:
                    style_objs.append(MessageStyle(offset=part["start"], length=part["len"], style="strike", auto_format=False))
                if "i" in tags:
                    style_objs.append(MessageStyle(offset=part["start"], length=part["len"], style="italic", auto_format=False))
        else:
            style_objs.append(MessageStyle(offset=offset, length=title_len, style="color",
                                            color=_c2hex(info["color"]), auto_format=False))
            if info["bold"]:
                style_objs.append(MessageStyle(offset=offset, length=title_len, style="bold", auto_format=False))
            if info["underline"]:
                style_objs.append(MessageStyle(offset=offset, length=title_len, style="underline", auto_format=False))
            if info["strike"]:
                style_objs.append(MessageStyle(offset=offset, length=title_len, style="strike", auto_format=False))
            if info["italic"]:
                style_objs.append(MessageStyle(offset=offset, length=title_len, style="italic", auto_format=False))
    except Exception as e:
        print(f"[Scold] Lỗi lấy title style: {e}")
        display_title = title_key
        style_objs = []
    return display_title, style_objs
def get_color_from_settings(settings):
    color_mode = settings.get("color_mode", "random")
    if color_mode == "random":
        return get_random_color()
    return COLOR_MAP.get(str(color_mode), get_random_color())
def _utf16_len(s: str) -> int:
    return len(s.encode("utf-16-le")) // 2
def _clean_mem_ver_list(memVerList):
    out = []
    for x in memVerList or []:
        if not x:
            continue
        if isinstance(x, str) and x.endswith("_0"):
            x = x[:-2]
        out.append(str(x))
    seen = set()
    return [v for v in out if v not in seen and not seen.add(v)]
def get_all_members_in_group(self, thread_id):
    try:
        gi = self.fetchGroupInfo(thread_id)
        gridInfoMap = getattr(gi, "gridInfoMap", None) or {}
        info = gridInfoMap.get(thread_id) or gridInfoMap.get(str(thread_id)) or {}
        return _clean_mem_ver_list(info.get("memVerList"))
    except Exception as e:
        print(f"[Scold] Lỗi lấy danh sách thành viên: {e}")
        return []
def resolve_group_id(self, link):
    if not link:
        return None, None
    link = link.strip()
    if not (link.startswith("https://zalo.me/g/") or link.startswith("http://zalo.me/g/")):
        return None, "Link nhóm không hợp lệ! Link phải bắt đầu bằng https://zalo.me/g/"
    try:
        info = self.checkGroup(link)
        if info is None:
            return None, "Không lấy được thông tin nhóm từ link (bot có thể chưa ở trong nhóm này)."
        getter = info.get if isinstance(info, dict) else lambda k, d=None: getattr(info, k, d)
        err_code = getter("error_code")
        if err_code:
            err = getter("error_message") or "Không rõ lỗi"
            return None, f"Không lấy được thông tin nhóm từ link: {err}"
        gid = getter("groupId") or getter("group_id") or getter("gridId")
        if not gid:
            print(f"[Scold] checkGroup() trả về thiếu groupId, dữ liệu thật: {info!r}")
            return None, "Không lấy được ID nhóm từ link đã cho."
        return str(gid), None
    except Exception as e:
        print(f"[Scold] Lỗi resolve_group_id({link!r}): {e}")
        return None, f"Lỗi khi lấy thông tin nhóm từ link: {e}"
def build_hidden_tag_suffix(full_text, member_ids):
    n = len(member_ids)
    if n == 0:
        return full_text, []
    base = _utf16_len(full_text)
    mention_objs = [
        Mention(str(uid), offset=base + i, length=1, type=1, auto_format=False)
        for i, uid in enumerate(member_ids)
    ]
    return full_text + (" " * n), mention_objs
IMG_ENTRY_PREFIX = "__IMG__"
IMG_ENTRY_SEP = "||"
def get_quote_photo_url(data):
    quote = data.get("quote") if isinstance(data, dict) else getattr(data, "quote", None)
    if not quote:
        return None
    getter = quote.get if isinstance(quote, dict) else lambda k: getattr(quote, k, None)
    for key in ("href", "thumb", "thumbUrl", "thumb_url"):
        val = getter(key)
        if val and isinstance(val, str) and val.startswith("http"):
            return val
    attach = getter("attach")
    if attach:
        if isinstance(attach, str):
            try:
                attach = json.loads(attach)
            except Exception:
                attach = None
        if isinstance(attach, dict):
            for key in ("href", "thumb", "hdUrl", "url"):
                val = attach.get(key)
                if val and isinstance(val, str) and val.startswith("http"):
                    return val
    return None
def download_image(url, cache_dir):
    try:
        import requests
        import hashlib
        os.makedirs(cache_dir, exist_ok=True)
        ext = ".jpg"
        for cand in (".png", ".jpeg", ".jpg", ".webp", ".gif"):
            if cand in url.lower().split("?")[0][-6:]:
                ext = cand
                break
        name = hashlib.sha1((url + str(time.time())).encode("utf-8")).hexdigest()[:16] + ext
        local_path = os.path.join(cache_dir, name)
        resp = requests.get(url, timeout=20, stream=True)
        resp.raise_for_status()
        with open(local_path, "wb") as f:
            for chunk in resp.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
        return local_path
    except Exception as e:
        print(f"[Scold] Lỗi tải ảnh: {e}")
        return None
def encode_image_entry(local_path, caption=""):
    caption = (caption or "").replace("\n", " ").strip()
    return f"{IMG_ENTRY_PREFIX}{local_path}{IMG_ENTRY_SEP}{caption}"
def decode_image_entry(entry):
    if not isinstance(entry, str) or not entry.startswith(IMG_ENTRY_PREFIX):
        return None
    body = entry[len(IMG_ENTRY_PREFIX):]
    if IMG_ENTRY_SEP in body:
        local_path, caption = body.split(IMG_ENTRY_SEP, 1)
    else:
        local_path, caption = body, ""
    return local_path, caption
def _build_message(noidung, target_ids, target_names, color, font_size, bold=False):
    noidung = noidung.strip()
    mention_objs = []
    if target_ids and target_names:
        mention_texts = [f"@{name}" for name in target_names]
        full_text = " ".join(mention_texts) + f" {noidung}"
        cursor = 0
        for uid, name in zip(target_ids, target_names):
            tag = f"@{name}"
            mention_objs.append(Mention(uid, length=_utf16_len(tag), offset=cursor, auto_format=False))
            cursor += _utf16_len(tag) + 1
    else:
        full_text = noidung
    style_len = _utf16_len(full_text)
    styles = [
        MessageStyle(offset=0, length=style_len, style="color", color=color, auto_format=False),
        MessageStyle(offset=0, length=style_len, style="font", size=font_size, auto_format=False),
    ]
    if bold:
        styles.append(MessageStyle(offset=0, length=style_len, style="bold", auto_format=False))
    return full_text, mention_objs, styles
def stop_scold(thread_id):
    with _lock:
        info = active_scold.get(thread_id)
        if not info or not info.get("running"):
            return False
        info["running"] = False
        info["gen"] = info.get("gen", 0) + 1
    return True
def stop_all_scold():
    count = 0
    with _lock:
        for tid, info in active_scold.items():
            if info.get("running"):
                info["running"] = False
                info["gen"] = info.get("gen", 0) + 1
                count += 1
    return count
def _active_scold_sorted():
    with _lock:
        items = [(tid, dict(info)) for tid, info in active_scold.items() if info.get("running")]
    items.sort(key=lambda x: x[0])
    return items
def _scold_loop(self, target_thread_id, target_thread_type, file_name, gen, notify_thread_id=None, notify_thread_type=None):
    fail_count = 0
    while True:
        with _lock:
            info = active_scold.get(target_thread_id)
            if not info or not info.get("running") or info.get("gen") != gen:
                return
            target_ids = list(info.get("target_ids") or [])
            target_names = list(info.get("target_names") or [])
        settings = load_settings()
        ngon_list = load_ngon(file_name)
        if not ngon_list:
            stop_scold(target_thread_id)
            return
        for noidung in ngon_list:
            with _lock:
                info = active_scold.get(target_thread_id)
                if not info or not info.get("running") or info.get("gen") != gen:
                    return
            noidung = (noidung or "").strip()
            if not noidung:
                continue
            color = get_color_from_settings(settings)
            font_size = settings.get("font_size", 50)
            delay = settings.get("delay", 0.3)
            tagall = settings.get("tagall", False)
            bold = settings.get("bold", False)
            full_text, mention_objs, styles = _build_message(noidung, target_ids, target_names, color, font_size, bold)
            if tagall:
                member_ids = get_all_members_in_group(self, target_thread_id)
                member_ids = [m for m in member_ids if m != str(self.uid)][:MENTION_BATCH]
                if member_ids:
                    full_text, hidden_mentions = build_hidden_tag_suffix(full_text, member_ids)
                    mention_objs = mention_objs + hidden_mentions
            mention_field = None
            if mention_objs:
                mention_field = MultiMention(mention_objs) if len(mention_objs) > 1 else mention_objs[0]
            msg_obj = Message(text=full_text, mention=mention_field, style=MultiMsgStyle(styles))
            try:
                self.send(msg_obj, target_thread_id, target_thread_type)
                fail_count = 0
            except Exception as e:
                fail_count += 1
                print(f"[Scold] Lỗi gửi ({target_thread_id}): {e}")
                if fail_count == 3 and notify_thread_id:
                    notify(
                        self, notify_thread_id, notify_thread_type or target_thread_type,
                        f"Scold tại nhóm {target_thread_id} đang gửi liên tục thất bại: {e}\n"
                        f"Có thể do nhóm chặn nội dung (qr/link) hoặc bot không còn quyền gửi tin.",
                        title=TITLE_FAILED, title_color=TITLE_FAILED_COLOR,
                    )
            time.sleep(delay)
def start_scold(self, target_thread_id, target_thread_type, file_name, link, target_ids, target_names, notify_thread_id=None, notify_thread_type=None):
    with _lock:
        prev = active_scold.get(target_thread_id)
        gen = (prev.get("gen", 0) + 1) if prev else 0
        active_scold[target_thread_id] = {
            "running": True, "gen": gen,
            "file_name": file_name, "link": link,
            "target_ids": target_ids, "target_names": target_names,
        }
    t = threading.Thread(
        target=_scold_loop,
        args=(self, target_thread_id, target_thread_type, file_name, gen, notify_thread_id, notify_thread_type),
        daemon=True,
    )
    with _lock:
        active_scold[target_thread_id]["thread"] = t
    t.start()
def handle_scold_command(self, message, data, userId, threadId, thread_type):
    raw = getattr(message, "text", "") or ""
    parts = raw.split()
    settings = load_settings()
    if len(parts) < 2:
        running_info = active_scold.get(str(threadId))
        ngon_display = running_info.get("file_name", "---") if running_info and running_info.get("running") else "---"
        color_display = settings.get("color_mode", "random")
        tagall_display = "Bật" if settings.get("tagall", False) else "Tắt"
        bold_display = "Bật" if settings.get("bold", False) else "Tắt"
        font_display = settings.get("font_size", 50)
        delay_display = int(settings.get("delay", 0.3) * 1000)
        guide_text = f"""Scold [Đức Tiến]
Delay: {delay_display}ms
Ngôn: {ngon_display}
Tagall: {tagall_display}
Bold: {bold_display}
Màu: {color_display}
Font: {font_display}
{self.prefix}scold <số> [@mention] - Bật scold theo file (kèm tag hoặc không)
{self.prefix}scold <số> <link nhóm> [@mention] - Bật scold ở nhóm khác qua link
{self.prefix}scold off [stt] - Tắt scold (tại đây hoặc theo số trong ds đang chạy)
{self.prefix}scold stopall - Tắt toàn bộ scold đang chạy
{self.prefix}scold tagall on/off - Bật/tắt tag ẩn toàn bộ thành viên
{self.prefix}scold bold on/off - Bật/tắt in đậm chữ
{self.prefix}scold color <1-4/random> - Chọn màu chữ
{self.prefix}scold font <10-50> - Đặt cỡ chữ
{self.prefix}scold delay <ms> - Đặt độ trễ
{self.prefix}scold add <ngôn> - Thêm ngôn (hoặc rep tin cần thêm)
{self.prefix}scold list [số] - Xem danh sách file / nội dung file
{self.prefix}scold del <số> - Xóa file
{self.prefix}scold create <tên> - Tạo file mới"""
        self.sendMessageStyle(guide_text, threadId, thread_type, color="yl", title=TITLE_WARNING, userId=userId)
        return
    action = parts[1].lower()
    if action in ["off", "dung", "tha", "stop"]:
        if len(parts) >= 3 and parts[2].isdigit():
            stt = int(parts[2])
            running_items = _active_scold_sorted()
            if stt < 1 or stt > len(running_items):
                notify(self, threadId, thread_type, f"STT không hợp lệ. Gõ 'scold' để xem danh sách (hiện có {len(running_items)} scold đang chạy).", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
                return
            target_tid = running_items[stt - 1][0]
            ok = stop_scold(target_tid)
            if ok:
                notify(self, threadId, thread_type, f"Đã tắt scold #{stt} (nhóm {target_tid}).", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
            else:
                notify(self, threadId, thread_type, "Scold đó đã tắt từ trước.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        ok = stop_scold(str(threadId))
        if ok:
            notify(self, threadId, thread_type, "Đã tắt scold tại đây.", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
        else:
            notify(self, threadId, thread_type, "Scold đang không chạy tại đây.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    if action == "stopall":
        count = stop_all_scold()
        if count:
            notify(self, threadId, thread_type, f"Đã tắt {count} scold đang chạy.", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
        else:
            notify(self, threadId, thread_type, "Không có scold nào đang chạy.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    if action == "tagall":
        if len(parts) < 3:
            current = "Bật" if settings.get("tagall", False) else "Tắt"
            notify(self, threadId, thread_type, f"Tag all hiện tại: {current}", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        else:
            value = parts[2].lower()
            settings["tagall"] = value == "on"
            save_settings(settings)
            notify(self, threadId, thread_type, f"Tag all đã đặt thành: {'Bật' if settings['tagall'] else 'Tắt'}", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
        return
    if action == "color":
        if len(parts) < 3:
            notify(self, threadId, thread_type, "Vui lòng nhập màu (1-4 hoặc random). Ví dụ: {}scold color 1".format(self.prefix), title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        else:
            color_input = parts[2].lower()
            if color_input in COLOR_MAP:
                settings["color_mode"] = color_input
                save_settings(settings)
                notify(self, threadId, thread_type, f"Đã đặt màu thành: {color_input}", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
            else:
                notify(self, threadId, thread_type, "Vui lòng nhập số 1-4 hoặc random.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    if action == "bold":
        if len(parts) < 3:
            current = "Bật" if settings.get("bold", False) else "Tắt"
            notify(self, threadId, thread_type, f"In đậm hiện tại: {current}", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        else:
            value = parts[2].lower()
            settings["bold"] = value == "on"
            save_settings(settings)
            notify(self, threadId, thread_type, f"In đậm đã đặt thành: {'Bật' if settings['bold'] else 'Tắt'}", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
        return
    if action == "font":
        if len(parts) < 3:
            notify(self, threadId, thread_type, f"Font hiện tại: {settings.get('font_size', 50)}px", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        else:
            try:
                size = int(parts[2])
                if 10 <= size <= 50:
                    settings["font_size"] = size
                    save_settings(settings)
                    notify(self, threadId, thread_type, f"Đã đặt font thành: {size}px", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
                else:
                    notify(self, threadId, thread_type, "Font phải từ 10 đến 50.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            except ValueError:
                notify(self, threadId, thread_type, "Số font không hợp lệ.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    if action == "delay":
        if len(parts) < 3:
            current_delay = int(settings.get("delay", 0.3) * 1000)
            notify(self, threadId, thread_type, f"Delay hiện tại: {current_delay}ms", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        else:
            try:
                delay_sec = float(parts[2]) / 1000
                if 0.1 <= delay_sec <= 60:
                    settings["delay"] = delay_sec
                    save_settings(settings)
                    notify(self, threadId, thread_type, f"Đã đặt delay thành: {int(delay_sec * 1000)}ms", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
                else:
                    notify(self, threadId, thread_type, "Delay phải từ 100ms đến 60000ms.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            except ValueError:
                notify(self, threadId, thread_type, "Số delay không hợp lệ.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    if action == "list":
        files = get_list_files()
        if not files:
            notify(self, threadId, thread_type, "Không có file nào trong thư mục scold.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        if len(parts) >= 3 and parts[2].isdigit():
            idx = int(parts[2]) - 1
            if 0 <= idx < len(files):
                file_name = files[idx]
                ngon_list = load_ngon(file_name)
                if ngon_list:
                    list_text = "\n".join([f"   {i+1}. {ng}" for i, ng in enumerate(ngon_list)])
                    notify(self, threadId, thread_type, f"Nội dung file '{file_name}' ({len(ngon_list)} ngôn):\n{list_text}", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
                else:
                    notify(self, threadId, thread_type, f"File '{file_name}' không có ngôn nào.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            else:
                notify(self, threadId, thread_type, "Số file không hợp lệ.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        else:
            list_text = "\n".join([f"   {i+1}. {f} ({len(load_ngon(f))} ngôn)" for i, f in enumerate(files)])
            notify(self, threadId, thread_type, f"Danh sách file ({len(files)}):\n{list_text}", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    if action == "add":
        quote_text = _extract_quote_text(data)
        if quote_text:
            ngon = quote_text
        elif len(parts) >= 3:
            ngon = " ".join(parts[2:])
        else:
            notify(self, threadId, thread_type, "Vui lòng nhập ngôn hoặc rep tin nhắn cần thêm. Ví dụ: {}scold add <ngôn>".format(self.prefix), title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        if not os.path.exists(os.path.join(SCOLD_DIR, DEFAULT_NGON_FILE)):
            save_ngon(DEFAULT_NGON_FILE, [])
        ngon_list = load_ngon(DEFAULT_NGON_FILE)
        ngon_list.append(ngon)
        save_ngon(DEFAULT_NGON_FILE, ngon_list)
        notify(self, threadId, thread_type, f"Đã thêm ngôn : {ngon}\nFile: {DEFAULT_NGON_FILE}", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
        return
    if action == "del":
        if len(parts) < 3:
            notify(self, threadId, thread_type, "Vui lòng nhập số file cần xóa. Ví dụ: {}scold del 1".format(self.prefix), title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        try:
            idx = int(parts[2]) - 1
            files = get_list_files()
            if 0 <= idx < len(files):
                file_name = files[idx]
                file_path = os.path.join(SCOLD_DIR, file_name)
                os.remove(file_path)
                notify(self, threadId, thread_type, f"Đã xóa file '{file_name}'.", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
            else:
                notify(self, threadId, thread_type, "Số file không hợp lệ.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        except ValueError:
            notify(self, threadId, thread_type, "Số file không hợp lệ.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    if action == "create":
        if len(parts) < 3:
            notify(self, threadId, thread_type, "Vui lòng nhập tên file. Ví dụ: {}scold create tenfile".format(self.prefix), title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        file_name = parts[2]
        if not (file_name.endswith('.json') or file_name.endswith('.txt')):
            file_name += '.json'
        file_path = os.path.join(SCOLD_DIR, file_name)
        if os.path.exists(file_path):
            notify(self, threadId, thread_type, f"File '{file_name}' đã tồn tại.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        else:
            save_ngon(file_name, [])
            notify(self, threadId, thread_type, f"Đã tạo file '{file_name}'.", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
        return
    if not action.isdigit():
        notify(self, threadId, thread_type, "Lệnh không hợp lệ. Gõ {}scold để xem hướng dẫn.".format(self.prefix), title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    file_idx = int(action) - 1
    files = get_list_files()
    if file_idx < 0 or file_idx >= len(files):
        notify(self, threadId, thread_type, "Số file không hợp lệ. Dùng {}scold để xem danh sách.".format(self.prefix), title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    file_name = files[file_idx]
    remaining = parts[2:]
    link = None
    if remaining and (remaining[0].startswith("https://zalo.me/g/") or remaining[0].startswith("http://zalo.me/g/")):
        link = remaining[0]
        remaining = remaining[1:]
    cmd_action = "on"
    if remaining and remaining[0].lower() in ("on", "off", "tha"):
        cmd_action = "off" if remaining[0].lower() in ("off", "tha") else "on"
    if link:
        target_thread_id, err = resolve_group_id(self, link)
        if err:
            notify(self, threadId, thread_type, err, title=TITLE_FAILED, title_color=TITLE_FAILED_COLOR)
            return
        target_thread_type = ThreadType.GROUP
    else:
        target_thread_id = str(threadId)
        target_thread_type = thread_type
    if cmd_action == "off":
        ok = stop_scold(target_thread_id)
        if ok:
            notify(self, threadId, thread_type, "Đã tắt scold.", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
        else:
            notify(self, threadId, thread_type, "Nhóm đó hiện không có scold nào đang chạy.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    tagged_user_ids = extractUids(data)
    tagged_user_names = [get_user_name(self, uid) for uid in tagged_user_ids]
    start_scold(self, target_thread_id, target_thread_type, file_name, link, tagged_user_ids, tagged_user_names, notify_thread_id=str(threadId), notify_thread_type=thread_type)
    if link:
        notify(self, threadId, thread_type, f"Đang scold tại nhóm qua link, file stt {file_idx + 1}", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
    else:
        notify(self, threadId, thread_type, f"Đã bật scold file stt {file_idx + 1} tại nhóm này.", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
dependencies = {
    "name": "scold",
    "permission": PermissionLevel.BOT_ADMIN.value,
    "cooldown": 0,
    "description": "Scold - Tag và spam nội dung lặp lại từ kho file, hỗ trợ nhiều nhóm cùng lúc qua link.",
    "alias": ["scold"],
    "main": handle_scold_command,
}