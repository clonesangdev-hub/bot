import os
import json
import time
import shutil
import asyncio
import logging
import threading
import aiohttp
GITHUB_USER = "your-github-username"
GITHUB_REPO = "thkd-assets"
GITHUB_BRANCH = "main"
CDN_BASE = f"https://cdn.jsdelivr.net/gh/{GITHUB_USER}/{GITHUB_REPO}@{GITHUB_BRANCH}"
ASSETS_JSON_URL = f"{CDN_BASE}/assets.json"
CACHE_DIR = "assets_cache"
CACHE_CATEGORIES = ["heroes", "pets", "items", "backgrounds", "effects", "icons"]
VERSION_FILE = os.path.join(CACHE_DIR, "_version.json")
MANIFEST_CACHE_FILE = os.path.join(CACHE_DIR, "_assets.json")
DEFAULT_ASSET = {
    "heroes": "heroes/default.gif",
    "pets": "pets/default.gif",
    "items": "items/default.gif",
    "backgrounds": "backgrounds/default.png",
    "effects": "effects/default.gif",
    "icons": "icons/default.png",
}
MAX_RETRIES = 3
RETRY_DELAY = 1.5
DOWNLOAD_TIMEOUT = 20
MAX_CONCURRENT_DOWNLOADS = 8
logger = logging.getLogger("thkd.assets")
if not logger.handlers:
    _h = logging.StreamHandler()
    _h.setFormatter(logging.Formatter("[%(asctime)s] [THKD-ASSET] %(levelname)s: %(message)s", "%H:%M:%S"))
    logger.addHandler(_h)
    logger.setLevel(logging.INFO)
def _ensure_dirs():
    os.makedirs(CACHE_DIR, exist_ok=True)
    for cat in CACHE_CATEGORIES:
        os.makedirs(os.path.join(CACHE_DIR, cat), exist_ok=True)
