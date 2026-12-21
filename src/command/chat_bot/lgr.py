from app.core.index import *
des = {
    'version': "2.0.0",
    'credits': "Tuann",
    'description': "Liệt kê danh sách nhóm bot đang tham gia (kèm trạng thái duyệt)",
    'category': "Quản Trị Bot",
}
DUYETBOX_PATH = "modules/cache/duyetboxdata.json"
EXCLUDED_GROUP_ID = "4009464343109121790"
def load_duyetbox_data():
    if not os.path.exists(DUYETBOX_PATH):
        return []
    try:
        with open(DUYETBOX_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except json.JSONDecodeError:
        return []
def lgrCommand(self, message, data, userId, threadId, type):
    duyet_data = load_duyetbox_data()
    try:
        all_groups = list(self.fetchAllGroups().gridVerMap.keys())
    except Exception as e:
        return self.sendError(f"Không lấy được danh sách nhóm: {e}", threadId, type, data)
    group_list = []
    for group_id in all_groups:
        group_id = str(group_id)
        if group_id == EXCLUDED_GROUP_ID:
            continue
        try:
            group_info = self.fetchGroupInfo(group_id).gridInfoMap.get(group_id, {})
            group_name = group_info.get("name", "None")
        except Exception:
            group_name = "None"
        status = "Đã duyệt" if group_id in duyet_data else "Chưa duyệt"
        group_list.append(f"Tên nhóm: {group_name}\nID nhóm: {group_id}\nTrạng thái: {status}\n")
    if not group_list:
        success_message = "• Bạn không có nhóm nào để hiển thị."
    else:
        success_message = "[ DANH SÁCH NHÓM ]\n\n" + "\n".join(
            f"{i + 1}.\n{group_info}" for i, group_info in enumerate(group_list)
        )
    max_message_length = 3000
    styles = MultiMsgStyle([
        MessageStyle(offset=0, length=10000, style="font", size="10", auto_format=False),
    ])
    if len(success_message) <= max_message_length:
        self.replyMessage(Message(text=success_message, style=styles), data, threadId, type)
    else:
        parts = [success_message[i:i + max_message_length] for i in range(0, len(success_message), max_message_length)]
        for part in parts:
            self.replyMessage(Message(text=part, style=styles), data, threadId, type)
dependencies = {
    "name":        "lgr",
    "permission":  2,
    "cooldown":    5,
    "description": "Liệt kê danh sách nhóm bot đang tham gia",
    "alias":       [],
    "main":        lgrCommand,
}