from app.core.index import *
import random
import re
import unicodedata
import threading
import time
import json
import os
TBANK_SPAM_FILE = "tbank_spam.json"
_running_spam: dict = {}
from src.command.chat_bot.Scold import (
    get_list_files, load_ngon, save_ngon,
)
def _save_new_stk_file(entries):
    files = set(get_list_files())
    while True:
        file_name = f"stk_{random.randint(100000, 999999)}.txt"
        if file_name not in files:
            break
    save_ngon(file_name, entries)
    return file_name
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
BANK_BIN_MAP = {
    "agribank":      ("Ngân hàng Agribank",      "970405"),
    "vietcombank":   ("Ngân hàng Vietcombank",   "970436"),
    "vcb":           ("Ngân hàng Vietcombank",   "970436"),
    "bidv":          ("Ngân hàng BIDV",          "970418"),
    "vietinbank":    ("Ngân hàng VietinBank",    "970415"),
    "techcombank":   ("Ngân hàng Techcombank",   "970407"),
    "tcb":           ("Ngân hàng Techcombank",   "970407"),
    "mbbank":        ("Ngân hàng MB Bank",       "970422"),
    "mb":            ("Ngân hàng MB Bank",       "970422"),
    "acb":           ("Ngân hàng ACB",           "970416"),
    "vpbank":        ("Ngân hàng VPBank",        "970432"),
    "sacombank":     ("Ngân hàng Sacombank",     "970403"),
    "tpbank":        ("Ngân hàng TPBank",        "970423"),
    "hdbank":        ("Ngân hàng HDBank",        "970437"),
    "shb":           ("Ngân hàng SHB",           "970443"),
    "eximbank":      ("Ngân hàng Eximbank",      "970431"),
    "msb":           ("Ngân hàng MSB",           "970426"),
    "vib":           ("Ngân hàng VIB",           "970441"),
    "seabank":       ("Ngân hàng SeABank",       "970440"),
    "ocb":           ("Ngân hàng OCB",           "970448"),
    "scb":           ("Ngân hàng SCB",           "970429"),
    "lienvietpostbank": ("Ngân hàng LienVietPostBank", "970449"),
    "lpbank":        ("Ngân hàng LienVietPostBank", "970449"),
    "namabank":      ("Ngân hàng Nam Á Bank",    "970428"),
    "dongabank":     ("Ngân hàng Đông Á Bank",   "970406"),
}
DEFAULT_BANK_KEY = "agribank"
def _strip_diacritics(text: str) -> str:
    text = text.replace("đ", "d").replace("Đ", "D")
    normalized = unicodedata.normalize("NFD", text)
    return "".join(ch for ch in normalized if unicodedata.category(ch) != "Mn")
def _random_account_number() -> str:
    length = random.randint(10, 13)
    first = random.choice("123456789")
    rest = "".join(random.choice("0123456789") for _ in range(length - 1))
    return first + rest
def _random_owner_name() -> str:
    names = [
        "AHAHAJAI", "NGUYEN VAN A", "TRAN THI B", "LE VAN C", "PHAM THI D",
        "HOANG VAN E", "NGUYEN THI F", "TRAN VAN G", "LE THI H", "PHAM VAN I",
        "HOANG THI K", "DANG VAN L", "BUI THI M", "DO VAN N", "HO THI P",
        "NGO VAN Q", "DUONG THI R", "LY VAN S", "VU THI T", "TRUONG VAN U",
        "QUACH THI V", "PHAN VAN W", "NGUYEN VAN X", "TRAN VAN Y", "LE VAN Z"
    ]
    return random.choice(names)
def _find_bank(query: str):
    q = _strip_diacritics(query).lower().replace(" ", "").replace("-", "")
    if not q:
        return None
    if q.startswith("nganhang"):
        q = q[len("nganhang"):]
    if not q:
        return None
    for key, (display, bin_code) in BANK_BIN_MAP.items():
        norm_key = _strip_diacritics(key).lower()
        norm_display = _strip_diacritics(display).lower().replace(" ", "").replace("-", "")
        if norm_display.startswith("nganhang"):
            norm_display = norm_display[len("nganhang"):]
        if q == norm_key or q == norm_display:
            return key, display, bin_code
    return None