class AssetManager:
    def __init__(self):
        _ensure_dirs()
        self.manifest = {}
        self.remote_version = None
        self.local_version = self._read_local_version()
        cached = self._load_cached_manifest()
        if cached:
            self.manifest = cached
        self._session = None
        self._dl_lock = asyncio.Lock() if _has_loop() else None
    async def _get_session(self):
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=DOWNLOAD_TIMEOUT)
            self._session = aiohttp.ClientSession(timeout=timeout)
        return self._session
    async def close(self):
        if self._session and not self._session.closed:
            await self._session.close()
    def _read_local_version(self):
        if os.path.exists(VERSION_FILE):
            try:
                with open(VERSION_FILE, "r", encoding="utf-8") as f:
                    return json.load(f).get("version")
            except Exception as e:
                logger.warning(f"Không đọc được _version.json: {e}")
        return None
    def _write_local_version(self, version):
        try:
            with open(VERSION_FILE, "w", encoding="utf-8") as f:
                json.dump(
                    {"version": version, "updated_at": time.strftime("%Y-%m-%d %H:%M:%S")},
                    f, ensure_ascii=False, indent=2,
                )
            self.local_version = version
        except Exception as e:
            logger.error(f"Không ghi được _version.json: {e}")
    def _load_cached_manifest(self):
        if os.path.exists(MANIFEST_CACHE_FILE):
            try:
                with open(MANIFEST_CACHE_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Không đọc được manifest cache: {e}")
        return None
    def _save_manifest_cache(self, manifest):
        try:
            with open(MANIFEST_CACHE_FILE, "w", encoding="utf-8") as f:
                json.dump(manifest, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"Không lưu được manifest cache: {e}")
    async def check_version(self):
        session = await self._get_session()
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                async with session.get(ASSETS_JSON_URL) as resp:
                    if resp.status != 200:
                        raise RuntimeError(f"HTTP {resp.status}")
                    manifest = await resp.json(content_type=None)
                remote_version = manifest.get("version")
                changed = remote_version != self.local_version
                self.manifest = manifest
                self.remote_version = remote_version
                self._save_manifest_cache(manifest)
                logger.info(
                    f"assets.json OK — version remote={remote_version} local={self.local_version} "
                    f"({'CÓ bản mới' if changed else 'đã mới nhất'})"
                )
                return manifest, changed
            except Exception as e:
                logger.warning(f"check_version lần {attempt}/{MAX_RETRIES} lỗi: {e}")
                if attempt < MAX_RETRIES:
                    await asyncio.sleep(RETRY_DELAY * attempt)
        logger.error("Không tải được assets.json sau nhiều lần thử — dùng manifest cache cũ (nếu có).")
        cached = self._load_cached_manifest()
        if cached:
            self.manifest = cached
            self.remote_version = cached.get("version")
        return cached, False
    async def download_asset(self, category, key, rel_path):
        local_path = os.path.join(CACHE_DIR, category, os.path.basename(rel_path))
        tmp_path = local_path + ".part"
        url = f"{CDN_BASE}/{rel_path}"
        session = await self._get_session()
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                async with session.get(url) as resp:
                    if resp.status != 200:
                        raise RuntimeError(f"HTTP {resp.status}")
                    data = await resp.read()
                os.makedirs(os.path.dirname(local_path), exist_ok=True)
                with open(tmp_path, "wb") as f:
                    f.write(data)
                os.replace(tmp_path, local_path)
                logger.info(f"✅ {category}/{key} — {len(data)/1024:.1f} KB")
                return True
            except Exception as e:
                logger.warning(f"❌ {category}/{key} lần {attempt}/{MAX_RETRIES} lỗi: {e}")
                if os.path.exists(tmp_path):
                    try:
                        os.remove(tmp_path)
                    except OSError:
                        pass
                if attempt < MAX_RETRIES:
                    await asyncio.sleep(RETRY_DELAY * attempt)
        logger.error(f"🛑 Bỏ cuộc {category}/{key} sau {MAX_RETRIES} lần — get_asset() sẽ trả về default.")
        return False
    async def download_missing(self, categories=None, progress_cb=None):
        if not self.manifest:
            await self.check_version()
        if not self.manifest:
            logger.error("Không có manifest — bỏ qua download_missing().")
            return
        cats = categories or [c for c in CACHE_CATEGORIES if c in self.manifest]
        todo = []
        for cat in cats:
            for key, rel_path in self.manifest.get(cat, {}).items():
                local_path = os.path.join(CACHE_DIR, cat, os.path.basename(rel_path))
                if not os.path.exists(local_path):
                    todo.append((cat, key, rel_path))
        total = len(todo)
        if total == 0:
            logger.info("Cache đã đủ — không cần tải thêm asset nào.")
            return
        logger.info(f"Cần tải {total} asset còn thiếu (song song tối đa {MAX_CONCURRENT_DOWNLOADS})...")
        sem = asyncio.Semaphore(MAX_CONCURRENT_DOWNLOADS)
        done_n = {"n": 0}
        async def _one(cat, key, rel_path):
            async with sem:
                ok = await self.download_asset(cat, key, rel_path)
                done_n["n"] += 1
                if progress_cb:
                    try:
                        progress_cb(done_n["n"], total)
                    except Exception:
                        pass
                return ok
        results = await asyncio.gather(*[_one(*t) for t in todo])
        ok_n = sum(1 for r in results if r)
        logger.info(f"Hoàn tất: {ok_n}/{total} asset tải thành công.")
    async def update_assets(self, progress_cb=None):
        manifest, changed = await self.check_version()
        if not manifest:
            logger.warning(
                "Không có manifest (mạng lỗi & chưa từng cache) — "
                "game sẽ chạy bằng fallback mặc định cho tới lần start sau."
            )
            return
        await self.download_missing(progress_cb=progress_cb)
        if changed and self.remote_version:
            self._write_local_version(self.remote_version)
    def get_asset(self, category, key):
        entries = (self.manifest or {}).get(category, {})
        rel_path = entries.get(key)
        if rel_path:
            local_path = os.path.join(CACHE_DIR, category, os.path.basename(rel_path))
            if os.path.exists(local_path):
                return local_path
            logger.warning(f"{category}/{key} chưa có trong cache (chưa tải xong?) — dùng default.")
        default_rel = DEFAULT_ASSET.get(category)
        if default_rel:
            default_path = os.path.join(CACHE_DIR, category, os.path.basename(default_rel))
            if os.path.exists(default_path):
                return default_path
        return None
    def clear_cache(self, category=None):
        if category:
            path = os.path.join(CACHE_DIR, category)
            if os.path.exists(path):
                shutil.rmtree(path)
            os.makedirs(path, exist_ok=True)
            logger.info(f"Đã xoá cache '{category}'.")
        else:
            if os.path.exists(CACHE_DIR):
                shutil.rmtree(CACHE_DIR)
            _ensure_dirs()
            self.local_version = None
            self.manifest = {}
            logger.info("Đã xoá sạch assets_cache/.")
def _has_loop():
    try:
        asyncio.get_running_loop()
        return True
    except RuntimeError:
        return False
_manager_instance = None
_manager_lock = threading.Lock()
def get_manager():
    global _manager_instance
    if _manager_instance is None:
        with _manager_lock:
            if _manager_instance is None:
                _manager_instance = AssetManager()
    return _manager_instance
async def bootstrap_assets(progress_cb=None):
    mgr = get_manager()
    await mgr.update_assets(progress_cb=progress_cb)
    return mgr
def bootstrap_assets_sync(progress_cb=None):
    if _has_loop():
        result = {}
        def _runner():
            result["value"] = asyncio.run(bootstrap_assets(progress_cb=progress_cb))
        th = threading.Thread(target=_runner, daemon=True)
        th.start()
        th.join()
        return result.get("value")
    return asyncio.run(bootstrap_assets(progress_cb=progress_cb))
def run_coro_blocking(coro):
    if _has_loop():
        result = {}
        def _runner():
            result["value"] = asyncio.run(coro)
        th = threading.Thread(target=_runner, daemon=True)
        th.start()
        th.join()
        return result.get("value")
    return asyncio.run(coro)