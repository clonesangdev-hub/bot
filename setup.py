import os
import re
import sys
import json
import platform
import subprocess
from datetime import datetime
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REQUIREMENTS_PATH = os.path.join(BASE_DIR, "requirements.txt")
MAIN_PATH = os.path.join(BASE_DIR, "main.py")
LOGIN_DB_PATH = os.path.join(BASE_DIR, "data", "config", "login.json")
IS_TERMUX = os.path.exists("/data/data/com.termux/files/usr")
PYTHON = sys.executable or "python3"
RESET = "\x1b[0m"
BOLD = "\x1b[1m"
RAINBOW_7 = [
    (255, 0, 86),
    (255, 111, 0),
    (255, 214, 0),
    (0, 214, 120),
    (0, 173, 238),
    (95, 90, 255),
    (200, 60, 255),
]
def _load_login_db():
    if not os.path.exists(LOGIN_DB_PATH):
        return {"data": []}
    try:
        with open(LOGIN_DB_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict) or not isinstance(data.get("data"), list):
            return {"data": []}
        return data
    except Exception:
        return {"data": []}
def _save_login_db(data):
    os.makedirs(os.path.dirname(LOGIN_DB_PATH), exist_ok=True)
    text = json.dumps(data, indent=4, ensure_ascii=False)
    json.loads(text)
    with open(LOGIN_DB_PATH, "w", encoding="utf-8") as f:
        f.write(text)
_ZPW_KV_RE = re.compile(r'zpw_sek["\']?\s*:\s*["\']([^"\']+)["\']', re.IGNORECASE)
def parse_cookie_input(raw):
    """Chấp nhận mọi kiểu dán: token trần, cả cục JSON ({"zpw_sek": "..."}),
    mảng cookie kiểu DevTools ([{"name":...,"value":...}]), hoặc chuỗi
    "a=1; b=2". Không cần tự đóng ngoặc/tự bỏ dấu ngoặc kép — hàm tự lo."""
    if raw is None:
        return {}
    text = str(raw).strip()
    if not text:
        return {}
    if len(text) >= 2 and text[0] == text[-1] and text[0] in ("\"", "'"):
        inner = text[1:-1].strip()
        if inner:
            text = inner
    m = _ZPW_KV_RE.search(text)
    if m:
        token = m.group(1).strip()
        if token:
            try:
                candidate = text if text.startswith("{") else "{" + text + "}"
                parsed = json.loads(candidate)
                if isinstance(parsed, dict) and parsed.get("zpw_sek"):
                    return {k: v for k, v in parsed.items() if isinstance(v, str)}
            except Exception:
                pass
            return {"zpw_sek": token}
    def _dig_for_zpw(obj):
        if isinstance(obj, dict):
            if "zpw_sek" in obj and isinstance(obj.get("zpw_sek"), str) and obj.get("zpw_sek"):
                return obj
            for v in obj.values():
                found = _dig_for_zpw(v)
                if found:
                    return found
        elif isinstance(obj, list):
            for it in obj:
                found = _dig_for_zpw(it)
                if found:
                    return found
        return None
    if text[:1] in ("{", "["):
        try:
            parsed = json.loads(text)
        except Exception:
            parsed = None
        if parsed is not None:
            if isinstance(parsed, list) and parsed and isinstance(parsed[0], dict) and "name" in parsed[0]:
                cookies = {}
                for it in parsed:
                    name = it.get("name")
                    value = it.get("value")
                    if name and value is not None:
                        cookies[name] = value
                if "zpw_sek" in cookies:
                    return cookies
            found = _dig_for_zpw(parsed)
            if found:
                return {k: v for k, v in found.items() if isinstance(v, str)}
    if "=" in text and ("; " in text or ";" in text or (text.count("=") >= 1 and " " not in text.split("=")[0])):
        try:
            cookies = {}
            for part in text.split(";"):
                part = part.strip()
                if not part or "=" not in part:
                    continue
                k, v = part.split("=", 1)
                k, v = k.strip(), v.strip()
                if k:
                    cookies[k] = v
            if "zpw_sek" in cookies:
                return cookies
        except Exception:
            pass
    return {"zpw_sek": text}
