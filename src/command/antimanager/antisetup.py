from app.core.index import *
from src.services.init.admin import admin_of_bot
from .antist import get_kick_threshold, add_violation, clear_violation
_HELP = """📍{p}{c} on | off   — Bật/tắt chặn đổi tên/setup nhóm trái phép"""
def is_antisetup_active(uid: str, threadId: str) -> bool:
    settings = read_settings(uid)
    return str(threadId) in settings.get("antiSetup", [])
def _revert(self, threadId, event_type, old_value):
    if old_value is None:
        return
    try:
        if event_type == "name":
            self.changeGroupName(threadId, old_value)
        elif event_type == "avatar":
            self.changeGroupAvatar(threadId, old_value)
        elif event_type == "description":
            self.changeGroupDescription(threadId, old_value)
    except Exception:
        pass
def handle_antisetup_event(self, threadId, changerId, event_type, old_value=None, new_value=None):
    if not is_antisetup_active(self.uid, threadId):
        return
    try:
        grInfo    = self.fetchGroupInfo(threadId).gridInfoMap.get(str(threadId), {})
        adminIds  = grInfo.get("adminIds", [])
        creatorId = grInfo.get("creatorId")
    except Exception:
        return
    if changerId == creatorId or changerId in adminIds:
        return
    if admin_of_bot(self, threadId, changerId):
        return
    _revert(self, threadId, event_type, old_value)
    threshold = get_kick_threshold(self.uid)
    count     = add_violation(self.uid, threadId, changerId)
    if count < threshold:
        return
    try:
        self.replyMessageStyle(
            f"Tự ý đổi {event_type} nhóm trái phép quá {threshold} lần, đã bị kick khỏi nhóm!",
            None, threadId, ThreadType.GROUP,
            color="r", title="WARRING", userId=changerId,
        )
    except Exception:
        pass
    try:
        self.kickUsers(changerId, threadId)
    except Exception:
        pass
    clear_violation(self.uid, threadId, changerId)
def antiSetupCommand(self, message, data, userId, threadId, type):
    p         = self.prefix
    c         = self.rawCommand
    parts     = message.text.strip().split()
    settings  = read_settings(self.uid)
    antisetup = settings.setdefault("antiSetup", [])
    tid       = str(threadId)
    enabled   = tid in antisetup
    if len(parts) < 2:
        enabled = not enabled
    else:
        action = parts[1].lower()
        if action == "on":
            enabled = True
        elif action == "off":
            enabled = False
        else:
            return self.replyMessageStyle(
                _HELP.format(p=p, c=c),
                None, threadId, type,
                color="yl", title="WARRING",
            )
    if enabled and tid not in antisetup:
        antisetup.append(tid)
    if not enabled and tid in antisetup:
        antisetup.remove(tid)
    write_settings(self.uid, settings)
    self.replyMessageStyle(
        f"AntiSetup đã được {'bật' if enabled else 'tắt'}.",
        None, threadId, type,
        color="gr", title="SUCCESS",
    )
dependencies = {
    "name":        "antisetup",
    "permission":  2,
    "description": "Chặn đổi tên/avatar/mô tả nhóm trái phép (cần wiring event, xem ghi chú đầu file)",
    "cooldown":    1,
    "main":        antiSetupCommand,
}