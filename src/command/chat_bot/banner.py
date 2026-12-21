import os
import re
import time
import requests
from PIL import Image
from app.core.index import *
from app.core.compat import *
def get_uid(this, data, userId):
    uids = extractUids(data) or []
    if uids:
        return uids[0]
    quote = getattr(data, "quote", None)
    if quote:
        ownerId = getattr(quote, "ownerId", None)
        if ownerId:
            return str(ownerId)
    return userId
def enhance_zalo_url(url):
    url = str(url or "").strip()
    if not url.startswith("http"):
        return url
    base = url.split("?")[0]
    enhanced = re.sub(r"/w\d+/", "/w0/", base)
    candidates = [
        enhanced + "?w=1920",
        base + "?w=1920",
        enhanced,
        url,
    ]
    return candidates[0]
def _safe_notice(this, text, userId, threadId, type, data=None, kind="warning"):
    color = "or" if kind == "warning" else "r"
    title = "CẢNH BÁO" if kind == "warning" else "LỖI"
    try:
        return this.replyMessageStyle(text, data, threadId, type, color=color, title=title, userId=userId)
    except Exception as e:
        print(f"[banner] _safe_notice: replyMessageStyle loi: {e}")
def handle_banner(this, message, data, userId, threadId, type):
    print(f"[banner] START userId={userId} threadId={threadId} type={type}")
    banner_path = None
    try:
        target_uid = get_uid(this, data, userId)
        print(f"[banner] target_uid={target_uid}")
        profile = {}
        try:
            info = this.fetchUserInfo(target_uid)
            if info is not None:
                if hasattr(info, "changed_profiles"):
                    profile = info.changed_profiles.get(str(target_uid), {}) or {}
                elif isinstance(info, dict):
                    profile = info.get(str(target_uid), {}) or {}
        except Exception as e:
            print(f"[banner] fetchUserInfo error: {e}")
            profile = {}
        if not isinstance(profile, dict):
            profile = {}
        print(f"[banner] profile keys={list(profile.keys())}")
        if not profile:
            return _safe_notice(this, this.t("Không lấy được thông tin người dùng."), userId, threadId, type, data=data, kind="failed")
        cover_url = profile.get("cover") or profile.get("coverUrl") or profile.get("bgavatar")
        print(f"[banner] cover_url(raw)={cover_url!r}")
        if not cover_url or not str(cover_url).strip().startswith("http"):
            return _safe_notice(this, this.t("Người này chưa có ảnh bìa (banner)."), userId, threadId, type, data=data, kind="warning")
        cover_url = enhance_zalo_url(str(cover_url).strip())
        print(f"[banner] cover_url(enhanced)={cover_url!r}")
        timestamp = int(time.time() * 1000)
        cache_dir = os.path.join(os.getcwd(), "assets", "cache")
        os.makedirs(cache_dir, exist_ok=True)
        banner_path = os.path.join(cache_dir, f"banner_{timestamp}.jpg")
        try:
            r = requests.get(cover_url, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code != 200:
                orig_url = str(profile.get("cover") or "")
                print(f"[banner] enhanced url status={r.status_code}, thu lai url goc={orig_url!r}")
                if orig_url and orig_url != cover_url:
                    r = requests.get(orig_url, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code != 200:
                print(f"[banner] download that bai, status={r.status_code}")
                return _safe_notice(this, this.t("Tải banner thất bại."), userId, threadId, type, data=data, kind="failed")
            with open(banner_path, "wb") as f:
                f.write(r.content)
        except Exception as e:
            print(f"[banner] download error: {e}")
            return _safe_notice(this, this.t("Tải banner thất bại."), userId, threadId, type, data=data, kind="failed")
        with Image.open(banner_path) as im:
            w, h = im.size
        upload_res = this._uploadImage(banner_path, threadId, type)
        print(f"[banner] upload_res={upload_res!r}")
        img_url = None
        if isinstance(upload_res, dict):
            img_url = upload_res.get("normalUrl") or upload_res.get("hdUrl")
        elif isinstance(upload_res, str) and upload_res.startswith("http"):
            img_url = upload_res
        print(f"[banner] img_url={img_url!r}")
        if img_url:
            send_res = this.sendCustomSticker(
                staticImgUrl=img_url,
                animationImgUrl=img_url,
                threadId=threadId,
                threadType=type,
                width=w,
                height=h,
            )
            print(f"[banner] sendCustomSticker result={send_res!r}")
        else:
            print("[banner] khong lay duoc img_url, thu fallback sendLocalImage")
            send_res = this.sendLocalImage(banner_path, threadId, type, width=w, height=h, message=None, ttl=0)
            print(f"[banner] fallback sendLocalImage result={send_res!r}")
    except Exception as e:
        import traceback
        print(f"[banner] EXCEPTION: {e}")
        traceback.print_exc()
        _safe_notice(this, this.t("Có lỗi xảy ra: {err}").format(err=e), userId, threadId, type, data=data, kind="failed")
    finally:
        if banner_path and os.path.exists(banner_path):
            try:
                os.remove(banner_path)
            except Exception:
                pass
dependencies = {
    "name": "banner",
    "permission": 0,
    "description": "Get full quality banner/cover photo",
    "cooldown": 5,
    "main": handle_banner,
}