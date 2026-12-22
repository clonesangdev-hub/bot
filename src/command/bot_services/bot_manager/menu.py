from app.core.index import *
from api.util.Enum import PermissionLevel, MsgStyle, ThreadType
from api.util.msg import Message
from src.services.pillow.menuDraw import draw_menu, MAX_PER_PAGE
from src.services.pillow.menucay_fix import draw_menu as draw_menu_tree
from app.module.commandLoader import _reply_rich
import os, math, threading, time, json, hashlib
CACHE_DIR = "data/assets/cache/image"
Timeout   = 60
MENU_BG_DIR      = "data/assets/cache/menu_bg"
MENU_BG_META_FILE = "data/assets/cache/menu_bg.json"
import sys as _sys
if "__zbot_menu_bg_meta__" not in _sys.modules:
    _loaded_bg_meta = {}
    try:
        if os.path.exists(MENU_BG_META_FILE):
            with open(MENU_BG_META_FILE, "r", encoding="utf-8") as f:
                _loaded_bg_meta = json.load(f)
    except Exception:
        _loaded_bg_meta = {}
    _sys.modules["__zbot_menu_bg_meta__"] = _loaded_bg_meta
_MENU_BG_META: dict[str, dict] = _sys.modules["__zbot_menu_bg_meta__"]
def _menu_bg_path(uid) -> str | None:
    meta = _MENU_BG_META.get(str(uid))
    if not meta:
        return None
    path = meta.get("path")
    if path and os.path.exists(path):
        return path
    return None
def _save_menu_bg_meta():
    try:
        os.makedirs(os.path.dirname(MENU_BG_META_FILE) or ".", exist_ok=True)
        with open(MENU_BG_META_FILE, "w", encoding="utf-8") as f:
            json.dump(_MENU_BG_META, f, ensure_ascii=False)
    except Exception as e:
        print(f"[menu] lỗi lưu menu_bg.json: {e}")
def _clear_menu_render_cache(uid):
    with _MENU_CACHE_LOCK:
        removed = [k for k in _MENU_IMG_CACHE if k.startswith(f"{uid}_")]
        for k in removed:
            _MENU_IMG_CACHE.pop(k, None)
        _save_menu_cache()
    return len(removed)
def _extract_reply_image_url(data) -> str | None:
    quote = getattr(data, "quote", None)
    if not quote:
        return None
    raw_attach = getattr(quote, "attach", None)
    if not raw_attach:
        return None
    try:
        attach = json.loads(raw_attach) if isinstance(raw_attach, str) else raw_attach
        url = attach.get("hdUrl") or attach.get("href") or attach.get("normalUrl") or attach.get("thumbUrl")
        if not url:
            return None
        import urllib.parse
        url = urllib.parse.unquote(str(url).replace("\\/", "/"))
        url = url.replace("/jxl", "/jpg").replace(".jxl", ".jpg")
        return url
    except Exception:
        return None
def _download_menu_bg(url: str, uid) -> str | None:
    try:
        import requests
        os.makedirs(MENU_BG_DIR, exist_ok=True)
        ext = ".jpg"
        low = url.lower().split("?")[0]
        for cand in (".png", ".jpeg", ".jpg", ".webp"):
            if low.endswith(cand):
                ext = cand
                break
        dst = os.path.join(MENU_BG_DIR, f"bg_{uid}{ext}")
        resp = requests.get(url, timeout=20, stream=True)
        resp.raise_for_status()
        with open(dst, "wb") as f:
            for chunk in resp.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
        return dst
    except Exception as e:
        print(f"[menu] lỗi tải ảnh nền: {e}")
        return None
def _build_tag_message(self, userId, threadId, text: str) -> "Message":
    def _utf16_len(s):
        return len(s.encode("utf-16-le")) // 2
    try:
        name = self.userName(userId)
    except Exception:
        name = str(userId)
    full_text = f"{name}\n{text}" if text else name
    mention_obj = None
    try:
        mention_obj = Mention(str(userId), length=_utf16_len(name), offset=0)
    except Exception as e:
        logger.error(f"[menu] _build_tag_message: tạo mention lỗi: {e}")
        mention_obj = None
    return Message(text=full_text, mention=mention_obj)
