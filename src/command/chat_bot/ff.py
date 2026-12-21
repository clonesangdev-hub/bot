from app.core.index import *
import requests
import time
des = {
    'version': "3.1.0",
    'credits': "taipham + hoang thanh tung",
    'description': "Tra tên nick / pet / rank / like Free Fire bằng UID - API vercel + retry + fallback servers",
    'category': "Tiện Ích",
}
API_BASE = "https://freefire-api-six.vercel.app"
API_ENDPOINT = f"{API_BASE}/get_player_personal_show"
FF_SERVERS = ["ind", "sg", "vn", "id", "th", "my", "br", "na", "eu", "me", "bd", "tw", "ru"]
MAX_RETRIES = 3
RETRY_DELAY = 0.8
REQUEST_TIMEOUT = 15
def _make_request(url, params, timeout=8, retries=2):
    for attempt in range(retries):
        try:
            resp = requests.get(url, params=params, timeout=timeout)
            if resp.status_code == 200:
                try:
                    return resp.json(), 200
                except Exception:
                    return None, 200
            if resp.status_code in (400, 404, 401, 403):
                return None, resp.status_code
            if resp.status_code >= 500:
                if attempt < retries - 1:
                    time.sleep(0.5)
                    continue
                return None, resp.status_code
        except (requests.Timeout, requests.ConnectionError, requests.RequestException):
            if attempt < retries - 1:
                time.sleep(0.5)
            continue
        except Exception:
            return None, 0
    return None, 0
def _safe_get(data, *keys):
    current = data
    for key in keys:
        if isinstance(current, dict):
            current = current.get(key)
        else:
            return None
    return current if current not in (None, "") else None
def _parse_api_response(api_data):
    if not isinstance(api_data, dict):
        return None
    basic = api_data.get("basicinfo")
    if not basic or not basic.get("nickname"):
        return None
    clan = api_data.get("clanbasicinfo", {})
    clan_name = clan.get("clanname") if clan else None
    pet = api_data.get("petinfo", {})
    pet_name = None
    pet_level = 0
    if pet and pet.get("id"):
        pet_name = f"ID: {pet['id']}"
        pet_level = pet.get("level", 0)
    result = {
        "nickname": basic.get("nickname", "-"),
        "level": basic.get("level"),
        "exp": basic.get("exp"),
        "liked": basic.get("liked"),
        "rank": basic.get("rank"),
        "rankingpoints": basic.get("rankingpoints"),
        "csrank": basic.get("csrank"),
        "csrankingpoints": basic.get("csrankingpoints"),
        "clan_name": clan_name,
        "pet_name": pet_name,
        "pet_level": pet_level,
        "created_at": basic.get("createat"),
        "last_login": basic.get("lastloginat"),
    }
    return result
def _fetch_from_server(uid, server):
    params = {"server": server, "uid": uid}
    data, status = _make_request(API_ENDPOINT, params, timeout=8)
    if not data:
        return None, status
    result = _parse_api_response(data)
    return result, status
def _fetch_ff_info(uid, server=None):
    if server:
        server = server.lower()
        if server in FF_SERVERS:
            servers_to_try = [server] + [s for s in FF_SERVERS if s != server]
        else:
            servers_to_try = FF_SERVERS
    else:
        servers_to_try = FF_SERVERS
    err_5xx = 0
    for svr in servers_to_try:
        try:
            info, status = _fetch_from_server(uid, svr)
            if info:
                return info, svr, "API Vercel"
            if status >= 500:
                err_5xx += 1
                if err_5xx >= 2:
                    return None, None, "server_down"
            else:
                err_5xx = 0
        except Exception:
            pass
    return None, None, None
