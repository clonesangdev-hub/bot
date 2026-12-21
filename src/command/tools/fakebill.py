import os
import json
import uuid
import time
import base64
import hashlib
import threading
import requests
from app.core.index import *

API_BASE = os.environ.get("SANGDEV_FAKEBILL_API", "https://sangdev.online/api/fakebill").rstrip("/")
VIP_KEY = os.environ.get("SANGDEV_FAKEBILL_KEY", "SANGDEV-PKPJ-9KXD-8929").strip()
API_HEADERS = {
    "User-Agent": "ZaloBot-FakeBill/1.0",
    "X-Machine-Id": "ZALO-BOT-01",
    "Content-Type": "application/json",
}
PENDING_TTL_SEC = 900  # 15 phút chờ user sửa JSON gửi lại


def _make_template(bank_name: str, data: dict) -> dict:
    return {
        "bank_name": bank_name,
        "data": data,
    }


TEMPLATES = {
    "vcb": _make_template(
        "Vietcombank (VCB)",
        {
            "theme": "ios4g",
            "time_dt": "19:43",
            "pin": "7",
            "bdsd": "0",
            "stkgui": "123456789",
            "sdc": 935000,
            "amount": 500000,
            "time_bill": "13:05 Thứ Bảy 19/12/2026",
            "stk_nhan": "1029384756",
            "name_nhan": "NGUYEN VAN A",
            "code": "Vietcombank",
            "bank_code": "vcb",
            "bank_nhan": "TMCP Ngoại Thương Việt Nam",
            "noidung": "CHUYEN TIEN DICH VU",
            "fee": "Miễn phí",
            "type": "1",
            "magiaodich": "83800713717",
        },
    ),
    "mb": _make_template(
        "MBBank (MB)",
        {
            "theme_bill": "macdinh",
            "theme": "ios4g",
            "time_dt": "19:43",
            "pin": "1",
            "bdsd": "0",
            "stkgui": "123456789",
            "sdc": 1200000,
            "amount": 500000,
            "time_bill": "13:05 - 19/12/2026",
            "name_nhan": "NGUYEN VAN A",
            "code": "MBBank (MB)",
            "code1": "MB",
            "stk_nhan": "0987654321",
            "noidung": "NGUYEN VAN B chuyen tien",
        },
    ),
    "tcb": _make_template(
        "Techcombank (VIP Mới)",
        {
            "time_dt": "17:27",
            "pin": "7",
            "bdsd": "0",
            "stkgui": "190312345678",
            "sdc": 2500000,
            "amount": 500000,
            "name_nhan": "NGUYEN VAN A",
            "stk_nhan": "1029384756",
            "bank_nhan": "TMCP Ngoại Thương VN",
            "noidung": "NGUYEN VAN B chuyen tien",
            "time_bill": "19 thg 12, 2026 lúc 13:05",
            "magiaodich": "FT24873033727466",
            "mathamchieu": "966331",
        },
    ),
    "bidv": _make_template(
        "BIDV",
        {
            "time_dt": "10:07",
            "pin": "7",
            "amount": 500000,
            "magiaodich": "977070",
            "name_nhan": "NGUYEN VAN A",
            "stk_nhan": "1029384756",
            "code": "VCB",
            "time_bill": "19/12/2026 13:05:40",
            "noidung": "NGUYEN VAN B chuyen tien",
        },
    ),
    "acb": _make_template(
        "ACB",
        {
            "time_dt": "12:08",
            "pin": "7",
            "bdsd": "0",
            "date_bill": "19/12/2026",
            "sdc": 1500000,
            "amount": 500000,
            "name_gui": "NGUYEN VAN B",
            "stkgui": "987654321",
            "name_nhan": "NGUYEN VAN A",
            "bank_nhan": "TMCP NGOAI THUONG VN",
            "stk_nhan": "1029384756",
            "time_bill": "19/12/2026 13:05:40",
            "magiaodich": "2561",
            "noidung": "NGUYEN VAN B CHUYEN TIEN",
        },
    ),
    "agribank": _make_template(
        "Agribank",
        {
            "time_dt": "12:08",
            "pin": "7",
            "amount": 500000,
            "magiaodich": "91157791",
            "name_nhan": "NGUYEN VAN A",
            "stk_nhan": "1029384756",
            "bank_nhan": "TMCP Ngoại Thương VN",
            "time_bill": "13:05 19/12/2026",
            "noidung": "NGUYEN VAN B chuyen tien",
        },
    ),
    "vietinbank": _make_template(
        "VietinBank",
        {
            "time_dt": "10:17",
            "pin": "7",
            "bdsd": "0",
            "time_bill": "13:05 19/12/2026",
            "magiaodich": "3DIZVWIWYN6THKO",
            "stkgui": "10987654321",
            "name_gui": "NGUYEN VAN B",
            "stk_nhan": "1029384756",
            "name_nhan": "NGUYEN VAN A",
            "bank_nhan": "TMCP Ngoại Thương Việt Nam",
            "amount": 500000,
            "noidung": "NGUYEN VAN B chuyen tien",
        },
    ),
    "tpbank": _make_template(
        "TPBank",
        {
            "time_dt": "19:15",
            "pin": "7",
            "amount": 500000,
            "name_gui": "NGUYEN VAN B",
            "stkgui": "987654321",
            "name_nhan": "NGUYEN VAN A",
            "stk_nhan": "1029384756",
            "bank_code": "vcb",
            "magiaodich": "WY10HCT61TIECWN",
            "noidung": "NGUYEN VAN B chuyen tien",
            "time_bill": "13:05:54, Ngày 19/12/2026",
        },
    ),
    "vpbank": _make_template(
        "VPBank",
        {
            "time_dt": "10:17",
            "pin": "7",
            "amount": 500000,
            "name_nhan": "NGUYEN VAN A",
            "stk_nhan": "1029384756",
            "bank_code": "vcb",
            "time_bill": "19/12/2026",
            "noidung": "NGUYEN VAN B chuyen tien",
            "magiaodich": "419193098",
        },
    ),
    "msb": _make_template(
        "MSB",
        {
            "time_dt": "14:48",
            "name_gui": "NGUYEN VAN B",
            "amount": 500000,
            "stk_nhan": "1029384756",
            "name_nhan": "NGUYEN VAN A",
            "noidung": "NGUYEN VAN B chuyen tien",
        },
    ),
    "momo": _make_template(
        "MoMo",
        {
            "time_dt": "10:17",
            "name_nhan": "NGUYEN VAN A",
            "amount": 500000,
            "time_bill": "19 thg 12, 2026 lúc 13:05",
            "magiaodich": "93277828744",
            "stk_nhan": "0912345678",
        },
    ),
    "binance": _make_template(
        "Binance",
        {
            "time_dt": "14:48",
            "amount": "100",
            "vnd": "2,540,000",
        },
    ),
    "bdsd": _make_template(
        "Biến Động Số Dư (BDSD)",
        {
            "bank_choice": "Vietcombank",
            "bdsd_type": "trutien",
            "stkgui": "1029384756",
            "amount": 500000,
            "sdc": 4500000,
            "time_dt": "13:05",
            "time_bill": "19/12/2026",
            "noidung": "NGUYEN VAN B chuyen tien",
            "pin": "7",
        },
    ),
    "sodu": _make_template(
        "Số Dư Tài Khoản",
        {
            "bank_choice": "Vietcombank",
            "name": "NGUYEN VAN A",
            "stk": "1029384756",
            "amount": 50000000,
            "time_dt": "13:05",
        },
    ),
    "cccd": _make_template(
        "Căn Cước Công Dân (CCCD)",
        {
            "cccd_side": "front",
            "so_cccd": "001099012345",
            "hoten": "NGUYỄN VĂN A",
            "ngaysinh": "15/08/1995",
            "gioitinh": "Nam",
            "quoctich": "Việt Nam",
            "quequan": "Kim Liên, Đống Đa, Hà Nội",
            "quequan2": "",
            "thuongtru": "Phường Hàng Bông",
            "thuongtru2": "Quận Hoàn Kiếm, Hà Nội",
            "hethan": "15/08/2035",
        },
    ),
    "cccd_back": _make_template(
        "Căn Cước Công Dân (CCCD)",
        {
            "cccd_side": "back",
            "ngaycap": "25/08/2021",
            "so_cccd": "001099012345",
            "hoten": "NGUYEN VAN A",
        },
    ),
    "passport": _make_template(
        "Hộ Chiếu (Passport)",
        {
            "so_hc": "P01234567",
            "hoten": "NGUYEN VAN A",
            "ngaysinh": "15/08/1995",
            "noisinh": "HÀ NỘI",
            "gioitinh": "M",
            "so_cccd": "001099012345",
            "ngaycap": "10/09/2023",
            "hethan": "10/09/2033",
            "coquancap": "Cục Quản lý xuất nhập cảnh",
        },
    ),
}

