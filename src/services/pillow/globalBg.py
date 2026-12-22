from __future__ import annotations

import os
from collections import OrderedDict
from pathlib import Path
from typing import Optional, Tuple

import numpy as np
from PIL import Image, ImageChops, ImageFilter, ImageOps

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
GLOBAL_BG_PATH = str(_PROJECT_ROOT / "data" / "assets" / "global_bg.jpg")

_CACHE_MAX = 32
_BG_CACHE: "OrderedDict[tuple, Image.Image]" = OrderedDict()


def _safe_uid(uid: str) -> str:
    s = str(uid or "").strip()
    return "".join(ch for ch in s if ch.isalnum() or ch in ("_", "-"))[:64]


def bot_bg_file_path(uid: str) -> str:
    """Return target file path for a specific Zalo account's background image."""
    safe = _safe_uid(uid)
    if not safe:
        return GLOBAL_BG_PATH
    return str(_PROJECT_ROOT / "data" / "assets" / f"bg_{safe}.jpg")


def get_bot_bg_path(uid: str = "") -> str:
    """Return active background path for a specific Zalo account (fallback to global)."""
    safe = _safe_uid(uid)
    if safe:
        p = str(_PROJECT_ROOT / "data" / "assets" / f"bg_{safe}.jpg")
        if os.path.isfile(p):
            return p
    if os.path.isfile(GLOBAL_BG_PATH):
        return GLOBAL_BG_PATH
    return ""


def get_global_bg_path(uid: str = "") -> str:
    """Return active global background path (or account-specific if uid given) if exists."""
    return get_bot_bg_path(uid)


def clear_global_bg_cache() -> None:
    """Clear cached processed global background canvases."""
    _BG_CACHE.clear()


def make_global_bg_canvas(
    w: int,
    h: int,
    blur: int = 5,
    dark_alpha: int = 152,
    accent: Optional[Tuple[int, int, int]] = None,
    accent_alpha: int = 20,
    vignette: bool = True,
    bg_path: str = "",
    uid: str = "",
) -> Optional[Image.Image]:
    """Build a cover-cropped, softly blurred, dark-scrimmed RGBA canvas from global/account bg.

    Returns a copy of the cached RGBA Image, or None if no background file is available.
    """
    w = int(w)
    h = int(h)
    if w <= 0 or h <= 0:
        return None

    effective = str(bg_path) if (bg_path and os.path.isfile(str(bg_path))) else get_bot_bg_path(uid)
    if not effective:
        return None

    try:
        mtime = os.path.getmtime(effective)
    except OSError:
        return None

    accent_key = tuple(int(c) for c in accent[:3]) if accent else None
    key = (
        effective,
        mtime,
        w,
        h,
        int(blur),
        int(dark_alpha),
        accent_key,
        int(accent_alpha),
        bool(vignette),
    )

    cached = _BG_CACHE.get(key)
    if cached is not None:
        _BG_CACHE.move_to_end(key)
        return cached.copy()

    try:
        with Image.open(effective) as raw:
            photo = raw.convert("RGB")
        resample = Image.Resampling.BILINEAR if blur >= 3 else Image.Resampling.LANCZOS
        photo = ImageOps.fit(photo, (w, h), method=resample)
        if blur > 0:
            if blur >= 4:
                bw, bh = max(64, w // 2), max(64, h // 2)
                small = photo.resize((bw, bh), Image.Resampling.BILINEAR).filter(
                    ImageFilter.GaussianBlur(radius=max(1.0, blur / 2.0))
                )
                photo = small.resize((w, h), Image.Resampling.BILINEAR)
            else:
                photo = photo.filter(ImageFilter.GaussianBlur(radius=blur))

        canvas = photo.convert("RGBA")

        if dark_alpha > 0:
            scrim = Image.new("RGBA", (w, h), (8, 12, 24, max(0, min(255, int(dark_alpha)))))
            canvas.alpha_composite(scrim)

        if accent_key is not None and accent_alpha > 0:
            tint = Image.new(
                "RGBA",
                (w, h),
                (accent_key[0], accent_key[1], accent_key[2], max(0, min(255, int(accent_alpha)))),
            )
            canvas.alpha_composite(tint)

        if vignette:
            vw, vh = max(32, w // 4), max(32, h // 4)
            yy, xx = np.mgrid[0:vh, 0:vw].astype(np.float32)
            xn = xx / max(1.0, vw - 1.0) - 0.5
            yn = yy / max(1.0, vh - 1.0) - 0.5
            dist = np.sqrt((xn * 1.15) ** 2 + (yn * 1.15) ** 2)
            vig_s = np.clip(1.0 - np.maximum(0.0, dist - 0.25) * 0.45, 0.72, 1.0)
            vig_l = Image.fromarray((vig_s * 255.0).astype(np.uint8), mode="L").resize(
                (w, h), Image.Resampling.BILINEAR
            )
            vig_rgb = Image.merge("RGB", (vig_l, vig_l, vig_l))
            canvas = ImageChops.multiply(canvas.convert("RGB"), vig_rgb).convert("RGBA")

        _BG_CACHE[key] = canvas
        while len(_BG_CACHE) > _CACHE_MAX:
            _BG_CACHE.popitem(last=False)
        return canvas.copy()
    except Exception:
        return None
