from app.core.index import *
from api.util.Enum import PermissionLevel, MsgStyle, ThreadType
from src.services.pillow.menuDraw import draw_menu, MAX_PER_PAGE
from app.module.commandLoader import _reply_rich
import os, math, threading, time, json, hashlib
CACHE_DIR = "data/assets/cache/image"
Timeout   = 60
HELP_TITLE = "HỆ THỐNG LỆNH-DUCTIEN"
HELP_CACHE_FILE = "data/assets/cache/help_cache.json"
import sys as _sys
_HELP_STATES_KEY = "__zbot_help_states__"
_HELP_THREAD_KEY = "__zbot_help_timeout_started__"
_HELP_TIMER_KEY  = "__zbot_help_timer_flags__"
if _HELP_STATES_KEY not in _sys.modules:
    _sys.modules[_HELP_STATES_KEY] = {}
if _HELP_THREAD_KEY not in _sys.modules:
    _sys.modules[_HELP_THREAD_KEY] = False
if _HELP_TIMER_KEY not in _sys.modules:
    _sys.modules[_HELP_TIMER_KEY] = {}
_GLOBAL_HELP_STATES: dict[str, dict] = _sys.modules[_HELP_STATES_KEY]
_HELP_TIMER_FLAGS: dict[str, bool] = _sys.modules[_HELP_TIMER_KEY]
_HELP_IMG_CACHE_KEY = "__zbot_help_img_cache__"
if _HELP_IMG_CACHE_KEY not in _sys.modules:
    _loaded = {}
    try:
        if os.path.exists(HELP_CACHE_FILE):
            with open(HELP_CACHE_FILE, "r", encoding="utf-8") as f:
                _loaded = json.load(f)
    except Exception:
        _loaded = {}
    _sys.modules[_HELP_IMG_CACHE_KEY] = _loaded
_HELP_IMG_CACHE: dict[str, dict] = _sys.modules[_HELP_IMG_CACHE_KEY]
_HELP_CACHE_LOCK = threading.Lock()
def _help_cache_key(uid, page: int, prefix: str, title: str, chunk: list[dict]) -> str:
    raw = json.dumps(
        {"chunk": chunk, "prefix": prefix, "title": title, "page": page},
        sort_keys=True, ensure_ascii=False,
    )
    digest = hashlib.md5(raw.encode("utf-8")).hexdigest()[:16]
    return f"{uid}_p{page}_{digest}"
