from app.core.index import *
import re
_GROUP_LINK_RE = re.compile(r"https?://zalo\.me/g/\S+")
try:
    from src.command.chat_bot.style import get_title_style, build_mix_styles, COLOR_GREEN
except ImportError:
    try:
        from style import get_title_style, build_mix_styles, COLOR_GREEN
    except ImportError:
        get_title_style = None
        build_mix_styles = None
        COLOR_GREEN = "c_15a85f"
def _utf16_len(s):
    return len(s.encode("utf-16-le")) // 2
def _resolve_group_from_link(this, group_link):
    for fn_name in ("fetchGroupInfoFromLink", "getGroupInfoFromLink", "getGroupByLink"):
        fn = getattr(this, fn_name, None)
        if callable(fn):
            info = fn(group_link)
            gid = None
            if isinstance(info, dict):
                gid = info.get("groupId") or info.get("id") or info.get("group_id")
            else:
                gid = getattr(info, "groupId", None) or getattr(info, "id", None)
            if gid:
                return str(gid)
    return None
def _try_delete_command_message(this, message, userId, threadId, type):
    for fn_name in ("deleteMessage", "recallMessage", "undoMessage", "undo"):
        fn = getattr(this, fn_name, None)
        if callable(fn):
            try:
                fn(message, threadId, type)
                return True
            except TypeError:
                try:
                    fn(message)
                    return True
                except Exception:
                    pass
            except Exception:
                pass
    return False
def _build_title_line(this, userId):
    title_key = "SUCCESS"
    display_title = title_key
    title_style_json = None
    if get_title_style is not None:
        try:
            info = get_title_style(this.uid, title_key)
            display_title = info["text"]
            if info.get("mix") and build_mix_styles is not None:
                title_style_json = ("mix", info)
            else:
                t_parts = [info["color"]]
                if info["bold"]:
                    t_parts.append("b")
                t_parts.append("f_16")
                if info["underline"]:
                    t_parts.append("u")
                if info["strike"]:
                    t_parts.append("s")
                if info["italic"]:
                    t_parts.append("i")
                title_style_json = ("plain", ",".join(t_parts))
        except Exception:
            display_title = title_key
            title_style_json = None
    return display_title, title_style_json
def _make_mention(uid, offset, length):
    return Mention(uid=str(uid), offset=offset, length=length, type=1)
def _send_tag_menu(this, userId, threadId, type, prefix):
    try:
        caller_name = this.userName(userId)
    except Exception:
        caller_name = ""
    caller_line = f"@{caller_name}" if caller_name else "@user"
    display_title, title_style = _build_title_line(this, userId)
    usage_line = f"📍{prefix}tag <nội dung>"
    full_text = f"{caller_line}\n{display_title}\n{usage_line}"
    caller_offset = 0
    caller_len = _utf16_len(caller_line)
    title_offset = caller_len + 1
    title_len = _utf16_len(display_title)
    usage_offset = title_offset + title_len + 1
    usage_len = _utf16_len(usage_line)
    mention_caller = _make_mention(userId, caller_offset, caller_len)
    style_list = []
    if title_style is not None:
        kind, payload = title_style
        if kind == "plain":
            style_list.append({"start": title_offset, "len": title_len, "st": payload})
        elif kind == "mix" and build_mix_styles is not None:
            try:
                mix_styles = build_mix_styles(
                    this.uid, display_title, start_cursor=title_offset, size=16,
                    bold=payload["bold"], underline=payload["underline"],
                    strike=payload["strike"], italic=payload["italic"],
                )
                style_list.extend(mix_styles)
            except Exception:
                pass
    msg = Message(text=full_text, mention=mention_caller)
    if style_list:
        try:
            import json as _json
            msg.style = _json.dumps({"styles": style_list, "ver": 0})
        except Exception:
            pass
    sent = False
    send_mention_fn = getattr(this, "sendMentionMessage", None)
    if callable(send_mention_fn):
        try:
            send_mention_fn(msg, threadId, ttl=0)
            sent = True
        except Exception:
            sent = False
    if not sent:
        this.send(message=msg, threadId=threadId, type=type)
def tagallCommand(this, message, data, userId, threadId, type):
    if type != ThreadType.GROUP:
        return this.sendMWarning("Lệnh này chỉ dùng được trong nhóm!", userId, threadId, type)
    text = (getattr(message, "text", None) or "").strip()
    parts = text.split(None, 1)
    raw_args = parts[1].strip() if len(parts) > 1 else ""
    if not raw_args:
        cmd_word = parts[0] if parts else ""
        prefix = cmd_word[:-3] if cmd_word.lower().endswith("tag") else "!"
        return _send_tag_menu(this, userId, threadId, type, prefix)
    if "&" in raw_args:
        content_part, link_part = raw_args.split("&", 1)
        content = content_part.strip()
        link = link_part.strip()
    else:
        content = raw_args
        link = ""
    if not content and not link:
        return this.sendMWarning("Nhập nội dung cần tag!", userId, threadId, type)
    full_content = f"{content}\n{link}" if (content and link) else (content or link)
    target_thread_id = threadId
    group_link_match = _GROUP_LINK_RE.search(full_content)
    if group_link_match:
        group_link = group_link_match.group(0)
        resolved_id = _resolve_group_from_link(this, group_link)
        if not resolved_id:
            return this.sendMFailed(
                "Lỗi rồi,liên hệ Developer để sửa",
                userId, threadId, type,
            )
        target_thread_id = resolved_id
        full_content = (full_content[:group_link_match.start()] + full_content[group_link_match.end():]).strip()
        if not full_content:
            return this.sendMWarning("Nhập nội dung cần tag (ngoài link nhóm)!", userId, threadId, type)
    HIDDEN_CHAR = "\u200B"
    full_text = HIDDEN_CHAR + full_content
    mention_tagall = _make_mention("-1", 0, _utf16_len(HIDDEN_CHAR))
    msg = Message(text=full_text, mention=mention_tagall)
    sent = False
    send_mention_fn = getattr(this, "sendMentionMessage", None)
    if callable(send_mention_fn):
        try:
            send_mention_fn(msg, target_thread_id, ttl=0)
            sent = True
        except Exception:
            sent = False
    if not sent:
        this.send(
            message=msg,
            threadId=target_thread_id,
            type=type,
        )
    _try_delete_command_message(this, message, userId, threadId, type)
dependencies = {
    "name": "tag",
    "permission": 2,
    "description": "Tag toàn bộ thành viên trong nhóm",
    "cooldown": 30,
    "main": tagallCommand,
}