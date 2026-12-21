from app.core.index import *
BASE_API = "https://api-v2.soundcloud.com"
BASE_WEB = "https://soundcloud.com"
CACHE_DIR = "./data/assets/cache"
os.makedirs(CACHE_DIR, exist_ok=True)
_client_id = None
def _h():
    return {"User-Agent": "Mozilla/5.0",'Authorization': 'OAuth 2-304104-1536374940-zbkU5uUKw1B9H',"Referer": BASE_WEB}
def _cid_ok(cid):
    try:
        return requests.get(f"{BASE_API}/search/tracks", params={"q": "test", "client_id": cid, "limit": 1}, headers=_h(), timeout=5).status_code == 200
    except:
        return False
def _cid():
    global _client_id
    if _client_id:
        return _client_id
    fb = "vjvE4M9RytEg9W09NH1ge2VyrZPUSKo5"
    if _cid_ok(fb):
        _client_id = fb
        return fb
    s = requests.get(BASE_WEB, headers=_h(), timeout=10).text
    for t in BeautifulSoup(s, "html.parser").find_all("script", crossorigin=True)[::-1]:
        src = t.get("src")
        if not src:
            continue
        m = re.search(r'client_id:"(.*?)"', requests.get(src, headers=_h(), timeout=10).text)
        if m:
            _client_id = m.group(1)
            return _client_id
    raise RuntimeError
def _resolve(link):
    return requests.get(f"{BASE_API}/resolve", params={"url": link, "client_id": _cid()}, headers=_h(), timeout=10).json()
def search_song(q, limit=10):
    r = requests.get(f"{BASE_API}/search/tracks", params={"q": q, "client_id": _cid(), "limit": limit}, headers=_h(), timeout=10).json()
    return [{
        "id": t["id"],
        "title": t["title"],
        "link": t["permalink_url"],
        "artist": t["user"]["username"],
        "thumb": (t.get("artwork_url") or "").replace("-large", "-t500x500"),
        "thumb2": (t["user"].get("avatar_url") or "").replace("-large", "-t500x500"),
        "duration": t.get("duration", 0) // 1000,
        "like": t.get("likes_count", 0),
        "listen": t.get("playback_count", 0),
        "comment": t.get("comment_count", 0),
    } for t in r.get("collection", [])]
def download(song):
    from urllib.parse import urljoin
    fn_base = re.sub(r'[<>:"/\\|?*]', "_", f"{song['id']}_{song['title']}")[:100]
    p = os.path.join(CACHE_DIR, fn_base + ".mp3")
    transcodings = []
    try:
        transcodings = _resolve(song["link"]).get("media", {}).get("transcodings", []) or []
    except Exception:
        transcodings = []

    # 1. Prefer progressive stream
    for t in transcodings:
        fmt = t.get("format") or {}
        if fmt.get("protocol") == "progressive":
            try:
                u = requests.get(t["url"], params={"client_id": _cid()}, headers=_h(), timeout=10).json().get("url")
                if not u:
                    continue
                with requests.get(u, stream=True, timeout=30) as r, open(p, "wb") as f:
                    for c in r.iter_content(524288):
                        if c:
                            f.write(c)
                if os.path.exists(p) and os.path.getsize(p) > 4096:
                    return p
            except Exception:
                pass

    # 2. HLS MP3 playlist (audio/mpegurl or audio/mpeg)
    for t in transcodings:
        fmt = t.get("format") or {}
        mime = str(fmt.get("mime_type") or "").lower()
        if fmt.get("protocol") == "hls" and "mpeg" in mime:
            try:
                m3u8_url = requests.get(t["url"], params={"client_id": _cid()}, headers=_h(), timeout=10).json().get("url")
                if not m3u8_url:
                    continue
                pl_text = requests.get(m3u8_url, headers=_h(), timeout=15).text
                seg_urls = [
                    urljoin(m3u8_url, line.strip())
                    for line in pl_text.splitlines()
                    if line.strip() and not line.strip().startswith("#")
                ]
                if not seg_urls:
                    continue
                with open(p, "wb") as f:
                    for seg_u in seg_urls:
                        sr = requests.get(seg_u, headers=_h(), timeout=20)
                        if sr.status_code != 200:
                            raise RuntimeError(f"HLS segment HTTP {sr.status_code}")
                        f.write(sr.content)
                if os.path.exists(p) and os.path.getsize(p) > 4096:
                    return p
            except Exception:
                try:
                    if os.path.exists(p):
                        os.remove(p)
                except Exception:
                    pass

    # 3. yt-dlp fallback
    try:
        import yt_dlp
        out_tpl = os.path.join(CACHE_DIR, fn_base + ".%(ext)s")
        ydl_opts = {
            "format": "bestaudio[ext=mp3]/bestaudio[ext=m4a]/bestaudio/best",
            "outtmpl": out_tpl,
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(song["link"], download=True)
            dl_path = ydl.prepare_filename(info)
            if os.path.exists(dl_path) and os.path.getsize(dl_path) > 4096:
                return dl_path
    except Exception:
        pass
    return None