def _save_help_cache():
    try:
        os.makedirs(os.path.dirname(HELP_CACHE_FILE) or ".", exist_ok=True)
        with open(HELP_CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(_HELP_IMG_CACHE, f, ensure_ascii=False)
    except Exception as e:
        print(f"[help] lỗi lưu cache ảnh help: {e}")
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
def _parse_help_arg(msg: str):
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
def _send_help_page(self, page: int, state: dict, userId, threadId, threadType):
    items      = state["items"]
    total_page = state["total_page"]
    prefix     = state["prefix"]
    user_level = state["user_level"]
    chunk = items[(page - 1) * MAX_PER_PAGE: page * MAX_PER_PAGE]
    title = HELP_TITLE
    cache_key = _help_cache_key(self.uid, page, prefix, title, chunk)
    cached    = _HELP_IMG_CACHE.get(cache_key)
    if cached and cached.get("url"):
        img_url, w, h = cached["url"], cached["w"], cached["h"]
    else:
        out_path = os.path.join(CACHE_DIR, f"help_{self.uid}_p{page}_{cache_key}.jpg")
        os.makedirs(CACHE_DIR, exist_ok=True)
        w, h = draw_menu(
            chunk, out_path,
            page=page, total_page=total_page,
            prefix=prefix, user_level=user_level,
            bot_name=title,
        )
        img_url = None
        try:
            res = self._uploadImage(out_path, threadId, threadType)
            if isinstance(res, dict):
                img_url = res.get("normalUrl") or res.get("hdUrl")
            elif isinstance(res, str) and res.startswith("http"):
                img_url = res
        except Exception as e:
            print(f"[help] _uploadImage error: {e}")
        finally:
            try:
                os.remove(out_path)
            except Exception:
                pass
        if not img_url:
            return None
        with _HELP_CACHE_LOCK:
            _HELP_IMG_CACHE[cache_key] = {"url": img_url, "w": w, "h": h, "time": time.time()}
            _save_help_cache()
    try:
        resp = self.sendRemoteImage(
            img_url, threadId, threadType,
            width=w, height=h,
        )
    except Exception as e:
        print(f"[help] sendRemoteImage error: {e}")
        resp = None
    return resp
def _help_key(userId, threadId) -> str:
    return f"{userId}:{threadId}"
def _start_help_timer(self, key, msg_id, cli_id, thread_id, thread_type):
    _HELP_TIMER_FLAGS[key] = True
    def _loop():
        for i in range(Timeout, 0, -1):
            if not _HELP_TIMER_FLAGS.get(key):
                break
            try:
                self.sendMultiReaction(
                    MessageObject(msgId=msg_id, cliMsgId=cli_id, msgType="webchat"),
                    "🕐", thread_id, thread_type, 102229, numreact=i
                )
                time.sleep(1)
                self.sendMultiReaction(
                    MessageObject(msgId=msg_id, cliMsgId=cli_id, msgType="webchat"),
                    "", thread_id, thread_type, -1, numreact=i
                )
            except Exception as e:
                logger.errorw(f"[help-timer] sendMultiReaction lỗi: {e}")
                break
        _HELP_TIMER_FLAGS.pop(key, None)
    threading.Thread(target=_loop, daemon=True).start()
def _stop_help_timer(self, key):
    _HELP_TIMER_FLAGS[key] = False
def _del_help_msg(self, state: dict):
    try:
        msg_id = state.get("msgId")
        cli_id = state.get("clientId")
        t_id   = state.get("threadId")
        t_type = state.get("typeGr")
        if not (msg_id and cli_id and t_id):
            return
        if t_type == ThreadType.GROUP:
            self.deleteMessage(msg_id, self.uid, cli_id, t_id)
        else:
            self.undoMessage(msg_id, cli_id, t_id, t_type)
    except Exception:
        pass
def InitTimeoutHelp(self, interval=1):
    if _sys.modules.get(_HELP_THREAD_KEY):
        return
    _sys.modules[_HELP_THREAD_KEY] = True
    def Loop():
        while True:
            now = time.time()
            for key, state in list(_GLOBAL_HELP_STATES.items()):
                if now - state["time"] > Timeout:
                    if state.get("_expired"):
                        continue
                    state["_expired"] = True
                    _stop_help_timer(self, key)
                    _del_help_msg(self, state)
                    _GLOBAL_HELP_STATES.pop(key, None)
                    try:
                        uid_part = key.split(":")[0]
                        self.sendMentionStyle(
                            "Help đã hết hạn, gọi lại để xem nhé.",
                            uid_part,
                            state["threadId"],
                            state["typeGr"],
                        )
                    except Exception:
                        pass
            time.sleep(interval)
    threading.Thread(target=Loop, daemon=True).start()
def helpCommand(self, message, data, userId, threadId, type):
    try:
        msg_text = (message.text if hasattr(message, "text") else str(message)).strip()
        args     = msg_text.split()
        sub      = args[1].lower() if len(args) > 1 else ""
        config = load_command_config(self.uid)
        if sub == "show" and len(args) > 2 and args[2].lower() == "all":
            items = _build_cmd_list(config)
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
        user_level = self.permissionLevel(userId, threadId)
        items      = _build_cmd_list(config)
        total_page = math.ceil(len(items) / MAX_PER_PAGE) or 1
        prefix     = self.prefix
        try:
            page = max(1, min(int(sub), total_page)) if sub.isdigit() else 1
        except Exception:
            page = 1
        key = _help_key(userId, threadId)
        old = _GLOBAL_HELP_STATES.get(key)
        if old:
            _stop_help_timer(self, key)
            _del_help_msg(self, old)
            _GLOBAL_HELP_STATES.pop(key, None)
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
        }
        self.sendReaction(data, "", threadId, type, -1)
        self.sendReaction(data, "💅", threadId, type, 100000000)
        resp = _send_help_page(self, page, state, userId, threadId, type)
        self.sendReaction(data, "", threadId, type, -1)
        self.sendReaction(data, "👀", threadId, type, 100000000)
        msg_id = getattr(resp, "msgId", None)
        cli_id = getattr(resp, "clientId", None)
        if not msg_id or not cli_id:
            if resp is None:
                self.replyMessageStyle(
                    "Không tạo được ảnh danh sách lệnh, thử lại sau.",
                    data, threadId, type, color="r", title="ERROR",
                )
            return
        state["msgId"]    = msg_id
        state["clientId"] = cli_id
        state["time"]     = time.time()
        _GLOBAL_HELP_STATES[key] = state
        _start_help_timer(self, key, msg_id, cli_id, threadId, type)
    except Exception as e:
        self.sendReaction(data, "", threadId, type, -1)
        logger.errorw(f"help error: {e}")
        self.replyMessageStyle(
            f"Lỗi hiển thị help: {e}", data, threadId, type,
            color=MsgStyle.ERROR.value, title=MsgStyle.ERROR.title,
        )