def _is_admin(self, uid):
    try:
        from app.model.setting import read_settings
        settings = read_settings(self.uid)
        owner = str(settings.get("adminOwner") or "")
        if owner and str(uid) == owner:
            return True
        admins = settings.get("adminBot") or []
        if str(uid) in [str(a) for a in admins]:
            return True
        owners = settings.get("ownerAdmin") or []
        if str(uid) in [str(a) for a in owners]:
            return True
        owners_phu = settings.get("ownerPhuAdmin") or []
        if str(uid) in [str(a) for a in owners_phu]:
            return True
    except Exception:
        pass
    try:
        if str(uid) == str(self.uid):
            return True
    except Exception:
        pass
    return False
def _is_developer(self, uid):
    try:
        from app.model.setting import read_settings
        settings = read_settings(self.uid)
        devs = settings.get("developer", [])
        if str(uid) in [str(d) for d in devs]:
            return True
    except:
        pass
    return False
def _is_high_admin(self, uid):
    try:
        from app.model.setting import read_settings
        settings = read_settings(self.uid)
        high_admins = settings.get("highAdmin", [])
        if str(uid) in [str(h) for h in high_admins]:
            return True
    except:
        pass
    return False
def _is_admin_or_higher(self, uid):
    if _is_developer(self, uid):
        return True
    if _is_high_admin(self, uid):
        return True
    if _is_admin(self, uid):
        return True
    return False
def _is_high_admin_or_dev(self, uid):
    if _is_developer(self, uid):
        return True
    if _is_high_admin(self, uid):
        return True
    return False
def _get_user_name(self, uid):
    try:
        return self.userName(uid) or f"User {uid}"
    except:
        return f"User {uid}"
def _settings(self):
    return read_settings(self.uid)
def _save(self, settings):
    write_settings(self.uid, settings)
def _get_bank(self):
    settings = _settings(self)
    key = settings.get("tbankKey") or DEFAULT_BANK_KEY
    display, bin_code = BANK_BIN_MAP.get(key, BANK_BIN_MAP[DEFAULT_BANK_KEY])
    return key, display, bin_code
def _set_bank(self, key: str) -> None:
    settings = _settings(self)
    settings["tbankKey"] = key
    _save(self, settings)
def _get_fixed_name(self):
    return (_settings(self).get("tbankName") or "").strip()
def _set_fixed_name(self, name: str) -> None:
    settings = _settings(self)
    settings["tbankName"] = name.strip()
    _save(self, settings)
def _get_fixed_stk(self):
    return (_settings(self).get("tbankStk") or "").strip()
def _set_fixed_stk(self, stk: str) -> None:
    settings = _settings(self)
    settings["tbankStk"] = stk.strip()
    _save(self, settings)
def _get_spam_delay(self):
    return float(_settings(self).get("tbankDelay", 1.0))
def _set_spam_delay(self, delay: float):
    settings = _settings(self)
    settings["tbankDelay"] = delay
    _save(self, settings)
def _get_account_number(self):
    settings = _settings(self)
    stk_file = settings.get("tbankStkFile")
    if stk_file:
        entries = load_ngon(stk_file)
        if entries:
            return random.choice(entries)
    fixed_stk = _get_fixed_stk(self)
    if fixed_stk:
        return fixed_stk
    return _random_account_number()
def _next_account_number(key):
    files = get_list_files()
    if not files:
        return None
    cursor = _running_spam.get(key, {}).get("cursor") or {"file_idx": 0, "line_idx": 0}
    file_idx = cursor.get("file_idx", 0) % len(files)
    line_idx = cursor.get("line_idx", 0)
    attempts = 0
    while attempts < len(files):
        fname = files[file_idx]
        entries = load_ngon(fname)
        if entries and line_idx < len(entries):
            value = entries[line_idx]
            next_line_idx = line_idx + 1
            next_file_idx = file_idx
            if next_line_idx >= len(entries):
                next_line_idx = 0
                next_file_idx = (file_idx + 1) % len(files)
            if key in _running_spam:
                _running_spam[key]["cursor"] = {"file_idx": next_file_idx, "line_idx": next_line_idx}
            return value
        file_idx = (file_idx + 1) % len(files)
        line_idx = 0
        attempts += 1
    return None
