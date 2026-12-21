from app.core.index import *
def _extract_uids(self, data):
    try:
        uids = extractUids(data)
        if uids:
            return uids
    except Exception:
        pass
    try:
        mentions = (data or {}).get("mentions") or []
        uids = []
        for m in mentions:
            uid = m.get("uid") if isinstance(m, dict) else getattr(m, "uid", None)
            if uid and str(uid) != "-1":
                uids.append(uid)
        return uids
    except Exception:
        return []
def dms_command(self, message, data, userId, threadId, thread_type):
    mentions = _extract_uids(self, data)
    if not mentions:
        return self.sendMWarning(
            "Please mention someone to DM: @tag <message>",
            userId, threadId, thread_type, data=data,
        )
    parts = (getattr(message, "text", "") or "").strip().split()
    if len(parts) < 2:
        return self.sendMWarning(
            "Usage: @tag <message>\nExample: @tag Hello there!",
            userId, threadId, thread_type, data=data,
        )
    text = " ".join(parts[1:]).strip()
    if not text:
        return self.sendMWarning("Please enter a message to send.", userId, threadId, thread_type, data=data)
    target_uid = mentions[0]
    name = str(target_uid)
    try:
        info = self.fetchUserInfo(target_uid)
        profile = {}
        if info is not None:
            if hasattr(info, "changed_profiles"):
                profile = info.changed_profiles.get(str(target_uid), {}) or {}
            elif isinstance(info, dict):
                profile = info.get(str(target_uid), {}) or {}
        if isinstance(profile, dict):
            name = profile.get("displayName") or profile.get("zaloName") or name
    except Exception:
        pass
    try:
        self.sendMessage(Message(text=text), target_uid, ThreadType.USER)
        self.sendMSuccess(f'DM sent to {name}: "{text}"', userId, threadId, thread_type, data=data)
    except Exception as e:
        self.sendMFailed(f"Failed to send DM: {e}", userId, threadId, thread_type, data=data)
dependencies = {
    "name": "dms",
    "permission": 0,
    "cooldown": 3,
    "description": "Send direct message to mentioned user",
    "main": dms_command,
}