MENU_TITLE_MODE = "static"
MENU_TITLE_STATIC_FALLBACK = "PHAMTAI"
_BOT_NAME_CACHE: dict[str, str] = {}
def _get_bot_name(self) -> str:
    uid = str(getattr(self, "uid", ""))
    cached = _BOT_NAME_CACHE.get(uid)
    if cached:
        return cached
    name = getattr(self, "bot", None)
    if not name:
        try:
            name = self.userName(self.uid)
        except Exception:
            name = None
    if not name:
        name = MENU_TITLE_STATIC_FALLBACK
    _BOT_NAME_CACHE[uid] = name
    return name
MENU_CACHE_FILE = "data/assets/cache/menu_cache.json"
import sys as _sys
_MENU_STATES_KEY  = "__zbot_menu_states__"
_MENU_THREAD_KEY  = "__zbot_menu_timeout_started__"
_MENU_TIMER_KEY   = "__zbot_menu_timer_flags__"
if _MENU_STATES_KEY not in _sys.modules:
    _sys.modules[_MENU_STATES_KEY] = {}
if _MENU_THREAD_KEY not in _sys.modules:
    _sys.modules[_MENU_THREAD_KEY] = False
if _MENU_TIMER_KEY not in _sys.modules:
    _sys.modules[_MENU_TIMER_KEY] = {}
_GLOBAL_MENU_STATES: dict[str, dict] = _sys.modules[_MENU_STATES_KEY]
_MENU_TIMER_FLAGS: dict[str, bool] = _sys.modules[_MENU_TIMER_KEY]
_MENU_IMG_CACHE_KEY = "__zbot_menu_img_cache__"
if _MENU_IMG_CACHE_KEY not in _sys.modules:
    _loaded = {}
    try:
        if os.path.exists(MENU_CACHE_FILE):
            with open(MENU_CACHE_FILE, "r", encoding="utf-8") as f:
                _loaded = json.load(f)
    except Exception:
        _loaded = {}
    _sys.modules[_MENU_IMG_CACHE_KEY] = _loaded
_MENU_IMG_CACHE: dict[str, dict] = _sys.modules[_MENU_IMG_CACHE_KEY]
_MENU_CACHE_LOCK = threading.Lock()
MENU_STYLE_FILE = "data/assets/cache/menu_style.json"
DEFAULT_MENU_STYLE = "1"
_MENU_STYLE_KEY = "__zbot_menu_style__"
if _MENU_STYLE_KEY not in _sys.modules:
    _loaded_style = {}
    try:
        if os.path.exists(MENU_STYLE_FILE):
            with open(MENU_STYLE_FILE, "r", encoding="utf-8") as f:
                _loaded_style = json.load(f)
    except Exception:
        _loaded_style = {}
    _sys.modules[_MENU_STYLE_KEY] = _loaded_style
_MENU_STYLE: dict[str, str] = _sys.modules[_MENU_STYLE_KEY]
def _get_menu_style(uid) -> str:
    return _MENU_STYLE.get(str(uid), DEFAULT_MENU_STYLE)
def _set_menu_style(uid, style: str):
    _MENU_STYLE[str(uid)] = style
    try:
        os.makedirs(os.path.dirname(MENU_STYLE_FILE) or ".", exist_ok=True)
        with open(MENU_STYLE_FILE, "w", encoding="utf-8") as f:
            json.dump(_MENU_STYLE, f, ensure_ascii=False)
    except Exception as e:
        print(f"[menu] lỗi lưu menu_style: {e}")
def _menu_cache_key(uid, page: int, prefix: str, title: str, chunk: list[dict]) -> str:
    raw = json.dumps(
        {"chunk": chunk, "prefix": prefix, "title": title, "page": page},
        sort_keys=True, ensure_ascii=False,
    )
    digest = hashlib.md5(raw.encode("utf-8")).hexdigest()[:16]
    return f"{uid}_p{page}_{digest}"
