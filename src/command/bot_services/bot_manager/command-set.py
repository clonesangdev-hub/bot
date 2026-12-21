from app.module.commandLoader import loader
from app.core.index import *
from api.util.Enum import PermissionLevel
from src.services.init.clearpycache import clearpyc
import math, json
PAGE_SIZE = 10
PERM_LABEL = {
    0: "Toàn Bộ Thành Viên",
    1: "Group Admin",
    2: "Bot Admin",
    3: "High Admin",
    4: "Developer",
}
NAME_COLOR = "15a85f"
def _u16len(s: str) -> int:
    return len(s.encode("utf-16-le")) // 2
class _Rich:
    def __init__(self):
        self.text = ""
        self.styles = []
    def plain(self, s):
        self.text += s
        return self
    def colored(self, s, color=NAME_COLOR, bold=True):
        start = _u16len(self.text)
        self.text += s
        st = f"c_{color}" + (",b" if bold else "")
        self.styles.append({"start": start, "len": _u16len(s), "st": st})
        return self
    def nl(self):
        self.text += "\n"
        return self
    def to_message(self):
        style_json = json.dumps({"styles": self.styles, "ver": 0}) if self.styles else None
        return Message(text=self.text, style=style_json)
def cmdCommand(self, message, data, userId, threadId, type):
    text  = message.text or ""
    parts = text.strip().split()
    p     = self.prefix
    c     = self.rawCommand
    config_path = f"data/config/bot/Data-{self.uid}.json"
    config      = load_json(config_path, {"command": []})
    def ok(msg):
        self.replyMessageStyle(msg, data, threadId, type, color="gr")
    def warn(msg):
        self.replyMessageStyle(msg, data, threadId, type, color="yl")
    def err(msg):
        self.replyMessageStyle(msg, data, threadId, type, color="r", title="ERROR")
    if not config.get("command"):
        return warn("Dữ liệu lệnh trống")
    cmd_map = {c_["name"]: c_ for c_ in config["command"]}
    all_cmds = sorted(config["command"], key=lambda c_: c_["name"])
    def _send_list_page(page):
        total_page = max(1, math.ceil(len(all_cmds) / PAGE_SIZE))
        page = max(1, min(page, total_page))
        chunk = all_cmds[(page - 1) * PAGE_SIZE: page * PAGE_SIZE]
        start_idx = (page - 1) * PAGE_SIZE + 1
        r = _Rich()
        r.plain("📜 Danh sách lệnh:").nl().nl()
        for i, c_ in enumerate(chunk, start=start_idx):
            r.plain(f"{i}. ⭐ Lệnh: ").colored(c_["name"]).nl()
            r.plain(f"   📝 Mô Tả: {c_.get('description') or 'Chưa có mô tả'}").nl()
            r.plain(f"   ⏱ Countdown: {c_.get('cooldown', 0)} Giây").nl().nl()
        r.plain(f"📄 Trang {page}/{total_page}").nl()
        r.plain(f"💡 Dùng {p}{c} [số trang] để xem các trang khác.").nl()
        r.plain(f"ℹ️ Dùng {p}{c} map để xem toàn bộ lệnh dành cho thành viên.")
        self.replyMessageStyle(r.to_message(), data, threadId, type)
        return
    if len(parts) < 2:
        return _send_list_page(1)
    action = parts[1].lower()
    if action.isdigit():
        return _send_list_page(int(action))
    if action == "find":
        if len(parts) < 3:
            return warn(f"Cú pháp: {p}{c} find <từ khoá>")
        keyword = " ".join(parts[2:]).lower()
        matches = [
            c_ for c_ in all_cmds
            if keyword in c_["name"].lower()
            or keyword in (c_.get("description") or "").lower()
            or keyword in [a.lower() for a in (c_.get("alias") or [])]
        ][:8]
        if not matches:
            return warn(f"Không tìm thấy lệnh nào khớp với \"{keyword}\".")
        r = _Rich()
        r.plain(f"🔍 Kết quả tìm kiếm cho \"{keyword}\":").nl().nl()
        for i, c_ in enumerate(matches, start=1):
            usage = c_.get("usage") or f"{p}{c_['name']}"
            alias = c_.get("alias") or []
            lvl   = c_.get("permission", 0)
            r.plain(f"{i}. ⭐ Lệnh: ").colored(c_["name"]).nl()
            r.plain(f"   📝 Mô Tả: {c_.get('description') or 'Chưa có mô tả'}").nl()
            r.plain(f"   💡 Cú pháp: {usage}").nl()
            r.plain(f"   🏷 Tên gọi khác: {', '.join(alias) if alias else 'Không có'}").nl()
            r.plain(f"   🔒 Quyền hạn: {PERM_LABEL.get(lvl, str(lvl))}").nl()
            r.plain(f"   ⏱ Countdown: {c_.get('cooldown', 0)} Giây").nl().nl()
        self.replyMessageStyle(r.to_message(), data, threadId, type)
        return
    if action == "map":
        member_cmds = [c_ for c_ in all_cmds if c_.get("permission", 0) == 0 and c_.get("status", True)]
        if not member_cmds:
            return warn("Chưa có lệnh nào dành cho thành viên.")
        r = _Rich()
        r.plain(f"🗺️ Toàn bộ lệnh dành cho thành viên ({len(member_cmds)}):").nl().nl()
        for c_ in member_cmds:
            r.plain("⭐ ").colored(f"{p}{c_['name']}").plain(f" — {c_.get('description') or 'Chưa có mô tả'}").nl()
        self.replyMessageStyle(r.to_message(), data, threadId, type)
        return
    if action == "help":
        help_text = (
            f"Đây em yêu\n"
            f"\n"
            f"Cooldown\n"
            f"  📍 {p}{c} cooldown <giây> <lệnh>\n"
            f"     Đặt thời gian chờ cho lệnh\n"
            f"\n"
            f"Quyền Hạn\n"
            f"  📍 {p}{c} permission <cấp> <lệnh>\n"
            f"     Đặt quyền sử dụng lệnh (0 - 4)\n"
            f"\n"
            f"Trạng Thái\n"
            f"  📍 {p}{c} on <lệnh>\n"
            f"     Bật lệnh\n"
            f"  📍 {p}{c} off <lệnh>\n"
            f"     Tắt lệnh\n"
            f"\n"
            f"Tắt/Bật Bot Theo Nhóm (High Admin trở lên)\n"
            f"  📍 {p}{c} off all\n"
            f"     Tắt bot, bot không nhận lệnh ở nhóm này nữa\n"
            f"  📍 {p}{c} on all\n"
            f"     Bật lại bot ở nhóm này\n"
            f"\n"
            f"Hệ Thống\n"
            f"  📍 {p}{c} load\n"
            f"     Tải lại toàn bộ lệnh\n"
            f"  📍 {p}{c} del <lệnh> [confirm]\n"
            f"     Xoá vĩnh viễn file .py của lệnh + dọn pycache (chỉ Developer)\n"
            f"\n"
            f"Tra Cứu\n"
            f"  📍 {p}{c} [số trang]\n"
            f"     Xem danh sách lệnh (phân trang)\n"
            f"  📍 {p}{c} find <từ khoá>\n"
            f"     Tìm lệnh theo tên/mô tả/tên gọi khác\n"
            f"  📍 {p}{c} map\n"
            f"     Xem toàn bộ lệnh dành cho thành viên"
        )
        return warn(help_text)
    if action == "cooldown":
        if len(parts) < 4:
            return warn(f"Cú pháp: {p}{c} cooldown <giây> <lệnh>")
        try:
            seconds = int(parts[2])
        except ValueError:
            return err("Cooldown phải là số nguyên")
        cmd = parts[3].lower()
        if cmd not in cmd_map:
            return err(f"Không tìm thấy lệnh: {cmd}")
        cmd_map[cmd]["cooldown"] = max(0, seconds)
        save_json(config_path, config)
        return ok(f"Đã đặt cooldown {seconds}s cho lệnh '{cmd}'")
    if action == "del":
        if len(parts) < 3:
            return warn(f"Cú pháp: {p}{c} del <lệnh> [confirm]")
        cmd = parts[2].lower()
        if cmd not in cmd_map:
            return err(f"Không tìm thấy lệnh: {cmd}")
        caller_level = self.permissionLevel(userId, threadId)
        if caller_level < PermissionLevel.DEVELOPER.value:
            return err("Chỉ Developer mới được xoá lệnh.")
        target_mod = None
        for mod_name, mod in list(sys.modules.items()):
            deps = getattr(mod, "dependencies", None)
            if isinstance(deps, dict) and deps.get("name") == cmd:
                target_mod = mod
                break
        if target_mod is None or not getattr(target_mod, "__file__", None):
            return err(f"Không tìm được file .py thực sự chứa lệnh '{cmd}' (có thể lệnh nằm trong module dùng chung).")
        file_path = os.path.abspath(target_mod.__file__)
        module_name = target_mod.__name__
        confirm = len(parts) >= 4 and parts[3].lower() == "confirm"
        if not confirm:
            r = _Rich()
            r.plain("⚠️ Sắp xoá lệnh: ").colored(cmd).nl()
            r.plain(f"📄 File: {file_path}").nl().nl()
            r.plain(f"Gõ {p}{c} del {cmd} confirm để xác nhận xoá vĩnh viễn.")
            self.replyMessageStyle(r.to_message(), data, threadId, type)
            return
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
            command_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            clearpyc(command_root)
            sys.modules.pop(module_name, None)
            self.commands.pop(cmd, None)
            self.commands.clear()
            new_cmds = loader(self, "src/command")
            self.commands.update(new_cmds)
            return ok(f"Đã xoá vĩnh viễn lệnh '{cmd}' (file: {file_path}) và dọn sạch pycache.")
        except Exception as e:
            return err(f"Lỗi khi xoá lệnh '{cmd}': {e}")
    if action == "load":
        try:
            self.commands.clear()
            new_cmds = loader(self, "src/command")
            self.commands.update(new_cmds)
            clearpyc(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
            return ok(f"Đã tải lại {len(new_cmds)} lệnh thành công")
        except Exception as e:
            return err(f"Lỗi khi tải lại: {e}")
    if action == "permission":
        if len(parts) < 4:
            return warn(f"Cú pháp: {p}{c} permission <cấp> <lệnh>")
        try:
            level = int(parts[2])
        except ValueError:
            return err("Cấp quyền phải là số nguyên (0 - 4)")
        cmd = parts[3].lower()
        if cmd not in cmd_map:
            return err(f"Không tìm thấy lệnh: {cmd}")
        caller_level = self.permissionLevel(userId, threadId)
        origin_perm = self.commands.get(cmd, {}).get("permission", 0)
        if origin_perm > caller_level:
            return err(
                f"Lệnh '{cmd}' có quyền gốc là {origin_perm}, "
                f"bạn không đủ quyền để chỉnh sửa."
            )
        if level > caller_level:
            return err(
                f"Bạn chỉ được đặt quyền tối đa bằng cấp của mình ({caller_level})."
            )
        cmd_map[cmd]["permission"] = max(0, level)
        save_json(config_path, config)
        return ok(f"Đã đặt quyền {level} cho lệnh '{cmd}'")
    if action in ("on", "off") and len(parts) == 3 and parts[2].lower() == "all":
        caller_level = self.permissionLevel(userId, threadId)
        if caller_level < PermissionLevel.HIGH_ADMIN.value:
            return err("Chỉ High Admin trở lên mới được tắt/bật bot ở nhóm này.")
        off_threads = config.setdefault("offThreads", [])
        if action == "off":
            if threadId in off_threads:
                return warn("Bot đã tắt nhận lệnh ở nhóm này rồi.")
            off_threads.append(threadId)
            save_json(config_path, config)
            return ok(f"🔇 Đã tắt bot, bot sẽ không nhận lệnh ở nhóm này nữa.\nDùng {p}{c} on all để bật lại.")
        if threadId not in off_threads:
            return warn("Bot đang hoạt động bình thường ở nhóm này.")
        off_threads.remove(threadId)
        save_json(config_path, config)
        return ok("🔊 Đã bật lại bot, bot sẽ tiếp tục nhận lệnh ở nhóm này.")
    if action in ("on", "off"):
        if len(parts) < 3:
            return warn(f"Cú pháp: {p}{c} {action} <lệnh>")
        cmd = parts[2].lower()
        if cmd not in cmd_map:
            return err(f"Không tìm thấy lệnh: {cmd}")
        cmd_map[cmd]["status"] = action == "on"
        save_json(config_path, config)
        state = "bật" if action == "on" else "tắt"
        return ok(f"Lệnh '{cmd}' đã được {state}")
    err(f"Hành động không hợp lệ. Dùng {p}{c} help để xem hướng dẫn quản lý.")
dependencies = {
    "name":        "cmd",
    "permission":  3,
    "cooldown":    5,
    "description": "Quản lý & tra cứu danh sách lệnh",
    "alias":       ["cmd"],
    "main":        cmdCommand,
}