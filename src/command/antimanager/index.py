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
def handleListenAnti(self, message, data, userId, threadId, type):
    settings = read_settings(self.uid)
    if settings.get("botOff", {}).get(str(threadId)):
        return
    if is_whitelisted(self.uid, userId):
        _safe_call(silentListener, "silentListener", self, message, data, userId, threadId, type)
        _safe_call(varListener, "varListener", self, message, data, userId, threadId, type)
        return
    before_v = 0
    try:
        before_v = get_daily_violation_count(self.uid, threadId, userId)
    except Exception:
        before_v = 0
    _safe_call(antiBot, "antiBot", self, message, data, userId, threadId, type)
    _safe_call(antiBotV2Message, "antiBotV2Message", self, message, data, userId, threadId, type)
    _safe_call(antiTagMessage, "antiTagMessage", self, message, data, userId, threadId, type)
    _safe_call(antiForward, "antiForward", self, message, data, userId, threadId, type)
    _safe_call(antiUrlMessage, "antiUrlMessage", self, message, data, userId, threadId, type)
    _safe_call(antiSpamMessage, "antiSpamMessage", self, message, data, userId, threadId, type)
    _safe_call(antiCard, "antiCard", self, message, data, userId, threadId, type)
    _safe_call(antiBadWord, "antiBadWord", self, message, data, userId, threadId, type)
    _safe_call(antiVoice, "antiVoice", self, message, data, userId, threadId, type)
    _safe_call(antiPhotoMessage, "antiPhotoMessage", self, message, data, userId, threadId, type)
    _safe_call(antiFileMessage, "antiFileMessage", self, message, data, userId, threadId, type)
    _safe_call(antiNudeMessage, "antiNudeMessage", self, message, data, userId, threadId, type)
    _safe_call(antiQRMessage, "antiQRMessage", self, message, data, userId, threadId, type)
    try:
        after_v = get_daily_violation_count(self.uid, threadId, userId)
        if after_v > before_v:
            enforce_daily_violation(self, threadId, userId, type, before_v, after_v)
    except Exception as e:
        logger.errorw(f"[handleListenAnti] enforce_daily_violation lỗi: {e}")
    _safe_call(silentListener, "silentListener", self, message, data, userId, threadId, type)
    _safe_call(varListener, "varListener", self, message, data, userId, threadId, type)