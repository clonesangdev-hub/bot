from app.core.index import *
from .antibot import antiBot
from .antibotv2 import antiBotV2Message
from .antitag import antiTagMessage
from .antiforward import antiForward
from .antiurl import antiUrlMessage
from .antispam import antiSpamMessage
from .anticard import antiCard
from .antibadword import antiBadWord
from .antivoice import antiVoice
from .antiphoto import antiPhotoMessage
from .antifile import antiFileMessage
from .antinude import antiNudeMessage
from .antiqr import antiQRMessage
from .antiadd import handle_antiadd_event
from .antisetup import handle_antisetup_event
from .accessControlList import is_whitelisted
from .antist import get_daily_violation_count, enforce_daily_violation
from src.services.utils.mute_core import silentListener
from src.services.utils.var_core import varListener
def _safe_call(fn, name, self, message, data, userId, threadId, type):
    try:
        fn(self, message, data, userId, threadId, type)
    except Exception as e:
        import traceback
        logger.errorw(f"[handleListenAnti] {name} lỗi: {e}\n{traceback.format_exc()}")
        print(f"[ANTI LISTENER ERROR] {name}: {e}")
_ANTI_DISPATCH = (
    ("antiBot", antiBot, "antiBot"),
    ("antiBotV2", antiBotV2Message, "antiBotV2Message"),
    ("antiTag", antiTagMessage, "antiTagMessage"),
    ("antiForward", antiForward, "antiForward"),
    ("antiUrl", antiUrlMessage, "antiUrlMessage"),
    ("antiSpam", antiSpamMessage, "antiSpamMessage"),
    ("antiCard", antiCard, "antiCard"),
    ("antiBadWord", antiBadWord, "antiBadWord"),
    ("antiVoice", antiVoice, "antiVoice"),
    ("antiPhoto", antiPhotoMessage, "antiPhotoMessage"),
    ("antiFile", antiFileMessage, "antiFileMessage"),
    ("antiNude", antiNudeMessage, "antiNudeMessage"),
    ("antiQR", antiQRMessage, "antiQRMessage"),
)
def handleListenAnti(self, message, data, userId, threadId, type):
    settings = read_settings(self.uid) or {}
    tid_s = str(threadId)
    if not (settings.get("botOn") or {}).get(tid_s):
        return
    if (settings.get("botOff") or {}).get(tid_s):
        return
    if is_whitelisted(self.uid, userId):
        if (settings.get("isSlientAll") or {}).get(tid_s) or ((settings.get("silent") or {}).get("group") or {}).get(tid_s):
            _safe_call(silentListener, "silentListener", self, message, data, userId, threadId, type)
        if ((settings.get("var") or {}).get("group") or {}).get(tid_s):
            _safe_call(varListener, "varListener", self, message, data, userId, threadId, type)
        return
    enabled = [
        (fn, name)
        for key, fn, name in _ANTI_DISPATCH
        if (settings.get(key) and any(str(x) == tid_s for x in (settings.get(key) if isinstance(settings.get(key), (list, tuple, set, dict)) else ())))
    ]
    if enabled:
        before_v = 0
        try:
            before_v = get_daily_violation_count(self.uid, threadId, userId)
        except Exception:
            before_v = 0
        for fn, name in enabled:
            _safe_call(fn, name, self, message, data, userId, threadId, type)
        try:
            after_v = get_daily_violation_count(self.uid, threadId, userId)
            if after_v > before_v:
                enforce_daily_violation(self, threadId, userId, type, before_v, after_v)
        except Exception as e:
            logger.errorw(f"[handleListenAnti] enforce_daily_violation lỗi: {e}")
    if (settings.get("isSlientAll") or {}).get(tid_s) or ((settings.get("silent") or {}).get("group") or {}).get(tid_s):
        _safe_call(silentListener, "silentListener", self, message, data, userId, threadId, type)
    if ((settings.get("var") or {}).get("group") or {}).get(tid_s):
        _safe_call(varListener, "varListener", self, message, data, userId, threadId, type)