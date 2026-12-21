from app.core.index import *
from app.core.compat_forward import sendMessageForward
import os
import json
import time
import random as _random
import threading
import re
from src.command.chat_bot.Scold import get_list_files, load_ngon, save_ngon, get_user_name, get_all_members_in_group, _utf16_len, notify, _extract_quote_text, DEFAULT_NGON_FILE, resolve_group_id, build_hidden_tag_suffix, encode_image_entry, decode_image_entry, get_quote_photo_url, download_image, count_ngon_fast, parse_page_after, short_line, LIST_FILES_PER_PAGE, LIST_LINES_PER_PAGE
try:
    from src.command.chat_bot.Scold import TITLE_SUCCESS, TITLE_SUCCESS_COLOR, TITLE_WARNING, TITLE_WARNING_COLOR, TITLE_FAILED, TITLE_FAILED_COLOR
except ImportError:
    try:
        from style import TITLE_SUCCESS, TITLE_SUCCESS_COLOR, TITLE_WARNING, TITLE_WARNING_COLOR, TITLE_FAILED, TITLE_FAILED_COLOR
    except ImportError:
        TITLE_SUCCESS, TITLE_SUCCESS_COLOR = ('Thành công', '#15a85f')
        TITLE_WARNING, TITLE_WARNING_COLOR = ('Cảnh báo', '#f7b503')
        TITLE_FAILED, TITLE_FAILED_COLOR = ('Lỗi', '#db342e')
des = {'version': '1.0.0', 'credits': 'PhamTai', 'description': 'Treo (gửi lặp) nội dung từ kho scold vào nhóm hiện tại/nhóm theo link, hỗ trợ tag, chỉnh delay/size/màu.', 'category': 'Quản trị'}
def _project_root():
    d = os.path.dirname(os.path.abspath(__file__))
    for _ in range(8):
        if os.path.exists(os.path.join(d, 'main.py')) or os.path.exists(os.path.join(d, 'start.sh')):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    return os.getcwd()
TREO_DIR = os.path.join(_project_root(), 'modules', 'treo')
SETTINGS_FILE = os.path.join(TREO_DIR, 'settings.json')
IMG_CACHE_DIR = os.path.join(TREO_DIR, 'img_cache')
DEFAULT_DELAY_MS = 3000
DEFAULT_FONT_SIZE = 50
DEFAULT_COLOR_MODE = 'random'
MENTION_BATCH = 30
COLOR_MAP = {'1': '#db342e', '2': '#f7b503', '3': '#15a85f', '4': '#f27806', 'random': 'random'}
active_treo = {}
_lock = threading.Lock()
MAX_PICK_MEMBERS = 50
_pending_picks = {}
_saved_picks = {}
_pick_lock = threading.Lock()
def _onLoad(this):
    if getattr(this, '_treo_hooked_onMessage', False):
        return
    this._treo_hooked_onMessage = True
    original_onMessage = this.onMessage
    def _patched_onMessage(mid, userId, message, data, threadId, type):
        try:
            _maybe_consume_pick(this, userId, message, threadId, type)
        except Exception as e:
            print(f'[Treo] Lỗi xử lý lựa chọn tag: {e}')
        return original_onMessage(mid, userId, message, data, threadId, type)
    this.onMessage = _patched_onMessage
