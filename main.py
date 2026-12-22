import sys as _sys
for _stream in (_sys.stdout, _sys.stderr):
    try:
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    except Exception:
        pass
try:
    from dotenv import load_dotenv as _load_dotenv
    _load_dotenv(override=False)
except Exception:
    pass
from collections import OrderedDict as _OrderedDict
import gc as _gc
import threading as _threading
from app.login.client import *
from app.helpers.methods import *
from app.module.commandLoader import *
from app.helpers.message import *
import time
import os as _os, shutil as _shutil
if _shutil.which("ffmpeg") is None:
    try:
        import imageio_ffmpeg as _iio_ff
        _ff_exe = _iio_ff.get_ffmpeg_exe()
        if _ff_exe and _os.path.isfile(_ff_exe):
            _os.environ.setdefault("FFMPEG_PATH", _ff_exe)
            _os.environ.setdefault("FFMPEG_BINARY", _ff_exe)
            _shim_dir = _os.path.abspath("data/assets/cache/bin")
            _os.makedirs(_shim_dir, exist_ok=True)
            _shim_name = "ffmpeg.exe" if _os.name == "nt" else "ffmpeg"
            _shim_path = _os.path.join(_shim_dir, _shim_name)
            if not _os.path.exists(_shim_path):
                try:
                    _os.symlink(_ff_exe, _shim_path)
                except OSError:
                    try:
                        _os.link(_ff_exe, _shim_path)
                    except OSError:
                        _shutil.copy2(_ff_exe, _shim_path)
                try:
                    _os.chmod(_shim_path, 0o755)
                except OSError:
                    pass
            _cur_path = _os.environ.get("PATH", "")
            if _shim_dir not in _cur_path.split(_os.pathsep):
                _os.environ["PATH"] = _shim_dir + _os.pathsep + _cur_path
            try:
                from pydub import AudioSegment as _AS
                _AS.converter = _ff_exe
                _AS.ffmpeg = _ff_exe
            except Exception:
                pass
    except Exception:
        pass
try:
    from PIL import ImageFont as _ImageFont
    if not getattr(_ImageFont, "_vn_fallback_patched", False):
        _orig_truetype = _ImageFont.truetype
        _VN_BASE = _os.path.dirname(_os.path.abspath(__file__))
        def _pick_vn_fallback(font_name: str) -> str:
            low = _os.path.basename(str(font_name)).lower()
            if "italic" in low:
                cand = "assets/font/Opensans/static/Opensans/OpenSans-Italic.ttf"
            elif any(k in low for k in ("extrabold", "black", "heavy")):
                cand = "assets/font/Opensans/static/Opensans/OpenSans-ExtraBold.ttf"
            elif "semibold" in low:
                cand = "assets/font/Opensans/static/Opensans/OpenSans-SemiBold.ttf"
            elif "bold" in low or low.endswith(("bd.ttf", "b.ttf")):
                cand = "assets/font/BeVietnamPro/BeVietnamPro-Bold.ttf"
            elif "medium" in low:
                cand = "assets/font/Opensans/static/Opensans/OpenSans-Medium.ttf"
            else:
                cand = "assets/font/BeVietnamPro/BeVietnamPro-Regular.ttf"
            return _os.path.join(_VN_BASE, cand)
        def _safe_truetype(font=None, size=10, *args, **kwargs):
            if isinstance(font, (str, _os.PathLike)) and "poppins" in _os.path.basename(str(font)).lower():
                fb = _pick_vn_fallback(str(font))
                if _os.path.isfile(fb):
                    font = fb
            try:
                return _orig_truetype(font, size, *args, **kwargs)
            except OSError:
                if isinstance(font, (str, _os.PathLike)):
                    fb = _pick_vn_fallback(str(font))
                    if _os.path.isfile(fb):
                        return _orig_truetype(fb, size, *args, **kwargs)
                raise
        _ImageFont.truetype = _safe_truetype
        _ImageFont._vn_fallback_patched = True
except Exception:
    pass
