from app.core.index import *
def WhoamiCommand(self, message_obj, data, user_id, thread_id, thread_type):
    try:
        uid = str(user_id)
        try:
            info = self.fetchUserInfo(uid)
            profile = {}
            if info is not None:
                if hasattr(info, "changed_profiles"):
                    profile = info.changed_profiles.get(uid, {}) or {}
                elif isinstance(info, dict):
                    profile = info.get(uid, {}) or {}
            user_name = profile.get("zaloName") or profile.get("displayName") or "Unknown"
        except Exception:
            user_name = "Unknown"
        level = self.permissionLevel(uid, thread_id)
        role = PermissionLevel.label(level)
        msg = f"{user_name} làaaa: {role}"
        self.replyMessageStyle(
            msg, data, thread_id, thread_type,
            color="gr", title="SUCCESS", userId=user_id,
        )
    except Exception as e:
        logger.errorw(f"[whoami] lỗi: {e}")
        self.replyMessageStyle(
            f"Lỗi: {e}", data, thread_id, thread_type,
            color="r", title="ERROR", userId=user_id,
        )
dependencies = {
    "name": "whoami",
    "permission": 0,
    "cooldown": 5,
    "description": "Kiểm tra vai trò/quyền của bạn trong bot",
    "alias": ["myid", "id"],
    "main": WhoamiCommand,
}