import os
import json
import uuid
import unicodedata
import urllib.parse
from app.core.index import *
from src.services.pillow.pstkListCard import draw_pstk_list
STK_DIR = "data/assets/pstk_lists"
os.makedirs(STK_DIR, exist_ok=True)
EQUIPPED_PATH = os.path.join(STK_DIR, "_equipped.json")
def _load_equipped():
    if os.path.exists(EQUIPPED_PATH):
        try:
            with open(EQUIPPED_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}
def _save_equipped(d):
    with open(EQUIPPED_PATH, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)
def _list_path(userId):
    return os.path.join(STK_DIR, f"{userId}.json")
def _load_list(userId):
    p = _list_path(userId)
    if os.path.exists(p):
        try:
            with open(p, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return []
def _save_list(userId, lst):
    with open(_list_path(userId), "w", encoding="utf-8") as f:
        json.dump(lst, f, ensure_ascii=False)
def PstkCommand(self, message, data, userId, threadId, type):
    p = self.prefix
    c = self.commandName
    cmd = f"{p}{c}"
    uid = str(userId)
    raw = (message.text or "").strip()
    parts = raw.split()
    args = parts[1:]
    Help = (
        f"📌 Kho sticker CÁ NHÂN của riêng bạn (dùng được ở mọi nhóm)\n\n"
        f"  Quote 1 sticker rồi gõ:\n"
        f"    {cmd}              - lưu sticker đó vào kho (không cần đặt tên)\n"
        f"    {cmd} <tên>        - lưu sticker đó vào kho, có đặt tên\n\n"
        f"  {cmd} list           - xem kho (ảnh lưới)\n"
        f"  {cmd} eq <số>        - dùng sticker số đó, đặt làm sticker gửi kèm khi gõ prefix trơn\n"
        f"  {cmd} xoa <số>       - xoá sticker số đó khỏi kho"
    )
    quote = getattr(data, "quote", None)
    has_quote = bool(getattr(quote, "attach", None)) if quote else False
    if not args:
        if not has_quote:
            return self.replyMessageStyle(Help, data, threadId, type, color="yl", title="PSTK", userId=userId)
        sub = ""
    else:
        sub = unicodedata.normalize("NFC", args[0]).lower()
    if sub == "list":
        lst = _load_list(uid)
        if not lst:
            return self.replyMessageStyle(
                f"Kho sticker của bạn đang trống.\nQuote 1 sticker rồi gõ {cmd} <tên> để thêm.",
                data, threadId, type, color="yl", title="PSTK", userId=userId,
            )
        name = self.userName(uid) or uid
        os.makedirs("data/assets/cache/cards", exist_ok=True)
        out_path = f"data/assets/cache/cards/{uuid.uuid4().hex}.jpg"
        img_url, w, h = None, 0, 0
        try:
            draw_pstk_list(lst, out_path, owner_name=name)
            from PIL import Image as _Img
            with _Img.open(out_path) as im:
                w, h = im.size
            res = self._uploadImage(out_path, threadId, type)
            if isinstance(res, dict):
                img_url = res.get("normalUrl") or res.get("hdUrl")
            elif isinstance(res, str) and res.startswith("http"):
                img_url = res
        except Exception as e:
            logger.errorw(f"[pstk] list render/upload error: {e}")
        finally:
            if os.path.exists(out_path):
                try:
                    os.remove(out_path)
                except Exception:
                    pass
        if img_url:
            return self.sendRemoteImage(
                img_url, threadId, type, width=w or 1600, height=h or 1000,
                message=Message(
                    text=f"Kho sticker của bạn ({len(lst)}) — {cmd} eq <số> để đặt làm sticker chào · {cmd} xoa <số> để xoá"
                ),
            )
        lines = "\n".join(f"{i + 1}. {it.get('label', '?')}" for i, it in enumerate(lst))
        return self.replyMessageStyle(
            f"Kho sticker ({len(lst)}):\n{lines}", data, threadId, type,
            color="gr", title="PSTK", userId=userId,
        )
    if sub in ("xoa", "xoá", "del", "delete", "remove"):
        if len(args) < 2 or not args[1].isdigit():
            return self.replyMessageStyle(f"Dùng: {cmd} xoa <số>", data, threadId, type, color="yl", title="PSTK", userId=userId)
        idx = int(args[1]) - 1
        lst = _load_list(uid)
        if idx < 0 or idx >= len(lst):
            return self.replyMessageStyle(
                f"Số không hợp lệ. Kho có {len(lst)} sticker (1–{len(lst)}).",
                data, threadId, type, color="r", title="ERROR", userId=userId,
            )
        removed = lst.pop(idx)
        _save_list(uid, lst)
        return self.replyMessageStyle(
            f"Đã xoá «{removed.get('label', '?')}» khỏi kho.",
            data, threadId, type, color="gr", title="PSTK", userId=userId,
        )
    if sub == "eq":
        if len(args) < 2 or not args[1].isdigit():
            return self.replyMessageStyle(f"Dùng: {cmd} eq <số>", data, threadId, type, color="yl", title="PSTK", userId=userId)
        idx = int(args[1]) - 1
        lst = _load_list(uid)
        if not lst:
            return self.replyMessageStyle(
                f"Kho trống. Quote 1 sticker rồi gõ {cmd} <tên> để thêm.",
                data, threadId, type, color="yl", title="PSTK", userId=userId,
            )
        if idx < 0 or idx >= len(lst):
            return self.replyMessageStyle(
                f"Số không hợp lệ. Kho có {len(lst)} sticker (1–{len(lst)}).",
                data, threadId, type, color="r", title="ERROR", userId=userId,
            )
        item = lst[idx]
        stk_url = item.get("url", "")
        if not stk_url:
            return self.replyMessageStyle(
                "Sticker này bị lỗi URL, hãy xoá và lưu lại.",
                data, threadId, type, color="r", title="ERROR", userId=userId,
            )
        equipped = _load_equipped()
        equipped["global"] = {
            "url": stk_url, "w": item.get("w", 512), "h": item.get("h", 512),
            "label": item.get("label", "?"), "set_by": uid,
        }
        _save_equipped(equipped)
        try:
            self.sendCustomSticker(
                staticImgUrl=stk_url, animationImgUrl=stk_url,
                threadId=threadId, threadType=type,
                width=item.get("w", 512), height=item.get("h", 512),
                ttl=3600000,
            )
        except Exception as e:
            logger.errorw(f"[pstk] resend error: {e}")
        self.replyMessageStyle(
            f"✅ Đã đặt «{item.get('label', '?')}» làm sticker gửi kèm khi BẤT KỲ AI gõ {p} trơn (dùng chung cả bot)!",
            data, threadId, type, color="gr", title="PSTK", userId=userId,
        )
        return
    raw_attach = getattr(quote, "attach", None) if quote else None
    if not raw_attach:
        return self.replyMessageStyle(
            f"Quote 1 sticker rồi gõ {cmd} <tên> để lưu vào kho CÁ NHÂN của bạn!",
            data, threadId, type, color="yl", title="PSTK", userId=userId,
        )
    try:
        q_attach = json.loads(raw_attach) if isinstance(raw_attach, str) else raw_attach
        if isinstance(q_attach, list):
            q_attach = q_attach[0] if q_attach else {}
        if not isinstance(q_attach, dict):
            q_attach = {}
    except Exception as e:
        logger.errorw(f"[pstk] parse attach error: {e}")
        q_attach = {}
    stk_url = (
        q_attach.get("staticImgUrl")
        or q_attach.get("animationImgUrl")
        or q_attach.get("hdUrl")
        or q_attach.get("href")
        or q_attach.get("url")
        or q_attach.get("thumb")
        or ""
    )
    if not stk_url:
        return self.replyMessageStyle(
            "Không lấy được URL sticker. Hãy quote đúng một sticker!",
            data, threadId, type, color="r", title="ERROR", userId=userId,
        )
    stk_url = urllib.parse.unquote(str(stk_url).replace("\\/", "/"))
    label = " ".join(args).strip()
    lst = _load_list(uid)
    if any(it.get("url") == stk_url for it in lst):
        return self.replyMessageStyle(
            "Sticker này đã có trong kho của bạn rồi!",
            data, threadId, type, color="yl", title="PSTK", userId=userId,
        )
    lst.append({"url": stk_url, "label": label, "w": 512, "h": 512})
    _save_list(uid, lst)
    display_label = f"«{label}»" if label else f"#{len(lst)}"
    self.replyMessageStyle(
        f"✅ Đã thêm {display_label} vào kho (#{len(lst)})!\n"
        f"Dùng {cmd} eq {len(lst)} để đặt làm sticker gửi kèm khi gõ {p} trơn · {cmd} list để xem kho",
        data, threadId, type, color="gr", title="PSTK", userId=userId,
    )
    try:
        self.sendCustomSticker(
            staticImgUrl=stk_url, animationImgUrl=stk_url,
            threadId=threadId, threadType=type,
            width=512, height=512, ttl=3600000,
        )
    except Exception as e:
        logger.errorw(f"[pstk] gửi kèm sticker sau khi lưu lỗi: {e}")
dependencies = {
    "name": "pstk",
    "alias": ["pstk"],
    "permission": 0,
    "cooldown": 3,
    "description": "Kho sticker cá nhân — quote 1 sticker + đặt tên để lưu, xem bằng ảnh lưới, gửi/xoá lại bằng số",
    "main": PstkCommand,
}