from src.command.antimanager.index import handleListenAnti
from src.services.utils.im_core import DontcareMessage
from src.services.utils.lazy_undo import handle_reaction_undo, handle_text_undo, push_bot_message
from src.services.utils.recall_cache import remember_message, handle_recall
from src.services.utils.rep_react import handle_rep_react
from src.services.init.index import *
from app.module.message import *
from src.command.music.timeout import *
from src.command.groupBot.ckg import handle_ckg_mention
from src.command.music.nhaccuatui import InitTimeoutNct
from src.command.bot_services.bot_manager.menu import InitTimeoutMenu
from src.command.bot_services.bot_manager.download import DownloadAutoLink
from src.command.chat_bot.meme import InitTimeoutMeme
from src.command.groupBot.blockBot import is_bot_blocked
from api.util.Enum import ThreadType
_MAINTENANCE_STARTED = False
_LOW_MEM = bool(_os.environ.get("RENDER") or _os.environ.get("LOW_MEM_MODE") == "1")
_CACHE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".mp3", ".mp4", ".m4a", ".wav", ".ogg", ".aac", ".tmp"}
_PROTECTED_DIRS = {"event_bg", "web_bg", "check_bg", "giaykhen_bg", "font", "fonts", "pstk_lists"}
_PROTECTED_FILES = {"global_bg.jpg"}
def _get_rss_mb() -> float:
    try:
        import psutil as _psutil
        return _psutil.Process(_os.getpid()).memory_info().rss / (1024 * 1024)
    except Exception:
        return 0.0
def _cleanup_temp_caches(max_age_seconds: int = 1800) -> int:
    now = time.time()
    removed = 0
    cache_roots = ("data/assets/cache", "modules/cache", "assets_cache", "src/command/chat_bot/cache")
    for root_dir in cache_roots:
        if not _os.path.isdir(root_dir):
            continue
        for cur_root, dirnames, filenames in _os.walk(root_dir):
            dirnames[:] = [d for d in dirnames if d.lower() not in _PROTECTED_DIRS]
            for fn in filenames:
                low = fn.lower()
                if low in _PROTECTED_FILES:
                    continue
                _, ext = _os.path.splitext(low)
                if ext not in _CACHE_EXTS:
                    continue
                fp = _os.path.join(cur_root, fn)
                try:
                    if (now - _os.path.getmtime(fp)) >= max_age_seconds:
                        _os.remove(fp)
                        removed += 1
                except Exception:
                    pass
    return removed
def _start_hosting_maintenance():
    global _MAINTENANCE_STARTED
    if _MAINTENANCE_STARTED:
        return
    _MAINTENANCE_STARTED = True
    interval = 300 if _LOW_MEM else 900
    def _loop():
        while True:
            time.sleep(interval)
            try:
                _cleanup_temp_caches(1800)
            except Exception:
                pass
            if _LOW_MEM and _get_rss_mb() > 280:
                try:
                    from src.services.utils.jsonio import invalidate_settings_cache
                    invalidate_settings_cache()
                except Exception:
                    pass
            try:
                _gc.collect()
            except Exception:
                pass
    _threading.Thread(target=_loop, name="hosting-maintenance", daemon=True).start()
def _emit_ws(channel: str, direction: str, kind: str, bot_uid: str = "", user_id: str = "",
             thread_id: str = "", is_group=None, text: str = ""):
    try:
        from app.ws import ws_hub, ws_store
        item = ws_store.record(
            direction=direction,
            kind=kind,
            bot_uid=str(bot_uid or ""),
            user_id=str(user_id or ""),
            thread_id=str(thread_id or ""),
            is_group=is_group,
            text=text,
        )
        ws_hub.publish(channel, item)
    except Exception:
        pass
