from __future__ import annotations
from dataclasses import dataclass, field
from typing import List
@dataclass
class StatBox:
    icon: str
    label: str
    value: str
    plus: bool = True
@dataclass
class EquipBox:
    icon: str
    label: str
    value: str
@dataclass
class InfoRow2:
    label_a: str
    value_a: str
    label_b: str
    value_b: str
@dataclass
class InfoRow3:
    label_a: str
    value_a: str
    label_b: str
    value_b: str
    label_c: str
    value_c: str
@dataclass
class NgocBaiPlayer:
    dao: str = "tien"
    title: str = "NGỌC BÀI TU SĨ"
    player_id: str = "000000000000000"
    sect: str = "Không Tông Môn"
    name: str = "Đạo Hữu"
    realm: str = "Luyện Khí Tầng 1"
    he: str = "Kim"
    than_do: str = "Chưa Có"
    pk_text: str = "0T/0B"
    exp_cur: str = "0"
    exp_max: str = "100"
    exp_percent: float = 0.0
    alignment_status: str = "Đang Nhập Ma"
    alignment_percent: float = 0.68
    luc_chien: str = "0"
    thien_menh_label: str = "THIÊN MỆNH"
    stats: List[StatBox] = field(default_factory=lambda: [
        StatBox("hp", "HP", "0"),
        StatBox("atk", "ATK", "0"),
        StatBox("def", "DEF", "0"),
        StatBox("speed", "SPEED", "0"),
        StatBox("crit", "CRIT", "0%"),
        StatBox("dodge", "DODGE", "0%"),
    ])
    linh_thach: str = "0"
    dao_tam: str = "0"
    ma_tinh: str = "0"
    the_luc_cur: str = "0"
    the_luc_max: str = "0"
    equipment: List[EquipBox] = field(default_factory=lambda: [
        EquipBox("than_binh", "THẦN BINH", "Không"),
        EquipBox("chien_giap", "CHIẾN GIÁP", "Không"),
        EquipBox("linh_gioi", "LINH GIỚI", "Không"),
    ])
    section_title: str = "ĐẠO ĐỒ TOÀN CẢNH"
    row2: InfoRow2 = field(default_factory=lambda: InfoRow2(
        "TÔNG MÔN • ĐỘNG PHỦ", "Không Tông Môn",
        "PHÁP BẢO BẢN MỆNH", "Chưa nhận chủ",
    ))
    row3: InfoRow3 = field(default_factory=lambda: InfoRow3(
        "LINH CĂN", "Phế Linh Căn",
        "THIÊN PHÚ", "Chưa có",
        "LINH SỦNG", "Chưa chọn linh sủng",
    ))
    cong_phap_line: str = "Công pháp (0): Chưa học công pháp nào"
    hanh_trinh_line: str = "Hành trình: Ải 1 • Bí Cảnh 0 lần • Thành Tựu 0 • PvP 0 tháng"