TEMPLATE_ALIASES = {
    "vcb": "vcb",
    "vietcombank": "vcb",
    "mb": "mb",
    "mbbank": "mb",
    "tcb": "tcb",
    "techcombank": "tcb",
    "bidv": "bidv",
    "acb": "acb",
    "agri": "agribank",
    "agribank": "agribank",
    "vtb": "vietinbank",
    "vietin": "vietinbank",
    "vietinbank": "vietinbank",
    "tpb": "tpbank",
    "tpbank": "tpbank",
    "vpb": "vpbank",
    "vpbank": "vpbank",
    "msb": "msb",
    "momo": "momo",
    "binance": "binance",
    "bdsd": "bdsd",
    "sodu": "sodu",
    "cccd": "cccd",
    "cmnd": "cccd",
    "cccd_front": "cccd",
    "cccd_truoc": "cccd",
    "cccd_back": "cccd_back",
    "cccd_sau": "cccd_back",
    "passport": "passport",
    "hochieu": "passport",
    "hc": "passport",
}


def _resolve_template_key(arg_str: str) -> str:
    cleaned = " ".join((arg_str or "").strip().lower().split())
    if not cleaned:
        return ""
    if cleaned in ("cccd back", "cccd sau", "cccd b", "sau cccd", "mat sau"):
        return "cccd_back"
    if cleaned in ("cccd front", "cccd truoc", "cccd trước", "cccd f", "mat truoc"):
        return "cccd"
    joined = cleaned.replace(" ", "_")
    if joined in TEMPLATE_ALIASES:
        return TEMPLATE_ALIASES[joined]
    first = cleaned.split()[0]
    return TEMPLATE_ALIASES.get(first, "")


