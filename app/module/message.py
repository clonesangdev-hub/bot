from app.core.index import *
from api.util.Enum import MsgStyle
class MessageHelper:
    max_len = 2000
    def _splitText(self, text: str, limit: int = None) -> list[str]:
        limit = limit or self.max_len
        return [text[i:i + limit] for i in range(0, len(text), limit)]
    def _buildStyled(self, title: str, body: str, style: "MsgStyle"):
        import json
        def _utf16(s: str) -> int:
            return len(s.encode("utf-16-le")) // 2
        color_map = {"gr": "15a85f", "r": "db342e", "yl": "f7b503", "or": "f27806"}
        hex_color = color_map.get(style.value, "ffffff")
        title_key = {"gr": "SUCCESS", "r": "ERROR", "yl": "WARNING", "or": "IGNORE"}.get(style.value)
        title_size, body_size = 12, 11
        bold_all = gc_all = gcv_all = italic_all = mix_all = False
        display_title = title
        tag_parts = None
        mix_ranges = None
        try:
            from src.services.utils.jsonio import read_settings as _rs
            _cfg = _rs(self.uid)
            title_size = _cfg.get("titleFontSize", 12)
            body_size = _cfg.get("bodyFontSize", 11)
            _ts = _cfg.get("titleStyle", {}) or {}
            bold_all = _ts.get("bold_all", False)
            gc_all = _ts.get("gc_all", False)
            gcv_all = _ts.get("gcv_all", False)
            italic_all = _ts.get("italic_all", False)
            mix_all = bool(_ts.get("mix_all", False))
        except Exception:
            pass
        _style_mod = None
        try:
            from app.module.commandLoader import _import_style_safe
            _mod = _import_style_safe()
            _style_mod = _mod
            if _mod is not None and title_key:
                _info = _mod.get_title_style(self.uid, title_key)
                display_title = _info.get("text") or title
                if _info.get("mix") or mix_all:
                    mix_ranges = list(_mod.build_mix_styles(
                        self.uid, display_title, start_cursor=0, size=title_size,
                        bold=_info.get("bold", False) if _info.get("mix") else bold_all,
                        underline=_info.get("underline", False) if _info.get("mix") else bool(gc_all or gcv_all),
                        strike=_info.get("strike", False) if _info.get("mix") else gcv_all,
                        italic=_info.get("italic", False) if _info.get("mix") else italic_all,
                    ))
                else:
                    tag_parts = [_info.get("color") or f"c_{hex_color}"]
                    if _info.get("bold"):
                        tag_parts.append("b")
                    tag_parts.append(f"f_{title_size}")
                    if _info.get("underline"):
                        tag_parts.append("u")
                    if _info.get("strike"):
                        tag_parts.append("s")
                    if _info.get("italic"):
                        tag_parts.append("i")
        except Exception:
            tag_parts = None
            mix_ranges = None
        if tag_parts is None and mix_ranges is None:
            tag_parts = [f"c_{hex_color}"]
            if bold_all:
                tag_parts.append("b")
            tag_parts.append(f"f_{title_size}")
            if gc_all or gcv_all:
                tag_parts.append("u")
            if gcv_all:
                tag_parts.append("s")
            if italic_all:
                tag_parts.append("i")
        nl = chr(10)
        full_text = f"{display_title}{nl}{body}"
        tl = _utf16(display_title)
        styles = []
        if mix_ranges:
            styles.extend(mix_ranges)
        else:
            styles.append({"start": 0, "len": tl, "st": ",".join(tag_parts)})
        bl = _utf16(body)
        if bl > 0:
            body_mixed = False
            if mix_all and _style_mod is not None:
                try:
                    styles.extend(list(_style_mod.build_mix_styles(
                        self.uid, body, start_cursor=tl + 1, size=body_size,
                        bold=bold_all, underline=bool(gc_all or gcv_all),
                        strike=gcv_all, italic=italic_all,
                    )))
                    body_mixed = True
                except Exception:
                    body_mixed = False
            if not body_mixed:
                b_parts = []
                if bold_all:
                    b_parts.append("b")
                if gc_all or gcv_all:
                    b_parts.append("u")
                if gcv_all:
                    b_parts.append("s")
                if italic_all:
                    b_parts.append("i")
                b_parts.append(f"f_{body_size}")
                styles.append({"start": tl + 1, "len": bl, "st": ",".join(b_parts)})
        style_str = json.dumps({"styles": styles, "ver": 0})
        return full_text, style_str
    def sendSuccess(self, text: str, threadId, type, data=None, mention=None):
        full, style_str = self._buildStyled(MsgStyle.SUCCESS.title, text, MsgStyle.SUCCESS)
        msg = Message(text=full, style=style_str, mention=str(mention) if mention else None)
        if data:
            return self.replyMessage(msg, data, threadId, type)
        return self.send(msg, threadId, type)
    def sendWarning(self, text: str, threadId, type, data=None, mention=None):
        full, style_str = self._buildStyled(MsgStyle.WARNING.title, text, MsgStyle.WARNING)
        msg = Message(text=full, style=style_str, mention=str(mention) if mention else None)
        if data:
            return self.replyMessage(msg, data, threadId, type)
        return self.send(msg, threadId, type)
    def sendError(self, text: str, threadId, type, data=None, mention=None):
        full, style_str = self._buildStyled(MsgStyle.ERROR.title, text, MsgStyle.ERROR)
        msg = Message(text=full, style=style_str, mention=str(mention) if mention else None)
        if data:
            return self.replyMessage(msg, data, threadId, type)
        return self.send(msg, threadId, type)
    def sendInfo(self, text: str, threadId, type, data=None, mention=None):
        full, style_str = self._buildStyled(MsgStyle.INFO.title, text, MsgStyle.INFO)
        msg = Message(text=full, style=style_str, mention=str(mention) if mention else None)
        if data:
            return self.replyMessage(msg, data, threadId, type)
        return self.send(msg, threadId, type)
    def sendMention(self, text: str, userId: str, threadId, type):
        name    = self.userName(userId)
        mention = Mention(userId, offset=0, length=len(name))
        parts   = self._splitText(f"{name}\n{text}")
        for i, part in enumerate(parts):
            msg = self.send(
                Message(text=part, mention=mention if i == 0 else None),
                threadId, type
            )
        return msg
    def sendReplyMention(self, text: str, userId: str, data, threadId, type):
        name    = self.userName(userId)
        mention = Mention(userId, offset=0, length=len(name))
        parts   = self._splitText(f"{name}\n{text}")
        for i, part in enumerate(parts):
            msgr = self.replyMessage(
                Message(text=part, mention=mention if i == 0 else None),
                data if i == 0 else None,
                threadId, type
            )
        return msgr
    def sendImage(self, imagePath: str, text: str, userId: str, threadId, type):
        upload   = self._uploadImage(imagePath, threadId, type)
        imagehd  = upload.get("hdUrl")
        name     = self.userName(userId)
        mention  = Mention(userId, offset=0, length=len(name))
        with Image.open(imagehd) as img:
            width, height = img.size
        tinnhan = f"{name}\n{text}"
        self.sendRemoteImage(
            image_url=imagehd,
            message=Message(text=tinnhan, mention=mention),
            threadId=threadId,
            type=type,
            width=width,
            height=height,
            ttl=86000000
        )
    def sendMentionStyle(self, text: str, userId: str, threadId, type):
        def dem_ki_tu_utf16_units(chuoi: str) -> int:
            return len(chuoi.encode("utf-16-le")) // 2
        name       = self.userName(userId)
        name_len   = dem_ki_tu_utf16_units(name)
        mention    = Mention(userId, offset=0, length=name_len)
        full_text  = f"{name}\n{text}"
        parts      = self._splitText(full_text)
        for i, part in enumerate(parts):
            part_len = dem_ki_tu_utf16_units(part)
            style = (
                MultiMsgStyle([
                    MessageStyle(offset=0, length=part_len, auto_format=False),
                    MessageStyle(offset=0, length=part_len, style="font", size="10", auto_format=False),
                ])
                if i == 0 else None
            )
            msgs = self.send(
                Message(text=part, mention=mention if i == 0 else None, style=style),
                threadId, type
            )
        return msgs