def _get_bank_for_send(self):
    settings = _settings(self)
    if settings.get("tbankRandomBank", False):
        key = random.choice(list(BANK_BIN_MAP.keys()))
        display, bin_code = BANK_BIN_MAP[key]
        return key, display, bin_code
    return _get_bank(self)
def _resolve_target_name(self, data, userId, threadId) -> str:
    fixed = _get_fixed_name(self)
    if fixed:
        return fixed
    tagged_ids = extractUids(data)
    if tagged_ids:
        return self.userName(tagged_ids[0]) or "NGUOI DUNG"
    quote = getattr(data, "quote", None)
    if quote and getattr(quote, "ownerId", None):
        owner_name = getattr(quote, "ownerName", None)
        if owner_name:
            return owner_name
        return self.userName(str(quote.ownerId)) or "NGUOI DUNG"
    return self.userName(userId) or "NGUOI DUNG"
def _bank_list_text() -> str:
    return ", ".join(sorted({d for d, _ in BANK_BIN_MAP.values()}))
def _get_thread_id_from_link(self, link: str):
    link = link.strip()
    if not link.startswith("https://zalo.me/g/"):
        return None, "Link không hợp lệ"
    try:
        info = self.checkGroup(link)
        if not info or info.get("error_code"):
            err = info.get("error_message") if info else "Không rõ lỗi"
            return None, f"Lỗi: {err}"
        gid = info.get("groupId") or info.get("group_id") or info.get("gridId")
        if not gid:
            return None, "Không lấy được ID nhóm"
        return str(gid), None
    except Exception as e:
        return None, f"Lỗi: {e}"
def _resolve_thread_id(self, input_str: str):
    input_str = input_str.strip()
    if input_str.startswith("https://zalo.me/g/"):
        return _get_thread_id_from_link(self, input_str)
    if input_str.isdigit() and len(input_str) >= 10:
        return input_str, None
    return None, "Không nhận dạng được link hoặc UID"
def _send_bank_card(self, data, threadId: str, bank_display: str, account_number: str, holder_display: str, bin_code: str):
    try:
        return self.sendCardBank(
            data,
            banknum=account_number,
            nameAccBank=holder_display,
            bank=bank_display,
            bin_code=bin_code,
            threadId=threadId,
            type=ThreadType.GROUP,
        )
    except Exception as e:
        print(f"[TBANK] Lỗi sendCardBank: {e}")
        return False
def _spam_bank_loop(self, key: str, threadId: str, count: int, delay: float, name: str, data):
    try:
        sent = 0
        is_infinite = (count == -1)
        while True:
            if not _running_spam.get(key, {}).get("status", False):
                break
            if not is_infinite and sent >= count:
                break
            _, bank_display, bin_code = _get_bank_for_send(self)
            account_number = _next_account_number(key)
            if account_number is None:
                account_number = _get_account_number(self)
            holder_raw = name or _random_owner_name()
            holder_display = _strip_diacritics(holder_raw).upper()
            success = _send_bank_card(self, data, threadId, bank_display, account_number, holder_display, bin_code)
            if success:
                sent += 1
            else:
                print(f"[TBANK] ❌ {key}: Gửi thất bại")
            time.sleep(delay)
        if key in _running_spam:
            _running_spam[key]["status"] = False
            try:
                with open(TBANK_SPAM_FILE, "w", encoding="utf-8") as f:
                    json.dump(_running_spam, f, indent=2, ensure_ascii=False)
            except:
                pass
    except Exception as e:
        print(f"[TBANK] Lỗi spam: {e}")
        if key in _running_spam:
            _running_spam[key]["status"] = False