def _extract_json_object(raw_text: str):
    if not raw_text:
        return None
    normalized = (
        raw_text.replace("“", '"')
        .replace("”", '"')
        .replace("„", '"')
    )
    start = normalized.find("{")
    end = normalized.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    candidate = normalized[start : end + 1]
    try:
        parsed = json.loads(candidate)
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        return None


def _get_field(obj, key):
    if obj is None:
        return None
    if isinstance(obj, dict):
        return obj.get(key)
    return getattr(obj, key, None)


def _extract_url_from_dict(d):
    if d is None:
        return ""
    url = (
        _get_field(d, "hdUrl")
        or _get_field(d, "rawUrl")
        or _get_field(d, "href")
        or _get_field(d, "oriUrl")
        or _get_field(d, "normalUrl")
        or _get_field(d, "thumbUrl")
        or _get_field(d, "thumb")
        or ""
    )
    if url:
        return str(url)
    params_raw = _get_field(d, "params")
    if params_raw:
        try:
            params = json.loads(params_raw) if isinstance(params_raw, str) else params_raw
        except Exception:
            params = params_raw
        if params is not None:
            for key in ("hdUrl", "rawUrl", "normalUrl", "thumbUrl", "thumb", "img", "imageUrl", "href"):
                val = _get_field(params, key)
                if val:
                    return str(val)
    return ""


def _extract_quoted_image_url(data) -> str:
    quote = getattr(data, "quote", None)
    if not quote:
        return ""
    for attr in ("attach", "content"):
        raw = getattr(quote, attr, None)
        if not raw:
            continue
        parsed = raw
        if isinstance(raw, str):
            try:
                parsed = json.loads(raw)
            except Exception:
                parsed = raw
        if isinstance(parsed, list):
            parsed = parsed[0] if parsed else None
        url = _extract_url_from_dict(parsed)
        if url and url.startswith("http"):
            return url
    return ""


