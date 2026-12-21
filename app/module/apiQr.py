import requests
import time
import json
import base64
from PIL import Image
import io
import traceback
import uuid
import hashlib
import os
import qrcode

_LAST_QR_BYTES = None
_LAST_QR_B64 = None


def get_last_qr_bytes():
    return _LAST_QR_BYTES


def get_last_qr_b64():
    return _LAST_QR_B64


def clear_last_qr():
    global _LAST_QR_BYTES, _LAST_QR_B64
    _LAST_QR_BYTES = None
    _LAST_QR_B64 = None
def generate_zalo_uuid():
    user_agent = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    random_uuid = str(uuid.uuid4())
    md5_hash = hashlib.md5(user_agent.encode("utf-8")).hexdigest()
    zalo_uuid = f"{random_uuid}-{md5_hash}"
    return zalo_uuid
def init_session():
    sessions = requests.Session()
    header1 = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "sec-ch-ua": "\"Not-A.Brand\";v=\"99\", \"Chromium\";v=\"124\"",
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": "\"Linux\"",
        "origin": "https://chat.zalo.me",
        "sec-fetch-site": "same-site",
        "sec-fetch-mode": "cors",
        "sec-fetch-dest": "empty",
        "Accept-Encoding": "gzip",
        "referer": "https://chat.zalo.me/",
        "accept-language": "vi-VN,vi;q=0.9,fr-FR;q=0.8,fr;q=0.7,en-US;q=0.6,en;q=0.5",
    }
    payload = {
        "continue": "https://chat.zalo.me/",
        "v": "5.5.7"
    }
    try:
        sessions.get(
            "https://id.zalo.me/account?continue=https%3A%2F%2Fchat.zalo.me%2F",
            headers=header1,
            data=payload,
            timeout=15
        )
        sessions.post(
            "https://id.zalo.me/account/logininfo",
            headers=header1,
            data=payload,
            timeout=15
        )
    except Exception as e:
        print(f"[init_session] Lỗi: {e}")
    return sessions
def verify_client(sessions):
    veri_payload = {
        "type": "device",
        "continue": "https://zalo.me/pc",
        "v": "5.5.7"
    }
    headers = {
        "accept": "*/*",
        "accept-language": "vi,en-US;q=0.9,en;q=0.8,fr-FR;q=0.7,fr;q=0.6",
        "content-type": "application/x-www-form-urlencoded",
        "origin": "https://id.zalo.me",
        "priority": "u=1, i",
        "referer": "https://id.zalo.me/account?continue=https%3A%2F%2Fchat.zalo.me%2F",
        "sec-ch-ua": "\"Google Chrome\";v=\"135\", \"Not-A.Brand\";v=\"8\", \"Chromium\";v=\"135\"",
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": "\"Windows\"",
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36",
    }
    try:
        sessions.post(
            "https://id.zalo.me/account/verify-client",
            headers=headers,
            data=veri_payload,
            timeout=15
        )
    except Exception as e:
        print(f"[verify_client] Lỗi: {e}")
    return sessions
def generate_qr_with_b64(sessions):
    global _LAST_QR_BYTES, _LAST_QR_B64
    payload = {
        "continue": "https://zalo.me/pc",
        "v": "5.5.7"
    }
    headers = {
        "accept": "*/*",
        "accept-language": "vi,en-US;q=0.9,en;q=0.8,fr-FR;q=0.7,fr;q=0.6",
        "content-type": "application/x-www-form-urlencoded",
        "origin": "https://id.zalo.me",
        "priority": "u=1, i",
        "referer": "https://id.zalo.me/account?continue=https%3A%2F%2Fchat.zalo.me%2F",
        "sec-ch-ua": "\"Google Chrome\";v=\"135\", \"Not-A.Brand\";v=\"8\", \"Chromium\";v=\"135\"",
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": "\"Windows\"",
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36",
    }
    response = sessions.post(
        "https://id.zalo.me/account/authen/qr/generate",
        headers=headers,
        data=payload,
        timeout=20
    )
    raw = response.text.strip() if response.text else ""
    if not raw:
        print("[generate_qr_code] Response rỗng từ server")
        return None, sessions, None
    try:
        data = response.json()
    except Exception as e:
        print(f"[generate_qr_code] Không parse được JSON: {e} | raw: {raw[:200]}")
        return None, sessions, None
    qr_code = (data.get("data") or {}).get("image")
    if not qr_code:
        print("[generate_qr_code] Không có ảnh QR trong response")
        return None, sessions, None
    if qr_code.startswith("data:image/"):
        qr_data_uri = qr_code
        b64_part = qr_code.split(",", 1)[1]
    else:
        b64_part = qr_code
        qr_data_uri = f"data:image/png;base64,{b64_part}"
    qr_code_bytes = base64.b64decode(b64_part)
    _LAST_QR_BYTES = qr_code_bytes
    _LAST_QR_B64 = qr_data_uri
    if os.environ.get("WRITE_QR_FILE") == "1":
        try:
            os.makedirs("data/assets/cache/image", exist_ok=True)
            with open("data/assets/cache/image/qr_code.png", "wb") as f:
                f.write(qr_code_bytes)
            with open("qr_code.png", "wb") as f:
                f.write(qr_code_bytes)
        except Exception:
            pass
    code = data["data"]["code"]
    print(f"[generate_qr_code] QR Code tạo thành công: {code}")
    return code, sessions, qr_data_uri