def manual_login_entry():
    clear()
    banner()
    print()
    print(gradient_text("[*] Nhập tay Cookies & IMEI"))
    print()
    db = _load_login_db()
    items = db["data"]
    if items:
        print(gradient_text("  Các tài khoản đã lưu:"))
        for it in items:
            main_tag = " (chính)" if it.get("is_main_bot") else ""
            st = "BẬT" if it.get("status") else "tắt"
            print(f"    - {it.get('username') or it.get('imei')}{main_tag}  [{st}]")
        print()
    imei = input(">> Nhập IMEI: ").strip()
    zpw_sek_raw = input(">> Nhập Cookies \"zpw_sek\" (dán trần hoặc dán cả cục JSON đều được, khỏi cần tự đóng ngoặc): ").strip()
    if not imei or not zpw_sek_raw:
        print(gradient_text("\n[!] Thiếu IMEI hoặc Cookies — đã huỷ."))
        pause()
        return
    cookies_parsed = parse_cookie_input(zpw_sek_raw)
    zpw_sek = cookies_parsed.get("zpw_sek", "")
    if not zpw_sek:
        print(gradient_text("\n[!] Không đọc được zpw_sek hợp lệ từ dữ liệu vừa dán — đã huỷ."))
        pause()
        return
    username = input(">> Tên hiển thị (Enter để bỏ qua): ").strip() or None
    prefix = input(">> Tiền tố lệnh / prefix (Enter = giữ ','): ").strip() or ","
    existing = next((it for it in items if it.get("imei") == imei), None)
    is_main_default = "y" if not items or existing and existing.get("is_main_bot") else "n"
    ask_main = input(f">> Đặt làm bot CHÍNH? (y/n, Enter = {is_main_default}): ").strip().lower() or is_main_default
    is_main_bot = ask_main == "y"
    entry = {
        "username": username,
        "author_id": existing.get("author_id") if existing else None,
        "imei": imei,
        "prefix": prefix,
        "session_cookies": cookies_parsed,
        "is_main_bot": is_main_bot,
        "status": True,
        "het_han": existing.get("het_han") if existing else None,
        "updated_at": datetime.now().isoformat(),
        "private_prefix": prefix,
        "group_prefix": prefix,
    }
    if is_main_bot:
        for it in items:
            it["is_main_bot"] = False
    if existing:
        items[items.index(existing)] = entry
    else:
        items.append(entry)
    try:
        _save_login_db(db)
    except Exception as e:
        print(gradient_text(f"\n[LỖI] Không lưu được: {e}"))
        pause()
        return
    print()
    print(gradient_text(f"[OK] Đã lưu tài khoản vào {LOGIN_DB_PATH}"))
    pause()
def _lerp(a, b, t):
    return a + (b - a) * t
def _color_at(t):
    n = len(RAINBOW_7)
    pos = t * (n - 1)
    i = min(int(pos), n - 2)
    local_t = pos - i
    r1, g1, b1 = RAINBOW_7[i]
    r2, g2, b2 = RAINBOW_7[i + 1]
    r = int(_lerp(r1, r2, local_t))
    g = int(_lerp(g1, g2, local_t))
    b = int(_lerp(b1, b2, local_t))
    return r, g, b
def gradient_text(text, bold=True):
    n = max(len(text) - 1, 1)
    out = []
    for idx, ch in enumerate(text):
        if ch == " ":
            out.append(" ")
            continue
        r, g, b = _color_at(idx / n)
        prefix = BOLD if bold else ""
        out.append(f"{prefix}\x1b[38;2;{r};{g};{b}m{ch}{RESET}")
    return "".join(out)
def gradient_line(char, width):
    return gradient_text(char * width, bold=False)
def clear():
    os.system("cls" if os.name == "nt" else "clear")
def pause():
    input(gradient_text(">> Nhấn Enter để quay lại menu", bold=False) + ": ")
