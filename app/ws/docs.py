from __future__ import annotations

from typing import Any, Dict, Iterable, List

DOC_VERSION = "2.3"

_OPS_CATALOG: List[Dict[str, Any]] = [
    # --- CORE ---
    {
        "op": "ping",
        "group": "core",
        "title": "Kiểm tra kết nối",
        "description": "Gửi ping qua WebSocket để đo độ trễ.",
        "params": {},
        "example": {"op": "ping", "id": 1, "d": {}},
    },
    {
        "op": "auth",
        "group": "core",
        "title": "Xác thực bằng token",
        "description": "Gửi token (nhận từ /api/auth/login hoặc /api/ws/connect) ở frame đầu tiên sau khi mở WS.",
        "params": {"token": "string (required)"},
        "example": {"op": "auth", "id": 1, "d": {"token": "<SESSION_TOKEN>"}},
    },
    {
        "op": "auth.login",
        "group": "core",
        "title": "Đăng nhập trực tiếp qua WS",
        "description": "Xác thực trực tiếp bằng email/password quản trị qua WebSocket (không qua query URL).",
        "params": {"email": "string", "password": "string"},
        "example": {"op": "auth.login", "id": 1, "d": {"email": "admin@example.com", "password": "***"}},
    },
    {
        "op": "status",
        "group": "core",
        "title": "Trạng thái hệ thống",
        "description": "Lấy uptime, RAM, số WS clients, bots live/total, JSON store, keepalive, Turso (alias: system.status).",
        "params": {},
        "example": {"op": "status", "id": 2, "d": {}},
    },
    {
        "op": "system.status",
        "group": "core",
        "title": "Trạng thái hệ thống (alias của status)",
        "description": "Alias đầy đủ của op status — trả uptime, RAM, WS clients, bots live/total, store, keepalive và Turso.",
        "params": {},
        "example": {"op": "system.status", "id": 201, "d": {}},
    },
    {
        "op": "sub",
        "group": "core",
        "title": "Đăng ký nhận event realtime",
        "description": "Kênh hỗ trợ: qr, status, msg, out, event, log.",
        "params": {"channels": "string[]"},
        "example": {"op": "sub", "id": 3, "d": {"channels": ["msg", "out", "event", "status"]}},
    },
    {
        "op": "unsub",
        "group": "core",
        "title": "Huỷ đăng ký event",
        "description": "Ngừng nhận push từ các kênh chỉ định.",
        "params": {"channels": "string[]"},
        "example": {"op": "unsub", "id": 4, "d": {"channels": ["msg", "out"]}},
    },
    {
        "op": "qr.start",
        "group": "core",
        "title": "Tạo mã QR đăng nhập / thêm Acc Zalo",
        "description": "Khởi tạo phiên đăng nhập QR mới (không cần cookie sẵn). Server đẩy liên tục event {'ev':'qr','d':{...}} qua các trạng thái: generating → waiting_scan (kèm img: 'data:image/png;base64,...', code, attempt, max_attempts) → waiting_confirm → confirmed (kèm account: {uid, username, prefix} và tự lưu + sync Turso login_json). Có thể trả cancelled hoặc error.",
        "params": {"force": "bool? (true = tạo QR mới dù đang chờ)", "max_attempts": "int? (mặc định QR_MAX_ATTEMPTS=2, tối đa 20)"},
        "example": {"op": "qr.start", "id": 5, "d": {"force": True}},
    },
    {
        "op": "qr.status",
        "group": "core",
        "title": "Xem trạng thái QR hiện tại",
        "description": "Trả snapshot trạng thái QR: status (idle|generating|waiting_scan|waiting_confirm|confirmed|cancelled|error), msg, attempt, max_attempts, updated_at, account (khi confirmed) và img (data URI PNG base64 nếu include_img=true).",
        "params": {"include_img": "bool (default true)"},
        "example": {"op": "qr.status", "id": 6, "d": {"include_img": True}},
    },
    {
        "op": "qr.cancel",
        "group": "core",
        "title": "Huỷ phiên QR đang chờ",
        "description": "Dừng vòng chờ quét QR hiện tại, xoá file QR tạm và đẩy event ev='qr' với status='cancelled'.",
        "params": {},
        "example": {"op": "qr.cancel", "id": 7, "d": {}},
    },
    {
        "op": "api.config.get",
        "group": "core",
        "title": "Xem cấu hình bật/tắt nhóm API",
        "description": "Trả trạng thái công tắc tổng, nhóm API bị tắt và op bị tắt.",
        "params": {},
        "example": {"op": "api.config.get", "id": 8, "d": {}},
    },
    {
        "op": "api.config.update",
        "group": "core",
        "title": "Bật/Tắt API theo tổng, nhóm hoặc từng op",
        "description": "Quản lý quyền gọi WS API linh hoạt (core ops luôn mở).",
        "params": {"enabled": "bool?", "group": "string?", "on": "bool?", "op": "string?"},
        "example": {"op": "api.config.update", "id": 9, "d": {"group": "adv", "on": True}},
    },
    {
        "op": "api.docs",
        "group": "core",
        "title": "Tài liệu API & hướng dẫn kết nối",
        "description": "Trả toàn bộ danh sách op, endpoint HTTP, code mẫu JS/Node/Python/cURL.",
        "params": {},
        "example": {"op": "api.docs", "id": 10, "d": {}},
    },

    # --- BOT ---
    {
        "op": "bot.list",
        "group": "bot",
        "title": "Danh sách tài khoản bot Zalo",
        "description": "Trả {bots: [{username, author_id, imei, prefix, is_main_bot, status, het_han, has_cookie, _live}], count}. Dùng author_id làm tham số cách ly cho mọi op quản lý theo đúng từng acc.",
        "params": {},
        "example": {"op": "bot.list", "id": 11, "d": {}},
    },
    {
        "op": "bot.dashboard",
        "group": "bot",
        "title": "Dashboard JSON tổng hợp theo Acc",
        "description": "Trả {bot, groups, adv, globalSettings, stats, logs} riêng cho author_id chỉ định (đặt lite=true để bỏ mảng members giúp payload siêu nhẹ).",
        "params": {"author_id": "string?", "lite": "bool?"},
        "example": {"op": "bot.dashboard", "id": 12, "d": {"lite": True}},
    },
    {
        "op": "bot.start",
        "group": "bot",
        "title": "Khởi động bot",
        "description": "Bật listener Zalo cho một hoặc toàn bộ tài khoản.",
        "params": {"author_id": "string? (omit = all)"},
        "example": {"op": "bot.start", "id": 13, "d": {"author_id": ""}},
    },
    {
        "op": "bot.stop",
        "group": "bot",
        "title": "Dừng bot",
        "description": "Tắt listener Zalo cho một hoặc toàn bộ tài khoản.",
        "params": {"author_id": "string? (omit = all)"},
        "example": {"op": "bot.stop", "id": 14, "d": {"author_id": ""}},
    },
    {
        "op": "bot.restart",
        "group": "bot",
        "title": "Khởi động lại bot",
        "description": "Dừng và kết nối lại phiên Zalo WS cho bot chỉ định.",
        "params": {"author_id": "string?"},
        "example": {"op": "bot.restart", "id": 15, "d": {}},
    },
    {
        "op": "bot.update",
        "group": "bot",
        "title": "Cập nhật prefix / tên / main",
        "description": "Đổi prefix realtime (không cần restart), username, is_main_bot, status.",
        "params": {"author_id": "string", "prefix": "string?", "username": "string?", "is_main_bot": "bool?"},
        "example": {"op": "bot.update", "id": 16, "d": {"author_id": "<UID>", "prefix": ","}},
    },
    {
        "op": "bot.delete",
        "group": "bot",
        "title": "Xoá tài khoản bot",
        "description": "Dừng và xoá 1 tài khoản khỏi login.json.",
        "params": {"author_id": "string"},
        "example": {"op": "bot.delete", "id": 17, "d": {"author_id": "<UID>"}},
    },
    {
        "op": "bot.logout",
        "group": "bot",
        "title": "Đăng xuất Zalo (xoá cookie)",
        "description": "Đăng xuất 1 hoặc tất cả tài khoản Zalo; tuỳ chọn start_qr=true.",
        "params": {"author_id": "string?", "start_qr": "bool?"},
        "example": {"op": "bot.logout", "id": 18, "d": {"start_qr": False}},
    },
    {
        "op": "bot.manual_login",
        "group": "bot",
        "title": "Thêm / Đăng nhập Acc Zalo bằng IMEI + Cookie",
        "description": "Lưu tài khoản thủ công (không qua QR), đồng bộ Turso login_json và khởi chạy nếu start=true. Bắt buộc cookie chứa zpw_sek. Trả {saved, started, msg, bots}.",
        "params": {"imei": "string (required)", "cookie": "object|string chứa zpw_sek (required)", "author_id": "string?", "username": "string?", "prefix": "string?", "is_main_bot": "bool?", "start": "bool? (default true)"},
        "example": {"op": "bot.manual_login", "id": 19, "d": {"imei": "<IMEI>", "cookie": {"zpw_sek": "..."}, "prefix": ",", "start": True}},
    },
    {
        "op": "bot.commands",
        "group": "bot",
        "title": "Danh sách toàn bộ lệnh bot",
        "description": "Trả name, status, permission, alias, maintenance của 220+ lệnh.",
        "params": {"author_id": "string?"},
        "example": {"op": "bot.commands", "id": 20, "d": {}},
    },
    {
        "op": "bot.command.toggle",
        "group": "bot",
        "title": "Bật/Tắt 1 lệnh bot",
        "description": "Cập nhật status bật/tắt của một lệnh cụ thể.",
        "params": {"author_id": "string", "name": "string", "status": "bool"},
        "example": {"op": "bot.command.toggle", "id": 21, "d": {"author_id": "<UID>", "name": "ping", "status": True}},
    },
    {
        "op": "bot.commands.bulk",
        "group": "bot",
        "title": "Bật/Tắt hàng loạt lệnh",
        "description": "Bật hoặc tắt nhiều lệnh (names) hoặc tất cả (all=true).",
        "params": {"author_id": "string?", "names": "string[]?", "all": "bool?", "status": "bool"},
        "example": {"op": "bot.commands.bulk", "id": 22, "d": {"names": ["ping", "help"], "status": True}},
    },
    {
        "op": "bot.command.maintenance",
        "group": "bot",
        "title": "Bật/Tắt chế độ bảo trì lệnh",
        "description": "Đưa 1 hoặc nhiều lệnh vào danh sách bảo trì (chỉ High Admin+ dùng được).",
        "params": {"author_id": "string?", "name": "string?", "names": "string[]?", "enabled": "bool"},
        "example": {"op": "bot.command.maintenance", "id": 23, "d": {"name": "menu", "enabled": False}},
    },
    {
        "op": "bot.command.permission",
        "group": "bot",
        "title": "Đổi quyền hạn lệnh",
        "description": "Đặt cấp quyền (0: USER, 1: GROUP_ADMIN, 2: BOT_ADMIN, 3: HIGH_ADMIN, 4: DEV, 5: OWNER, 6: ROOT).",
        "params": {"author_id": "string?", "name": "string", "permission": "int 0..6"},
        "example": {"op": "bot.command.permission", "id": 24, "d": {"name": "ping", "permission": 0}},
    },

    # --- FEATURES ---
    {
        "op": "features.get",
        "group": "features",
        "title": "Lấy toàn bộ trạng thái tính năng",
        "description": "Tổng hợp globalSettings, repReact, dlAuto, maintenance, antiThresholds, style, turso, keepalive.",
        "params": {"author_id": "string?"},
        "example": {"op": "features.get", "id": 25, "d": {}},
    },
    {
        "op": "features.toggle",
        "group": "features",
        "title": "Công tắc đa năng bật/tắt mọi tính năng",
        "description": "Hỗ trợ privateChatOff, ghostStatus, undoMode, autoAcceptFriend, cmdAutoReact, repReact, antiAdd, cmdReactIcon, prefix, botOn, dlAuto, testMode, isSlientAll, 13 anti list shields, antiBadWord, 9 event keys.",
        "params": {"feature": "string", "enabled": "bool?", "value": "string?", "groupId": "string?", "scopeAll": "bool?"},
        "example": {"op": "features.toggle", "id": 26, "d": {"feature": "ghostStatus", "enabled": False}},
    },
    {
        "op": "bot.style.get",
        "group": "features",
        "title": "Xem cấu hình style chữ bot",
        "description": "Trả titleFontSize, bodyFontSize, bold_all, gc_all, gcv_all, italic_all, mix_all.",
        "params": {"author_id": "string?"},
        "example": {"op": "bot.style.get", "id": 27, "d": {}},
    },
    {
        "op": "bot.style.update",
        "group": "features",
        "title": "Cập nhật style chữ bot",
        "description": "Đổi titleFontSize (8..24), bodyFontSize (8..24) và các cờ định dạng: bold_all (in đậm), gc_all (gạch chân), gcv_all (gạch chân + gạch ngang), italic_all (in nghiêng), mix_all (mix màu cầu vồng cả tiêu đề & nội dung).",
        "params": {"titleFontSize": "int 8..24?", "bodyFontSize": "int 8..24?", "bold_all": "bool?", "gc_all": "bool?", "gcv_all": "bool?", "italic_all": "bool?", "mix_all": "bool?"},
        "example": {"op": "bot.style.update", "id": 28, "d": {"titleFontSize": 14, "bodyFontSize": 12, "bold_all": True, "gcv_all": False, "mix_all": False}},
    },

    # --- GROUP ---
    {
        "op": "group.list",
        "group": "group",
        "title": "Danh sách nhóm",
        "description": "Liệt kê nhóm có hỗ trợ tìm kiếm không dấu và phân trang.",
        "params": {"author_id": "string?", "q": "string?", "offset": "int?", "limit": "int?"},
        "example": {"op": "group.list", "id": 29, "d": {"limit": 50}},
    },
    {
        "op": "group.bot.toggle",
        "group": "group",
        "title": "Bật/Tắt bot theo nhóm",
        "description": "Bật hoặc tắt botOn cho 1 nhóm, danh sách groupIds, hoặc toàn bộ nhóm.",
        "params": {"groupId": "string?", "groupIds": "string[]?", "scopeAll": "bool?", "enabled": "bool"},
        "example": {"op": "group.bot.toggle", "id": 30, "d": {"groupId": "<GROUP_ID>", "enabled": True}},
    },
    {
        "op": "group.dlauto.toggle",
        "group": "group",
        "title": "Bật/Tắt tự động tải link (dlAuto)",
        "description": "Tự động tải video/ảnh TikTok, Douyin, YT, FB... trong nhóm.",
        "params": {"groupId": "string?", "scopeAll": "bool?", "enabled": "bool"},
        "example": {"op": "group.dlauto.toggle", "id": 31, "d": {"groupId": "<GROUP_ID>", "enabled": False}},
    },
    {
        "op": "group.settings.update",
        "group": "group",
        "title": "Cập nhật anti/event/botOn nhóm",
        "description": "Ghi trực tiếp botOn, events (9 key), anti (13 anti list shields + antiBadWord + badWords + testMode = 15 lá chắn). Lưu ý: 15 lá chắn Anti chỉ hoạt động khi botOn=true.",
        "params": {"author_id": "string?", "groupId": "string?", "scopeAll": "bool?", "botOn": "bool?", "events": "object?", "anti": "object?", "compact": "bool?"},
        "example": {"op": "group.settings.update", "id": 32, "d": {"groupId": "<GROUP_ID>", "anti": {"antiUrl": True, "antiQR": True}, "compact": True}},
    },
    {
        "op": "group.anti.set",
        "group": "group",
        "title": "Bật/Tắt nhanh 1 hoặc nhiều lá chắn Anti",
        "description": "Bật/tắt riêng 15 lá chắn Anti theo Box (13 list shields: antiUrl, antiQR, antiSpam, antiCard, antiForward, antiBot, antiBotV2, antiTag, antiPhoto, antiVoice, antiFile, antiNude, antiSetup + antiBadWord + testMode). Chỉ chạy khi box đã bật lắng nghe (botOn=true). Lưu ý: antiAdd là cờ riêng từng acc Zalo qua features.toggle.",
        "params": {"author_id": "string?", "shield": "string?", "enabled": "bool?", "anti": "object?", "groupId": "string?", "groupIds": "string[]?", "scopeAll": "bool?"},
        "example": {"op": "group.anti.set", "id": 321, "d": {"groupId": "<GROUP_ID>", "shield": "antiUrl", "enabled": True}},
    },
    {
        "op": "group.events.set",
        "group": "group",
        "title": "Bật/Tắt nhanh 1 hoặc nhiều Sự kiện nhóm",
        "description": "Hỗ trợ 9 event: welcomeOn, leaveOn, kickOn, blockOn, adminOn, settingOn, updateOn, newLinkOn, joinRequestOn.",
        "params": {"author_id": "string?", "event": "string?", "enabled": "bool?", "events": "object?", "groupId": "string?", "groupIds": "string[]?", "scopeAll": "bool?"},
        "example": {"op": "group.events.set", "id": 322, "d": {"groupId": "<GROUP_ID>", "event": "welcomeOn", "enabled": True}},
    },
    {
        "op": "group.batch.update",
        "group": "group",
        "title": "Cập nhật hàng loạt nhiều Box (Multi-Box)",
        "description": "Áp dụng botOn, dlAuto, isSlientAll, 15 anti và 9 event cho danh sách groupIds hoặc toàn bộ box của acc Zalo chỉ trong 1 lần gọi.",
        "params": {"author_id": "string?", "groupIds": "string[]?", "scopeAll": "bool?", "botOn": "bool?", "dlAuto": "bool?", "isSlientAll": "bool?", "anti": "object?", "events": "object?"},
        "example": {"op": "group.batch.update", "id": 323, "d": {"groupIds": ["<GID1>", "<GID2>"], "botOn": True, "anti": {"antiUrl": True, "antiQR": True}}},
    },
    {
        "op": "group.settings.copy",
        "group": "group",
        "title": "Sao chép cấu hình từ Box này sang Box khác",
        "description": "Copy toàn bộ botOn, dlAuto, isSlientAll, 15 anti và 9 event từ fromGroupId sang toGroupIds hoặc scopeAll.",
        "params": {"author_id": "string?", "fromGroupId": "string", "toGroupIds": "string[]?", "scopeAll": "bool?"},
        "example": {"op": "group.settings.copy", "id": 324, "d": {"fromGroupId": "<SRC_GID>", "toGroupIds": ["<DST_GID>"]}},
    },
    {
        "op": "account.settings.get",
        "group": "bot",
        "title": "Lấy toàn bộ cấu hình riêng của 1 Acc Zalo",
        "description": "Trả prefix, globalSettings, adv riêng, bg riêng, style, antiThresholds, số nhóm và ACL.",
        "params": {"author_id": "string"},
        "example": {"op": "account.settings.get", "id": 325, "d": {"author_id": "<ZALO_UID>"}},
    },
    {
        "op": "account.settings.copy",
        "group": "bot",
        "title": "Sao chép cấu hình giữa 2 Acc Zalo",
        "description": "Copy globalSettings, style, antiThresholds, ACL và/hoặc ADV từ acc nguồn sang acc đích (không động vào cookie/IMEI).",
        "params": {"from_author_id": "string", "to_author_id": "string", "copyGlobal": "bool?", "copyStyle": "bool?", "copyThresholds": "bool?", "copyAcl": "bool?", "copyAdv": "bool?", "copyAdvGroups": "bool?"},
        "example": {"op": "account.settings.copy", "id": 326, "d": {"from_author_id": "<UID1>", "to_author_id": "<UID2>", "copyAdv": True}},
    },
    {
        "op": "group.anti.toggle_all",
        "group": "group",
        "title": "Bật/Tắt tất cả 15 lá chắn Anti",
        "description": "Áp dụng nhanh toàn bộ 15 lá chắn Anti theo nhóm (13 list + antiBadWord + testMode) cho 1 box hoặc toàn bộ box.",
        "params": {"groupId": "string?", "scopeAll": "bool?", "enabled": "bool"},
        "example": {"op": "group.anti.toggle_all", "id": 33, "d": {"groupId": "<GROUP_ID>", "enabled": False}},
    },
    {
        "op": "group.events.toggle_all",
        "group": "group",
        "title": "Bật/Tắt tất cả 9 sự kiện nhóm",
        "description": "Welcome/Leave/Kick/Block/Admin/Setting/Update/NewLink/JoinRequest.",
        "params": {"groupId": "string?", "scopeAll": "bool?", "enabled": "bool"},
        "example": {"op": "group.events.toggle_all", "id": 34, "d": {"groupId": "<GROUP_ID>", "enabled": False}},
    },
    {
        "op": "group.badwords.update",
        "group": "group",
        "title": "Cập nhật từ cấm (antiBadWord)",
        "description": "Ghi danh sách từ cấm cho nhóm và tuỳ chọn bật/tắt.",
        "params": {"groupId": "string", "words": "string[]|string", "enabled": "bool?"},
        "example": {"op": "group.badwords.update", "id": 35, "d": {"groupId": "<GROUP_ID>", "words": ["scam", "lua dao"], "enabled": True}},
    },
    {
        "op": "group.sync",
        "group": "group",
        "title": "Đồng bộ danh sách nhóm từ Zalo",
        "description": "Gọi fetchAllGroups + fetchGroupInfo để cập nhật cache nhóm.",
        "params": {"author_id": "string?"},
        "example": {"op": "group.sync", "id": 36, "d": {}},
    },
    {
        "op": "group.members.list",
        "group": "group",
        "title": "Danh sách thành viên trong nhóm",
        "description": "Hỗ trợ filter (all, leaders, admins, blocked, top_chat), tìm kiếm và phân trang.",
        "params": {"groupId": "string", "filter": "string?", "q": "string?", "limit": "int?"},
        "example": {"op": "group.members.list", "id": 37, "d": {"groupId": "<GROUP_ID>", "filter": "all", "limit": 50}},
    },
    {
        "op": "group.members.sync",
        "group": "group",
        "title": "Đồng bộ tên & avatar thành viên",
        "description": "Lấy tên thành viên nhóm từ Zalo (tối đa max_fetch mỗi lần).",
        "params": {"groupId": "string", "max_fetch": "int? (default 120)"},
        "example": {"op": "group.members.sync", "id": 38, "d": {"groupId": "<GROUP_ID>", "max_fetch": 60}},
    },
    {
        "op": "group.chat.top",
        "group": "group",
        "title": "Bảng xếp hạng chat",
        "description": "Top tương tác theo nhóm (nếu có groupId) hoặc toàn server.",
        "params": {"groupId": "string?", "n": "int? (default 15)"},
        "example": {"op": "group.chat.top", "id": 39, "d": {"n": 10}},
    },
    {
        "op": "group.messages.list",
        "group": "group",
        "title": "Lịch sử tin nhắn realtime trong Box",
        "description": "Đọc tin nhắn đến/đi (in/out) của 1 box cụ thể từ JSON ring-buffer để hiển thị khung chat trực tiếp.",
        "params": {"author_id": "string?", "groupId": "string", "limit": "int? (default 80)"},
        "example": {"op": "group.messages.list", "id": 391, "d": {"groupId": "<GROUP_ID>", "limit": 80}},
    },
    {
        "op": "group.commands.get",
        "group": "group",
        "title": "Danh sách lệnh bật/tắt riêng theo Box",
        "description": "Trả trạng thái từng lệnh trong 1 box (kết hợp status toàn cục và groupCommandsOff[groupId]).",
        "params": {"author_id": "string?", "groupId": "string", "q": "string?"},
        "example": {"op": "group.commands.get", "id": 392, "d": {"groupId": "<GROUP_ID>"}},
    },
    {
        "op": "group.commands.toggle",
        "group": "group",
        "title": "Bật/Tắt lệnh riêng cho 1 Box",
        "description": "Cho phép bật/tắt 1 lệnh, danh sách names hoặc tất cả lệnh chỉ riêng trong box đã chọn.",
        "params": {"author_id": "string?", "groupId": "string", "name": "string?", "names": "string[]?", "all": "bool?", "enabled": "bool"},
        "example": {"op": "group.commands.toggle", "id": 393, "d": {"groupId": "<GROUP_ID>", "name": "meme", "enabled": False}},
    },
    {
        "op": "group.rules.get",
        "group": "group",
        "title": "Xem luật nhóm ({prefix}luat) & chữ kèm ảnh Welcome",
        "description": "Đọc nội dung luật riêng của Box (Data-<uid>.json['groupRules'][groupId]), trạng thái bật lệnh luật, mẫu chữ kèm dưới ảnh Welcome và previewCaption đã thay biến.",
        "params": {"author_id": "string?", "groupId": "string"},
        "example": {"op": "group.rules.get", "id": 394, "d": {"groupId": "<GROUP_ID>"}},
    },
    {
        "op": "group.rules.set",
        "group": "group",
        "title": "Cài đặt luật nhóm ({prefix}luat) & chữ kèm ảnh Welcome",
        "description": "Lưu luật riêng và mẫu chữ gửi kèm dưới ảnh Welcome cho 1 Box, nhiều groupIds hoặc scopeAll (tự đồng bộ Turso). Biến hỗ trợ: {mention}, {name}, {group}, {prefix}, {count}, {rules}.",
        "params": {"author_id": "string?", "groupId": "string?", "groupIds": "string[]?", "scopeAll": "bool?", "enabled": "bool?", "content": "string?", "welcomeCaptionEnabled": "bool?", "welcomeCaption": "string?", "clear": "bool?", "resetWelcome": "bool?"},
        "example": {"op": "group.rules.set", "id": 395, "d": {"groupId": "<GROUP_ID>", "enabled": True, "content": "1. Không spam\n2. Tôn trọng mọi người", "welcomeCaptionEnabled": True, "welcomeCaption": "Chào mừng {mention} đến với box {group}! Hãy đọc luật ở đây nhé: {prefix}luat"}},
    },
    {
        "op": "stats.reset",
        "group": "group",
        "title": "Xoá thống kê đếm tin nhắn",
        "description": "Reset chat_count của bot.",
        "params": {"author_id": "string?"},
        "example": {"op": "stats.reset", "id": 40, "d": {}},
    },

    # --- MODERATION ---
    {
        "op": "group.mute.list",
        "group": "moderation",
        "title": "Xem danh sách cấm chat (mute)",
        "description": "Trả trạng thái isSlientAll và các UID đang bị mute trong nhóm.",
        "params": {"groupId": "string?"},
        "example": {"op": "group.mute.list", "id": 41, "d": {}},
    },
    {
        "op": "group.mute.set",
        "group": "moderation",
        "title": "Khoá/Mở chat thành viên hoặc cả nhóm",
        "description": "action: mute | unmute | mute_all | unmute_all.",
        "params": {"groupId": "string", "action": "string", "uid": "string?", "duration_sec": "int? (0=vĩnh viễn)"},
        "example": {"op": "group.mute.set", "id": 42, "d": {"groupId": "<GROUP_ID>", "action": "unmute_all"}},
    },
    {
        "op": "group.acl.list",
        "group": "moderation",
        "title": "Danh sách miễn trừ Anti (ACL)",
        "description": "Trả toàn bộ UID đang có quyền bypass anti.",
        "params": {"author_id": "string?"},
        "example": {"op": "group.acl.list", "id": 43, "d": {}},
    },
    {
        "op": "group.acl.set",
        "group": "moderation",
        "title": "Cấp/Thu hồi miễn trừ Anti (ACL)",
        "description": "action: grant | revoke, flag mặc định bypass.",
        "params": {"uid": "string", "action": "grant|revoke", "flag": "bypass?"},
        "example": {"op": "group.acl.set", "id": 44, "d": {"uid": "<UID>", "action": "grant", "flag": "bypass"}},
    },
    {
        "op": "anti.threshold.get",
        "group": "moderation",
        "title": "Xem ngưỡng kick Anti",
        "description": "Trả kickThreshold mặc định và moduleThresholds cho từng module.",
        "params": {"author_id": "string?"},
        "example": {"op": "anti.threshold.get", "id": 45, "d": {}},
    },
    {
        "op": "anti.threshold.set",
        "group": "moderation",
        "title": "Đặt ngưỡng kick Anti",
        "description": "Đặt số lần vi phạm trước khi kick (1..50), theo từng module hoặc applyAll=true.",
        "params": {"threshold": "int 1..50", "module": "string?", "applyAll": "bool?"},
        "example": {"op": "anti.threshold.set", "id": 46, "d": {"threshold": 7}},
    },
    {
        "op": "group.violations.list",
        "group": "moderation",
        "title": "Xem dữ liệu vi phạm Anti",
        "description": "Trả antiViolations và dailyViolations theo nhóm hoặc tổng hợp.",
        "params": {"groupId": "string?"},
        "example": {"op": "group.violations.list", "id": 47, "d": {}},
    },
    {
        "op": "group.violations.clear",
        "group": "moderation",
        "title": "Xoá vi phạm Anti",
        "description": "Xoá vi phạm của 1 user, 1 module, 1 nhóm hoặc all=true.",
        "params": {"groupId": "string?", "uid": "string?", "module": "string?", "all": "bool?"},
        "example": {"op": "group.violations.clear", "id": 48, "d": {"all": True}},
    },

    # --- USER ---
    {
        "op": "global.settings.update",
        "group": "user",
        "title": "Cập nhật cài đặt toàn cục bot",
        "description": "privateChatOff, ghostStatus, undoMode, autoAcceptFriend, adminBot, highAdmin, prefix.",
        "params": {"privateChatOff": "bool?", "ghostStatus": "bool?", "undoMode": "bool?", "autoAcceptFriend": "bool?", "prefix": "string?", "adminBot": "string[]?"},
        "example": {"op": "global.settings.update", "id": 49, "d": {"compact": True}},
    },
    {
        "op": "user.role.action",
        "group": "user",
        "title": "Cấp/Gỡ quyền Admin hoặc chặn user",
        "description": "action: add_admin | remove_admin | add_high_admin | remove_high_admin | add_dev | remove_dev | block_bot | unblock_bot | add_dontcare | remove_dontcare.",
        "params": {"uid": "string", "action": "string", "compact": "bool?"},
        "example": {"op": "user.role.action", "id": 50, "d": {"uid": "<UID>", "action": "add_admin", "compact": True}},
    },
    {
        "op": "user.search",
        "group": "user",
        "title": "Tìm kiếm người dùng theo TÊN (không dấu) hoặc UID",
        "description": "Quét members_cache, cache runtime, groups_cache, web_checkin_users và các danh sách quyền/ACL; trả về tên, avatar, nhóm, webId và cờ quyền.",
        "params": {"author_id": "string?", "q": "string", "groupId": "string?", "limit": "int? (default 30)"},
        "example": {"op": "user.search", "id": 501, "d": {"q": "thanh", "limit": 20}},
    },
    {
        "op": "user.friends.sync",
        "group": "user",
        "title": "Đồng bộ danh sách bạn bè Zalo vào cache tìm tên",
        "description": "Gọi fetchAllFriends() để nạp tên thật & avatar vào members_cache_<uid>.json và đồng bộ lên Turso.",
        "params": {"author_id": "string?"},
        "example": {"op": "user.friends.sync", "id": 502, "d": {}},
    },

    # --- CHECKIN (sangdev.online) ---
    {
        "op": "checkin.config.get",
        "group": "checkin",
        "title": "Xem cấu hình điểm danh web sangdev.online",
        "description": "Trả api_base, enabled, has_token, token_preview (đã che), fixed_amount, streak_rewards, daily_limit=1, số user liên kết & đã điểm danh hôm nay.",
        "params": {},
        "example": {"op": "checkin.config.get", "id": 503, "d": {}},
    },
    {
        "op": "checkin.config.update",
        "group": "checkin",
        "title": "Set Token / Cấu hình điểm danh web (sangdev.online)",
        "description": "Cập nhật auth_token (JWT hoặc sk_...), api_base, enabled, fixed_amount (null = chuỗi 7 ngày), streak_rewards; tự đồng bộ ngay lên Turso (giới hạn cứng 1 lần/ngày VN).",
        "params": {"enabled": "bool?", "api_base": "string?", "auth_token": "string?", "clear_token": "bool?", "fixed_amount": "int|null?", "streak_rewards": "int[]|string?", "description_template": "string?"},
        "example": {"op": "checkin.config.update", "id": 504, "d": {"enabled": True, "api_base": "https://sangdev.online"}},
    },
    {
        "op": "checkin.test",
        "group": "checkin",
        "title": "Kiểm tra Token điểm danh web",
        "description": "Gọi /api/admin/users/{web_id}/inspect trên sangdev.online để xác nhận token còn hoạt động.",
        "params": {"web_id": "int? (default 1)"},
        "example": {"op": "checkin.test", "id": 505, "d": {"web_id": 1}},
    },
    {
        "op": "checkin.users.list",
        "group": "checkin",
        "title": "Danh sách user liên kết & điểm danh web",
        "description": "Hỗ trợ tìm theo tên/UID/web_id không dấu; hiển thị trạng thái checked_today (VN UTC+7), streak và tổng tiền.",
        "params": {"author_id": "string?", "q": "string?"},
        "example": {"op": "checkin.users.list", "id": 506, "d": {"q": ""}},
    },
    {
        "op": "checkin.users.manage",
        "group": "checkin",
        "title": "Quản lý user điểm danh web",
        "description": "action: unlink (huỷ liên kết web) hoặc reset_today (cho phép điểm danh lại trong ngày).",
        "params": {"action": "unlink|reset_today", "zalo_uid": "string?", "web_id": "string?"},
        "example": {"op": "checkin.users.manage", "id": 507, "d": {"action": "reset_today", "zalo_uid": "<UID>"}},
    },

    # --- ADV ---
    {
        "op": "adv.get",
        "group": "adv",
        "title": "Xem cấu hình ADV riêng từng Acc Zalo",
        "description": "Lưu tách biệt theo từng author_id (adv_<uid>.json + đồng bộ Turso adv:<uid>).",
        "params": {"author_id": "string?"},
        "example": {"op": "adv.get", "id": 51, "d": {"author_id": "<ZALO_UID>"}},
    },
    {
        "op": "adv.update",
        "group": "adv",
        "title": "Cập nhật ADV riêng cho 1 Acc Zalo",
        "description": "Bật/tắt ADV, text_enabled, interval_min (5..1440), nội dung, mode allow/blacklist, danh thiếp card.",
        "params": {"author_id": "string?", "on": "bool?", "text_enabled": "bool?", "interval_min": "int?", "content": "string?", "mode": "allow|blacklist?", "card": "object?", "compact": "bool?"},
        "example": {"op": "adv.update", "id": 52, "d": {"author_id": "<ZALO_UID>", "on": False, "interval_min": 60, "compact": True}},
    },
    {
        "op": "adv.groups.list",
        "group": "adv",
        "title": "Danh sách nhóm ADV riêng của Acc Zalo",
        "description": "Trả trạng thái allow/disable của từng nhóm thuộc acc chỉ định.",
        "params": {"author_id": "string?", "q": "string?"},
        "example": {"op": "adv.groups.list", "id": 53, "d": {"author_id": "<ZALO_UID>"}},
    },
    {
        "op": "adv.groups.update",
        "group": "adv",
        "title": "Chọn nhóm gửi ADV riêng cho Acc Zalo",
        "description": "Chọn từng nhóm, selectAll, clearAll hoặc đổi mode allow/blacklist cho từng acc.",
        "params": {"author_id": "string?", "groupId": "string?", "allowed": "bool?", "selectAll": "bool?", "clearAll": "bool?", "mode": "allow|blacklist?"},
        "example": {"op": "adv.groups.update", "id": 54, "d": {"author_id": "<ZALO_UID>", "clearAll": True}},
    },
    {
        "op": "adv.broadcast",
        "group": "adv",
        "title": "Gửi quảng cáo ngay (riêng Acc Zalo)",
        "description": "Kích hoạt 1 lượt gửi ADV cho đúng acc author_id.",
        "params": {"author_id": "string?"},
        "example": {"op": "adv.broadcast", "id": 55, "d": {"author_id": "<ZALO_UID>"}},
    },

    # --- BG ---
    {
        "op": "bg.get",
        "group": "bg",
        "title": "Xem ảnh nền (riêng Acc hoặc chung)",
        "description": "Hỗ trợ scope: auto | account | global kèm author_id.",
        "params": {"author_id": "string?", "scope": "auto|account|global?", "include_preview": "bool?"},
        "example": {"op": "bg.get", "id": 56, "d": {"scope": "auto"}},
    },
    {
        "op": "bg.set",
        "group": "bg",
        "title": "Đặt ảnh nền (riêng Acc hoặc chung)",
        "description": "Truyền author_id + scope='account' để đặt nền riêng cho 1 acc Zalo, hoặc scope='global' cho tất cả.",
        "params": {"author_id": "string?", "scope": "account|global?", "image_b64": "string?", "image_url": "string?"},
        "example": {"op": "bg.set", "id": 57, "d": {"scope": "global", "image_url": "https://example.com/bg.jpg"}},
    },
    {
        "op": "bg.reset",
        "group": "bg",
        "title": "Xoá ảnh nền (riêng Acc hoặc chung)",
        "description": "Đưa nền acc hoặc nền chung về mặc định.",
        "params": {"author_id": "string?", "scope": "account|global?"},
        "example": {"op": "bg.reset", "id": 58, "d": {"scope": "global"}},
    },

    # --- ICON ---
    {
        "op": "icon.settings.get",
        "group": "icon",
        "title": "Xem cài đặt auto-react & rep-react",
        "description": "Trả cmdAutoReact, cmdReactIcon, repReact config.",
        "params": {"author_id": "string?"},
        "example": {"op": "icon.settings.get", "id": 59, "d": {}},
    },
    {
        "op": "icon.settings.update",
        "group": "icon",
        "title": "Cập nhật auto-react & rep-react",
        "description": "Đổi icon phản hồi lệnh (mặc định /-thanks), tỉ lệ và danh sách icon rep-react.",
        "params": {"cmdAutoReact": "bool?", "cmdReactIcon": "string?", "enabled": "bool?", "chance": "int 0..100?"},
        "example": {"op": "icon.settings.update", "id": 60, "d": {"cmdAutoReact": True, "cmdReactIcon": "/-thanks"}},
    },
    {
        "op": "zalo.react",
        "group": "icon",
        "title": "Thả icon vào tin nhắn",
        "description": "Thả reaction (alias: zalo.icon). Hỗ trợ count 1..10.",
        "params": {"threadId": "string", "msgId": "string", "cliMsgId": "string", "icon": "string?", "threadType": "GROUP|USER?"},
        "example": {"op": "zalo.react", "id": 61, "d": {"threadId": "<TID>", "msgId": "<MID>", "cliMsgId": "<CID>", "icon": "/-heart"}},
    },
    {
        "op": "zalo.icon",
        "group": "icon",
        "title": "Thả icon vào tin nhắn (alias của zalo.react)",
        "description": "Alias đầy đủ của op zalo.react — hỗ trợ count 1..10, dùng đúng bot_id/author_id nếu truyền.",
        "params": {"threadId": "string", "msgId": "string", "cliMsgId": "string", "icon": "string?", "count": "int 1..10?", "threadType": "GROUP|USER?"},
        "example": {"op": "zalo.icon", "id": 611, "d": {"threadId": "<TID>", "msgId": "<MID>", "cliMsgId": "<CID>", "icon": "/-thanks"}},
    },
    {
        "op": "zalo.sticker",
        "group": "icon",
        "title": "Gửi sticker Zalo",
        "description": "Gửi sticker theo stickerId và cateId.",
        "params": {"threadId": "string", "stickerId": "int", "cateId": "int", "threadType": "GROUP|USER?"},
        "example": {"op": "zalo.sticker", "id": 62, "d": {"threadId": "<TID>", "stickerId": 1, "cateId": 1}},
    },

    # --- ZALO ---
    {
        "op": "zalo.send",
        "group": "zalo",
        "title": "Gửi tin nhắn Zalo",
        "description": "Gửi tin nhắn text tới nhóm hoặc người dùng.",
        "params": {"threadId": "string", "threadType": "GROUP|USER", "text": "string", "bot_id": "string?"},
        "example": {"op": "zalo.send", "id": 63, "d": {"threadId": "<TID>", "threadType": "GROUP", "text": "Hello!"}},
    },
    {
        "op": "zalo.account",
        "group": "zalo",
        "title": "Thông tin tài khoản Zalo bot",
        "description": "Gọi fetchAccountInfo của bot đang chọn.",
        "params": {"bot_id": "string?"},
        "example": {"op": "zalo.account", "id": 64, "d": {}},
    },
    {
        "op": "zalo.call",
        "group": "zalo",
        "title": "Gọi method Zalo (theo allowlist)",
        "description": "Chỉ cho phép các method an toàn trong _ALLOWED_ZALO_METHODS.",
        "params": {"method": "string", "args": "array?", "kwargs": "object?", "bot_id": "string?"},
        "example": {"op": "zalo.call", "id": 65, "d": {"method": "fetchAccountInfo", "kwargs": {}}},
    },

    # --- DATA ---
    {
        "op": "data.list",
        "group": "data",
        "title": "Đọc lịch sử traffic JSON store",
        "description": "Lọc theo dir (in/out/ev/ws), kind và limit.",
        "params": {"limit": "int?", "dir": "string?", "kind": "string?"},
        "example": {"op": "data.list", "id": 66, "d": {"limit": 30}},
    },
    {
        "op": "data.stats",
        "group": "data",
        "title": "Thống kê dung lượng JSON store",
        "description": "Trả số lượng bản ghi, bytes và bộ đếm in/out/ev/ws.",
        "params": {},
        "example": {"op": "data.stats", "id": 67, "d": {}},
    },
    {
        "op": "data.clear",
        "group": "data",
        "title": "Xoá toàn bộ JSON ring-buffer",
        "description": "Làm trống ws_store.json.",
        "params": {},
        "example": {"op": "data.clear", "id": 68, "d": {}},
    },
    {
        "op": "logs.get",
        "group": "data",
        "title": "Đọc log gateway gần nhất",
        "description": "Trả tối đa 150 dòng log nội bộ.",
        "params": {"limit": "int?"},
        "example": {"op": "logs.get", "id": 69, "d": {"limit": 50}},
    },

    # --- SESSION ---
    {
        "op": "session.export",
        "group": "session",
        "title": "Xuất backup SESSION_JSON_B64",
        "description": "Yêu cầu xác thực lại mật khẩu quản trị (có rate limit). Trả {b64, count} chứa toàn bộ login.json mã hoá Base64 để khôi phục hoặc chuyển host.",
        "params": {"password": "string (required)"},
        "example": {"op": "session.export", "id": 70, "d": {"password": "***"}},
    },
    {
        "op": "session.import",
        "group": "session",
        "title": "Nhập lại session JSON / Base64",
        "description": "Khôi phục danh sách tài khoản Zalo hợp lệ (có imei + zpw_sek), ghi login.json + Turso và tuỳ chọn tự khởi chạy. Trả {imported, started}.",
        "params": {"b64": "string|object (JSON hoặc Base64)", "start": "bool? (default true)"},
        "example": {"op": "session.import", "id": 71, "d": {"b64": "<BASE64>", "start": True}},
    },

    # --- SYSTEM ---
    {
        "op": "system.health",
        "group": "system",
        "title": "Chẩn đoán sức khoẻ chi tiết",
        "description": "Trả trạng thái từng bot (listening, last_rx_ago_s, prefix, commands_count), RSS RAM, Python version.",
        "params": {},
        "example": {"op": "system.health", "id": 72, "d": {}},
    },
    {
        "op": "system.cache.clear",
        "group": "system",
        "title": "Xoá cache ảnh/settings & GC RAM",
        "description": "Giải phóng globalBg cache, settings cache, file tạm cũ và gọi gc.collect().",
        "params": {"max_age_sec": "int? (default 1800)"},
        "example": {"op": "system.cache.clear", "id": 73, "d": {"max_age_sec": 1800}},
    },
    {
        "op": "system.turso.sync",
        "group": "system",
        "title": "Đồng bộ ngay với Turso DB",
        "description": "action: flush (đẩy hàng đợi) hoặc push (đẩy toàn bộ login.json + Data-<uid>.json lên bảng zbot_kv).",
        "params": {"action": "flush|push?"},
        "example": {"op": "system.turso.sync", "id": 74, "d": {"action": "flush"}},
    },
]


