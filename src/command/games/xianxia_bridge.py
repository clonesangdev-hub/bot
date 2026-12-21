import os
import sys
import importlib
_BRIDGE_DIR = os.path.dirname(os.path.abspath(__file__))
if _BRIDGE_DIR not in sys.path:
    sys.path.insert(0, _BRIDGE_DIR)
_xx_config = importlib.import_module("xianxia_render.config")
_xx_render_nb = importlib.import_module("xianxia_render.render_ngocbai")
_fmt_short = importlib.import_module("xianxia_render.utils").format_number_short
DAO_THEME_MAP = {
    "chinh": "chinh", "chính đạo": "chinh",
    "ma": "ma", "ma đạo": "ma",
    "trung lập": "tien", "trunglap": "tien",
    "nho": "phat", "nho đạo": "phat",
    "quy": "quy", "quỷ đạo": "quy",
    "yeu": "yeu", "yêu đạo": "yeu", "yêu": "yeu",
    "lo": "tien", "lọ đạo": "tien", "lọ": "tien",
}
_DAO_THEME_MAP_KEYS_BY_LEN = sorted(DAO_THEME_MAP, key=len, reverse=True)
def _resolve_dao_key(dao_tam_text):
    n = (dao_tam_text or "").strip().lower()
    if n in DAO_THEME_MAP:
        return DAO_THEME_MAP[n]
    for key in _DAO_THEME_MAP_KEYS_BY_LEN:
        if key in n:
            return DAO_THEME_MAP[key]
    return "ma"
def _find_stat(stats, *labels):
    labels_up = {l.upper() for l in labels}
    for s in (stats or []):
        if str(s.get("label", "")).upper() in labels_up:
            return s.get("value")
    return None
def _stable_id_from_uid(card_data):
    uid = card_data.get("uid") or card_data.get("id")
    if uid:
        return str(uid)
    name = card_data.get("name", "player")
    return str(abs(hash(name)))[:19].ljust(13, "0")
def card_data_to_player(card_data):
    stats = card_data.get("stats", [])
    combat_val = _find_stat(stats, "LỰC CHIẾN") or "0"
    atk_val = _find_stat(stats, "CÔNG KÍCH", "ATK") or "0"
    def_val = _find_stat(stats, "PHÁP PHÒNG", "DEF") or "0"
    speed_val = _find_stat(stats, "THẦN TỐC", "SPEED") or "0"
    crit_val = _find_stat(stats, "BẠO KÍCH", "CRIT") or "0%"
    dodge_val = _find_stat(stats, "NÉ TRÁNH", "DODGE")
    linh_can_val = _find_stat(stats, "LINH CĂN") or "—"
    if dodge_val is None:
        try:
            speed_num = int("".join(ch for ch in str(speed_val) if ch.isdigit()) or "0")
        except Exception:
            speed_num = 0
        dodge_val = f"{min(30, speed_num // 8)}%"
    hp_cur = card_data.get("hpCur", "0")
    hp_max = card_data.get("hpMax", "0")
    progress_cur = card_data.get("progressCur", 0)
    progress_max = max(1, card_data.get("progressMax", 1))
    exp_pct = round(min(100.0, progress_cur / progress_max * 100.0), 1)
    equipment = card_data.get("equipment") or []
    eq_slots = [
        _xx_config.EquipmentSlot(e.get("name", "Trống") or "Trống", e.get("slot_type", ""))
        for e in equipment[:3]
    ]
    while len(eq_slots) < 3:
        eq_slots.append(_xx_config.EquipmentSlot("Trống", ""))
    the_luc_cur = card_data.get("theLucCur", 0)
    the_luc_max = card_data.get("theLucMax", 100)
    grid_stats = [
        _xx_config.GridStatItem("HP", str(hp_cur), "+"),
        _xx_config.GridStatItem("ATK", str(atk_val), "+"),
        _xx_config.GridStatItem("DEF", str(def_val), "+"),
        _xx_config.GridStatItem("SPEED", str(speed_val), "+"),
        _xx_config.GridStatItem("CRIT", str(crit_val), "+"),
        _xx_config.GridStatItem("DODGE", str(dodge_val), "+"),
    ]
    return _xx_config.PlayerConfig(
        name=str(card_data.get("name", "Đạo hữu")),
        dao=_resolve_dao_key(card_data.get("daoTam", "")),
        realm=str(card_data.get("realm", "")),
        combat=str(combat_val),
        sect=str(card_data.get("sect", "Chưa Gia Nhập")),
        linh_thach=str(card_data.get("linhThach", "0")),
        truluc_cur=str(the_luc_cur),
        truluc_max=str(the_luc_max),
        equipment=eq_slots,
        hp_cur=str(hp_cur), hp_max=str(hp_max),
        hp_percent=float(card_data.get("hpPercent", 1.0)),
        linhkhi_cur=_fmt_short(progress_cur), linhkhi_max=_fmt_short(progress_max),
        linhkhi_percent=exp_pct,
        status_text=str(card_data.get("statusText", "Đang Rảnh Rỗi")),
        player_id=_stable_id_from_uid(card_data),
        title_name=str(card_data.get("name", "Đạo hữu")),
        tier_label=str(card_data.get("realm", "")),
        subline=f"Hệ: {card_data.get('he', 'Chưa chọn')} · Thần Đồ: {card_data.get('sect', 'Chưa Gia Nhập')} · PK {card_data.get('pkThang', 0)}T/{card_data.get('pkBai', 0)}B",
        exp_cur=_fmt_short(progress_cur), exp_max=_fmt_short(progress_max), exp_percent=exp_pct,
        grid_stats=grid_stats,
        linh_thach_display=str(card_data.get("linhThach", "0")),
        dao_tam=str(card_data.get("daoTamValue", 0)),
        ma_tinh=str(card_data.get("maTinh", 0)),
        the_luc_cur=str(the_luc_cur), the_luc_max=str(the_luc_max),
        dong_phu=f"{card_data.get('sect', 'Tán Tu')} • {card_data.get('dongPhu', 'Chưa Có Động Phủ')}",
        phap_bao_ban_menh=str(card_data.get("phapBaoBanMenh", "Chưa nhận chủ")),
        linh_can=str(linh_can_val),
        thien_phu=str(card_data.get("thienPhu", "Chưa giác tỉnh")),
        linh_sung=str(card_data.get("linhSung", "Chưa chọn linh sủng")),
        cong_phap=str(card_data.get("congPhap", "Chưa lĩnh ngộ công pháp")),
        hanh_trinh=str(card_data.get(
            "hanhTrinh",
            f"Ải {card_data.get('ai', 1)} · Bí Cảnh {card_data.get('biCanhLan', 0)} lần · "
            f"Thành Tựu {card_data.get('thanhTuu', 0)} · PvP {card_data.get('pvpThang', 0)} tháng",
        )),
    )
def render_xianxia_card(card_data, out_path, avatar_path=None, as_gif=False):
    player = card_data_to_player(card_data)
    if as_gif:
        img_w, img_h = _xx_render_nb.render_gif(player, out_path, supersample=2)
    else:
        img_w, img_h = _xx_render_nb.render(player, out_path, supersample=2)
    return img_w, img_h