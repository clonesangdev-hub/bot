from app.core.index import *
des = {
    'version': "1.0.0",
    'credits': "PhamTai",
    'description': "Bật/tắt log tin nhắn ra console (log on / log off).",
    'category': "Hệ thống",
}
def logCommand(self, message, data, userId, threadId, type):
    if not self.checkPermission(str(userId), threadId, PermissionLevel.HIGH_ADMIN.value):
        self.replyMessageStyle(
            "Ai cho dùng vậy :) :)",
            data, threadId, type, color="or", title="WARNING", userId=userId,
        )
        return
    text = (getattr(message, "text", "") or "").strip()
    parts = text.split()
    sub = parts[1].lower() if len(parts) > 1 else ""
    if sub not in ("on", "off"):
        current = "BẬT" if read_settings(self.uid).get("logIncoming", True) else "TẮT"
        self.replyMessageStyle(
            f"Cú pháp: {self.prefix}log on / {self.prefix}log off\nTrạng thái hiện tại: {current}",
            data, threadId, type, color="yl", title="WARNING", userId=userId,
        )
        return
    settings = read_settings(self.uid)
    settings["logIncoming"] = (sub == "on")
    write_settings(self.uid, settings)
    self.replyMessageStyle(
        "Done\n/-ok /-ok",
        data, threadId, type, color="gr", title="SUCCESS", userId=userId,
    )
dependencies = {
    "name":        "log",
    "permission":  PermissionLevel.USER.value,
    "cooldown":    2,
    "description": "Bật/tắt log tin nhắn ra console. Cú pháp: log on / log off (chỉ High Admin/Developer)",
    "alias":       ["log"],
    "main":        logCommand,
}