def _url_to_data_uri(img_url: str) -> str:
    if not img_url or not str(img_url).startswith(("http://", "https://")):
        return ""
    r = requests.get(str(img_url).strip(), timeout=20)
    r.raise_for_status()
    content_type = (r.headers.get("Content-Type") or "image/jpeg").split(";")[0].strip()
    if not content_type.startswith("image/"):
        content_type = "image/jpeg"
    b64 = base64.b64encode(r.content).decode("ascii")
    return f"data:{content_type};base64,{b64}"


def _build_guide_text(prefix: str) -> str:
    return (
        "🧾 TẠO FAKE BILL / CCCD BẰNG JSON MẪU\n"
        f"• Dùng lệnh: {prefix}fake <mã_mẫu> hoặc {prefix}fakebill <mã_mẫu>\n"
        "• Các mã mẫu hỗ trợ:\n"
        "  - Ngân hàng / Ví: vcb, mb, tcb, bidv, acb, agribank, vtb, tpb, vpb, msb, momo, binance\n"
        "  - Số dư / Biến động: bdsd, sodu\n"
        "  - Giấy tờ: cccd (mặt trước), cccd back (mặt sau), passport\n\n"
        "📌 Cách dùng:\n"
        f"1) Gõ ví dụ: {prefix}fake cccd  hoặc  {prefix}fake vcb\n"
        "2) Bot sẽ gửi 1 đoạn JSON mẫu -> bạn bấm Sao chép (Copy), sửa thông tin rồi dán gửi lại trực tiếp vào chat!\n"
        "💡 Mẹo: Khi làm CCCD mặt trước / Hộ chiếu / Số dư, có thể reply tin nhắn ảnh chân dung rồi dán JSON vào để tự gắn ảnh."
    )