def generate_qr_code(sessions):
    code, sessions, _ = generate_qr_with_b64(sessions)
    return code, sessions


def render_qr_ascii(image_source) -> str:
    """Convert a Zalo QR PNG (bytes or path) into a compact Unicode half-block QR using pure Pillow."""
    if not image_source:
        return ""
    if isinstance(image_source, (bytes, bytearray)):
        ctx = Image.open(io.BytesIO(image_source))
    else:
        ctx = Image.open(image_source)
    with ctx as im:
        gray = im.convert("L")
        width, height = gray.size
        px = gray.load()

    dark_rows = []
    min_x, max_x = width, -1
    min_y, max_y = height, -1
    for y in range(height):
        row = [px[x, y] < 170 for x in range(width)]
        if any(row):
            if y < min_y:
                min_y = y
            if y > max_y:
                max_y = y
            for x, val in enumerate(row):
                if val:
                    if x < min_x:
                        min_x = x
                    if x > max_x:
                        max_x = x
                    break
            for x in range(width - 1, -1, -1):
                if row[x]:
                    if x > max_x:
                        max_x = x
                    break
        dark_rows.append(row)

    if max_x < min_x or max_y < min_y:
        return ""
    w = max_x - min_x + 1
    h = max_y - min_y + 1
    if w < 21 or h < 21:
        return ""

    finder = [
        [1, 1, 1, 1, 1, 1, 1],
        [1, 0, 0, 0, 0, 0, 1],
        [1, 0, 1, 1, 1, 0, 1],
        [1, 0, 1, 1, 1, 0, 1],
        [1, 0, 1, 1, 1, 0, 1],
        [1, 0, 0, 0, 0, 0, 1],
        [1, 1, 1, 1, 1, 1, 1],
    ]

    def _finder_score(grid, ox, oy):
        s = 0
        for fy in range(7):
            for fx in range(7):
                if (1 if grid[oy + fy][ox + fx] else 0) == finder[fy][fx]:
                    s += 1
        return s

    best_score = -1
    best_grid = None
    for n in range(21, 58, 4):
        step_x = w / n
        step_y = h / n
        grid = []
        for gy in range(n):
            py = min(height - 1, int(round(min_y + (gy + 0.5) * step_y)))
            drow = dark_rows[py]
            row = []
            for gx in range(n):
                px_x = min(width - 1, int(round(min_x + (gx + 0.5) * step_x)))
                row.append(drow[px_x])
            grid.append(row)
        score = (
            _finder_score(grid, 0, 0)
            + _finder_score(grid, n - 7, 0)
            + _finder_score(grid, 0, n - 7)
        )
        if score > best_score:
            best_score = score
            best_grid = grid

    if best_grid is None:
        return ""
    n = len(best_grid)
    for oy, ox in ((0, 0), (0, n - 7), (n - 7, 0)):
        for fy in range(7):
            for fx in range(7):
                best_grid[oy + fy][ox + fx] = bool(finder[fy][fx])

    pad = 2
    size = n + pad * 2
    # Invert for dark terminals: white module = solid light block, dark module = space.
    white = [[True] * size for _ in range(size)]
    for y in range(n):
        for x in range(n):
            white[y + pad][x + pad] = not best_grid[y][x]

    lines = []
    for r in range(0, size, 2):
        top = white[r]
        bot = white[r + 1] if (r + 1) < size else [True] * size
        chars = []
        for c in range(size):
            t, b = top[c], bot[c]
            if t and b:
                chars.append("█")
            elif t and not b:
                chars.append("▀")
            elif not t and b:
                chars.append("▄")
            else:
                chars.append(" ")
        lines.append("".join(chars))
    return "\n".join(lines)