def build_api_docs(
    base_url: str,
    ws_url: str,
    api_groups: Dict[str, tuple],
    core_ops: Iterable[str],
) -> Dict[str, Any]:
    """Build structured live API docs, connection guide, and copyable client snippets."""
    base = (base_url or "http://127.0.0.1:8080").rstrip("/")
    ws = ws_url or (base.replace("https://", "wss://").replace("http://", "ws://") + "/ws")

    qr_flow_snippet = (
        f"// LUỒNG ĐẦY ĐỦ: Đăng nhập Web → Mở WS → Tạo QR thêm Acc Zalo → Đồng bộ Box → Gửi tin\n"
        f"const BASE = '{base}';\n"
        f"// 1) Đăng nhập quản trị (lưu HttpOnly Cookie — không lộ token trên URL)\n"
        f"await fetch(BASE + '/api/auth/login', {{\n"
        f"  method: 'POST',\n"
        f"  credentials: 'include',\n"
        f"  headers: {{ 'Content-Type': 'application/json' }},\n"
        f"  body: JSON.stringify({{ email: 'ADMIN_EMAIL', password: 'ADMIN_PASSWORD' }})\n"
        f"}});\n\n"
        f"// 2) Mở WebSocket hợp nhất\n"
        f"const ws = new WebSocket('{ws}');\n"
        f"let seq = 0; const pend = {{}};\n"
        f"const call = (op, d = {{}}) => new Promise((res, rej) => {{\n"
        f"  const id = ++seq; pend[id] = {{ res, rej }};\n"
        f"  ws.send(JSON.stringify({{ op, id, d }}));\n"
        f"}});\n\n"
        f"// 3) Nhận phản hồi RPC + sự kiện realtime (qr, status, msg, out, event)\n"
        f"ws.onmessage = async (e) => {{\n"
        f"  const m = JSON.parse(e.data);\n"
        f"  if (m.id && pend[m.id]) {{\n"
        f"    m.ok ? pend[m.id].res(m.d) : pend[m.id].rej(m.e);\n"
        f"    delete pend[m.id];\n"
        f"    return;\n"
        f"  }}\n"
        f"  if (m.ev === 'qr') {{\n"
        f"    const q = m.d; // {{ status, msg, img, code, attempt, max_attempts, account }}\n"
        f"    console.log('[QR]', q.status, q.msg);\n"
        f"    if (q.status === 'waiting_scan' && q.img) {{\n"
        f"      // Gán thẳng vào thẻ <img id=\"qr\" /> để người dùng quét bằng app Zalo\n"
        f"      document.querySelector('#qr').src = q.img;\n"
        f"    }}\n"
        f"    if (q.status === 'confirmed' && q.account) {{\n"
        f"      const uid = q.account.uid;\n"
        f"      console.log('Đã thêm acc Zalo:', q.account);\n"
        f"      // 4) Lấy danh sách acc & đồng bộ Box (batch 25 nhóm/lần)\n"
        f"      await call('bot.list');\n"
        f"      const sync = await call('group.sync', {{ author_id: uid }});\n"
        f"      const gid = sync.dashboard.groups[0]?.id;\n"
        f"      if (gid) {{\n"
        f"        // 5) Bật lắng nghe & gửi tin nhắn thử vào Box đầu tiên\n"
        f"        await call('group.bot.toggle', {{ author_id: uid, groupId: gid, enabled: true }});\n"
        f"        await call('zalo.send', {{ author_id: uid, threadId: gid, threadType: 'GROUP', text: 'Bot đã online!' }});\n"
        f"      }}\n"
        f"    }}\n"
        f"  }}\n"
        f"}};\n\n"
        f"// 6) Bắt đầu tạo QR ngay khi WS mở\n"
        f"ws.onopen = () => call('qr.start', {{ force: true }});"
    )

    js_snippet = (
        f"// Browser / Web App (dùng HttpOnly Cookie — an toàn nhất)\n"
        f"const BASE = '{base}';\n"
        f"await fetch(BASE + '/api/auth/login', {{\n"
        f"  method: 'POST',\n"
        f"  credentials: 'include',\n"
        f"  headers: {{ 'Content-Type': 'application/json' }},\n"
        f"  body: JSON.stringify({{ email: 'ADMIN_EMAIL', password: 'ADMIN_PASSWORD' }})\n"
        f"}});\n"
        f"const ws = new WebSocket('{ws}');\n"
        f"let seq = 0; const pend = {{}};\n"
        f"ws.onmessage = e => {{\n"
        f"  const m = JSON.parse(e.data);\n"
        f"  if (m.id && pend[m.id]) {{ m.ok ? pend[m.id].res(m.d) : pend[m.id].rej(m.e); delete pend[m.id]; }}\n"
        f"}};\n"
        f"const call = (op, d = {{}}) => new Promise((res, rej) => {{\n"
        f"  const id = ++seq; pend[id] = {{ res, rej }};\n"
        f"  ws.send(JSON.stringify({{ op, id, d }}));\n"
        f"}});\n"
        f"ws.onopen = async () => {{\n"
        f"  const uid = '<ZALO_UID>';\n"
        f"  // Bật antiUrl + antiQR cho nhiều box cùng lúc trên đúng acc Zalo\n"
        f"  console.log(await call('group.batch.update', {{\n"
        f"    author_id: uid, groupIds: ['<GID1>', '<GID2>'],\n"
        f"    botOn: true, anti: {{ antiUrl: true, antiQR: true }}\n"
        f"  }}));\n"
        f"  // Set ADV riêng cho từng acc Zalo\n"
        f"  await call('adv.update', {{ author_id: uid, on: true, interval_min: 60, content: 'Xin chao!', compact: true }});\n"
        f"}};"
    )

    node_snippet = (
        f"// Node.js 18+ (npm i ws)\n"
        f"import WebSocket from 'ws';\n"
        f"const BASE = '{base}';\n"
        f"const r = await fetch(BASE + '/api/ws/connect', {{\n"
        f"  method: 'POST',\n"
        f"  headers: {{ 'Content-Type': 'application/json' }},\n"
        f"  body: JSON.stringify({{ email: 'ADMIN_EMAIL', password: 'ADMIN_PASSWORD' }})\n"
        f"}}).then(x => x.json());\n"
        f"const ws = new WebSocket(r.ws_url, {{ headers: {{ Origin: BASE }} }});\n"
        f"ws.on('open', () => {{\n"
        f"  ws.send(JSON.stringify({{ op: 'auth', id: 1, d: {{ token: r.token }} }}));\n"
        f"  ws.send(JSON.stringify({{ op: 'system.health', id: 2, d: {{}} }}));\n"
        f"}});\n"
        f"ws.on('message', raw => console.log(raw.toString()));"
    )

    py_snippet = (
        f"# Python 3.10+ (pip install aiohttp)\n"
        f"import asyncio, aiohttp\n\n"
        f"async def main():\n"
        f"    base = '{base}'\n"
        f"    async with aiohttp.ClientSession() as s:\n"
        f"        await s.post(base + '/api/auth/login', json={{\n"
        f"            'email': 'ADMIN_EMAIL', 'password': 'ADMIN_PASSWORD'\n"
        f"        }})\n"
        f"        async with s.ws_connect('{ws}', origin=base) as ws:\n"
        f"            await ws.send_json({{'op': 'features.get', 'id': 1, 'd': {{}}}})\n"
        f"            print(await ws.receive_json())\n"
        f"            await ws.send_json({{'op': 'group.bot.toggle', 'id': 2, 'd': {{'groupId': '<GID>', 'enabled': True}}}})\n"
        f"            print(await ws.receive_json())\n\n"
        f"asyncio.run(main())"
    )

    curl_snippet = (
        f"# 1) Health check (public)\n"
        f"curl {base}/health\n\n"
        f"# 2) Login & lưu HttpOnly cookie\n"
        f"curl -c cookies.txt -X POST {base}/api/auth/login \\\n"
        f"  -H 'Content-Type: application/json' \\\n"
        f"  -d '{{\"email\":\"ADMIN_EMAIL\",\"password\":\"ADMIN_PASSWORD\"}}'\n\n"
        f"# 3) 1-shot handshake lấy WS URL\n"
        f"curl -b cookies.txt -X POST {base}/api/ws/connect \\\n"
        f"  -H 'Content-Type: application/json' -d '{{}}'\n\n"
        f"# 4) Tải toàn bộ API Docs dạng JSON\n"
        f"curl -b cookies.txt {base}/api/docs"
    )

    return {
        "version": DOC_VERSION,
        "connection": {
            "http_base": base,
            "ws_url": ws,
            "endpoints": [
                {"method": "GET/HEAD", "path": "/health", "auth": False, "desc": "Kiểm tra sống/chết server (dùng cho Render & UptimeRobot)."},
                {"method": "POST", "path": "/api/auth/login", "auth": False, "desc": "Đăng nhập admin, trả HttpOnly cookie + token."},
                {"method": "POST", "path": "/api/auth/logout", "auth": True, "desc": "Đăng xuất và thu hồi session token."},
                {"method": "GET", "path": "/api/auth/me", "auth": False, "desc": "Kiểm tra trạng thái phiên đăng nhập hiện tại."},
                {"method": "POST", "path": "/api/ws/connect", "auth": True, "desc": "1-shot handshake trả ws_url, trạng thái bot, qr_status."},
                {"method": "GET", "path": "/api/docs", "auth": True, "desc": "Trả toàn bộ tài liệu API & code mẫu dạng JSON."},
                {"method": "GET", "path": "/bg/preview", "auth": True, "desc": "Xem trước ảnh nền (chung hoặc riêng từng acc qua ?uid=<ZALO_UID>, ETag cached)."},
                {"method": "WS", "path": "/ws", "auth": True, "desc": "Cổng WebSocket hợp nhất cho toàn bộ lệnh quản lý & realtime."},
            ],
            "auth_methods": [
                {
                    "id": "cookie",
                    "title": "1. HttpOnly Cookie (Khuyên dùng cho Web/Browser)",
                    "steps": [
                        f"Gọi POST {base}/api/auth/login với credentials: 'include'.",
                        f"Mở kết nối WebSocket tới {ws} — cookie tự động gửi kèm, không lộ token trên URL.",
                    ],
                },
                {
                    "id": "ws_first_frame",
                    "title": "2. 1-shot POST + Frame đầu tiên (Khuyên dùng cho Server/Node/Bot khác)",
                    "steps": [
                        f"Gọi POST {base}/api/ws/connect (kèm email/password hoặc Bearer token) để lấy ws_url + token.",
                        f"Kết nối {ws} và gửi frame đầu tiên: {{\"op\":\"auth\",\"id\":1,\"d\":{{\"token\":\"<TOKEN>\"}}}}.",
                    ],
                },
                {
                    "id": "ws_login",
                    "title": "3. Đăng nhập trực tiếp trong WS",
                    "steps": [
                        f"Kết nối {ws}, khi nhận event auth_required gửi: {{\"op\":\"auth.login\",\"id\":1,\"d\":{{\"email\":\"...\",\"password\":\"...\"}}}}.",
                    ],
                },
            ],
            "packet_format": {
                "request": {"op": "ten.op", "id": 1, "d": {"...": "..."}},
                "response_ok": {"id": 1, "ok": True, "d": {"...": "..."}},
                "response_err": {"id": 1, "ok": False, "e": "error_message"},
                "server_events": ["welcome", "status", "qr", "msg", "out", "event", "log", "auth_required"],
            },
        },
        "snippets": {
            "qr_flow": qr_flow_snippet,
            "javascript": js_snippet,
            "nodejs": node_snippet,
            "python": py_snippet,
            "curl": curl_snippet,
        },
        "qr_events": {
            "event_name": "qr",
            "packet_example": {
                "ev": "qr",
                "d": {
                    "status": "waiting_scan",
                    "msg": "Mở app Zalo trên điện thoại và quét mã QR này!",
                    "img": "data:image/png;base64,iVBORw0KGgo...",
                    "code": "<QR_CODE_SESSION>",
                    "attempt": 1,
                    "max_attempts": 2,
                    "updated_at": 1766412000,
                    "account": None,
                },
            },
            "states": [
                {"status": "idle", "meaning": "Chưa có phiên quét QR hoặc đã hết số lần thử.", "action": "Hiển thị nút gọi qr.start ({force: true})."},
                {"status": "generating", "meaning": "Server đang gọi Zalo API tạo mã QR mới (xem attempt/max_attempts).", "action": "Hiện spinner chờ; giữ img ẩn."},
                {"status": "waiting_scan", "meaning": "Mã QR đã sẵn sàng (tối đa 120 giây). Trường d.img là Data URI PNG base64.", "action": "Gán <img src={d.img} /> cho người dùng quét bằng app Zalo."},
                {"status": "waiting_confirm", "meaning": "Điện thoại đã quét mã, đang chờ bấm Xác nhận đăng nhập (tối đa 60 giây).", "action": "Ẩn QR cũ và nhắc user bấm Xác nhận trên điện thoại."},
                {"status": "confirmed", "meaning": "Đăng nhập thành công! Server đã tự lưu cookie vào login.json + Turso và khởi động bot. d.account = {uid, username, prefix}.", "action": "Gọi bot.list + group.sync({author_id: d.account.uid})."},
                {"status": "cancelled", "meaning": "Phiên QR đã bị huỷ bởi qr.cancel.", "action": "Đóng spinner, cho phép tạo QR lại."},
                {"status": "error", "meaning": "Lỗi tạm khi tạo QR (server sẽ tự thử lại nếu còn attempt).", "action": "Hiện thông báo d.msg; có thể bấm qr.start ({force: true})."},
            ],
        },
        "workflows": [
            {
                "id": "qr_add_account",
                "title": "1. Thêm Acc Zalo qua QR & Backup",
                "summary": "Quy trình không cần cookie: tạo QR qua WS, nhận ảnh base64 từ event qr, tự lưu & sync Turso khi quét xong; hỗ trợ thêm bằng IMEI+Cookie hoặc import/export backup.",
                "steps": [
                    {"title": "Tạo mã QR mới", "op": "qr.start", "d": {"force": True}, "note": "Server tự đẩy các frame {ev:'qr', d:{status, img, msg, account}}. Kênh qr được subscribe mặc định."},
                    {"title": "Lấy lại trạng thái / ảnh QR (nếu reload trang)", "op": "qr.status", "d": {"include_img": True}, "note": "Trả ngay snapshot QR hiện tại kèm data URI ảnh."},
                    {"title": "Huỷ phiên QR đang chờ", "op": "qr.cancel", "d": {}, "note": "Dừng thread chờ quét và xoá file QR tạm."},
                    {"title": "Xác nhận acc mới đã online", "op": "bot.list", "d": {}, "note": "Lấy author_id và kiểm tra _live=true."},
                    {"title": "Hoặc thêm thủ công bằng IMEI + Cookie", "op": "bot.manual_login", "d": {"imei": "<IMEI>", "cookie": {"zpw_sek": "<ZPW_SEK>"}, "prefix": ",", "start": True}, "note": "Dùng khi đã có sẵn cookie Zalo hợp lệ."},
                    {"title": "Xuất / Nhập backup session", "op": "session.export", "d": {"password": "<ADMIN_PASSWORD>"}, "note": "Khôi phục bằng op session.import ({b64, start: true})."},
                ],
            },
            {
                "id": "multi_account",
                "title": "2. Đa tài khoản & Cách ly author_id",
                "summary": "Mỗi acc Zalo có cấu hình, ADV, ảnh nền, rep_react, fping/stping và cache nhóm riêng biệt. Truyền đúng author_id để không bao giờ tác động nhầm acc khác.",
                "steps": [
                    {"title": "Lấy danh sách toàn bộ Acc Zalo", "op": "bot.list", "d": {}, "note": "Mỗi bot có author_id, username, prefix, is_main_bot, _live."},
                    {"title": "Xem tổng quan cấu hình riêng 1 Acc", "op": "account.settings.get", "d": {"author_id": "<ZALO_UID>"}, "note": "Trả globalSettings, adv riêng, bg riêng, style, antiThresholds, aclCount."},
                    {"title": "Đổi prefix realtime (không cần restart)", "op": "bot.update", "d": {"author_id": "<ZALO_UID>", "prefix": "."}, "note": "Áp dụng ngay trên bot đang chạy."},
                    {"title": "Bật / Dừng / Khởi động lại Acc", "op": "bot.restart", "d": {"author_id": "<ZALO_UID>"}, "note": "Tương tự có bot.start và bot.stop (bỏ author_id = tất cả)."},
                    {"title": "Sao chép cấu hình giữa 2 Acc", "op": "account.settings.copy", "d": {"from_author_id": "<UID1>", "to_author_id": "<UID2>", "copyGlobal": True, "copyStyle": True, "copyThresholds": True, "copyAdv": True, "copyAcl": False}, "note": "Không động vào cookie/IMEI của acc đích."},
                ],
            },
            {
                "id": "box_chat_commands",
                "title": "3. Quản lý Box, Chat trực tiếp & Lệnh riêng",
                "summary": "Đồng bộ danh sách Box nhanh (batch 25 nhóm/lần), bật lắng nghe (botOn), chat trực tiếp như Zalo và bật/tắt từng lệnh riêng theo Box.",
                "steps": [
                    {"title": "Đồng bộ Box từ Zalo (batch 25 nhóm/req)", "op": "group.sync", "d": {"author_id": "<ZALO_UID>"}, "note": "Tự harvest tên thành viên có sẵn trong currentMems và lưu Turso."},
                    {"title": "Liệt kê / Tìm kiếm Box không dấu", "op": "group.list", "d": {"author_id": "<ZALO_UID>", "q": "", "limit": 200}, "note": "Tự auto-sync (throttle 30s) nếu cache <= 2 nhóm."},
                    {"title": "Bật/Tắt lắng nghe cho Box (botOn)", "op": "group.bot.toggle", "d": {"author_id": "<ZALO_UID>", "groupId": "<GROUP_ID>", "enabled": True}, "note": "Phải bật botOn thì 15 lá chắn Anti & lệnh thành viên mới hoạt động."},
                    {"title": "Đăng ký nhận tin nhắn realtime", "op": "sub", "d": {"channels": ["msg", "out", "event"]}, "note": "Nhận event msg (đến) và out (bot gửi) lọc theo tid === groupId."},
                    {"title": "Tải lịch sử chat Box & Gửi tin", "op": "group.messages.list", "d": {"author_id": "<ZALO_UID>", "groupId": "<GROUP_ID>", "limit": 80}, "note": "Gửi tin bằng zalo.send ({author_id, threadId, threadType:'GROUP', text})."},
                    {"title": "Xem & Bật/Tắt lệnh riêng cho Box", "op": "group.commands.get", "d": {"author_id": "<ZALO_UID>", "groupId": "<GROUP_ID>"}, "note": "Tắt 1 lệnh bằng group.commands.toggle ({author_id, groupId, name:'meme', enabled:false})."},
                    {"title": "Cài luật {prefix}luat & chữ kèm ảnh Welcome", "op": "group.rules.set", "d": {"author_id": "<ZALO_UID>", "groupId": "<GROUP_ID>", "enabled": True, "content": "1. Không spam link bẩn\n2. Tôn trọng thành viên", "welcomeCaptionEnabled": True, "welcomeCaption": "Chào mừng {mention} đến với box {group}! Hãy đọc luật ở đây nhé: {prefix}luat"}, "note": "Khi có người mới vào (welcomeOn=true), bot tự gắn chữ này dưới ảnh Welcome Card kèm tag @mention."},
                ],
            },
            {
                "id": "anti_events_multibox",
                "title": "4. 15 Anti, 9 Sự kiện & Multi-Box",
                "summary": "Toàn bộ 15 lá chắn Anti (13 list + antiBadWord + testMode) và 9 sự kiện nhóm (bao gồm chống thu hồi chat.undo) chỉ chạy trên Box đã bật lắng nghe (botOn=true).",
                "steps": [
                    {"title": "Bật/Tắt nhanh 1 lá chắn Anti", "op": "group.anti.set", "d": {"author_id": "<ZALO_UID>", "groupId": "<GROUP_ID>", "shield": "antiQR", "enabled": True}, "note": "antiQR chỉ xoá mã QR giải mã được, không xoá ảnh thường."},
                    {"title": "Bật/Tắt tất cả 15 Anti cho Box", "op": "group.anti.toggle_all", "d": {"author_id": "<ZALO_UID>", "groupId": "<GROUP_ID>", "enabled": True}, "note": "Hoặc dùng scopeAll=true để áp toàn bộ Box."},
                    {"title": "Cập nhật hàng loạt Multi-Box", "op": "group.batch.update", "d": {"author_id": "<ZALO_UID>", "groupIds": ["<GID1>", "<GID2>"], "botOn": True, "anti": {"antiUrl": True, "antiQR": True, "antiSpam": True}}, "note": "Áp cùng lúc botOn, dlAuto, isSlientAll, 15 Anti và 9 Event."},
                    {"title": "Copy cấu hình từ Box mẫu sang nhiều Box", "op": "group.settings.copy", "d": {"author_id": "<ZALO_UID>", "fromGroupId": "<SRC_GID>", "toGroupIds": ["<DST1>", "<DST2>"]}, "note": "Sao chép toàn bộ thiết lập của Box nguồn."},
                    {"title": "Đặt từ cấm & Ngưỡng kick", "op": "group.badwords.update", "d": {"author_id": "<ZALO_UID>", "groupId": "<GROUP_ID>", "words": ["scam", "lua dao"], "enabled": True}, "note": "Đặt ngưỡng vi phạm bằng anti.threshold.set ({threshold:7, applyAll:true})."},
                    {"title": "Bật/Tắt 9 thông báo sự kiện nhóm", "op": "group.events.toggle_all", "d": {"author_id": "<ZALO_UID>", "groupId": "<GROUP_ID>", "enabled": True}, "note": "Hoặc từng key bằng group.events.set (welcomeOn..joinRequestOn)."},
                ],
            },
            {
                "id": "adv_bg_per_account",
                "title": "5. Quảng cáo (ADV) & Ảnh nền (BG) riêng Acc",
                "summary": "Lưu tách biệt theo author_id (adv_<uid>.json & bg_<uid>.jpg), tự đồng bộ Turso adv:<uid>.",
                "steps": [
                    {"title": "Đọc cấu hình ADV riêng Acc", "op": "adv.get", "d": {"author_id": "<ZALO_UID>"}, "note": "Trả on, text_enabled, interval_min, content, mode, allowGroups, disableGroups, card."},
                    {"title": "Xem danh sách nhóm được phép gửi ADV", "op": "adv.groups.list", "d": {"author_id": "<ZALO_UID>"}, "note": "Thêm sync:true để đồng bộ nhóm mới nhất từ Zalo."},
                    {"title": "Chọn nhóm gửi ADV", "op": "adv.groups.update", "d": {"author_id": "<ZALO_UID>", "mode": "allow", "allowGroups": ["<GID1>", "<GID2>"]}, "note": "Hoặc toggle từng nhóm: {author_id, groupId, allowed:true}."},
                    {"title": "Lưu nội dung / chu kỳ & Gửi thử ngay", "op": "adv.update", "d": {"author_id": "<ZALO_UID>", "on": True, "text_enabled": True, "interval_min": 60, "content": "Nội dung ADV", "compact": True}, "note": "Kích hoạt gửi ngay bằng adv.broadcast ({author_id})."},
                    {"title": "Đặt ảnh nền riêng cho Acc", "op": "bg.set", "d": {"author_id": "<ZALO_UID>", "scope": "account", "image_url": "https://example.com/bg.jpg"}, "note": "Hoặc truyền image_b64 (tối đa 5MB). Xem trước qua GET /bg/preview?uid=<ZALO_UID>."},
                ],
            },
            {
                "id": "global_style_icon",
                "title": "6. Tính năng toàn cục, Style chữ & Icon",
                "summary": "Bật/tắt các cờ cấp tài khoản (bao gồm antiAdd tự rời nhóm khi bị add), chỉnh cỡ/kiểu chữ (gồm gcv_all & mix_all) và gửi icon/sticker.",
                "steps": [
                    {"title": "Lấy toàn bộ trạng thái tính năng Acc", "op": "features.get", "d": {"author_id": "<ZALO_UID>"}, "note": "Gồm globalSettings, antiAdd, repReact, dlAuto, maintenance, antiThresholds, style."},
                    {"title": "Bật/Tắt bất kỳ tính năng nào", "op": "features.toggle", "d": {"author_id": "<ZALO_UID>", "feature": "antiAdd", "enabled": True}, "note": "Hỗ trợ privateChatOff, ghostStatus, undoMode, autoAcceptFriend, antiAdd, cmdAutoReact, repReact..."},
                    {"title": "Chỉnh cỡ & kiểu chữ phản hồi bot", "op": "bot.style.update", "d": {"author_id": "<ZALO_UID>", "titleFontSize": 14, "bodyFontSize": 12, "bold_all": True, "gc_all": False, "gcv_all": False, "italic_all": False, "mix_all": False}, "note": "Áp dụng cho cả tin style thường và MessageHelper._buildStyled."},
                    {"title": "Cài đặt auto-react & rep-react riêng Acc", "op": "icon.settings.update", "d": {"author_id": "<ZALO_UID>", "cmdAutoReact": True, "cmdReactIcon": "/-thanks"}, "note": "Thả icon vào tin nhắn cụ thể bằng zalo.react (alias: zalo.icon)."},
                    {"title": "Gửi sticker Zalo", "op": "zalo.sticker", "d": {"author_id": "<ZALO_UID>", "threadId": "<TID>", "stickerId": 1, "cateId": 1, "threadType": "GROUP"}, "note": "Gọi đúng tài khoản author_id."},
                ],
            },
            {
                "id": "users_acl_checkin_system",
                "title": "7. Tìm User, ACL, Điểm danh Web & Hệ thống",
                "summary": "Tìm người dùng theo tên không dấu, cấp quyền/miễn trừ Anti, cấu hình token sangdev.online (1 lần/ngày VN) và quản lý bật/tắt nhóm API.",
                "steps": [
                    {"title": "Đồng bộ bạn bè vào cache tìm tên", "op": "user.friends.sync", "d": {"author_id": "<ZALO_UID>"}, "note": "Gọi 1 lần để tìm user theo tên thật trong mọi nhóm."},
                    {"title": "Tìm kiếm người dùng theo tên không dấu", "op": "user.search", "d": {"author_id": "<ZALO_UID>", "q": "sang", "limit": 20}, "note": "Trả UID, tên, avatar, nhóm chung, webId và các cờ quyền."},
                    {"title": "Cấp quyền Admin / Chặn / Miễn trừ Anti", "op": "user.role.action", "d": {"author_id": "<ZALO_UID>", "uid": "<USER_UID>", "action": "add_admin", "compact": True}, "note": "Miễn trừ anti bằng group.acl.set ({author_id, uid, action:'grant', flag:'bypass'})."},
                    {"title": "Cấu hình Token Điểm danh Web (sangdev.online)", "op": "checkin.config.update", "d": {"enabled": True, "api_base": "https://sangdev.online", "auth_token": "<WEB_API_TOKEN>"}, "note": "Kiểm tra token bằng checkin.test ({web_id:1}). Giới hạn cứng 1 lần/ngày VN."},
                    {"title": "Bật/Tắt từng nhóm API WS", "op": "api.config.update", "d": {"group": "adv", "on": True}, "note": "Core ops luôn mở. Xem trạng thái bằng api.config.get."},
                    {"title": "Sức khoẻ hệ thống & Sync Turso", "op": "system.health", "d": {}, "note": "Đẩy ngay dữ liệu lên Turso bằng system.turso.sync ({action:'push'})."},
                ],
            },
        ],
        "architecture_notes": [
            "Cách ly tuyệt đối theo từng tài khoản Zalo: settings (Data-<uid>.json), ADV (adv_<uid>.json), ảnh nền (bg_<uid>.jpg), rep_react (<uid>), fping/stping (<uid>:<gid>), groups/members cache và WS client đều tách riêng (truyền author_id offline sẽ báo lỗi thay vì fallback sang acc khác).",
            "15 lá chắn Anti theo Box (13 list + antiBadWord + testMode) và 9 thông báo sự kiện (bao gồm chống thu hồi chat.undo) chỉ chạy trên Box đã bật lắng nghe (botOn=true).",
            "antiAdd là tính năng cấp tài khoản (bật/tắt qua features.toggle), luôn kiểm tra khi bot bị add vào nhóm mới (GroupEventType.JOIN) kể cả khi box đó chưa bật botOn.",
            "antiQR chỉ xoá khi giải mã ra payload QR thật (zxing-cpp / OpenCV detectAndDecode / pyzbar QRCODE), không bao giờ xoá ảnh thường/lưới/card.",
            "Điểm danh web (sangdev.online) giới hạn cứng 1 lần/ngày theo giờ Việt Nam (UTC+7) và tự đồng bộ lên Turso.",
        ],
        "groups": {k: list(v) for k, v in api_groups.items()},
        "core_ops": sorted(str(x) for x in core_ops),
        "ops": list(_OPS_CATALOG),
    }
