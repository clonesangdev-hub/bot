from app.core.index import *
_HEADERS = {
    "Accept": "application/json",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36",
}
def oauth():
    return OAuth1("audiomack-web","bd8a07e9f23fbe9d808646b730f89b8e",nonce=''.join(random.choice(string.ascii_letters + string.digits) for _ in range(32)),timestamp=str(int(time.time())),signature_method="HMAC-SHA1")
def search_song(q):
    r = requests.get("https://api.audiomack.com/v1/search",params={"q": q,"show": "songs","limit": 10,"page": 1,"sort": "popular"},auth=oauth(),headers=_HEADERS,timeout=10)
    r.raise_for_status()
    out = []
    for i in r.json().get("results", []):
        if i.get("type") == "song" and not i.get("geo_restricted"):
            slug = i.get("url_slug") or ""
            artist_slug = (i.get("uploader") or {}).get("url_slug") or ""
            raw_link = (i.get("links") or {}).get("self")
            if not raw_link and slug and artist_slug:
                raw_link = f"https://audiomack.com/{artist_slug}/song/{slug}"
            out.append({
                "id": i.get("id"),
                "title": i.get("title"),
                "link": raw_link or "",
                "slug": slug,
                "artist_slug": artist_slug,
                "artist": i.get("artist"),
                "thumb": i.get("image"),
                "thumb2": (i.get("uploader") or {}).get("image"),
                "duration": i.get("duration"),
                "like": (i.get("stats") or {}).get("favorites-raw", 0),
                "listen": (i.get("stats") or {}).get("plays-raw", 0),
                "comment": (i.get("stats") or {}).get("comments", 0),
            })
    return out
def download(song):
    os.makedirs("./data/assets/cache", exist_ok=True)
    link = song.get("link") or ""
    if isinstance(link, str) and "song/" in link:
        section = link.split("song/", 1)[1]
    else:
        section = song.get("slug") or "search"
    r_play = requests.get(f"https://api.audiomack.com/v1/music/play/{song['id']}",params={"environment": "desktop-web","hq": "true","section": section},auth=oauth(),headers=_HEADERS,timeout=15)
    if r_play.status_code != 200:
        return None
    url = r_play.json().get("signedUrl")
    if not url:
        return None
    path = f"./data/assets/cache/{song['id']}.mp3"
    with requests.get(url, stream=True, headers=_HEADERS, timeout=30) as r:
        if r.status_code != 200:
            return None
        with open(path, "wb") as f:
            for c in r.iter_content(524288):
                if c:
                    f.write(c)
    return path if os.path.exists(path) and os.path.getsize(path) > 4096 else None