from app.core.index import *
from src.services.utils.jsonio import read_settings
def _is_high_admin_or_dev(self, uid):
    try:
        settings = read_settings(self.uid)
    except Exception:
        return False
    uid = str(uid)
    if uid in [str(x) for x in settings.get("developerAdmin", [])]:
        return True
    if uid in [str(x) for x in settings.get("highAdmin", [])]:
        return True
    return False
def UpgrCommand(self, message, data, userId, threadId, type):
    if type != ThreadType.GROUP:
        self.replyMessageStyle(
            "⚠️ Lệnh này chỉ dùng được trong NHÓM (không dùng trong chat riêng).",
            data, threadId, type, color="yl", title="WARNING", userId=userId,
        )
        return
    if not _is_high_admin_or_dev(self, userId):
        self.replyMessageStyle(
            "⚠️ Bạn không có quyền dùng lệnh này (chỉ High Admin/Developer).",
            data, threadId, type, color="r", title="WARNING", userId=userId,
        )
        return
    try:
        result = self.upgradeComunity(threadId)
    except ZaloAPIException as e:
        self.replyMessageStyle(
            f"❌ Nâng cấp cộng đồng thất bại: {e}",
            data, threadId, type, color="r", title="ERROR", userId=userId,
        )
        return
    except Exception as e:
        self.replyMessageStyle(
            f"❌ Lỗi không xác định khi nâng cấp: {e}",
            data, threadId, type, color="r", title="ERROR", userId=userId,
        )
        return
    group_name = None
    if result is not None:
        group_name = getattr(result, "name", None) or getattr(result, "groupName", None)
    body = "✅ Đã nâng cấp nhóm lên Cộng đồng thành công!"
    if group_name:
        body += f"\n📌 Tên: {group_name}"
    self.replyMessageStyle(
        body, data, threadId, type, color="gr", title="SUCCESS", userId=userId,
    )
dependencies = {
    "name": "upgr",
    "permission": 0,
    "cooldown": 5,
    "description": "Nâng cấp nhóm hiện tại lên Cộng đồng Zalo (chỉ High Admin/Developer bot)",
    "usage": "upgr",
    "alias": ["upgrade", "nangcap"],
    "credits": "taipham",
    "category": "Group",
    "main": UpgrCommand,
}