def _maybe_consume_pick(self, userId, message, threadId, type):
    key = (str(threadId), str(userId))
    with _pick_lock:
        pending = _pending_picks.get(key)
    if not pending:
        return
    text = (getattr(message, 'text', '') or '').strip()
    if not text:
        return
    if text.lower() in ('huỷ', 'huy', 'hủy', 'cancel'):
        with _pick_lock:
            _pending_picks.pop(key, None)
        notify(self, threadId, type, 'Đã huỷ chọn người tag.', title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    if not re.fullmatch('[\\d,\\s]+', text):
        return
    indices = sorted(set((int(x) for x in re.findall('\\d+', text))))
    members = pending['members']
    chosen = [members[i - 1] for i in indices if 1 <= i <= len(members)]
    if not chosen:
        notify(self, threadId, type, "Không có số thứ tự nào hợp lệ. Nhắn lại số thứ tự hoặc 'huỷ'.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    target_thread_id = pending['target_thread_id']
    ids = [uid for uid, _ in chosen]
    names = [name for _, name in chosen]
    with _pick_lock:
        _saved_picks[target_thread_id] = {'ids': ids, 'names': names}
        _pending_picks.pop(key, None)
    notify(self, threadId, type, f"Đã chọn {len(chosen)} người để tag ẩn: {', '.join(names)}\nGõ lệnh treo <số> {pending.get('link') or ''} on để bắt đầu.".strip(), title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
def load_settings():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return {'delay_ms': data.get('delay_ms', DEFAULT_DELAY_MS), 'font_size': data.get('font_size', DEFAULT_FONT_SIZE), 'color_mode': data.get('color_mode', DEFAULT_COLOR_MODE), 'tagall': data.get('tagall', False), 'forward_mode': data.get('forward_mode', False)}
        except Exception:
            pass
    return {'delay_ms': DEFAULT_DELAY_MS, 'font_size': DEFAULT_FONT_SIZE, 'color_mode': DEFAULT_COLOR_MODE, 'tagall': False, 'forward_mode': False}
def save_settings(settings):
    os.makedirs(TREO_DIR, exist_ok=True)
    with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
        json.dump(settings, f, indent=4, ensure_ascii=False)
def get_random_color():
    return _random.choice(['#db342e', '#f7b503', '#15a85f', '#f27806'])
def get_color(color_mode):
    if color_mode == 'random':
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
    return text.replace('\r\n', '\n').replace('\r', '\n')
def _build_message(noidung, target_ids, target_names, color_mode, font_size):
    noidung = _normalize_newlines(noidung.strip())
    color = get_color(color_mode)
    mention_objs = []
    if target_ids and target_names:
        mention_texts = [f'@{name}' for name in target_names]
        full_text = ' '.join(mention_texts) + f' {noidung}'
        cursor = 0
        for uid, name in zip(target_ids, target_names):
            tag = f'@{name}'
            mention_objs.append(Mention(uid, length=_utf16_len_safe(tag), offset=cursor, auto_format=False))
            cursor += _utf16_len_safe(tag) + 1
    else:
        full_text = noidung
    style_len = _utf16_len_safe(full_text)
    styles = [MessageStyle(offset=0, length=style_len, style='color', color=color, auto_format=False), MessageStyle(offset=0, length=style_len, style='bold', auto_format=False), MessageStyle(offset=0, length=style_len, style='font', size=font_size, auto_format=False)]
    return (full_text, mention_objs, styles)
def _build_forward_text(noidung, target_names):
    noidung = _normalize_newlines(noidung.strip())
    if target_names:
        tag_text = ' '.join((f'@{name}' for name in target_names))
        return f'{tag_text} {noidung}'
    return noidung
def _treo_loop(self, target_thread_id, target_thread_type, file_name, gen, notify_thread_id=None, notify_thread_type=None):
    fail_count = 0
    is_first_send = [True]
    def _report_fail(e):
        nonlocal fail_count
        fail_count += 1
        if fail_count == 3 and notify_thread_id:
            notify(self, notify_thread_id, notify_thread_type or target_thread_type, f'Treo tại nhóm {target_thread_id} đang gửi liên tục thất bại: {e}\nCó thể do nhóm chặn nội dung (qr/link) hoặc bot không còn quyền gửi tin.', title='Cảnh báo', title_color='#f27806')
    while True:
        with _lock:
            info = active_treo.get(target_thread_id)
            if not info or not info.get('running') or info.get('gen') != gen:
                return
            delay_ms = info.get('delay_ms', DEFAULT_DELAY_MS)
            font_size = info.get('font_size', DEFAULT_FONT_SIZE)
            color_mode = info.get('color_mode', DEFAULT_COLOR_MODE)
            target_ids = list(info.get('target_ids') or [])
            target_names = list(info.get('target_names') or [])
        ngon_list = load_ngon(file_name)
        if not ngon_list:
            stop_treo(target_thread_id)
            return
        for noidung in ngon_list:
            with _lock:
                info = active_treo.get(target_thread_id)
                if not info or not info.get('running') or info.get('gen') != gen:
                    return
            noidung = (noidung or '').strip()
            if not noidung:
                continue
            settings = load_settings()
            tagall = settings.get('tagall', False)
            forward_mode = settings.get('forward_mode', False)
            img_info = decode_image_entry(noidung)
            if img_info:
                local_path, caption = img_info
                hidden_ids = list(target_ids)
                if tagall:
                    member_ids = get_all_members_in_group(self, target_thread_id)
                    member_ids = [m for m in member_ids if m != str(self.uid)][:MENTION_BATCH]
                    for m in member_ids:
                        if m not in hidden_ids:
                            hidden_ids.append(m)
                cap_text, hidden_mentions = build_hidden_tag_suffix(caption or '', hidden_ids)
                cap_mention_field = None
                if hidden_mentions:
                    cap_mention_field = MultiMention(hidden_mentions) if len(hidden_mentions) > 1 else hidden_mentions[0]
                cap_msg = Message(text=cap_text, mention=cap_mention_field) if cap_text or cap_mention_field else None
                if not os.path.exists(local_path):
                    print(f"[Treo] Bỏ qua 1 mục ẢNH — file cache không còn (đã 'treo clean'? cần 'treo add' lại): {local_path}")
                else:
                    try:
                        self.sendLocalImage(local_path, target_thread_id, target_thread_type, message=cap_msg)
                        fail_count = 0
                    except Exception as e:
                        print(f'[Treo] Lỗi gửi ảnh ({target_thread_id}): {e}')
                        _report_fail(e)
                time.sleep(delay_ms / 1000)
                continue
            has_tag = bool(target_ids) or bool(tagall)
            use_forward = bool(forward_mode) and (not has_tag)
            if not use_forward or is_first_send[0]:
                full_text, mention_objs, styles = _build_message(noidung, target_ids, target_names, color_mode, font_size)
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
                    is_first_send[0] = False
                except Exception as e:
                    print(f'[Treo] Lỗi gửi tin seed ({target_thread_id}): {e}')
                    _report_fail(e)
                time.sleep(delay_ms / 1000)
                continue
            forward_names = list(target_names)
            if tagall:
                member_ids = get_all_members_in_group(self, target_thread_id)
                member_ids = [m for m in member_ids if m != str(self.uid)][:MENTION_BATCH]
                extra_names = [get_user_name(self, m) for m in member_ids if m not in target_ids]
                forward_names = forward_names + extra_names
            forward_text = _build_forward_text(noidung, forward_names)
            if '\r' in noidung:
                print(f'[Treo] Ngôn có xuống dòng kiểu Windows (\\r) -> đã chuẩn hoá trước khi gửi tới {target_thread_id}.')
            try:
                sendMessageForward(self, Message(text=forward_text), target_thread_id, target_thread_type)
                fail_count = 0
            except Exception as e:
                print(f'[Treo] Lỗi gửi tin ({target_thread_id}): {e}')
                _report_fail(e)
            time.sleep(delay_ms / 1000)
def start_treo(self, target_thread_id, target_thread_type, file_idx, file_name, link, delay_ms, font_size, color_mode, target_ids, target_names, notify_thread_id=None, notify_thread_type=None):
    with _lock:
        prev = active_treo.get(target_thread_id)
        gen = prev.get('gen', 0) + 1 if prev else 0
        active_treo[target_thread_id] = {'running': True, 'gen': gen, 'file_index': file_idx, 'file_name': file_name, 'link': link, 'delay_ms': delay_ms, 'font_size': font_size, 'color_mode': color_mode, 'target_ids': target_ids, 'target_names': target_names}
    t = threading.Thread(target=_treo_loop, args=(self, target_thread_id, target_thread_type, file_name, gen, notify_thread_id, notify_thread_type), daemon=True)
    with _lock:
        active_treo[target_thread_id]['thread'] = t
    t.start()
def stop_treo(thread_id):
    with _lock:
        info = active_treo.get(thread_id)
        if not info or not info.get('running'):
            return False
        info['running'] = False
        info['gen'] = info.get('gen', 0) + 1
    return True
def stop_all_treo():
    count = 0
    with _lock:
        for tid, info in active_treo.items():
            if info.get('running'):
                info['running'] = False
                info['gen'] = info.get('gen', 0) + 1
                count += 1
    return count
def _active_treo_sorted():
    with _lock:
        items = [(tid, dict(info)) for tid, info in active_treo.items() if info.get('running')]
    items.sort(key=lambda x: x[0])
    return items
def _build_guide_text(self, settings, status_text, files):
    p = self.prefix
    color_now = settings.get('color_mode', DEFAULT_COLOR_MODE)
    color_label = {'1': 'Đỏ (#DB342E)', '2': 'Vàng (#F7B503)', '3': 'Xanh lá (#15A85F)', '4': 'Cam (#F27806)', 'random': 'Random'}.get(str(color_now), str(color_now))
    running_now = bool(_active_treo_sorted())
    state_label = 'Đang bật' if running_now else 'Đang tắt'
    return f"Treo [Binz]\nTrạng thái: {state_label}\nDelay: {settings['delay_ms']}ms\nMàu: {color_label}\nKho: {len(files)} file\n{p}treo <stt> [@user/reply] - Bật treo (tag hoặc không, xem stt qua '{p}treo list')\n{p}treo <stt> off - Tắt treo tại nhóm này\n{p}treo off <stt> - Tắt 1 treo bất kỳ (xem DS bên dưới)\n{p}treo stopall - Tắt toàn bộ treo đang chạy\n{p}treo delay <ms> - Chỉnh tốc độ gửi\n{p}treo color <1-4|random> - Chọn màu (1=đỏ 2=vàng 3=xanh lá 4=cam)\n{p}treo list [p<trang>] - Xem kho file (10 file/trang)\n{p}treo list <stt> [p<trang>] - Xem nội dung file (15 dòng/trang)\n{p}treo add <ngôn> - Thêm ngôn vào kho\n{p}treo help - Xem đầy đủ mọi lệnh\nĐang treo:\n{status_text}"
def _build_guide_text_full(self, settings, status_text, files):
    file_list = '\n'.join([f'   {i + 1}. {f} ({count_ngon_fast(f)} nội dung)' for i, f in enumerate(files)]) if files else '   (Kho scold chưa có file — dùng {}scold create <tên>)'.format(self.prefix)
    p = self.prefix
    return f"Treo [Binz]\nDelay: {settings['delay_ms']}ms\nSize: {settings['font_size']}px\nMàu: {settings['color_mode']}\nTagall: {('Bật' if settings.get('tagall', False) else 'Tắt')}\nForward: {('Bật (KHÔNG tag/màu)' if settings.get('forward_mode', False) else 'Tắt (giữ tag/màu)')}\n{p}treo list [p<trang>] - Xem kho file (10 file/trang, dùng chung với scold)\n{p}treo list <stt> [p<trang>] - Xem nội dung file (15 dòng/trang)\n{p}treo list <link nhóm> - Xem + chọn số thứ tự thành viên nhóm đó để tag ẩn\n{p}treo add <ngôn> - Thêm ngôn vào kho (hoặc rep tin nhắn cần thêm)\n{p}treo add (reply ảnh) [chữ kèm theo] - Thêm 1 mục ẢNH vào kho\n{p}treo add <link ảnh> [chữ kèm theo] - Thêm ẢNH từ link vào kho\n{p}treo clean - Xoá cache ảnh đã tải (dùng lại 'treo add' để thêm lại)\n{p}treo delay <ms> - Đặt delay giữa mỗi tin\n{p}treo size <px> - Đặt cỡ chữ mặc định\n{p}treo color <1-4|random> - Đặt màu chữ (1=đỏ 2=vàng 3=xanh lá 4=cam)\n{p}treo tagall [on/off] - Bật/tắt tag ẩn toàn bộ thành viên nhóm\n{p}treo w [on/off] - Bật/tắt gửi qua forward (BẬT = nhanh hơn nhưng MẤT tag/màu, chỉ dùng khi treo không tag)\n{p}treo <stt> [@tag...] - Bật treo tại nhóm hiện tại (tag trực tiếp hoặc reply tin ai đó)\n{p}treo <stt> off - Tắt treo tại nhóm hiện tại\n{p}treo off <stt danh sách> - Tắt 1 treo bất kỳ theo số trong danh sách bên dưới\n{p}treo <stt> <link nhóm> [@tag...] - Bật treo tại nhóm theo link\n{p}treo stopall - Tắt toàn bộ treo đang chạy\nĐang treo:\n{status_text}\nKho file ({len(files)}):\n{file_list}"
def handle_treo_command(self, message, data, userId, threadId, thread_type):
    raw = getattr(message, 'text', '') or ''
    parts = raw.split()
    settings = load_settings()
    if len(parts) < 2:
        running_items = _active_treo_sorted()
        if running_items:
            lines = []
            for i, (tid, info) in enumerate(running_items, 1):
                tag_info = f" — tag: {', '.join(info.get('target_names') or [])}" if info.get('target_names') else ''
                lines.append(f"   {i}. Nhóm {tid} — file: {info.get('file_name')} — delay: {info.get('delay_ms')}ms — size: {info.get('font_size')}px — màu: {info.get('color_mode')}{tag_info}")
            status_text = '\n'.join(lines) + "\n(Dùng 'treo off <stt>' để tắt riêng 1 nhóm theo số thứ tự trên)"
        else:
            status_text = '   (Không có treo nào đang chạy)'
        files = get_list_files()
        notify(self, threadId, thread_type, _build_guide_text(self, settings, status_text, files), title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    sub = parts[1].lower()
    if sub == 'help':
        running_items = _active_treo_sorted()
        if running_items:
            lines = []
            for i, (tid, info) in enumerate(running_items, 1):
                tag_info = f" — tag: {', '.join(info.get('target_names') or [])}" if info.get('target_names') else ''
                lines.append(f"   {i}. Nhóm {tid} — file: {info.get('file_name')} — delay: {info.get('delay_ms')}ms — size: {info.get('font_size')}px — màu: {info.get('color_mode')}{tag_info}")
            status_text = '\n'.join(lines) + "\n(Dùng 'treo off <stt>' để tắt riêng 1 nhóm theo số thứ tự trên)"
        else:
            status_text = '   (Không có treo nào đang chạy)'
        files = get_list_files()
        notify(self, threadId, thread_type, _build_guide_text_full(self, settings, status_text, files), title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    if sub in ('list', 'ds') and len(parts) >= 3 and (parts[2].startswith('https://zalo.me/g/') or parts[2].startswith('http://zalo.me/g/')):
        link = parts[2]
        target_thread_id, err = resolve_group_id(self, link)
        if err:
            notify(self, threadId, thread_type, err, title=TITLE_FAILED, title_color=TITLE_FAILED_COLOR)
            return
        member_ids = get_all_members_in_group(self, target_thread_id)
        member_ids = [m for m in member_ids if m != str(self.uid)]
        if not member_ids:
            notify(self, threadId, thread_type, 'Không lấy được danh sách thành viên nhóm từ link này (bot phải đang ở trong nhóm đó).', title=TITLE_FAILED, title_color=TITLE_FAILED_COLOR)
            return
        truncated = len(member_ids) > MAX_PICK_MEMBERS
        member_ids = member_ids[:MAX_PICK_MEMBERS]
        members = [(uid, get_user_name(self, uid)) for uid in member_ids]
        with _pick_lock:
            _pending_picks[str(threadId), str(userId)] = {'target_thread_id': target_thread_id, 'members': members, 'link': link, 'ts': time.time()}
        list_text = '\n'.join([f'   {i + 1}. {name}' for i, (uid, name) in enumerate(members)])
        more_note = f'\n(còn {len(member_ids)}+ người, chỉ hiện {MAX_PICK_MEMBERS} người đầu)' if truncated else ''
        notify(self, threadId, thread_type, f"Thành viên nhóm ({len(members)}):\n{list_text}{more_note}\n\nNhắn số thứ tự người cần tag, hoặc 'huỷ' để bỏ qua.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    if sub in ('list', 'ds'):
        files = get_list_files()
        if not files:
            notify(self, threadId, thread_type, 'Kho scold chưa có file nào. Dùng {}scold create <tên> để tạo.'.format(self.prefix), title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        args = parts[2:]
        if args and args[0].isdigit() and (1 <= int(args[0]) <= len(files)):
            idx = int(args[0]) - 1
            file_name = files[idx]
            page, _ = parse_page_after(args[1:])
            total = count_ngon_fast(file_name)
            if total == 0:
                notify(self, threadId, thread_type, f"File '{file_name}' không có nội dung nào.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
                return
            total_pages = max(1, (total + LIST_LINES_PER_PAGE - 1) // LIST_LINES_PER_PAGE)
            page = min(page, total_pages)
            start = (page - 1) * LIST_LINES_PER_PAGE
            chunk = load_ngon(file_name)[start:start + LIST_LINES_PER_PAGE]
            list_text = '\n'.join([f'   {start + i + 1}. {short_line(ng)}' for i, ng in enumerate(chunk)])
            more = f'\nXem tiếp: {self.prefix}treo list {idx + 1} p{page + 1}' if page < total_pages else ''
            notify(self, threadId, thread_type, f"Nội dung file '{file_name}' (trang {page}/{total_pages} - {total} nội dung):\n{list_text}{more}", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        page, _ = parse_page_after(args)
        total_pages = max(1, (len(files) + LIST_FILES_PER_PAGE - 1) // LIST_FILES_PER_PAGE)
        page = min(page, total_pages)
        start = (page - 1) * LIST_FILES_PER_PAGE
        chunk = files[start:start + LIST_FILES_PER_PAGE]
        list_text = '\n'.join([f'   {start + i + 1}. {f} ({count_ngon_fast(f)} nội dung)' for i, f in enumerate(chunk)])
        more = f'\nXem tiếp: {self.prefix}treo list p{page + 1}' if page < total_pages else ''
        foot = f'\nXem nội dung: {self.prefix}treo list <stt> | Bật treo: {self.prefix}treo <stt> [@tag/reply]'
        notify(self, threadId, thread_type, f'Danh sách file kho scold (trang {page}/{total_pages} - {len(files)} file):\n{list_text}{more}{foot}', title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    if sub in ('off', 'tha'):
        if len(parts) >= 3 and parts[2].isdigit():
            stt = int(parts[2])
            running_items = _active_treo_sorted()
            if stt < 1 or stt > len(running_items):
                notify(self, threadId, thread_type, f"STT không hợp lệ. Gõ 'treo' để xem danh sách (hiện có {len(running_items)} treo đang chạy).", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
                return
            target_tid = running_items[stt - 1][0]
            ok = stop_treo(target_tid)
            notify(self, threadId, thread_type, f'Đã tắt treo #{stt} (nhóm {target_tid}).' if ok else 'Treo đó đã tắt từ trước.', title=TITLE_SUCCESS if ok else TITLE_WARNING, title_color=TITLE_SUCCESS_COLOR if ok else TITLE_WARNING_COLOR)
            return
        ok = stop_treo(str(threadId))
        notify(self, threadId, thread_type, 'Đã tắt treo tại nhóm này.' if ok else 'Nhóm này hiện không có treo nào đang chạy.', title=TITLE_SUCCESS if ok else TITLE_WARNING, title_color=TITLE_SUCCESS_COLOR if ok else TITLE_WARNING_COLOR)
        return
    if sub == 'delay':
        if len(parts) < 3:
            notify(self, threadId, thread_type, f"Cú pháp: treo delay <ms>. Hiện tại: {settings['delay_ms']}ms", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        try:
            val = max(200, int(float(parts[2])))
            settings['delay_ms'] = val
            save_settings(settings)
            notify(self, threadId, thread_type, f'Đã đặt delay mặc định: {val}ms.', title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
        except ValueError:
            notify(self, threadId, thread_type, 'Giá trị delay không hợp lệ.', title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    if sub == 'size':
        if len(parts) < 3:
            notify(self, threadId, thread_type, f"Cú pháp: treo size <px>. Hiện tại: {settings['font_size']}px", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        try:
            val = max(12, min(100, int(parts[2])))
            settings['font_size'] = val
            save_settings(settings)
            notify(self, threadId, thread_type, f'Đã đặt cỡ chữ mặc định: {val}px.', title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
        except ValueError:
            notify(self, threadId, thread_type, 'Giá trị size không hợp lệ.', title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    if sub == 'color':
        if len(parts) < 3:
            notify(self, threadId, thread_type, f"Cú pháp: treo color <1-4|random>\n   1=đỏ  2=vàng  3=xanh lá  4=cam  random=ngẫu nhiên\nHiện tại: {settings['color_mode']}", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        val = parts[2].lower()
        if val not in ('1', '2', '3', '4', 'random'):
            notify(self, threadId, thread_type, 'Chỉ chấp nhận 1, 2, 3, 4 hoặc random.', title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        settings['color_mode'] = val
        save_settings(settings)
        notify(self, threadId, thread_type, f'Đã đặt màu mặc định: {val}.', title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
        return
    if sub == 'add':
        rest = parts[2:]
        typed_text = ' '.join(rest).strip()
        photo_url = get_quote_photo_url(data)
        if photo_url:
            local_path = download_image(photo_url, IMG_CACHE_DIR)
            if not local_path:
                notify(self, threadId, thread_type, 'Tải ảnh thất bại, thử lại sau.', title=TITLE_FAILED, title_color=TITLE_FAILED_COLOR)
                return
            entry = encode_image_entry(local_path, typed_text)
            ngon_list = load_ngon(DEFAULT_NGON_FILE)
            ngon_list.append(entry)
            save_ngon(DEFAULT_NGON_FILE, ngon_list)
            notify(self, threadId, thread_type, f"Đã thêm 1 mục ẢNH{(f' (kèm chữ: {typed_text})' if typed_text else '')}\nFile: {DEFAULT_NGON_FILE}", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
            return
        if rest and re.match('^https?://\\S+$', rest[0], re.IGNORECASE) and (not rest[0].startswith(('https://zalo.me/g/', 'http://zalo.me/g/'))):
            img_link = rest[0]
            caption = ' '.join(rest[1:]).strip()
            local_path = download_image(img_link, IMG_CACHE_DIR)
            if not local_path:
                notify(self, threadId, thread_type, 'Tải ảnh từ link thất bại, kiểm tra lại link.', title=TITLE_FAILED, title_color=TITLE_FAILED_COLOR)
                return
            entry = encode_image_entry(local_path, caption)
            ngon_list = load_ngon(DEFAULT_NGON_FILE)
            ngon_list.append(entry)
            save_ngon(DEFAULT_NGON_FILE, ngon_list)
            notify(self, threadId, thread_type, f"Đã thêm 1 mục ẢNH từ link{(f' (kèm chữ: {caption})' if caption else '')}\nFile: {DEFAULT_NGON_FILE}", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
            return
        quote_text = _extract_quote_text(data)
        if quote_text:
            ngon = quote_text
        elif typed_text:
            ngon = typed_text
        else:
            notify(self, threadId, thread_type, 'Vui lòng nhập ngôn, reply ảnh, dán link ảnh, hoặc rep tin nhắn cần thêm.\nCú pháp: {}treo add <ngôn>'.format(self.prefix), title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
            return
        ngon_list = load_ngon(DEFAULT_NGON_FILE)
        ngon_list.append(ngon)
        save_ngon(DEFAULT_NGON_FILE, ngon_list)
        notify(self, threadId, thread_type, f'Đã thêm ngôn : {ngon}\nFile: {DEFAULT_NGON_FILE}', title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
        return
    if sub == 'clean':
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
            notify(self, threadId, thread_type, f'Lỗi khi xoá cache: {e}', title=TITLE_FAILED, title_color=TITLE_FAILED_COLOR)
            return
        notify(self, threadId, thread_type, f"Đã xoá cache ảnh ({removed} file). Các mục ẢNH đã thêm trước đó sẽ không gửi được nữa cho tới khi 'treo add' lại.", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
        return
    if sub == 'tagall':
        if len(parts) < 3:
            current = 'Bật' if settings.get('tagall', False) else 'Tắt'
            notify(self, threadId, thread_type, f'Tag all hiện tại: {current}', title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        else:
            value = parts[2].lower()
            settings['tagall'] = value == 'on'
            save_settings(settings)
            notify(self, threadId, thread_type, f"Tag all đã đặt thành: {('Bật' if settings['tagall'] else 'Tắt')}", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
        return
    if sub == 'w':
        if len(parts) < 3:
            current = 'Bật' if settings.get('forward_mode', True) else 'Tắt'
            notify(self, threadId, thread_type, f'Gửi qua forward hiện tại: {current}', title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        else:
            value = parts[2].lower()
            settings['forward_mode'] = value == 'on'
            save_settings(settings)
            notify(self, threadId, thread_type, f"Gửi qua forward đã đặt thành: {('Bật' if settings['forward_mode'] else 'Tắt')}", title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
        return
    if sub == 'stopall':
        count = stop_all_treo()
        notify(self, threadId, thread_type, f'Đã tắt {count} treo đang chạy.' if count else 'Không có treo nào đang chạy.', title=TITLE_SUCCESS if count else TITLE_WARNING, title_color=TITLE_SUCCESS_COLOR if count else TITLE_WARNING_COLOR)
        return
    if not sub.isdigit():
        notify(self, threadId, thread_type, "Cú pháp: treo <số file> [@tag/reply] | treo <số file> <link nhóm> | treo <số file> off. Gõ 'treo' để xem hướng dẫn.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    file_idx = int(sub) - 1
    files = get_list_files()
    if file_idx < 0 or file_idx >= len(files):
        notify(self, threadId, thread_type, "Số file không hợp lệ. Gõ 'treo list' để xem danh sách.", title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    file_name = files[file_idx]
    remaining = parts[2:]
    action = 'on'
    for tok in remaining:
        if tok.lower() in ('off', 'tha'):
            action = 'off'
            break
    link = None
    for tok in remaining:
        if tok.startswith('https://zalo.me/g/') or tok.startswith('http://zalo.me/g/'):
            link = tok
            break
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
        notify(self, threadId, thread_type, 'Treo chỉ hoạt động trong NHÓM, không dùng được ở chat riêng.', title=TITLE_WARNING, title_color=TITLE_WARNING_COLOR)
        return
    if action == 'on':
        tagged_ids = list(extractUids(data) or [])
        if not tagged_ids:
            try:
                q = getattr(data, 'quote', None)
                if isinstance(data, dict):
                    q = q or data.get('quote')
                oid = None
                if q is not None:
                    oid = q.get('ownerId') if isinstance(q, dict) else getattr(q, 'ownerId', None)
                if oid and str(oid) != str(self.uid):
                    tagged_ids = [str(oid)]
            except Exception:
                pass
        tagged_names = [get_user_name(self, uid) for uid in tagged_ids]
        if not tagged_ids:
            with _pick_lock:
                saved = _saved_picks.get(target_thread_id)
            if saved:
                tagged_ids = saved['ids']
                tagged_names = saved['names']
        start_treo(self, target_thread_id, target_thread_type, file_idx, file_name, link, delay_ms=settings['delay_ms'], font_size=settings['font_size'], color_mode=settings['color_mode'], target_ids=tagged_ids, target_names=tagged_names, notify_thread_id=str(threadId), notify_thread_type=thread_type)
        if link:
            notify(self, threadId, thread_type, f'Đang treo trong link nhóm stt {file_idx + 1}', title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
        else:
            notify(self, threadId, thread_type, f'Đã bật treo file stt {file_idx + 1} tại nhóm này.', title=TITLE_SUCCESS, title_color=TITLE_SUCCESS_COLOR)
    else:
        ok = stop_treo(target_thread_id)
        notify(self, threadId, thread_type, 'Đã tắt treo.' if ok else 'Nhóm đó hiện không có treo nào đang chạy.', title=TITLE_SUCCESS if ok else TITLE_WARNING, title_color=TITLE_SUCCESS_COLOR if ok else TITLE_WARNING_COLOR)
dependencies = {'name': 'treo', 'permission': PermissionLevel.BOT_ADMIN.value, 'cooldown': 4, 'description': 'Gửi lặp (treo) nội dung từ kho scold vào nhóm hiện tại/nhóm theo link, hỗ trợ tag, chỉnh delay/size/màu.', 'alias': ['treo'], 'onLoad': _onLoad, 'main': handle_treo_command}