def banner():
    width = 62
    print(gradient_line("═", width))
    print(gradient_text("ZALO BOT SETUP".center(width)))
    print(gradient_text("by Đức Tiến (Binz)".center(width), bold=False))
    print(gradient_line("═", width))
def print_menu():
    clear()
    banner()
    env = "Termux" if IS_TERMUX else platform.system()
    print()
    print(f"  {gradient_text('Môi trường')}: {env}   |   {gradient_text('Python')}: {platform.python_version()}")
    print()
    items = [
        ("1", "Cài đặt TẤT CẢ thư viện cần thiết để chạy bot"),
        ("2", "Thông tin hệ thống"),
        ("3", "Nhập tay Cookies & IMEI"),
        ("4", "Chạy bot (python main.py)"),
        ("0", "Thoát"),
    ]
    for num, text in items:
        print(f"  {gradient_text(num, bold=True)}. {text}")
    print()
MODULE_MAP = {
    "PIL": "pillow",
    "cv2": "opencv-python",
    "Crypto": "pycryptodome",
    "jwt": "pyjwt",
    "jose": "python-jose",
    "bs4": "beautifulsoup4",
    "yaml": "pyyaml",
    "dotenv": "python-dotenv",
    "flask_cors": "flask-cors",
    "flask_restful": "flask-restful",
    "flask_socketio": "flask-socketio",
    "websocket": "websocket-client",
    "ffmpeg": "ffmpeg-python",
    "sklearn": "scikit-learn",
    "telegram": "python-telegram-bot",
    "telebot": "pyTelegramBotAPI",
    "MySQLdb": "mysqlclient",
    "psycopg2": "psycopg2-binary",
    "moviepy": "moviepy",
    "imageio": "imageio",
    "googlesearch": "googlesearch-python",
    "dns": "dnspython",
    "speedtest": "speedtest-cli",
    "qrcode": "qrcode[pil]",
    "attr": "attrs",
    "pyzbar": "pyzbar",
    "pytesseract": "pytesseract",
    "speech_recognition": "SpeechRecognition",
    "edge_tts": "edge-tts",
    "gtts": "gTTS",
    "pydub": "pydub",
    "curl_cffi": "curl_cffi",
    "httpx": "httpx",
    "openai": "openai",
    "google": "google-genai",
    "pillow_jxl": "pillow-jxl-plugin",
    "jxlpy": "jxlpy",
    "zlapi": "zlapi",
    "fbchat": "fbchat",
    "dns": "dnspython",
    "psutil": "psutil",
    "pygments": "Pygments",
}
def _parse_requirements(path):
    pkgs = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.split("#", 1)[0].strip()
            if line:
                pkgs.append(line)
    return pkgs
def _pip_install_one(pkg, extra_args=None):
    cmd = [PYTHON, "-m", "pip", "install", pkg, "--upgrade", "--quiet", "--disable-pip-version-check"] + (extra_args or [])
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        if result.returncode == 0:
            return True, ""
        return False, (result.stderr or result.stdout or "").strip()[-800:]
    except subprocess.TimeoutExpired:
        return False, "quá thời gian chờ (timeout 600s)"
    except Exception as e:
        return False, str(e)