def check_session(sessions):
    headers = {
        "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
        "accept-language": "vi-VN,vi;q=0.9,fr-FR;q=0.8,fr;q=0.7,en-US;q=0.6,en;q=0.5",
        "priority": "u=0, i",
        "sec-ch-ua": "\"Chromium\";v=\"130\", \"Google Chrome\";v=\"130\", \"Not?A_Brand\";v=\"99\"",
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": "\"Windows\"",
        "sec-fetch-dest": "document",
        "sec-fetch-mode": "navigate",
        "sec-fetch-site": "same-origin",
        "upgrade-insecure-requests": "1",
        "Referer": "https://id.zalo.me/account?continue=https%3A%2F%2Fchat.zalo.me%2F",
        "Referrer-Policy": "strict-origin-when-cross-origin",
    }
    try:
        cookies = sessions.cookies
        response = sessions.get(
            "https://id.zalo.me/account/checksession?continue=https%3A%2F%2Fchat.zalo.me%2Findex.html",
            headers=headers,
            cookies=cookies,
            timeout=15,
        )
        print(f"[check_session] final_url={response.url}")
        print(f"[check_session] redirect_chain={[r.url for r in response.history]}")
        print(f"[check_session] all_cookie_names={[c.name for c in sessions.cookies]}")
        print(f"[check_session] body_head={response.text[:300]!r}")
        return response
    except Exception as e:
        print(f"[check_session] Lỗi: {e}")
        return None
def get_user_info(sessions):
    headers = {
        "accept": "*/*",
        "accept-language": "vi-VN,vi;q=0.9,fr-FR;q=0.8,fr;q=0.7,en-US;q=0.6,en;q=0.5",
        "priority": "u=1, i",
        "sec-ch-ua": "\"Chromium\";v=\"130\", \"Google Chrome\";v=\"130\", \"Not?A_Brand\";v=\"99\"",
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": "\"Windows\"",
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "Referer": "https://chat.zalo.me/",
        "Referrer-Policy": "strict-origin-when-cross-origin",
    }
    try:
        response = sessions.get(
            "https://jr.chat.zalo.me/jr/userinfo",
            headers=headers,
            timeout=15
        )
        raw = response.text.strip() if response.text else ""
        print(f"[get_user_info] status={response.status_code} raw={raw[:500]!r}")
        if not raw:
            print("[get_user_info] Response rỗng — có thể cookie phiên chưa đủ quyền gọi endpoint này.")
            return None
        parsed = response.json()
        print(f"[get_user_info] parsed keys: {list(parsed.keys()) if isinstance(parsed, dict) else type(parsed)}")
        if isinstance(parsed, dict):
            if "data" in parsed and isinstance(parsed.get("data"), dict):
                data = parsed["data"]
                if "info" in data and isinstance(data.get("info"), dict):
                    return data["info"]
                return data
        return parsed
    except Exception as e:
        print(f"[get_user_info] Lỗi: {e}")
        return None
def extract_uid_from_cookies(sessions, cookies_snapshot=None) -> str:
    try:
        all_cookies = (
            cookies_snapshot if cookies_snapshot is not None
            else {c.name: c.value for c in sessions.cookies}
        )
        def _uid_from_dotted(value):
            if not value or not isinstance(value, str):
                return None
            parts = value.split(".")
            if len(parts) >= 2:
                cand = parts[1]
                if cand.isdigit() and len(cand) > 5:
                    return cand
            return None
        uid = _uid_from_dotted(all_cookies.get("zpsid"))
        if uid:
            print(f"[extract_uid_from_cookies] Found UID from zpsid: {uid}")
            return uid
        uid = _uid_from_dotted(all_cookies.get("zpw_sek"))
        if uid:
            print(f"[extract_uid_from_cookies] Found UID from zpw_sek: {uid}")
            return uid
        for cookie_name, cookie_value in all_cookies.items():
            if cookie_name.startswith("nl_"):
                try:
                    import base64
                    decoded = base64.b64decode(cookie_value).decode('utf-8', errors='ignore')
                    if decoded and len(decoded) > 0:
                        print(f"[extract_uid_from_cookies] {cookie_name} decoded: {decoded[:100]}")
                except:
                    pass
        print(f"[extract_uid_from_cookies] ⚠️  Could not extract UID from cookies")
        print(f"[extract_uid_from_cookies] Available cookies: {list(all_cookies.keys())}")
        return None
    except Exception as e:
        print(f"[extract_uid_from_cookies] Lỗi: {e}")
        return None
