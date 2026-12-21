from app.core.index import *
import requests
import threading
from bs4 import BeautifulSoup
PETROLIMEX_URL = "https://webgia.com/gia-xang-dau/petrolimex/"
REQUEST_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    )
}
FALLBACK_LINES = [
    "🔹 Xăng RON 95-III: 21.000đ",
    "🔹 Xăng E5 RON 92: 19.850đ",
    "🔹 Dầu Diesel 0,05S: 18.500đ",
]
def _fetch_gia_xang() -> list:
    res = requests.get(PETROLIMEX_URL, headers=REQUEST_HEADERS, timeout=15)
    res.raise_for_status()
    res.encoding = "utf-8"
    soup = BeautifulSoup(res.text, "html.parser")
    table = None
    for tbl in soup.find_all("table"):
        txt = tbl.get_text(" ", strip=True).upper()
        if any(k in txt for k in ("RON", "DIESEL", "DẦU")):
            table = tbl
            break
    if not table:
        raise Exception("Không tìm thấy bảng dữ liệu")
    lines = []
    for row in table.find_all("tr"):
        cols = row.find_all(["th", "td"])
        if len(cols) < 2:
            continue
        name = cols[0].get_text(" ", strip=True)
        nu = name.upper()
        if nu in ("SẢN PHẨM", "MẶT HÀNG"):
            continue
        if any(x in nu for x in ("RON", "XĂNG", "DIESEL", "DO ", "DẦU")):
            v1 = cols[1].get_text(" ", strip=True)
            if len(cols) >= 3:
                v2 = cols[2].get_text(" ", strip=True)
                lines.append(f"🔹 {name}: {v1}đ (Vùng 2: {v2}đ)")
            else:
                lines.append(f"🔹 {name}: {v1}đ")
        if len(lines) >= 6:
            break
    if not lines:
        raise Exception("Không đọc được dòng giá nào")
    return lines
def GiaXangCommand(self, message, data, userId, threadId, type):
    self.sendReaction(data, "⛽", threadId, type, 100000000)
    def process():
        try:
            lines = _fetch_gia_xang()
            body = (
                "──────────────────\n"
                + "\n".join(lines)
                + "\n──────────────────\n"
                "🕒 Dữ liệu cập nhật từ Petrolimex"
            )
            self.replyMessageStyle(
                body, data, threadId, type,
                color="gr", title="GIÁ XĂNG DẦU HÔM NAY", userId=userId,
            )
        except Exception as e:
            logger.errorw(f"[GIAXANG] Lỗi lấy giá xăng: {e}")
            fallback = (
                "⚠️ Không thể kết nối máy chủ Petrolimex.\n"
                "Giá tham khảo vùng 1:\n" + "\n".join(FALLBACK_LINES)
            )
            self.replyMessageStyle(
                fallback, data, threadId, type,
                color="yl", title="GIÁ XĂNG DẦU (DỰ PHÒNG)", userId=userId,
            )
    threading.Thread(target=process, daemon=True).start()
dependencies = {
    "name":        "giaxang",
    "permission":  PermissionLevel.USER.value,
    "cooldown":    5,
    "description": "Xem giá xăng dầu hôm nay (nguồn Petrolimex)",
    "alias":       ["xang"],
    "main":        GiaXangCommand,
}