class zrcapis(ZaloAPI, Methods, Utilsmodule, commandHandles, MessageHelper, Listen, MediaCache):
    def __init__(self, api_key, secret_key, imei=None, session_cookies=None,
                 prefix="", group_prefix=None, private_prefix=None, is_main_bot=None):
        super().__init__(api_key, secret_key, imei, session_cookies)
        self.audiomackStates:  dict[str, dict] = {}
        self.soundcloudStates: dict[str, dict] = {}
        self.zingStates:       dict[str, dict] = {}
        self.nctStates:        dict[str, dict] = {}
        self.menuStates:       dict[str, dict] = {}
        self.memeStates:       dict[str, dict] = {}
        InitTimeoutAudiomack(self)
        InitTimeoutSoundCloud(self)
        InitTimeoutZing(self)
        InitTimeoutNct(self)
        InitTimeoutMenu(self)
        InitTimeoutMeme(self)
        self.is_main_bot     = is_main_bot
        self.prefix          = prefix or ","
        self.group_prefix    = self.prefix
        self.private_prefix  = self.prefix
        self.imei            = imei
        self.session_cookies = session_cookies
        self.secret_key      = secret_key
        self.api_key         = api_key
        self.bot             = self.fetchAccountInfo().profile.displayName
        self.msgUser:      dict[str, str]  = {}
        self._botMessages: dict[str, dict] = {}
        self.clicc                         = _OrderedDict()
        self._clicc_lock                   = _threading.Lock()
        self.commands = loader(self, "src/command")
        initAdmin(self)
        doneRestart(self)
        try:
            if bool((read_settings(self.uid) or {}).get("autoAcceptFriend", False)):
                from src.services.utils.im_core import initCheckFriendRequests
                initCheckFriendRequests(self)
        except Exception as _af_e:
            print(f"[ERROR initCheckFriendRequests] {_af_e}")
        _start_hosting_maintenance()
    def set_prefix_live(self, new_prefix: str):
        self.prefix = new_prefix
        self.group_prefix = new_prefix
        self.private_prefix = new_prefix
    def send(self, message, threadId, type=ThreadType.USER, mark_message=None, ttl=0):
        sent = super().send(message, threadId, type, mark_message, ttl)
        push_bot_message(self, sent, threadId)
        _emit_ws("out", "out", "send", self.uid, self.uid, threadId, self._is_group(type), getattr(message, "text", str(message)))
        return sent
    def replyMessageStyle(self, message, replyMsg, threadId, threadType, ttl=0,
                          color=None, title=None, mention=None, userId=None):
        if title in ("SUCCESS", "WARNING", "FAILED"):
            try:
                import style as _style_mod
                title = _style_mod.get_title_style(self.uid, title).get("text", title)
            except Exception:
                pass
        try:
            sent = super().replyMessageStyle(message, replyMsg, threadId, threadType, ttl,
                                             color, title, mention, userId)
        except Exception as _q_err:
            logger.warning(f"[replyMessageStyle] quote lỗi, fallback sendMessageStyle: {_q_err}")
            sent = self.sendMessageStyle(message, threadId, threadType, ttl=ttl,
                                         color=color, title=title, mention=mention, userId=userId)
        push_bot_message(self, sent, threadId)
        _emit_ws("out", "out", "reply", self.uid, userId or self.uid, threadId, self._is_group(threadType), str(message))
        return sent
    def onEvent(self, EventData, EventType):
        from src.events.zaloEvent import ZaloEventHandle
        try:
            groupId = str(getattr(EventData, "groupId", "") or "")
            _emit_ws("event", "ev", str(getattr(EventType, "name", EventType))[:24], self.uid, "", groupId, bool(groupId), "")
            from api.app.event import GroupEventType
            from src.command.antimanager.antiadd import is_antiadd_active, handle_antiadd_event
            if EventType == GroupEventType.JOIN and groupId and is_antiadd_active(self.uid):
                members = getattr(EventData, "updateMembers", []) or []
                joined_ids = [
                    str((m.get("id") if isinstance(m, dict) else getattr(m, "id", "")) or "")
                    for m in members
                ]
                if str(self.uid) in joined_ids:
                    handle_antiadd_event(self, groupId)
                    return
            if groupId and self._is_bot_off(groupId):
                return
            ZaloEventHandle(self, EventData, EventType)
        except Exception as e:
            import traceback
            print(f"[ERROR onEvent] {e}\n{traceback.format_exc()}")
    def onMessage(self, mid, userId, message, data, threadId, type):
        try:
            msgType = getattr(data, "msgType", None) or ""
            if not self._dedup(data, msgType):
                return
            if msgType == "chat.undo":
                try:
                    if not (self._is_group(type) and self._is_bot_off(threadId)):
                        handle_recall(self, data, threadId, type)
                except Exception as e:
                    print(f"[ERROR handle_recall] {e}")
                return
            if self._is_ignored(msgType):
                return
            try:
                remember_message(self, mid, userId, message, data, threadId, type)
            except Exception as e:
                print(f"[ERROR remember_message] {e}")
            if msgType == "chat.reaction":
                handle_reaction_undo(self, message, data, userId, threadId, type)
                try:
                    from src.command.games.masoi import masoi_react_join
                    masoi_react_join(self, data, userId, threadId, type)
                except Exception:
                    pass
                return
            message, msg = self._normalize_message(message, msgType, data)
            is_grp = self._is_group(type)
            if is_grp:
                try:
                    settings = read_settings(self.uid) or {}
                except Exception:
                    settings = {}
                tid_s = str(threadId)
                bot_is_on = bool((settings.get("botOn") or {}).get(tid_s))
                if not bot_is_on:
                    is_high_admin = False
                    try:
                        is_high_admin = self.permissionLevel(str(userId), threadId) >= PermissionLevel.HIGH_ADMIN.value
                    except Exception:
                        is_high_admin = False
                    try:
                        from app.ws import ws_hub
                        if is_high_admin or getattr(ws_hub, "_clients", None):
                            _emit_ws("msg", "in", msgType or "webchat", self.uid, userId, threadId, True, msg)
                    except Exception:
                        pass
                    if is_high_admin:
                        self._handle_authed(message, msg, data, userId, threadId, type)
                    return
            _emit_ws("msg", "in", msgType or "webchat", self.uid, userId, threadId, is_grp, msg)
            try:
                from src.command.chat_bot.e import add_message
                if msg and msgType in ("chat.webchat", "webchat", "") and str(userId) != str(self.uid):
                    add_message(threadId, msg)
            except Exception:
                pass
            if handle_text_undo(self, message, data, userId, threadId, type):
                return
            self._record_chat(userId, threadId, type)
            if not is_grp and self._private_chat_off():
                is_bot_admin = self.checkPermission(str(userId), threadId, PermissionLevel.BOT_ADMIN.value)
                if not (is_bot_admin and self._is_scr_on_cmd(msg)):
                    return
            self._handle_no_auth(message, data, userId, threadId, type)
            if not self._has_permission(userId, threadId):
                return
            self._handle_authed(message, msg, data, userId, threadId, type)
        except Exception as e:
            import traceback
            print(f"[ERROR onMessage] {e}\n{traceback.format_exc()}")
    def _is_bot_off(self, threadId) -> bool:
        try:
            settings = read_settings(self.uid)
            return not bool(settings.get("botOn", {}).get(str(threadId)))
        except Exception:
            return False
    def _is_scr_on_cmd(self, msg: str) -> bool:
        text = (msg or "").strip().lower()
        prefix = getattr(self, "prefix", "") or ""
        if prefix and text.startswith(prefix):
            text = text[len(prefix):]
        parts = text.split()
        return len(parts) >= 2 and parts[0] == "scr" and parts[1] in ("on", "bat", "bật")
    def _private_chat_off(self) -> bool:
        try:
            settings = read_settings(self.uid)
            return bool(settings.get("privateChatOff"))
        except Exception:
            return False
    def _record_chat(self, userId, threadId, type):
        try:
            is_group = (
                type == ThreadType.GROUP
                or getattr(type, "name", "") == "GROUP"
                or str(type) in ("1", "GROUP")
            )
            if not is_group:
                return
            from src.services.data.chatCounter import record_message
            record_message(
                bot_uid  = str(self.uid),
                userId   = str(userId),
                threadId = str(threadId),
            )
        except Exception:
            pass
    _GROUP_FEATURE_KEYS = (
        "dlAuto", "antiBot", "antiBotV2", "antiTag", "antiForward",
        "antiUrl", "antiSpam", "antiCard", "antiBadWord", "antiVoice",
        "antiPhoto", "antiFile", "antiNude", "antiQR", "antiAdd", "antiSetup",
    )
    def _group_has_active_feature(self, settings: dict, tid_s: str, threadId) -> bool:
        if not settings:
            return False
        for k in self._GROUP_FEATURE_KEYS:
            val = settings.get(k)
            if val and (tid_s in val or threadId in val):
                return True
        if (settings.get("testMode") or {}).get(tid_s):
            return True
        if (settings.get("isSlientAll") or {}).get(tid_s):
            return True
        if ((settings.get("silent") or {}).get("group") or {}).get(tid_s):
            return True
        if ((settings.get("var") or {}).get("group") or {}).get(tid_s):
            return True
        if settings.get("dontCare"):
            return True
        return False
    def _dedup(self, data, msgType: str = "") -> bool:
        cliId = getattr(data, "cliMsgId", None)
        if cliId is None:
            return True
        key = (cliId, msgType)
        lock = getattr(self, "_clicc_lock", None)
        if lock is None:
            lock = self._clicc_lock = _threading.Lock()
        with lock:
            if key in self.clicc:
                return False
            self.clicc[key] = True
            max_clicc = 1000 if _LOW_MEM else 3000
            while len(self.clicc) > max_clicc:
                self.clicc.popitem(last=False)
        return True
    def _is_ignored(self, msgType: str) -> bool:
        return msgType in ("chat.delete", "chat.revoke")
    def _normalize_message(self, message, msgType: str, data) -> tuple:
        if isinstance(message, Message):
            msg = message.text or ""
        elif isinstance(message, str):
            msg     = message
            message = Message(text=msg)
        else:
            msg = (
                getattr(message, "title", None)
                or getattr(message, "text",  None)
                or getattr(message, "href",  None)
                or ""
            )
            if not isinstance(msg, str):
                msg = ""
            message = Message(text=msg)
        if msgType == "chat.recommended":
            title   = getattr(getattr(data, "content", None), "title", "") or ""
            message = Message(text=title + " ")
            msg     = message.text
        return message, msg
    def _has_permission(self, userId, threadId) -> bool:
        return True
    def _is_group(self, type) -> bool:
        return (
            type == ThreadType.GROUP
            or getattr(type, "name", "") == "GROUP"
            or str(type) in ("1", "GROUP")
        )
    def _handle_no_auth(self, message, data, userId, threadId, type):
        dname = getattr(data, "dName", None) or ""
        if dname and hasattr(self, "warmUserNameCache"):
            self.warmUserNameCache(userId, dname)
        name = dname or str(userId)
        self.msgUser[name] = message
        max_msg_user = 100 if _LOW_MEM else 300
        while len(self.msgUser) > max_msg_user:
            try:
                self.msgUser.pop(next(iter(self.msgUser)), None)
            except StopIteration:
                break
        DownloadAutoLink(self, message, data, userId, threadId, type)
        handleListenAnti(self, message, data, userId, threadId, type)
        DontcareMessage(self, message, data, userId, threadId, type)
        handle_rep_react(self, message, data, userId, threadId, type)
        if self._is_group(type) and str(self.uid) in extractUids(data):
            handle_ckg_mention(self, data, userId, threadId, type)
        from src.command.multibotManager.multibotCore import MultibotReply as _MBReply
        _MBReply(self, message, data, userId, threadId, type)
    def _handle_authed(self, message, msg, data, userId, threadId, type):
        if is_bot_blocked(self, userId):
            return
        if self.loadcommands(message, data, userId, threadId, type):
            return
        self.listenReply(message, data, userId, threadId, type)
        self._handle_prefix_query(msg, data, threadId, type, userId)
    def _handle_prefix_query(self, msg, data, threadId, type, userId):
        stripped = msg.strip()
        if stripped.lower() != "prefix":
            return
        if self._is_bot_off(threadId)\
                and self.permissionLevel(userId, threadId) < PermissionLevel.HIGH_ADMIN.value:
            return
        if self.permissionLevel(userId, threadId) == PermissionLevel.USER.value:
            remain = self.checkCooldown(userId, "prefix", 10)
            if remain > 0:
                return
        else:
            self._cooldown_cache[(userId, "prefix")] = time.time()
        sticker = read_settings(self.uid).get("prefixSticker")
        if sticker:
            try:
                self.sendSticker(
                    sticker.get("type", 1), sticker["stickerId"], sticker["cateId"],
                    threadId, type,
                )
            except Exception as e:
                logger.errorw(f"[_handle_prefix_query] Lỗi gửi sticker đã lưu: {e}")
        bot_name = self.userName(self.uid)
        self.sendMessageStyle(
            f"Prefix nè bảo bối 👉🏻{self.prefix}",
            threadId, type,
            color="gr", title="SUCCESS", userId=userId,
        )
if __name__ == "__main__":
    main()