def ffidCommand(self, message, data, userId, threadId, type):
    raw = (getattr(message, "text", "") or "").strip()
    parts = raw.split()
    args = parts[1:]
    if not args:
        self.replyMessageStyle(
            f"TRA THÔNG TIN FREE FIRE\n\n"
            f"Cú pháp: {getattr(self, 'prefix', '.')}ffid <uid> [server]\n\n"
            f"Servers hỗ trợ:\n"
            f"{', '.join(FF_SERVERS)}\n\n"
            f"Nếu không tìm thấy: thử server khác, kiểm tra lại UID, thử lại sau vài giây.",
            data, threadId, type, color="yl", title="WARNING", userId=userId
        )
        return
    uid = args[0]
    server = args[1].lower() if len(args) > 1 else None
    if not uid.isdigit():
        self.sendError(
            f"UID không hợp lệ! UID phải là số.\n"
            f"Cú pháp: {getattr(self, 'prefix', '.')}ffid <uid> [server]\n"
            f"Server hỗ trợ: {', '.join(FF_SERVERS)}",
            threadId, type, data
        )
        return
    if len(uid) < 9 or len(uid) > 12:
        self.sendError(
            f"UID không hợp lệ: {uid}\n"
            f"UID Free Fire thường có 10-11 chữ số.\n"
            f"Cú pháp: {getattr(self, 'prefix', '.')}ffid <uid> [server]",
            threadId, type, data
        )
        return
    processing_msg = f"⏳ **Đang tra UID {uid}**"
    if server:
        processing_msg += f" (server: {server.upper()})"
    processing_msg += "...\n\n🔄 Thử lấy dữ liệu từ API..."
    self.replyMessage(Message(text=processing_msg), data, threadId, type)
    info, found_server, source = _fetch_ff_info(uid, server)
    if source == "server_down":
        self.sendError(
            "⚠️ Máy chủ API Free Fire bên thứ 3 hiện đang lỗi/bảo trì (HTTP 500), vui lòng thử lại sau.",
            threadId, type, data
        )
        return
    if not info:
        error_msg = f"Không tìm thấy thông tin cho UID `{uid}`"
        if server:
            error_msg += f" (server: {server.upper()})"
        error_msg += "\n\n"
        error_msg += "Khả năng:\n"
        error_msg += "  • UID sai hoặc không tồn tại\n"
        error_msg += "  • Server không đúng\n"
        error_msg += "  • API đang bảo trì/sập\n\n"
        error_msg += f"Cú pháp: {getattr(self, 'prefix', '.')}ffid {uid} <server>\n"
        error_msg += f"Servers hỗ trợ: {', '.join(FF_SERVERS)}"
        self.sendError(error_msg, threadId, type, data)
        return
    pet_line = ""
    if info.get("pet_name"):
        pet_line = f"🐾 Pet: {info['pet_name']} (Lv.{info.get('pet_level', 0)})\n"
    clan_line = ""
    if info.get("clan_name"):
        clan_line = f"🏰 Guild: {info['clan_name']}\n"
    level_display = str(info.get("level")) if info.get("level") is not None else "-"
    exp_display = str(info.get("exp")) if info.get("exp") is not None else "-"
    rank_display = str(info.get("rank")) if info.get("rank") else "-"
    ranking_points_display = str(info.get("rankingpoints")) if info.get("rankingpoints") is not None else "-"
    liked_display = str(info.get("liked")) if info.get("liked") is not None else "-"
    csrank_display = str(info.get("csrank")) if info.get("csrank") else "-"
    csrankingpoints_display = str(info.get("csrankingpoints")) if info.get("csrankingpoints") is not None else "-"
    msg = (
        f"🎮 THÔNG TIN TÀI KHOẢN FREE FIRE\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"👤 Nickname: {info.get('nickname', '-')}\n"
        f"🆔 UID: {uid}\n"
        f"🌍 Server: {found_server.upper() if found_server else 'N/A'}\n"
        f"📊 Level: {level_display}  |  ⭐ EXP: {exp_display}\n"
        f"{pet_line}{clan_line}"
        f"🏆 Rank Sinh Tồn: {rank_display} ({ranking_points_display} điểm)\n"
        f"🎯 Rank Tử Chiến: {csrank_display} ({csrankingpoints_display} điểm)\n"
        f"👍 Lượt thích: {liked_display}\n"
        f"📡 Nguồn dữ liệu: {source}"
    )
    self.replyMessage(Message(text=msg), data, threadId, type)
dependencies = {
    "name":        "ffid",
    "permission":  0,
    "cooldown":    3,
    "description": "Tra thông tin tài khoản Free Fire bằng UID",
    "alias":       ["ff"],
    "main":        ffidCommand,
}