def HelpReply(self, MessageObj, Data, UserId, ThreadId, ThreadType):
    key   = _help_key(UserId, ThreadId)
    state = _GLOBAL_HELP_STATES.get(key)
    if not state:
        return
    if time.time() - state["time"] > Timeout:
        _stop_help_timer(self, key)
        _del_help_msg(self, state)
        _GLOBAL_HELP_STATES.pop(key, None)
        return
    Msg    = _strip_mention(self, MessageObj, Data)
    action, target_page = _parse_help_arg(Msg)
    if action is None:
        return
    total_page = state["total_page"]
    cur_page   = state["page"]
    if action == "exit":
        _stop_help_timer(self, key)
        _del_help_msg(self, state)
        _GLOBAL_HELP_STATES.pop(key, None)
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
        _go_to_help_page(self, page, state, key, Data, UserId, ThreadId, ThreadType)
        return
    if action == "prev":
        page = cur_page - 1
        if page < 1:
            self.sendMentionStyle(
                f"Đây là trang đầu rồi (1/{total_page}).",
                UserId, ThreadId, ThreadType,
            )
            return
        _go_to_help_page(self, page, state, key, Data, UserId, ThreadId, ThreadType)
        return
    if action == "goto":
        page = max(1, min(target_page, total_page))
        if page == cur_page:
            self.sendMentionStyle(
                f"Bạn đang ở trang {cur_page} rồi.",
                UserId, ThreadId, ThreadType,
            )
            return
        _go_to_help_page(self, page, state, key, Data, UserId, ThreadId, ThreadType)
        return
def _go_to_help_page(self, page, state, key, Data, UserId, ThreadId, ThreadType):
    _stop_help_timer(self, key)
    _del_help_msg(self, state)
    state["page"]     = page
    state["msgId"]    = None
    state["clientId"] = None
    self.sendReaction(Data, "", ThreadId, ThreadType, -1)
    self.sendReaction(Data, "💅", ThreadId, ThreadType, 100000000)
    resp = _send_help_page(self, page, state, UserId, ThreadId, ThreadType)
    self.sendReaction(Data, "", ThreadId, ThreadType, -1)
    self.sendReaction(Data, "👀", ThreadId, ThreadType, 100000000)
    msg_id = getattr(resp, "msgId", None)
    cli_id = getattr(resp, "clientId", None)
    if not msg_id or not cli_id:
        _GLOBAL_HELP_STATES.pop(key, None)
        return
    state["msgId"]    = msg_id
    state["clientId"] = cli_id
    state["time"]     = time.time()
    _GLOBAL_HELP_STATES[key] = state
    _start_help_timer(self, key, msg_id, cli_id, ThreadId, ThreadType)
dependencies = {
    "name":        "help",
    "permission":  0,
    "cooldown":    5,
    "description": "Xem hướng dẫn sử dụng bot (dùng .help [số trang] hoặc .help show all, gõ trơn next/back để chuyển trang)",
    "main":        helpCommand,
    "onLoad":      InitTimeoutHelp,
}