def _safe_json(response, label=""):
    try:
        raw = response.text.strip() if response and response.text else ""
        if not raw:
            return None
        return response.json()
    except Exception as e:
        print(f"[{label}] Không parse được JSON: {e}")
        return None
def _sleep_poll_floor(started_at: float, min_poll_sec: float = 2.0, stop_event=None) -> bool:
    rem = min_poll_sec - (time.time() - started_at)
    while rem > 0:
        if stop_event is not None and stop_event.is_set():
            return True
        step = min(0.25, rem)
        time.sleep(step)
        rem -= step
    return bool(stop_event is not None and stop_event.is_set())


def waiting_scan(code, sessions, max_wait=120, stop_event=None):
    check_payload = {
        "code": code,
        "continue": "https://chat.zalo.me/",
        "v": "5.5.7"
    }
    headers = {
        "accept": "*/*",
        "accept-language": "vi,en-US;q=0.9,en;q=0.8,fr-FR;q=0.7,fr;q=0.6",
        "content-type": "application/x-www-form-urlencoded",
        "origin": "https://id.zalo.me",
        "priority": "u=1, i",
        "referer": "https://id.zalo.me/account?continue=https%3A%2F%2Fchat.zalo.me%2F",
        "sec-ch-ua": "\"Google Chrome\";v=\"135\", \"Not-A.Brand\";v=\"8\", \"Chromium\";v=\"135\"",
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": "\"Windows\"",
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36",
    }
    print("[waiting_scan] Đang chờ quét QR code...")
    deadline = time.time() + max_wait
    while time.time() < deadline:
        if stop_event is not None and stop_event.is_set():
            return False
        t0 = time.time()
        try:
            remaining = deadline - t0
            req_timeout = min(10, max(3, remaining))
            response = sessions.post(
                "https://id.zalo.me/account/authen/qr/waiting-scan",
                headers=headers,
                data=check_payload,
                timeout=req_timeout
            )
            status_data = _safe_json(response, "waiting_scan")
            if status_data is None:
                if _sleep_poll_floor(t0, 2.0, stop_event):
                    return False
                continue
            error_code = status_data.get("error_code", -1)
            if error_code == 0:
                print("[waiting_scan] Đã quét QR code thành công!")
                return True
            elif error_code == 1:
                if _sleep_poll_floor(t0, 2.0, stop_event):
                    return False
                continue
            else:
                msg = status_data.get("error_message", "unknown")
                print(f"[waiting_scan] QR hết hạn hoặc lỗi (code={error_code}): {msg}")
                return False
        except requests.exceptions.Timeout:
            continue
        except Exception as e:
            print(f"[waiting_scan] Lỗi kết nối: {e}")
            if _sleep_poll_floor(t0, 3.0, stop_event):
                return False
    print("[waiting_scan] Hết thời gian chờ quét QR")
    return False