def install_requirements():
    clear()
    banner()
    print()
    print(gradient_text("[*] Cài đặt tất cả thư viện cần thiết cho bot..."))
    print()
    if not os.path.exists(REQUIREMENTS_PATH):
        print(f"[LỖI] Không tìm thấy {REQUIREMENTS_PATH}")
        pause()
        return
    if IS_TERMUX:
        print(gradient_text("[*] Phát hiện Termux — cài các gói hệ thống cần thiết trước (pkg)..."))
        pkg_list = ["python", "python-pip", "clang", "libjpeg-turbo", "libcrypt", "rust", "ffmpeg", "git"]
        try:
            subprocess.run(["pkg", "install", "-y"] + pkg_list, check=False,
                            capture_output=True, text=True)
        except FileNotFoundError:
            print("[CẢNH BÁO] Không tìm thấy lệnh 'pkg' — bỏ qua bước cài gói hệ thống.")
    else:
        subprocess.run([PYTHON, "-m", "pip", "install", "--upgrade", "pip", "--quiet",
                         "--disable-pip-version-check"], check=False,
                        capture_output=True, text=True)
    packages = _parse_requirements(REQUIREMENTS_PATH)
    total = len(packages)
    print()
    print(gradient_text(f"[*] {total} module sẽ hơi lâu, bạn chờ chút nha..."))
    print()
    ok_list, fail_list = [], []
    break_sys_args = ["--break-system-packages"] if IS_TERMUX else []
    for i, pkg in enumerate(packages, 1):
        tag = gradient_text(f"[{i}/{total}]", bold=True)
        print(f"{tag} {pkg} ... ", end="", flush=True)
        ok, err = _pip_install_one(pkg)
        if not ok and ("externally-managed-environment" in err or "break-system-packages" in err or IS_TERMUX):
            ok, err = _pip_install_one(pkg, extra_args=break_sys_args)
        if ok:
            print(gradient_text("OK", bold=True))
            ok_list.append(pkg)
        else:
            print("\x1b[91mLỖI\x1b[0m")
            fail_list.append((pkg, err))
    print()
    print(gradient_line("─", 62))
    print(gradient_text(f"[*] Hoàn tất: {len(ok_list)}/{total} gói cài thành công."))
    if fail_list:
        print()
        print("\x1b[91m[!] Các gói bị lỗi (cài thủ công từng gói này để xem log đầy đủ):\x1b[0m")
        for pkg, err in fail_list:
            print(f"  - {pkg}")
            if err:
                last_line = err.strip().splitlines()[-1] if err.strip() else ""
                if last_line:
                    print(f"      {last_line}")
    else:
        print(gradient_text("[OK] Đã cài đặt xong tất cả thư viện cần thiết!"))
    pause()
def system_info():
    clear()
    banner()
    print()
    print(gradient_text("[*] Thông tin hệ thống"))
    print()
    print(f"  Hệ điều hành : {platform.platform()}")
    print(f"  Môi trường   : {'Termux (Android)' if IS_TERMUX else platform.system()}")
    print(f"  Python       : {sys.version.split()[0]}  ({PYTHON})")
    print(f"  Thư mục bot  : {BASE_DIR}")
    print()
    print(gradient_text("  Kiểm tra thư viện chính:"))
    check_libs = ["Crypto", "aiohttp", "requests", "PIL", "cv2", "numpy", "flask", "bs4", "qrcode", "emoji", "munch", "yt_dlp"]
    for lib in check_libs:
        try:
            __import__(lib)
            print(f"    {gradient_text('✅')} {lib}")
        except Exception:
            pkg = MODULE_MAP.get(lib, lib)
            print(f"    ❌ {lib} (chưa cài — pip install {pkg})")
    pause()
def run_bot():
    clear()
    banner()
    print()
    print(gradient_text("[*] Đang khởi chạy bot (python main.py)..."))
    print(gradient_text("[*] Nếu chưa đăng nhập, main.py sẽ tự hỏi quét QR."))
    print()
    if not os.path.exists(MAIN_PATH):
        print(f"[LỖI] Không tìm thấy {MAIN_PATH}")
        pause()
        return
    os.chdir(BASE_DIR)
    os.execv(PYTHON, [PYTHON, MAIN_PATH])
def main():
    while True:
        print_menu()
        choice = input(gradient_text("Chọn mục", bold=True) + ": ").strip()
        if choice == "1":
            install_requirements()
        elif choice == "2":
            system_info()
        elif choice == "3":
            manual_login_entry()
        elif choice == "4":
            run_bot()
        elif choice == "0":
            clear()
            print(gradient_text("Tạm biệt!"))
            break
        else:
            print(gradient_text("\n[!] Lựa chọn không hợp lệ."))
            pause()
if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(gradient_text("\n\nĐã huỷ setup!"))
        sys.exit(0)