from typing import Optional, Tuple
from api.util.Enum import PermissionLevel, ThreadType
from api.util.msg import Mention, Message
from src.services.utils.jsonio import read_settings, update_settings

DEFAULT_WELCOME_CAPTION = (
    "Chào mừng {mention} đến với box {group}! Hãy đọc luật ở đây nhé: {prefix}luat"
)
_MAX_RULE_LEN = 4000
_MAX_CAPTION_LEN = 1000


def _utf16_len(s: str) -> int:
    return len(str(s or "").encode("utf-16-le")) // 2


def _normalize_rules(raw) -> dict:
    cfg = raw if isinstance(raw, dict) else {}
    raw_cap = cfg.get("welcomeCaption")
    caption = str(raw_cap).strip()[:_MAX_CAPTION_LEN] if raw_cap is not None else DEFAULT_WELCOME_CAPTION
    if not caption:
        caption = DEFAULT_WELCOME_CAPTION
    return {
        "enabled": bool(cfg.get("enabled", True)),
        "content": str(cfg.get("content") or "")[:_MAX_RULE_LEN],
        "welcomeCaptionEnabled": bool(cfg.get("welcomeCaptionEnabled", True)),
        "welcomeCaption": caption,
    }


def get_group_rules(uid: str, thread_id: str) -> dict:
    settings = read_settings(str(uid)) if uid else {}
    if not isinstance(settings, dict):
        settings = {}
    gr_map = settings.get("groupRules") if isinstance(settings.get("groupRules"), dict) else {}
    return _normalize_rules(gr_map.get(str(thread_id)))


def set_group_rules(uid: str, thread_id: str, **fields) -> dict:
    tid = str(thread_id)
    out = {"val": None}

    def _mut(settings: dict) -> dict:
        gr_map = settings.get("groupRules") if isinstance(settings.get("groupRules"), dict) else {}
        cur = _normalize_rules(gr_map.get(tid))
        if isinstance(fields.get("enabled"), bool):
            cur["enabled"] = fields["enabled"]
        if "content" in fields and fields["content"] is not None:
            cur["content"] = str(fields["content"])[:_MAX_RULE_LEN]
        if isinstance(fields.get("welcomeCaptionEnabled"), bool):
            cur["welcomeCaptionEnabled"] = fields["welcomeCaptionEnabled"]
        if "welcomeCaption" in fields and fields["welcomeCaption"] is not None:
            wc = str(fields["welcomeCaption"]).strip()[:_MAX_CAPTION_LEN]
            cur["welcomeCaption"] = wc or DEFAULT_WELCOME_CAPTION
        gr_map[tid] = cur
        settings["groupRules"] = gr_map
        out["val"] = cur
        return settings

    update_settings(str(uid), _mut)
    return out["val"] if isinstance(out["val"], dict) else _normalize_rules(None)


def render_welcome_caption(
    template: str,
    prefix: str,
    member_uid: str,
    member_name: str,
    group_name: str,
    member_count: int = 0,
    rules_text: str = "",
) -> Tuple[str, Optional[str]]:
    pfx = str(prefix or ",")
    name = str(member_name or "bạn mới").strip() or "bạn mới"
    gname = str(group_name or "nhóm").strip() or "nhóm"
    txt = str(template or DEFAULT_WELCOME_CAPTION)
    txt = (
        txt.replace("{prefix}", pfx)
        .replace("{Prefix}", pfx)
        .replace("{name}", name)
        .replace("{group}", gname)
        .replace("{count}", str(member_count or 0))
        .replace("{rules}", str(rules_text or "").strip())
        .replace("{luat}", str(rules_text or "").strip())
    )
    mention_json = None
    tag = f"@{name}"
    if "{mention}" in txt:
        idx = txt.find("{mention}")
        if member_uid:
            before = txt[:idx]
            offset = _utf16_len(before)
            length = _utf16_len(tag)
            mention_json = Mention(str(member_uid), offset=offset, length=length)
        txt = txt.replace("{mention}", tag)
    return txt.strip(), mention_json