def waiting_confirm(code, sessions, max_wait=60, stop_event=None):
    confirm_payload = {
        "code": code,
        "gToken": "",
        "gAction": "CONFIRM_QR",
        "continue": "https://chat.zalo.me/index.html",
        "v": "5.5.7",
    }
    headers = {
        "accept": "*/*",
        "accept-language": "vi,en-US;q=0.9,en;q=0.8,fr-FR;q=0.7,fr;q=0.6",
        "content-type": "application/x-www-form-urlencoded",
        "origin": "https://id.zalo.me",
        "priority": "u=1, i",
        "referer": "https://id.zalo.me/account?continue=https%3A%2F%2Fchat.zalo.me%2F",
        "sec-ch-ua": "\"Google Chrome\";v=\"135\", \"Not-A.Brand\";v=\"8\", \"Chromium\";v=\"135\"",
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": "\"Windows\"",
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36",
    }
    print("[waiting_confirm] Đang chờ xác nhận trên điện thoại...")
    deadline = time.time() + max_wait
    while time.time() < deadline:
        if stop_event is not None and stop_event.is_set():
            return None
        t0 = time.time()
        try:
            remaining = deadline - t0
            req_timeout = min(10, max(3, remaining))
            response = sessions.post(
                "https://id.zalo.me/account/authen/qr/waiting-confirm",
                headers=headers,
                data=confirm_payload,
                timeout=req_timeout
            )
            status_data = _safe_json(response, "waiting_confirm")
            if status_data is None:
                if _sleep_poll_floor(t0, 2.0, stop_event):
                    return None
                continue
            error_code = status_data.get("error_code", -1)
            if error_code == 0:
                print("[waiting_confirm] Xác nhận đăng nhập thành công!")
                all_cookies = {c.name: c.value for c in sessions.cookies}
                print(f"[waiting_confirm] Cookie keys received: {list(all_cookies.keys())}")
                zpw_sek_val = all_cookies.get("zpw_sek")
                if not zpw_sek_val:
                    try:
                        check_session(sessions)
                        all_cookies = {c.name: c.value for c in sessions.cookies}
                        zpw_sek_val = all_cookies.get("zpw_sek")
                    except Exception as ce:
                        print(f"[waiting_confirm] checksession lỗi: {ce}")
                if zpw_sek_val:
                    imei = generate_zalo_uuid()
                    print("[waiting_confirm] Lấy zpw_sek thành công!")
                    uid = extract_uid_from_cookies(sessions, cookies_snapshot=all_cookies)
                    if uid:
                        print(f"[waiting_confirm] ✅ UID extracted from cookie snapshot: {uid}")
                    display_name = None
                    try:
                        user_info = get_user_info(sessions)
                        if user_info:
                            if not uid:
                                uid = (
                                    user_info.get("userId")
                                    or user_info.get("uid")
                                    or user_info.get("user_id")
                                    or user_info.get("id")
                                    or None
                                )
                                if uid:
                                    uid = str(uid)
                            display_name = (
                                user_info.get("name")
                                or user_info.get("displayName")
                                or user_info.get("display_name")
                                or user_info.get("zaloName")
                                or user_info.get("fullName")
                                or ""
                            )
                            if uid:
                                print(f"[waiting_confirm] ✅ User: {display_name} ({uid})")
                            else:
                                print(f"[waiting_confirm] ⚠️  User info retrieved but NO UID field found")
                                print(f"[waiting_confirm] Available keys: {list(user_info.keys())}")
                                print(f"[waiting_confirm] Attempting to extract UID from cookies (post-userinfo)...")
                                uid = extract_uid_from_cookies(sessions)
                                if uid:
                                    print(f"[waiting_confirm] ✅ UID extracted from cookies: {uid}")
                                else:
                                    print(f"[waiting_confirm] ❌ Could not extract UID from cookies either")
                        else:
                            print("[waiting_confirm] ⚠️  get_user_info() returned None")
                            if not uid:
                                print("[waiting_confirm] Attempting to extract UID from cookies...")
                                uid = extract_uid_from_cookies(sessions)
                                if uid:
                                    print(f"[waiting_confirm] ✅ UID extracted from cookies: {uid}")
                    except Exception as ue:
                        print(f"[waiting_confirm] ❌ Error getting user info: {ue}")
                        import traceback
                        traceback.print_exc()
                        if not uid:
                            try:
                                uid = extract_uid_from_cookies(sessions, cookies_snapshot=all_cookies)
                                if uid:
                                    print(f"[waiting_confirm] ✅ UID extracted from cookies (fallback): {uid}")
                            except:
                                pass
                    return {
                        "imei":    imei,
                        "cookie":  {"zpw_sek": zpw_sek_val},
                        "cookies": all_cookies,
                        "uid":     uid,
                        "name":    display_name,
                        "active":  False,
                    }
                print(f"[waiting_confirm] Không tìm thấy zpw_sek trong cookies: {list(all_cookies.keys())}")
                return {
                    "imei":    None,
                    "cookie":  {},
                    "cookies": all_cookies,
                    "uid":     None,
                    "name":    None,
                    "active":  False,
                }
            else:
                if _sleep_poll_floor(t0, 2.0, stop_event):
                    return None
                continue
        except requests.exceptions.Timeout:
            continue
        except Exception as e:
            print(f"[waiting_confirm] Lỗi kết nối: {e}")
            if _sleep_poll_floor(t0, 3.0, stop_event):
                return None
    print("[waiting_confirm] Hết thời gian chờ xác nhận")
    return None
def authenticate_zalo():
    sessions = init_session()
    if not sessions:
        return None
    sessions = verify_client(sessions)
    result = generate_qr_code(sessions)
    if not result or not result[0]:
        print("Không tạo được QR code")
        return None
    code, sessions = result
    scanned = waiting_scan(code, sessions)
    if not scanned:
        print("Đăng nhập thất bại (không quét QR)")
        return None
    data = waiting_confirm(code, sessions)
    if data:
        print("Xác thực thành công")
        print(data)
        user_info = get_user_info(sessions)
        if user_info:
            print(f"Thông tin người dùng: {user_info}")
        return sessions
    return None
if __name__ == "__main__":
    authenticate_zalo()