def _load_spam_config():
    try:
        if os.path.exists(TBANK_SPAM_FILE):
            with open(TBANK_SPAM_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
    except:
        pass
    return {}
def TbankCommand(self, message, data, userId, threadId, type):
    if not _is_high_admin_or_dev(self, userId):
        self.replyMessageStyle(
            "⚠️ Bạn không có quyền dùng lệnh này (chỉ High Admin/Developer).",
            data, threadId, type,
            color=MsgStyle.WARNING.value, title="WARNING"
        )
        return
    text = (getattr(message, "text", "") or "").strip()
    parts = text.split(maxsplit=2)
    sub = parts[1].lower() if len(parts) > 1 else ""
    arg = parts[2].strip() if len(parts) > 2 else ""
    if sub in ("menu", "help", "status"):
        _, bank_display, _ = _get_bank(self)
        fixed_name = _get_fixed_name(self) or "(tự lấy theo @tag/reply/bạn)"
        fixed_stk = _get_fixed_stk(self) or "(random mỗi lần)"
        delay = _get_spam_delay(self)
        active_count = sum(1 for v in _running_spam.values() if v.get("status", False))
        stk_file = _settings(self).get("tbankStkFile") or "(chưa chọn)"
        random_bank = "Bật" if _settings(self).get("tbankRandomBank", False) else "Tắt"
        self.replyMessageStyle(
            f"🏦 NH: {bank_display}\n"
            f"👤 Tên TK: {fixed_name}\n"
            f"🔢 STK: {fixed_stk}\n"
            f"📁 Tệp STK đang dùng: {stk_file}\n"
            f"🎲 Random bank: {random_bank}\n"
            f"⏱️ Delay: {delay}s\n"
            f"📊 Đang spam: {active_count} nhóm\n\n"
            f"• {self.prefix}tbank — gửi thẻ (tại nhóm hiện tại)\n"
            f"• {self.prefix}tbank <link/uid> — gửi thẻ vào nhóm khác\n"
            f"• {self.prefix}tbank setname <ngân hàng>\n"
            f"• {self.prefix}tbank set <tên chủ TK>\n"
            f"• {self.prefix}tbank setstk <số TK>\n"
            f"• {self.prefix}tbank random [on/off] — random ngân hàng mỗi lần gửi\n"
            f"• {self.prefix}tbank add — rep tin nhắn chứa STK để tạo tệp mới\n"
            f"• {self.prefix}tbank list — xem danh sách tệp STK\n"
            f"• {self.prefix}tbank eq <stt> — chọn tệp STK dùng khi gửi\n"
            f"• {self.prefix}tbank delay + <số>\n"
            f"• {self.prefix}tbank start <link/uid> [số_lần]\n"
            f"• {self.prefix}tbank spamlist\n"
            f"• {self.prefix}tbank stop <link/uid>\n"
            f"• {self.prefix}tbank stopall\n"
            f"• {self.prefix}tbank clear",
            data, threadId, type, color="gr", title="TBANK", userId=userId,
        )
        return
    if sub == "setname":
        if not arg:
            self.replyMessageStyle(
                f"⚠️ Thiếu tên NH!\nDùng: {self.prefix}tbank setname <tên NH>",
                data, threadId, type, color="r", title="TBANK", userId=userId,
            )
            return
        found = _find_bank(arg)
        if not found:
            self.replyMessageStyle(
                f"⚠️ Không nhận ra '{arg}'.\nHỗ trợ: {_bank_list_text()}",
                data, threadId, type, color="r", title="TBANK", userId=userId,
            )
            return
        key, display, _ = found
        _set_bank(self, key)
        self.replyMessageStyle(
            f"✅ Đã đặt NH: {display}",
            data, threadId, type, color="gr", title="TBANK", userId=userId,
        )
        return
    if sub in ("set", "setten", "setnameacc"):
        if not arg:
            self.replyMessageStyle(
                f"⚠️ Thiếu tên!\nVí dụ: {self.prefix}tbank set Pham Tai",
                data, threadId, type, color="r", title="TBANK", userId=userId,
            )
            return
        _set_fixed_name(self, arg)
        show = _strip_diacritics(arg).upper()
        self.replyMessageStyle(
            f"✅ Đã đặt tên: {show}",
            data, threadId, type, color="gr", title="TBANK", userId=userId,
        )
        return
    if sub in ("setstk", "stk", "setacc"):
        if not arg:
            self.replyMessageStyle(
                f"⚠️ Thiếu STK!\nVí dụ: {self.prefix}tbank setstk 9742761116526",
                data, threadId, type, color="r", title="TBANK", userId=userId,
            )
            return
        stk = re.sub(r"\s+", "", arg)
        if not stk.isdigit() or not (6 <= len(stk) <= 19):
            self.replyMessageStyle(
                "⚠️ STK phải là số 6–19 chữ số.",
                data, threadId, type, color="r", title="TBANK", userId=userId,
            )
            return
        _set_fixed_stk(self, stk)
        self.replyMessageStyle(
            f"✅ Đã đặt STK: {stk}",
            data, threadId, type, color="gr", title="TBANK", userId=userId,
        )
        return
    if sub == "delay":
        if not arg:
            self.replyMessageStyle(
                f"⚠️ Thiếu delay!\nVí dụ: {self.prefix}tbank delay 1.5",
                data, threadId, type, color="r", title="TBANK", userId=userId,
            )
            return
        delay_str = arg
        if delay_str.startswith("+"):
            delay_str = delay_str[1:].strip()
        try:
            delay = float(delay_str)
            if delay < 0.1:
                delay = 0.1
            if delay > 10:
                delay = 10
        except:
            self.replyMessageStyle(
                "⚠️ Delay phải là số (0.5, 1, 2.5...)",
                data, threadId, type, color="r", title="TBANK", userId=userId,
            )
            return
        _set_spam_delay(self, delay)
        self.replyMessageStyle(
            f"✅ Delay: {delay}s",
            data, threadId, type, color="gr", title="TBANK", userId=userId,
        )
        return
    if sub == "add":
        quote_text = _extract_quote_text(data)
        content = quote_text if quote_text else arg
        if not content:
            self.replyMessageStyle(
                f"⚠️ Vui lòng rep tin nhắn chứa STK cần thêm, hoặc: {self.prefix}tbank add <STK...>",
                data, threadId, type, color="r", title="TBANK", userId=userId,
            )
            return
        entries = [line.strip() for line in content.splitlines() if line.strip()]
        if not entries:
            self.replyMessageStyle(
                "⚠️ Không có nội dung hợp lệ để thêm.",
                data, threadId, type, color="r", title="TBANK", userId=userId,
            )
            return
        file_name = _save_new_stk_file(entries)
        self.replyMessageStyle(
            f"✅ Thành công\nĐã tạo tệp: {file_name}\n📊 Số STK: {len(entries)}",
            data, threadId, type, color="gr", title="TBANK", userId=userId,
        )
        return
    if sub == "list":
        files = get_list_files()
        if not files:
            self.replyMessageStyle(
                "📁 Không có file nào trong thư mục scold.",
                data, threadId, type, color="gr", title="TBANK", userId=userId,
            )
            return
        list_text = "\n".join([f"   {i+1}. {f} ({len(load_ngon(f))} ngôn)" for i, f in enumerate(files)])
        self.replyMessageStyle(
            f"📁 Danh sách file ({len(files)}):\n{list_text}",
            data, threadId, type, color="gr", title="TBANK", userId=userId,
        )
        return
    if sub == "eq":
        files = get_list_files()
        if not arg:
            current = _settings(self).get("tbankStkFile") or "(chưa chọn)"
            file_list_text = "\n".join([f"   {i+1}. {f} ({len(load_ngon(f))} ngôn)" for i, f in enumerate(files)]) if files else f"   (Chưa có file — dùng {self.prefix}tbank add hoặc {self.prefix}scold add)"
            self.replyMessageStyle(
                f"🔢 Tệp đang dùng: {current}\n📁 Danh sách ({len(files)}):\n{file_list_text}",
                data, threadId, type, color="gr", title="TBANK", userId=userId,
            )
            return
        if not arg.isdigit():
            self.replyMessageStyle("⚠️ Vui lòng nhập số thứ tự tệp.", data, threadId, type, color="r", title="TBANK", userId=userId)
            return
        idx = int(arg) - 1
        if idx < 0 or idx >= len(files):
            self.replyMessageStyle("⚠️ Số thứ tự không hợp lệ.", data, threadId, type, color="r", title="TBANK", userId=userId)
            return
        chosen = files[idx]
        settings = _settings(self)
        settings["tbankStkFile"] = chosen
        _save(self, settings)
        self.replyMessageStyle(
            f"✅ Đã chọn tệp: {chosen}\n🔢 Từ nay số tài khoản sẽ lấy ngẫu nhiên từ tệp này.",
            data, threadId, type, color="gr", title="TBANK", userId=userId,
        )
        return
    if sub == "random":
        settings = _settings(self)
        if not arg:
            current = "Bật" if settings.get("tbankRandomBank", False) else "Tắt"
            self.replyMessageStyle(f"🎲 Random bank hiện tại: {current}", data, threadId, type, color="gr", title="TBANK", userId=userId)
            return
        settings["tbankRandomBank"] = arg.strip().lower() == "on"
        _save(self, settings)
        self.replyMessageStyle(
            f"🎲 Random bank đã đặt: {'Bật' if settings['tbankRandomBank'] else 'Tắt'}",
            data, threadId, type, color="gr", title="TBANK", userId=userId,
        )
        return
    if sub == "start":
        if not arg:
            self.replyMessageStyle(
                f"⚠️ Thiếu link hoặc UID!\nVí dụ: {self.prefix}tbank start https://zalo.me/g/xxxxx\n"
                f"hoặc: {self.prefix}tbank start 12345678901234567",
                data, threadId, type, color="r", title="TBANK", userId=userId,
            )
            return
        parts_arg = arg.split()
        if len(parts_arg) < 1:
            self.replyMessageStyle(
                f"⚠️ Thiếu link/UID!",
                data, threadId, type, color="r", title="TBANK", userId=userId,
            )
            return
        input_str = parts_arg[0]
        count = -1
        if len(parts_arg) >= 2:
            try:
                c = int(parts_arg[1])
                if c > 0:
                    count = c
            except:
                pass
        threadId_target, err = _resolve_thread_id(self, input_str)
        if err:
            self.replyMessageStyle(
                f"⚠️ {err}",
                data, threadId, type, color="r", title="TBANK", userId=userId,
            )
            return
        if not threadId_target:
            self.replyMessageStyle(
                f"⚠️ Không nhận dạng được link/UID.",
                data, threadId, type, color="r", title="TBANK", userId=userId,
            )
            return
        key = input_str
        if _running_spam.get(key, {}).get("status", False):
            self.replyMessageStyle(
                f"⚠️ Đang spam vào nhóm này!",
                data, threadId, type, color="y", title="TBANK", userId=userId,
            )
            return
        name = _get_fixed_name(self) or "BOT TBANK"
        delay = _get_spam_delay(self)
        admin_name = _get_user_name(self, userId)
        files = get_list_files()
        start_file = _settings(self).get("tbankStkFile")
        start_file_idx = files.index(start_file) if start_file in files else 0
        _running_spam[key] = {
            "status": True,
            "threadId": threadId_target,
            "count": count,
            "delay": delay,
            "name": name,
            "start_time": time.time(),
            "cursor": {"file_idx": start_file_idx, "line_idx": 0},
        }
        try:
            with open(TBANK_SPAM_FILE, "w", encoding="utf-8") as f:
                json.dump(_running_spam, f, indent=2, ensure_ascii=False)
        except:
            pass
        threading.Thread(
            target=_spam_bank_loop,
            args=(self, key, threadId_target, count, delay, name, data),
            daemon=True
        ).start()
        msg = f"Bố {admin_name} Đã bắt đầu gửi bank vô box\n"
        msg += f"📌 Target: {key}\n"
        msg += f"👥 Group ID: {threadId_target}\n"
        msg += f"⏱️ Delay: {delay}s\n"
        msg += f"👤 Tên: {name}"
        if count != -1:
            msg += f"\n📌 Số Bank: {count}"
        self.replyMessageStyle(
            msg,
            data, threadId, type, color="gr", title="TBANK", userId=userId,
        )
        return
    if sub == "spamlist":
        active = []
        for key, info in _running_spam.items():
            if info.get("status", False):
                count = info.get("count", -1)
                count_display = "♾️" if count == -1 else str(count)
                active.append({
                    "key": key,
                    "count_display": count_display,
                    "delay": info.get("delay", 1.0),
                    "name": info.get("name", "BOT"),
                    "threadId": info.get("threadId", ""),
                    "sent": info.get("sent", 0)
                })
        if not active:
            self.replyMessageStyle(
                "📭 Không có nhóm nào đang spam.",
                data, threadId, type, color="gr", title="TBANK", userId=userId,
            )
            return
        msg = "📋 DANH SÁCH NHÓM ĐANG SPAM\n━━━━━━━━━━━━━━━━━\n"
        for i, item in enumerate(active, 1):
            msg += f"{i}. 📌 Target: {item['key']}\n"
            msg += f"   👥 ID: {item['threadId']}\n"
            msg += f"   📊 Số lượng: {item['count_display']}\n"
            msg += f"   ⏱️ Delay: {item['delay']}s\n"
            msg += f"   👤 Tên hiển thị: {item['name']}\n\n"
        self.replyMessageStyle(
            msg,
            data, threadId, type, color="gr", title="TBANK", userId=userId,
        )
        return
    if sub == "stop":
        if not arg:
            self.replyMessageStyle(
                f"⚠️ Thiếu link/UID!\nVí dụ: {self.prefix}tbank stop https://zalo.me/g/xxxxx",
                data, threadId, type, color="r", title="TBANK", userId=userId,
            )
            return
        key = arg.strip()
        if key not in _running_spam:
            self.replyMessageStyle(
                f"⚠️ Không tìm thấy target.",
                data, threadId, type, color="y", title="TBANK", userId=userId,
            )
            return
        if not _running_spam.get(key, {}).get("status", False):
            self.replyMessageStyle(
                f"⚠️ Target đã dừng.",
                data, threadId, type, color="y", title="TBANK", userId=userId,
            )
            return
        _running_spam[key]["status"] = False
        try:
            with open(TBANK_SPAM_FILE, "w", encoding="utf-8") as f:
                json.dump(_running_spam, f, indent=2, ensure_ascii=False)
        except:
            pass
        self.replyMessageStyle(
            f"🛑 ĐÃ DỪNG SPAM\n📌 Target: {key}",
            data, threadId, type, color="gr", title="TBANK", userId=userId,
        )
        return
    if sub == "stopall":
        stopped = 0
        for key in list(_running_spam.keys()):
            if _running_spam.get(key, {}).get("status", False):
                _running_spam[key]["status"] = False
                stopped += 1
        try:
            with open(TBANK_SPAM_FILE, "w", encoding="utf-8") as f:
                json.dump(_running_spam, f, indent=2, ensure_ascii=False)
        except:
            pass
        if stopped == 0:
            self.replyMessageStyle(
                "⚠️ Không có spam nào đang chạy.",
                data, threadId, type, color="y", title="TBANK", userId=userId,
            )
            return
        self.replyMessageStyle(
            f"Mới có tí đã dừng :~ \n✅ Đã dừng {stopped} nhóm rùi nhaaa /-ok /-ok",
            data, threadId, type, color="gr", title="TBANK", userId=userId,
        )
        return
    if sub in ("clear", "reset"):
        settings = _settings(self)
        settings.pop("tbankName", None)
        settings.pop("tbankStk", None)
        _save(self, settings)
        self.replyMessageStyle(
            "✅ Đã xóa tên/STK cố định.",
            data, threadId, type, color="gr", title="TBANK", userId=userId,
        )
        return
    target_threadId = str(threadId)
    target_type = type
    raw_sub = parts[1] if len(parts) > 1 else ""
    if raw_sub and (raw_sub.startswith("https://zalo.me/g/") or (raw_sub.isdigit() and len(raw_sub) >= 10)):
        resolved, err = _resolve_thread_id(self, raw_sub)
        if err:
            self.replyMessageStyle(f"⚠️ {err}", data, threadId, type, color="r", title="TBANK", userId=userId)
            return
        target_threadId = resolved
        target_type = ThreadType.GROUP
    _, bank_display, bin_code = _get_bank_for_send(self)
    account_number = _get_account_number(self)
    holder_raw = _resolve_target_name(self, data, userId, threadId)
    holder_display = _strip_diacritics(holder_raw).upper()
    success = _send_bank_card(self, data, target_threadId, bank_display, account_number, holder_display, bin_code)
    if not success:
        self.replyMessageStyle(
            "❌ Gửi thẻ lỗi!",
            data, threadId, type, color="r", title="TBANK", userId=userId,
        )
dependencies = {
    "name": "tbank",
    "permission": 0,
    "cooldown": 3,
    "description": "Gửi thẻ CK ngân hàng thật + Spam vào link/uid nhóm",
    "alias": ["bank"],
    "main": TbankCommand,
}