def build_welcome_caption(
    bot,
    group_id: str,
    member_uid: str,
    member_name: str,
    group_name: str,
    member_count: int = 0,
) -> Optional[Message]:
    uid = str(getattr(bot, "uid", "") or "")
    cfg = get_group_rules(uid, str(group_id))
    if not cfg.get("welcomeCaptionEnabled", True):
        return None
    tpl = str(cfg.get("welcomeCaption") or "").strip() or DEFAULT_WELCOME_CAPTION
    prefix = str(getattr(bot, "prefix", ",") or ",")
    text, mention = render_welcome_caption(
        tpl,
        prefix=prefix,
        member_uid=str(member_uid or ""),
        member_name=str(member_name or ""),
        group_name=str(group_name or ""),
        member_count=int(member_count or 0),
        rules_text=cfg.get("content") or "",
    )
    if not text:
        return None
    return Message(text=text, mention=mention)


def _reply(self, text: str, data, threadId, type, color="gr", title="LUẬT NHÓM", userId=None):
    try:
        return self.replyMessageStyle(text, data, threadId, type, color=color, title=title, userId=userId)
    except Exception:
        return self.send(Message(text=text), threadId, type)


def luatCommand(self, message, data, userId, threadId, type):
    is_grp = (
        type == ThreadType.GROUP
        or getattr(type, "name", "") == "GROUP"
        or str(type) in ("1", "GROUP")
    )
    if not is_grp:
        return _reply(self, "Lệnh luật chỉ áp dụng trong nhóm.", data, threadId, type, color="yl", title="WARNING", userId=userId)

    p = str(getattr(self, "prefix", ",") or ",")
    raw_text = (getattr(message, "text", None) or "").strip()
    parts = raw_text.split(None, 2)
    sub = parts[1].lower() if len(parts) >= 2 else ""
    rest = parts[2].strip() if len(parts) >= 3 else ""
    cfg = get_group_rules(str(self.uid), str(threadId))

    if sub in ("", "show", "xem"):
        if not cfg["enabled"]:
            return _reply(self, f"Lệnh luật hiện đang tắt trong nhóm này.\nAdmin bật lại bằng: {p}luat on", data, threadId, type, color="yl", title="WARNING", userId=userId)
        if not cfg["content"].strip():
            return _reply(
                self,
                f"Nhóm này chưa cài đặt luật.\nQuản trị viên có thể cài bằng: {p}luat set <nội dung> hoặc cài trên Web Quản lý Box.",
                data, threadId, type, color="yl", title="WARNING", userId=userId,
            )
        return _reply(
            self,
            f"📜 LUẬT NHÓM ({p}luat)\n\n{cfg['content'].strip()}",
            data, threadId, type, color="gr", title="LUẬT NHÓM", userId=userId,
        )

    if self.permissionLevel(str(userId), str(threadId)) < PermissionLevel.GROUP_ADMIN.value:
        return _reply(
            self,
            "Chỉ Quản trị viên nhóm trở lên mới có thể chỉnh sửa luật.",
            data, threadId, type, color="r", title="IGNORE", userId=userId,
        )

    if sub == "set":
        if not rest:
            return _reply(self, f"Cách dùng: {p}luat set <nội dung luật>", data, threadId, type, color="yl", title="WARNING", userId=userId)
        set_group_rules(str(self.uid), str(threadId), content=rest, enabled=True)
        return _reply(self, f"Đã cập nhật luật nhóm!\nGõ {p}luat để xem.", data, threadId, type, color="gr", title="SUCCESS", userId=userId)

    if sub == "add":
        if not rest:
            return _reply(self, f"Cách dùng: {p}luat add <dòng luật mới>", data, threadId, type, color="yl", title="WARNING", userId=userId)
        cur_txt = cfg["content"].strip()
        new_txt = f"{cur_txt}\n{rest}" if cur_txt else rest
        set_group_rules(str(self.uid), str(threadId), content=new_txt, enabled=True)
        return _reply(self, f"Đã thêm dòng luật mới!\nGõ {p}luat để xem.", data, threadId, type, color="gr", title="SUCCESS", userId=userId)

    if sub in ("clear", "del", "xoa", "xoá"):
        set_group_rules(str(self.uid), str(threadId), content="")
        return _reply(self, "Đã xoá nội dung luật của nhóm.", data, threadId, type, color="gr", title="SUCCESS", userId=userId)

    if sub == "on":
        set_group_rules(str(self.uid), str(threadId), enabled=True)
        return _reply(self, "Đã bật lệnh luật cho nhóm.", data, threadId, type, color="gr", title="SUCCESS", userId=userId)

    if sub == "off":
        set_group_rules(str(self.uid), str(threadId), enabled=False)
        return _reply(self, "Đã tắt lệnh luật cho nhóm.", data, threadId, type, color="gr", title="SUCCESS", userId=userId)

    if sub == "welcome":
        if not rest:
            st = "BẬT" if cfg["welcomeCaptionEnabled"] else "TẮT"
            return _reply(
                self,
                f"Chữ kèm ảnh Welcome: {st}\nMẫu hiện tại:\n{cfg['welcomeCaption']}\n\nDùng: {p}luat welcome on | off | default | <mẫu chữ>",
                data, threadId, type, color="yl", title="WARNING", userId=userId,
            )
        low = rest.lower()
        if low == "on":
            set_group_rules(str(self.uid), str(threadId), welcomeCaptionEnabled=True)
            return _reply(self, "Đã bật gửi chữ kèm dưới ảnh Welcome.", data, threadId, type, color="gr", title="SUCCESS", userId=userId)
        if low == "off":
            set_group_rules(str(self.uid), str(threadId), welcomeCaptionEnabled=False)
            return _reply(self, "Đã tắt gửi chữ kèm dưới ảnh Welcome.", data, threadId, type, color="gr", title="SUCCESS", userId=userId)
        if low == "default":
            set_group_rules(str(self.uid), str(threadId), welcomeCaption=DEFAULT_WELCOME_CAPTION, welcomeCaptionEnabled=True)
            return _reply(self, f"Đã đặt lại mẫu chữ Welcome mặc định:\n{DEFAULT_WELCOME_CAPTION}", data, threadId, type, color="gr", title="SUCCESS", userId=userId)
        set_group_rules(str(self.uid), str(threadId), welcomeCaption=rest, welcomeCaptionEnabled=True)
        return _reply(self, f"Đã lưu mẫu chữ kèm ảnh Welcome:\n{rest}", data, threadId, type, color="gr", title="SUCCESS", userId=userId)

    return _reply(
        self,
        f"Hướng dẫn {p}luat:\n"
        f"• {p}luat — Xem luật nhóm\n"
        f"• {p}luat set <nội dung> — Đặt luật\n"
        f"• {p}luat add <dòng mới> — Thêm dòng luật\n"
        f"• {p}luat clear — Xoá luật\n"
        f"• {p}luat on | off — Bật/tắt lệnh luật\n"
        f"• {p}luat welcome on | off | default | <mẫu chữ> — Cài chữ dưới ảnh Welcome\n"
        f"Biến hỗ trợ: {{mention}}, {{name}}, {{group}}, {{prefix}}, {{count}}, {{rules}}",
        data, threadId, type, color="yl", title="WARNING", userId=userId,
    )


dependencies = {
    "name": "luat",
    "alias": ["rule", "rules", "noiquy"],
    "permission": 0,
    "cooldown": 3,
    "description": "Xem hoặc cài đặt luật (nội quy) riêng của nhóm & chữ kèm ảnh Welcome",
    "main": luatCommand,
}