def _send_template_response(self, tpl_key: str, UserId, ThreadId, ThreadType):
    tpl = TEMPLATES[tpl_key]
    pretty_json = json.dumps(tpl, ensure_ascii=False, indent=2)

    if not hasattr(self, "_fakebillPending"):
        self._fakebillPending = {}
    if not hasattr(self, "_fakebillBotMsgIds"):
        self._fakebillBotMsgIds = set()
    if not hasattr(self, "_fakebillEchoGuard"):
        self._fakebillEchoGuard = {}

    now = time.time()
    self._fakebillPending[(str(ThreadId), str(UserId))] = now + PENDING_TTL_SEC

    # Lưu hash JSON trước khi gửi để chặn ngay cả trường hợp WebSocket echo về trước khi send() trả về msgId
    tpl_digest = hashlib.sha1(json.dumps(tpl, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    self._fakebillEchoGuard[(str(ThreadId), tpl_digest)] = now + 20.0

    note = (
        f"📋 Mẫu [{tpl['bank_name']}].\n"
        "Hãy COPY đoạn JSON ở tin nhắn ngay dưới, sửa lại thông tin bạn muốn rồi gửi lại vào đây (gửi thẳng JSON, không cần gõ lại lệnh).\n"
        "💡 Làm CCCD/Hộ chiếu/Số dư có thể reply vào 1 ảnh bất kỳ kèm JSON để gắn ảnh thẻ."
    )
    self.sendMentionStyle(note, UserId, ThreadId, ThreadType)
    # Gửi riêng JSON thuần ở tin nhắn thứ 2 để người dùng 1 chạm Copy trọn vẹn
    sent = self.send(Message(text=pretty_json), ThreadId, ThreadType)
    sent_mid = getattr(sent, "msgId", None) or (sent.get("msgId") if isinstance(sent, dict) else None)
    if sent_mid:
        self._fakebillBotMsgIds.add(str(sent_mid))


def _run_fakebill_from_json(self, payload_obj: dict, Data, UserId, ThreadId, ThreadType):
    bank_name = str(payload_obj.get("bank_name") or "").strip()
    bill_data = payload_obj.get("data")
    if not bank_name or not isinstance(bill_data, dict):
        return self.sendMentionStyle(
            "❌ JSON chưa đúng định dạng. Phải có đủ 'bank_name' và object 'data': { ... }.",
            UserId,
            ThreadId,
            ThreadType,
        )

    api_payload = {
        "bank_name": bank_name,
        "method": "key",
        "key": str(payload_obj.get("key") or VIP_KEY).strip(),
        "data": bill_data,
    }
    if payload_obj.get("photo_base64"):
        api_payload["photo_base64"] = payload_obj["photo_base64"]
    if payload_obj.get("avatar_base64"):
        api_payload["avatar_base64"] = payload_obj["avatar_base64"]

    self.sendMentionStyle(f"⏳ Đang tạo [{bank_name}], vui lòng đợi giây lát...", UserId, ThreadId, ThreadType)

    def _worker():
        out_path = ""
        try:
            # Hỗ trợ tự lấy ảnh từ URL trong JSON hoặc tin nhắn ảnh được reply
            if not api_payload.get("photo_base64") and payload_obj.get("photo_url"):
                api_payload["photo_base64"] = _url_to_data_uri(payload_obj["photo_url"])
            if not api_payload.get("avatar_base64") and payload_obj.get("avatar_url"):
                api_payload["avatar_base64"] = _url_to_data_uri(payload_obj["avatar_url"])

            if not api_payload.get("photo_base64") and not api_payload.get("avatar_base64"):
                quoted_img = _extract_quoted_image_url(Data)
                if quoted_img:
                    data_uri = _url_to_data_uri(quoted_img)
                    if data_uri:
                        if bank_name == "Số Dư Tài Khoản":
                            api_payload["avatar_base64"] = data_uri
                        else:
                            api_payload["photo_base64"] = data_uri

            unlock_res = requests.post(
                f"{API_BASE}/unlock", json=api_payload, headers=API_HEADERS, timeout=40
            )
            unlock_json = unlock_res.json()
            token = unlock_json.get("download_token")
            if not unlock_res.ok or not token:
                raise RuntimeError(unlock_json.get("message") or str(unlock_json))

            dl_res = requests.get(
                f"{API_BASE}/download/{token}?attachment=1",
                headers=API_HEADERS,
                timeout=40,
            )
            dl_res.raise_for_status()

            os.makedirs("data/assets/cache", exist_ok=True)
            out_path = f"data/assets/cache/fakebill_{uuid.uuid4().hex}.png"
            with open(out_path, "wb") as f:
                f.write(dl_res.content)

            name = self.userName(UserId) or str(UserId)
            mention_text = f"@{name}"
            caption = f"{mention_text} ✅ Đã tạo xong ảnh gốc [{bank_name}]!"
            self.sendLocalImage(
                out_path,
                ThreadId,
                ThreadType,
                message=Message(
                    text=caption,
                    mention=Mention(UserId, length=len(mention_text), offset=0),
                ),
            )
        except Exception as err:
            self.sendMentionStyle(f"❌ Tạo bill thất bại: {err}", UserId, ThreadId, ThreadType)
        finally:
            if out_path and os.path.exists(out_path):
                try:
                    os.remove(out_path)
                except Exception:
                    pass

    threading.Thread(target=_worker, daemon=True).start()


def _is_own_template_echo(self, parsed: dict, Data, UserId, ThreadId) -> bool:
    g_mid = str(getattr(Data, "msgId", "") or "")
    c_mid = str(getattr(Data, "cliMsgId", "") or getattr(Data, "clientId", "") or "")

    bot_msg_ids = getattr(self, "_fakebillBotMsgIds", set())
    if g_mid and g_mid in bot_msg_ids:
        return True

    bot_messages = getattr(self, "_botMessages", {})
    if g_mid and c_mid and f"{g_mid}:{c_mid}:{ThreadId}" in bot_messages:
        return True

    if isinstance(parsed, dict):
        digest = hashlib.sha1(json.dumps(parsed, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
        guard = getattr(self, "_fakebillEchoGuard", {})
        guard_until = guard.get((str(ThreadId), digest), 0)
        if time.time() <= guard_until:
            # Nếu chính tài khoản bot vừa gửi mẫu này trong vòng 20s trước -> bỏ qua echo của chính mình
            bot_uid = str(getattr(self, "uid", "") or "")
            if not bot_uid or str(UserId) == bot_uid:
                guard.pop((str(ThreadId), digest), None)
                return True
    return False


def fakebillIntercept(self, MessageObj, Data, UserId, ThreadId, ThreadType):
    raw_text = (MessageObj.text if isinstance(MessageObj, Message) else str(MessageObj or "")).strip()
    if not raw_text or "{" not in raw_text or "}" not in raw_text:
        return False

    # Không chặn các lệnh có prefix ở đây (để loadcommands đưa thẳng vào FakeBillCommand)
    prefix = getattr(self, "prefix", ",") or ","
    if prefix and prefix.lower() != "none" and raw_text.startswith(prefix):
        return False

    parsed = _extract_json_object(raw_text)
    if parsed and _is_own_template_echo(self, parsed, Data, UserId, ThreadId):
        return False

    pending_map = getattr(self, "_fakebillPending", {})
    pending_until = pending_map.get((str(ThreadId), str(UserId)), 0)
    is_pending = time.time() <= pending_until

    if parsed and "bank_name" in parsed and isinstance(parsed.get("data"), dict):
        if is_pending:
            pending_map.pop((str(ThreadId), str(UserId)), None)
            _run_fakebill_from_json(self, parsed, Data, UserId, ThreadId, ThreadType)
            return True
        # Nếu gửi bởi bot khác / chính mình mà không có phiên pending -> bỏ qua để tránh tự kích hoạt lặp
        bot_uid = str(getattr(self, "uid", "") or "")
        if bot_uid and str(UserId) == bot_uid:
            return False
        _run_fakebill_from_json(self, parsed, Data, UserId, ThreadId, ThreadType)
        return True

    if is_pending and raw_text.lstrip().startswith("{"):
        self.sendMentionStyle(
            "❌ JSON bạn gửi bị lỗi cú pháp (dư/thiếu dấu ngoặc kép hoặc dấu phẩy). Hãy kiểm tra lại JSON rồi gửi lại nhé!",
            UserId,
            ThreadId,
            ThreadType,
        )
        return True

    return False


def FakeBillCommand(self, MessageObj, Data, UserId, ThreadId, ThreadType):
    prefix = getattr(self, "prefix", ",") or ","
    raw_text = (MessageObj.text if isinstance(MessageObj, Message) else str(MessageObj or "")).strip()
    parts = raw_text.split(maxsplit=1)
    arg_str = parts[1].strip() if len(parts) > 1 else ""

    # 1. Nếu người dùng truyền thẳng JSON kèm lệnh: ,fakebill { ... } hoặc ,fake { ... }
    parsed = _extract_json_object(arg_str)
    if parsed and "bank_name" in parsed and isinstance(parsed.get("data"), dict):
        _run_fakebill_from_json(self, parsed, Data, UserId, ThreadId, ThreadType)
        return

    # 2. Nếu chỉ gõ ,fakebill hoặc ,fake -> gửi hướng dẫn + JSON mẫu mặc định (VCB)
    if not arg_str:
        self.sendMentionStyle(_build_guide_text(prefix), UserId, ThreadId, ThreadType)
        _send_template_response(self, "vcb", UserId, ThreadId, ThreadType)
        return

    if arg_str.lower() in ("list", "help", "hd", "menu", "?"):
        return self.sendMentionStyle(_build_guide_text(prefix), UserId, ThreadId, ThreadType)

    # 3. Tìm mẫu theo tên (vd: ,fake cccd | ,fake cccd back | ,fake vcb | ,fake mb...)
    tpl_key = _resolve_template_key(arg_str)
    if tpl_key and tpl_key in TEMPLATES:
        _send_template_response(self, tpl_key, UserId, ThreadId, ThreadType)
        return

    return self.sendMentionStyle(
        f"❌ Không tìm thấy mẫu '{arg_str}'. Gõ {prefix}fakebill list để xem danh sách mẫu hoặc {prefix}fake cccd / {prefix}fake vcb.",
        UserId,
        ThreadId,
        ThreadType,
    )


dependencies = {
    "name": "fakebill",
    "alias": ["fake", "fbill", "bill"],
    "permission": 0,
    "cooldown": 3,
    "description": "Tạo Fake Bill Bank, Biến động số dư, Số dư, CCCD & Hộ chiếu bằng JSON mẫu",
    "intercept": fakebillIntercept,
    "main": FakeBillCommand,
}
