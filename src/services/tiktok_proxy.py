import os
import re
import json
import time
import random
import urllib.parse
import threading
import httpx
import requests
import urllib3
urllib3.disable_warnings()
CACHE_DIR = "data/assets/cache/tiktok"
PROXY_CACHE_FILE = os.path.join(CACHE_DIR, "proxies.json")
PROXY_TXT_FILE = os.path.join(CACHE_DIR, "proxy.txt")
VN_SUBNETS = [
    (113, 160, 191),
    (171, 224, 255),
    (14, 160, 240),
    (27, 68, 79),
    (118, 68, 71),
    (103, 1, 254),
    (123, 16, 31),
    (222, 252, 255),
]
GLOBAL_SUBNETS = [
    (104, 16, 31),
    (172, 64, 71),
    (198, 41, 128),
    (8, 8, 8),
    (1, 1, 1),
]
def generate_fake_ip(vietnam_only=True):
    subnets = VN_SUBNETS if vietnam_only else (VN_SUBNETS + GLOBAL_SUBNETS)
    sub = random.choice(subnets)
    o1 = sub[0]
    o2 = random.randint(sub[1], sub[2]) if len(sub) > 2 else sub[1]
    o3 = random.randint(1, 254)
    o4 = random.randint(1, 254)
    return f"{o1}.{o2}.{o3}.{o4}"
def get_fake_headers(extra=None):
    fake_ip = generate_fake_ip()
    user_agents = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Mobile/15E148 Safari/604.1",
        "Mozilla/5.0 (Linux; Android 14; SM-S928B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.6422.165 Mobile Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    ]
    headers = {
        "User-Agent": random.choice(user_agents),
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
        "X-Forwarded-For": fake_ip,
        "Client-IP": fake_ip,
        "X-Real-IP": fake_ip,
        "CF-Connecting-IP": fake_ip,
        "True-Client-IP": fake_ip,
        "X-Client-IP": fake_ip,
        "X-Cluster-Client-IP": fake_ip,
    }
    if extra and isinstance(extra, dict):
        headers.update(extra)
    return headers
