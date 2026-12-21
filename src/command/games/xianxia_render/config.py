from __future__ import annotations
from dataclasses import dataclass, field
CANVAS_WIDTH = 1000
CANVAS_HEIGHT = 1420
@dataclass
class StatItem:
    label: str
    value: str
@dataclass
class EquipmentSlot:
    name: str
    slot_type: str
@dataclass
class PlayerConfig:
    name: str
    dao: str = "chinh"
    realm: str = ""
    combat: str = "0"
    sect: str = "Chưa Gia Nhập"
    linh_thach: str = "0"
    truluc_cur: str = "0"
    truluc_max: str = "0"
    stats_left: list[StatItem] = field(default_factory=list)
    stats_right: list[StatItem] = field(default_factory=list)
    equipment: list[EquipmentSlot] = field(default_factory=list)
    hp_cur: str = "0"
    hp_max: str = "0"
    hp_percent: float = 1.0
    linhkhi_cur: str = "0"
    linhkhi_max: str = "0"
    linhkhi_percent: float = 0.0
    status_text: str = "Đang Rảnh Rỗi"
    player_id: str = ""
    title_name: str = ""
    tier_label: str = ""
    subline: str = ""
    exp_cur: str = "0"
    exp_max: str = "1"
    exp_percent: float = 0.0
    grid_stats: list["GridStatItem"] = field(default_factory=list)
    linh_thach_display: str = "0"
    dao_tam: str = "0"
    ma_tinh: str = "0"
    the_luc_cur: str = "0"
    the_luc_max: str = "100"
    dong_phu: str = "Chưa Có Động Phủ"
    phap_bao_ban_menh: str = "Chưa Nhận Chủ"
    linh_can: str = "Chưa Giác Tỉnh"
    thien_phu: str = "Chưa Giác Tỉnh"
    linh_sung: str = "Chưa Chọn Linh Sủng"
    cong_phap: str = "Chưa Lĩnh Ngộ Công Pháp"
    hanh_trinh: str = "Ải 1 · Bí Cảnh 0 lần · Thành Tựu 0 · PvP 0 tháng"
@dataclass
class GridStatItem:
    label: str
    value: str
    trend: str = ""
@dataclass
class DaoTheme:
    name: str
    aura_color: tuple
    circle_color: tuple
    accent: tuple
DAO_THEMES: dict[str, DaoTheme] = {
    "chinh": DaoTheme("chinh", aura_color=(255, 210, 110), circle_color=(255, 215, 120), accent=(255, 205, 65)),
    "ma": DaoTheme("ma", aura_color=(180, 40, 200), circle_color=(200, 60, 220), accent=(220, 70, 235)),
    "tien": DaoTheme("tien", aura_color=(90, 210, 255), circle_color=(100, 220, 255), accent=(65, 210, 255)),
    "phat": DaoTheme("phat", aura_color=(255, 205, 120), circle_color=(255, 220, 140), accent=(255, 195, 90)),
    "quy": DaoTheme("quy", aura_color=(60, 220, 140), circle_color=(70, 230, 150), accent=(45, 225, 140)),
    "yeu": DaoTheme("yeu", aura_color=(255, 120, 90), circle_color=(255, 140, 100), accent=(255, 110, 70)),
}
def get_theme(dao_key: str) -> DaoTheme:
    return DAO_THEMES.get((dao_key or "").strip().lower(), DAO_THEMES["ma"])
def resolve_model_filename(player: "PlayerConfig") -> list[str]:
    dao_key = (player.dao or "ma").strip().lower()
    return [
        f"player_{dao_key}.png",
        f"model_{dao_key}.png",
        f"char_{dao_key}.png",
        "player_ma.png",
        "player_default.png",
    ]
STAT_COLORS: dict[str, dict] = {
    "LỰC CHIẾN": {"title": (255, 205, 60), "border": (255, 185, 45)},
    "THỂ CHẤT": {"title": (185, 130, 255), "border": (176, 108, 255)},
    "LINH CĂN": {"title": (100, 225, 255), "border": (63, 224, 255)},
    "HUYẾT MẠCH": {"title": (255, 110, 110), "border": (255, 90, 90)},
    "CÔNG KÍCH": {"title": (255, 205, 60), "border": (247, 181, 3)},
    "THẦN TỐC": {"title": (120, 235, 165), "border": (90, 220, 140)},
    "PHÁP PHÒNG": {"title": (100, 225, 255), "border": (63, 224, 255)},
    "NGỘ TÍNH": {"title": (170, 140, 255), "border": (150, 120, 255)},
    "HÚT MÁU": {"title": (120, 235, 165), "border": (90, 220, 140)},
    "BẠO KÍCH": {"title": (255, 165, 100), "border": (255, 140, 60)},
}
DEFAULT_STAT_COLOR = {"title": (170, 190, 220), "border": (120, 150, 190)}
EQUIP_COLORS: dict[str, dict] = {
    "THẦN BINH": {"title": (255, 130, 130), "border": (255, 90, 90)},
    "THÁNH Y": {"title": (130, 210, 255), "border": (90, 190, 255)},
    "HỘ PHÁP": {"title": (200, 150, 255), "border": (176, 108, 255)},
}
DEFAULT_EQUIP_COLOR = {"title": (190, 200, 215), "border": (140, 155, 180)}