def _save_menu_cache():
    try:
        os.makedirs(os.path.dirname(MENU_CACHE_FILE) or ".", exist_ok=True)
        with open(MENU_CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(_MENU_IMG_CACHE, f, ensure_ascii=False)
    except Exception as e:
        print(f"[menu] lỗi lưu cache ảnh menu: {e}")
def _build_cmd_list(config: dict) -> list[dict]:
    items = []
    for name, conf in sorted(config.items()):
        if not conf.get("status", True):
            continue
        if name == "command":
            continue
        items.append({
            "name":        name,
            "description": conf.get("description", ""),
            "permission":  conf.get("permission", 0),
            "alias":       conf.get("alias", []),
        })
    return items
def _label_for_permission_value(level_value) -> str:
    try:
        return PermissionLevel.label(level_value)
    except Exception:
        return f"Level {level_value}"
def _build_cmd_list_full(config: dict) -> list[dict]:
    items = []
    for name, conf in sorted(config.items()):
        if name == "command":
            continue
        items.append({
            "name":        name,
            "description": conf.get("description", ""),
            "permission":  conf.get("permission", 0),
            "status":      conf.get("status", True),
            "alias":       conf.get("alias", []),
        })
    return items
def _send_show_all(self, data, threadId, type, config):
    items = _build_cmd_list_full(config)
    groups: dict = {}
    for it in items:
        groups.setdefault(it["permission"], []).append(it)
    parts = []
    for level_value in sorted(groups.keys()):
        label = _label_for_permission_value(level_value)
        names = []
        for it in sorted(groups[level_value], key=lambda x: x["name"]):
            n = it["name"]
            if not it["status"]:
                n += " (đã tắt)"
            names.append(n)
        parts.append((f"{label}:\n", "b,f_16"))
        parts.append((", ".join(names) + "\n\n", None))
    total    = len(items)
    off_cnt  = sum(1 for it in items if not it["status"])
    parts.append((f"Tổng: {total} lệnh ({off_cnt} đang tắt)", "b,f_16"))
    _reply_rich(self, data, threadId, type, parts)
def _parse_menu_arg(msg: str):
    msg = str(msg).strip().lower()
    if msg in ("out", "ok", "0", "thoat", "thoát"):
        return "exit", None
    parts = msg.split()
    if not parts:
        return None, None
    first = parts[0]
    if first in ("next", "sang", "sáng"):
        if len(parts) >= 2 and parts[1].isdigit():
            return "next", int(parts[1])
        return "next", None
    if first in ("prev", "back"):
        return "prev", None
    if first.isdigit():
        return "goto", int(first)
    return None, None
def _strip_mention(self, MessageObj, Data) -> str:
    try:
        from app.module.commandLoader import removeMention
        stripped = removeMention(self, Data).strip()
        if stripped:
            return stripped
    except Exception:
        pass
    text = getattr(MessageObj, "text", None)
    if isinstance(text, str):
        return text.strip()
    return str(MessageObj).strip()
def _send_page(self, page: int, state: dict, userId, threadId, threadType):
    items      = state["items"]
    total_page = state["total_page"]
    prefix     = state["prefix"]
    user_level = state["user_level"]
    chunk = items[(page - 1) * MAX_PER_PAGE : page * MAX_PER_PAGE]
    title = self.userName(userId) if MENU_TITLE_MODE == "user" else _get_bot_name(self)
    bg_path = _menu_bg_path(self.uid)
    cache_key = _menu_cache_key(self.uid, page, prefix, title, chunk)
    if bg_path:
        cache_key += "_bg" + hashlib.md5(bg_path.encode("utf-8")).hexdigest()[:8]
    cached = _MENU_IMG_CACHE.get(cache_key)
    if cached and cached.get("url"):
        img_url, w, h = cached["url"], cached["w"], cached["h"]
    else:
        out_path = os.path.join(CACHE_DIR, f"menu_{self.uid}_p{page}_{cache_key}.jpg")
        os.makedirs(CACHE_DIR, exist_ok=True)
        w, h = draw_menu(
            chunk, out_path,
            page=page, total_page=total_page,
            prefix=prefix, user_level=user_level,
            bot_name=title,
            bg_image_path=bg_path,
        )
        img_url = None
        try:
            res = self._uploadImage(out_path, threadId, threadType)
            if isinstance(res, dict):
                img_url = res.get("normalUrl") or res.get("hdUrl")
            elif isinstance(res, str) and res.startswith("http"):
                img_url = res
        except Exception as e:
            print(f"[menu] _uploadImage error: {e}")
        finally:
            try:
                os.remove(out_path)
            except Exception:
                pass
        if not img_url:
            return None
        with _MENU_CACHE_LOCK:
            _MENU_IMG_CACHE[cache_key] = {"url": img_url, "w": w, "h": h, "time": time.time()}
            _save_menu_cache()
    try:
        resp = self.sendRemoteImage(
            img_url, threadId, threadType,
            width=w, height=h,
        )
    except Exception as e:
        print(f"[menu] sendRemoteImage error: {e}")
        resp = None
    return resp
def _send_page_v2(self, state: dict, userId, threadId, threadType):
    title = self.userName(userId) if MENU_TITLE_MODE == "user" else _get_bot_name(self)
    cache_key = _menu_cache_key(self.uid, "v2", "v2", title, [])
    cached = _MENU_IMG_CACHE.get(cache_key)
    if cached and cached.get("url"):
        img_url, w, h = cached["url"], cached["w"], cached["h"]
    else:
        out_path = os.path.join(CACHE_DIR, f"menu_v2_{self.uid}_{cache_key}.jpg")
        os.makedirs(CACHE_DIR, exist_ok=True)
        w, h = draw_menu_tree(out_path, bot_name=title)
        img_url = None
        try:
            res = self._uploadImage(out_path, threadId, threadType)
            if isinstance(res, dict):
                img_url = res.get("normalUrl") or res.get("hdUrl")
            elif isinstance(res, str) and res.startswith("http"):
                img_url = res
        except Exception as e:
            print(f"[menu] _uploadImage error (v2): {e}")
        finally:
            try:
                os.remove(out_path)
            except Exception:
                pass
        if not img_url:
            return None
        with _MENU_CACHE_LOCK:
            _MENU_IMG_CACHE[cache_key] = {"url": img_url, "w": w, "h": h, "time": time.time()}
            _save_menu_cache()
    try:
        caption_msg = _build_tag_message(self, userId, threadId, "")
    except Exception:
        caption_msg = None
    try:
        resp = self.sendRemoteImage(img_url, threadId, threadType, width=w, height=h, message=caption_msg)
    except Exception as e:
        print(f"[menu] sendRemoteImage error (v2): {e}")
        resp = None
    return resp
def _menu_key(userId, threadId) -> str:
    return f"{userId}:{threadId}"
def _clear_thread_menus(self, threadId):
    for key, old in list(_GLOBAL_MENU_STATES.items()):
        if str(old.get("threadId")) != str(threadId):
            continue
        if old.get("use_clock_timer"):
            _stop_menu_timer(self, key)
        _del_menu_msg(self, old)
        _GLOBAL_MENU_STATES.pop(key, None)
def _confirm_numeric_navigation(self, data, threadId, threadType):
    try:
        self.sendReaction(data, "/-strong", threadId, threadType, 100000000)
    except Exception as e:
        logger.errorw(f"[menu] Không thể thả reaction xác nhận: {e}")
def _response_message_ids(response):
    msg_fields = ("msgId", "msg_id", "messageId", "message_id", "globalMsgId", "gMsgID")
    cli_fields = ("clientId", "cliMsgId", "cli_id", "cMsgID", "clientMsgId")
    def _value(obj, names):
        if isinstance(obj, dict):
            for name in names:
                if obj.get(name) is not None:
                    return obj[name]
        for name in names:
            value = getattr(obj, name, None)
            if value is not None:
                return value
        return None
    pending = [response]
    visited = set()
    fallback_msg = fallback_cli = None
    while pending:
        current = pending.pop(0)
        if current is None or id(current) in visited:
            continue
        visited.add(id(current))
        msg_id, cli_id = _value(current, msg_fields), _value(current, cli_fields)
        if msg_id is not None and cli_id is not None:
            return msg_id, cli_id
        fallback_msg = fallback_msg or msg_id
        fallback_cli = fallback_cli or cli_id
        if isinstance(current, dict):
            for name in ("data", "result", "message", "msg"):
                child = current.get(name)
                if isinstance(child, (dict, list, tuple)):
                    pending.append(child)
        elif isinstance(current, (list, tuple)):
            pending.extend(current)
        else:
            for name in ("data", "result", "message", "msg"):
                child = getattr(current, name, None)
                if isinstance(child, (dict, list, tuple)):
                    pending.append(child)
    return fallback_msg, fallback_cli
def _start_menu_timer(self, key, msg_id, cli_id, thread_id, thread_type):
    _MENU_TIMER_FLAGS[key] = True
    def _loop():
        for i in range(Timeout, 0, -1):
            if not _MENU_TIMER_FLAGS.get(key):
                break
            try:
                message = MessageObject(msgId=msg_id, cliMsgId=cli_id, msgType="webchat")
                self.sendMultiReaction(message, "🕐", thread_id, thread_type, 102229, numreact=i)
                time.sleep(1)
                self.sendMultiReaction(message, "", thread_id, thread_type, -1, numreact=i)
            except Exception as e:
                logger.errorw(f"[menu-timer] sendMultiReaction lỗi: {e}")
                break
        _MENU_TIMER_FLAGS.pop(key, None)
    threading.Thread(target=_loop, daemon=True).start()
def _stop_menu_timer(self, key):
    _MENU_TIMER_FLAGS[key] = False
def _del_menu_msg(self, state: dict):
    try:
        msg_id = state.get("msgId")
        cli_id = state.get("clientId")
        t_id   = state.get("threadId")
        t_type = state.get("typeGr")
        if not (msg_id and cli_id and t_id):
            logger.warning(f"[menu] Bỏ qua xoá menu cũ — thiếu ID: msgId={msg_id!r} clientId={cli_id!r} threadId={t_id!r}")
            return
        is_group = t_type == ThreadType.GROUP or getattr(t_type, "value", t_type) == ThreadType.GROUP.value
        if is_group:
            self.deleteMessage(msg_id, self.uid, cli_id, t_id)
        else:
            self.undoMessage(msg_id, cli_id, t_id, t_type)
    except Exception as e:
        logger.error(f"[menu] Xoá/undo menu cũ THẤT BẠI (msgId={state.get('msgId')!r}, clientId={state.get('clientId')!r}): {e!r}", exc_info=True)
def InitTimeoutMenu(self, interval=1):
    if _sys.modules.get(_MENU_THREAD_KEY):
        return
    _sys.modules[_MENU_THREAD_KEY] = True
    def Loop():
        while True:
            now = time.time()
            for key, state in list(_GLOBAL_MENU_STATES.items()):
                if now - state["time"] > Timeout:
                    if state.get("_expired"):
                        continue
                    state["_expired"] = True
                    if state.get("use_clock_timer"):
                        _stop_menu_timer(self, key)
                    _del_menu_msg(self, state)
                    _GLOBAL_MENU_STATES.pop(key, None)
                    if state.get("use_clock_timer"):
                        try:
                            uid_part = key.split(":")[0]
                            self.sendMentionStyle(
                                "Menu đã hết hạn, gọi lại để xem nhé.",
                                uid_part,
                                state["threadId"],
                                state["typeGr"],
                            )
                        except Exception:
                            pass
            time.sleep(interval)
    threading.Thread(target=Loop, daemon=True).start()
def menuCommand(self, message, data, userId, threadId, type):
    try:
        msg_text = (message.text if hasattr(message, "text") else str(message)).strip()
        args     = msg_text.split()
        sub      = args[1].lower() if len(args) > 1 else ""
        config     = load_command_config(self.uid)
        if not config and getattr(self, "commands", None):
            from app.module.commandLoader import write_command_config
            write_command_config(self.uid, self.commands)
            config = load_command_config(self.uid)
        user_level = self.permissionLevel(userId, threadId)
        items      = _build_cmd_list(config)
        total_page = math.ceil(len(items) / MAX_PER_PAGE) or 1
        prefix     = self.prefix
        if sub == "use":
            style_arg = args[2] if len(args) > 2 else ""
            if style_arg not in ("1", "2"):
                self.replyMessageStyle(
                    "Dùng: menu use 1 (dạng lưới)  hoặc  menu use 2 (dạng cây)",
                    data, threadId, type,
                    color=MsgStyle.ERROR.value, title=MsgStyle.ERROR.title,
                )
                return
            _set_menu_style(self.uid, style_arg)
            self.replyMessageStyle(
                f"Đã đổi menu chính sang dạng {style_arg}.",
                data, threadId, type,
                color=MsgStyle.SUCCESS.value, title=MsgStyle.SUCCESS.title,
            )
            return
        if sub == "show" and len(args) > 2 and args[2].lower() == "all":
            _send_show_all(self, data, threadId, type, config)
            return
        if sub == "all":
            user_cmds  = sorted(it["name"] for it in items if it["permission"] == 0)
            admin_cmds = sorted(it["name"] for it in items if it["permission"] > 0)
            parts = []
            if user_cmds:
                parts.append(("Functions user:\n", "b,f_16"))
                parts.append((" - ".join(user_cmds) + "\n", None))
            if admin_cmds:
                parts.append(("Functions admin:\n", "b,f_16"))
                parts.append((" - ".join(admin_cmds) + "\n", None))
            parts.append((f"Total: {len(items)} commands", "b,f_16"))
            _reply_rich(self, data, threadId, type, parts)
            return
        if sub in ("refresh", "lammoi", "làmmới"):
            with _MENU_CACHE_LOCK:
                removed = [k for k in _MENU_IMG_CACHE if k.startswith(f"{self.uid}_")]
                for k in removed:
                    _MENU_IMG_CACHE.pop(k, None)
                _save_menu_cache()
            self.replyMessageStyle(
                f"Đã xoá {len(removed)} ảnh menu cache, lần gọi !menu tiếp theo sẽ render lại.",
                data, threadId, type,
                color=MsgStyle.SUCCESS.value, title=MsgStyle.SUCCESS.title,
            )
            return
        if sub == "bg":
            bg_arg = args[2].lower() if len(args) > 2 else ""
            if bg_arg in ("off", "reset", "clear", "xoa", "xóa"):
                had = _MENU_BG_META.pop(str(self.uid), None)
                _save_menu_bg_meta()
                if had and had.get("path"):
                    try:
                        os.remove(had["path"])
                    except Exception:
                        pass
                n = _clear_menu_render_cache(self.uid)
                self.replyMessageStyle(
                    f"Đã gỡ nền custom, menu về lại nền mặc định (đã xoá {n} ảnh cache).",
                    data, threadId, type,
                    color=MsgStyle.SUCCESS.value, title=MsgStyle.SUCCESS.title,
                )
                return
            image_url = _extract_reply_image_url(data)
            if not image_url:
                err_msg = _build_tag_message(
                    self, userId, threadId,
                    "Please quote/reply the image you want to use as the menu background.",
                )
                try:
                    self.sendMessage(err_msg, threadId, type)
                except Exception:
                    self.replyMessageStyle(
                        "Please quote/reply the image you want to use as the menu background.",
                        data, threadId, type,
                        color=MsgStyle.ERROR.value, title=MsgStyle.ERROR.title,
                    )
                return
            local_path = _download_menu_bg(image_url, self.uid)
            if not local_path:
                self.replyMessageStyle(
                    "Tải ảnh nền thất bại, thử lại hoặc reply ảnh khác.",
                    data, threadId, type,
                    color=MsgStyle.ERROR.value, title=MsgStyle.ERROR.title,
                )
                return
            _MENU_BG_META[str(self.uid)] = {"path": local_path, "time": time.time()}
            _save_menu_bg_meta()
            _clear_menu_render_cache(self.uid)
            success_msg = _build_tag_message(
                self, userId, threadId,
                "Đã cập nhật background mới rồi nha!",
            )
            try:
                self.sendMessage(success_msg, threadId, type)
            except Exception:
                self.replyMessageStyle(
                    "Đã cập nhật background mới rồi nha!",
                    data, threadId, type,
                    color=MsgStyle.SUCCESS.value, title=MsgStyle.SUCCESS.title,
                )
            return
        menu_style = _get_menu_style(self.uid)
        try:
            page = max(1, min(int(sub), total_page)) if sub.isdigit() else 1
        except Exception:
            page = 1
        if menu_style == "2":
            page = 1
            total_page = 1
        key = _menu_key(userId, threadId)
        _clear_thread_menus(self, threadId)
        state = {
            "page":       page,
            "total_page": total_page,
            "items":      items,
            "prefix":     prefix,
            "user_level": user_level,
            "msgId":      None,
            "clientId":   None,
            "threadId":   threadId,
            "typeGr":     type,
            "time":       time.time(),
            "use_clock_timer": menu_style == "2",
        }
        if menu_style == "2":
            self.sendReaction(data, "", threadId, type, -1)
            self.sendReaction(data, "🕖", threadId, type, 100000000)
            resp = _send_page_v2(self, state, userId, threadId, type)
            self.sendReaction(data, "", threadId, type, -1)
            self.sendReaction(data, "/-ok", threadId, type, 100000000)
        else:
            resp = _send_page(self, page, state, userId, threadId, type)
        msg_id, cli_id = _response_message_ids(resp)
        state["msgId"]    = msg_id
        state["clientId"] = cli_id
        state["time"]     = time.time()
        _GLOBAL_MENU_STATES[key] = state
        if state["use_clock_timer"]:
            _start_menu_timer(self, key, msg_id, cli_id, threadId, type)
    except Exception as e:
        logger.errorw(f"menu error: {e}")
        self.replyMessageStyle(
            f"Lỗi hiển thị menu: {e}", data, threadId, type,
            color=MsgStyle.ERROR.value, title=MsgStyle.ERROR.title,
        )
def MenuReply(self, MessageObj, Data, UserId, ThreadId, ThreadType):
    key   = _menu_key(UserId, ThreadId)
    state = _GLOBAL_MENU_STATES.get(key)
    if not state:
        return
    if time.time() - state["time"] > Timeout:
        if state.get("use_clock_timer"):
            _stop_menu_timer(self, key)
        _del_menu_msg(self, state)
        _GLOBAL_MENU_STATES.pop(key, None)
        return
    Msg    = _strip_mention(self, MessageObj, Data)
    action, target_page = _parse_menu_arg(Msg)
    if action is None:
        return
    total_page = state["total_page"]
    cur_page   = state["page"]
    if action == "exit":
        if state.get("use_clock_timer"):
            _stop_menu_timer(self, key)
        _del_menu_msg(self, state)
        _GLOBAL_MENU_STATES.pop(key, None)
        self.replyMessageStyle(
            "ok", Data, ThreadId, ThreadType,
            color=MsgStyle.SUCCESS.value, title=MsgStyle.SUCCESS.title,
        )
        return
    if action == "next":
        if target_page is not None:
            page = max(1, min(target_page, total_page))
        else:
            page = cur_page + 1
        if page > total_page:
            self.sendMentionStyle(
                f"Đây là trang cuối rồi ({cur_page}/{total_page}).",
                UserId, ThreadId, ThreadType,
            )
            return
        if page == cur_page:
            self.sendMentionStyle(
                f"Bạn đang ở trang {cur_page} rồi.",
                UserId, ThreadId, ThreadType,
            )
            return
        _go_to_page(self, page, state, key, Data, UserId, ThreadId, ThreadType)
        return
    if action == "prev":
        page = cur_page - 1
        if page < 1:
            self.sendMentionStyle(
                f"Đây là trang đầu rồi (1/{total_page}).",
                UserId, ThreadId, ThreadType,
            )
            return
        _go_to_page(self, page, state, key, Data, UserId, ThreadId, ThreadType)
        return
    if action == "goto":
        page = max(1, min(target_page, total_page))
        if page == cur_page:
            self.sendMentionStyle(
                f"Bạn đang ở trang {cur_page} rồi.",
                UserId, ThreadId, ThreadType,
            )
            return
        _confirm_numeric_navigation(self, Data, ThreadId, ThreadType)
        _go_to_page(self, page, state, key, Data, UserId, ThreadId, ThreadType)
        return
def _go_to_page(self, page, state, key, Data, UserId, ThreadId, ThreadType):
    _del_menu_msg(self, state)
    state["page"]     = page
    state["msgId"]    = None
    state["clientId"] = None
    resp = _send_page(self, page, state, UserId, ThreadId, ThreadType)
    msg_id, cli_id = _response_message_ids(resp)
    if not (msg_id and cli_id):
        logger.warning(f"[menu] _response_message_ids() KHÔNG lấy được đủ ID từ response gửi trang {page}: msg_id={msg_id!r} cli_id={cli_id!r} | response={resp!r}")
    state["msgId"]    = msg_id
    state["clientId"] = cli_id
    state["time"]     = time.time()
    _GLOBAL_MENU_STATES[key] = state
dependencies = {
    "name":        "menu",
    "permission":  0,
    "cooldown":    5,
    "description": "Hiển thị danh sách lệnh (gõ số trơn để chuyển trang; menu cũ tự xoá; menu use 1: lưới | menu use 2: cây | menu show all: full list theo quyền | menu bg [reply ảnh]: đổi nền menu | menu bg off: gỡ nền custom)",
    "main":        menuCommand,
    "onLoad":      InitTimeoutMenu,
}