class TikTokProxyManager:
    def __init__(self):
        self.proxies = []
        self.working_proxies = []
        self.last_fetch = 0
        self.fetch_interval = 600
        self.lock = threading.Lock()
        self._load_cached_proxies()
    def _load_cached_proxies(self):
        try:
            if os.path.exists(PROXY_CACHE_FILE):
                with open(PROXY_CACHE_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.working_proxies = data.get("working", [])
                    self.proxies = data.get("all", [])
                    self.last_fetch = data.get("last_fetch", 0)
        except Exception:
            pass
    def _save_cached_proxies(self):
        try:
            os.makedirs(CACHE_DIR, exist_ok=True)
            with open(PROXY_CACHE_FILE, "w", encoding="utf-8") as f:
                json.dump({
                    "working": self.working_proxies[:50],
                    "all": self.proxies[:200],
                    "last_fetch": self.last_fetch
                }, f)
        except Exception:
            pass
    def get_custom_proxy(self):
        for env_var in ["TIKTOK_PROXY", "ALL_PROXY", "HTTPS_PROXY", "HTTP_PROXY"]:
            val = os.environ.get(env_var)
            if val and val.strip():
                return val.strip()
        if os.path.exists(PROXY_TXT_FILE):
            try:
                with open(PROXY_TXT_FILE, "r", encoding="utf-8") as f:
                    lines = [l.strip() for l in f if l.strip() and not l.startswith("#")]
                    if lines:
                        return random.choice(lines)
            except Exception:
                pass
        return None
    def fetch_public_proxies(self):
        custom = self.get_custom_proxy()
        if custom:
            return [custom]
        now = time.time()
        if self.proxies and (now - self.last_fetch < self.fetch_interval):
            return self.proxies
        sources = [
            "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=http&timeout=3000&country=all&ssl=all&anonymity=all",
            "https://raw.githubusercontent.com/TheSpeedX/SOCKS-List/master/http.txt",
            "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt",
            "https://raw.githubusercontent.com/clarketm/proxy-list/master/proxy-list-raw.txt",
        ]
        found = []
        for src in sources:
            try:
                r = httpx.get(src, timeout=6)
                if r.status_code == 200:
                    for line in r.text.splitlines():
                        line = line.strip()
                        if line and ":" in line and line not in found:
                            found.append(line)
            except Exception:
                continue
        with self.lock:
            if found:
                self.proxies = found
                self.last_fetch = now
                self._save_cached_proxies()
        return self.proxies
    def get_proxy(self):
        custom = self.get_custom_proxy()
        if custom:
            return custom if custom.startswith("http") else f"http://{custom}"
        if self.working_proxies:
            p = random.choice(self.working_proxies)
            return p if p.startswith("http") else f"http://{p}"
        all_p = self.fetch_public_proxies()
        if all_p:
            p = random.choice(all_p[:100])
            return p if p.startswith("http") else f"http://{p}"
        return None
    def mark_working(self, proxy_str):
        if not proxy_str:
            return
        clean = proxy_str.replace("http://", "").replace("https://", "").replace("socks5://", "")
        with self.lock:
            if clean not in self.working_proxies:
                self.working_proxies.insert(0, clean)
                self.working_proxies = self.working_proxies[:50]
                self._save_cached_proxies()
    def mark_failed(self, proxy_str):
        if not proxy_str:
            return
        clean = proxy_str.replace("http://", "").replace("https://", "").replace("socks5://", "")
        with self.lock:
            if clean in self.working_proxies:
                self.working_proxies.remove(clean)
                self._save_cached_proxies()
_PROXY_MGR = TikTokProxyManager()
WEB_PROXIES = [
    lambda u: f"https://api.codetabs.com/v1/proxy?quest={urllib.parse.quote(u)}",
    lambda u: f"https://api.allorigins.win/raw?url={urllib.parse.quote(u)}",
    lambda u: f"https://corsproxy.io/?url={urllib.parse.quote(u)}",
    lambda u: f"https://thingproxy.freeboard.io/fetch/{u}",
]
def fetch_via_web_proxy(target_url, timeout=12):
    for builder in WEB_PROXIES:
        try:
            p_url = builder(target_url)
            with httpx.Client(timeout=timeout, verify=False, follow_redirects=True, headers=get_fake_headers()) as c:
                r = c.get(p_url)
                if r.status_code == 200 and r.text and (r.text.startswith("{") or r.text.startswith("[")):
                    try:
                        return r.json()
                    except Exception:
                        pass
        except Exception:
            continue
    return None
def make_http_request(method, url, data=None, params=None, headers=None, timeout=15, try_proxies=True):
    req_headers = get_fake_headers(headers)
    try:
        with httpx.Client(timeout=timeout, verify=False, follow_redirects=True, headers=req_headers) as c:
            if method.upper() == "POST":
                r = c.post(url, data=data, params=params)
            else:
                r = c.get(url, params=params)
            if r.status_code == 200 and (r.text.startswith("{") or r.text.startswith("[")):
                return r.json()
    except Exception:
        pass
    if method.upper() == "GET":
        target = url
        if params:
            target = f"{url}?{urllib.parse.urlencode(params)}"
        cloud_res = fetch_via_web_proxy(target, timeout=timeout)
        if cloud_res:
            return cloud_res
    if try_proxies:
        for _ in range(4):
            proxy = _PROXY_MGR.get_proxy()
            if not proxy:
                break
            try:
                with httpx.Client(proxy=proxy, timeout=timeout, verify=False, follow_redirects=True, headers=get_fake_headers(headers)) as c:
                    if method.upper() == "POST":
                        r = c.post(url, data=data, params=params)
                    else:
                        r = c.get(url, params=params)
                    if r.status_code == 200 and (r.text.startswith("{") or r.text.startswith("[")):
                        _PROXY_MGR.mark_working(proxy)
                        return r.json()
                    else:
                        _PROXY_MGR.mark_failed(proxy)
            except Exception:
                _PROXY_MGR.mark_failed(proxy)
                continue
    return None