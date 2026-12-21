from app.core.index import *
import random
import re
import time
import math
import hashlib
import json
import threading
import tempfile
import subprocess
DATA_DIR = "data/tutien"
HOSO_CARD_JS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hoso_card.js")
import sys as _sys
_TUTIEN_DIR = os.path.dirname(os.path.abspath(__file__))
if _TUTIEN_DIR not in _sys.path:
    _sys.path.insert(0, _TUTIEN_DIR)
try:
    from hoso_card_v2 import render_fixed_bg as _draw_hoso_card_pillow
    from hoso_card_v2 import BACKGROUND_IMAGE_PATH as _HOSO_BG_PATH
except Exception as _e:
    print(f"[TuTien] hoso_card_v2 import error: {_e}")
    _draw_hoso_card_pillow = None
    _HOSO_BG_PATH = None
try:
    from xianxia_bridge import render_xianxia_card as _draw_xianxia_card
except Exception as _e:
    print(f"[TuTien] xianxia_bridge import error: {_e}")
    _draw_xianxia_card = None
try:
    from dotpha_card import draw_dotpha_card as _draw_dotpha_card_pillow
except Exception as _e:
    print(f"[TuTien] dotpha_card import error: {_e}")
    _draw_dotpha_card_pillow = None
BONUS_PCT_CAP = 2000
LT_EARN_MULT = 5.0
QI_EARN_MULT = 0.6
HP_QI_SCALE = 0.5
PK_HP_LOSS_PCT   = (0.12, 0.30)
BOSS_HP_LOSS_PCT = (0.08, 0.22)
COLOR_RED    = "c_db342e"
COLOR_GREEN  = "c_15a85f"
COLOR_YELLOW = "c_f7b503"
COLOR_ORANGE = "c_f27806"
TUTIEN_ADMIN_UIDS = set()
def _is_tutien_admin(self, userId):
    try:
        if self.isAdminRoot(userId) or self.isAdminHigh(userId):
            return True
        return str(userId) in TUTIEN_ADMIN_UIDS
    except AttributeError as e:
        print(f"[TuTien] _is_tutien_admin: self thiếu isAdminRoot/isAdminHigh ({e}), dùng TUTIEN_ADMIN_UIDS dự phòng.")
        return str(userId) in TUTIEN_ADMIN_UIDS
    except Exception as e:
        print(f"[TuTien] _is_tutien_admin: lỗi không xác định ({e}), dùng TUTIEN_ADMIN_UIDS dự phòng.")
        return str(userId) in TUTIEN_ADMIN_UIDS
REALMS = [
    {"id": 0,  "name": "Phàm Nhân", "required_qi": 0, "multiplier": 1.0},
    {"id": 1,  "name": "Ngưng Huyết", "required_qi": 500, "multiplier": 1.27},
    {"id": 2,  "name": "Đoạn Cốt", "required_qi": 2000, "multiplier": 2.03},
    {"id": 3,  "name": "Ma Đan", "required_qi": 10000, "multiplier": 3.5},
    {"id": 4,  "name": "Ma Anh", "required_qi": 50000, "multiplier": 6.01},
    {"id": 5,  "name": "Hóa Ma", "required_qi": 200000, "multiplier": 9.6},
    {"id": 6,  "name": "Luyện Hư", "required_qi": 800000, "multiplier": 15.32},
    {"id": 7,  "name": "Hợp Ma", "required_qi": 3000000, "multiplier": 23.92},
    {"id": 8,  "name": "Ma Tướng", "required_qi": 10000000, "multiplier": 35.91},
    {"id": 9,  "name": "Thiên Ma", "required_qi": 50000000, "multiplier": 61.79},
    {"id": 10,  "name": "Ma Tiên", "required_qi": 200000000, "multiplier": 98.61},
    {"id": 11,  "name": "Chân Ma", "required_qi": 500000000, "multiplier": 134.31},
    {"id": 12,  "name": "Thiên Ma Vương", "required_qi": 1000000000, "multiplier": 169.68},
    {"id": 13,  "name": "Huyền Ma", "required_qi": 2500000000, "multiplier": 231.11},
    {"id": 14,  "name": "Ma Quân", "required_qi": 5000000000, "multiplier": 291.97},
    {"id": 15,  "name": "Ma Vương", "required_qi": 10000000000, "multiplier": 368.85},
    {"id": 16,  "name": "Ma Hoàng", "required_qi": 25000000000, "multiplier": 502.39},
    {"id": 17,  "name": "Ma Đế", "required_qi": 50000000000, "multiplier": 634.68},
    {"id": 18,  "name": "Huyết Đế (Bá Đạo)", "required_qi": 100000000000, "multiplier": 801.81},
    {"id": 19,  "name": "Chuẩn Ma Thần", "required_qi": 500000000000, "multiplier": 1379.68},
    {"id": 20,  "name": "Chân Ma Thần", "required_qi": 1000000000000, "multiplier": 1742.99},
    {"id": 21,  "name": "Thiên Ma Thần", "required_qi": 5000000000000, "multiplier": 2999.19},
    {"id": 22,  "name": "Ma Thần Vương", "required_qi": 20000000000000, "multiplier": 4786.66},
    {"id": 23,  "name": "Ma Thần Hoàng", "required_qi": 50000000000000, "multiplier": 6519.7},
    {"id": 24,  "name": "Ma Thần Đế", "required_qi": 100000000000000, "multiplier": 8236.5},
    {"id": 25,  "name": "Vĩnh Hằng Ma Thần", "required_qi": 500000000000000, "multiplier": 14172.68},
    {"id": 26,  "name": "Vĩnh Hằng Ma Chủ", "required_qi": 1000000000000000.0, "multiplier": 17904.68},
    {"id": 27,  "name": "Hỗn Độn Ma", "required_qi": 5000000000000000.0, "multiplier": 30808.89},
    {"id": 28,  "name": "Hỗn Độn Ma Thần", "required_qi": 2e+16, "multiplier": 49170.56},
    {"id": 29,  "name": "Hỗn Độn Ma Chủ", "required_qi": 1e+17, "multiplier": 84608.62},
    {"id": 30,  "name": "Diệt Thế Ma Thần", "required_qi": 5e+17, "multiplier": 145587.51},
    {"id": 31,  "name": "Hỗn Độn Ma Đế", "required_qi": 1e+18, "multiplier": 183924.12},
    {"id": 32,  "name": "Hư Vô Ma Cảnh", "required_qi": 1e+20, "multiplier": 869134.07},
    {"id": 33,  "name": "Hư Vô Ma Thần", "required_qi": 1e+22, "multiplier": 4107096.19},
    {"id": 34,  "name": "Hư Vô Ma Chủ", "required_qi": 1e+24, "multiplier": 19408097.89},
    {"id": 35,  "name": "Hồng Mông Ma Cảnh", "required_qi": 1e+26, "multiplier": 91713036.6},
    {"id": 36,  "name": "Hồng Mông Ma Thần", "required_qi": 1e+28, "multiplier": 433390285.46},
    {"id": 37,  "name": "Hồng Mông Ma Chủ", "required_qi": 1e+30, "multiplier": 2047987358.01},
    {"id": 38,  "name": "Bất Hủ Ma Cảnh", "required_qi": 1e+32, "multiplier": 9677771651.27},
    {"id": 39,  "name": "Bất Hủ Ma Thần", "required_qi": 1e+34, "multiplier": 45732344864.27},
    {"id": 40,  "name": "Bất Hủ Ma Tôn", "required_qi": 1e+36, "multiplier": 216108360699.94},
    {"id": 41,  "name": "Sáng Thế Ma Tôn", "required_qi": 1e+38, "multiplier": 1021220838402.65},
    {"id": 42,  "name": "Sáng Thế Ma Tổ", "required_qi": 1e+40, "multiplier": 4825782757363.36},
    {"id": 43,  "name": "Sáng Thế Ma Chủ", "required_qi": 1e+42, "multiplier": 22804253835724.66},
    {"id": 44,  "name": "Hủy Diệt Chi Chủ", "required_qi": 1e+44, "multiplier": 107761583799161.47},
    {"id": 45,  "name": "Cửu U Đại Đạo Chủ", "required_qi": 1e+46, "multiplier": 509227753144534.44},
    {"id": 46,  "name": "Vạn Ma Chúa Tể", "required_qi": 1e+48, "multiplier": 2406357585240407.0},
    {"id": 47,  "name": "Siêu Thoát Ma Thần", "required_qi": 1e+50, "multiplier": 1.1371251453375726e+16},
    {"id": 48,  "name": "Tịch Diệt Chân Linh", "required_qi": 1e+52, "multiplier": 5.373488978072282e+16},
    {"id": 49,  "name": "Vô Tận Ma Tôn", "required_qi": 1e+54, "multiplier": 2.539244155830558e+17},
    {"id": 50,  "name": "Hỗn Độn Tối Thượng", "required_qi": 1e+56, "multiplier": 1.1999207422274842e+18},
    {"id": 51,  "name": "Hỗn Nguyên Ma La", "required_qi": 1e+58, "multiplier": 5.670229797799065e+18},
    {"id": 52,  "name": "Hỗn Nguyên Oán Khí", "required_qi": 1e+60, "multiplier": 2.6794691372834685e+19},
    {"id": 53,  "name": "Cổ Ma Tôn Giả", "required_qi": 1e+62, "multiplier": 1.266184107818957e+20},
    {"id": 54,  "name": "Viễn Cổ Ma Thần", "required_qi": 1e+65, "multiplier": 1.3006756415346374e+21},
    {"id": 55,  "name": "Thôn Phệ Thánh Giả", "required_qi": 1e+68, "multiplier": 1.33610674311467e+22},
    {"id": 56,  "name": "Diệt Kỷ Cổ Ma", "required_qi": 1e+71, "multiplier": 1.3725030068912351e+23},
    {"id": 57,  "name": "Vạn Ác Bổn Nguyên", "required_qi": 1e+75, "multiplier": 3.064851967611582e+24},
    {"id": 58,  "name": "Vô Dục Ma Chủ", "required_qi": 1e+80, "multiplier": 1.4877492872425378e+26},
    {"id": 59,  "name": "Nghịch Loạn Cửu Thiên", "required_qi": 1e+85, "multiplier": 7.221875526391458e+27},
    {"id": 60,  "name": "Ác Quỷ Chí Tôn", "required_qi": 1e+90, "multiplier": 3.5056636602635975e+29},
    {"id": 61,  "name": "Thái Sơ Ma Tôn", "required_qi": 1e+95, "multiplier": 1.701729371266736e+31},
    {"id": 62,  "name": "Thái Sơ Tà Thần", "required_qi": 1e+100, "multiplier": 8.260583825700238e+32},
    {"id": 63,  "name": "Thái Sơ Ác Chủ", "required_qi": 1e+105, "multiplier": 4.0098764406132233e+34},
    {"id": 64,  "name": "Nguyên Thủy Hóa Ma", "required_qi": 1e+110, "multiplier": 1.946485794255828e+36},
    {"id": 65,  "name": "Thái Thủy Chân Ma", "required_qi": 1e+115, "multiplier": 9.448687517813705e+37},
    {"id": 66,  "name": "Thái Thủy Huyết Tôn", "required_qi": 1e+120, "multiplier": 4.586609163691369e+39},
    {"id": 67,  "name": "Thái Thủy Ác Chủ", "required_qi": 1e+125, "multiplier": 2.226445057135898e+41},
    {"id": 68,  "name": "Thái Tố Ngưng Sát", "required_qi": 1e+130, "multiplier": 1.0807673851275524e+43},
    {"id": 69,  "name": "Thái Tố Cổ Ma", "required_qi": 1e+135, "multiplier": 5.2462922316980005e+44},
    {"id": 70,  "name": "Thái Tố Tà Tôn", "required_qi": 1e+140, "multiplier": 2.546670315844741e+46},
    {"id": 71,  "name": "Thái Tố Ma Chủ", "required_qi": 1e+145, "multiplier": 1.2362120543760985e+48},
    {"id": 72,  "name": "Thái Cực Nghịch Lưỡng Nghi", "required_qi": 1e+150, "multiplier": 6.000856231278143e+49},
    {"id": 73,  "name": "Thái Cực Ma Quân", "required_qi": 1e+155, "multiplier": 2.9129529501832183e+51},
    {"id": 74,  "name": "Thái Cực Tà Nhân", "required_qi": 1e+160, "multiplier": 1.4140140278237932e+53},
    {"id": 75,  "name": "Thái Cực Ác Chủ", "required_qi": 1e+165, "multiplier": 6.863947702130606e+54},
    {"id": 76,  "name": "Vô Cực Huyết Hải", "required_qi": 1e+170, "multiplier": 3.3319173028356324e+56},
    {"id": 77,  "name": "Vô Cực Ma Tôn", "required_qi": 1e+175, "multiplier": 1.6173889130142468e+58},
    {"id": 78,  "name": "Vô Cực Tà Tổ", "required_qi": 1e+180, "multiplier": 7.851175939195907e+59},
    {"id": 79,  "name": "Vô Cực Ma Chủ", "required_qi": 1e+185, "multiplier": 3.8111404828002407e+61},
    {"id": 80,  "name": "Nghịch Lý Khải Mở", "required_qi": 1e+190, "multiplier": 1.8500148120647867e+63},
    {"id": 81,  "name": "Nghịch Lý Tà Giả", "required_qi": 1e+195, "multiplier": 8.980395291921448e+64},
    {"id": 82,  "name": "Nghịch Lý Chúa Tể", "required_qi": 1e+200, "multiplier": 4.35928939991323e+66},
    {"id": 83,  "name": "Nghịch Lý Ác Chủ", "required_qi": 1e+205, "multiplier": 2.1160988413606765e+68},
    {"id": 84,  "name": "Khởi Nguyên Phá Diệt", "required_qi": 1e+210, "multiplier": 1.027202806608143e+70},
    {"id": 85,  "name": "Vạn Ác Khởi Nguyên", "required_qi": 1e+215, "multiplier": 4.986277508782033e+71},
    {"id": 86,  "name": "Khởi Nguyên Ác Tôn", "required_qi": 1e+220, "multiplier": 2.4204532186476273e+73},
    {"id": 87,  "name": "Khởi Nguyên Ma Chủ", "required_qi": 1e+225, "multiplier": 1.1749433867937086e+75},
    {"id": 88,  "name": "Chung Yên Tà Lực", "required_qi": 1e+230, "multiplier": 5.703444096893509e+76},
    {"id": 89,  "name": "Chung Yên Tru Diệt", "required_qi": 1e+235, "multiplier": 2.7685822935825213e+78},
    {"id": 90,  "name": "Chung Yên Tịch Diệt", "required_qi": 1e+240, "multiplier": 1.34393320704477e+80},
    {"id": 91,  "name": "Chung Yên Ma Chủ", "required_qi": 1e+245, "multiplier": 6.5237593593815435e+81},
    {"id": 92,  "name": "Ma Quả Kết Tinh", "required_qi": 1e+250, "multiplier": 3.166782095719072e+83},
    {"id": 93,  "name": "Ma Quả La Kim", "required_qi": 1e+255, "multiplier": 1.537228504197553e+85},
    {"id": 94,  "name": "Ma Quả Vô Thượng", "required_qi": 1e+260, "multiplier": 7.462058969298519e+86},
    {"id": 95,  "name": "Đại Đạo Ma Quả", "required_qi": 1e+265, "multiplier": 3.6222542002859326e+88},
    {"id": 96,  "name": "Tối Cao Tà Vực", "required_qi": 1e+270, "multiplier": 1.758325087683207e+90},
    {"id": 97,  "name": "Tối Cao Ma Tể", "required_qi": 1e+280, "multiplier": 4.143235971059068e+93},
    {"id": 98,  "name": "Độc Tôn Chân Ma", "required_qi": 1e+300, "multiplier": 2.3004916448002947e+100},
]
THIEN_DAO_QI_MAX_DIGITS = 320
def _thien_dao_kiem_tra(p):
    qi    = p.get("qi", 0)
    realm = p.get("realm", 0)
    abnormal = False
    try:
        if isinstance(qi, bool) or not isinstance(qi, (int, float)):
            abnormal = True
        elif isinstance(qi, float) and (math.isnan(qi) or math.isinf(qi)):
            abnormal = True
        elif qi < 0:
            abnormal = True
        elif len(str(int(abs(qi)))) > THIEN_DAO_QI_MAX_DIGITS:
            abnormal = True
    except Exception:
        abnormal = True
    if not abnormal:
        if not isinstance(realm, int) or isinstance(realm, bool) or realm < 0 or realm >= len(REALMS):
            abnormal = True
    if abnormal:
        p["qi"]    = 0
        p["realm"] = 0
        p["tang"]  = 1
        return True
    return False
DAO_PATHS = {
    "nhapma":  {"key": "ma",    "name": "Ma Đạo",   "emoji": "😈", "desc": "Sát thương bùng nổ", "atk": 15, "def": 0,  "hp": 0,  "qi_multi": 1.05},
    "nhapdao": {"key": "chinh", "name": "Chính Đạo","emoji": "☀️", "desc": "Cân bằng, ổn định",  "atk": 8,  "def": 8,  "hp": 10, "qi_multi": 1.03},
    "nhapnho": {"key": "nho",   "name": "Nho Đạo",  "emoji": "📖", "desc": "Phòng thủ kiên cố",  "atk": 0,  "def": 18, "hp": 5,  "qi_multi": 1.00},
    "nhapquy": {"key": "quy",   "name": "Quỷ Đạo",  "emoji": "👻", "desc": "Tốc độ xuất thần",   "atk": 10, "def": 3,  "hp": 0,  "qi_multi": 1.08},
    "nhapyeu": {"key": "yeu",   "name": "Yêu Đạo",  "emoji": "🐾", "desc": "Sinh mệnh dồi dào",  "atk": 5,  "def": 5,  "hp": 30, "qi_multi": 1.02},
    "nhaplo":  {"key": "lo",    "name": "Lọ Đạo",   "emoji": "🧴", "desc": "May mắn dị thường",  "atk": 3,  "def": 3,  "hp": 5,  "qi_multi": 1.10},
}
DAO_REALM_TOKENS = {
    "nho": {
        "Luyện Khí": "Tu Văn", "Trúc Cơ": "Lập Đức", "Kim Đan": "Văn Đan", "Nguyên Anh": "Nho Anh",
        "Hóa Thần": "Hóa Văn Thần", "Luyện Hư": "Luyện Nho Hư", "Hợp Thể": "Hợp Nho Thể", "Đại Thừa": "Đại Nho Thừa",
        "Độ Kiếp": "Văn Kiếp", "Tiên Nhân": "Nho Tiên", "Chân Tiên": "Chân Nho", "Địa Tiên": "Địa Nho",
        "Thiên Tiên": "Thiên Nho", "Kim Tiên": "Kim Nho", "Đại La Kim Tiên": "Đại Nho Tôn",
        "Chuẩn Thánh Cảnh": "Chuẩn Văn Thánh", "Thánh Nhân Cảnh": "Văn Thánh Cảnh", "Á Thánh Cảnh": "Á Văn Thánh Cảnh",
        "Thánh Vương Cảnh": "Văn Thánh Vương", "Đại Thiên Tôn": "Đại Văn Tôn",
        "Thiên Tướng Cảnh": "Văn Tướng Cảnh", "Thiên Soái Cảnh": "Văn Thống Soái Cảnh",
        "Thiên Vương Cảnh": "Văn Vương Cảnh", "Bá Vương Cảnh": "Bá Văn Vương Cảnh",
        "Thiên Đế Cảnh": "Văn Đế Cảnh", "Vạn Cổ Đế Tôn": "Vạn Văn Đế Tôn",
        "Hồng Hoang Chí Tôn": "Hồng Hoang Văn Thánh Tôn", "Thái Cổ Chí Tôn": "Thái Cổ Văn Tôn",
        "Hỗn Độn Chí Tôn": "Hỗn Độn Văn Đế", "Vĩnh Hằng Chí Tôn": "Vĩnh Hằng Văn Thánh Tôn",
    },
    "yeu": {
        "Luyện Khí": "Luyện Yêu", "Trúc Cơ": "Hóa Hình", "Kim Đan": "Yêu Đan", "Nguyên Anh": "Yêu Anh",
        "Hóa Thần": "Hóa Yêu Thần", "Luyện Hư": "Luyện Yêu Hư", "Hợp Thể": "Hợp Yêu Thể", "Đại Thừa": "Đại Yêu Thừa",
        "Độ Kiếp": "Yêu Kiếp", "Tiên Nhân": "Yêu Tôn", "Chân Tiên": "Chân Yêu", "Địa Tiên": "Địa Yêu",
        "Thiên Tiên": "Thiên Yêu", "Kim Tiên": "Kim Yêu", "Đại La Kim Tiên": "Đại La Yêu Tôn",
        "Chuẩn Thánh Cảnh": "Chuẩn Yêu Thánh", "Thánh Nhân Cảnh": "Yêu Thánh Cảnh", "Á Thánh Cảnh": "Á Yêu Thánh Cảnh",
        "Thánh Vương Cảnh": "Yêu Vương Cảnh", "Đại Thiên Tôn": "Đại Yêu Tôn",
        "Thiên Tướng Cảnh": "Yêu Tướng Cảnh", "Thiên Soái Cảnh": "Yêu Thống Soái Cảnh",
        "Thiên Vương Cảnh": "Yêu Chiến Vương Cảnh", "Bá Vương Cảnh": "Bá Yêu Vương Cảnh",
        "Thiên Đế Cảnh": "Yêu Đế Cảnh", "Vạn Cổ Đế Tôn": "Vạn Yêu Đế Tôn",
        "Hồng Hoang Chí Tôn": "Hồng Hoang Yêu Tôn", "Thái Cổ Chí Tôn": "Thái Cổ Yêu Thánh Tôn",
        "Hỗn Độn Chí Tôn": "Hỗn Độn Yêu Đế", "Vĩnh Hằng Chí Tôn": "Vĩnh Hằng Yêu Thần Tôn",
    },
}
DAO_REALM_NAMES = {
    "lo": [
        "Lọ Đồ",
        "Luyện Lọ",
        "Trúc Lọ",
        "Kim Lọ",
        "Lọ Anh",
        "Hóa Lọ",
        "Ảo Lọ",
        "Hợp Lọ",
        "Đại Lọ",
        "Lọ Kiếp",
        "Lọ Tiên",
        "Chân Lọ",
        "Thiên Lọ",
        "Huyền Lọ",
        "Lọ Quân",
        "Lọ Vương",
        "Lọ Hoàng",
        "Tiên Lọ Đế",
        "Lọ Đế",
        "Chuẩn Lọ Thần",
        "Chân Lọ Thần",
        "Thiên Lọ Thần",
        "Lọ Thần Vương",
        "Lọ Thần Hoàng",
        "Lọ Thần Đế",
        "Vĩnh Hằng Lọ Thần",
        "Vĩnh Hằng Lọ Chủ",
        "Hỗn Độn Lọ",
        "Hỗn Độn Lọ Thần",
        "Hỗn Độn Lọ Chủ",
        "Diệt Thế Lọ Thần",
        "Hỗn Độn Lọ Đế",
        "Hư Vô Lọ Cảnh",
        "Hư Vô Lọ Thần",
        "Hư Vô Lọ Chủ",
        "Hồng Mông Lọ Cảnh",
        "Hồng Mông Lọ Thần",
        "Hồng Mông Lọ Chủ",
        "Bất Hủ Lọ Cảnh",
        "Bất Hủ Lọ Thần",
        "Bất Hủ Lọ Tôn",
        "Sáng Thế Lọ Tôn",
        "Sáng Thế Lọ Tổ",
        "Sáng Thế Lọ Chủ",
        "Hủy Diệt Chi Chủ",
        "Cửu U Đại Đạo Chủ",
        "Vạn Lọ Chúa Tể",
        "Siêu Thoát Lọ Thần",
        "Tịch Diệt Chân Linh",
        "Vô Tận Lọ Tôn",
        "Hỗn Độn Tối Thượng",
        "Hỗn Nguyên Lọ La",
        "Hỗn Nguyên Oán Khí",
        "Cổ Lọ Tôn Giả",
        "Viễn Cổ Lọ Thần",
        "Thôn Phệ Thánh Giả",
        "Diệt Kỷ Cổ Lọ",
        "Vạn Ác Bổn Nguyên",
        "Vô Dục Lọ Chủ",
        "Nghịch Loạn Cửu Thiên",
        "Ác Quỷ Chí Tôn",
        "Thái Sơ Lọ Tôn",
        "Thái Sơ Tà Thần",
        "Thái Sơ Ác Chủ",
        "Nguyên Thủy Hóa Lọ",
        "Thái Thủy Chân Lọ",
        "Thái Thủy Huyết Tôn",
        "Thái Thủy Ác Chủ",
        "Thái Tố Ngưng Sát",
        "Thái Tố Cổ Lọ",
        "Thái Tố Tà Tôn",
        "Thái Tố Lọ Chủ",
        "Thái Cực Nghịch Lưỡng Nghi",
        "Thái Cực Lọ Quân",
        "Thái Cực Tà Nhân",
        "Thái Cực Ác Chủ",
        "Vô Cực Huyết Hải",
        "Vô Cực Lọ Tôn",
        "Vô Cực Tà Tổ",
        "Vô Cực Lọ Chủ",
        "Nghịch Lý Khải Mở",
        "Nghịch Lý Tà Giả",
        "Nghịch Lý Chúa Tể",
        "Nghịch Lý Ác Chủ",
        "Khởi Nguyên Phá Diệt",
        "Vạn Ác Khởi Nguyên",
        "Khởi Nguyên Ác Tôn",
        "Khởi Nguyên Lọ Chủ",
        "Chung Yên Tà Lực",
        "Chung Yên Tru Diệt",
        "Chung Yên Tịch Diệt",
        "Chung Yên Lọ Chủ",
        "Lọ Quả Kết Tinh",
        "Lọ Quả La Kim",
        "Lọ Quả Vô Thượng",
        "Đại Đạo Lọ Quả",
        "Tối Cao Tà Vực",
        "Tối Cao Lọ Tể",
        "Độc Tôn Chân Lọ",
    ],
    "quy": [
        "Phàm Hồn",
        "Nhiễm Âm",
        "Ngưng Vong",
        "Quỷ Đan",
        "Quỷ Anh",
        "Hóa Quỷ",
        "Luyện Vong Hư",
        "Hợp Quỷ Thể",
        "Đại Quỷ Tướng",
        "Quỷ Kiếp Sơ",
        "Quỷ Tiên",
        "Chân Quỷ",
        "Thiên Quỷ Vương",
        "Huyền Âm Quỷ",
        "Quỷ Quân",
        "Quỷ Vương",
        "Quỷ Hoàng",
        "Âm Vương Đế",
        "Huyết Quỷ Đế (Bá Đạo)",
        "Chuẩn Quỷ Thần",
        "Chân Quỷ Thần",
        "Thiên Quỷ Thần",
        "Quỷ Thần Vương",
        "Quỷ Thần Hoàng",
        "Quỷ Thần Đế",
        "Vĩnh Hằng Quỷ Thần",
        "Vĩnh Hằng Quỷ Chủ",
        "Hỗn Độn Quỷ",
        "Hỗn Độn Quỷ Thần",
        "Hỗn Độn Quỷ Chủ",
        "Diệt Thế Quỷ Thần",
        "Hỗn Độn Quỷ Đế",
        "Hư Vô Quỷ Cảnh",
        "Hư Vô Quỷ Thần",
        "Hư Vô Quỷ Chủ",
        "U Minh Quỷ Cảnh",
        "U Minh Quỷ Thần",
        "U Minh Quỷ Chủ",
        "Bất Hủ Quỷ Cảnh",
        "Bất Hủ Quỷ Thần",
        "Bất Hủ Quỷ Tôn",
        "Sáng Thế Quỷ Tôn",
        "Sáng Thế Quỷ Tổ",
        "Sáng Thế Quỷ Chủ",
        "Hủy Diệt U Linh",
        "Cửu U Đại Đạo Chủ",
        "Vạn Quỷ Chúa Tể",
        "Siêu Thoát Vong Linh",
        "Tịch Diệt U Hồn",
        "Vô Tận Quỷ Tôn",
        "Hắc Ám Tối Thượng",
        "Hỗn Nguyên Quỷ La",
        "Hỗn Nguyên Oán Linh",
        "Cổ Quỷ Tôn Giả",
        "Viễn Cổ Quỷ Thần",
        "Thôn Hồn Thánh Giả",
        "Diệt Kỷ Cổ Quỷ",
        "Vạn Vong Bổn Nguyên",
        "Vô Dục Quỷ Chủ",
        "Nghịch Hồn Cửu U",
        "Ác Linh Chí Tôn",
        "Thái Âm Quỷ Tôn",
        "Thái Âm Tà Thần",
        "Thái Âm Ác Chủ",
        "Nguyên Thủy Hóa Quỷ",
        "Thái Thủy Chân Quỷ",
        "Thái Thủy Vong Tôn",
        "Thái Thủy Ác Chủ",
        "U Vực Ngưng Sát",
        "U Vực Cổ Quỷ",
        "U Vực Tà Tôn",
        "U Vực Quỷ Chủ",
        "Minh Giới Nghịch Nghi",
        "Minh Giới Quỷ Quân",
        "Minh Giới Tà Nhân",
        "Minh Giới Ác Chủ",
        "Vô Diện Huyết Hải",
        "Vô Diện Quỷ Tôn",
        "Vô Diện Tà Tổ",
        "Vô Diện Quỷ Chủ",
        "Âm Ty Khải Mở",
        "Âm Ty Tà Giả",
        "Âm Ty Chúa Tể",
        "Âm Ty Ác Chủ",
        "Vong Xuyên Phá Diệt",
        "Vạn Vong Khởi Nguyên",
        "Vong Xuyên Ác Tôn",
        "Vong Xuyên Quỷ Chủ",
        "Diêm La Tà Lực",
        "Diêm La Tru Diệt",
        "Diêm La Tịch Diệt",
        "Diêm La Quỷ Chủ",
        "Quỷ Vực Kết Tinh",
        "Quỷ Vực La Kim",
        "Quỷ Vực Vô Thượng",
        "Đại Đạo Quỷ Vực",
        "Tối Cao Âm Vực",
        "Tối Cao Quỷ Tể",
        "Độc Tôn Chân Quỷ",
    ],
}
def _theme_realm_name(base_realm, dao_key):
    full_names = DAO_REALM_NAMES.get(dao_key)
    if full_names and 0 <= base_realm.get("id", -1) < len(full_names):
        themed = dict(base_realm)
        themed["name"] = full_names[base_realm["id"]]
        return themed
    tokens_map = DAO_REALM_TOKENS.get(dao_key)
    if not tokens_map:
        return base_realm
    name = base_realm["name"]
    for token in sorted(tokens_map.keys(), key=len, reverse=True):
        if token in name:
            name = name.replace(token, tokens_map[token], 1)
            break
    themed = dict(base_realm)
    themed["name"] = name
    return themed
TITLES = [
    {"id": "tanthu",   "name": "Tân Thủ Nhập Môn",   "req": lambda p: True},
    {"id": "nhapdao",  "name": "Sơ Nhập Đạo Môn",     "req": lambda p: p.get("dao") is not None},
    {"id": "tuluyen",  "name": "Cần Cù Tu Luyện",     "req": lambda p: p.get("qi_total", 0) >= 5000},
    {"id": "dotpha",   "name": "Đột Phá Kỳ Tài",      "req": lambda p: p.get("realm", 0) >= 4},
    {"id": "chienthan","name": "Chiến Thần Sa Trường","req": lambda p: p.get("pk_wins", 0) >= 5},
    {"id": "daotong",  "name": "Trụ Cột Tông Môn",    "req": lambda p: bool(p.get("bang"))},
    {"id": "cuutinh",  "name": "Cửu Tinh Chi Chủ",    "req": lambda p: p.get("realm", 0) >= 10},
]
LINH_BAO_SHOP = [
    {"id": "lingcao_1",   "name": "Linh Thảo Cấp 1",    "emoji": "🌿", "price": 200,    "qi_instant": 250,  "qi_scale_realm": True, "desc": "Dùng ngay +Linh Khí (tùy cấp)"},
    {"id": "lingcao_2",   "name": "Linh Thảo Cấp 2",    "emoji": "🍀", "price": 600,    "qi_instant": 750,  "qi_scale_realm": True, "desc": "Dùng ngay +Linh Khí (tùy cấp)"},
    {"id": "lingcao_3",   "name": "Linh Quả Tiên",       "emoji": "🍑", "price": 2000,   "qi_instant": 3000, "qi_scale_realm": True, "desc": "Dùng ngay +Linh Khí (tùy cấp)"},
    {"id": "tienling_bao",  "name": "Tiên Linh Bảo Bình",  "emoji": "🏺", "price": 90, "currency": "stones_mid", "qi_bonus": 0, "qi_instant": 700000, "desc": "Dùng ngay +700.000 LK"},
    {"id": "thong_mach_dan","name": "Thông Mạch Đan",     "emoji": "💠", "price": 50000,  "qi_bonus": 0, "qi_instant": 0,      "desc": "Đả thông Kinh Mạch (lệnh km xk)"},
    {"id": "chu_qua",       "name": "Chu Quả",             "emoji": "🔥", "price": 3000,   "qi_bonus": 0, "qi_instant": 1200,   "desc": "Dùng ngay +1.200 LK"},
    {"id": "tuyet_lien_hoa","name": "Tuyết Liên Hoa",      "emoji": "❄️", "price": 8000,   "qi_instant": 1500, "qi_scale_realm": True, "desc": "Dùng ngay +Linh Khí (tùy cấp)"},
    {"id": "huyet_bo_de",   "name": "Huyết Bồ Đề",         "emoji": "🩸", "price": 25000,  "qi_bonus": 0, "qi_instant": 12000,  "desc": "Dùng ngay +12.000 LK"},
    {"id": "vay_rong",      "name": "Vảy Rồng",            "emoji": "🐉", "price": 100000, "qi_bonus": 0, "qi_instant": 60000,  "desc": "Dùng ngay +60.000 LK"},
    {"id": "tu_hon_chau",   "name": "Tụ Hồn Châu",         "emoji": "💠", "price": 39, "currency": "stones_mid", "qi_bonus": 0, "qi_instant": 220000, "desc": "Dùng ngay +220.000 LK"},
    {"id": "thien_tinh_thach","name": "Thiên Tinh Thạch",  "emoji": "🌠", "price": 112, "currency": "stones_mid", "qi_bonus": 0, "qi_instant": 900000, "desc": "Dùng ngay +900.000 LK"},
    {"id": "ngoc_tran_co",  "name": "Ngọc Trận Cơ",        "emoji": "🔷", "price": 1500,   "qi_bonus": 0, "qi_instant": 0,      "desc": "Tế luyện Trận Pháp (lệnh tp)"},
    {"id": "ngoc_10",       "name": "Ngọc Đổi Huyết Mạch", "emoji": "💎", "price": 134, "currency": "stones_mid", "qi_bonus": 0, "qi_instant": 0, "hm_reroll": True,
     "desc": "Đổi ngẫu nhiên sang 1 dòng Huyết Mạch khác của Đạo (lệnh sd)"},
    {"id": "dan_doi_the_chat", "name": "Đan Đổi Thể Chất", "emoji": "🧬", "price": 168, "currency": "stones_mid", "qi_bonus": 0, "qi_instant": 0, "tc_reroll": True,
     "desc": "Random lại Thể Chất (không ra Thể Chất Thần Phẩm/ẩn)."},
    {"id": "15", "name": "Tẩy Tủy Đan", "emoji": "🔄", "price": 999, "currency": "stones_mid", "qi_bonus": 0, "qi_instant": 0, "tay_tuy_reroll": True,
     "desc": "Tẩy tủy đổi cốt: random lại CẢ Linh Căn lẫn Thể Chất. Cơ hội cực nhỏ (0.0001%/Thể Chất) lĩnh ngộ Thương Thiên Bá Thể/Thái Thượng Di Thể — 2 Thể Chất Thần Phẩm mạnh nhất game."},
    {"id": "tinh_the_sat_y", "name": "Tinh Thể Sát Ý", "emoji": "🔴", "price": 15, "currency": "stones_mid",
     "desc": "Nguyên liệu tu luyện Thần Hồn (lệnh thanhon)"},
]
DAN_DUOC_SHOP = [
    {"id": "hoilinh_pham", "name": "Hồi Linh Đan (Phàm Phẩm)", "emoji": "💊", "price": 5000,   "qi_instant": 2000,   "desc": "Dùng ngay +2.000 LK"},
    {"id": "hoilinh_linh", "name": "Hồi Linh Đan (Linh Phẩm)", "emoji": "💊", "price": 15000,  "qi_instant": 8000,   "desc": "Dùng ngay +8.000 LK"},
    {"id": "hoilinh_dia",  "name": "Hồi Linh Đan (Địa Phẩm)",  "emoji": "💊", "price": 50000,  "qi_instant": 30000,  "desc": "Dùng ngay +30.000 LK"},
    {"id": "hoilinh_thien","name": "Hồi Linh Đan (Thiên Phẩm)","emoji": "💊", "price": 200000, "qi_instant": 150000, "desc": "Dùng ngay +150.000 LK"},
    {"id": "tulinh_pham",  "name": "Tụ Linh Đan (Phàm Phẩm)", "emoji": "🍃", "price": 20000,  "bq_bonus_pct": 15,  "desc": "+15% hiệu quả Bế Quan kế tiếp"},
    {"id": "tulinh_linh",  "name": "Tụ Linh Đan (Linh Phẩm)", "emoji": "🍃", "price": 60000,  "bq_bonus_pct": 35,  "desc": "+35% hiệu quả Bế Quan kế tiếp"},
    {"id": "tulinh_dia",   "name": "Tụ Linh Đan (Địa Phẩm)",  "emoji": "🍃", "price": 150000, "bq_bonus_pct": 70,  "desc": "+70% hiệu quả Bế Quan kế tiếp"},
    {"id": "tulinh_thien", "name": "Tụ Linh Đan (Thiên Phẩm)","emoji": "🍃", "price": 45, "currency": "stones_mid", "bq_bonus_pct": 120, "desc": "+120% hiệu quả Bế Quan kế tiếp"},
    {"id": "thamhiem_pham","name": "Thám Hiểm Đan (Phàm Phẩm)", "emoji": "🧭", "price": 15000,  "bicanh_bonus_pct": 20,  "desc": "+20% hiệu ứng Bí Cảnh kế tiếp"},
    {"id": "thamhiem_linh","name": "Thám Hiểm Đan (Linh Phẩm)", "emoji": "🧭", "price": 60000,  "bicanh_bonus_pct": 50,  "desc": "+50% hiệu ứng Bí Cảnh kế tiếp"},
    {"id": "thamhiem_dia", "name": "Thám Hiểm Đan (Địa Phẩm)",  "emoji": "🧭", "price": 150000, "bicanh_bonus_pct": 100, "desc": "+100% hiệu ứng Bí Cảnh kế tiếp"},
    {"id": "thamhiem_thien","name": "Thám Hiểm Đan (Thiên Phẩm)","emoji": "🧭", "price": 45, "currency": "stones_mid", "bicanh_bonus_pct": 200, "desc": "+200% hiệu ứng Bí Cảnh kế tiếp"},
    {"id": "tichthach_pham", "name": "Tích Thạch Đan (Phàm Phẩm)", "emoji": "🪨", "price": 15000,  "bq_stone_bonus_pct": 15,  "desc": "+15% Linh Thạch Bế Quan kế tiếp"},
    {"id": "tichthach_linh", "name": "Tích Thạch Đan (Linh Phẩm)", "emoji": "🪨", "price": 50000,  "bq_stone_bonus_pct": 35,  "desc": "+35% Linh Thạch Bế Quan kế tiếp"},
    {"id": "tichthach_dia",  "name": "Tích Thạch Đan (Địa Phẩm)",  "emoji": "🪨", "price": 130000, "bq_stone_bonus_pct": 70,  "desc": "+70% Linh Thạch Bế Quan kế tiếp"},
    {"id": "tichthach_thien","name": "Tích Thạch Đan (Thiên Phẩm)","emoji": "🪨", "price": 39, "currency": "stones_mid", "bq_stone_bonus_pct": 120, "desc": "+120% Linh Thạch Bế Quan kế tiếp"},
    {"id": "hoihuyet_pham", "name": "Hồi Huyết Đan (Phàm Phẩm)", "emoji": "🩸", "price": 8000,  "the_luc_instant": 20,  "desc": "Hồi phục +20 Thể Lực"},
    {"id": "hoihuyet_linh", "name": "Hồi Huyết Đan (Linh Phẩm)", "emoji": "🩸", "price": 20000, "the_luc_instant": 40,  "desc": "Hồi phục +40 Thể Lực"},
    {"id": "hoihuyet_dia",  "name": "Hồi Huyết Đan (Địa Phẩm)",  "emoji": "🩸", "price": 45000, "the_luc_instant": 70,  "desc": "Hồi phục +70 Thể Lực"},
    {"id": "hoihuyet_thien","name": "Hồi Huyết Đan (Thiên Phẩm)","emoji": "🩸", "price": 90000, "the_luc_instant": 100, "desc": "Hồi phục +100 Thể Lực"},
    {"id": "tukhoang_pham", "name": "Tụ Khoáng Đan (Phàm Phẩm)", "emoji": "⛏️", "price": 15000,  "mine_bonus_pct": 15,  "desc": "+15% Linh Thạch Khai Thác kế tiếp"},
    {"id": "tukhoang_linh", "name": "Tụ Khoáng Đan (Linh Phẩm)", "emoji": "⛏️", "price": 50000,  "mine_bonus_pct": 35,  "desc": "+35% Linh Thạch Khai Thác kế tiếp"},
    {"id": "tukhoang_dia",  "name": "Tụ Khoáng Đan (Địa Phẩm)",  "emoji": "⛏️", "price": 130000, "mine_bonus_pct": 70,  "desc": "+70% Linh Thạch Khai Thác kế tiếp"},
    {"id": "tukhoang_thien","name": "Tụ Khoáng Đan (Thiên Phẩm)","emoji": "⛏️", "price": 39, "currency": "stones_mid", "mine_bonus_pct": 120, "desc": "+120% Linh Thạch Khai Thác kế tiếp"},
    {"id": "tocdo_the",     "name": "Thẻ Tốc Độ",         "emoji": "📜", "price": 150000, "exp_rate_pct": 100, "exp_rate_minutes": 1440, "desc": "EXP Rate +100% (TL/BQ/BC), cộng dồn 1440p/thẻ"},
    {"id": "phagioi_pham",  "name": "Phá Giới Đan (Phàm Phẩm)", "emoji": "☯️", "price": 30000,  "dotpha_insight": 1, "desc": "Miễn 1 lượt tẩu hỏa khi đột phá"},
    {"id": "phagioi_linh",  "name": "Phá Giới Đan (Linh Phẩm)", "emoji": "☯️", "price": 90000,  "dotpha_insight": 2, "desc": "Miễn 2 lượt tẩu hỏa khi đột phá"},
    {"id": "phagioi_dia",   "name": "Phá Giới Đan (Địa Phẩm)",  "emoji": "☯️", "price": 220000, "dotpha_insight": 4, "desc": "Miễn 4 lượt tẩu hỏa khi đột phá"},
    {"id": "phagioi_thien", "name": "Phá Giới Đan (Thiên Phẩm)","emoji": "☯️", "price": 62, "currency": "stones_mid", "dotpha_insight": 7, "desc": "Miễn 7 lượt tẩu hỏa khi đột phá"},
    {"id": "dotphadan_pham",  "name": "Đột Phá Đan (Phàm Phẩm)", "emoji": "💊", "price": 25000,  "dotpha_rate_pct": 10, "desc": "Tăng 10% tỉ lệ đột phá thành công (cộng dồn)"},
    {"id": "dotphadan_linh",  "name": "Đột Phá Đan (Linh Phẩm)", "emoji": "💊", "price": 75000,  "dotpha_rate_pct": 25, "desc": "Tăng 25% tỉ lệ đột phá thành công (cộng dồn)"},
    {"id": "dotphadan_dia",   "name": "Đột Phá Đan (Địa Phẩm)",  "emoji": "💊", "price": 180000, "dotpha_rate_pct": 50, "desc": "Tăng 50% tỉ lệ đột phá thành công (cộng dồn)"},
    {"id": "dotphadan_thien", "name": "Đột Phá Đan (Thiên Phẩm)","emoji": "💊", "price": 50, "currency": "stones_mid", "dotpha_rate_pct": 90, "desc": "Tăng 90% tỉ lệ đột phá thành công (cộng dồn)"},
    {"id": "hoisinh_pham",  "name": "Hồi Sinh Đan (Phàm Phẩm)", "emoji": "❤️‍🩹", "price": 10000,  "hp_pct_instant": 30,  "cure_tu_tran": True, "desc": "Hồi 30% HP, giải Tử Trận"},
    {"id": "hoisinh_linh",  "name": "Hồi Sinh Đan (Linh Phẩm)", "emoji": "❤️‍🩹", "price": 35000,  "hp_pct_instant": 60,  "cure_tu_tran": True, "desc": "Hồi 60% HP, giải Tử Trận"},
    {"id": "hoisinh_dia",   "name": "Hồi Sinh Đan (Địa Phẩm)",  "emoji": "💖", "price": 90000,  "hp_pct_instant": 100, "cure_tu_tran": True, "desc": "Hồi đầy HP, giải Tử Trận"},
    {"id": "hoisinh_thien", "name": "Hồi Sinh Đan (Thiên Phẩm)","emoji": "💗", "price": 250000, "hp_pct_instant": 100, "cure_tu_tran": True, "injury_cure": True, "desc": "Hồi đầy HP, giải Tử Trận + Trọng Thương"},
]
TP_ACTIVATE_COST    = 10
TP_ACTIVATE_MINUTES = 180
TRAN_PHAP_LIST = [
    {
        "id": "tulinh", "name": "Tụ Linh Bát Quái Trận",
        "emoji": "🌀", "color": COLOR_GREEN,
        "effect": "bq_exp", "pct": 30.0,
        "desc": "Tăng % EXP Linh Khí nhận được khi Bế Quan AFK",
    },
    {
        "id": "longuy", "name": "Long Uy Trận",
        "emoji": "🐉", "color": COLOR_RED,
        "effect": "combat", "atk": 60, "def": 40,
        "desc": "Tăng thẳng Công/Thủ hiển thị ở Chỉ Số Tiên Nhân",
    },
    {
        "id": "bangtuyet", "name": "Băng Tuyết Hàn Trận",
        "emoji": "❄️", "color": COLOR_YELLOW,
        "effect": "bq_stone", "pct": 24.0,
        "desc": "Tăng % Linh Thạch nhận được khi Bế Quan AFK",
    },
    {
        "id": "tuhon", "name": "Tụ Hồn Trận",
        "emoji": "👻", "color": COLOR_ORANGE,
        "effect": "mine", "pct": 18.0,
        "desc": "Tăng % Linh Thạch khi Khai Thác Linh Mạch",
    },
]
def _tranphap_by_id(tp_id):
    for tp in TRAN_PHAP_LIST:
        if tp["id"] == tp_id:
            return tp
    return None
def _tranphap_by_effect(effect_key):
    for tp in TRAN_PHAP_LIST:
        if tp["effect"] == effect_key:
            return tp
    return None
def _tranphap_by_keyword(text):
    text = (text or "").strip().lower()
    if not text:
        return None
    for tp in TRAN_PHAP_LIST:
        if tp["id"] == text:
            return tp
    for tp in TRAN_PHAP_LIST:
        if text in tp["name"].lower().replace(" ", ""):
            return tp
    return None
def _tp_active(p):
    active = p.get("tp_active")
    if not isinstance(active, dict):
        active = {}
        p["tp_active"] = active
    return active
def _tp_is_active(p, tp_id):
    return _tp_active(p).get(tp_id, 0) > int(time.time())
def _tranphap_effect_pct(p, effect_key):
    tp = _tranphap_by_effect(effect_key)
    if not tp or not _tp_is_active(p, tp["id"]):
        return 0.0
    return tp.get("pct", 0.0)
def _tranphap_combat_bonus(p):
    tp = _tranphap_by_effect("combat")
    if not tp or not _tp_is_active(p, tp["id"]):
        return 0, 0
    return tp.get("atk", 0), tp.get("def", 0)
def _random_ngoc_tran_co_qty(max_tier=2):
    return random.randint(2, 4) * max(1, max_tier)
PHAO_BAO_SHOP = [
    {"id": "kiem_go",    "name": "Gỗ Kiếm",              "emoji": "🪵", "price": 500,    "atk_bonus": 10,   "def_bonus": 0,    "desc": "Kiếm gỗ thô sơ, +10 công"},
    {"id": "kiem_sat",   "name": "Sắt Kiếm",             "emoji": "⚔️", "price": 2000,   "atk_bonus": 35,   "def_bonus": 5,    "desc": "Kiếm sắt bình thường, +35 công +5 thủ"},
    {"id": "ao_vai",     "name": "Vải Bào",               "emoji": "👘", "price": 1500,   "atk_bonus": 0,    "def_bonus": 25,   "desc": "Áo vải thô, +25 thủ"},
    {"id": "kiem_linh",  "name": "Linh Kiếm Cấp 1",      "emoji": "🗡️", "price": 8000,   "atk_bonus": 100,  "def_bonus": 20,   "desc": "Kiếm linh cơ bản, +100 công +20 thủ"},
    {"id": "giap_linh",  "name": "Linh Giáp Cấp 1",      "emoji": "🛡️", "price": 8000,   "atk_bonus": 20,   "def_bonus": 100,  "desc": "Giáp linh cơ bản, +20 công +100 thủ"},
    {"id": "kiem_linh2", "name": "Linh Kiếm Cấp 2",      "emoji": "⚡", "price": 30000,  "atk_bonus": 350,  "def_bonus": 60,   "desc": "Kiếm linh cấp 2, +350 công +60 thủ"},
    {"id": "giap_linh2", "name": "Linh Giáp Cấp 2",      "emoji": "🔵", "price": 30000,  "atk_bonus": 60,   "def_bonus": 350,  "desc": "Giáp linh cấp 2, +60 công +350 thủ"},
    {"id": "thanthu",    "name": "Thần Thú Nhẫn",         "emoji": "💍", "price": 80000,  "atk_bonus": 500,  "def_bonus": 500,  "desc": "Nhẫn thần thú, +500 công +500 thủ",
     "active_skill": {"name": "Thần Thú Hộ Thể", "counter_chance": 0.20, "hurt_mult": 1.6,
                       "desc": "20% cơ hội cưỡng thắng khi thua cảnh giới, nhưng chịu trọng thương gấp 1.6x"}},
    {"id": "hoan_kiem",  "name": "Hoàn Thiên Thần Kiếm",  "emoji": "🌟", "price": 34, "currency": "stones_mid", "atk_bonus": 2000, "def_bonus": 500,  "desc": "Kiếm thần huyền thoại, +2000 công +500 thủ",
     "active_skill": {"name": "Nhất Kiếm Phá Thiên", "counter_chance": 0.30, "hurt_mult": 1.8,
                       "desc": "30% cơ hội cưỡng thắng khi thua cảnh giới, nhưng chịu trọng thương gấp 1.8x"}},
    {"id": "tien_giap",  "name": "Tiên Thiên Thần Giáp",  "emoji": "👑", "price": 34, "currency": "stones_mid", "atk_bonus": 500,  "def_bonus": 2000, "desc": "Giáp tiên huyền thoại, +500 công +2000 thủ",
     "active_skill": {"name": "Tiên Thiên Bất Hoại", "counter_chance": 0.30, "hurt_mult": 1.7,
                       "desc": "30% cơ hội cưỡng thắng khi thua cảnh giới, nhưng chịu trọng thương gấp 1.7x"}},
    {"id": "vo_ji_kiem", "name": "Vô Cực Thần Kiếm",      "emoji": "☄️", "price": 168, "currency": "stones_mid", "atk_bonus": 10000,"def_bonus": 2000, "desc": "Bảo kiếm tối thượng, +10000 công +2000 thủ",
     "active_skill": {"name": "Vô Cực Nhất Kích", "counter_chance": 0.45, "hurt_mult": 2.0,
                       "desc": "45% cơ hội cưỡng thắng khi thua cảnh giới, nhưng chịu trọng thương gấp 2.0x"}},
    {"id": "mu_vai",     "name": "Vải Mũ",                "emoji": "🧢", "price": 1200,   "atk_bonus": 5,    "def_bonus": 15,   "desc": "Mũ vải sơ sài, +5 công +15 thủ"},
    {"id": "mu_linh1",   "name": "Linh Mũ Cấp 1",         "emoji": "🎩", "price": 9000,   "atk_bonus": 40,   "def_bonus": 90,   "desc": "Mũ linh cơ bản, +40 công +90 thủ"},
    {"id": "mu_linh2",   "name": "Linh Mũ Cấp 2",         "emoji": "👒", "price": 32000,  "atk_bonus": 120,  "def_bonus": 300,  "desc": "Mũ linh cấp 2, +120 công +300 thủ"},
    {"id": "mu_tien",    "name": "Tiên Miện Quan",         "emoji": "👑", "price": 45, "currency": "stones_mid", "atk_bonus": 800, "def_bonus": 1500, "desc": "Miện tiên gia, +800 công +1500 thủ"},
    {"id": "vong_ngoc",  "name": "Ngọc Bích Vòng",         "emoji": "📿", "price": 6000,   "atk_bonus": 60,   "def_bonus": 60,   "desc": "Vòng ngọc bích thô, +60 công +60 thủ"},
    {"id": "vong_linh",  "name": "Linh Nhẫn Cấp 2",        "emoji": "💍", "price": 35000,  "atk_bonus": 250,  "def_bonus": 250,  "desc": "Nhẫn linh cấp 2, +250 công +250 thủ"},
    {"id": "gang_vai",   "name": "Găng Vải Thô",           "emoji": "🧤", "price": 1200,   "atk_bonus": 20,   "def_bonus": 5,    "desc": "Găng vải sơ sài, +20 công +5 thủ"},
    {"id": "gang_linh1", "name": "Linh Găng Cấp 1",        "emoji": "🥊", "price": 9000,   "atk_bonus": 100,  "def_bonus": 20,   "desc": "Găng linh cơ bản, +100 công +20 thủ"},
    {"id": "gang_linh2", "name": "Linh Găng Cấp 2",        "emoji": "🥋", "price": 32000,  "atk_bonus": 320,  "def_bonus": 60,   "desc": "Găng linh cấp 2, +320 công +60 thủ"},
    {"id": "giay_vai",   "name": "Giày Vải Thô",           "emoji": "👟", "price": 1200,   "atk_bonus": 5,    "def_bonus": 20,   "desc": "Giày vải sơ sài, +5 công +20 thủ"},
    {"id": "giay_linh1", "name": "Linh Giày Cấp 1",        "emoji": "👞", "price": 9000,   "atk_bonus": 20,   "def_bonus": 100,  "desc": "Giày linh cơ bản, +20 công +100 thủ"},
    {"id": "giay_linh2", "name": "Linh Giày Cấp 2",        "emoji": "👢", "price": 32000,  "atk_bonus": 60,   "def_bonus": 320,  "desc": "Giày linh cấp 2, +60 công +320 thủ"},
    {"id": "a_supreme_1", "name": "Huyền Thiên Thánh Khải", "emoji": "🛡️", "pham": "Thượng Cổ", "price": 560000, "currency": "stones_high",
     "def_bonus": 500000,   "hp_bonus": 3000000,  "speed_bonus": 20000,
     "lifesteal_pct": 8,  "dmg_reduction_pct": 15,
     "desc": "Thánh khải hấp thu linh khí thiên địa, hộ thể bất diệt."},
    {"id": "a_supreme_2", "name": "Cửu U Ma Khải",          "emoji": "🛡️", "pham": "Thượng Cổ", "price": 800000, "currency": "stones_high",
     "def_bonus": 700000,   "hp_bonus": 5000000,  "atk_bonus": 150000,
     "lifesteal_pct": 12, "reflect_pct": 20,
     "desc": "Ma khải sinh ra từ Cửu U, càng chiến càng mạnh."},
    {"id": "a_supreme_3", "name": "Hỗn Độn Đế Khải",        "emoji": "🛡️", "pham": "Thần Thoại", "price": 1360000, "currency": "stones_high",
     "def_bonus": 1000000,  "hp_bonus": 8000000,  "atk_bonus": 300000,
     "lifesteal_pct": 18, "dmg_reduction_pct": 25,
     "desc": "Đế khải do Hỗn Độn thai nghén, cứng như thiên đạo."},
    {"id": "a_supreme_4", "name": "Thái Sơ Thần Khải",      "emoji": "🛡️", "pham": "Thần Thoại", "price": 2000000, "currency": "stones_high",
     "def_bonus": 1500000,  "hp_bonus": 10000000, "speed_bonus": 80000,
     "lifesteal_pct": 20, "dodge_bonus_pct": 20,
     "desc": "Khải giáp thời Thái Sơ, thần binh khó lưu dấu vết."},
    {"id": "a_supreme_5", "name": "Vạn Kiếp Tiên Khải",     "emoji": "🛡️", "pham": "Thần Thoại", "price": 3360000, "currency": "stones_high",
     "def_bonus": 2000000,  "hp_bonus": 15000000, "atk_bonus": 500000,
     "lifesteal_pct": 25, "crit_resist_pct": 35,
     "desc": "Trải qua vạn kiếp mà không hề tổn hại."},
    {"id": "a_supreme_6", "name": "Thiên Mệnh Đế Khải",     "emoji": "🛡️", "pham": "Thần Thoại", "price": 4800000, "currency": "stones_high",
     "def_bonus": 2500000,  "hp_bonus": 18000000, "speed_bonus": 120000,
     "lifesteal_pct": 28, "armor_pierce_pct": 20,
     "desc": "Khải giáp được Thiên Đạo ban phúc, sở hữu linh tính cực mạnh."},
    {"id": "a_supreme_7", "name": "Hồng Hoang Cổ Khải",     "emoji": "🛡️", "pham": "Thái Cổ", "price": 6800000, "currency": "stones_high",
     "def_bonus": 3500000,  "hp_bonus": 25000000, "atk_bonus": 800000,
     "lifesteal_pct": 30, "reflect_pct": 35,
     "desc": "Cổ khải còn sót lại từ thời Hồng Hoang sơ khai."},
    {"id": "a_supreme_8", "name": "Vô Tận Thần Khải",       "emoji": "🛡️", "pham": "Thái Cổ", "price": 10400000, "currency": "stones_high",
     "def_bonus": 5000000,  "hp_bonus": 35000000, "speed_bonus": 200000,
     "lifesteal_pct": 35, "dmg_reduction_pct": 40,
     "desc": "Sức mạnh vô tận, càng chiến càng kiên cố."},
    {"id": "a_supreme_9", "name": "Luân Hồi Đế Khải",       "emoji": "🛡️", "pham": "Chí Tôn", "price": 16800000, "currency": "stones_high",
     "def_bonus": 7500000,  "hp_bonus": 50000000, "atk_bonus": 1500000,
     "lifesteal_pct": 40, "reflect_pct": 45,
     "desc": "Đế khải dung hợp sức mạnh luân hồi, áp chế vạn linh."},
    {"id": "a_supreme_10", "name": "Vĩnh Hằng Thiên Khải",  "emoji": "🛡️", "pham": "Vĩnh Hằng", "price": 33600000, "currency": "stones_high",
     "def_bonus": 10000000, "hp_bonus": 80000000, "atk_bonus": 2500000, "speed_bonus": 300000,
     "lifesteal_pct": 50, "armor_pierce_pct": 40, "reflect_pct": 50, "dmg_reduction_pct": 60, "dodge_bonus_pct": 35,
     "desc": "Khải giáp tối thượng của Thiên Đế đời đầu, tương truyền chỉ tồn tại duy nhất một kiện trong Tam Giới."},
    {"id": "h_supreme_1", "name": "Thiên Khuyết Miện",  "emoji": "👑", "pham": "Thượng Cổ", "price": 30000,
     "def_bonus": 250000, "hp_bonus": 1800000, "atk_bonus": 80000,
     "crit_bonus_pct": 15, "accuracy_bonus_pct": 15,
     "desc": "Miện của Thiên Khuyết Thần Cung, uy áp chấn nhiếp bát phương."},
    {"id": "h_supreme_2", "name": "Hồng Mông Thiên Miện", "emoji": "👑", "pham": "Thượng Cổ", "price": 80000,
     "def_bonus": 350000, "hp_bonus": 2500000, "speed_bonus": 20000,
     "crit_bonus_pct": 20, "lifesteal_pct": 8,
     "desc": "Được rèn từ Hồng Mông Thần Thạch."},
    {"id": "h_supreme_3", "name": "Vô Thượng Đế Miện", "emoji": "👑", "pham": "Thần Thoại", "price": 336, "currency": "stones_mid",
     "def_bonus": 500000, "hp_bonus": 4000000, "atk_bonus": 200000,
     "crit_bonus_pct": 30, "accuracy_bonus_pct": 20,
     "desc": "Biểu tượng của Đế Quân chí cao."},
    {"id": "h_supreme_4", "name": "Thái Hư Tiên Miện", "emoji": "👑", "pham": "Thần Thoại", "price": 896, "currency": "stones_mid",
     "def_bonus": 700000, "hp_bonus": 6000000, "speed_bonus": 50000,
     "crit_bonus_pct": 40, "luck_bonus": 50,
     "desc": "Hấp thu Thái Hư chi lực, soi thấu thiên cơ."},
    {"id": "h_supreme_5", "name": "Cửu Tiêu Thần Miện", "emoji": "👑", "pham": "Thần Thoại", "price": 2240, "currency": "stones_mid",
     "def_bonus": 1000000, "hp_bonus": 8500000, "atk_bonus": 450000,
     "crit_bonus_pct": 55, "lifesteal_pct": 12,
     "desc": "Tắm trong Cửu Tiêu Thần Lôi suốt vạn năm."},
    {"id": "h_supreme_6", "name": "Khởi Nguyên Thánh Miện", "emoji": "👑", "pham": "Thái Cổ", "price": 5600, "currency": "stones_mid",
     "def_bonus": 1500000, "hp_bonus": 12000000, "atk_bonus": 700000,
     "crit_bonus_pct": 70, "dodge_bonus_pct": 20,
     "desc": "Sinh ra từ thời Khởi Nguyên, linh lực vô tận."},
    {"id": "h_supreme_7", "name": "Vĩnh Dạ Đế Miện", "emoji": "👑", "pham": "Thái Cổ", "price": 240, "currency": "stones_high",
     "def_bonus": 2000000, "hp_bonus": 18000000, "atk_bonus": 1000000,
     "crit_bonus_pct": 90, "lifesteal_pct": 18,
     "desc": "Mang theo uy danh của Vĩnh Dạ Đại Đế."},
    {"id": "h_supreme_8", "name": "Thái Nhất Hoàng Miện", "emoji": "👑", "pham": "Chí Tôn", "price": 800, "currency": "stones_high",
     "def_bonus": 3000000, "hp_bonus": 28000000, "atk_bonus": 1500000,
     "crit_bonus_pct": 120, "accuracy_bonus_pct": 35,
     "desc": "Hoàng miện duy nhất của Thái Nhất Thần Chủ."},
    {"id": "h_supreme_9", "name": "Vạn Cổ Tiên Miện", "emoji": "👑", "pham": "Chí Tôn", "price": 2400, "currency": "stones_high",
     "def_bonus": 4500000, "hp_bonus": 40000000, "atk_bonus": 2500000,
     "crit_bonus_pct": 160, "lifesteal_pct": 25, "dodge_bonus_pct": 30,
     "desc": "Chứng nhân của vô số kỷ nguyên hưng suy."},
    {"id": "h_supreme_10", "name": "Chư Thiên Thánh Miện", "emoji": "👑", "pham": "Vĩnh Hằng", "price": 8000, "currency": "stones_high",
     "def_bonus": 6000000, "hp_bonus": 60000000, "atk_bonus": 4000000, "speed_bonus": 250000,
     "crit_bonus_pct": 220, "lifesteal_pct": 35, "accuracy_bonus_pct": 50, "dodge_bonus_pct": 40, "crit_resist_pct": 45,
     "desc": "Miện chí tôn của Chư Thiên, tương truyền chỉ người thống lĩnh vạn giới mới đủ tư cách đội lên."},
]
THU_CUNG_SHOP = [
    {"id": "meo_linh",    "name": "Linh Miêu",        "emoji": "🐱", "price": 3000,    "qi_multi": 1.05, "atk_bonus": 0,    "desc": "Mèo linh nhỏ nhắn, +5% linh khí tu luyện"},
    {"id": "rong_nho",    "name": "Tiểu Long",         "emoji": "🐉", "price": 10000,   "qi_multi": 1.10, "atk_bonus": 50,   "desc": "Rồng nhỏ dễ thương, +10% LK +50 công"},
    {"id": "phuong",      "name": "Linh Phụng",        "emoji": "🦅", "price": 25000,   "qi_multi": 1.15, "atk_bonus": 100,  "desc": "Phụng hoàng linh, +15% LK +100 công"},
    {"id": "ho_bach",     "name": "Bạch Hổ",           "emoji": "🐯", "price": 50000,   "qi_multi": 1.10, "atk_bonus": 300,  "desc": "Hổ trắng thần mãnh, +10% LK +300 công"},
    {"id": "quy_linh",    "name": "Linh Quy",          "emoji": "🐢", "price": 40000,   "qi_multi": 1.08, "atk_bonus": 0,    "def_bonus": 400, "desc": "Rùa thần trường thọ, +8% LK +400 thủ"},
    {"id": "xich_long",   "name": "Xích Long",         "emoji": "🔴", "price": 100000,  "qi_multi": 1.20, "atk_bonus": 500,  "desc": "Rồng đỏ thần uy, +20% LK +500 công"},
    {"id": "tuong_quy",   "name": "Huyền Quy Thần Thú","emoji": "🌀", "price": 200000,  "qi_multi": 1.15, "atk_bonus": 0,    "def_bonus": 1500,"desc": "Quy thần cổ đại, +15% LK +1500 thủ"},
    {"id": "kim_long",    "name": "Kim Long",           "emoji": "⭐", "price": 500000,  "qi_multi": 1.30, "atk_bonus": 2000, "def_bonus": 500, "desc": "Rồng vàng thần thoại, +30% LK +2000 công +500 thủ"},
    {"id": "tien_he",     "name": "Tiên Hạc",           "emoji": "🕊️", "price": 150000,  "qi_multi": 1.25, "atk_bonus": 200,  "desc": "Hạc tiên thoát tục, +25% LK +200 công"},
    {"id": "chaos_beast", "name": "Hỗn Độn Thú",       "emoji": "🌌", "price": 2000000, "qi_multi": 1.50, "atk_bonus": 5000, "def_bonus": 5000,"desc": "Thần thú hỗn độn, +50% LK +5000 công +5000 thủ"},
]
VIP_SHOP = [
    {"id": "w1",         "name": "Thiết Kiếm",            "emoji": "⚔️", "price": 100,    "atk_bonus": 50,    "crit_bonus_pct": 1,                                  "desc": "Kiếm sắt thường, trang bị cơ bản cho người mới nhập môn."},
    {"id": "w2",         "name": "Thanh Phong Kiếm",       "emoji": "⚔️", "price": 500,    "atk_bonus": 150,   "crit_bonus_pct": 2,  "speed_bonus": 10,               "desc": "Kiếm nhẹ tựa gió, tăng tốc độ ra đòn."},
    {"id": "w3",         "name": "Huyết Đao",             "emoji": "⚔️", "price": 1500,   "atk_bonus": 300,   "crit_bonus_pct": 5,  "hp_bonus": -100,                "desc": "Đao tà khí, tăng mạnh sát thương nhưng hao tổn sinh lực."},
    {"id": "w4",         "name": "Lôi Thần Búa",           "emoji": "⚔️", "price": 5000,   "atk_bonus": 1000,  "crit_bonus_pct": 10, "def_bonus": 50,                 "desc": "Búa thần chứa sấm sét, sức công phá hủy diệt."},
    {"id": "w5",         "name": "Hỏa Long Kiếm",          "emoji": "⚔️", "price": 10000,  "atk_bonus": 2500,  "crit_bonus_pct": 15, "hp_bonus": 500,                 "desc": "Kiếm rèn từ vảy rồng lửa, thiêu đốt mọi kẻ thù."},
    {"id": "w6",         "name": "Băng Phách Thần Châm",   "emoji": "⚔️", "price": 20000,  "atk_bonus": 5000,  "crit_bonus_pct": 30, "speed_bonus": 50,               "desc": "Châm lạnh thấu xương, tấn công điểm yếu (Crit cao)."},
    {"id": "w7",         "name": "Hiên Viên Kiếm",         "emoji": "⚔️", "price": 50000,  "atk_bonus": 10000, "def_bonus": 2000,                                      "desc": "Thánh kiếm của hoàng đế, mang lại may mắn và sức mạnh."},
    {"id": "w_ice_1",    "name": "Băng Vũ Kiếm",           "emoji": "⚔️", "price": 250,    "atk_bonus": 90,    "crit_bonus_pct": 1,  "speed_bonus": 5,                "desc": "Kiếm băng phách sơ cấp, chém ra hơi lạnh."},
    {"id": "w_thunder_1","name": "Lôi Đình Trượng",        "emoji": "⚔️", "price": 6000,   "atk_bonus": 1600,  "crit_bonus_pct": 12,                                  "desc": "Trượng chứa sấm sét, tê liệt kẻ thù."},
    {"id": "w_mid_1",    "name": "Thất Tinh Kiếm",         "emoji": "⚔️", "price": 90000,  "atk_bonus": 30000, "crit_bonus_pct": 20, "speed_bonus": 100,              "desc": "Kiếm khắc bảy ngôi sao, dẫn động tinh lực."},
    {"id": "w_mid_2",    "name": "Phá Thiên Kích",         "emoji": "⚔️", "price": 200000, "atk_bonus": 75000, "crit_bonus_pct": 25, "def_bonus": 5000,               "desc": "Kích phá vỡ bầu trời, sức mạnh kinh hoàng."},
    {"id": "w_mid_3",    "name": "Cửu Kiếp Kiếm",          "emoji": "⚔️", "price": 350000, "atk_bonus": 130000,"crit_bonus_pct": 30, "speed_bonus": 500, "lifesteal_pct": 2, "desc": "Kiếm qua chín kiếp luân hồi, sát khí ngút trời."},
    {"id": "w_nho_1",    "name": "Thiên Quan Bút",         "emoji": "🖌️", "price": 8000,   "atk_bonus": 5000,  "def_bonus": 500,                                      "desc": "Bút lông ngự ban, nét chữ chứa hạo nhiên khí."},
    {"id": "w_nho_2",    "name": "Xuân Thu Bút",           "emoji": "🖌️", "price": 100000, "atk_bonus": 40000, "def_bonus": 2000,                                      "desc": "Bút viết nên lịch sử, trấn áp tà ma."},
    {"id": "w_lo_1",     "name": "Giấy Vệ Sinh Bạch Kim",  "emoji": "🧻", "price": 40000,  "atk_bonus": 15000, "crit_bonus_pct": 25, "speed_bonus": 300, "hp_bonus": -5000, "desc": "Lau dọn mọi vết tích, tốc độ vung vẩy cực nhanh."},
]
CONG_PHAP_SHOP = [
    {"id": "200", "name": "Nhập Môn Dưỡng Khí Quyết", "emoji": "📘", "price": 500,
     "desc": "Công Pháp nhập môn, ai cũng lĩnh ngộ được, hiệu quả nhẹ nhàng.",
     "bonus_dao": {"default": {"hp": 5}}},
    {"id": "201", "name": "Trường Xuân Công",        "emoji": "📘", "price": 1500,
     "desc": "Tăng 30 phút tu luyện mỗi ngày.",
     "bonus_dao": {"default": {"hp": 10}}},
    {"id": "202", "name": "Tụ Linh Quyết",           "emoji": "📗", "price": 2500,
     "desc": "Tăng 10% tốc độ tu luyện.",
     "bonus_dao": {"default": {"spd": 3}}},
    {"id": "203", "name": "Kim Cương Bất Hoại",      "emoji": "📙", "price": 4000,
     "desc": "Giảm 20% tỷ lệ bị thương.",
     "bonus_dao": {"default": {"def": 15}}},
    {"id": "204", "name": "Thiên Diễn Thần Toán",    "emoji": "📕", "price": 6000,
     "desc": "Tăng 10 điểm Ngộ Tính.",
     "bonus_dao": {"default": {"luck": 10}}},
    {"id": "205", "name": "Bí Kíp: Huyết Tế Đại Pháp","emoji": "📓", "price": 9000,
     "desc": "Ma Đạo: +15% Tốc độ, +10% HP. Chính Đạo: +10% Tốc độ, -10% HP.",
     "bonus_dao": {"ma": {"spd": 8, "hp": 20}, "chinh": {"spd": 5, "hp": -10}, "default": {"spd": 4}}},
    {"id": "206", "name": "Bí Kíp: Thôn Thiên Ma Công","emoji": "📔", "price": 12000,
     "desc": "Ma Đạo: 30% tỷ lệ rơi vật phẩm Bí Cảnh. Chính Đạo: Trừ 20 Phúc Duyên.",
     "bonus_dao": {"ma": {"atk": 25, "luck": 15}, "chinh": {"atk": 5, "luck": -10}, "default": {"atk": 8}}},
    {"id": "207", "name": "Bí Kíp: Hạo Nhiên Chính Khí","emoji": "📒", "price": 15000,
     "desc": "Chính Đạo: Giảm 20% Rủi ro, +10% Sinh Lực. Ma Đạo: Giảm 10% Sát thương.",
     "bonus_dao": {"chinh": {"hp": 25, "def": 10}, "ma": {"atk": -10, "def": 15}, "default": {"def": 8}}},
    {"id": "208", "name": "Bí Kíp: Từ Bi Chú",       "emoji": "📖", "price": 15000,
     "desc": "Nho Đạo: +15% Phòng thủ, hồi nhẹ HP mỗi lượt. Yêu Đạo: +10% Sinh Lực.",
     "bonus_dao": {"nho": {"def": 20, "hp": 15}, "yeu": {"hp": 25}, "default": {"hp": 12}}},
    {"id": "209", "name": "Huyền Âm Quỷ Quyết",      "emoji": "📘", "price": 20000,
     "desc": "Quỷ Đạo: +20% Tốc độ, +8% Chí mạng. Đạo khác: +5% Tốc độ.",
     "bonus_dao": {"quy": {"spd": 15, "crit": 5}, "default": {"spd": 6}}},
    {"id": "210", "name": "Vạn Pháp Quy Tông",       "emoji": "📗", "price": 26000,
     "desc": "Tăng đều Công/Thủ cho mọi Đạo, không phân biệt hệ phái.",
     "bonus_dao": {"default": {"atk": 12, "def": 12}}},
    {"id": "211", "name": "Bí Kíp: Diệt Thế Ma Điển","emoji": "📙", "price": 34000,
     "desc": "Ma Đạo: +25% Sát thương bùng nổ. Chính/Nho Đạo: giảm hiệu quả 50%.",
     "bonus_dao": {"ma": {"atk": 30, "crit": 6}, "chinh": {"atk": 10}, "nho": {"atk": 8}, "default": {"atk": 10}}},
    {"id": "212", "name": "Cửu Chuyển Hồi Sinh Thuật","emoji": "📕", "price": 42000,
     "desc": "Yêu Đạo: +20% Sinh Lực tối đa. Lọ Đạo: +30 Vận Khí.",
     "bonus_dao": {"yeu": {"hp": 40}, "lo": {"luck": 30}, "default": {"hp": 15}}},
    {"id": "213", "name": "Thiên Cơ Bí Toán",        "emoji": "📓", "price": 55000,
     "desc": "Lọ Đạo: +10% Vận Khí và Bạo Kích. Đạo khác: +Vận Khí nhẹ.",
     "bonus_dao": {"lo": {"luck": 40, "crit": 8}, "default": {"luck": 15}}},
    {"id": "214", "name": "Phệ Huyết Chân Kinh",     "emoji": "📔", "price": 70000,
     "desc": "Ma/Quỷ Đạo: hút máu khi tấn công. Chính/Nho Đạo: hiệu quả yếu hơn.",
     "bonus_dao": {"ma": {"atk": 20, "hp": 15}, "quy": {"atk": 15, "spd": 10}, "default": {"atk": 10, "hp": 8}}},
    {"id": "215", "name": "Đại Đạo Vô Hình Kinh",    "emoji": "📖", "price": 90000,
     "desc": "Công Pháp tối thượng, tăng toàn diện mọi chỉ số cho mọi Đạo.",
     "bonus_dao": {"default": {"atk": 20, "def": 20, "hp": 20, "spd": 10, "luck": 20, "crit": 5}}},
    {"id": "216", "name": "Huyền Thiên Lôi Quyết",   "emoji": "📘", "price": 130000,
     "desc": "Tăng mạnh Tốc độ né đòn, hé lộ chút phản kích.",
     "bonus_dao": {"default": {"spd": 12, "crit": 4}}},
    {"id": "217", "name": "Bí Kíp: U Minh Giới Luật","emoji": "📗", "price": 170000,
     "desc": "Nho Đạo: phòng ngự vững chắc như thành trì. Đạo khác: phòng thủ nhẹ hơn.",
     "bonus_dao": {"nho": {"def": 35, "hp": 20}, "default": {"def": 14}}},
    {"id": "218", "name": "Thiên Ma Giải Thể Kinh",  "emoji": "📙", "price": 230000,
     "desc": "Ma Đạo: sát khí ngút trời. Đạo khác: công lực tăng nhẹ.",
     "bonus_dao": {"ma": {"atk": 45, "crit": 12}, "default": {"atk": 16}}},
    {"id": "219", "name": "Bích Lạc Tiên Kinh",      "emoji": "📕", "price": 300000,
     "desc": "Yêu Đạo: sinh mệnh dồi dào bậc nhất. Đạo khác: Sinh Lực tăng nhẹ.",
     "bonus_dao": {"yeu": {"hp": 55, "def": 18}, "default": {"hp": 20}}},
    {"id": "220", "name": "Vô Danh Kiếm Ý",          "emoji": "📓", "price": 400000,
     "desc": "Quỷ Đạo: thân pháp ảo diệu khôn lường. Đạo khác: Tốc độ tăng nhẹ.",
     "bonus_dao": {"quy": {"spd": 38, "crit": 14}, "default": {"spd": 14}}},
    {"id": "221", "name": "Thất Sát Huyết Kinh",     "emoji": "📔", "price": 520000,
     "desc": "Ma/Quỷ Đạo: sát thương cực đại. Chính Đạo: hiệu quả yếu hơn hẳn.",
     "bonus_dao": {"ma": {"atk": 50, "crit": 18}, "quy": {"atk": 35, "crit": 20}, "chinh": {"atk": 10}, "default": {"atk": 18}}},
    {"id": "222", "name": "Tam Thanh Đạo Kinh",      "emoji": "📒", "price": 680000,
     "desc": "Công Pháp chính thống, tăng đều mọi chỉ số cho mọi Đạo.",
     "bonus_dao": {"default": {"atk": 22, "def": 22, "hp": 22, "spd": 10, "luck": 12, "crit": 4}}},
    {"id": "223", "name": "Cửu Tuyệt Sát Trận",      "emoji": "📖", "price": 900000,
     "desc": "Chính Đạo: công thủ toàn diện, ít sơ hở. Đạo khác: cân bằng nhẹ.",
     "bonus_dao": {"chinh": {"atk": 35, "def": 45}, "default": {"atk": 14, "def": 14}}},
    {"id": "224", "name": "Bí Kíp: Vô Cực Chân Kinh","emoji": "📘", "price": 1200000,
     "desc": "Lọ Đạo: vận khí nghịch thiên. Đạo khác: Vận Khí tăng nhẹ.",
     "bonus_dao": {"lo": {"luck": 70, "crit": 24}, "default": {"luck": 22}}},
    {"id": "225", "name": "Hồng Mông Tạo Hóa Quyết", "emoji": "📗", "price": 1600000,
     "desc": "Công Pháp thượng cổ, tăng toàn diện mọi chỉ số, vượt xa Đại Đạo Vô Hình Kinh.",
     "bonus_dao": {"default": {"atk": 35, "def": 35, "hp": 35, "spd": 16, "luck": 20, "crit": 6}}},
    {"id": "226", "name": "Tru Tiên Kiếm Quyết",     "emoji": "📙", "price": 2200000,
     "desc": "Ma Đạo: kiếm ý tàn sát vạn vật. Đạo khác: công lực tăng đáng kể.",
     "bonus_dao": {"ma": {"atk": 85, "crit": 30}, "default": {"atk": 28}}},
    {"id": "227", "name": "Bàn Cổ Khai Thiên Lục",   "emoji": "📕", "price": 3000000,
     "desc": "Chính Đạo: thân thể cứng như Bàn Cổ. Đạo khác: phòng thủ tăng đáng kể.",
     "bonus_dao": {"chinh": {"def": 95, "hp": 60}, "default": {"def": 32}}},
    {"id": "228", "name": "Huyền Hoàng Chí Tôn Kinh","emoji": "📓", "price": 4000000,
     "desc": "Yêu Đạo: sinh mệnh vô tận. Đạo khác: Sinh Lực tăng đáng kể.",
     "bonus_dao": {"yeu": {"hp": 120, "def": 35}, "default": {"hp": 38}}},
    {"id": "229", "name": "Vô Thượng Đế Kinh",       "emoji": "📔", "price": 6000000,
     "desc": "Công Pháp đế vương, tăng cực mạnh mọi chỉ số cho mọi Đạo.",
     "bonus_dao": {"default": {"atk": 55, "def": 55, "hp": 55, "spd": 24, "luck": 28, "crit": 9}}},
    {"id": "230", "name": "Thiên Đạo Luân Hồi Kinh", "emoji": "📖", "price": 9000000,
     "desc": "Công Pháp tối thượng cuối cùng, thấu hiểu quy luật Thiên Đạo, mạnh nhất Tàng Kinh Các.",
     "bonus_dao": {"default": {"atk": 80, "def": 80, "hp": 80, "spd": 34, "luck": 40, "crit": 13}}},
    {"id": "231", "name": "Huyết Nguyệt Tru Sát Quyết", "emoji": "📕", "price": 12000000,
     "desc": "Công Pháp bạo kích: cực mạnh sát thương + chí mạng, đổi lại không phòng thủ.",
     "bonus_dao": {"ma": {"atk": 130, "crit": 40}, "quy": {"atk": 100, "crit": 45},
                   "default": {"atk": 60, "crit": 20}}},
    {"id": "232", "name": "Huyền Băng Bất Diệt Thân", "emoji": "📘", "price": 16000000,
     "desc": "Công Pháp phòng ngự tuyệt đối: Sinh Lực và Phòng Thủ vượt trội, sát thương thấp.",
     "bonus_dao": {"chinh": {"def": 150, "hp": 150}, "nho": {"def": 170, "hp": 120},
                   "default": {"def": 70, "hp": 70}}},
    {"id": "233", "name": "Phong Ảnh Vô Tung Kinh", "emoji": "📗", "price": 21000000,
     "desc": "Công Pháp thân pháp: Tốc độ và né đòn cực cao, thích hợp đánh du kích.",
     "bonus_dao": {"quy": {"spd": 90, "crit": 30}, "yeu": {"spd": 70, "hp": 40},
                   "default": {"spd": 45, "crit": 12}}},
    {"id": "234", "name": "Vạn Cổ Hấp Tinh Đại Pháp", "emoji": "📙", "price": 28000000,
     "desc": "Công Pháp hút máu: hút phần lớn sát thương gây ra thành Sinh Lực bản thân.",
     "bonus_dao": {"ma": {"atk": 90, "hp": 60}, "yeu": {"atk": 70, "hp": 90},
                   "default": {"atk": 45, "hp": 45}}},
    {"id": "235", "name": "Cửu Uyên Tà Vương Kinh", "emoji": "📔", "price": 37000000,
     "desc": "Công Pháp Ma Đạo thượng thừa: sát thương và chí mạng áp đảo, khắc chế Chính Đạo.",
     "bonus_dao": {"ma": {"atk": 160, "crit": 50, "spd": 20}, "default": {"atk": 75, "crit": 22}}},
    {"id": "236", "name": "Hạo Thiên Bất Hủ Lục", "emoji": "📒", "price": 49000000,
     "desc": "Công Pháp Chính Đạo thượng thừa: công thủ toàn diện, kiên cường bậc nhất.",
     "bonus_dao": {"chinh": {"atk": 100, "def": 130, "hp": 90}, "default": {"atk": 55, "def": 60, "hp": 45}}},
    {"id": "237", "name": "Thái Cổ Long Tượng Quyết", "emoji": "📓", "price": 65000000,
     "desc": "Công Pháp sức mạnh thuần túy: HP và ATK vọt lên bậc nhất, cân bằng vẫn giữ chí mạng.",
     "bonus_dao": {"yeu": {"hp": 220, "atk": 90}, "default": {"hp": 110, "atk": 55, "crit": 10}}},
    {"id": "238", "name": "Diệt Tuyệt Cửu U Chân Kinh", "emoji": "📔", "price": 86000000,
     "desc": "Công Pháp sát phạt hủy diệt: sát thương và né đòn đều cực đại, không phòng thủ.",
     "bonus_dao": {"quy": {"atk": 140, "spd": 60, "crit": 35}, "ma": {"atk": 150, "crit": 40},
                   "default": {"atk": 70, "spd": 25, "crit": 16}}},
    {"id": "239", "name": "Hồng Quân Tiên Thiên Kinh", "emoji": "📖", "price": 114000000,
     "desc": "Công Pháp tiên thiên tối cổ: tăng toàn diện cực mạnh mọi chỉ số cho mọi Đạo.",
     "bonus_dao": {"default": {"atk": 100, "def": 100, "hp": 100, "spd": 42, "luck": 48, "crit": 16}}},
    {"id": "240", "name": "Hỗn Nguyên Vô Cực Đại Kinh", "emoji": "📘", "price": 150000000,
     "desc": "Công Pháp vượt Thiên Đạo, đỉnh phong Tàng Kinh Các — sức mạnh không giới hạn.",
     "bonus_dao": {"default": {"atk": 130, "def": 130, "hp": 130, "spd": 55, "luck": 60, "crit": 20}}},
]
def _cong_phap_by_id(cp_id):
    for item in CONG_PHAP_SHOP:
        if item["id"] == cp_id:
            return item
    return None
def _cong_phap_bonus(cp_item, dao_key):
    table = cp_item.get("bonus_dao", {})
    return table.get(dao_key) or table.get("default") or {}
def _cong_phap_effect_text(cp_item, dao_key):
    return cp_item["desc"]
CONG_PHAP_PAGE_SIZE = 5
BMPB_MIN_REALM = 4
BMPB_SAO_MAX           = 20
BMPB_SAO_PCT_PER_STAR  = 2
BMPB_SAO_COST_BASE     = 300000
BMPB_TAY_COST_BASE     = 800000
BMPB_PRIMARY_MULT      = 1.5
BMPB_TIERS = [
    {"id": 0, "name": "Phàm Phẩm",  "color": None,          "level_cap": 30, "coef": 500,
     "rates": {"atk": 5000,   "def": 4000,   "hp": 40000,    "spd": 2000},
     "evolve_cost": 3000000,     "weight": 40.0},
    {"id": 1, "name": "Linh Phẩm",  "color": COLOR_GREEN,   "level_cap": 40, "coef": 1000,
     "rates": {"atk": 15000,  "def": 12000,  "hp": 120000,   "spd": 6000},
     "evolve_cost": 12000000,    "weight": 30.0},
    {"id": 2, "name": "Tiên Phẩm",  "color": COLOR_YELLOW,  "level_cap": 50, "coef": 1800,
     "rates": {"atk": 50000,  "def": 40000,  "hp": 400000,   "spd": 20000},
     "evolve_cost": 45000000,    "weight": 18.0},
    {"id": 3, "name": "Thượng Cổ",  "color": COLOR_ORANGE,  "level_cap": 60, "coef": 3000,
     "rates": {"atk": 130000, "def": 75000,  "hp": 750000,   "spd": 40000},
     "evolve_cost": 150000000,   "weight": 9.0},
    {"id": 4, "name": "Thần Thoại", "color": COLOR_RED,     "level_cap": 70, "coef": 3500,
     "rates": {"atk": 937500, "def": 1125000,"hp": 10125000, "spd": 300000},
     "evolve_cost": 600000000,   "weight": 2.5},
    {"id": 5, "name": "Hỗn Độn",    "color": COLOR_RED,     "level_cap": 90, "coef": 6000,
     "rates": {"atk": 3000000,"def": 3600000,"hp": 32000000, "spd": 900000},
     "evolve_cost": 0,           "weight": 0.5},
]
STAT_LABEL_VN = {"atk": "Công", "def": "Thủ", "hp": "Máu", "spd": "Tốc"}
STAT_EMOJI_VN = {"atk": "⚔️", "def": "🛡️", "hp": "❤️", "spd": "⚡"}
BMPB_TYPES = [
    {"id": "t01", "name": "Đồng Linh Phù",   "tier": 0, "emoji": "🥉", "primary": "hp",
     "trait": "Tăng nhẹ Sinh Lực, trấn thủ bản mệnh."},
    {"id": "t02", "name": "Thiết Hộ Phù",    "tier": 0, "emoji": "⚒️", "primary": "def",
     "trait": "Tăng nhẹ Phòng Thủ, thân thể vững vàng."},
    {"id": "t03", "name": "Bích Ngọc Trâm",  "tier": 1, "emoji": "💠", "primary": "spd",
     "trait": "Tăng Tốc Độ, thân pháp nhẹ nhàng hơn."},
    {"id": "t04", "name": "Hắc Diễm Chùy",   "tier": 1, "emoji": "🔨", "primary": "atk",
     "trait": "Tăng Sát Thương, đòn đánh mạnh mẽ hơn."},
    {"id": "t05", "name": "Lôi Đình Chú",    "tier": 2, "emoji": "⚡", "primary": "atk",
     "trait": "Tăng mạnh Sát Thương. Đòn đánh có 5% gây Tê Liệt."},
    {"id": "t06", "name": "Huyền Quy Giáp",  "tier": 2, "emoji": "🐢", "primary": "def",
     "trait": "Tăng mạnh Phòng Thủ, giảm 5% tỉ lệ bị chí mạng."},
    {"id": "t07", "name": "Thiên Công Kiếm", "tier": 3, "emoji": "🗡️", "primary": "atk",
     "trait": "Tăng mạnh Sát Thương (ATK). Đòn đánh có 10% bỏ qua phòng ngự."},
    {"id": "t08", "name": "Bàn Cổ Phủ",      "tier": 3, "emoji": "🪓", "primary": "hp",
     "trait": "Tăng mạnh Sinh Lực (HP). Hồi 3% Sinh Lực mỗi lượt giao chiến."},
    {"id": "t09", "name": "Cửu Tinh Thuần",  "tier": 4, "emoji": "🔮", "primary": "def",
     "trait": "Tăng mạnh Phòng Thủ (DEF). Cực khó bị chí mạng."},
    {"id": "t10", "name": "Huyền Hoàng Đỉnh","tier": 4, "emoji": "🏺", "primary": "spd",
     "trait": "Tăng mạnh Tốc Độ (SPD). 15% cơ hội ra đòn thêm lần nữa."},
    {"id": "t11", "name": "Hỗn Độn Chi Chủng","tier": 5, "emoji": "🌌", "primary": "hp",
     "trait": "Dung hợp Hỗn Độn chi khí, tăng cực mạnh Sinh Lực (HP)."},
    {"id": "t12", "name": "Vô Cực Thần Đỉnh","tier": 5, "emoji": "♾️", "primary": "atk",
     "trait": "Sức mạnh vô cực, đòn đánh luôn xuyên phòng ngự (ATK)."},
]
BMPB_HIDDEN_POOL = [
    {"key": "giam_thuong",     "name": "Giảm Thương",        "min": 3, "max": 15},
    {"key": "sat_thuong_bao",  "name": "Sát Thương Bạo",     "min": 8, "max": 25},
    {"key": "phan_sat_thuong", "name": "Phản Sát Thương",    "min": 5, "max": 18},
    {"key": "ne_tranh",        "name": "Né Tránh",           "min": 3, "max": 12},
    {"key": "hut_mau",         "name": "Hút Máu",            "min": 3, "max": 10},
    {"key": "hoi_phuc",        "name": "Hồi Phục Sinh Lực",  "min": 2, "max": 8},
]
BMPB_FEED_SHOP = [
    {"id": "bmpb_thach_1", "name": "Linh Chất Thạch (Sơ Cấp)",   "emoji": "🔸", "price": 5000,    "bmpb_exp": 50000,
     "desc": "Cho Pháp Bảo ăn: +50.000 điểm Linh Chất. [💰 Hạ Phẩm LT]"},
    {"id": "bmpb_thach_2", "name": "Linh Chất Thạch (Trung Cấp)","emoji": "🔶", "price": 30000,   "bmpb_exp": 400000,
     "desc": "Cho Pháp Bảo ăn: +400.000 điểm Linh Chất. [💰 Hạ Phẩm LT]"},
    {"id": "bmpb_thach_3", "name": "Linh Chất Thạch (Cao Cấp)",  "emoji": "🟠", "price": 150000,  "bmpb_exp": 2500000,
     "desc": "Cho Pháp Bảo ăn: +2.500.000 điểm Linh Chất. [💰 Hạ Phẩm LT]"},
    {"id": "bmpb_thach_4", "name": "Linh Chất Thạch (Thượng Cổ)","emoji": "🟥", "price": 600000,  "bmpb_exp": 12000000,
     "desc": "Cho Pháp Bảo ăn: +12.000.000 điểm Linh Chất. [💰 Hạ Phẩm LT]"},
    {"id": "bmpb_thach_5", "name": "Linh Chất Thạch (Thần Thoại)","emoji": "🔴","price": 2500000, "bmpb_exp": 60000000,
     "desc": "Cho Pháp Bảo ăn: +60.000.000 điểm Linh Chất. [💰 Hạ Phẩm LT]"},
    {"id": "bmpb_tinh_1", "name": "Linh Chất Tinh (Địa Phẩm)",   "emoji": "💎", "price": 90, "currency": "stones_mid",
     "bmpb_exp": 500000000,
     "desc": "Cho Pháp Bảo ăn: +500.000.000 điểm Linh Chất. [💎 Trung Phẩm LT]"},
    {"id": "bmpb_tinh_2", "name": "Linh Chất Tinh (Thiên Phẩm)", "emoji": "💠", "price": 291, "currency": "stones_mid",
     "bmpb_exp": 2000000000,
     "desc": "Cho Pháp Bảo ăn: +2.000.000.000 điểm Linh Chất. [💎 Trung Phẩm LT]"},
    {"id": "bmpb_uyen_1", "name": "Linh Chất Uyên (Cực Phẩm)",   "emoji": "👑", "price": 48, "currency": "stones_high",
     "bmpb_exp": 12000000000,
     "desc": "Cho Pháp Bảo ăn: +12.000.000.000 điểm Linh Chất. [👑 Cực Phẩm LT]"},
    {"id": "bmpb_uyen_2", "name": "Linh Chất Uyên (Hồng Mông)",  "emoji": "🌌", "price": 176, "currency": "stones_high",
     "bmpb_exp": 50000000000,
     "desc": "Cho Pháp Bảo ăn: +50.000.000.000 điểm Linh Chất. [👑 Cực Phẩm LT]"},
]
def _bmpb_feed_by_id(feed_id):
    for item in BMPB_FEED_SHOP:
        if item["id"] == feed_id:
            return item
    return None
GENERIC_FEED_EXP_PER_PRICE = 8
GENERIC_FEED_EXP_NO_PRICE  = 1500
GENERIC_FEED_EXP_RARE      = 500000
def _generic_feed_exp(item):
    if item.get("price", 0) > 0:
        return item["price"] * GENERIC_FEED_EXP_PER_PRICE
    if item in BICANH_RARE_LOOT:
        return GENERIC_FEED_EXP_RARE
    return GENERIC_FEED_EXP_NO_PRICE
def _bmpb_type_by_id(type_id):
    for t in BMPB_TYPES:
        if t["id"] == type_id:
            return t
    return None
def _bmpb_roll_type():
    weights = [BMPB_TIERS[t["tier"]]["weight"] for t in BMPB_TYPES]
    return random.choices(BMPB_TYPES, weights=weights, k=1)[0]
def _bmpb_req(level, coef):
    return coef * level * level
def _bmpb_stat(tier, type_tpl, level, sao, stat_key):
    rate = tier["rates"][stat_key]
    mult = BMPB_PRIMARY_MULT if type_tpl["primary"] == stat_key else 1.0
    sao_mult = 1 + (sao * BMPB_SAO_PCT_PER_STAR) / 100.0
    return int(rate * level * mult * sao_mult)
def _bmpb_total_bonus(p):
    st = p.get("bmpb")
    if not st:
        return {"atk": 0, "def": 0, "hp": 0, "spd": 0}
    type_tpl = _bmpb_type_by_id(st.get("type_id"))
    tier_idx = max(0, min(st.get("tier_idx", 0), len(BMPB_TIERS) - 1))
    tier = BMPB_TIERS[tier_idx]
    level = max(1, st.get("level", 1))
    sao = st.get("sao", 0)
    if not type_tpl:
        return {"atk": 0, "def": 0, "hp": 0, "spd": 0}
    return {
        key: _bmpb_stat(tier, type_tpl, level, sao, key)
        for key in ("atk", "def", "hp", "spd")
    }
def _bmpb_sao_cost(next_sao, tier_idx):
    return int(BMPB_SAO_COST_BASE * (next_sao ** 2) * (tier_idx + 1))
def _bmpb_tay_cost(tier_idx):
    return int(BMPB_TAY_COST_BASE * (tier_idx + 1))
def _bmpb_roll_hidden(tier_idx):
    picks = random.sample(BMPB_HIDDEN_POOL, 3)
    hidden = {}
    for h in picks:
        val = random.randint(h["min"], h["max"]) + tier_idx
        hidden[h["key"]] = val
    return hidden
def _bmpb_card_parts_full(self, p, detailed=False):
    st = p.get("bmpb")
    parts = [("🔮 BẢN MỆNH PHÁP BẢO 🔮\n", "b")]
    parts.append((f"{DIV}\n", None))
    if not st:
        parts.append(("\n⚠️ Đạo hữu chưa ngưng tụ Bản Mệnh Pháp Bảo.\n", COLOR_RED))
        parts.append((f"Hãy gõ {_cc(self)} bmpb thuc_tinh.\n{DIV}", None))
        return parts
    type_tpl = _bmpb_type_by_id(st["type_id"])
    tier     = BMPB_TIERS[st["tier_idx"]]
    level    = st["level"]
    sao      = st.get("sao", 0)
    hidden   = st.get("hidden", {})
    linh_chat = st.get("linh_chat", 0)
    maxed     = level >= tier["level_cap"]
    req       = _bmpb_req(level, tier["coef"])
    tier_color = tier["color"]
    parts.append(("\n✨ Tên: ", None))
    parts.append((f"{type_tpl['emoji']} {type_tpl['name']}\n", "b"))
    parts.append(("🎖️ Phẩm: ", None))
    parts.append((f"{tier['name']}\n", f"{tier_color}+b" if tier_color else "b"))
    parts.append(("💎 Tôi Luyện: ", None))
    parts.append((f"[+{sao}]\n" if sao > 0 else "Chưa có\n", COLOR_GREEN if sao > 0 else COLOR_RED))
    parts.append(("📈 Cấp: ", None))
    parts.append((f"{level}/{tier['level_cap']}\n", None))
    parts.append(("💠 Linh Chất: ", None))
    if maxed:
        parts.append((f"{_format_num(linh_chat)} (ĐÃ ĐẠT CẤP TỐI ĐA)\n", COLOR_YELLOW))
    else:
        parts.append((f"{_format_num(linh_chat)} / {_format_num(req)}\n", COLOR_YELLOW))
    parts.append((f"{DIV}\n", None))
    parts.append(("📝 Đặc tính: ", None))
    parts.append((f"{type_tpl['trait']}\n", COLOR_ORANGE))
    parts.append((f"\n📊 Chỉ số Chúc Phúc:\n", "b"))
    for key in ("atk", "def", "hp", "spd"):
        val = _bmpb_stat(tier, type_tpl, level, sao, key)
        parts.append((f"{STAT_EMOJI_VN[key]} {STAT_LABEL_VN[key]}: ", None))
        parts.append((f"+{_format_num(val)}\n", COLOR_ORANGE))
    if sao > 0 and hidden:
        parts.append((f"\n✨ Thuộc Tính Ẩn:\n", "b"))
        for key, val in hidden.items():
            hdef = next((h for h in BMPB_HIDDEN_POOL if h["key"] == key), None)
            name = hdef["name"] if hdef else key
            parts.append((f"  • {name}: ", None))
            parts.append((f"+{val}%\n", COLOR_GREEN))
    if detailed:
        parts.append((f"{DIV}\n", None))
        if maxed and st["tier_idx"] < len(BMPB_TIERS) - 1:
            nxt = BMPB_TIERS[st["tier_idx"] + 1]
            parts.append((f"🚀 Đã đạt Cấp tối đa! Gõ {_cc(self)} bmpb dotpha để tiến hóa lên {nxt['name']} ", None))
            parts.append((f"(phí {_format_num(tier['evolve_cost'])} LT).\n", COLOR_ORANGE))
        elif maxed:
            parts.append(("🌟 Đã đạt Phẩm & Cấp tối đa — tuyệt đỉnh Bản Mệnh Pháp Bảo!\n", COLOR_YELLOW))
        else:
            parts.append((f"👉 Cho ăn: {_cc(self)} bmpb an [ID] [SL]  ·  Tôi Luyện: {_cc(self)} bmpb toi_luyen\n", None))
    parts.append((f"{DIV}", None))
    return parts
def _cmd_bmpb_help(self, data, userId, threadId, type, p):
    body = (
        f"• {_cc(self)} bmpb: Xem Bản Mệnh Pháp Bảo.\n"
        f"• {_cc(self)} bmpb thuc_tinh: Đánh thức (ngưng tụ) Pháp Bảo.\n"
        f"• {_cc(self)} bmpb info: Xem thông tin chi tiết.\n"
        f"• {_cc(self)} bmpb an [ID] [SL]: Tăng Linh Chất (EXP) Pháp Bảo.\n"
        f"• {_cc(self)} bmpb toi_luyen: Tôi Luyện (Tăng Sao +1 -> +20).\n"
        f"• {_cc(self)} bmpb tay: Tẩy Luyện (Dòng thuộc tính ẩn).\n"
        f"• {_cc(self)} bmpb dotpha: Tiến hóa lên bậc mới.\n\n"
        f"💡 Mẹo: Pháp bảo càng mạnh, thuộc tính cộng thêm càng bá đạo!"
    )
    self.replyMessageStyle(
        _msg_box("🔮", "HỆ THỐNG BẢN MỆNH PHÁP BẢO 2.0", body),
        data, threadId, type, color="or", title="", userId=userId
    )
def _cmd_bmpb_thuctinh(self, data, userId, threadId, type, p):
    uid = str(userId)
    if p.get("bmpb"):
        body = f"  Đạo hữu đã ngưng tụ Bản Mệnh Pháp Bảo rồi!\n  Gõ {_cc(self)} bmpb để xem, hoặc {_cc(self)} bmpb dotpha khi đủ điều kiện tiến hóa."
        self.replyMessageStyle(_msg_box("⚠️", "BẢN MỆNH PHÁP BẢO", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    if p.get("realm", 0) < BMPB_MIN_REALM:
        min_realm = _get_realm(BMPB_MIN_REALM, p.get("dao"))
        body = f"  ⚠️ Đạo hữu cần đạt ít nhất {min_realm['name']} Cảnh mới có thể ngưng tụ Bản Mệnh Pháp Bảo!"
        self.replyMessageStyle(_msg_box("⚠️", "BẢN MỆNH PHÁP BẢO", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    type_tpl = _bmpb_roll_type()
    tier_idx = type_tpl["tier"]
    p["bmpb"] = {"type_id": type_tpl["id"], "tier_idx": tier_idx, "level": 1, "linh_chat": 0, "sao": 0, "hidden": {}}
    _save_player(uid, p)
    tier = BMPB_TIERS[tier_idx]
    parts = [(f"🔮 NGƯNG TỤ BẢN MỆNH PHÁP BẢO — THÀNH CÔNG! 🔮\n{DIV}\n", "b")]
    parts.append(("\nĐạo hữu đã ngưng tụ được: ", None))
    parts.append((f"{type_tpl['emoji']} {type_tpl['name']}", "b"))
    parts.append((" — Phẩm: ", None))
    parts.append((f"{tier['name']}\n", f"{tier['color']}+b" if tier['color'] else "b"))
    parts.append((f"📝 {type_tpl['trait']}\n", COLOR_ORANGE))
    parts.append((f"\n👉 Gõ {_cc(self)} bmpb để xem chi tiết, {_cc(self)} bmpb an [ID] [SL] để bồi dưỡng.\n{DIV}", None))
    _reply_rich(self, data, userId, threadId, type, parts)
def _cmd_bmpb_an(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    st = p.get("bmpb")
    if not st:
        body = f"  Đạo hữu chưa ngưng tụ Bản Mệnh Pháp Bảo. Hãy gõ {_cc(self)} bmpb thuc_tinh."
        self.replyMessageStyle(_msg_box("⚠️", "BẢN MỆNH PHÁP BẢO", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    if not args:
        body = (
            f"  Cú pháp: {_cc(self)} bmpb an [ID] [Số lượng]\n  VD: {_cc(self)} bmpb an bmpb_thach_1 3\n\n"
            f"  💡 Có thể cho ăn BẤT KỲ vật phẩm nào trong túi đồ (vũ khí, pháp bảo, "
            f"nguyên liệu, chiến lợi phẩm Bí Cảnh...) — quy đổi thẳng ra Linh Chất!\n"
            f"  Xem túi đồ: {_cc(self)} kho  ·  Xem Linh Chất Thạch: {_cc(self)} tracuu linh chất"
        )
        self.replyMessageStyle(_msg_box("❌", "CHO PHÁP BẢO ĂN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    feed_id = args[0]
    qty = 1
    if len(args) >= 2 and args[1].isdigit():
        qty = max(1, int(args[1]))
    feed_item = _bmpb_feed_by_id(feed_id)
    if feed_item:
        feed_name    = feed_item["name"]
        exp_per_unit = feed_item["bmpb_exp"]
    else:
        generic_item = _item_by_id(feed_id)
        if not generic_item:
            body = f"  Không tìm thấy vật phẩm '{feed_id}'!\n  Xem túi đồ: {_cc(self)} kho"
            self.replyMessageStyle(_msg_box("❌", "CHO PHÁP BẢO ĂN", body), data, threadId, type, color="r", title="", userId=userId)
            return
        feed_name    = generic_item["name"]
        exp_per_unit = _generic_feed_exp(generic_item)
    have = p.get("inventory", {}).get(feed_id, 0)
    if have < qty:
        body = f"  Không đủ {feed_name}!\n  Hiện có: {have} · Cần: {qty}"
        self.replyMessageStyle(_msg_box("❌", "CHO PHÁP BẢO ĂN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    type_tpl = _bmpb_type_by_id(st["type_id"])
    tier     = BMPB_TIERS[st["tier_idx"]]
    gained   = exp_per_unit * qty
    p["inventory"][feed_id] -= qty
    if p["inventory"][feed_id] <= 0:
        del p["inventory"][feed_id]
    level     = st["level"]
    linh_chat = st["linh_chat"] + gained
    lvl_ups   = 0
    while level < tier["level_cap"]:
        req = _bmpb_req(level, tier["coef"])
        if linh_chat >= req:
            linh_chat -= req
            level += 1
            lvl_ups += 1
        else:
            break
    if level >= tier["level_cap"]:
        level = tier["level_cap"]
        cap_req = _bmpb_req(level, tier["coef"])
        linh_chat = min(linh_chat, cap_req)
    st["level"] = level
    st["linh_chat"] = linh_chat
    _save_player(uid, p)
    qty_tag = f"x{qty} " if qty > 1 else "x1 "
    body_parts = [
        ("\n♻️ Pháp bảo ", None),
        (f"{type_tpl['name']}", "b"),
        (" đã cắn nuốt ", None),
        (f"{qty_tag}{feed_name}", "b"),
        (", thu được ", None),
        (f"+{_format_num(gained)}", COLOR_GREEN),
        (" điểm Linh Chất!\n", None),
    ]
    if lvl_ups > 0:
        body_parts.append(("\n🌟 CHÚC MỪNG: Pháp bảo đã thăng cấp! Hiện tại là ", None))
        body_parts.append((f"Lv.{level}", COLOR_ORANGE))
        body_parts.append((".\n", None))
    if level >= tier["level_cap"]:
        body_parts.append((f"\n👉 Đã đạt Cấp tối đa {tier['level_cap']} của {tier['name']}! Gõ {_cc(self)} bmpb dotpha để tiến hóa.\n", COLOR_YELLOW))
    _reply_success_gon(
        self, data, userId, threadId, type,
        header="🍖 BỒI DƯỠNG PHÁP BẢO",
        body_parts=body_parts,
        color="gr",
    )
def _cmd_bmpb_toiluyen(self, data, userId, threadId, type, p):
    uid = str(userId)
    st = p.get("bmpb")
    if not st:
        body = f"  Đạo hữu chưa ngưng tụ Bản Mệnh Pháp Bảo. Hãy gõ {_cc(self)} bmpb thuc_tinh."
        self.replyMessageStyle(_msg_box("⚠️", "TÔI LUYỆN", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    sao = st.get("sao", 0)
    if sao >= BMPB_SAO_MAX:
        body = f"  Pháp bảo đã Tôi Luyện đạt tối đa +{BMPB_SAO_MAX}!"
        self.replyMessageStyle(_msg_box("✅", "TÔI LUYỆN", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    next_sao = sao + 1
    cost = _bmpb_sao_cost(next_sao, st["tier_idx"])
    if p.get("stones", 0) < cost:
        body = f"  Không đủ Linh Thạch để Tôi Luyện lên +{next_sao}!\n  Cần: {_format_num(cost)} LT · Hiện có: {_format_num(p.get('stones',0))} LT"
        self.replyMessageStyle(_msg_box("❌", "TÔI LUYỆN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p["stones"] -= cost
    st["sao"] = next_sao
    first_unlock = sao == 0
    if first_unlock:
        st["hidden"] = _bmpb_roll_hidden(st["tier_idx"])
    _save_player(uid, p)
    body_parts = [
        ("\nĐạo hữu đã Tôi Luyện Pháp Bảo lên ", None),
        (f"+{next_sao}", COLOR_ORANGE),
        ("!\n💰 Tiêu tốn: ", None),
        (f"{_format_num(cost)}", COLOR_ORANGE),
        (" LT.\n", None),
    ]
    if first_unlock:
        body_parts.append(("\n✨ Đã khai mở 3 dòng Thuộc Tính Ẩn! Xem chi tiết: ", None))
        body_parts.append((f"{_cc(self)} bmpb info", "b"))
    _reply_success_gon(
        self, data, userId, threadId, type,
        header="💎 TÔI LUYỆN PHÁP BẢO",
        body_parts=body_parts,
        color="or",
    )
def _cmd_bmpb_tay(self, data, userId, threadId, type, p):
    uid = str(userId)
    st = p.get("bmpb")
    if not st:
        body = f"  Đạo hữu chưa ngưng tụ Bản Mệnh Pháp Bảo. Hãy gõ {_cc(self)} bmpb thuc_tinh."
        self.replyMessageStyle(_msg_box("⚠️", "TẨY LUYỆN", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    if st.get("sao", 0) <= 0:
        body = f"  Cần Tôi Luyện Pháp Bảo tối thiểu +1 để khai mở Thuộc Tính Ẩn trước!\n  Gõ {_cc(self)} bmpb toi_luyen."
        self.replyMessageStyle(_msg_box("❌", "TẨY LUYỆN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    cost = _bmpb_tay_cost(st["tier_idx"])
    if p.get("stones", 0) < cost:
        body = f"  Không đủ Linh Thạch để Tẩy Luyện!\n  Cần: {_format_num(cost)} LT · Hiện có: {_format_num(p.get('stones',0))} LT"
        self.replyMessageStyle(_msg_box("❌", "TẨY LUYỆN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p["stones"] -= cost
    old_hidden = st.get("hidden", {})
    st["hidden"] = _bmpb_roll_hidden(st["tier_idx"])
    _save_player(uid, p)
    def _fmt_hidden(hd):
        lines = []
        for key, val in hd.items():
            hdef = next((h for h in BMPB_HIDDEN_POOL if h["key"] == key), None)
            name = hdef["name"] if hdef else key
            lines.append(f"{name}: +{val}%")
        return " · ".join(lines) if lines else "—"
    body_parts = [
        ("\n🌊 Đã Tẩy Luyện lại Thuộc Tính Ẩn!\n", None),
        ("Cũ: ", None), (f"{_fmt_hidden(old_hidden)}\n", None),
        ("Mới: ", None), (f"{_fmt_hidden(st['hidden'])}\n", COLOR_GREEN),
        ("\n💰 Tiêu tốn: ", None), (f"{_format_num(cost)}", COLOR_ORANGE), (" LT.", None),
    ]
    _reply_success_gon(
        self, data, userId, threadId, type,
        header="🌊 TẨY LUYỆN PHÁP BẢO",
        body_parts=body_parts,
        color="gr",
    )
def _cmd_bmpb_dotpha(self, data, userId, threadId, type, p):
    uid = str(userId)
    st = p.get("bmpb")
    if not st:
        body = f"  Đạo hữu chưa ngưng tụ Bản Mệnh Pháp Bảo. Hãy gõ {_cc(self)} bmpb thuc_tinh."
        self.replyMessageStyle(_msg_box("⚠️", "ĐỘT PHÁ PHÁP BẢO", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    tier = BMPB_TIERS[st["tier_idx"]]
    if st["level"] < tier["level_cap"]:
        body = f"  Pháp bảo cần đạt Cấp tối đa {tier['level_cap']} của {tier['name']} trước khi Đột Phá!\n  Hiện tại: Cấp {st['level']}/{tier['level_cap']}."
        self.replyMessageStyle(_msg_box("❌", "ĐỘT PHÁ PHÁP BẢO", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if st["tier_idx"] >= len(BMPB_TIERS) - 1:
        body = f"  Pháp bảo đã đạt Phẩm tối cao ({tier['name']}), không thể Đột Phá thêm!"
        self.replyMessageStyle(_msg_box("🌟", "ĐỘT PHÁ PHÁP BẢO", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    cost = tier["evolve_cost"]
    if p.get("stones", 0) < cost:
        body = f"  Không đủ Linh Thạch để Đột Phá!\n  Cần: {_format_num(cost)} LT · Hiện có: {_format_num(p.get('stones',0))} LT"
        self.replyMessageStyle(_msg_box("❌", "ĐỘT PHÁ PHÁP BẢO", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p["stones"] -= cost
    st["tier_idx"] += 1
    st["level"] = 1
    st["linh_chat"] = 0
    _save_player(uid, p)
    new_tier = BMPB_TIERS[st["tier_idx"]]
    type_tpl = _bmpb_type_by_id(st["type_id"])
    body_parts = [
        ("\n🌟 Pháp Bảo ", None),
        (f"{type_tpl['name']}", "b"),
        (" đã Đột Phá thành công lên Phẩm ", None),
        (f"{new_tier['name']}", f"{new_tier['color']}+b" if new_tier['color'] else "b"),
        ("!\n💰 Tiêu tốn: ", None),
        (f"{_format_num(cost)}", COLOR_ORANGE),
        (" LT.\n(Cấp & Linh Chất được làm mới theo Phẩm mới)", None),
    ]
    _reply_success_gon(
        self, data, userId, threadId, type,
        header="🚀 ĐỘT PHÁ PHÁP BẢO — THÀNH CÔNG!",
        body_parts=body_parts,
        color="or",
    )
def _cmd_bmpb(self, data, userId, threadId, type, p, args):
    sub = args[0].lower() if args else ""
    if sub in ("help", "h", "?"):
        _cmd_bmpb_help(self, data, userId, threadId, type, p)
        return
    if sub in ("thuc_tinh", "thuctinh", "tt", "danhthuc"):
        _cmd_bmpb_thuctinh(self, data, userId, threadId, type, p)
        return
    if sub in ("an", "cho_an", "feed"):
        _cmd_bmpb_an(self, data, userId, threadId, type, p, args[1:])
        return
    if sub in ("toi_luyen", "toiluyen", "tl"):
        _cmd_bmpb_toiluyen(self, data, userId, threadId, type, p)
        return
    if sub in ("tay", "tay_luyen", "tayluyen"):
        _cmd_bmpb_tay(self, data, userId, threadId, type, p)
        return
    if sub in ("dotpha", "dot_pha", "dp", "tienhoa"):
        _cmd_bmpb_dotpha(self, data, userId, threadId, type, p)
        return
    if not p.get("bmpb"):
        body = f"  Đạo hữu chưa ngưng tụ Bản Mệnh Pháp Bảo. Hãy gõ {_cc(self)} bmpb thuc_tinh."
        self.replyMessageStyle(_msg_box("⚠️", "BẢN MỆNH PHÁP BẢO", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    parts = _bmpb_card_parts_full(self, p, detailed=(sub == "info"))
    _reply_rich(self, data, userId, threadId, type, parts)
HUYET_MACH_MIN_REALM = 4
HUYET_MACH_DATA = {
    "ma": [
        {"id": "hmma1", "name": "Xích Diễm Ma Huyết",   "emoji": "🩸", "max_level": 10, "base_cost": 600,
         "desc": "Huyết mạch ma tôn cổ đại, sát khí ngút trời.",
         "per_level": {"atk": 35, "crit": 0.4, "the_chat": 4, "ngo_tinh": 1, "phu_duyen": 0.5}},
        {"id": "hmma2", "name": "Cửu U Hắc Cốt Mạch",   "emoji": "💀", "max_level": 10, "base_cost": 900,
         "desc": "Xương cốt nhuốm hắc khí, tăng cường sức công phá.",
         "per_level": {"atk": 45, "def": 8, "the_chat": 5, "ngo_tinh": 1}},
        {"id": "hmma3", "name": "Luân Hồi Ma Ấn Huyết", "emoji": "🌀", "max_level": 10, "base_cost": 1300,
         "desc": "Ấn ký luân hồi ma đạo, thức tỉnh sức mạnh tiền kiếp.",
         "per_level": {"atk": 25, "crit": 0.6, "spd": 1, "the_chat": 3, "ngo_tinh": 2, "phu_duyen": 1}},
    ],
    "chinh": [
        {"id": "hmch1", "name": "Hạo Nhiên Chân Huyết", "emoji": "☀️", "max_level": 10, "base_cost": 600,
         "desc": "Chính khí lồng lộng, công thủ cân bằng.",
         "per_level": {"atk": 18, "def": 18, "hp": 10, "the_chat": 5, "ngo_tinh": 2, "phu_duyen": 1}},
        {"id": "hmch2", "name": "Thái Cực Điều Hòa Mạch","emoji": "☯️", "max_level": 10, "base_cost": 900,
         "desc": "Âm dương điều hòa, tăng ngộ tính tu luyện.",
         "per_level": {"atk": 12, "def": 12, "ngo_tinh": 3, "the_chat": 4, "phu_duyen": 1}},
        {"id": "hmch3", "name": "Thiên Đạo Chính Thống Huyết","emoji": "👑", "max_level": 10, "base_cost": 1300,
         "desc": "Huyết mạch chính thống thiên đạo, bảo hộ toàn diện.",
         "per_level": {"atk": 20, "def": 20, "hp": 20, "the_chat": 6, "ngo_tinh": 2, "phu_duyen": 1}},
    ],
    "nho": [
        {"id": "hmnh1", "name": "Văn Khí Hộ Thể Huyết", "emoji": "📖", "max_level": 10, "base_cost": 600,
         "desc": "Văn khí bảo hộ toàn thân, phòng ngự kiên cố.",
         "per_level": {"def": 40, "hp": 15, "the_chat": 6, "ngo_tinh": 2}},
        {"id": "hmnh2", "name": "Thánh Hiền Lập Đức Mạch","emoji": "🏛️", "max_level": 10, "base_cost": 900,
         "desc": "Kế thừa trí huệ thánh hiền, tăng ngộ tính vượt trội.",
         "per_level": {"def": 15, "ngo_tinh": 4, "the_chat": 4, "phu_duyen": 1}},
        {"id": "hmnh3", "name": "Bất Hoại Kim Thân Huyết","emoji": "🛡️", "max_level": 10, "base_cost": 1300,
         "desc": "Thân thể bất hoại như kim cương.",
         "per_level": {"def": 50, "hp": 25, "the_chat": 8}},
    ],
    "quy": [
        {"id": "hmqu1", "name": "U Minh Quỷ Tốc Huyết", "emoji": "👻", "max_level": 10, "base_cost": 600,
         "desc": "Tốc độ quỷ dị, xuất quỷ nhập thần.",
         "per_level": {"spd": 3, "crit": 0.3, "the_chat": 3, "ngo_tinh": 1}},
        {"id": "hmqu2", "name": "Vong Hồn Ám Ảnh Mạch", "emoji": "🕯️", "max_level": 10, "base_cost": 900,
         "desc": "Hồn phách ám ảnh, né tránh mọi truy kích.",
         "per_level": {"spd": 2, "atk": 15, "the_chat": 3, "ngo_tinh": 2, "phu_duyen": 1}},
        {"id": "hmqu3", "name": "Cửu U Luân Hồi Huyết",  "emoji": "🌑", "max_level": 10, "base_cost": 1300,
         "desc": "Luân hồi cửu u, tái sinh bất diệt.",
         "per_level": {"spd": 2, "hp": 15, "the_chat": 4, "ngo_tinh": 1, "phu_duyen": 1}},
    ],
    "yeu": [
        {"id": "hmye1", "name": "Nguyên Thủy Yêu Huyết", "emoji": "🐾", "max_level": 10, "base_cost": 600,
         "desc": "Huyết mạch yêu tộc nguyên thủy, sinh mệnh lực dồi dào.",
         "per_level": {"hp": 45, "def": 10, "the_chat": 7, "ngo_tinh": 1}},
        {"id": "hmye2", "name": "Cổ Yêu Biến Hình Mạch", "emoji": "🐉", "max_level": 10, "base_cost": 900,
         "desc": "Biến hóa khôn lường, thích nghi vạn cảnh.",
         "per_level": {"hp": 25, "atk": 20, "the_chat": 5, "ngo_tinh": 1, "phu_duyen": 1}},
        {"id": "hmye3", "name": "Thượng Cổ Thần Thú Huyết","emoji": "🦁", "max_level": 10, "base_cost": 1300,
         "desc": "Dòng máu thần thú thượng cổ, uy lực kinh người.",
         "per_level": {"hp": 50, "atk": 25, "def": 10, "the_chat": 8}},
    ],
    "lo": [
        {"id": "hmlo1", "name": "Thiên Cơ Diệu Toán Huyết","emoji": "🔮", "max_level": 10, "base_cost": 600,
         "desc": "Thiên cơ khó lường, may mắn dị thường.",
         "per_level": {"luck": 8, "phu_duyen": 3, "the_chat": 2, "ngo_tinh": 1}},
        {"id": "hmlo2", "name": "Cửu Chuyển Phúc Duyên Mạch","emoji": "🍀", "max_level": 10, "base_cost": 900,
         "desc": "Phúc duyên chồng chất, vạn sự như ý.",
         "per_level": {"luck": 6, "phu_duyen": 4, "the_chat": 3}},
        {"id": "hmlo3", "name": "Hỗn Độn Khí Vận Huyết",  "emoji": "🌌", "max_level": 10, "base_cost": 1300,
         "desc": "Khí vận hỗn độn nguyên thủy, nghịch thiên cải mệnh.",
         "per_level": {"luck": 10, "phu_duyen": 5, "crit": 0.3, "the_chat": 3, "ngo_tinh": 1}},
    ],
}
LINH_CAN_DATA = [
    {"id": "lc_pham",   "name": "Ngũ Hành Tạp Linh Căn", "emoji": "🌫️", "rarity": "Phàm Phẩm",   "weight": 42,
     "desc": "Ngũ hành tạp loạn, tư chất bình thường như bao người.",
     "bonus": {"atk_p": 0.02, "def_p": 0.02}},
    {"id": "lc_thien",  "name": "Thiên Linh Căn",        "emoji": "🍃", "rarity": "Hạ Phẩm",     "weight": 27,
     "desc": "Một hệ linh khí thuần khiết hơn người thường.",
     "bonus": {"atk_p": 0.05, "spd_p": 0.03}},
    {"id": "lc_hoa",    "name": "Hỏa Linh Căn",          "emoji": "🔥", "rarity": "Hạ Phẩm",     "weight": 20,
     "desc": "Hỏa hệ linh khí nóng bỏng, thiên phú công kích.",
     "bonus": {"atk_p": 0.06, "crit": 1.5}},
    {"id": "lc_thuy",   "name": "Thủy Linh Căn",         "emoji": "💧", "rarity": "Hạ Phẩm",     "weight": 20,
     "desc": "Thủy hệ linh khí nhu hòa, dưỡng thân bền bỉ.",
     "bonus": {"hp_p": 0.05, "def_p": 0.02}},
    {"id": "lc_di",     "name": "Dị Linh Căn",           "emoji": "🌪️", "rarity": "Trung Phẩm",  "weight": 18,
     "desc": "Linh căn biến dị, ẩn chứa sức mạnh khó lường.",
     "bonus": {"crit": 3.0, "luck": 10}},
    {"id": "lc_songhe", "name": "Song Hệ Linh Căn",      "emoji": "🔱", "rarity": "Trung Phẩm",  "weight": 12,
     "desc": "Sở hữu cùng lúc 2 hệ linh khí, tư chất khó gặp.",
     "bonus": {"atk_p": 0.04, "def_p": 0.04, "spd_p": 0.02}},
    {"id": "lc_thanh",  "name": "Thánh Linh Căn",        "emoji": "✨", "rarity": "Thượng Phẩm", "weight": 9,
     "desc": "Vạn năm khó gặp, được thiên đạo ưu ái.",
     "bonus": {"atk_p": 0.08, "def_p": 0.08, "hp_p": 0.05}},
    {"id": "lc_hondon", "name": "Hỗn Độn Linh Căn",      "emoji": "🌌", "rarity": "Cực Phẩm",    "weight": 4,
     "desc": "Linh căn thượng cổ, chứa đựng cả hỗn độn chi khí.",
     "bonus": {"atk_p": 0.12, "def_p": 0.12, "hp_p": 0.10, "luck": 15}},
]
THE_CHAT_DATA = [
    {"id": "tc_pham",  "name": "Phàm Thể",             "emoji": "🧍", "rarity": "Phàm Phẩm",   "weight": 42,
     "desc": "Thân thể người phàm, chưa qua tôi luyện.",
     "bonus": {"hp_p": 0.02}},
    {"id": "tc_cuong", "name": "Cường Kiện Thể",       "emoji": "💪", "rarity": "Hạ Phẩm",     "weight": 27,
     "desc": "Gân cốt cường tráng hơn người thường.",
     "bonus": {"hp_p": 0.05, "def_p": 0.03}},
    {"id": "tc_ba",    "name": "Bá Thể",               "emoji": "🔥", "rarity": "Trung Phẩm",  "weight": 18,
     "desc": "Thân thể bá đạo, khí huyết cuồn cuộn.",
     "bonus": {"hp_p": 0.08, "atk_p": 0.03}},
    {"id": "tc_thanh", "name": "Thánh Thể",            "emoji": "☀️", "rarity": "Thượng Phẩm", "weight": 9,
     "desc": "Thánh thể vạn năm khó gặp, thịt xương tựa thần khí.",
     "bonus": {"hp_p": 0.12, "atk_p": 0.05, "def_p": 0.05}},
    {"id": "tc_kim",   "name": "Kim Cang Thể",          "emoji": "🛡️", "rarity": "Trung Phẩm",  "weight": 15,
     "desc": "Da thịt cứng như kim loại, phòng ngự hơn người.",
     "bonus": {"hp_p": 0.06, "def_p": 0.07}},
    {"id": "tc_phong", "name": "Phong Linh Thể",        "emoji": "🌬️", "rarity": "Trung Phẩm",  "weight": 15,
     "desc": "Thân pháp nhẹ nhàng như gió, né tránh khó lường.",
     "bonus": {"spd_p": 0.06, "atk_p": 0.03}},
    {"id": "tc_bathe", "name": "Thượng Thiên Bá Thể",  "emoji": "👑", "rarity": "Cực Phẩm",    "weight": 4,
     "desc": "Thể chất nghịch thiên, cổ kim hiếm có.",
     "bonus": {"hp_p": 0.18, "atk_p": 0.08, "def_p": 0.08, "ngo_tinh": 5}},
    {"id": "tc_am_han", "name": "Âm Hàn Thể",          "emoji": "❄️", "rarity": "Thượng Phẩm", "weight": 0,
     "desc": "Hàn khí thấm vào tận xương tủy, lĩnh ngộ được khi bế quan giữa vùng băng huyết Nam Vực.",
     "bonus": {"hp_p": 0.10, "def_p": 0.10, "atk_p": 0.04}},
    {"id": "tc_hao_nhien", "name": "Hạo Nhiên Thể",    "emoji": "🌞", "rarity": "Thượng Phẩm", "weight": 0,
     "desc": "Chánh khí hạo nhiên tụ đầy đan điền, chỉ Chính Đạo mới lĩnh ngộ được giữa thánh địa Tây Vực.",
     "bonus": {"hp_p": 0.10, "def_p": 0.06, "atk_p": 0.08}},
    {"id": "tc_thuongthien", "name": "Thương Thiên Bá Thể", "emoji": "⚡", "rarity": "Thần Phẩm", "weight": 0,
     "desc": "Nghịch thiên cải mệnh, vạn cổ chỉ một, chấn động cả Thiên Đạo.",
     "bonus": {"hp_p": 0.35, "atk_p": 0.20, "def_p": 0.20, "spd_p": 0.10, "ngo_tinh": 15, "phu_duyen": 30}},
    {"id": "tc_thaithuong", "name": "Thái Thượng Di Thể",   "emoji": "🌠", "rarity": "Thần Phẩm", "weight": 0,
     "desc": "Di thể của bậc Thái Thượng thượng cổ, mang theo khí vận nghịch thiên.",
     "bonus": {"hp_p": 0.30, "atk_p": 0.22, "def_p": 0.18, "spd_p": 0.12, "luck": 20, "crit": 8.0, "phu_duyen": 30}},
]
def _roll_weighted(pool):
    total = sum(item["weight"] for item in pool)
    r = random.uniform(0, total)
    upto = 0.0
    for item in pool:
        upto += item["weight"]
        if r <= upto:
            return item
    return pool[-1]
def _roll_linh_can():
    return _roll_weighted(LINH_CAN_DATA)["id"]
def _roll_linh_can_reroll(exclude_id=None):
    pool = [lc for lc in LINH_CAN_DATA if lc["id"] != exclude_id] or LINH_CAN_DATA
    return _roll_weighted(pool)["id"]
def _roll_the_chat():
    return _roll_weighted(THE_CHAT_DATA)["id"]
def _roll_the_chat_reroll(exclude_id=None):
    pool = [tc for tc in THE_CHAT_DATA if tc["weight"] > 0 and tc["id"] != exclude_id]
    if not pool:
        pool = [tc for tc in THE_CHAT_DATA if tc["weight"] > 0]
    return _roll_weighted(pool)["id"]
TAY_TUY_ULTRA_IDS    = ("tc_thuongthien", "tc_thaithuong")
TAY_TUY_ULTRA_CHANCE = 0.000001
def _roll_the_chat_tay_tuy(exclude_id=None):
    ultra_hits = [tc_id for tc_id in TAY_TUY_ULTRA_IDS if random.random() < TAY_TUY_ULTRA_CHANCE]
    if ultra_hits:
        return random.choice(ultra_hits)
    return _roll_the_chat_reroll(exclude_id=exclude_id)
def _linh_can_by_id(lc_id):
    return next((x for x in LINH_CAN_DATA if x["id"] == lc_id), None)
def _the_chat_by_id(tc_id):
    return next((x for x in THE_CHAT_DATA if x["id"] == tc_id), None)
def _ensure_linh_can_the_chat(p):
    changed = False
    if not p.get("linh_can_id"):
        p["linh_can_id"] = _roll_linh_can()
        changed = True
    if not p.get("the_chat_id"):
        p["the_chat_id"] = _roll_the_chat()
        changed = True
    return changed
def _linh_can_the_chat_bonus(p):
    total = {"atk_p": 0.0, "def_p": 0.0, "hp_p": 0.0, "spd_p": 0.0,
              "luck": 0, "crit": 0.0, "ngo_tinh": 0, "phu_duyen": 0}
    for key, lookup in (("linh_can_id", _linh_can_by_id), ("the_chat_id", _the_chat_by_id)):
        item = lookup(p.get(key)) if p.get(key) else None
        if not item:
            continue
        for k, v in item.get("bonus", {}).items():
            total[k] = total.get(k, 0) + v
    return total
def _huyet_mach_by_id(hm_id):
    for lst in HUYET_MACH_DATA.values():
        for hm in lst:
            if hm["id"] == hm_id:
                return hm
    return None
def _roll_huyet_mach(dao_key, exclude_id=None):
    hm_list = HUYET_MACH_DATA.get(dao_key, [])
    if not hm_list:
        return None
    pool = [hm for hm in hm_list if hm["id"] != exclude_id] or hm_list
    return random.choice(pool)["id"]
def _assign_huyet_mach(p, hm_id):
    hm_item = _huyet_mach_by_id(hm_id)
    if not hm_item:
        return False
    p["huyet_mach"] = {hm_id: hm_item["max_level"]}
    p["huyet_mach_label"] = f"{hm_item['emoji']} {hm_item['name']}"
    return True
def _ensure_huyet_mach(p):
    dao_key = p.get("dao")
    if not dao_key or p.get("huyet_mach"):
        return False
    hm_id = _roll_huyet_mach(dao_key)
    if not hm_id:
        return False
    return _assign_huyet_mach(p, hm_id)
def _huyet_mach_total_bonus(p):
    total = {"atk": 0, "def": 0, "hp": 0, "spd": 0, "luck": 0, "crit": 0.0,
              "the_chat": 0, "ngo_tinh": 0, "phu_duyen": 0}
    dao_key = p.get("dao")
    if not dao_key:
        return total
    hm_state = p.get("huyet_mach", {})
    for hm in HUYET_MACH_DATA.get(dao_key, []):
        lvl = hm_state.get(hm["id"], 0)
        if lvl <= 0:
            continue
        for k, v in hm["per_level"].items():
            total[k] = total.get(k, 0) + v * lvl
    return total
KM_TANG_PER_MACH = 9
KM_TOTAL_STEPS   = 8 * KM_TANG_PER_MACH
KINH_MACH_LIST = [
    {"id": "km1", "name": "Thái Âm Phế Mạch",   "emoji": "🌑", "stat": "crit", "per_tang": 0.4},
    {"id": "km2", "name": "Thái Dương Chân Mạch","emoji": "☀️", "stat": "atk",  "per_tang": 8},
    {"id": "km3", "name": "Huyền Vũ Cố Mạch",   "emoji": "🐢", "stat": "def",  "per_tang": 8},
    {"id": "km4", "name": "Chu Tước Viêm Mạch", "emoji": "🐦", "stat": "hp",   "per_tang": 20},
    {"id": "km5", "name": "Thanh Long Tẩu Mạch","emoji": "🐉", "stat": "spd",  "per_tang": 1},
    {"id": "km6", "name": "Câu Trần Vận Mạch",  "emoji": "🍀", "stat": "luck", "per_tang": 4},
    {"id": "km7", "name": "Đằng Xà Ngộ Mạch",   "emoji": "🐍", "stat": "ngo_tinh", "per_tang": 2},
    {"id": "km8", "name": "Hỗn Độn Thánh Mạch", "emoji": "🌌", "stat": "the_chat", "per_tang": 3},
]
KM_STAT_LABEL = {
    "atk": "Tăng Công", "def": "Tăng Thủ", "hp": "Tăng Sinh Lực", "spd": "Tăng Tốc Độ",
    "luck": "Tăng May Mắn", "crit": "Tăng Chí Mạng", "ngo_tinh": "Tăng Ngộ Tính", "the_chat": "Tăng Thể Chất",
}
def _km_state(p):
    return p.setdefault("kinh_mach", {"mach_idx": 0, "tang": 0, "fail_streak": 0, "done": False})
def _km_global_step(state):
    return state["mach_idx"] * KM_TANG_PER_MACH + state["tang"]
def _km_next_cost(global_step):
    return int(100000 * (1 + global_step) ** 1.6)
def _km_success_rate(tang, fail_streak):
    base = max(15, 95 - tang * 9)
    return min(100, base + fail_streak * 5)
def _kinh_mach_total_bonus(p):
    total = {"atk": 0, "def": 0, "hp": 0, "spd": 0, "luck": 0, "crit": 0.0,
              "the_chat": 0, "ngo_tinh": 0, "phu_duyen": 0}
    state = p.get("kinh_mach")
    if not state:
        return total
    for idx, mach in enumerate(KINH_MACH_LIST):
        if idx < state["mach_idx"]:
            tang_done = KM_TANG_PER_MACH
        elif idx == state["mach_idx"]:
            tang_done = state["tang"]
        else:
            break
        total[mach["stat"]] = total.get(mach["stat"], 0) + mach["per_tang"] * tang_done
    if state.get("done"):
        total["phu_duyen"] = total.get("phu_duyen", 0) + 20
    return total
def _km_progress_bar(tang, total=KM_TANG_PER_MACH):
    return "▓" * tang + "░" * (total - tang)
CUONGHOA_SLOTS       = ["vukhi", "giap", "phapbao", "mu", "vongco", "gangtay", "giay"]
CUONGHOA_MAX_LEVEL   = 30
CUONGHOA_BUA_PRICE   = 10000
CUONGHOA_LUCK_STEP   = 4
CUONGHOA_LUCK_CAP    = 40
CUONGHOA_SOCKET_STEP = 10
CUONGHOA_SOCKET_MAX  = 3
def _cuonghoa_cost(level):
    return int(2000 * (level + 1) * (1.18 ** level))
def _cuonghoa_rate(level, bonus_pct):
    base = max(15, 92 - level * 3)
    return min(99, base + bonus_pct)
def _cuonghoa_state(p):
    st = p.setdefault("cuonghoa", {})
    for s in CUONGHOA_SLOTS:
        st.setdefault(s, 0)
    return st
def _cuonghoa_luck_state(p):
    return p.setdefault("cuonghoa_luck", {})
def _cuonghoa_sockets(level):
    return min(CUONGHOA_SOCKET_MAX, 1 + level // CUONGHOA_SOCKET_STEP)
def _equipped_item_in_slot(p, slot):
    for eq_id in p.get("equipment", []):
        item = _item_by_id(eq_id)
        if item and _equip_slot_key(item) == slot:
            return item
    return None
def _cuonghoa_total_bonus(p):
    st = p.get("cuonghoa", {})
    total = {"atk_p": 0.0, "def_p": 0.0, "hp_p": 0.0, "spd_p": 0.0}
    for slot, lvl in st.items():
        if lvl <= 0:
            continue
        if slot in ("vukhi", "gangtay"):
            total["atk_p"] += lvl * 0.025
        if slot in ("giap", "mu", "giay"):
            total["def_p"] += lvl * 0.02
        if slot in ("phapbao", "vongco"):
            total["hp_p"] += lvl * 0.015
            total["spd_p"] += lvl * 0.01
    return total
NGOC_TYPES = {
    "hong":   {"name": "Hồng Ngọc",  "emoji": "🔴", "price": 8000,  "grade": "Hạ Phẩm",    "bonus": {"atk_p": 0.04},                "desc": "+4% Sức Mạnh (ATK)"},
    "lam":    {"name": "Lam Ngọc",   "emoji": "🔵", "price": 8000,  "grade": "Hạ Phẩm",    "bonus": {"def_p": 0.04},                "desc": "+4% Phòng Thủ (DEF)"},
    "luc":    {"name": "Lục Ngọc",   "emoji": "🟢", "price": 8000,  "grade": "Hạ Phẩm",    "bonus": {"hp_p": 0.05},                 "desc": "+5% Sinh Lực (HP)"},
    "hoang":  {"name": "Hoàng Ngọc", "emoji": "🟡", "price": 8000,  "grade": "Hạ Phẩm",    "bonus": {"spd_p": 0.05},                "desc": "+5% Tốc Độ (SPD)"},
    "tu":     {"name": "Tử Ngọc",    "emoji": "🟣", "price": 8000,  "grade": "Hạ Phẩm",    "bonus": {"luck": 15},                   "desc": "+15 Vận Khí (LUCK)"},
    "bach":   {"name": "Bạch Ngọc",  "emoji": "⚪", "price": 9000,  "grade": "Trung Phẩm",  "bonus": {"crit": 1.5},                  "desc": "+1.5% Bạo Kích (CRIT)"},
    "hac":    {"name": "Hắc Ngọc",   "emoji": "⚫", "price": 10000, "grade": "Thượng Phẩm", "bonus": {"atk_p": 0.02, "def_p": 0.02}, "desc": "+2% Công +2% Thủ"},
    "thanh":  {"name": "Thanh Ngọc", "emoji": "🔷", "price": 10000, "grade": "Thượng Phẩm", "bonus": {"def_p": 0.03, "hp_p": 0.03},  "desc": "+3% Thủ +3% Máu"},
    "kim":    {"name": "Kim Ngọc",   "emoji": "🟠", "price": 10000, "grade": "Thượng Phẩm", "bonus": {"hp_p": 0.03, "spd_p": 0.02},  "desc": "+3% Máu +2% Tốc"},
    "bang":   {"name": "Băng Ngọc",  "emoji": "❄️", "price": 10000, "grade": "Thượng Phẩm", "bonus": {"spd_p": 0.03, "crit": 1.0},   "desc": "+3% Tốc +1% Bạo Kích"},
}
def _ngoc_shop_id(gid):
    return f"ngoc_{gid}"
def _ngoc_gid_from_shop_id(shop_id):
    if shop_id.startswith("ngoc_") and shop_id[len("ngoc_"):] in NGOC_TYPES:
        return shop_id[len("ngoc_"):]
    return None
LINH_BAO_SHOP.extend([
    {"id": _ngoc_shop_id(gid), "name": f"{g['name']} ({g['grade']})", "emoji": g["emoji"],
     "price": g["price"], "is_gem": True, "gem_id": gid, "qi_bonus": 0, "qi_instant": 0,
     "desc": f"[{g['grade']}] {g['desc']} · Khảm bằng lệnh: kham <vitri> {gid}"}
    for gid, g in NGOC_TYPES.items()
])
def _ngoc_kham_state(p):
    return p.setdefault("ngoc_kham", {})
def _ngoc_inv(p):
    return p.setdefault("ngoc", {})
def _ngoc_total_bonus(p):
    total = {"atk_p": 0.0, "def_p": 0.0, "hp_p": 0.0, "spd_p": 0.0, "luck": 0, "crit": 0.0}
    for gems in p.get("ngoc_kham", {}).values():
        for gid in gems:
            g = NGOC_TYPES.get(gid)
            if not g:
                continue
            for k, v in g["bonus"].items():
                total[k] = total.get(k, 0) + v
    return total
def _ngoc_shop_lines():
    grade_order = ["Hạ Phẩm", "Trung Phẩm", "Thượng Phẩm"]
    lines = []
    for grade in grade_order:
        items = [(gid, g) for gid, g in NGOC_TYPES.items() if g["grade"] == grade]
        if not items:
            continue
        lines.append(f"  ── {grade} ──")
        for gid, g in items:
            lines.append(f"  {g['emoji']} {g['name']} (mã khảm: {gid}) — {_format_num(g['price'])} LT: {g['desc']}")
    return "\n".join(lines)
def _cmd_cuonghoa_help(self, data, userId, threadId, type, p):
    body = (
        f"  Cường hóa trang bị để tăng % chỉ số VĨNH VIỄN (tối đa +{CUONGHOA_MAX_LEVEL}).\n\n"
        f"  ➜ {_cc(self)} ch <vitri> — cường hóa (VD: {_cc(self)} ch vukhi)\n"
        f"  ➜ {_cc(self)} ch <vitri> bua — dùng kèm 1 Bùa Chúc Phúc (thất bại KHÔNG rớt cấp)\n"
        f"  ➜ {_cc(self)} ch info — xem trạng thái cường hóa toàn bộ trang bị\n"
        f"  ➜ {_cc(self)} ch muabua [sl] — mua Bùa Chúc Phúc ({_format_num(CUONGHOA_BUA_PRICE)} LT/cái)\n\n"
        f"  Vị trí hợp lệ: {', '.join(CUONGHOA_SLOTS)}\n"
        f"  💡 Cứ mỗi {CUONGHOA_SOCKET_STEP} cấp cường hóa sẽ mở thêm 1 ô Khảm Ngọc (tối đa {CUONGHOA_SOCKET_MAX} ô).\n"
        f"  💡 Mua Linh Ngọc: {_cc(self)} shop linhbao · Khảm vào trang bị: {_cc(self)} kham."
    )
    self.replyMessageStyle(_msg_box("🔨", "CƯỜNG HÓA TRANG BỊ", body), data, threadId, type, color="yl", title="", userId=userId)
def _cmd_cuonghoa(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if not args or args[0].lower() in ("help", "h", "?"):
        _cmd_cuonghoa_help(self, data, userId, threadId, type, p)
        return
    sub = args[0].lower()
    if sub == "info":
        st = _cuonghoa_state(p)
        lines = []
        for slot in CUONGHOA_SLOTS:
            item = _equipped_item_in_slot(p, slot)
            lvl = st.get(slot, 0)
            label = _EQUIP_SLOT_LABEL[slot]
            if item:
                sockets = _cuonghoa_sockets(lvl)
                filled = len(p.get("ngoc_kham", {}).get(slot, []))
                lines.append(f"  {item['emoji']} {label}: {item['name']} +{lvl}  [💎{filled}/{sockets}]")
            else:
                lines.append(f"  ⬛ {label}: (Trống)")
        bua = p.get("bua_cp", 0)
        body = "\n".join(lines) + f"\n\n  🧿 Bùa Chúc Phúc: {bua} cái"
        self.replyMessageStyle(_msg_box("📋", "TRẠNG THÁI CƯỜNG HÓA", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    if sub in ("muabua", "mua_bua", "buybua"):
        try:
            sl = int(args[1]) if len(args) > 1 else 1
        except ValueError:
            sl = 1
        sl = max(1, sl)
        cost = CUONGHOA_BUA_PRICE * sl
        if p.get("stones", 0) < cost:
            body = f"  Không đủ Linh Thạch!\n  Cần: {_format_num(cost)} LT · Hiện có: {_format_num(p.get('stones',0))} LT"
            self.replyMessageStyle(_msg_box("❌", "MUA BÙA CHÚC PHÚC", body), data, threadId, type, color="r", title="", userId=userId)
            return
        p["stones"] -= cost
        p["bua_cp"] = p.get("bua_cp", 0) + sl
        _save_player(uid, p)
        body_parts = [
            ("\n🧿 Đã mua ", None), (f"{sl}", "b"), (" Bùa Chúc Phúc.\n💰 Tiêu tốn: ", None),
            (f"{_format_num(cost)}", COLOR_ORANGE), (" LT.\n📦 Hiện có: ", None), (f"{p['bua_cp']}", "b"), (" cái.", None),
        ]
        _reply_success_gon(self, data, userId, threadId, type, header="✅ MUA BÙA THÀNH CÔNG!", body_parts=body_parts, color="gr")
        return
    slot = sub
    if slot not in CUONGHOA_SLOTS:
        body = f"  Vị trí '{slot}' không hợp lệ!\n  Hợp lệ: {', '.join(CUONGHOA_SLOTS)}\n  Gõ {_cc(self)} ch help để xem hướng dẫn."
        self.replyMessageStyle(_msg_box("❌", "CƯỜNG HÓA TRANG BỊ", body), data, threadId, type, color="r", title="", userId=userId)
        return
    item = _equipped_item_in_slot(p, slot)
    if not item:
        body = f"  Đạo hữu chưa trang bị vật phẩm ở vị trí {_EQUIP_SLOT_LABEL[slot]}!"
        self.replyMessageStyle(_msg_box("⚠️", "CƯỜNG HÓA TRANG BỊ", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    st = _cuonghoa_state(p)
    level = st.get(slot, 0)
    if level >= CUONGHOA_MAX_LEVEL:
        body = f"  {item['name']} đã đạt cấp tối đa +{CUONGHOA_MAX_LEVEL}!"
        self.replyMessageStyle(_msg_box("🌟", "CƯỜNG HÓA TRANG BỊ", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    use_bua = len(args) > 1 and args[1].lower() in ("bua", "bùa")
    if use_bua and p.get("bua_cp", 0) <= 0:
        body = f"  Không còn Bùa Chúc Phúc! Dùng {_cc(self)} ch muabua <sl> để mua thêm."
        self.replyMessageStyle(_msg_box("❌", "CƯỜNG HÓA TRANG BỊ", body), data, threadId, type, color="r", title="", userId=userId)
        return
    cost = _cuonghoa_cost(level)
    if p.get("stones", 0) < cost:
        body = f"  Không đủ Linh Thạch để Cường Hóa!\n  Cần: {_format_num(cost)} LT · Hiện có: {_format_num(p.get('stones',0))} LT"
        self.replyMessageStyle(_msg_box("❌", "CƯỜNG HÓA TRANG BỊ", body), data, threadId, type, color="r", title="", userId=userId)
        return
    luck_state = _cuonghoa_luck_state(p)
    bonus_pct = luck_state.get(slot, 0)
    rate = _cuonghoa_rate(level, bonus_pct)
    p["stones"] -= cost
    if use_bua:
        p["bua_cp"] -= 1
    success = random.uniform(0, 100) <= rate
    if success:
        st[slot] = level + 1
        luck_state[slot] = 0
        _save_player(uid, p)
        new_lvl = level + 1
        body_parts = [
            ("\n🔨 ", None), (f"{item['name']}", "b"), (f": +{level} → ", None), (f"+{new_lvl}", COLOR_GREEN),
            (f"  (Tỷ lệ: {rate:.0f}%)", None),
            ("\n💰 Tiêu tốn: ", None), (f"{_format_num(cost)}", COLOR_ORANGE), (" LT.", None),
        ]
        if use_bua:
            body_parts.append(("\n🧿 Đã dùng 1 Bùa Chúc Phúc.", None))
        if new_lvl % CUONGHOA_SOCKET_STEP == 0 and _cuonghoa_sockets(new_lvl) > _cuonghoa_sockets(level):
            body_parts.append(("\n💎 Mở thêm 1 ô Khảm Ngọc mới!", COLOR_YELLOW))
        _reply_success_gon(self, data, userId, threadId, type, header="✨ CƯỜNG HÓA THÀNH CÔNG!", body_parts=body_parts, color="or")
    else:
        if use_bua:
            luck_state[slot] = min(CUONGHOA_LUCK_CAP, bonus_pct + CUONGHOA_LUCK_STEP)
            _save_player(uid, p)
            body_parts = [
                ("\n🛡️ Nhờ Bùa Chúc Phúc, ", None), (f"{item['name']}", "b"),
                (f" giữ nguyên cấp +{level} (không bị giảm cấp).", None),
                ("\n💰 Tiêu tốn: ", None), (f"{_format_num(cost)}", COLOR_ORANGE), (" LT.", None),
                (f"\n🍀 Chúc Phúc tích lũy: +{luck_state[slot]:.0f}% tỷ lệ cho lần sau.", None),
            ]
        else:
            new_lvl = max(0, level - 1)
            st[slot] = new_lvl
            luck_state[slot] = 0
            _save_player(uid, p)
            body_parts = [
                ("\n💥 ", None), (f"{item['name']}", "b"), (f": +{level} → ", None), (f"+{new_lvl}", COLOR_RED),
                ("  (Cường hóa thất bại, trang bị bị giảm cấp!)", None),
                ("\n💰 Tiêu tốn: ", None), (f"{_format_num(cost)}", COLOR_ORANGE), (" LT.", None),
                (f"\n💡 Mẹo: gõ {_cc(self)} ch {slot} bua để dùng Bùa Chúc Phúc, tránh bị giảm cấp.", None),
            ]
        _reply_success_gon(self, data, userId, threadId, type, header="❌ CƯỜNG HÓA THẤT BẠI!", body_parts=body_parts, color="r")
def _cmd_khamngoc_help(self, data, userId, threadId, type, p):
    body = (
        f"  Khảm Linh Ngọc vào trang bị để cộng thêm buff vĩnh viễn.\n\n"
        f"  ➜ {_cc(self)} shop linhbao — MUA Linh Ngọc (không dùng 'kham mua' nữa)\n"
        f"  ➜ {_cc(self)} kham <vitri> <ma_ngoc> — khảm ngọc (VD: {_cc(self)} kham vukhi hong)\n"
        f"  ➜ {_cc(self)} kham thao <vitri> — tháo toàn bộ ngọc khỏi vị trí (ngọc bị hủy)\n"
        f"  ➜ {_cc(self)} kham info — xem ngọc đã khảm + túi ngọc\n\n"
        f"  💎 10 LOẠI LINH NGỌC (chia theo phẩm, mua tại {_cc(self)} shop linhbao):\n{_ngoc_shop_lines()}\n\n"
        f"  Vị trí hợp lệ: {', '.join(CUONGHOA_SLOTS)}\n"
        f"  💡 Tối đa 3 ô khảm/trang bị, mở theo cấp Cường Hóa — xem {_cc(self)} ch info."
    )
    self.replyMessageStyle(_msg_box("💎", "KHẢM NGỌC", body), data, threadId, type, color="yl", title="", userId=userId)
def _cmd_khamngoc(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if not args or args[0].lower() in ("help", "h", "?", "shop"):
        _cmd_khamngoc_help(self, data, userId, threadId, type, p)
        return
    sub = args[0].lower()
    if sub == "info":
        kham = p.get("ngoc_kham", {})
        lines = []
        for slot in CUONGHOA_SLOTS:
            gems = kham.get(slot, [])
            label = _EQUIP_SLOT_LABEL[slot]
            if gems:
                icon_str = " ".join(f"{NGOC_TYPES[g]['emoji']}{NGOC_TYPES[g]['name']}" for g in gems if g in NGOC_TYPES)
                lines.append(f"  {label}: {icon_str}")
            else:
                lines.append(f"  {label}: (trống)")
        inv = p.get("ngoc", {})
        inv_lines = [f"  {NGOC_TYPES[g]['emoji']} {NGOC_TYPES[g]['name']}: {c}" for g, c in inv.items() if c > 0 and g in NGOC_TYPES]
        body = "🔩 Ngọc đã khảm:\n" + "\n".join(lines) + "\n\n🎒 Túi Ngọc:\n" + ("\n".join(inv_lines) if inv_lines else "  (trống)")
        self.replyMessageStyle(_msg_box("📋", "TRẠNG THÁI KHẢM NGỌC", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    if sub == "mua":
        gid = args[1].lower() if len(args) > 1 else None
        if gid and gid in NGOC_TYPES:
            g = NGOC_TYPES[gid]
            body = (
                f"  💎 Ngọc giờ mua trực tiếp trong Linh Bảo Shop, không còn 'kham mua' nữa!\n\n"
                f"  ➜ Mua {g['emoji']} {g['name']}: {_cc(self)} buy {_ngoc_shop_id(gid)} [SL]\n"
                f"  ➜ Xem toàn bộ: {_cc(self)} shop linhbao"
            )
        else:
            body = (
                f"  💎 Ngọc giờ mua trực tiếp trong Linh Bảo Shop, không còn 'kham mua' nữa!\n\n"
                f"  ➜ {_cc(self)} shop linhbao — xem & mua Linh Ngọc (ID dạng ngoc_<mã>)\n"
                f"  ➜ Sau khi mua, khảm bằng: {_cc(self)} kham <vitri> <ma_ngoc>"
            )
        self.replyMessageStyle(_msg_box("💎", "MUA LINH NGỌC", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    if sub == "thao":
        if len(args) < 2 or args[1].lower() not in CUONGHOA_SLOTS:
            body = f"  Cần chọn đúng vị trí!\n  Hợp lệ: {', '.join(CUONGHOA_SLOTS)}"
            self.replyMessageStyle(_msg_box("❌", "THÁO NGỌC", body), data, threadId, type, color="r", title="", userId=userId)
            return
        slot = args[1].lower()
        kham = _ngoc_kham_state(p)
        gems = kham.get(slot, [])
        if not gems:
            body = f"  Vị trí {_EQUIP_SLOT_LABEL[slot]} chưa khảm ngọc nào!"
            self.replyMessageStyle(_msg_box("⚠️", "THÁO NGỌC", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        n = len(gems)
        kham[slot] = []
        _save_player(uid, p)
        body = f"  Đã tháo {n} viên ngọc khỏi {_EQUIP_SLOT_LABEL[slot]} (ngọc đã bị hủy, không hoàn lại)."
        self.replyMessageStyle(_msg_box("🔧", "THÁO NGỌC", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    slot = sub
    if slot not in CUONGHOA_SLOTS:
        body = f"  Vị trí '{slot}' không hợp lệ!\n  Hợp lệ: {', '.join(CUONGHOA_SLOTS)}\n  Gõ {_cc(self)} kham help để xem hướng dẫn."
        self.replyMessageStyle(_msg_box("❌", "KHẢM NGỌC", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if len(args) < 2 or args[1].lower() not in NGOC_TYPES:
        body = f"  Cần chọn đúng mã ngọc muốn khảm!\n\n{_ngoc_shop_lines()}"
        self.replyMessageStyle(_msg_box("❌", "KHẢM NGỌC", body), data, threadId, type, color="r", title="", userId=userId)
        return
    gid = args[1].lower()
    item = _equipped_item_in_slot(p, slot)
    if not item:
        body = f"  Đạo hữu chưa trang bị vật phẩm ở vị trí {_EQUIP_SLOT_LABEL[slot]}!"
        self.replyMessageStyle(_msg_box("⚠️", "KHẢM NGỌC", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    inv = _ngoc_inv(p)
    if inv.get(gid, 0) <= 0:
        g = NGOC_TYPES[gid]
        body = f"  Không có {g['emoji']} {g['name']} trong túi!\n  Gõ {_cc(self)} buy {_ngoc_shop_id(gid)} <sl> để mua ({_format_num(g['price'])} LT/viên)."
        self.replyMessageStyle(_msg_box("❌", "KHẢM NGỌC", body), data, threadId, type, color="r", title="", userId=userId)
        return
    level = p.get("cuonghoa", {}).get(slot, 0)
    sockets = _cuonghoa_sockets(level)
    kham = _ngoc_kham_state(p)
    cur = kham.get(slot, [])
    if len(cur) >= sockets:
        body = (
            f"  {item['name']} đã đầy ô khảm ({len(cur)}/{sockets})!\n"
            f"  Cường hóa thêm +{CUONGHOA_SOCKET_STEP} cấp để mở ô mới, hoặc {_cc(self)} kham thao {slot} để tháo ngọc cũ."
        )
        self.replyMessageStyle(_msg_box("⚠️", "KHẢM NGỌC", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    inv[gid] -= 1
    cur.append(gid)
    kham[slot] = cur
    _save_player(uid, p)
    g = NGOC_TYPES[gid]
    body_parts = [
        ("\n💎 Đã khảm ", None), (f"{g['emoji']} {g['name']}", "b"), (" vào ", None), (f"{item['name']}", "b"),
        (f" ({len(cur)}/{sockets} ô).\n✨ Hiệu ứng: {g['desc']}.", None),
    ]
    _reply_success_gon(self, data, userId, threadId, type, header="✅ KHẢM NGỌC THÀNH CÔNG!", body_parts=body_parts, color="or")
DIHOA_TIERS = {
    "mythical":  {"name": "Mythical",  "emoji": "☄️", "circle": "🔴", "dmg_bonus": 20.00, "lvl_bonus": 0.05, "desc": "+2000% Sát Thương, Miễn Chết / Hấp Thu / Xuyên Giáp",  "currency": "stones_high", "label": "Cực Phẩm LT"},
    "legendary": {"name": "Legendary", "emoji": "🌋", "circle": "🟠", "dmg_bonus": 6.00,  "lvl_bonus": 0.03, "desc": "+600% Sát Thương, AOE Diện Rộng / Execute",           "currency": "stones_mid",  "label": "Trung Phẩm LT"},
    "epic":      {"name": "Epic",      "emoji": "🔥", "circle": "🟣", "dmg_bonus": 1.00,  "lvl_bonus": 0.02, "desc": "+100% Sát Thương, Freeze / Tốc Độ / Hút Máu",          "currency": "stones",      "label": "Hạ Phẩm LT"},
}
DIHOA_SHOP = [
    {"id": "fire_1",  "name": "Đế Viêm",              "emoji": "🔥", "tier": "mythical",  "price": 5000,   "upgrade_base": 800,    "dmg_mult": "x5",   "effect": None,          "effect_val": None,   "desc": "Dung hợp tất cả dị hỏa. Mỗi trận gây sát thương cực lớn, Boss mất ngay 50% HP."},
    {"id": "fire_2",  "name": "Hư Vô Thôn Viêm",       "emoji": "🔥", "tier": "mythical",  "price": 8000,   "upgrade_base": 1300,   "dmg_mult": "x4.5", "effect": "Hấp thu",     "effect_val": "10%",  "desc": "Thôn phệ mọi thứ. Hấp thu 10% chỉ số Boss."},
    {"id": "fire_3",  "name": "Tịnh Liên Yêu Hỏa",     "emoji": "🔥", "tier": "mythical",  "price": 12000,  "upgrade_base": 2000,   "dmg_mult": "x4",   "effect": "Né đòn",      "effect_val": "50%",  "desc": "Thanh tẩy và ảo cảnh. Né đòn +50%."},
    {"id": "fire_4",  "name": "U Minh Quỷ Hoa",        "emoji": "🔥", "tier": "mythical",  "price": 16000,  "upgrade_base": 2600,   "dmg_mult": "x4.5", "effect": "Xuyên giáp",  "effect_val": "50%",  "desc": "Âm khí cực lớn xuyên thấu vạn vật. Xuyên Giáp 50%."},
    {"id": "fire_5",  "name": "Kim Đế Phần Thiên Viêm","emoji": "🔥", "tier": "mythical",  "price": 20000,  "upgrade_base": 3200,   "dmg_mult": "x4.5", "effect": "Crit",        "effect_val": "+500%","desc": "Thiêu đốt tối thượng. +500% Sát Thương Chí Mạng."},
    {"id": "fire_6",  "name": "Sinh Linh Chi Diễm",    "emoji": "🔥", "tier": "mythical",  "price": 25000,  "upgrade_base": 4000,   "dmg_mult": "x4",   "effect": "Miễn chết",   "effect_val": "1 lần","desc": "Hồi phục sinh mệnh. Miễn chết 1 lần mỗi trận."},
    {"id": "fire_7",  "name": "Thái Dương Chân Hỏa",   "emoji": "🔥", "tier": "legendary", "price": 50000000,  "upgrade_base": 8000000,  "dmg_mult": "x2",   "effect": None,         "effect_val": None,   "desc": "Sát thương diện rộng. +50% Burn."},
    {"id": "fire_8",  "name": "Tan Muội Chân Hỏa",     "emoji": "🔥", "tier": "legendary", "price": 90000000,  "upgrade_base": 15000000, "dmg_mult": "x2.2", "effect": "Execute",     "effect_val": "HP<10%","desc": "Hủy diệt vạn vật. Boss HP < 10% bị diệt ngay."},
    {"id": "fire_9",  "name": "Bát Hoang Phá Diệt Viêm","emoji": "🔥","tier": "legendary", "price": 130000000, "upgrade_base": 20000000, "dmg_mult": "x2",   "effect": "AOE",         "effect_val": "+200%","desc": "Hủy diệt diện rộng. +200% sát thương AOE."},
    {"id": "fire_10", "name": "Cửu U Kim Tổ Hỏa",      "emoji": "🔥", "tier": "legendary", "price": 170000000, "upgrade_base": 26000000, "dmg_mult": "x2",   "effect": "Xuyên giáp",  "effect_val": "30%",  "desc": "Âm hỏa cực nóng. Xuyên phòng thủ 30%."},
    {"id": "fire_11", "name": "Hồng Liên Nghiệp Hỏa",  "emoji": "🔥", "tier": "legendary", "price": 220000000, "upgrade_base": 34000000, "dmg_mult": "x2.2", "effect": "Stack dmg",   "effect_val": "Có",   "desc": "Đốt theo nghiệp. Sát thương tăng theo thời gian combat."},
    {"id": "fire_12", "name": "Tam Thiên Diễm Viêm",   "emoji": "🔥", "tier": "legendary", "price": 280000000, "upgrade_base": 42000000, "dmg_mult": "x2",   "effect": None,         "effect_val": None,   "desc": "Gần bất tử. Hồi phục +1000% HP."},
    {"id": "fire_13", "name": "Cốt Linh Lãnh Hỏa",     "emoji": "🔥", "tier": "epic",      "price": 3000000,   "upgrade_base": 500000,   "dmg_mult": "x0.5", "effect": "Freeze",      "effect_val": "10%",  "desc": "Lạnh + Linh hồn. Freeze + Burn."},
    {"id": "fire_14", "name": "Phong Lôi Nộ Diễm",     "emoji": "🔥", "tier": "epic",      "price": 5000000,   "upgrade_base": 800000,   "dmg_mult": "x0.6", "effect": "Tốc độ",      "effect_val": "+100%","desc": "Gió + Sét. +100% Tốc độ đánh."},
    {"id": "fire_15", "name": "Thanh Liên Địa Tâm Hỏa","emoji": "🔥", "tier": "epic",      "price": 7000000,   "upgrade_base": 1100000,  "dmg_mult": "x0.5", "effect": "Hút máu",     "effect_val": "+10%", "desc": "Mộc + Hỏa. Hồi máu + Burn."},
    {"id": "fire_16", "name": "Vẫn Lạc Tâm Viêm",      "emoji": "🔥", "tier": "epic",      "price": 9000000,   "upgrade_base": 1400000,  "dmg_mult": "x0.6", "effect": None,         "effect_val": None,   "desc": "Đốt từ bên trong. Bỏ qua Né tránh."},
    {"id": "fire_17", "name": "Huyền Hoàng Đế Diễm",   "emoji": "🔥", "tier": "mythical",  "price": 30000,  "upgrade_base": 4800,   "dmg_mult": "x4.8", "effect": "Phản đòn",    "effect_val": "20%",  "desc": "Lửa đế vương thái cổ. Phản 20% sát thương nhận vào."},
    {"id": "fire_18", "name": "Vô Cực Chân Viêm",      "emoji": "🔥", "tier": "mythical",  "price": 35000,  "upgrade_base": 5600,   "dmg_mult": "x4.5", "effect": "Bất tử",      "effect_val": "3 giây","desc": "Ngọn lửa vô cực. Bất tử tạm thời khi HP<20%."},
    {"id": "fire_19", "name": "Tru Tiên Nghiệp Hỏa",   "emoji": "🔥", "tier": "mythical",  "price": 40000,  "upgrade_base": 6400,   "dmg_mult": "x5",   "effect": "Xuyên giáp",  "effect_val": "40%",  "desc": "Lửa nghiệp chướng chí mạng. Xuyên giáp 40%."},
    {"id": "fire_20", "name": "Cửu Thiên Lôi Viêm",    "emoji": "🔥", "tier": "mythical",  "price": 45000,  "upgrade_base": 7200,   "dmg_mult": "x4.5", "effect": "Crit",        "effect_val": "+400%","desc": "Sấm trời cửu trọng. +400% sát thương chí mạng."},
    {"id": "fire_21", "name": "Hồng Mông Thủy Tổ Hỏa", "emoji": "🔥", "tier": "mythical",  "price": 50000,  "upgrade_base": 8000,   "dmg_mult": "x4.8", "effect": "Hấp thu",     "effect_val": "15%",  "desc": "Ngọn lửa hỗn độn nguyên thủy. Hấp thu 15% chỉ số địch."},
    {"id": "fire_22", "name": "Diệt Thế Ma Viêm",      "emoji": "🔥", "tier": "mythical",  "price": 60000,  "upgrade_base": 9600,   "dmg_mult": "x5",   "effect": "Miễn chết",   "effect_val": "2 lần","desc": "Lửa diệt thế của ma tôn. Miễn chết 2 lần mỗi trận."},
    {"id": "fire_23", "name": "Bàn Cổ Khai Thiên Hỏa", "emoji": "🔥", "tier": "legendary", "price": 340000000, "upgrade_base": 50000000, "dmg_mult": "x2.1", "effect": "AOE",         "effect_val": "+180%","desc": "Lửa khai thiên lập địa. +180% sát thương diện rộng."},
    {"id": "fire_24", "name": "Huyết Hải Ma Viêm",     "emoji": "🔥", "tier": "legendary", "price": 400000000, "upgrade_base": 60000000, "dmg_mult": "x2",   "effect": "Hút máu",     "effect_val": "+15%", "desc": "Lửa biển máu. Hồi 15% sát thương gây ra thành HP."},
    {"id": "fire_25", "name": "Băng Diệm Song Sát",    "emoji": "🔥", "tier": "legendary", "price": 460000000, "upgrade_base": 70000000, "dmg_mult": "x2.2", "effect": "Làm chậm",    "effect_val": "20%",  "desc": "Băng hỏa song hành. Giảm 20% tốc độ địch."},
    {"id": "fire_26", "name": "Kim Cang Bất Hoại Viêm","emoji": "🔥", "tier": "legendary", "price": 520000000, "upgrade_base": 80000000, "dmg_mult": "x2",   "effect": "Giảm giáp",   "effect_val": "25%",  "desc": "Lửa kim cang. Giảm 25% phòng thủ địch."},
    {"id": "fire_27", "name": "U Minh Phần Ngục Hỏa",  "emoji": "🔥", "tier": "legendary", "price": 580000000, "upgrade_base": 90000000, "dmg_mult": "x2.1", "effect": "Execute",     "effect_val": "HP<15%","desc": "Lửa ngục âm ti. Boss HP<15% bị diệt ngay."},
    {"id": "fire_28", "name": "Xích Diễm Cuồng Long",  "emoji": "🔥", "tier": "legendary", "price": 650000000, "upgrade_base": 100000000,"dmg_mult": "x2.2", "effect": "Stack dmg",   "effect_val": "Có",   "desc": "Lửa cuồng long đỏ. Sát thương tăng dần theo trận."},
    {"id": "fire_29", "name": "Lưu Ly Tịnh Hỏa",       "emoji": "🔥", "tier": "epic",      "price": 11000000,  "upgrade_base": 1700000,  "dmg_mult": "x0.55","effect": "Thanh tẩy",   "effect_val": "10%",  "desc": "Lửa lưu ly thanh khiết. Giải trừ 10% debuff mỗi lượt."},
    {"id": "fire_30", "name": "Hắc Diễm U Hồn",        "emoji": "🔥", "tier": "epic",      "price": 13000000,  "upgrade_base": 2000000,  "dmg_mult": "x0.5", "effect": "Sợ hãi",      "effect_val": "15%",  "desc": "Lửa đen u hồn. 15% cơ hội khiến địch mất lượt."},
    {"id": "fire_31", "name": "Thanh Sương Hàn Diễm",  "emoji": "🔥", "tier": "epic",      "price": 15000000,  "upgrade_base": 2300000,  "dmg_mult": "x0.6", "effect": "Freeze",      "effect_val": "15%",  "desc": "Sương lạnh hòa lửa. 15% cơ hội đóng băng địch."},
    {"id": "fire_32", "name": "Lục Vân Phi Hỏa",       "emoji": "🔥", "tier": "epic",      "price": 17000000,  "upgrade_base": 2600000,  "dmg_mult": "x0.55","effect": "Tốc độ",      "effect_val": "+80%", "desc": "Lửa mây xanh bay lượn. +80% tốc độ ra đòn."},
    {"id": "fire_33", "name": "Thái Cổ Hồng Hoang Viêm","emoji": "🔥","tier": "mythical",  "price": 70000,  "upgrade_base": 11000,  "dmg_mult": "x4.6", "effect": "Xuyên giáp",  "effect_val": "45%",  "desc": "Lửa hồng hoang thái cổ. Xuyên giáp 45%."},
    {"id": "fire_34", "name": "Diệt Thần Chi Hỏa",     "emoji": "🔥", "tier": "mythical",  "price": 80000,  "upgrade_base": 12800,  "dmg_mult": "x5",   "effect": "Crit",        "effect_val": "+450%","desc": "Lửa diệt thần. +450% sát thương chí mạng."},
    {"id": "fire_35", "name": "Cửu U Minh Vương Viêm", "emoji": "🔥", "tier": "mythical",  "price": 90000,  "upgrade_base": 14400,  "dmg_mult": "x4.5", "effect": "Hấp thu",     "effect_val": "12%",  "desc": "Lửa minh vương cửu u. Hấp thu 12% chỉ số Boss."},
    {"id": "fire_36", "name": "Thiên Đạo Luân Hồi Hỏa","emoji": "🔥", "tier": "mythical",  "price": 100000, "upgrade_base": 16000,  "dmg_mult": "x4.8", "effect": "Miễn chết",   "effect_val": "1 lần","desc": "Lửa luân hồi thiên đạo. Miễn chết 1 lần mỗi trận."},
    {"id": "fire_37", "name": "Ma Tôn Phần Thiên Diễm","emoji": "🔥", "tier": "mythical",  "price": 120000, "upgrade_base": 19200,  "dmg_mult": "x4.5", "effect": "Né đòn",      "effect_val": "40%",  "desc": "Lửa ma tôn phần thiên. Né đòn +40%."},
    {"id": "fire_38", "name": "Vạn Cổ Đế Hoàng Viêm",  "emoji": "🔥", "tier": "mythical",  "price": 150000, "upgrade_base": 24000,  "dmg_mult": "x5",   "effect": "Phản đòn",    "effect_val": "25%",  "desc": "Lửa đế hoàng vạn cổ. Phản 25% sát thương."},
    {"id": "fire_39", "name": "Xích Long Phệ Nhật Hỏa","emoji": "🔥", "tier": "legendary", "price": 720000000, "upgrade_base": 110000000,"dmg_mult": "x2.2", "effect": "AOE",        "effect_val": "+190%","desc": "Lửa xích long nuốt mặt trời. +190% AOE."},
    {"id": "fire_40", "name": "Cuồng Phong Bạo Diễm",  "emoji": "🔥", "tier": "legendary", "price": 790000000, "upgrade_base": 120000000,"dmg_mult": "x2",   "effect": "Tốc độ",     "effect_val": "+60%", "desc": "Lửa cuồng phong. +60% tốc độ đánh."},
    {"id": "fire_41", "name": "Thiết Huyết Chân Hỏa",  "emoji": "🔥", "tier": "legendary", "price": 850000000, "upgrade_base": 130000000,"dmg_mult": "x2.1", "effect": "Giảm giáp",  "effect_val": "20%",  "desc": "Lửa thiết huyết. Giảm 20% phòng thủ địch."},
    {"id": "fire_42", "name": "Vong Xuyên Quỷ Diễm",   "emoji": "🔥", "tier": "legendary", "price": 900000000, "upgrade_base": 140000000,"dmg_mult": "x2",   "effect": "Hồi phục",   "effect_val": "+200%","desc": "Lửa quỷ vong xuyên. Hồi phục +200% HP."},
    {"id": "fire_43", "name": "Kim Ô Phần Nhật",       "emoji": "🔥", "tier": "legendary", "price": 950000000, "upgrade_base": 150000000,"dmg_mult": "x2.2", "effect": "Execute",    "effect_val": "HP<12%","desc": "Lửa kim ô đốt mặt trời. Boss HP<12% bị diệt ngay."},
    {"id": "fire_44", "name": "Huyết Nghiệt Viêm Hỏa", "emoji": "🔥", "tier": "legendary", "price": 1000000000,"upgrade_base": 160000000,"dmg_mult": "x2",   "effect": "Hút máu",    "effect_val": "+20%", "desc": "Lửa huyết nghiệt. Hồi 20% sát thương thành HP."},
    {"id": "fire_45", "name": "Băng Tâm Lãnh Diễm",    "emoji": "🔥", "tier": "epic",      "price": 19000000,  "upgrade_base": 2900000,  "dmg_mult": "x0.6", "effect": "Freeze",      "effect_val": "20%",  "desc": "Lửa băng tâm. 20% cơ hội đóng băng địch."},
    {"id": "fire_46", "name": "Mộc Linh Sinh Hỏa",     "emoji": "🔥", "tier": "epic",      "price": 21000000,  "upgrade_base": 3200000,  "dmg_mult": "x0.55","effect": "Hồi máu",     "effect_val": "+15%", "desc": "Lửa mộc linh. Hồi 15% HP mỗi lượt."},
    {"id": "fire_47", "name": "Cuồng Lôi Tật Phong Diễm","emoji": "🔥","tier": "epic",     "price": 23000000,  "upgrade_base": 3500000,  "dmg_mult": "x0.6", "effect": "Tốc độ",      "effect_val": "+90%", "desc": "Lửa cuồng lôi tật phong. +90% tốc độ đánh."},
    {"id": "fire_48", "name": "U Ám Tịch Diệt Hỏa",    "emoji": "🔥", "tier": "epic",      "price": 25000000,  "upgrade_base": 3800000,  "dmg_mult": "x0.5", "effect": "Bỏ qua né",   "effect_val": None,   "desc": "Đốt từ trong ra. Bỏ qua né tránh của địch."},
    {"id": "fire_49", "name": "Thanh Vân Ngưng Sương Diễm","emoji": "🔥","tier": "epic",   "price": 28000000,  "upgrade_base": 4200000,  "dmg_mult": "x0.55","effect": "Làm chậm",    "effect_val": "15%",  "desc": "Lửa mây xanh ngưng sương. Giảm 15% tốc độ địch."},
    {"id": "fire_50", "name": "Vô Danh Dã Hỏa",        "emoji": "🔥", "tier": "epic",      "price": 32000000,  "upgrade_base": 4800000,  "dmg_mult": "x0.6", "effect": "Ngẫu nhiên",  "effect_val": "buff", "desc": "Lửa hoang vô danh. Ngẫu nhiên +1 hiệu ứng nhỏ mỗi trận."},
]
DIHOA_MAX_LEVEL = 60
TU_LUYEN_EVENTS = [
    {"chance": 0.25, "type": "normal",  "msg": None},
    {"chance": 0.15, "type": "bonus",   "msg": "✨ Linh mạch thăng hoa! Linh khí tăng gấp đôi!",          "multi": 2.0},
    {"chance": 0.10, "type": "bonus",   "msg": "🌟 Gặp cơ duyên! Linh khí tăng gấp 3 lần!",              "multi": 3.0},
    {"chance": 0.08, "type": "bonus",   "msg": "💫 Hư không rung chuyển! Linh khí tăng gấp 5 lần!",       "multi": 5.0},
    {"chance": 0.05, "type": "bonus",   "msg": "☄️ Thiên địa linh khí tuôn trào! Tăng gấp 10 lần!",      "multi": 10.0},
    {"chance": 0.18, "type": "stone",   "msg": "💎 Phát hiện linh thạch trong lúc tu luyện!",              "stone": (1, 5)},
    {"chance": 0.08, "type": "stone",   "msg": "💠 Mạch linh thạch ẩn xuất hiện!",                        "stone": (5, 15)},
    {"chance": 0.04, "type": "stone",   "msg": "🌟 Linh thạch tinh chất nổ ra!",                           "stone": (15, 40)},
    {"chance": 0.07, "type": "item",    "msg": "🍀 Linh thảo cấp 1 rơi xuống trước mặt!",                  "item": "lingcao_1"},
    {"chance": 0.03, "type": "item",    "msg": "🍑 Một trái linh quả tiên xuất hiện!",                      "item": "lingcao_2"},
    {"chance": 0.02, "type": "bad",     "msg": "⚠️ Tẩu hỏa nhập ma! Mất 20% linh khí vừa tu!",            "penalty": 0.20},
]
MINE_EVENTS = [
    {"chance": 0.30, "stone": (30,   45),  "msg": "⛏️ Khai được {n} linh thạch thường"},
    {"chance": 0.22, "stone": (45,  75),  "msg": "💠 Phát hiện mạch nhỏ! +{n} linh thạch"},
    {"chance": 0.18, "stone": (75,  150),  "msg": "✨ Trúng mạch linh thạch! +{n} linh thạch"},
    {"chance": 0.12, "stone": (150,  225), "msg": "🌟 Linh thạch phong phú! +{n} linh thạch"},
    {"chance": 0.08, "stone": (225, 300), "msg": "💎 Mạch cấp cao! +{n} linh thạch"},
    {"chance": 0.05, "stone": (300, 425), "msg": "⭐ Đại mạch linh thạch! +{n} linh thạch"},
    {"chance": 0.03, "stone": (425, 825), "msg": "🔥 SIÊU ĐẠI MẠCH! +{n} linh thạch!!!"},
    {"chance": 0.02, "stone": (825,1500), "msg": "🌌 HUYỀN THIÊN LINH MẠCH! +{n} linh thạch cực phẩm!!"},
]
DOTPHA_EVENTS = [
    {"chance": 0.45, "type": "success",    "msg": ""},
    {"chance": 0.25, "type": "fail_qi",    "msg": "❌ Đột phá thất bại! Linh khí chưa đủ dày, cần tu thêm."},
    {"chance": 0.15, "type": "tribulation","msg": "⚡ Thiên lôi giáng xuống! Vượt qua thiên kiếp thành công!"},
    {"chance": 0.10, "type": "insight",    "msg": "💡 Đốn ngộ đại đạo! Đột phá suôn sẻ, thêm 20% linh khí!"},
    {"chance": 0.05, "type": "backlash",   "msg": "💥 Phản công từ thiên đạo! Thất bại, mất 10% linh khí."},
]
PK_PENDING = {}
TUBAO_PENDING = {}
TUBAO_CONFIRM_TIMEOUT = 60
PHITHANG_PENDING = {}
PHITHANG_CONFIRM_TIMEOUT = 60
PHITHANG_PCT_PER_ASC = 8.0
TOWER_MAX_FLOOR = 150
TOWER_TIERS = [
    {"floors": range(1,  31),  "grade": "Trắng",     "grade_emoji": "⚪", "color_key": "white"},
    {"floors": range(31, 61),  "grade": "Xanh Lá",   "grade_emoji": "🟢", "color_key": "green"},
    {"floors": range(61, 91),  "grade": "Xanh Dương", "grade_emoji": "🔵", "color_key": "blue"},
    {"floors": range(91, 121), "grade": "Tím",        "grade_emoji": "🟣", "color_key": "purple"},
    {"floors": range(121,151), "grade": "Vàng",       "grade_emoji": "🟡", "color_key": "gold"},
]
TOWER_BOSSES = {
    30:  {"name": "Huyết Vương Quỷ",       "emoji": "👹", "title": "Ác Ma Chi Chủ"},
    60:  {"name": "Hắc Long Thần Quân",    "emoji": "🐲", "title": "Vạn Long Thống Lĩnh"},
    90:  {"name": "Tử Thần Vũ Tiên",       "emoji": "💀", "title": "Thần Vũ Hóa Thần"},
    120: {"name": "Thiên Phong Đế Tôn",    "emoji": "⚡", "title": "Lôi Đình Chi Chủ"},
    150: {"name": "Hỗn Độn Cổ Thần",      "emoji": "🌌", "title": "Vô Thủy Vô Chung Chi Thần"},
}
TOWER_PET_ENCOUNTER_CHANCE = 0.10
def _calc_tower_reward(floor):
    f = floor / 150.0
    stone_min = int((5   + 595   * (f ** 1.4)) * LT_EARN_MULT)
    stone_max = int((15  + 1485  * (f ** 1.4)) * LT_EARN_MULT)
    qi_min    = int(50  + 4950  * (f ** 1.5))
    qi_max    = int(200 + 19800 * (f ** 1.5))
    return stone_min, stone_max, qi_min, qi_max
TOWER_PET_PENDING = {}
TOWER_SHOP = [
    {"id": "thap_1", "name": "Liệt Hỏa Giáp",              "emoji": "🛡️", "price_mtl": 1,    "atk_bonus": 0,    "def_bonus": 80,  "desc": "Giáp lửa dữ, +80 thủ"},
    {"id": "thap_2", "name": "Yêu Đan (Cao)",              "emoji": "💊", "price_mtl": 15,   "qi_instant": 5000, "desc": "Dùng ngay: +5.000 linh khí"},
    {"id": "thap_3", "name": "Ngọc Trận Cơ (Cấp 3 - Random)","emoji": "🔮", "price_mtl": 200,  "atk_bonus": 300,  "def_bonus": 300, "desc": "Trận cơ ngẫu nhiên cấp 3, +300 công +300 thủ"},
    {"id": "thap_4", "name": "Vảy Rồng Thần",              "emoji": "🐉", "price_mtl": 50,   "atk_bonus": 0,    "def_bonus": 150, "desc": "Vảy rồng cứng cáp, +150 thủ"},
    {"id": "thap_5", "name": "Trứng Pet Thần Ma",          "emoji": "🥚", "price_mtl": 1000, "qi_instant": 0,   "desc": "Ấp ra 1 Linh Thú ngẫu nhiên cấp cao khi dùng (sd)"},
    {"id": "thap_6", "name": "Hồng Mông Tiên Y",           "emoji": "👘", "price_mtl": 1,    "atk_bonus": 0,    "def_bonus": 60,  "desc": "Tiên y thượng cổ, +60 thủ"},
    {"id": "thap_7", "name": "Thất Sát Phù",                "emoji": "📜", "price_mtl": 5,    "atk_bonus": 120,  "def_bonus": 0,   "desc": "Phù chú sát khí, +120 công"},
    {"id": "thap_8", "name": "Ma Tôn Lệnh",                 "emoji": "🎫", "price_lt": 100000, "is_currency": True, "desc": "Đổi trực tiếp bằng Linh Thạch"},
]
def _tower_shop_by_id(item_id):
    for item in TOWER_SHOP:
        if item["id"] == item_id:
            return item
    return None
def _cmd_thap_shop_list(self, data, userId, threadId, type, p):
    mtl = p.get("ma_ton_lenh", 0)
    parts = [("🏯 CỬA HÀNG MA TÔN 🏯\n", None), (f"{DIV}\n", None)]
    parts.append(("  🎫 Số Ma Tôn Lệnh đang có: ", None))
    parts.append((f"{_format_num(mtl)}\n\n", COLOR_ORANGE))
    for i, item in enumerate(TOWER_SHOP, 1):
        parts.append((f"  [{i}] {item['emoji']} {item['name']} - Giá: ", None))
        if item.get("is_currency") or "price_lt" in item:
            parts.append((f"{_format_num(item['price_lt'])} LT\n", COLOR_ORANGE))
        else:
            parts.append((f"{_format_num(item['price_mtl'])} 🎫\n", COLOR_YELLOW))
    parts.append((f"\n  🛒 Cú pháp mua: {_cc(self)} thap shop buy [mã]\n", None))
    parts.append((f"  (Ví dụ: {_cc(self)} thap shop buy 1)\n{DIV}", None))
    _reply_colored(self, data, userId, threadId, type, parts)
def _cmd_thap_shop_buy(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if not args:
        body = f"  Cú pháp: {_cc(self)} thap shop buy [mã]\n  VD: {_cc(self)} thap shop buy 1"
        self.replyMessageStyle(_msg_box("❌", "MUA MA TÔN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    key = args[0]
    item = None
    if key.isdigit():
        idx = int(key) - 1
        if 0 <= idx < len(TOWER_SHOP):
            item = TOWER_SHOP[idx]
    if not item:
        item = _tower_shop_by_id(key)
    if not item:
        body = f"  Không tìm thấy vật phẩm '{key}' trong Cửa Hàng Ma Tôn!"
        self.replyMessageStyle(_msg_box("❌", "MUA MA TÔN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if item.get("is_currency"):
        cost = item["price_lt"]
        if p.get("stones", 0) < cost:
            body = f"  Không đủ Linh Thạch! Cần {_format_num(cost)} LT, ngươi có {_format_num(p.get('stones',0))} LT."
            self.replyMessageStyle(_msg_box("❌", "KHÔNG ĐỦ LINH THẠCH", body), data, threadId, type, color="r", title="", userId=userId)
            return
        p["stones"] = p.get("stones", 0) - cost
        p["ma_ton_lenh"] = p.get("ma_ton_lenh", 0) + 1
        _save_player(uid, p)
        body = f"  🎫 Đổi thành công 1 {item['name']}!\n  💰 LT còn lại: {_format_num(p['stones'])}\n  🎫 Ma Tôn Lệnh: {p['ma_ton_lenh']}"
        self.replyMessageStyle(_msg_box("✅", "ĐỔI THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    cost = item["price_mtl"]
    if p.get("ma_ton_lenh", 0) < cost:
        body = f"  Không đủ Ma Tôn Lệnh! Cần {_format_num(cost)} 🎫, ngươi có {p.get('ma_ton_lenh',0)} 🎫.\n  💡 Leo Thông Thiên Tháp để kiếm thêm Ma Tôn Lệnh."
        self.replyMessageStyle(_msg_box("❌", "KHÔNG ĐỦ MA TÔN LỆNH", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p["ma_ton_lenh"] = p.get("ma_ton_lenh", 0) - cost
    p.setdefault("inventory", {})[item["id"]] = p["inventory"].get(item["id"], 0) + 1
    _save_player(uid, p)
    body = (
        f"  🎉 Đạo hữu đã đổi thành công {item['emoji']} {item['name']}!\n"
        f"  🎫 Tiêu tốn: {cost} Ma Tôn Lệnh · Còn lại: {p['ma_ton_lenh']}\n"
        f"  📦 Vật phẩm đã vào kho, dùng {_cc(self)} use {item['id']} để sử dụng/trang bị."
    )
    self.replyMessageStyle(_msg_box("🛒", "MUA MA TÔN THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
def _get_tower_grade(floor):
    for t in TOWER_TIERS:
        if floor in t["floors"]:
            return t["grade"], t["grade_emoji"]
    return "Vàng", "🟡"
def _calc_tower_enemy(floor):
    is_boss = False
    tier_idx = (floor - 1) // 30
    tier_scales = [1.0, 2.5, 6.0, 15.0, 40.0]
    scale = tier_scales[min(tier_idx, 4)]
    within_tier = ((floor - 1) % 30) / 29.0
    scale *= (1.0 + within_tier * 0.8)
    if is_boss:
        scale *= 2.5
    base_atk = int(500 * scale)
    base_hp  = int(base_atk * 10)
    base_def = int(base_atk * 0.8)
    spd      = round(100 + floor * 8.5, 2)
    bao_kick = round(30 + floor * 0.24, 2)
    sat_bao  = round(200 + floor * 3.5, 2)
    chinh_xac = round(50 + floor * 0.22, 2)
    ne_tranh  = round(30 + floor * 0.24, 2)
    phan_don  = round(30 + floor * 0.24, 2)
    khang_bao = round(30 + floor * 0.24, 2)
    khang_phan = round(30 + floor * 0.24, 2)
    if is_boss:
        boss_info = TOWER_BOSSES.get(floor, {"name": f"Tháp Boss Tầng {floor}", "emoji": "👊", "title": ""})
        name = f"{boss_info['emoji']} {boss_info['name']}"
    else:
        normal_names = [
            "Thạch Khối Ma", "Hỏa Hồ Ly", "Lôi Điểu", "Băng Lang", "Độc Xà Tinh",
            "Cốt Linh Quỷ", "Phong Ưng", "Huyết Sói", "Thiết Giáp Hùng", "Ngân Hổ",
            "Lôi Hổ Tinh", "Hắc Ưng Ma", "Thiên Tàm", "Kim Xà Vương", "Ngọc Kỳ Lân",
        ]
        seed = (floor * 7 + 13) % len(normal_names)
        name = normal_names[seed]
    grade, grade_emoji = _get_tower_grade(floor)
    power = int(base_atk * 0.3 + base_hp * 0.05 + base_def * 0.2)
    return {
        "name":       name,
        "atk":        base_atk,
        "hp":         base_hp,
        "def":        base_def,
        "power":      power,
        "grade":      grade,
        "grade_emoji": grade_emoji,
        "spd":        spd,
        "bao_kick":   bao_kick,
        "sat_bao":    sat_bao,
        "chinh_xac":  chinh_xac,
        "ne_tranh":   ne_tranh,
        "phan_don":   phan_don,
        "khang_bao":  khang_bao,
        "khang_phan": khang_phan,
        "is_boss":    is_boss,
    }
def _calc_player_tower_stats(p):
    realm = _get_realm(p["realm"])
    atk = p.get("atk", 10)
    def_ = p.get("def", 10)
    hp = int(1000 + p.get("qi", 0) * 0.002 + def_ * 5 + realm["multiplier"] * 500)
    return atk, def_, hp
def _simulate_tower_battle(player_name, p_atk, p_def, p_hp, enemy):
    e_hp  = enemy["hp"]
    e_atk = enemy["atk"]
    e_def = enemy["def"]
    cur_p_hp = p_hp
    logs = []
    hiep = 0
    while cur_p_hp > 0 and e_hp > 0 and hiep < 30:
        hiep += 1
        hiep_lines = []
        crit_p = random.random() < 0.20
        dmg_p  = int(p_atk * random.uniform(0.85, 1.15))
        dmg_p  = max(1, dmg_p - int(e_def * 0.3))
        if crit_p:
            dmg_p = int(dmg_p * random.uniform(2.0, 3.0))
        ne_enemy = random.random() < (enemy["ne_tranh"] / 300.0)
        if ne_enemy:
            hiep_lines.append(f"  🔹{player_name} ⚔️ {'💥 Chí mạng! ' if crit_p else ''}{enemy['name']} 🌀 né!")
        else:
            e_hp -= dmg_p
            hiep_lines.append(f"  🔹{player_name} ⚔️ {'💥 Chí mạng! ' if crit_p else ''}Gây {dmg_p:,} sát thương\n  {enemy['name']}: {max(0,e_hp):,}❤️")
        if e_hp > 0:
            crit_e = random.random() < (enemy["bao_kick"] / 200.0)
            dmg_e  = int(e_atk * random.uniform(0.85, 1.15))
            dmg_e  = max(1, dmg_e - int(p_def * 0.3))
            if crit_e:
                dmg_e = int(dmg_e * (enemy["sat_bao"] / 200.0))
            ne_player = random.random() < 0.15
            if ne_player:
                hiep_lines.append(f"  🔹{enemy['name']} ⚔️ {player_name} 🌀 né!\n  {player_name}: {max(0,cur_p_hp):,}❤️")
            else:
                cur_p_hp -= dmg_e
                hiep_lines.append(f"  🔹{enemy['name']} ⚔️ Gây {dmg_e:,} sát thương\n  {player_name}: {max(0,cur_p_hp):,}❤️")
        logs.append((hiep, hiep_lines))
    win = e_hp <= 0
    return win, logs, hiep
def _get_tower_pet_encounter(floor):
    if random.random() < TOWER_PET_ENCOUNTER_CHANCE:
        pet = random.choice(THU_CUNG_SHOP)
        return {
            "pet_id":  pet["id"],
            "qi_cost": pet["price"],
        }
    return None
def _path_tower_record():
    os.makedirs(DATA_DIR, exist_ok=True)
    return f"{DATA_DIR}/tower_records.json"
def _load_tower_records():
    try:
        with open(_path_tower_record(), "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}
def _save_tower_records(records):
    with open(_path_tower_record(), "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)
def _get_player_tower_floor(uid):
    records = _load_tower_records()
    return records.get(str(uid), {}).get("floor", 0)
def _set_player_tower_floor(uid, floor, name):
    records = _load_tower_records()
    records[str(uid)] = {"floor": floor, "name": name}
    _save_tower_records(records)
def _cmd_leothap(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    current_floor = _get_player_tower_floor(uid)
    target_floor = None
    if args and args[0].isdigit():
        target_floor = int(args[0])
        if not (1 <= target_floor <= TOWER_MAX_FLOOR):
            body = f"  Tầng không hợp lệ! (1 - {TOWER_MAX_FLOOR})"
            self.replyMessageStyle(_msg_box("❌","THÔNG THIÊN THÁP",body),data,threadId,type,color="r",title="",userId=userId)
            return
        if target_floor > current_floor + 1:
            body = f"  Ngươi chưa đạt tầng {target_floor}!\n  Tầng cao nhất đã qua: {current_floor}"
            self.replyMessageStyle(_msg_box("❌","THÔNG THIÊN THÁP",body),data,threadId,type,color="r",title="",userId=userId)
            return
    else:
        target_floor = current_floor + 1
    if target_floor > TOWER_MAX_FLOOR:
        body = f"  🎉 Ngươi đã chinh phục toàn bộ {TOWER_MAX_FLOOR} tầng Thông Thiên Tháp!\n  Thiên hạ vô địch!"
        self.replyMessageStyle(_msg_box("🌌","THÔNG THIÊN THÁP",body),data,threadId,type,color="gr",title="",userId=userId)
        return
    enemy = _calc_tower_enemy(target_floor)
    p_atk, p_def, p_hp = _calc_player_tower_stats(p)
    win, logs, total_hiep = _simulate_tower_battle(p["name"], p_atk, p_def, p_hp, enemy)
    tstats = p.setdefault("tower_stats", {"attempts": 0, "wins": 0})
    tstats["attempts"] = tstats.get("attempts", 0) + 1
    if win:
        tstats["wins"] = tstats.get("wins", 0) + 1
    battle_lines = []
    for hiep_num, lines in logs:
        battle_lines.append(f"\n  ━━━━━🎯Hiệp {hiep_num}━━━━━\n" + "\n".join(lines))
    battle_text = "\n".join(battle_lines)
    grade_txt = f"{enemy['grade_emoji']} {enemy['grade']}"
    if win:
        if target_floor > current_floor:
            _set_player_tower_floor(uid, target_floor, p["name"])
        stone_min, stone_max, qi_min, qi_max = _calc_tower_reward(target_floor)
        stone_gain = random.randint(stone_min, stone_max)
        qi_gain    = int(random.randint(qi_min, qi_max) * QI_EARN_MULT)
        bonus_drop = ""
        roll_drop = random.random()
        if roll_drop < 0.03:
            drop_item = random.choice(LINH_BAO_SHOP + DAN_DUOC_SHOP)
            p.setdefault("inventory", {})[drop_item["id"]] = p["inventory"].get(drop_item["id"], 0) + 1
            stone_gain += 500
            bonus_drop = f"\n  🎁 Rơi ra: {drop_item['emoji']} {drop_item['name']} → vào kho! (+500💠)"
        elif roll_drop < 0.08:
            drop_item = random.choice(PHAO_BAO_SHOP)
            p.setdefault("inventory", {})[drop_item["id"]] = p["inventory"].get(drop_item["id"], 0) + 1
            stone_gain += 150
            bonus_drop = f"\n  🎁 Rơi ra: {drop_item['emoji']} {drop_item['name']} → vào kho! (+150💠)"
        elif roll_drop < 0.14:
            gem_qty = _random_ngoc_tran_co_qty(max_tier=2 if target_floor < 50 else 3)
            p.setdefault("inventory", {})["ngoc_tran_co"] = p["inventory"].get("ngoc_tran_co", 0) + gem_qty
            bonus_drop = f"\n  🔷 Rơi ra: Ngọc Trận Cơ x{gem_qty} → vào kho!"
        mtl_gain = 1 + target_floor // 30
        p["stones"]      = p.get("stones", 0) + stone_gain
        p["qi"]          = p.get("qi", 0) + qi_gain
        p["qi_total"]    = p.get("qi_total", 0) + qi_gain
        p["ma_ton_lenh"] = p.get("ma_ton_lenh", 0) + mtl_gain
        _save_player(uid, p)
        reward_text = (
            f"  🎁 Phần thưởng:\n"
            f"  💠 Linh thạch: +{stone_gain}\n"
            f"  💧 Linh khí: +{_format_num(qi_gain)}\n"
            f"  🎫 Ma Tôn Lệnh: +{mtl_gain}"
            f"{bonus_drop}"
        )
        header = f"🏯 Vượt ải Thông Thiên Tháp Tầng {target_floor} thành công! 🎉"
        body = (
            f"  🚦 {p['name']}\n"
            f"  {header}\n"
            f"{battle_text}\n\n"
            f"  🏆 Kết quả: {p['name']} Thắng!\n\n"
            f"{reward_text}"
        )
        enc = _get_tower_pet_encounter(target_floor)
        if enc:
            pet_info = _item_by_id(enc["pet_id"])
            if pet_info and p.get("qi", 0) >= enc["qi_cost"]:
                TOWER_PET_PENDING[uid] = {
                    "pet_id":  enc["pet_id"],
                    "qi_cost": enc["qi_cost"],
                    "floor":   target_floor,
                }
                pet_msg = (
                    f"\n\n  ✨✨✨ PHÁT HIỆN LINH THÚ! ✨✨✨\n"
                    f"  {pet_info['emoji']} {pet_info['name']} xuất hiện giữa đống tàn tích!\n"
                    f"  Linh thú này dường như đang trong hoàn cảnh nguy hiểm...\n\n"
                    f"  💰 Chi phí thu phục: {_format_num(enc['qi_cost'])} linh khí\n"
                    f"  💧 Linh khí ngươi có: {_format_num(p['qi'])}\n\n"
                    f"  👉 Nhập {_cc(self)} ok để thu phục và tiêu {_format_num(enc['qi_cost'])} LK\n"
                    f"  👉 Nhập {_cc(self)} huy để bước qua, bỏ lại linh thú"
                )
                body += pet_msg
        self.replyMessageStyle(_msg_box("🏯","THÔNG THIÊN THÁP",body),data,threadId,type,color="gr",title="",userId=userId)
    else:
        body = (
            f"  🚦 {p['name']}\n"
            f"  ❌ Thất bại tại Tầng {target_floor}!\n"
            f"{battle_text}\n\n"
            f"  💀 Kết quả: {p['name']} Thua!\n"
            f"  Hãy tăng cường tu luyện và thử lại!"
        )
        self.replyMessageStyle(_msg_box("💀","THÔNG THIÊN THÁP",body),data,threadId,type,color="r",title="",userId=userId)
def _cmd_soithap(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    current_floor = _get_player_tower_floor(uid)
    if args and args[0].isdigit():
        target_floor = int(args[0])
        if not (1 <= target_floor <= TOWER_MAX_FLOOR):
            body = f"  Tầng không hợp lệ! (1 - {TOWER_MAX_FLOOR})"
            self.replyMessageStyle(_msg_box("❌","THÔNG THIÊN THÁP",body),data,threadId,type,color="r",title="",userId=userId)
            return
    else:
        target_floor = current_floor + 1
        if target_floor > TOWER_MAX_FLOOR:
            target_floor = TOWER_MAX_FLOOR
    enemy = _calc_tower_enemy(target_floor)
    p_atk, p_def, p_hp = _calc_player_tower_stats(p)
    stone_min, stone_max, qi_min, qi_max = _calc_tower_reward(target_floor)
    rw_txt = f"  💠 {stone_min}-{stone_max} linh thạch\n  💧 {_format_num(qi_min)}-{_format_num(qi_max)} linh khí"
    body = (
        f"  🛎️ Trấn giữ 🏯 Thông Thiên Tháp Tầng {target_floor}\n"
        f"  {enemy['name']}\n\n"
        f"  💪 Sức mạnh: {enemy['power']:,}\n"
        f"  🪬 Phẩm: {enemy['grade']} {enemy['grade_emoji']}\n\n"
        f"  🧬 Chỉ số:\n"
        f"  ➜ ⚔️ Công: {enemy['atk']:,}\n"
        f"  ➜ ❤️ HP: {enemy['hp']:,}\n"
        f"  ➜ 🛡️ Thủ: {enemy['def']:,}\n"
        f"  ➜ ⚡ Tốc: {enemy['spd']}\n"
        f"  ➜ 💢 Bạo Kích: {enemy['bao_kick']}%\n"
        f"  ➜ 💥 Sát Thương Bạo: {enemy['sat_bao']}%\n"
        f"  ➜ 🎯 Chính Xác: {enemy['chinh_xac']}%\n"
        f"  ➜ 🌀 Né Tránh: {enemy['ne_tranh']}%\n"
        f"  ➜ 🔁 Phản Đòn: {enemy['phan_don']}%\n"
        f"  ➜ 🔰 Kháng Bạo: {enemy['khang_bao']}%\n"
        f"  ➜ 💫 Kháng Phản: {enemy['khang_phan']}%\n\n"
        f"  ⚔️ Chỉ số ngươi:\n"
        f"  ➜ Công: {p_atk:,} · Thủ: {p_def:,} · HP: {p_hp:,}\n\n"
        f"  🏆 Phần thưởng:\n{rw_txt}"
    )
    self.replyMessageStyle(_msg_box("🔍","SOI THÁP",body),data,threadId,type,color="gr",title="",userId=userId)
def _cmd_bxhthap(self, data, userId, threadId, type):
    records = _load_tower_records()
    if not records:
        body = "  Chưa có ai chinh phục Thông Thiên Tháp!"
        self.replyMessageStyle(_msg_box("🏆","BXH THÔNG THIÊN THÁP",body),data,threadId,type,color="yl",title="",userId=userId)
        return
    sorted_records = sorted(records.items(), key=lambda x: x[1].get("floor", 0), reverse=True)[:10]
    medals = ["🥇","🥈","🥉"]
    lines  = []
    for i, (uid, rec) in enumerate(sorted_records):
        medal = medals[i] if i < 3 else f"{i+1}."
        floor = rec.get("floor", 0)
        name  = rec.get("name", f"Tu sĩ #{uid[-4:]}")
        grade, grade_emoji = _get_tower_grade(min(floor, TOWER_MAX_FLOOR)) if floor > 0 else ("?","❓")
        lines.append(f"  {medal} {name}\n     🏯 Tầng {floor} · {grade_emoji} {grade}")
    body = "  🏯 Ai leo cao nhất Thông Thiên Tháp?\n\n" + "\n\n".join(lines)
    self.replyMessageStyle(_msg_box("🏆","BXH THÔNG THIÊN THÁP",body),data,threadId,type,color="gr",title="",userId=userId)
def _cmd_thap_rewards(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    current_floor = _get_player_tower_floor(uid)
    if args and args[0].isdigit():
        floor = max(1, min(int(args[0]), TOWER_MAX_FLOOR))
    else:
        floor = min(current_floor + 1, TOWER_MAX_FLOOR)
    stone_min, stone_max, qi_min, qi_max = _calc_tower_reward(floor)
    mtl_gain = 1 + floor // 30
    body = (
        f"  🎁 Phần thưởng Tầng {floor}:\n"
        f"  💠 {stone_min}-{stone_max} linh thạch\n"
        f"  💧 {_format_num(qi_min)}-{_format_num(qi_max)} linh khí\n"
        f"  🎫 +{mtl_gain} Ma Tôn Lệnh"
    )
    self.replyMessageStyle(_msg_box("🎁", "PHẦN THƯỞNG THÁP", body), data, threadId, type, color="gr", title="", userId=userId)
def _cmd_thap_auto(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    current_floor = _get_player_tower_floor(uid)
    MAX_RUNS = 15
    runs = 0
    total_stone = total_qi = total_mtl = 0
    last_floor = current_floor
    stopped_reason = "🔁 Đạt giới hạn số lượt tự động cày (15 tầng/lượt)."
    while runs < MAX_RUNS:
        target_floor = last_floor + 1
        if target_floor > TOWER_MAX_FLOOR:
            stopped_reason = "🎉 Đã chinh phục toàn bộ Thông Thiên Tháp!"
            break
        enemy = _calc_tower_enemy(target_floor)
        p_atk, p_def, p_hp = _calc_player_tower_stats(p)
        win, _logs, _hiep = _simulate_tower_battle(p["name"], p_atk, p_def, p_hp, enemy)
        tstats = p.setdefault("tower_stats", {"attempts": 0, "wins": 0})
        tstats["attempts"] = tstats.get("attempts", 0) + 1
        runs += 1
        if not win:
            stopped_reason = f"💀 Dừng lại tại Tầng {target_floor} (thất bại)"
            break
        tstats["wins"] = tstats.get("wins", 0) + 1
        _set_player_tower_floor(uid, target_floor, p["name"])
        last_floor = target_floor
        stone_min, stone_max, qi_min, qi_max = _calc_tower_reward(target_floor)
        stone_gain = random.randint(stone_min, stone_max)
        qi_gain    = int(random.randint(qi_min, qi_max) * QI_EARN_MULT)
        mtl_gain   = 1 + target_floor // 30
        p["stones"]      = p.get("stones", 0) + stone_gain
        p["qi"]          = p.get("qi", 0) + qi_gain
        p["qi_total"]    = p.get("qi_total", 0) + qi_gain
        p["ma_ton_lenh"] = p.get("ma_ton_lenh", 0) + mtl_gain
        total_stone += stone_gain
        total_qi    += qi_gain
        total_mtl   += mtl_gain
    _save_player(uid, p)
    body = (
        f"  🤖 Tự động leo tháp: {runs} lượt, hiện dừng ở Tầng {last_floor}.\n\n"
        f"  🎁 Tổng thu hoạch:\n"
        f"  💠 +{total_stone} linh thạch\n"
        f"  💧 +{_format_num(total_qi)} linh khí\n"
        f"  🎫 +{total_mtl} Ma Tôn Lệnh\n\n"
        f"  {stopped_reason}"
    )
    color = "gr" if last_floor > current_floor else "yl"
    self.replyMessageStyle(_msg_box("🤖", "TỰ ĐỘNG LEO THÁP", body), data, threadId, type, color=color, title="", userId=userId)
def _cmd_thap_info(self, data, userId, threadId, type, p):
    uid = str(userId)
    current_floor = _get_player_tower_floor(uid)
    tstats   = p.get("tower_stats", {"attempts": 0, "wins": 0})
    attempts = tstats.get("attempts", 0)
    wins     = tstats.get("wins", 0)
    winrate  = round(wins / attempts * 100, 1) if attempts else 0
    next_floor = min(current_floor + 1, TOWER_MAX_FLOOR)
    stone_min, stone_max, qi_min, qi_max = _calc_tower_reward(next_floor)
    mtl_gain = 1 + next_floor // 30
    mtl = p.get("ma_ton_lenh", 0)
    parts = [
        ("🗼 THIÊN TẦNG THÁP 🗼\n", None), (f"{DIV}\n\n", None),
        ("  📍 Tầng hiện tại: ", None), (f"{current_floor}/{TOWER_MAX_FLOOR}\n", COLOR_YELLOW),
        ("  🏆 Cao nhất: ", None), (f"Tầng {current_floor}\n", COLOR_YELLOW),
        ("  🎫 Ma Tôn Lệnh: ", None), (f"{mtl}\n\n", COLOR_ORANGE),
        ("  📊 Thống kê:\n", None),
        (f"    • Tổng lần thử: {attempts}\n", None),
        (f"    • Tỷ lệ thắng: {winrate}%\n\n", None),
        ("  🎁 Phần thưởng kế tiếp — Tầng ", None), (f"{next_floor}", COLOR_YELLOW), (":\n", None),
        (f"    💠 {stone_min}-{stone_max} LT · 💧 {_format_num(qi_min)}-{_format_num(qi_max)} LK · 🎫 +{mtl_gain}\n\n", COLOR_ORANGE),
        ("  Lệnh:\n", None),
        (f"  • {_cc(self)} thap challenge [n] — Thách đấu tầng\n", None),
        (f"  • {_cc(self)} thap auto — Tự động leo tháp ⚡\n", None),
        (f"  • {_cc(self)} thap soi [n] — Soi tầng trước khi đánh\n", None),
        (f"  • {_cc(self)} thap top — Bảng xếp hạng\n", None),
        (f"  • {_cc(self)} thap shop — Cửa hàng đổi Ma Tôn Lệnh\n", None),
        (f"  • {_cc(self)} thap rewards [n] — Xem phần thưởng tầng\n", None),
        (DIV, None),
    ]
    _reply_colored(self, data, userId, threadId, type, parts)
def _cmd_thap(self, data, userId, threadId, type, p, args):
    sub2 = args[0].lower() if args else "info"
    if sub2 in ("challenge", "thachdau", "leo", "danh"):
        _cmd_leothap(self, data, userId, threadId, type, p, args[1:])
        return
    if sub2 in ("auto", "tudong"):
        _cmd_thap_auto(self, data, userId, threadId, type, p, args[1:])
        return
    if sub2 in ("top", "bxh", "rank", "xephang"):
        _cmd_bxhthap(self, data, userId, threadId, type)
        return
    if sub2 in ("soi", "peek", "xem"):
        _cmd_soithap(self, data, userId, threadId, type, p, args[1:])
        return
    if sub2 in ("shop", "cuahang"):
        if len(args) > 1 and args[1].lower() in ("buy", "mua"):
            _cmd_thap_shop_buy(self, data, userId, threadId, type, p, args[2:])
        else:
            _cmd_thap_shop_list(self, data, userId, threadId, type, p)
        return
    if sub2 in ("rewards", "thuong", "reward"):
        _cmd_thap_rewards(self, data, userId, threadId, type, p, args[1:])
        return
    _cmd_thap_info(self, data, userId, threadId, type, p)
def _cmd_thu_phuc_pet(self, data, userId, threadId, type, p, answer):
    uid = str(userId)
    pending = TOWER_PET_PENDING.get(uid)
    if not pending:
        return False
    pet_id  = pending["pet_id"]
    qi_cost = pending["qi_cost"]
    floor   = pending["floor"]
    pet_info = _item_by_id(pet_id)
    del TOWER_PET_PENDING[uid]
    if answer in ("ok", "ок", "OK", "Ok"):
        if p.get("qi", 0) < qi_cost:
            body = (
                f"  Linh khí không đủ để thu phục!\n"
                f"  Cần: {_format_num(qi_cost)} · Có: {_format_num(p.get('qi',0))}\n"
                f"  {pet_info['emoji']} {pet_info['name']} đã bỏ đi..."
            )
            self.replyMessageStyle(_msg_box("❌","THU PHỤC THẤT BẠI",body),data,threadId,type,color="r",title="",userId=userId)
            return True
        old_pet_id = p.get("pet")
        if old_pet_id and old_pet_id != pet_id:
            old_pet = _item_by_id(old_pet_id)
            if old_pet:
                p["atk"] = max(10, p.get("atk", 10) - old_pet.get("atk_bonus", 0))
                p["def"] = max(10, p.get("def", 10) - old_pet.get("def_bonus", 0))
        p["qi"]  = p.get("qi", 0) - qi_cost
        p["atk"] = p.get("atk", 10) + pet_info.get("atk_bonus", 0)
        p["def"] = p.get("def", 10) + pet_info.get("def_bonus", 0)
        p["pet"] = pet_id
        p["pet_bonus_synced"] = True
        _save_player(uid, p)
        body = (
            f"  {pet_info['emoji']} {pet_info['name']} đã theo ngươi tu hành!\n\n"
            f"  💰 Tiêu tốn: {_format_num(qi_cost)} linh khí\n"
            f"  💧 LK còn lại: {_format_num(p['qi'])}\n"
            f"  ⚔️ Công: {p['atk']} · 🛡️ Thủ: {p['def']}\n\n"
            f"  🐾 Linh thú hoạn nạn nay đã là bạn đồng hành!"
        )
        self.replyMessageStyle(_msg_box("✅","THU PHỤC THÀNH CÔNG",body),data,threadId,type,color="gr",title="",userId=userId)
        return True
    elif answer in ("huy", "HUY", "Huy", "bỏ", "bo"):
        body = (
            f"  Ngươi bước qua, để lại {pet_info['emoji']} {pet_info['name']}...\n"
            f"  Linh thú nhìn theo bóng ngươi khuất xa. Hoặc là một cơ duyên khác đang chờ?"
        )
        self.replyMessageStyle(_msg_box("🚶","BỎ QUA LINH THÚ",body),data,threadId,type,color="yl",title="",userId=userId)
        return True
    return False
BICANH_THELUC_MAX   = 100
NGO_TINH_CAP         = 100
PHU_DUYEN_CAP        = 1000
BICANH_QI_NERF_MULT = 0.6
BICANH_THELUC_REGEN = 180
BICANH_TIME_BONUS_CAP_MIN = 180
BICANH_TIME_BONUS_MAX_PCT = 150
BICANH_BOSS_BASE_CHANCE   = 0.15
BICANH_BOSS_TIME_BONUS    = 0.55
BICANH_TICK_SEC           = 180
BICANH_HP_MAX              = 100
BICANH_INJURY_CHANCE       = 0.025
BICANH_INJURY_DMG_RANGE    = (25, 50)
BICANH_INJURY_PENALTY_PCT  = 50
BICANH_TICK_MAX_PER_CALL   = 5000
def _bicanh_tick_update(p):
    cur = p.get("bicanh_current")
    if not cur or cur.get("injured"):
        return cur
    now        = int(time.time())
    entered_at = cur.get("entered_at", now)
    last_tick  = cur.get("last_tick_at", entered_at)
    hp         = cur.get("hp", BICANH_HP_MAX)
    ticks_passed = min(BICANH_TICK_MAX_PER_CALL, int((now - last_tick) // BICANH_TICK_SEC))
    if ticks_passed <= 0:
        cur.setdefault("hp", hp)
        cur.setdefault("last_tick_at", last_tick)
        p["bicanh_current"] = cur
        return cur
    injured_after = None
    for i in range(1, ticks_passed + 1):
        if random.random() < BICANH_INJURY_CHANCE:
            hp -= random.randint(*BICANH_INJURY_DMG_RANGE)
            if hp <= 0:
                hp = 0
                injured_after = i
                break
    cur["hp"] = hp
    if injured_after:
        cur["injured"]      = True
        cur["injured_at"]   = last_tick + injured_after * BICANH_TICK_SEC
        cur["last_tick_at"] = cur["injured_at"]
    else:
        cur["last_tick_at"] = last_tick + ticks_passed * BICANH_TICK_SEC
    p["bicanh_current"] = cur
    return cur
_BICANH_TIERS = [
    (0,  [("Rừng Hoang",              "🌲", "Nơi cư trú của dã thú đê cấp."),
          ("Đầm Lầy Chết",            "🐊", "Đầm lầy độc khí, nhiều thảo dược lạ.")]),
    (4,  [("Hắc Phong Cốc",           "🌪️", "Cuồng phong đen cuốn phăng vạn vật."),
          ("Huyết Trạch Nguyên",      "🩸", "Bình nguyên nhuốm máu yêu thú cổ.")]),
    (8,  [("Vân Đỉnh Sơn",            "⛰️", "Đỉnh núi quanh năm mây phủ, linh khí dồi dào."),
          ("Ma Yêu Uyên",             "👹", "Vực sâu giam cầm yêu ma cổ đại.")]),
    (12, [("Cửu U Cổ Mộ",             "⚰️", "Mộ cổ chín tầng u ám, cạm bẫy trùng trùng."),
          ("Thiên Lôi Cốc",           "⚡", "Sấm sét gầm vang suốt bốn mùa.")]),
    (16, [("Hư Không Đảo",            "🌀", "Đảo trôi nổi giữa hư không hỗn loạn."),
          ("Băng Nguyệt Cực Địa",     "❄️", "Băng giá vĩnh cửu dưới ánh trăng lạnh.")]),
    (19, [("Kiếp Vân Phong",          "🌩️", "Đỉnh núi thường xuyên giáng kiếp lôi."),
          ("Vong Xuyên Hà",           "🌊", "Dòng sông ranh giới giữa sinh và tử.")]),
    (22, [("Chân Tiên Cấm Địa",       "🏔️", "Cấm địa xưa kia Chân Tiên tử trận."),
          ("Huyền Hoàng Thâm Uyên",   "🕳️", "Vực sâu hỗn độn nguyên thủy.")]),
    (26, [("Địa Tiên Tàn Cảnh",       "🏚️", "Tàn tích điện các của Địa Tiên thất truyền."),
          ("Cửu Trọng Ma Vực",        "🔥", "Chín tầng ma vực lửa cháy vĩnh viễn.")]),
    (30, [("Kim Tiên Bí Vực",         "🌟", "Bí vực chỉ Kim Tiên mới có thể mở ra."),
          ("Vô Tận Hư Không",         "🌌", "Không gian vô tận không thấy điểm cuối.")]),
    (34, [("Chuẩn Thánh Chiến Trường","⚔️", "Chiến trường cổ đại của các Chuẩn Thánh."),
          ("Hồng Hoang Di Tích",      "🗿", "Di tích sót lại từ thời hồng hoang khai thiên.")]),
]
def _build_bicanh_sites():
    sites = []
    for idx, (realm_id, zone_list) in enumerate(_BICANH_TIERS):
        cost = 10
        for zi, (name, emoji, desc) in enumerate(zone_list):
            site_id = (idx + 1) + zi * 100
            sites.append({
                "id": site_id, "zone": zi, "name": name, "emoji": emoji,
                "desc": desc, "min_realm": realm_id, "the_luc_cost": cost,
            })
    return sites
BICANH_SITES = _build_bicanh_sites()
BICANH_OUTCOMES = [
    {"key": "dai",    "w": 5,  "label": "🌟 ĐẠI CƠ DUYÊN!",     "color": COLOR_ORANGE, "sm": 3.0, "qm": 2.5, "desc": "Ngươi phát hiện kỳ trân dị bảo, thu hoạch vượt trội!"},
    {"key": "kyngo",  "w": 8,  "label": "📖 Kỳ Ngộ",           "color": COLOR_YELLOW, "sm": 1.3, "qm": 1.8, "desc": "Ngươi cảm ngộ được chút đạo vận, hấp thu Linh Khí tăng vọt!"},
    {"key": "tieu",   "w": 27, "label": "🍀 Tiểu Cơ Duyên",    "color": COLOR_GREEN,  "sm": 1.6, "qm": 1.2, "desc": "Ngươi nhặt được ít linh dược quý ven đường."},
    {"key": "binhan", "w": 40, "label": "➖ Bình An Vô Sự",     "color": None,         "sm": 1.0, "qm": 1.0, "desc": "Hành trình thám hiểm diễn ra suôn sẻ."},
    {"key": "nguy",   "w": 20, "label": "⚠️ Gặp Nguy Hiểm",    "color": COLOR_RED,    "sm": 0.5, "qm": 0.6, "desc": "Ngươi bị dã thú hoang tập kích, thất thoát một phần chiến lợi phẩm!"},
]
BICANH_LAST_LIST = {}
BICANH_LIST_TTL  = 300
KHO_LAST_LIST = {}
KHO_LIST_TTL  = 300
def _bicanh_by_id(site_id):
    for s in BICANH_SITES:
        if s["id"] == site_id:
            return s
    return None
def _bicanh_recommended(p):
    realm_id = p.get("realm", 0)
    best = {}
    for s in BICANH_SITES:
        if s["min_realm"] <= realm_id:
            if s["zone"] not in best or s["min_realm"] > best[s["zone"]]["min_realm"]:
                best[s["zone"]] = s
    if not best:
        return [min(BICANH_SITES, key=lambda s: s["min_realm"])]
    return [best[z] for z in sorted(best.keys())]
def _bicanh_eligible_sorted(p):
    realm_id = p.get("realm", 0)
    eligible = [s for s in BICANH_SITES if s["min_realm"] <= realm_id]
    eligible.sort(key=lambda s: s["min_realm"], reverse=True)
    if not eligible:
        eligible = [min(BICANH_SITES, key=lambda s: s["min_realm"])]
    return eligible
def _sync_the_luc(p):
    now = int(time.time())
    last = p.get("the_luc_ts", now)
    cur  = p.get("the_luc", BICANH_THELUC_MAX)
    if cur < BICANH_THELUC_MAX:
        gained = (now - last) // BICANH_THELUC_REGEN
        if gained > 0:
            p["the_luc"]    = min(BICANH_THELUC_MAX, cur + gained)
            p["the_luc_ts"] = last + gained * BICANH_THELUC_REGEN
    else:
        p["the_luc_ts"] = now
    return p
def _calc_bicanh_reward(site):
    realm = _get_realm(site["min_realm"])
    mult  = realm["multiplier"]
    req   = realm.get("required_qi", 0)
    stone_min = int((10 + 300 * mult + req * 0.000002) * LT_EARN_MULT)
    stone_max = int(stone_min * 2.2)
    qi_min    = int((60 + 2000 * mult + req * 0.0004) * BICANH_QI_NERF_MULT)
    qi_max    = int(qi_min * 2.6)
    return stone_min, stone_max, qi_min, qi_max
def _bicanh_site_card(idx, site, recommended=True):
    tag = " (Đề Xuất)" if recommended else ""
    return (
        f"  [{idx}] 🌟{tag} 📍 {site['name']} (ID: {site['id']})\n"
        f"  🛡️ Yêu cầu: {_get_realm(site['min_realm'])['name']} | 🔋 Tốn: {site['the_luc_cost']} TL\n"
        f"  {site['emoji']} {site['desc']}"
    )
def _cmd_bicanh(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    p = _sync_the_luc(p)
    sub = args[0].lower() if args else "list"
    if sub in ("list", "ds", "danhsach"):
        show_all = len(args) > 1 and args[1].lower() == "all"
        page_size = 7
        if show_all:
            sites_all = sorted(BICANH_SITES, key=lambda s: s["min_realm"])
            page, _rest = _parse_shop_page(args[2:])
            total_pages = max(1, math.ceil(len(sites_all) / page_size))
            page = min(page, total_pages)
            start = (page - 1) * page_size
            sites = sites_all[start:start + page_size]
            parts = [
                (f"🗺️ DANH SÁCH BÍ CẢNH (Trang {page}/{total_pages}) 🗺️\n", f"{COLOR_ORANGE}+b"),
                (f"{DIV}\n", None),
            ]
            for i, s in enumerate(sites, start + 1):
                parts.append((f"  [{i}] 📍 {s['name']} ", "b"))
                parts.append((f"(ID: {s['id']})\n", COLOR_YELLOW))
                parts.append(("  🛡️ Yêu cầu: ", None))
                parts.append((_get_realm(s['min_realm'])['name'], f"{COLOR_YELLOW}+b"))
                parts.append((" | 🔋 Tốn: ", None))
                parts.append((f"{s['the_luc_cost']} TL\n", f"{COLOR_RED}+b"))
                parts.append((f"  {s['emoji']} {s['desc']}\n\n", COLOR_ORANGE))
            if total_pages > 1:
                parts.append((f"  💡 Xem trang tiếp: {_cc(self)} bicanh list all {page + 1 if page < total_pages else 1}\n", None))
            parts.append((f"  💡 Gõ {_cc(self)} bicanh di [ID] để thám hiểm.\n{DIV}", None))
        else:
            sites_all = _bicanh_eligible_sorted(p)
            page, _rest = _parse_shop_page(args[1:])
            total_pages = max(1, math.ceil(len(sites_all) / page_size))
            page = min(page, total_pages)
            start = (page - 1) * page_size
            sites = sites_all[start:start + page_size]
            parts = [
                (f"🗺️ DANH SÁCH BÍ CẢNH (Trang {page}/{total_pages}) 🗺️\n", f"{COLOR_ORANGE}+b"),
                (f"{DIV}\n", None),
                (f"  📝 Hiện {len(sites_all)}/{len(BICANH_SITES)} bí cảnh phù hợp cảnh giới.\n", None),
                (f"  💡 Dùng {_cc(self)} bicanh list all để xem tất cả.\n", None),
                (f"  💡 Gõ {_cc(self)} [số_thứ_tự] để đi nhanh bí cảnh.\n\n", None),
            ]
            for i, s in enumerate(sites, start + 1):
                if i == 1:
                    parts.append((f"  [{i}] 🌟 ", None))
                    parts.append(("(Đề Xuất)", f"{COLOR_RED}+b"))
                    parts.append((f" 📍 {s['name']} ", "b"))
                else:
                    parts.append((f"  [{i}] 📍 {s['name']} ", "b"))
                parts.append((f"(ID: {s['id']})\n", COLOR_YELLOW))
                parts.append(("  🛡️ Yêu cầu: ", None))
                parts.append((_get_realm(s['min_realm'])['name'], f"{COLOR_YELLOW}+b"))
                parts.append((" | 🔋 Tốn: ", None))
                parts.append((f"{s['the_luc_cost']} TL\n", f"{COLOR_RED}+b"))
                parts.append(("  👾 ", None))
                parts.append((f"{s['desc']}\n\n", COLOR_ORANGE))
            if total_pages > 1:
                parts.append((f"  💡 Xem trang tiếp: {_cc(self)} bicanh list {page + 1 if page < total_pages else 1}\n", None))
            parts.append((DIV, None))
        BICANH_LAST_LIST[uid] = {"ids": [s["id"] for s in sites], "offset": start, "ts": int(time.time())}
        _reply_rich(self, data, userId, threadId, type, parts)
        return
    if sub in ("di", "vao", "kham", "tham"):
        site = None
        if len(args) > 1 and args[1].isdigit():
            site = _bicanh_by_id(int(args[1]))
        if not site:
            recs = _bicanh_recommended(p)
            site = max(recs, key=lambda s: s["min_realm"]) if recs else None
        _cmd_bicanh_enter(self, data, userId, threadId, type, p, site)
        return
    if sub in ("ve", "quay", "tro", "return", "thoat"):
        _cmd_bicanh_ve(self, data, userId, threadId, type, p)
        return
    if sub in ("tt", "trangthai", "status", "kt", "check"):
        _cmd_bicanh_status(self, data, userId, threadId, type, p)
        return
    if sub in ("t", "auto", "tudong", "cay"):
        site = None
        if len(args) > 1 and args[1].isdigit():
            site = _bicanh_by_id(int(args[1]))
        _cmd_bicanh_auto(self, data, userId, threadId, type, p, site)
        return
    body = (
        f"  ⚡ {_cc(self)} bicanh list — Mở bản đồ Bí Cảnh\n"
        f"  💡 Hỗ trợ menu nhanh: Nhập trực tiếp số thứ tự (1,2,3...) sau khi mở danh sách để thám hiểm!\n"
        f"  🚀 {_cc(self)} bicanh di [ID Bí Cảnh] — Bắt đầu thám hiểm (Tốn Thể Lực), nếu không để ID sẽ tự động đi bí cảnh cao nhất theo cảnh giới của bạn\n"
        f"  🩺 {_cc(self)} bicanh tt — Xem nhanh trạng thái (HP) khi đang thám hiểm dở\n"
        f"  🔴 {_cc(self)} bicanh ve — Kết thúc thám hiểm, nhận chiến lợi phẩm\n"
        f"  🤖 {_cc(self)} bicanh t [ID] — Tự động cày liên tục đến khi thua hoặc hết Thể Lực\n"
        f"  ⚠️ Lưu ý: cứ {BICANH_TICK_SEC // 60} phút tính 1 sự kiện, có thể bị Trọng Thương (HP<=0) khiến hành trình dừng và mất {BICANH_INJURY_PENALTY_PCT}% tài nguyên!"
    )
    self.replyMessageStyle(_msg_box("🏔️", "BÍ CẢNH & LỊCH LUYỆN", body), data, threadId, type, color="gr", title="", userId=userId)
def _cmd_bicanh_quick(self, data, userId, threadId, type, p, num_str):
    uid  = str(userId)
    last = BICANH_LAST_LIST.get(uid)
    if not last or int(time.time()) - last["ts"] > BICANH_LIST_TTL:
        body = f"  Danh sách đã hết hạn, hãy xem lại {_cc(self)} bicanh list."
        self.replyMessageStyle(_msg_box("⏳", "BÍ CẢNH", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    idx = int(num_str)
    offset = last.get("offset", 0)
    if not (offset + 1 <= idx <= offset + len(last["ids"])):
        body = f"  Số thứ tự không hợp lệ! ({offset + 1} - {offset + len(last['ids'])})"
        self.replyMessageStyle(_msg_box("❌", "BÍ CẢNH", body), data, threadId, type, color="r", title="", userId=userId)
        return
    site = _bicanh_by_id(last["ids"][idx - 1 - offset])
    p = _sync_the_luc(p)
    _cmd_bicanh_enter(self, data, userId, threadId, type, p, site)
def _cmd_bicanh_enter(self, data, userId, threadId, type, p, site):
    uid = str(userId)
    if not site:
        body = "  Bí Cảnh không tồn tại!"
        self.replyMessageStyle(_msg_box("❌", "BÍ CẢNH", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if p.get("bicanh_current"):
        cur_site = _bicanh_by_id(p["bicanh_current"]["id"])
        cur_name = cur_site["name"] if cur_site else "?"
        body = f"  Ngươi đang thám hiểm {cur_name}!\n  Dùng {_cc(self)} bicanh ve để kết thúc trước."
        self.replyMessageStyle(_msg_box("⚠️", "BÍ CẢNH", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    if p.get("realm", 0) < site["min_realm"]:
        body = f"  Ngươi cần đạt {_get_realm(site['min_realm'])['name']} mới có thể vào {site['name']}!"
        self.replyMessageStyle(_msg_box("❌", "BÍ CẢNH", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if p.get("the_luc", BICANH_THELUC_MAX) < site["the_luc_cost"]:
        body = f"  Thể lực không đủ! Cần {site['the_luc_cost']} TL, ngươi còn {p.get('the_luc',0)} TL.\n  Thể lực hồi tự nhiên theo thời gian, hãy quay lại sau."
        self.replyMessageStyle(_msg_box("🔋", "THIẾU THỂ LỰC", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    p["the_luc"] = p.get("the_luc", BICANH_THELUC_MAX) - site["the_luc_cost"]
    now = int(time.time())
    p["bicanh_current"] = {
        "id": site["id"], "entered_at": now, "last_tick_at": now,
        "hp": BICANH_HP_MAX, "injured": False,
    }
    _save_player(uid, p)
    parts = [
        (f"🚀 Đạo hữu đã tiến vào {site['emoji']} {site['name']}!\n", COLOR_GREEN),
        ("⚠️ Lưu ý: ", COLOR_YELLOW),
        (f"Bí Cảnh tính sự kiện mỗi {BICANH_TICK_SEC // 60} phút. "
         f"Nếu bị trọng thương (HP<=0), đạo hữu sẽ dừng hành trình và đánh rơi {BICANH_INJURY_PENALTY_PCT}% tài nguyên!\n", None),
        (f"🔋 Thể lực còn lại: {p['the_luc']}/{BICANH_THELUC_MAX}\n", None),
        ("💡 ", None), (f"Dùng {_cc(self)} bicanh ve", COLOR_YELLOW), (" khi muốn kết thúc và thu hoạch.\n", None),
        ("💡 ", None), (f"Dùng {_cc(self)} bicanh tt", COLOR_YELLOW), (" để xem nhanh trạng thái giữa chừng.", None),
    ]
    _reply_colored(self, data, userId, threadId, type, parts)
def _cmd_bicanh_status(self, data, userId, threadId, type, p):
    uid = str(userId)
    cur = p.get("bicanh_current")
    if not cur:
        body = f"  Ngươi hiện không thám hiểm Bí Cảnh nào!\n  Dùng {_cc(self)} bicanh list để bắt đầu."
        self.replyMessageStyle(_msg_box("❌", "BÍ CẢNH", body), data, threadId, type, color="r", title="", userId=userId)
        return
    site = _bicanh_by_id(cur["id"]) or BICANH_SITES[0]
    _bicanh_tick_update(p)
    _save_player(uid, p)
    cur = p["bicanh_current"]
    elapsed_min = max(0.1, (int(time.time()) - cur.get("entered_at", int(time.time()))) / 60.0)
    hp = cur.get("hp", BICANH_HP_MAX)
    if cur.get("injured"):
        body = (
            f"  🩸 Đạo hữu đã bị Trọng Thương giữa {site['name']}, hành trình đã dừng lại!\n"
            f"  ⚠️ Thu hoạch sẽ bị giảm {BICANH_INJURY_PENALTY_PCT}% tài nguyên.\n"
            f"  💡 Dùng {_cc(self)} bicanh ve để rút lui và nhận những gì còn lại."
        )
        self.replyMessageStyle(_msg_box("🩸", "TRỌNG THƯƠNG", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if hp >= BICANH_HP_MAX:
        body = f"  ✅ Đạo hữu đang hoàn toàn khỏe mạnh tại {site['name']}, cứ an tâm thám hiểm tiếp!"
    elif hp >= 50:
        body = f"  🙂 Đạo hữu vẫn ổn tại {site['name']} (HP {hp}/{BICANH_HP_MAX}), tiếp tục thám hiểm được."
    else:
        body = f"  ⚠️ Đạo hữu đang bị thương nhẹ tại {site['name']} (HP {hp}/{BICANH_HP_MAX})! Cân nhắc rút lui sớm."
    body += f"\n  ⏱️ Đã treo: {elapsed_min:.1f} phút."
    self.replyMessageStyle(_msg_box("🧭", "TRẠNG THÁI BÍ CẢNH", body), data, threadId, type, color=("gr" if hp >= 50 else "yl"), title="", userId=userId)
BICANH_LOOT_TABLE = [
    {"id": "loot_hbd",  "name": "Huyết Bồ Đề",        "emoji": "🌺"},
    {"id": "loot_vr",   "name": "Vảy Rồng",            "emoji": "🐲"},
    {"id": "loot_thc",  "name": "Tụ Hồn Châu",         "emoji": "🔮"},
    {"id": "loot_rbtx", "name": "Rương Bạc Tinh Xảo",  "emoji": "🎁"},
    {"id": "loot_rgck", "name": "Rương Gỗ Cũ Kỹ",      "emoji": "📦"},
]
BICANH_RARE_LOOT = [
    {"id": "coduyen_ngoc", "name": "Cơ Duyên Ngọc",   "emoji": "🔯", "desc": "Linh ngọc kết tinh từ vận khí Thiên Địa, cực hiếm."},
    {"id": "coduyen_do",   "name": "Thiên Cơ Bí Đồ",  "emoji": "📜", "desc": "Bí đồ ghi lại một tia thiên cơ thoáng qua, cực hiếm."},
]
def _bicanh_rare_by_id(rid):
    for it in BICANH_RARE_LOOT:
        if it["id"] == rid:
            return it
    return None
DAN_XIN_DIA   = [it for it in DAN_DUOC_SHOP if it["id"].endswith("_dia")]
DAN_XIN_THIEN = [it for it in DAN_DUOC_SHOP if it["id"].endswith("_thien")]
RUONG_REWARD = {
    "loot_rgck": {"name": "Rương Gỗ Cũ Kỹ",     "lt": (300, 2000),   "qi": (500, 3000),   "pill_pool": DAN_XIN_DIA,   "pill_chance": 0.15, "rare_chance": 0.03},
    "loot_rbtx": {"name": "Rương Bạc Tinh Xảo", "lt": (2000, 12000), "qi": (3000, 18000), "pill_pool": DAN_XIN_THIEN, "pill_chance": 0.35, "rare_chance": 0.12},
}
def _bicanh_loot_by_id(loot_id):
    for it in BICANH_LOOT_TABLE:
        if it["id"] == loot_id:
            return it
    return None
def _roll_bicanh_loot(n_kinds, qty_range):
    picks = random.sample(BICANH_LOOT_TABLE, k=min(n_kinds, len(BICANH_LOOT_TABLE)))
    return [(it, random.randint(*qty_range)) for it in picks]
def _cmd_bicanh_ve(self, data, userId, threadId, type, p):
    uid = str(userId)
    cur = p.get("bicanh_current")
    if not cur:
        body = f"  Ngươi hiện không thám hiểm Bí Cảnh nào!\n  Dùng {_cc(self)} bicanh list để bắt đầu."
        self.replyMessageStyle(_msg_box("❌", "BÍ CẢNH", body), data, threadId, type, color="r", title="", userId=userId)
        return
    site = _bicanh_by_id(cur["id"]) or BICANH_SITES[0]
    stone_min, stone_max, qi_min, qi_max = _calc_bicanh_reward(site)
    _bicanh_tick_update(p)
    cur = p["bicanh_current"]
    injured = cur.get("injured", False)
    reward_end_ts = cur["injured_at"] if injured else int(time.time())
    elapsed_min = max(0.01, (reward_end_ts - cur.get("entered_at", reward_end_ts)) / 60.0)
    if elapsed_min < 1.0:
        p["bicanh_current"] = None
        _save_player(uid, p)
        parts = [
            (f"🚩 THÁM HIỂM: {site['name']} 🚩\n", COLOR_ORANGE),
            (f"  ⏱️ Thời gian treo: {elapsed_min:.2f} phút\n\n", None),
            ("  🏳️ CỜ TRẮNG\n", "b"),
            (
                "  Đạo hữu khám phá bí cảnh về quá nhanh, vẫn chưa khám phá được gì!\n"
                "  (Cần thám hiểm ít nhất 1 phút mới bắt đầu nhận được thu hoạch)\n",
                "b"
            ),
        ]
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    time_bonus_pct = min(elapsed_min, BICANH_TIME_BONUS_CAP_MIN) / BICANH_TIME_BONUS_CAP_MIN * BICANH_TIME_BONUS_MAX_PCT
    time_mult      = 1 + time_bonus_pct / 100
    outcome = random.choices(BICANH_OUTCOMES, weights=[o["w"] for o in BICANH_OUTCOMES], k=1)[0]
    stone_gain = int(random.randint(stone_min, stone_max) * outcome["sm"] * time_mult)
    qi_base    = int(random.randint(qi_min, qi_max) * outcome["qm"] * time_mult)
    equip_pct    = _bq_equip_bonus_pct(p)
    thamhiem_pct = _take_next_bicanh_bonus_pct(p)
    rate_pct     = _active_exp_rate_pct(p)
    total_pct    = equip_pct + thamhiem_pct + rate_pct
    equip_bonus  = int(qi_base * total_pct / 100)
    buff_bonus = 0
    buff_note  = ""
    if p.get("active_buff") and p.get("buff_uses", 0) > 0:
        item = _item_by_id(p["active_buff"])
        if item and item.get("qi_bonus", 0) > 0:
            used = min(p["buff_uses"], max(1, int(elapsed_min // 5)))
            buff_bonus = item["qi_bonus"] * used
            p["buff_uses"] -= used
            buff_note = f" (Đã gồm +{_format_vn(buff_bonus)} từ {item['name']})"
            if p["buff_uses"] <= 0:
                p["active_buff"] = None
                p["buff_uses"] = 0
    qi_gain = int((qi_base + equip_bonus + buff_bonus) * QI_EARN_MULT)
    lh_exp_pct = _luanhoi_pct(p, "exp_p")
    if lh_exp_pct:
        qi_gain += int(qi_gain * lh_exp_pct / 100)
    loot_rolls = []
    pill_drop  = None
    rare_drop  = None
    if outcome["key"] == "dai":
        loot_rolls = _roll_bicanh_loot(random.randint(3, 5), (5, 15))
        if DAN_XIN_DIA and random.random() < 0.55:
            pill_drop = random.choice(DAN_XIN_DIA)
        if random.random() < 0.10:
            rare_drop = random.choice(BICANH_RARE_LOOT)
    elif outcome["key"] == "kyngo":
        loot_rolls = _roll_bicanh_loot(random.randint(2, 3), (3, 10))
        if DAN_XIN_THIEN and random.random() < 0.35:
            pill_drop = random.choice(DAN_XIN_THIEN)
        if random.random() < 0.20:
            rare_drop = random.choice(BICANH_RARE_LOOT)
    elif outcome["key"] == "tieu":
        loot_rolls = _roll_bicanh_loot(random.randint(1, 2), (1, 6))
    elif outcome["key"] == "binhan" and elapsed_min >= 30:
        loot_rolls = _roll_bicanh_loot(1, (1, 3))
    loot_rolls = [(it, max(1, int(qty * time_mult))) for it, qty in loot_rolls]
    for it, qty in loot_rolls:
        p.setdefault("inventory", {})[it["id"]] = p["inventory"].get(it["id"], 0) + qty
    if pill_drop:
        p.setdefault("inventory", {})[pill_drop["id"]] = p["inventory"].get(pill_drop["id"], 0) + 1
    if rare_drop:
        p.setdefault("inventory", {})[rare_drop["id"]] = p["inventory"].get(rare_drop["id"], 0) + 1
    ngoc_qty = 0
    if outcome["key"] == "dai" and random.random() < 0.30:
        ngoc_qty = _random_ngoc_tran_co_qty(max_tier=3)
    elif outcome["key"] == "kyngo" and random.random() < 0.15:
        ngoc_qty = _random_ngoc_tran_co_qty(max_tier=2)
    if ngoc_qty:
        p.setdefault("inventory", {})["ngoc_tran_co"] = p["inventory"].get("ngoc_tran_co", 0) + ngoc_qty
    event_lines = []
    boss_chance = BICANH_BOSS_BASE_CHANCE + (time_bonus_pct / BICANH_TIME_BONUS_MAX_PCT) * BICANH_BOSS_TIME_BONUS
    if not injured and outcome["key"] != "nguy" and random.random() < boss_chance:
        boss_tpl   = random.choice(BOSS_TEMPLATES)
        bonus_qi   = int(qi_gain * random.uniform(0.5, 1.2))
        bonus_lt   = int(stone_gain * random.uniform(0.8, 1.5))
        qi_gain   += bonus_qi
        stone_gain += bonus_lt
        event_lines.append((
            f"  🔥 ĐÁNH BẠI BOSS [{site['name']}] {boss_tpl['name']}: +{_format_vn(bonus_qi)} EXP, +{_format_vn(bonus_lt)} LT!\n",
            COLOR_RED
        ))
    equip_total = equip_bonus + buff_bonus
    if equip_total > 0:
        event_lines.append((f"  ✨ Trang bị & Bí kíp: +{_format_vn(equip_total)} EXP (Tăng {total_pct:.0f}%).\n", COLOR_YELLOW))
    injury_note = ""
    if injured:
        keep_pct   = (100 - BICANH_INJURY_PENALTY_PCT) / 100
        stone_gain = int(stone_gain * keep_pct)
        qi_gain    = int(qi_gain * keep_pct)
        loot_rolls = [(it, max(1, int(qty * keep_pct))) for it, qty in loot_rolls]
        if pill_drop and random.random() >= keep_pct:
            pill_drop = None
        if rare_drop and random.random() >= keep_pct:
            rare_drop = None
        ngoc_qty = int(ngoc_qty * keep_pct)
        injury_note = (
            f"🩸 TRỌNG THƯƠNG! Đạo hữu bị tập kích giữa hành trình, buộc phải rút lui sớm\n"
            f"   và đánh rơi {BICANH_INJURY_PENALTY_PCT}% tài nguyên thu được!\n\n"
        )
    p["stones"]         = p.get("stones", 0) + stone_gain
    p["qi"]              = p.get("qi", 0) + qi_gain
    p["qi_total"]         = p.get("qi_total", 0) + qi_gain
    p["bicanh_current"]  = None
    _save_player(uid, p)
    loot_text = ""
    if loot_rolls or pill_drop or rare_drop:
        bits = [f"{it['emoji']} {it['name']} x{qty}" for it, qty in loot_rolls]
        if pill_drop:
            bits.append(f"{pill_drop['emoji']} {pill_drop['name']} x1")
        if rare_drop:
            bits.append(f"✨{rare_drop['emoji']} {rare_drop['name']} x1")
        loot_text = "  🎒 Vật phẩm: " + ", ".join(bits) + "\n"
    ngoc_text = f"  🔷 Ngọc Trận Cơ: x{ngoc_qty}\n" if ngoc_qty else ""
    parts = [
        (f"🚩 THÁM HIỂM: {site['name']} 🚩\n", COLOR_ORANGE),
        (injury_note, COLOR_RED),
        (f"  ⚙️ Chế độ: Thủ công | ⏱️ Thời gian treo: {elapsed_min:.1f} phút", None),
        (f" (+{time_bonus_pct:.0f}% thưởng)\n\n", COLOR_GREEN),
        (f"  {outcome['label']}\n", outcome["color"]),
        (f"  {outcome['desc']}\n\n", None),
        ("  🏆 Phần thưởng:\n", None),
        (f"  💠 +{_format_vn(stone_gain)} Linh thạch\n", COLOR_ORANGE),
        (f"  💧 +{_format_vn(qi_gain)} Linh khí (EXP)", COLOR_GREEN), (f"{buff_note}\n", COLOR_YELLOW),
        (loot_text, None),
        (ngoc_text, None),
    ]
    if event_lines:
        parts.append(("\n  📝 Nhật Ký Sự Kiện:\n", None))
        parts.extend(event_lines)
    parts.append((f"\n{DIV}", None))
    chain_result = _auto_breakthrough_chain(p)
    _save_player(uid, p)
    if chain_result:
        sent_card = _send_chain_breakthrough_result(self, data, userId, threadId, type, p, chain_result)
        if not sent_card:
            parts.extend(_chain_breakthrough_parts(chain_result))
    _reply_colored(self, data, userId, threadId, type, parts)
BICANH_AUTO_MAX_RUNS  = 30
BICANH_AUTO_LOSE_RATE = 0.10
def _cmd_bicanh_auto(self, data, userId, threadId, type, p, site=None):
    uid = str(userId)
    p = _sync_the_luc(p)
    if p.get("bicanh_current"):
        body = f"  Ngươi đang thám hiểm dở dang!\n  Dùng {_cc(self)} bicanh ve để kết thúc trước khi cày tự động."
        self.replyMessageStyle(_msg_box("⚠️", "BÍ CẢNH TỰ ĐỘNG", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    if not site:
        recs = _bicanh_recommended(p)
        site = max(recs, key=lambda s: s["min_realm"]) if recs else None
    if not site:
        body = "  Không tìm thấy Bí Cảnh phù hợp!"
        self.replyMessageStyle(_msg_box("❌", "BÍ CẢNH TỰ ĐỘNG", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if p.get("realm", 0) < site["min_realm"]:
        body = f"  Ngươi cần đạt {_get_realm(site['min_realm'])['name']} mới có thể vào {site['name']}!"
        self.replyMessageStyle(_msg_box("❌", "BÍ CẢNH TỰ ĐỘNG", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if p.get("the_luc", BICANH_THELUC_MAX) < site["the_luc_cost"]:
        body = f"  Thể lực không đủ! Cần {site['the_luc_cost']} TL, ngươi còn {p.get('the_luc',0)} TL."
        self.replyMessageStyle(_msg_box("🔋", "THIẾU THỂ LỰC", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    stone_min, stone_max, qi_min, qi_max = _calc_bicanh_reward(site)
    runs = 0
    total_stone = 0
    total_qi = 0
    loot_totals = {}
    pill_totals = {}
    rare_totals = {}
    lost = False
    outcome_counts = {}
    while runs < BICANH_AUTO_MAX_RUNS and p.get("the_luc", 0) >= site["the_luc_cost"]:
        p["the_luc"] -= site["the_luc_cost"]
        runs += 1
        if random.random() < BICANH_AUTO_LOSE_RATE:
            lost = True
            break
        outcome = random.choices(BICANH_OUTCOMES, weights=[o["w"] for o in BICANH_OUTCOMES], k=1)[0]
        outcome_counts[outcome["key"]] = outcome_counts.get(outcome["key"], 0) + 1
        stone_gain = int(random.randint(stone_min, stone_max) * outcome["sm"])
        qi_gain    = int(random.randint(qi_min, qi_max) * outcome["qm"] * QI_EARN_MULT)
        total_stone += stone_gain
        total_qi    += qi_gain
        loot_rolls = []
        if outcome["key"] == "dai":
            loot_rolls = _roll_bicanh_loot(random.randint(2, 4), (3, 10))
            if DAN_XIN_DIA and random.random() < 0.30:
                pill = random.choice(DAN_XIN_DIA)
                pill_totals[pill["id"]] = pill_totals.get(pill["id"], 0) + 1
                p.setdefault("inventory", {})[pill["id"]] = p["inventory"].get(pill["id"], 0) + 1
            if random.random() < 0.05:
                rare = random.choice(BICANH_RARE_LOOT)
                rare_totals[rare["id"]] = rare_totals.get(rare["id"], 0) + 1
                p.setdefault("inventory", {})[rare["id"]] = p["inventory"].get(rare["id"], 0) + 1
        elif outcome["key"] == "kyngo":
            loot_rolls = _roll_bicanh_loot(random.randint(1, 3), (2, 6))
            if DAN_XIN_THIEN and random.random() < 0.18:
                pill = random.choice(DAN_XIN_THIEN)
                pill_totals[pill["id"]] = pill_totals.get(pill["id"], 0) + 1
                p.setdefault("inventory", {})[pill["id"]] = p["inventory"].get(pill["id"], 0) + 1
            if random.random() < 0.10:
                rare = random.choice(BICANH_RARE_LOOT)
                rare_totals[rare["id"]] = rare_totals.get(rare["id"], 0) + 1
                p.setdefault("inventory", {})[rare["id"]] = p["inventory"].get(rare["id"], 0) + 1
        elif outcome["key"] == "tieu":
            loot_rolls = _roll_bicanh_loot(random.randint(1, 2), (1, 4))
        for it, qty in loot_rolls:
            loot_totals[it["id"]] = loot_totals.get(it["id"], 0) + qty
            p.setdefault("inventory", {})[it["id"]] = p["inventory"].get(it["id"], 0) + qty
    p["stones"]   = p.get("stones", 0) + total_stone
    p["qi"]        = p.get("qi", 0) + total_qi
    p["qi_total"]   = p.get("qi_total", 0) + total_qi
    equip_pct    = _bq_equip_bonus_pct(p)
    thamhiem_pct = _take_next_bicanh_bonus_pct(p)
    rate_pct     = _active_exp_rate_pct(p)
    total_pct    = equip_pct + thamhiem_pct + rate_pct
    bonus_qi     = int(total_qi * total_pct / 100)
    if bonus_qi > 0:
        p["qi"]       += bonus_qi
        p["qi_total"]  += bonus_qi
        total_qi       += bonus_qi
    _save_player(uid, p)
    reason = "💥 Gặp nguy hiểm, thua trận phải rút lui!" if lost else (
        "🔋 Đã hết Thể Lực." if runs >= 1 and p.get("the_luc", 0) < site["the_luc_cost"] else "🔁 Đạt giới hạn số lượt cày."
    )
    highlight = ""
    if outcome_counts.get("dai"):
        highlight = f"  🌟 Trúng Đại Cơ Duyên {outcome_counts['dai']} lần!\n"
    loot_text = ""
    if loot_totals:
        bits = []
        for lid, qty in loot_totals.items():
            it = _bicanh_loot_by_id(lid)
            if it:
                bits.append(f"{it['emoji']} {it['name']} x{qty}")
        loot_text = "  🎒 Vật phẩm: " + ", ".join(bits) + "\n"
    pill_text = ""
    if pill_totals:
        bits = []
        for pid, qty in pill_totals.items():
            it = _item_by_id(pid)
            if it:
                bits.append(f"{it['emoji']} {it['name']} x{qty}")
        pill_text = "  💊 Đan xịn: " + ", ".join(bits) + "\n"
    rare_text = ""
    if rare_totals:
        bits = []
        for rid, qty in rare_totals.items():
            it = _bicanh_rare_by_id(rid)
            if it:
                bits.append(f"{it['emoji']} {it['name']} x{qty}")
        rare_text = "  🔯 Cơ Duyên: " + ", ".join(bits) + "\n"
    parts = [
        (f"🤖 TỰ ĐỘNG CÀY BÍ CẢNH\n{DIV}\n", None),
        (f"  📍 {site['emoji']} {site['name']}\n", None),
        (f"  🔁 Số lượt: {runs} | 🔋 Thể lực còn: {p.get('the_luc',0)}/{BICANH_THELUC_MAX}\n\n", None),
        (f"  {reason}\n\n", COLOR_RED if lost else None),
        (highlight, COLOR_ORANGE),
        ("  🏆 Tổng phần thưởng:\n", None),
        (f"  💠 +{_format_vn(total_stone)} Linh thạch\n", COLOR_ORANGE),
        (f"  💧 +{_format_vn(total_qi)} Linh khí (EXP)", COLOR_GREEN),
        (f" (Đã gồm +{total_pct:.0f}% Trang bị/Đan/Thẻ)\n" if total_pct > 0 else "\n", COLOR_YELLOW),
        (loot_text, None),
        (pill_text, COLOR_YELLOW),
        (rare_text, COLOR_ORANGE),
        (f"\n{DIV}", None),
    ]
    chain_result = _auto_breakthrough_chain(p)
    _save_player(uid, p)
    if chain_result:
        sent_card = _send_chain_breakthrough_result(self, data, userId, threadId, type, p, chain_result)
        if not sent_card:
            parts.extend(_chain_breakthrough_parts(chain_result))
    _reply_colored(self, data, userId, threadId, type, parts)
def _display_the_luc(view_p):
    now = int(time.time())
    last = view_p.get("the_luc_ts", now)
    cur  = view_p.get("the_luc", BICANH_THELUC_MAX)
    if cur < BICANH_THELUC_MAX:
        gained = (now - last) // BICANH_THELUC_REGEN
        cur = min(BICANH_THELUC_MAX, cur + gained)
    return cur
BOSS_FIGHT_COST     = 20
BOSS_INJURY_CHANCE  = 0.3
BOSS_INJURY_MIN_MIN = 20
BOSS_INJURY_MAX_MIN = 100
BOSS_TEMPLATES = [
    {"name": "Hỗn Độn Ma Tổ",          "element": "water",   "location": "Cung Điện Băng Giá"},
    {"name": "Huyền Băng Long Vương",  "element": "ice",     "location": "Băng Nguyệt Cực Địa"},
    {"name": "Xích Diễm Ma Thần",      "element": "fire",    "location": "Hỏa Ngục Thâm Uyên"},
    {"name": "Thiên Lôi Bạo Quân",     "element": "thunder", "location": "Lôi Đình Cấm Địa"},
    {"name": "U Minh Quỷ Đế",         "element": "dark",    "location": "Âm Tào Địa Phủ"},
    {"name": "Cửu Vĩ Hồ Yêu",         "element": "wood",    "location": "Thượng Cổ Yêu Lâm"},
    {"name": "Bàn Cổ Tàn Hồn",        "element": "earth",   "location": "Hồng Hoang Di Tích"},
    {"name": "Thái Cổ Hắc Long",      "element": "dark",    "location": "Hắc Long Uyên"},
    {"name": "Vô Cực Ma Tôn",         "element": "chaos",   "location": "Vô Tận Hư Không"},
    {"name": "Huyết Nguyệt Tà Thần",  "element": "blood",   "location": "Huyết Nguyệt Cấm Vực"},
    {"name": "Thanh Vân Kiếm Thánh Hồn","element": "metal",  "location": "Kiếm Trủng Cổ Địa"},
    {"name": "Kim Ô Thần Điểu",       "element": "light",   "location": "Thái Dương Thánh Điện"},
]
def _random_danger_vung():
    candidates = []
    for chau_key, chau in DAI_LUC_MAP.items():
        for vid, region in chau["regions"].items():
            if not region.get("an_toan", True):
                candidates.append((vid, region["name"]))
    if not candidates:
        return DEFAULT_VUNG, "Không rõ"
    return random.choice(candidates)
def _format_sci(n):
    if n <= 0:
        return "0"
    s = f"{n:.2e}"
    mant, exp = s.split("e")
    sign    = "-" if exp.startswith("-") else ""
    exp_num = exp.lstrip("+-").lstrip("0") or "0"
    return f"{mant}e{sign}{exp_num}"
def _boss_today_str():
    return time.strftime("%d/%m/%Y")
def _path_boss():
    os.makedirs(DATA_DIR, exist_ok=True)
    return f"{DATA_DIR}/boss_the_gioi.json"
def _load_boss():
    try:
        with open(_path_boss(), "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None
def _save_boss(b):
    with open(_path_boss(), "w", encoding="utf-8") as f:
        json.dump(b, f, ensure_ascii=False, indent=2)
def _generate_boss():
    tpl     = random.choice(BOSS_TEMPLATES)
    hp_exp  = random.randint(280, 320)
    hp_max  = round(random.uniform(1.0, 9.99), 2) * (10 ** hp_exp)
    atk_exp = hp_exp - random.randint(3, 5)
    def_exp = hp_exp - random.randint(3, 6)
    atk     = round(random.uniform(1.0, 9.99), 2) * (10 ** atk_exp)
    dfn     = round(random.uniform(1.0, 9.99), 2) * (10 ** def_exp)
    loc_id, loc_name = _random_danger_vung()
    return {
        "date": _boss_today_str(), "name": tpl["name"], "element": tpl["element"],
        "location": loc_name, "location_id": loc_id, "hp_max": hp_max, "hp_cur": hp_max,
        "atk": atk, "def": dfn, "defeated": False, "contributions": {},
    }
def _get_boss():
    b = _load_boss()
    if not b or b.get("date") != _boss_today_str() or not b.get("location_id"):
        b = _generate_boss()
        _save_boss(b)
    return b
def _cmd_boss(self, data, userId, threadId, type, p, args):
    sub = args[0].lower() if args else ""
    if sub in ("fight", "danh", "tc", "khieuchien"):
        _cmd_boss_fight(self, data, userId, threadId, type, p)
        return
    if sub in ("top", "bxh", "rank"):
        _cmd_boss_top(self, data, userId, threadId, type)
        return
    b = _get_boss()
    percent = (b["hp_cur"] / b["hp_max"] * 100) if b["hp_max"] else 0
    if b["defeated"]:
        status_color, status_txt = COLOR_GREEN, "💀 Đã bị tiêu diệt"
    else:
        status_color, status_txt = COLOR_RED, "🔴 Đang tàn phá nhân gian"
    hint = "" if b["defeated"] else f"\n\n💡 Lệnh: {_cc(self)} dichuyen {b.get('location_id','?')} rồi {_cc(self)} boss fight để tham chiến!"
    parts = [
        (f"👹 BOSS THẾ GIỚI ({b['date']}) 👹\n", f"{COLOR_ORANGE}+b"),
        ("------------------------------\n", None),
        (f"🐉 {b['name']} [{b['element']}]\n", "b"),
        ("❤️ HP: ", None), (f"{_format_sci(b['hp_cur'])} / {_format_sci(b['hp_max'])}", f"{COLOR_RED}+b"),
        (f" ({percent:.2f}%)\n", None),
        ("⚔️ ATK: ", None), (f"{_format_sci(b['atk'])}", f"{COLOR_ORANGE}+b"),
        (" | 🛡️ DEF: ", None), (f"{_format_sci(b['def'])}", f"{COLOR_ORANGE}+b"),
        ("\n------------------------------\n", None),
        ("Trạng thái: ", None), (status_txt, f"{status_color}+b"),
        ("\n📍 Vị trí: ", None), (f"{b['location']}", "b"),
        (hint, None),
    ]
    _reply_rich(self, data, userId, threadId, type, parts)
def _cmd_boss_fight(self, data, userId, threadId, type, p):
    uid = str(userId)
    if _is_tu_tran(p):
        _reply_colored(self, data, userId, threadId, type, [(_tu_tran_guard_text(), COLOR_RED)])
        return
    p = _sync_the_luc(p)
    b = _get_boss()
    if b["defeated"]:
        body = "💀 Boss đã bị tiêu diệt! Hãy đợi ngày mai."
        self.replyMessageStyle(body, data, threadId, type, color="r", title="", userId=userId)
        return
    if _player_vung_id(p) != b.get("location_id"):
        parts = [
            ("⚠️ ", None), (f"Boss {b['name']} hiện không có ở đây!\n", "b"),
            ("📍 Hắn đang tàn phá tại: ", None), (f"{b['location']}", f"{COLOR_RED}+b"),
            (f".\n👉 Hãy sử dụng lệnh {_cc(self)} dichuyen {b.get('location_id','?')} để đến đó tham chiến!", None),
        ]
        _reply_rich(self, data, userId, threadId, type, parts)
        return
    if p.get("the_luc", BICANH_THELUC_MAX) < BOSS_FIGHT_COST:
        body = f"🔋 Thể lực không đủ! Cần {BOSS_FIGHT_COST} TL, ngươi còn {p.get('the_luc',0)} TL."
        self.replyMessageStyle(body, data, threadId, type, color="yl", title="", userId=userId)
        return
    p["the_luc"] = p.get("the_luc", BICANH_THELUC_MAX) - BOSS_FIGHT_COST
    realm_id    = p.get("realm", 0)
    percent_dmg = random.uniform(0.4, 1.8) * (1 + realm_id * 0.04)
    dmg         = min(b["hp_max"] * percent_dmg / 100.0, b["hp_cur"])
    b["hp_cur"] = max(0.0, b["hp_cur"] - dmg)
    contrib = b["contributions"].setdefault(uid, {"name": p["name"], "percent": 0.0})
    contrib["percent"] += percent_dmg
    contrib["name"] = p["name"]
    killed_now = False
    if b["hp_cur"] <= 0 and not b["defeated"]:
        b["defeated"] = True
        killed_now = True
    _save_boss(b)
    realm       = _get_realm(realm_id)
    stone_gain  = int((20 + 30 * realm["multiplier"]) * LT_EARN_MULT)
    qi_gain     = int((100 + 200 * realm["multiplier"]) * QI_EARN_MULT)
    p["stones"] = p.get("stones", 0) + stone_gain
    p["qi"]      = p.get("qi", 0) + qi_gain
    p["qi_total"] = p.get("qi_total", 0) + qi_gain
    injury_txt = ""
    moi_tu_tran = False
    if random.random() < BOSS_INJURY_CHANCE:
        minutes = random.randint(BOSS_INJURY_MIN_MIN, BOSS_INJURY_MAX_MIN)
        p["injury_until"] = int(time.time()) + minutes * 60
        hp_dmg, hp_after, moi_tu_tran = _apply_hp_damage(p, BOSS_HP_LOSS_PCT)
        hp_max_p = _hp_max(p)
        injury_txt = (
            f"\n\n⚠️ Ngươi bị Boss đánh trọng thương! (Còn {minutes}p)"
            f"\n💔 Mất {_format_num(hp_dmg)} Sinh Lực ({_format_num(hp_after)}/{_format_num(hp_max_p)} HP)"
        )
    gem_txt = ""
    if random.random() < (0.15 if killed_now else 0.05):
        gem_qty = _random_ngoc_tran_co_qty(max_tier=3 if killed_now else 2)
        p.setdefault("inventory", {})["ngoc_tran_co"] = p["inventory"].get("ngoc_tran_co", 0) + gem_qty
        gem_txt = f"\n\n🔷 Rơi ra: Ngọc Trận Cơ x{gem_qty} → vào kho!"
    _save_player(uid, p)
    percent_remain = (b["hp_cur"] / b["hp_max"] * 100) if b["hp_max"] else 0
    parts = [
        (f"⚔️ Ngươi tấn công {b['name']}!\n", "b"),
        ("💥 Sát thương: ", None), (f"{percent_dmg:.2f}% HP Boss", f"{COLOR_ORANGE}+b"),
        ("\n❤️ HP Boss còn lại: ", None), (f"{percent_remain:.2f}%", f"{COLOR_RED}+b"),
        ("\n\n🎁 Phần thưởng: 💠 +", None), (f"{stone_gain}", COLOR_ORANGE),
        (" · 💧 +", None), (f"{_format_num(qi_gain)}", COLOR_ORANGE),
        (f"\n🔋 Thể lực còn lại: {p['the_luc']}/{BICANH_THELUC_MAX}", None),
    ]
    if gem_txt:
        parts.append((gem_txt, COLOR_ORANGE))
    if injury_txt:
        parts.append((injury_txt, COLOR_RED))
    if killed_now:
        parts.append(("\n\n💀💀💀 NGƯƠI ĐÃ ĐÁNH GỤC BOSS THẾ GIỚI! 💀💀💀", f"{COLOR_RED}+b"))
    if moi_tu_tran:
        parts.append(("\n\n☠️ Ngươi đã TỬ TRẬN! Phải dùng Đan Dược hồi Sinh Lực (VD: Hồi Sinh Đan) trước khi PK/đánh Boss tiếp.", f"{COLOR_RED}+b"))
    _reply_rich(self, data, userId, threadId, type, parts)
def _cmd_boss_top(self, data, userId, threadId, type):
    b = _get_boss()
    contribs = sorted(b["contributions"].items(), key=lambda x: x[1]["percent"], reverse=True)[:10]
    if not contribs:
        body = "Chưa ai tham chiến Boss hôm nay!"
        self.replyMessageStyle(body, data, threadId, type, color="yl", title="", userId=userId)
        return
    medals = ["🥇", "🥈", "🥉"]
    lines  = []
    for i, (cuid, c) in enumerate(contribs):
        medal = medals[i] if i < 3 else f"{i+1}."
        lines.append(f"  {medal} {c['name']} — {c['percent']:.2f}% sát thương")
    body = f"🏆 BXH SÁT THƯƠNG BOSS ({b['date']}) 🏆\n\n" + "\n".join(lines)
    self.replyMessageStyle(body, data, threadId, type, color="gr", title="", userId=userId)
def _path_player(uid):
    os.makedirs(DATA_DIR, exist_ok=True)
    return f"{DATA_DIR}/player_{uid}.json"
def _safe_bang_key(bang_id):
    normalized = (bang_id or "").strip().lower()
    return hashlib.md5(normalized.encode("utf-8")).hexdigest()
def _path_bang(bang_id):
    os.makedirs(DATA_DIR, exist_ok=True)
    return f"{DATA_DIR}/bang_{_safe_bang_key(bang_id)}.json"
_PLAYER_LOCKS = {}
_PLAYER_LOCKS_GUARD = threading.Lock()
def _player_lock(uid):
    uid = str(uid)
    with _PLAYER_LOCKS_GUARD:
        lock = _PLAYER_LOCKS.get(uid)
        if lock is None:
            lock = threading.Lock()
            _PLAYER_LOCKS[uid] = lock
        return lock
def _load_player(uid):
    lock = _player_lock(uid)
    with lock:
        path = _path_player(uid)
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            return None
        except Exception:
            bak_path = path + ".bak"
            try:
                with open(bak_path, "r", encoding="utf-8") as f:
                    recovered = json.load(f)
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(recovered, f, ensure_ascii=False, indent=2)
                return recovered
            except Exception:
                return None
def _save_player(uid, data):
    lock = _player_lock(uid)
    with lock:
        path = _path_player(uid)
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        if os.path.exists(path):
            try:
                bak_path = path + ".bak"
                with open(path, "r", encoding="utf-8") as f_old:
                    old_raw = f_old.read()
                with open(bak_path, "w", encoding="utf-8") as f_bak:
                    f_bak.write(old_raw)
            except Exception:
                pass
        dir_name = os.path.dirname(path) or "."
        fd, tmp_path = tempfile.mkstemp(prefix=".player_", suffix=".tmp", dir=dir_name)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_path, path)
        except Exception:
            try:
                os.remove(tmp_path)
            except Exception:
                pass
            raise
def _add_item_to_kho(p, item_id, qty):
    inv = p.setdefault("inventory", {})
    inv[item_id] = inv.get(item_id, 0) + qty
def _new_player(name):
    return {
        "name":        name,
        "realm":       0,
        "tang":        1,
        "qi":          0,
        "qi_total":    0,
        "stones":      0,
        "stones_mid":  0,
        "stones_high": 0,
        "dihoa":          {},
        "dihoa_equipped": None,
        "ma_ton_lenh":    0,
        "tower_stats":    {"attempts": 0, "wins": 0},
        "atk":         10,
        "def":         10,
        "the_luc":     100,
        "the_luc_ts":  int(time.time()),
        "vung":        DEFAULT_VUNG,
        "injury_until": 0,
        "bicanh_current": None,
        "bq_session":     None,
        "bq_insight":     0,
        "dp_auto":        False,
        "tp_active":   {},
        "equipment":   [],
        "pet":         None,
        "inventory":   {},
        "cong_phap_hoc": [],
        "huyet_mach":  {},
        "active_buff": None,
        "buff_uses":   0,
        "bang":        None,
        "dao":         None,
        "linh_can_id": _roll_linh_can(),
        "the_chat_id": _roll_the_chat(),
        "active_title": None,
        "last_diemdanh": 0,
        "last_tuluy":  0,
        "last_mine":   0,
        "pk_wins":     0,
        "pk_losses":   0,
        "phithang":    0,
        "loidai_elo":         1000,
        "loidai_wins":        0,
        "loidai_losses":      0,
        "loidai_tickets":     20,
        "loidai_tickets_date": time.strftime("%Y-%m-%d", time.localtime()),
        "loidai_targets":     None,
        "thuluc_best":        0,
        "thuluc_daily_count": 0,
        "thuluc_daily_date":  time.strftime("%Y-%m-%d", time.localtime()),
        "vieng_buff":         None,
        "created_at":  int(time.time()),
    }
def _bang_repair_id(bang):
    if bang.get("id") and bang["id"] != "?":
        return False
    bang["id"] = _next_bang_id()
    stale_vungs = list(dict.fromkeys(bang.get("territory") or []))
    if stale_vungs:
        territory = _load_territory()
        touched = False
        for vid in stale_vungs:
            key = str(vid).lower()
            rec = territory.get(key)
            if rec is not None and not rec.get("owner"):
                rec["owner"] = bang["id"]
                touched = True
        if touched:
            _save_territory(territory)
    try:
        _save_bang(bang.get("name") or bang["id"], bang)
    except Exception:
        pass
    return True
def _bang_repair_color(bang):
    if bang.get("color"):
        return False
    key = bang.get("id") or bang.get("name") or ""
    color = SECT_COLOR_PALETTE[int(hashlib.md5(str(key).encode()).hexdigest(), 16) % len(SECT_COLOR_PALETTE)]
    bang["color"] = list(color)
    try:
        _save_bang(bang.get("name") or bang.get("id"), bang)
    except Exception:
        pass
    return True
def _load_bang(bang_id):
    data = None
    try:
        with open(_path_bang(bang_id), "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        data = None
    if data is None:
        legacy_path = f"{DATA_DIR}/bang_{bang_id}.json"
        try:
            with open(legacy_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            return None
        try:
            _save_bang(bang_id, data)
            if os.path.abspath(legacy_path) != os.path.abspath(_path_bang(bang_id)):
                os.remove(legacy_path)
        except Exception:
            pass
    try:
        _bang_repair_id(data)
    except Exception:
        pass
    try:
        _bang_repair_color(data)
    except Exception:
        pass
    return data
def _save_bang(bang_id, data):
    path = _path_bang(bang_id)
    dir_name = os.path.dirname(path) or "."
    os.makedirs(dir_name, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix=".bang_", suffix=".tmp", dir=dir_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, path)
    except Exception:
        try:
            os.remove(tmp_path)
        except Exception:
            pass
        raise
def _get_realm(realm_id, dao_key=None):
    base = REALMS[min(realm_id, len(REALMS)-1)]
    return _theme_realm_name(base, dao_key) if dao_key else base
def _get_next_realm(realm_id, dao_key=None):
    nxt = realm_id + 1
    if nxt >= len(REALMS):
        return None
    return _theme_realm_name(REALMS[nxt], dao_key) if dao_key else REALMS[nxt]
TANG_MAX = 10
_TANG_WEIGHTS = [0.04, 0.05, 0.07, 0.08, 0.09, 0.10, 0.11, 0.13, 0.15, 0.18]
def _tang_cost(next_required_qi, tang):
    idx = max(0, min(TANG_MAX - 1, tang - 1))
    return max(1, int(next_required_qi * _TANG_WEIGHTS[idx]))
def _tang_cost_for(p, next_required_qi, tang):
    return _tang_cost(next_required_qi, tang)
BQ_INSIGHT_NATURAL_CAP = 3
BQ_INSIGHT_CAP = 10
DOTPHA_DAN_IDS_BY_TIER = ["phagioi_pham", "phagioi_linh", "phagioi_dia", "phagioi_thien"]
DOTPHA_RATE_DAN_IDS_BY_TIER = ["dotphadan_pham", "dotphadan_linh", "dotphadan_dia", "dotphadan_thien"]
def _dp_rate_pct(p):
    return min(BONUS_PCT_CAP, p.get("dp_rate_pct", 0))
def _tang_stat_weight(tang):
    idx = max(0, min(TANG_MAX - 1, tang - 1))
    return _TANG_WEIGHTS[idx]
def _realm_name_with_tang(realm, tang):
    return f"{realm['name']} Tầng {tang}"
def _calc_combat_power(p):
    realm    = _get_realm(p.get("realm", 0))
    base_cp  = p.get("qi_total", 0) * 0.1
    eq_cp    = p.get("atk", 10) * 2 + p.get("def", 10)
    realm_cp = realm["multiplier"] * 100
    cp = base_cp + eq_cp + realm_cp
    dihoa_bonus, _, _ = _dihoa_power_bonus(p)
    cp *= (1 + dihoa_bonus)
    return int(cp)
def _dodge_chance(p):
    chance = 0.12
    pet_id = p.get("pet")
    if pet_id:
        pet = _item_by_id(pet_id)
        if pet and pet.get("name") == "Linh Miêu":
            chance += 0.12
    chance += p.get("dodge_pct_equip", 0) / 100
    return min(chance, 0.65)
def _equipped_phapbao_skill(p):
    best = None
    for eq_id in p.get("equipment", []):
        item = _item_by_id(eq_id)
        if item and item.get("active_skill"):
            skill = item["active_skill"]
            if best is None or skill["counter_chance"] > best["counter_chance"]:
                best = skill
    return best
def _realm_tier_gap(a, b):
    return abs(a.get("realm", 0) - b.get("realm", 0))
def _fmt_short(x):
    s = f"{x:.2f}"
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s
def _format_num(n):
    neg = n < 0
    n = abs(n)
    if n >= 1_000_000_000_000_000:
        mantissa = f"{n:.2e}"
        mant, exp = mantissa.split("e")
        mant = mant.rstrip("0").rstrip(".") if "." in mant else mant
        exp = str(int(exp))
        out = f"{mant}e{exp}"
    elif n >= 1_000_000_000_000:
        out = f"{_fmt_short(n/1_000_000_000_000)}t"
    elif n >= 1_000_000_000:
        out = f"{_fmt_short(n/1_000_000_000)}b"
    elif n >= 1_000_000:
        out = f"{_fmt_short(n/1_000_000)}m"
    elif n >= 1_000:
        out = f"{_fmt_short(n/1_000)}k"
    else:
        out = str(int(n)) if float(n).is_integer() else str(n)
    return ("-" + out) if neg else out
def _format_vn(n):
    n = int(n)
    sign = "-" if n < 0 else ""
    s = str(abs(n))
    groups = []
    while len(s) > 3:
        groups.insert(0, s[-3:])
        s = s[:-3]
    groups.insert(0, s)
    return sign + ".".join(groups)
CURRENCY_FIELDS = {
    "stones":      "💰 Hạ Phẩm LT",
    "stones_mid":  "💎 Trung Phẩm LT",
    "stones_high": "👑 Cực Phẩm LT",
}
def _item_currency(item):
    return item.get("currency", "stones")
def _currency_label(field):
    return CURRENCY_FIELDS.get(field, "💰 Hạ Phẩm LT")
def _player_currency(p, field):
    return p.get(field, 0)
def _item_by_id(item_id):
    for item in LINH_BAO_SHOP + DAN_DUOC_SHOP + PHAO_BAO_SHOP + VIP_SHOP + THU_CUNG_SHOP + CONG_PHAP_SHOP + BICANH_LOOT_TABLE + BICANH_RARE_LOOT + TOWER_SHOP + BMPB_FEED_SHOP + NGUYEN_LIEU_ITEMS + CHODEN_SHOP_ITEMS + LUYENKHI_RECIPES + LUYENDAN_RECIPES:
        if item["id"] == item_id:
            return item
    return None
def _item_category(item_id):
    if any(i["id"] == item_id for i in LINH_BAO_SHOP) or any(i["id"] == item_id for i in DAN_DUOC_SHOP):
        return "linhbao"
    if any(i["id"] == item_id for i in PHAO_BAO_SHOP) or any(i["id"] == item_id for i in VIP_SHOP):
        return "phapbao"
    if any(i["id"] == item_id for i in THU_CUNG_SHOP):
        return "thucung"
    if any(i["id"] == item_id for i in CONG_PHAP_SHOP):
        return "congphap"
    if any(i["id"] == item_id for i in BMPB_FEED_SHOP):
        return "bmpbfeed"
    if any(i["id"] == item_id for i in NGUYEN_LIEU_ITEMS):
        return "nguyenlieu"
    if any(i["id"] == item_id for i in CHODEN_SHOP_ITEMS):
        return "linhbao"
    return None
def _tracuu_pools():
    return [
        (LINH_BAO_SHOP,       "🌿 Linh Bảo"),
        (DAN_DUOC_SHOP,       "💊 Đan Dược"),
        (PHAO_BAO_SHOP,       "⚔️ Pháp Bảo"),
        (THU_CUNG_SHOP,       "🐾 Thú Cưng"),
        (CONG_PHAP_SHOP,      "📖 Công Pháp"),
        (DIHOA_SHOP,          "🔥 Dị Hỏa"),
        (PET_SHOP_ITEMS,      "🔮 Vật Phẩm Pet"),
        (TRAN_PHAP_LIST,      "🌀 Trận Pháp"),
        (TOWER_SHOP,          "🏯 Cửa Hàng Ma Tôn (Tháp)"),
        (BICANH_LOOT_TABLE,   "🎁 Chiến Lợi Phẩm Bí Cảnh"),
        (BICANH_RARE_LOOT,    "🔯 Cơ Duyên Hiếm"),
        (BMPB_FEED_SHOP,      "🔮 Bồi Dưỡng Bản Mệnh Pháp Bảo"),
        (NGUYEN_LIEU_ITEMS,   "🎒 Nguyên Liệu Thô (Thu Thập)"),
    ]
def _tracuu_search(keyword):
    keyword = keyword.strip().lower()
    exact, partial = [], []
    for pool, label in _tracuu_pools():
        for item in pool:
            if item["id"].lower() == keyword:
                exact.append((item, label))
            elif keyword in item["name"].lower():
                partial.append((item, label))
    return exact, partial
def _tracuu_item_line(item, label):
    price = item.get("price") or item.get("price_mtl") or item.get("price_lt")
    price_txt = f" · {_format_num(price)} 💰" if price else ""
    desc = item.get("desc", "")
    return f"  {item.get('emoji','•')} [{label}] {item['name']} (ID: {item['id']}){price_txt}\n     {desc}"
def _cmd_tracuu(self, data, userId, threadId, type, p, args):
    if not args:
        body = (
            f"  Cú pháp: {_cc(self)} tracuu [ID hoặc tên vật phẩm]\n"
            f"  VD: {_cc(self)} tracuu lingcao_1\n"
            f"  VD: {_cc(self)} tracuu linh thảo\n\n"
            f"  Tìm kiếm trên toàn bộ: Linh Bảo, Pháp Bảo, Thú Cưng, Công Pháp,\n"
            f"  Dị Hỏa, Vật Phẩm Pet, Trận Pháp, Cửa Hàng Ma Tôn, Chiến Lợi Phẩm."
        )
        self.replyMessageStyle(
            _msg_box("🔍", "TRA CỨU VẬT PHẨM", body),
            data, threadId, type, color="yl", title="", userId=userId
        )
        return
    keyword = " ".join(args)
    exact, partial = _tracuu_search(keyword)
    if not exact and not partial:
        body = f"  Không tìm thấy vật phẩm nào khớp với '{keyword}'!\n  Thử gõ ngắn gọn hơn, VD: {_cc(self)} tracuu linh"
        self.replyMessageStyle(
            _msg_box("❌", "TRA CỨU VẬT PHẨM", body),
            data, threadId, type, color="r", title="", userId=userId
        )
        return
    results = exact + [x for x in partial if x not in exact]
    shown = results[:8]
    lines = [_tracuu_item_line(item, label) for item, label in shown]
    body = "\n\n".join(lines)
    if len(results) > len(shown):
        body += f"\n\n  ... còn {len(results) - len(shown)} kết quả khác, gõ từ khóa cụ thể hơn."
    self.replyMessageStyle(
        _msg_box("🔍", f"TRA CỨU: {keyword}", body),
        data, threadId, type, color="gr", title="", userId=userId
    )
def _dihoa_by_id(fire_id):
    for item in DIHOA_SHOP:
        if item["id"] == fire_id:
            return item
    return None
def _dihoa_currency_label(tier_key):
    tier = DIHOA_TIERS.get(tier_key, {})
    return tier.get("label", "LT")
def _dihoa_currency_field(tier_key):
    tier = DIHOA_TIERS.get(tier_key, {})
    return tier.get("currency", "stones")
def _dihoa_upgrade_cost(item, level):
    base = item.get("upgrade_base", 100000)
    return int(base * (1 + level * 0.35))
def _dihoa_power_bonus(p):
    eq_id = p.get("dihoa_equipped")
    if not eq_id:
        return 0.0, None, None
    item = _dihoa_by_id(eq_id)
    if not item:
        return 0.0, None, None
    owned = p.get("dihoa", {}).get(eq_id)
    level = owned.get("level", 1) if owned else 1
    tier  = DIHOA_TIERS.get(item["tier"], {})
    base_bonus = tier.get("dmg_bonus", 0)
    lvl_bonus = tier.get("lvl_bonus", 0.01)
    return base_bonus + (level - 1) * lvl_bonus, item["tier"], item
def _all_players_sorted():
    players = []
    for fname in os.listdir(DATA_DIR):
        if fname.startswith("player_") and fname.endswith(".json"):
            uid = fname[7:-5]
            p = _load_player(uid)
            if p:
                players.append((uid, p))
    players.sort(key=lambda x: (x[1]["realm"], x[1]["qi"]), reverse=True)
    return players
DIV = "· · ·"
def _dem_utf16(s):
    return len(s.encode("utf-16-le")) // 2
def _build_colored(parts):
    cursor = 0
    styles = []
    out = []
    for text, color in parts:
        if color:
            styles.append({"start": cursor, "len": _dem_utf16(text), "st": f"{color},f_12"})
        out.append(text)
        cursor += _dem_utf16(text)
    full_text = "".join(out)
    style_json = json.dumps({"styles": styles, "ver": 0}) if styles else None
    return full_text, style_json
def _safe_reply_message(self, data, threadId, type, full_text, style_json):
    try:
        if not isinstance(getattr(data, "content", None), str):
            try:
                data.content = getattr(data, "text", "") or ""
            except Exception:
                pass
        msg = Message(text=full_text)
        if style_json:
            msg.style = style_json
        self.replyMessage(msg, data, threadId, type)
    except Exception as e:
        print(f"[TuTien] _safe_reply_message lỗi khi gửi kèm style: {e}")
        try:
            self.replyMessage(Message(text=full_text), data, threadId, type)
        except Exception as e2:
            print(f"[TuTien] _safe_reply_message lỗi cả khi gửi text thường: {e2}")
            try:
                self.sendMessage(Message(text=full_text), threadId, type)
            except Exception as e3:
                print(f"[TuTien] _safe_reply_message lỗi cả khi gửi thường (không reply): {e3}")
def _reply_colored(self, data, userId, threadId, type, parts):
    text, style_json = _build_colored(parts)
    _safe_reply_message(self, data, threadId, type, text, style_json)
def _reply_colored_compact(self, data, userId, threadId, type, parts):
    cursor = 0
    styles = []
    out = []
    for text, color in parts:
        st = f"{color},f_10" if color else "f_10"
        styles.append({"start": cursor, "len": _dem_utf16(text), "st": st})
        out.append(text)
        cursor += _dem_utf16(text)
    full_text = "".join(out)
    style_json = json.dumps({"styles": styles, "ver": 0}) if styles else None
    _safe_reply_message(self, data, threadId, type, full_text, style_json)
def _reply_colored_big(self, data, userId, threadId, type, parts):
    cursor = 0
    styles = []
    out = []
    for text, color in parts:
        st = f"{color},f_16" if color else "f_16"
        styles.append({"start": cursor, "len": _dem_utf16(text), "st": st})
        out.append(text)
        cursor += _dem_utf16(text)
    full_text = "".join(out)
    style_json = json.dumps({"styles": styles, "ver": 0}) if styles else None
    _safe_reply_message(self, data, threadId, type, full_text, style_json)
def _rich_style_tag(style, size="f_12"):
    if not style:
        return None
    if style == "b":
        return f"b,{size}"
    if style.endswith("+b"):
        return f"{style[:-2]},b,{size}"
    return f"{style},{size}"
def _reply_rich(self, data, userId, threadId, type, parts, big=False):
    size = "f_16" if big else "f_12"
    cursor = 0
    styles = []
    out = []
    for text, style in parts:
        tag = _rich_style_tag(style, size)
        if tag:
            styles.append({"start": cursor, "len": _dem_utf16(text), "st": tag})
        out.append(text)
        cursor += _dem_utf16(text)
    full_text = "".join(out)
    style_json = json.dumps({"styles": styles, "ver": 0}) if styles else None
    _safe_reply_message(self, data, threadId, type, full_text, style_json)
def _msg_box(title_emoji, title, body):
    return body
def _reply_success_gon(self, data, userId, threadId, type, header, body_parts, color="or", show_tutien_header=False):
    color_map = {"gr": "c_15a85f", "r": "c_db342e", "yl": "c_f7b503", "or": "c_f27806"}
    hex_c = color_map.get(color, color_map["or"])
    parts = []
    if userId is not None and type == ThreadType.GROUP:
        uname = self.userName(str(userId)) or str(userId)
        parts.append((uname + "\n", None))
    if show_tutien_header:
        parts.append((f"TU TIÊN\n", f"{hex_c},b,f_12"))
    parts.append((f"{header}\n", f"{hex_c},b,f_12"))
    parts.extend(body_parts)
    cursor = 0
    styles = []
    out = []
    for t, c in parts:
        if c == "b":
            styles.append({"start": cursor, "len": _dem_utf16(t), "st": "b,f_12"})
        elif c:
            styles.append({"start": cursor, "len": _dem_utf16(t), "st": c})
        out.append(t)
        cursor += _dem_utf16(t)
    full_text = "".join(out)
    style_json = json.dumps({"styles": styles, "ver": 0}) if styles else None
    msg = Message(text=full_text)
    if style_json:
        msg.style = style_json
    self.replyMessage(msg, data, threadId, type)
IMAGE_DIR = "data/imagetutien"
_FONT_PATH = "assets/font/Goldman/Goldman-Bold.ttf"
def _get_realm_image_path(realm_id):
    img_id = max(1, min(realm_id + 1, 20))
    for ext in ("webp", "png", "jpg", "jpeg"):
        path = f"{IMAGE_DIR}/{img_id}.{ext}"
        if os.path.exists(path):
            return path
    return f"{IMAGE_DIR}/{img_id}.webp"
def _draw_realm_label_on_image(img_path, realm_name, out_path):
    try:
        from PIL import Image as _Img, ImageDraw, ImageFont
        img = _Img.open(img_path).convert("RGBA")
        w, h = img.size
        font_size = max(36, w // 15)
        font = None
        if os.path.exists(_FONT_PATH):
            try:
                font = ImageFont.truetype(_FONT_PATH, font_size)
            except Exception:
                pass
        if font is None:
            font = ImageFont.load_default()
        _tmp = ImageDraw.Draw(_Img.new("RGBA", (1, 1)))
        bbox = _tmp.textbbox((0, 0), realm_name, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        pad_v = int(th * 0.45)
        banner_h = th + pad_v * 2
        overlay = _Img.new("RGBA", (w, banner_h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        fade_px = min(80, w // 6)
        for x in range(w):
            edge = min(x, w - x)
            alpha = min(195, int(195 * edge / fade_px)) if edge < fade_px else 195
            draw.line([(x, 0), (x, banner_h)], fill=(15, 8, 4, alpha))
        draw.line([(0, banner_h - 2), (w, banner_h - 2)], fill=(255, 200, 30, 200), width=2)
        tx = (w - tw) // 2 - bbox[0]
        ty = pad_v - bbox[1]
        stroke_w = max(2, font_size // 18)
        for dx in range(-stroke_w, stroke_w + 1):
            for dy in range(-stroke_w, stroke_w + 1):
                if dx or dy:
                    draw.text((tx + dx, ty + dy), realm_name, font=font, fill=(0, 0, 0, 255))
        draw.text((tx, ty), realm_name, font=font, fill=(255, 232, 90, 255))
        result = img.copy()
        result.paste(overlay, (0, 0), overlay)
        result.convert("RGB").save(out_path, "JPEG", quality=94)
        return True
    except Exception as e:
        print(f"[TuTien] draw_realm_label error: {e}")
        return False
def _send_with_realm_image(self, caption_text, realm_id, thread_id, thread_type, userId=None, dao_key=None):
    img_path = _get_realm_image_path(realm_id)
    if not os.path.exists(img_path):
        return False
    realm = _get_realm(realm_id, dao_key)
    label = f"{realm['name']}"
    import tempfile
    tmp_fd, tmp_path = tempfile.mkstemp(suffix=".jpg")
    os.close(tmp_fd)
    img_w = img_h = 0
    try:
        ok = _draw_realm_label_on_image(img_path, label, tmp_path)
        send_path = tmp_path if ok else img_path
        from PIL import Image as _Img
        with _Img.open(send_path) as im:
            img_w, img_h = im.size
        try:
            self.sendLocalImage(send_path, thread_id, thread_type, width=img_w or 800, height=img_h or 800, message=Message(text=caption_text))
        except TypeError:
            self.sendLocalImage(send_path, thread_id, thread_type)
        return True
    except Exception as e:
        print(f"[TuTien] sendLocalImage error: {e}")
    finally:
        try:
            os.remove(tmp_path)
        except Exception:
            pass
    return False
def _send_dotpha_card(self, userId, threadId, type, p, caption_text, old_realm_name, new_realm_name, streak=None):
    if _draw_dotpha_card_pillow is None:
        return False
    uid = str(userId)
    tmp_fd, tmp_path = tempfile.mkstemp(suffix=".png")
    os.close(tmp_fd)
    avatar_path = None
    try:
        avatar_path = _fetch_avatar_local(self, uid)
        name = None
        try:
            name = self.userName(uid)
        except Exception:
            name = None
        card_data = {
            "name": name or "Đạo hữu",
            "dao": p.get("dao") or "chinh",
            "old_realm": old_realm_name,
            "new_realm": new_realm_name,
        }
        if streak:
            card_data["streak"] = streak
        _draw_dotpha_card_pillow(card_data, tmp_path, avatar_path=avatar_path)
        from PIL import Image as _Img
        with _Img.open(tmp_path) as im:
            img_w, img_h = im.size
        try:
            self.sendLocalImage(tmp_path, threadId, type, width=img_w or 800, height=img_h or 1050, message=Message(text=caption_text))
        except TypeError:
            self.sendLocalImage(tmp_path, threadId, type)
        return True
    except Exception as e:
        print(f"[TuTien] _send_dotpha_card error: {e}")
        return False
    finally:
        for pth in (tmp_path, avatar_path):
            if pth:
                try:
                    os.remove(pth)
                except Exception:
                    pass
def _chain_breakthrough_caption(chain_result):
    return "".join(txt for txt, _color in _chain_breakthrough_parts(chain_result)).lstrip("\n")
def _send_chain_breakthrough_result(self, data, userId, threadId, type, p, chain_result):
    if not chain_result:
        return False
    old_name = _realm_name_with_tang(chain_result["start_realm"], chain_result["start_tang"])
    new_name = _realm_name_with_tang(chain_result["end_realm"], chain_result["end_tang"])
    caption = _chain_breakthrough_caption(chain_result)
    return _send_dotpha_card(
        self, userId, threadId, type, p, caption, old_name, new_name,
        streak=chain_result.get("chain"),
    )
def _cc(self):
    pfx = getattr(self, "prefix", "/") or "/"
    cmd = getattr(self, "rawCommand", None) or getattr(self, "commandName", None) or "tutien"
    return f"{pfx}{cmd}"
def _cmd_nhapdao(self, data, userId, threadId, type, p, path_cmd):
    uid  = str(userId)
    path = DAO_PATHS[path_cmd]
    if p.get("dao"):
        cur = next((v for v in DAO_PATHS.values() if v["key"] == p["dao"]), None)
        cur_name = cur["name"] if cur else p["dao"]
        body = f"  Ngươi đã nhập {cur_name} rồi, không thể đổi Đạo!"
        self.replyMessageStyle(_msg_box("❌", "CHỌN ĐẠO", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if p.get("realm", 0) != 0:
        body = "  Chỉ có thể chọn Đạo khi còn ở cảnh giới Phàm Nhân!"
        self.replyMessageStyle(_msg_box("❌", "CHỌN ĐẠO", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p["dao"]  = path["key"]
    p["atk"]  = p.get("atk", 10) + path["atk"]
    p["def"]  = p.get("def", 10) + path["def"]
    p["hp_bonus"]   = p.get("hp_bonus", 0) + path["hp"]
    p["dao_qi_multi"] = path["qi_multi"]
    _ensure_huyet_mach(p)
    _save_player(uid, p)
    hp_txt = f" · ❤️ +{path['hp']} HP" if path['hp'] else ""
    hm_item = _huyet_mach_by_id(next(iter(p.get("huyet_mach", {})), None))
    hm_txt = f"\n  🩸 Thiên phú Huyết Mạch: {hm_item['emoji']} {hm_item['name']}" if hm_item else ""
    body = (
        f"  {path['emoji']} BẠN ĐÃ NHẬP {path['name'].upper()}! {path['emoji']}\n\n"
        f"  Đặc tính: {path['desc']}\n"
        f"  ⚔️ +{path['atk']} công · 🛡️ +{path['def']} thủ{hp_txt}\n"
        f"  💧 +{int((path['qi_multi']-1)*100)}% linh khí tu luyện vĩnh viễn"
        f"{hm_txt}\n\n"
        f"  Từ nay con đường tu tiên đã định, hãy nỗ lực tiến bước!"
    )
    self.replyMessageStyle(_msg_box(path["emoji"], "NHẬP ĐẠO THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
def _cmd_diemdanh(self, data, userId, threadId, type, p):
    uid = str(userId)
    today = int(time.time()) // 86400
    if p.get("last_diemdanh", 0) == today:
        body = "  Ngươi đã điểm danh hôm nay rồi, hãy quay lại vào ngày mai!"
        self.replyMessageStyle(_msg_box("⏳", "ĐIỂM DANH", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    streak = p.get("diemdanh_streak", 0)
    streak = streak + 1 if p.get("last_diemdanh", 0) == today - 1 else 1
    reward_stone = 10 + min(streak, 30) * 2
    reward_qi    = int((50 + min(streak, 30) * 10) * QI_EARN_MULT)
    p["last_diemdanh"]    = today
    p["diemdanh_streak"]  = streak
    p["stones"]           = p.get("stones", 0) + reward_stone
    p["qi"]                = p.get("qi", 0) + reward_qi
    p["qi_total"]           = p.get("qi_total", 0) + reward_qi
    _save_player(uid, p)
    body = (
        f"  Điểm danh thành công! (Chuỗi ngày: {streak})\n\n"
        f"  💠 +{reward_stone} Linh thạch\n"
        f"  💧 +{reward_qi} Linh khí\n\n"
        f"  Hãy quay lại vào ngày mai để tiếp tục chuỗi điểm danh!"
    )
    self.replyMessageStyle(_msg_box("📅", "ĐIỂM DANH HÀNG NGÀY", body), data, threadId, type, color="gr", title="", userId=userId)
def _cmd_titles(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    sub = args[0].lower() if args else ""
    unlocked = [t for t in TITLES if t["req"](p)]
    unlocked_ids = {t["id"] for t in unlocked}
    if sub in ("use", "dung", "chon") and len(args) >= 2:
        title_id = args[1].lower()
        if title_id not in unlocked_ids:
            body = "  Ngươi chưa mở khóa danh hiệu này!"
            self.replyMessageStyle(_msg_box("❌", "DANH HIỆU", body), data, threadId, type, color="r", title="", userId=userId)
            return
        p["active_title"] = title_id
        _save_player(uid, p)
        t = next(t for t in TITLES if t["id"] == title_id)
        body = f"  Đã đổi danh hiệu thành: 「{t['name']}」"
        self.replyMessageStyle(_msg_box("🏷️", "ĐỔI DANH HIỆU", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    lines = []
    for t in TITLES:
        mark = "✅" if t["id"] in unlocked_ids else "🔒"
        active = " ⭐(đang dùng)" if p.get("active_title") == t["id"] else ""
        lines.append(f"  {mark} [{t['id']}] {t['name']}{active}")
    body = (
        "\n".join(lines)
        + f"\n\n  💡 Dùng: {_cc(self)} titles use [id] để đổi danh hiệu"
    )
    self.replyMessageStyle(_msg_box("🏷️", "DANH HIỆU CÁ NHÂN", body), data, threadId, type, color="gr", title="", userId=userId)
def _cmd_start(self, data, userId, threadId, type, player_data):
    uid = str(userId)
    if player_data:
        r = _get_realm(player_data["realm"])
        body = (
            f"  Ngươi đã là tu sĩ rồi!\n"
            f"  {r['name']}\n\n"
            f"  Dùng {_cc(self)} tt để xem thông tin."
        )
        self.replyMessageStyle(
            _msg_box("🌸", "THIÊN ĐẠO CHI LỘ", body),
            data, threadId, type, color="gr", title="", userId=userId
        )
        return
    name = self.userName(uid) or f"Đạo Hữu_{uid[-4:]}"
    p = _new_player(name)
    _save_player(uid, p)
    body = (
        f"  Chào {name} bước vào con đường tu tiên!\n\n"
        f"  👤 Phàm Nhân · 0 Linh Khí · 0 Linh Thạch\n\n"
        f"  ✦ Lệnh cơ bản:\n"
        f"  {_cc(self)} tl   — Tu luyện (10s hồi)\n"
        f"  {_cc(self)} db   — Đột phá cảnh giới\n"
        f"  {_cc(self)} tt   — Xem thông tin\n"
        f"  {_cc(self)} shop — Cửa hàng\n"
        f"  {_cc(self)} mine — Khai thác linh thạch (30s hồi)\n\n"
        f"  ⚡ Hành trình vạn dặm bắt đầu từ một bước nhỏ..."
    )
    caption = _msg_box("🌸", "CHÀO MỪNG TU SĨ MỚI", body)
    sent = _send_with_realm_image(self, caption, 0, threadId, type, userId=userId)
    if not sent:
        self.replyMessageStyle(caption, data, threadId, type, color="gr", title="", userId=userId)
def _cmd_tuluy(self, data, userId, threadId, type, p):
    uid = str(userId)
    now = int(time.time())
    bang = _load_bang(p["bang"]) if p.get("bang") else None
    is_leader = bang and bang.get("leader") == uid
    cooldown = 10 if is_leader else 10
    if now - p.get("last_tuluy", 0) < cooldown:
        remain = cooldown - (now - p["last_tuluy"])
        body = (
            f"  ⏳ Linh khí chưa phục hồi đủ!\n"
            f"  Còn {remain}s nữa mới có thể tu tiếp."
        )
        self.replyMessageStyle(
            _msg_box("⏳", "TU LUYỆN", body),
            data, threadId, type, color="yl", title="", userId=userId
        )
        return
    realm   = _get_realm(p["realm"], p.get("dao"))
    base_qi = int(50 * realm["multiplier"])
    rand_qi = random.randint(int(base_qi * 0.8), int(base_qi * 1.2))
    rand_qi = int(rand_qi * p.get("dao_qi_multi", 1.0))
    bonus_qi = 0
    buff_msg = ""
    if p.get("active_buff") and p.get("buff_uses", 0) > 0:
        item = _item_by_id(p["active_buff"])
        if item and item.get("qi_bonus", 0) > 0:
            bonus_qi = item["qi_bonus"]
            p["buff_uses"] -= 1
            buff_msg = f"\n  🌿 [{item['name']}] +{_format_num(bonus_qi)} LK ({p['buff_uses']} lần còn lại)"
            if p["buff_uses"] <= 0:
                p["active_buff"] = None
                p["buff_uses"] = 0
                buff_msg += "\n  ⚠️ Linh bảo đã hết tác dụng!"
    pet_qi_extra = 0
    pet_msg = ""
    if p.get("pet"):
        pet = _item_by_id(p["pet"])
        if pet and pet.get("qi_multi", 1.0) > 1.0:
            pet_qi_extra = int(rand_qi * (pet["qi_multi"] - 1.0))
            pet_msg = f"\n  {pet['emoji']} {pet['name']} ban phước +{_format_num(pet_qi_extra)} LK"
    bang_qi_extra = 0
    bang_qi_msg = ""
    if p.get("bang_qi_bonus"):
        bang_qi_extra = int(rand_qi * p["bang_qi_bonus"])
        bang_qi_msg = f"\n  🏯 Hàng bang phù hộ +{_format_num(bang_qi_extra)} LK"
    event_msg  = ""
    roll       = random.random()
    acc        = 0
    final_multi = 1.0
    penalty    = 0
    stone_gain = 0
    item_gain  = None
    for ev in TU_LUYEN_EVENTS:
        acc += ev["chance"]
        if roll < acc:
            if ev["type"] == "bonus":
                final_multi = ev["multi"]
                event_msg   = f"\n\n  {ev['msg']}"
            elif ev["type"] == "stone":
                stone_gain = random.randint(*ev["stone"])
                event_msg  = f"\n\n  {ev['msg']} (+{stone_gain} 💠)"
            elif ev["type"] == "item":
                item_gain = ev["item"]
                event_msg = f"\n\n  {ev['msg']}"
            elif ev["type"] == "bad":
                penalty   = ev["penalty"]
                event_msg = f"\n\n  {ev['msg']}"
            break
    total_qi = int((rand_qi + bonus_qi + pet_qi_extra + bang_qi_extra) * final_multi * QI_EARN_MULT)
    if penalty > 0:
        penalty_amount = int(total_qi * penalty)
        total_qi -= penalty_amount
    rate_pct = _active_exp_rate_pct(p)
    rate_msg = ""
    if rate_pct > 0:
        rate_bonus = int(total_qi * rate_pct / 100)
        total_qi  += rate_bonus
        rate_msg   = f"\n  📜 Thẻ Tốc Độ: +{_format_num(rate_bonus)} LK (EXP Rate +{rate_pct:.0f}%)"
    total_qi = max(1, total_qi)
    p["qi"]       += total_qi
    p["qi_total"] += total_qi
    p["last_tuluy"] = now
    if stone_gain:
        p["stones"] = p.get("stones", 0) + stone_gain
    if item_gain:
        p.setdefault("inventory", {})[item_gain] = p["inventory"].get(item_gain, 0) + 1
    next_realm = _get_next_realm(p["realm"], p.get("dao"))
    qi_needed  = (next_realm["required_qi"] - _get_realm(p["realm"], p.get("dao"))["required_qi"]) if next_realm else 0
    current_progress = p["qi"] - _get_realm(p["realm"], p.get("dao"))["required_qi"]
    pct = min(100, int(current_progress / qi_needed * 100)) if qi_needed > 0 else 100
    bar = "▓" * (pct // 10) + "░" * (10 - pct // 10)
    body = (
        f"  {_realm_name_with_tang(realm, p.get('tang', 1))}\n"
        f"  +{_format_num(total_qi)} linh khí thu hoạch"
        f"{buff_msg}{pet_msg}{bang_qi_msg}{rate_msg}{event_msg}\n\n"
        f"  💧 Linh khí: {_format_num(p['qi'])}\n"
        f"  💠 Linh thạch: {p['stones']}\n"
    )
    if next_realm:
        body += f"\n  [{bar}] {pct}%\n  ↑ Cần thêm {_format_num(max(0, next_realm['required_qi'] - p['qi']))} LK để đột phá"
    else:
        body += "\n  ✦ Đạt đỉnh Tiên Nhân! Vô thượng cảnh giới!"
    _save_player(uid, p)
    self.replyMessageStyle(
        _msg_box("⚡", "TU LUYỆN", body),
        data, threadId, type, color="or", title="", userId=userId
    )
BQ_TICK_SECONDS   = 10
BQ_QI_NERF_MULT   = 0.6
BQ_BASE_MAX_MIN   = 60
BQ_MAX_MIN_CAP    = 300
BQ_RAMP_SECONDS   = 300
BQ_RAMP_EXP       = 1.5
def _bq_ramp_factor(elapsed_sec):
    if elapsed_sec <= 0:
        return 0.0
    ramp = min(1.0, elapsed_sec / BQ_RAMP_SECONDS)
    return ramp ** BQ_RAMP_EXP
NAM_VUC_LINHKHI_BONUS_PCT = 35
AM_HAN_THE_CHAT_ID        = "tc_am_han"
AM_HAN_THE_CHAT_CHANCE    = 0.05
def _bq_max_minutes(p):
    return min(BQ_MAX_MIN_CAP, BQ_BASE_MAX_MIN + p.get("realm", 0) * 5)
def _player_linh_khi_bonus_region(p):
    _, region = _vung_lookup(p.get("vung"))
    if region and region.get("linh_khi_bonus"):
        return region
    return None
TAY_VUC_CHANHKHI_BONUS_PCT = 35
HAO_NHIEN_THE_CHAT_ID      = "tc_hao_nhien"
HAO_NHIEN_THE_CHAT_CHANCE  = 0.05
def _player_chanh_khi_bonus_region(p):
    if p.get("dao") != "chinh":
        return None
    _, region = _vung_lookup(p.get("vung"))
    if region and region.get("chanh_khi_bonus"):
        return region
    return None
TRUNG_VUC_LINHKHI_BONUS_PCT = 300
TRUNG_VUC_LOOT_CHANCE       = 0.12
LUKHACH_CHANCE              = 0.12
LUKHACH_DISCOUNT_RANGE      = (0.35, 0.65)
def _player_trungvuc_linhkhi_region(p):
    _, region = _vung_lookup(p.get("vung"))
    if region and region.get("linh_khi_x4"):
        return region
    return None
def _roll_trungvuc_pb_loot():
    pool = [it for it in PHAO_BAO_SHOP if "currency" not in it]
    weights = [1.0 / max(1, it["price"]) for it in pool]
    return random.choices(pool, weights=weights, k=1)[0]
def _roll_lukhach_offer():
    pool = [it for it in (LINH_BAO_SHOP + DAN_DUOC_SHOP + PHAO_BAO_SHOP) if "currency" not in it]
    item = random.choice(pool)
    discount = random.uniform(*LUKHACH_DISCOUNT_RANGE)
    price = max(1, int(item["price"] * discount))
    return item, price
def _cmd_lukhach(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    cur_vung = _player_vung_id(p)
    if p.get("lukhach_vung") != cur_vung or not p.get("lukhach_offer"):
        body = f"  Không có Lữ Khách nào ở đây!\n\n  👉 {_cc(self)} dichuyen [ID vùng] quanh Trung Vực, may ra sẽ gặp người lang thang bán đồ."
        self.replyMessageStyle(_msg_box("🧳", "LỮ KHÁCH", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    offer = p["lukhach_offer"]
    item = _item_by_id(offer["item_id"])
    if not item:
        p["lukhach_vung"] = None
        p["lukhach_offer"] = None
        _save_player(uid, p)
        body = "  Lữ Khách đã rời đi từ lúc nào không rõ..."
        self.replyMessageStyle(_msg_box("🧳", "LỮ KHÁCH", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    if not args or args[0].lower() not in ("mua", "buy"):
        body = (
            f"  🧳 **LỮ KHÁCH LANG THANG**: *\"Đạo hữu, ta vừa lưu lạc tới đây, mang theo "
            f"{item['emoji']} **{item['name']}**, bán rẻ chỉ **{_format_num(offer['price'])} LT** "
            f"(giá gốc {_format_num(item['price'])} LT) — người có mua không?\"*\n"
            f"  👉 Dùng lệnh: `{_cc(self)} lukhach mua` để lấy hàng."
        )
        self.replyMessageStyle(_msg_box("🧳", "LỮ KHÁCH", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    if p.get("stones", 0) < offer["price"]:
        body = f"  💰 Hạ Phẩm Linh Thạch không đủ! Cần {_format_num(offer['price'])} LT, ngươi có {_format_num(p.get('stones',0))} LT."
        self.replyMessageStyle(_msg_box("💰", "LỮ KHÁCH", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p["stones"] -= offer["price"]
    p.setdefault("inventory", {})[item["id"]] = p["inventory"].get(item["id"], 0) + 1
    p["lukhach_vung"] = None
    p["lukhach_offer"] = None
    _save_player(uid, p)
    body_parts = [
        ("🧳 Lữ Khách cười khà khà, trao lại ", None),
        (f"{item['emoji']} {item['name']}", COLOR_GREEN),
        (" rồi lặng lẽ khuất bóng trong sương sớm...\n\n", None),
        ("💰 Đã trả: ", None),
        (f"-{_format_num(offer['price'])} LT\n", COLOR_RED),
        ("💰 Linh Thạch hiện có: ", None),
        (f"{_format_num(p['stones'])} LT", COLOR_ORANGE),
    ]
    _reply_success_gon(
        self, data, userId, threadId, type,
        header="🧳 GIAO DỊCH THÀNH CÔNG 🧳",
        body_parts=body_parts,
        color="gr",
        show_tutien_header=False,
    )
def _bq_equip_bonus_pct(p):
    pct = 0.0
    pct += len(p.get("equipment", [])) * 3.0
    pct += len(p.get("cong_phap_hoc", [])) * 5.0
    if p.get("pet"):
        pet = _item_by_id(p["pet"])
        if pet and pet.get("qi_multi", 1.0) > 1.0:
            pct += (pet["qi_multi"] - 1.0) * 100
    return min(300.0, pct)
def _active_exp_rate_pct(p):
    if p.get("exp_rate_until", 0) > int(time.time()):
        return p.get("exp_rate_pct", 0)
    return 0
def _take_next_bq_bonus_pct(p):
    pct = p.get("next_bq_bonus_pct", 0)
    if pct:
        p["next_bq_bonus_pct"] = 0
    return pct
def _take_next_bicanh_bonus_pct(p):
    pct = p.get("next_bicanh_bonus_pct", 0)
    if pct:
        p["next_bicanh_bonus_pct"] = 0
    return pct
def _take_next_bq_stone_bonus_pct(p):
    pct = p.get("next_bq_stone_bonus_pct", 0)
    if pct:
        p["next_bq_stone_bonus_pct"] = 0
    return pct
def _take_next_mine_bonus_pct(p):
    pct = p.get("next_mine_bonus_pct", 0)
    if pct:
        p["next_mine_bonus_pct"] = 0
    return pct
def _roll_bq_encounter(realm):
    ev_qi = int(200 * realm["multiplier"])
    roll = random.random()
    if roll < 0.22:
        qi = int(ev_qi * random.uniform(0.8, 1.3))
        return {"kind": "qi", "qi": qi, "color": COLOR_YELLOW,
                "text": f"  ✨ Gặp một lão ăn mày bí ẩn, được truyền thụ {_format_num(qi)} EXP.\n"}
    if roll < 0.38:
        qi = int(ev_qi * random.uniform(1.5, 2.2))
        return {"kind": "qi", "qi": qi, "color": COLOR_YELLOW,
                "text": f"  🍀 Cơ duyên trời ban! Nhặt được một khối Linh Tinh Thạch, +{_format_num(qi)} EXP.\n"}
    if roll < 0.52:
        stones = int(15 * realm["multiplier"] * random.uniform(0.5, 1.0))
        return {"kind": "stone", "stones": stones, "color": COLOR_ORANGE,
                "text": f"  💎 Đào được một mạch Linh Thạch nhỏ trong lúc bế quan, +{_format_num(stones)} Linh Thạch.\n"}
    if roll < 0.66:
        qi = int(ev_qi * random.uniform(1.0, 1.6))
        return {"kind": "insight", "qi": qi, "color": COLOR_GREEN,
                "text": f"  💡 Lĩnh ngộ đại đạo! Tâm cảnh thăng hoa, +{_format_num(qi)} EXP (giảm rủi ro tẩu hỏa lần đột phá tới).\n"}
    if roll < 0.78:
        atk = max(1, int(2 * realm["multiplier"]))
        return {"kind": "combat", "atk": atk, "def": 0, "color": COLOR_GREEN,
                "text": f"  ⚔️ Đốn ngộ một chiêu thức thượng cổ, công lực tăng +{atk} công.\n"}
    if roll < 0.88:
        d = max(1, int(2 * realm["multiplier"]))
        return {"kind": "combat", "atk": 0, "def": d, "color": COLOR_GREEN,
                "text": f"  🛡️ Thân thể được tôi luyện trong bế quan, +{d} thủ.\n"}
    if roll < 0.96:
        it, qty = _roll_bicanh_loot(1, (1, 2))[0]
        return {"kind": "item", "item": it, "qty": qty, "color": COLOR_YELLOW,
                "text": f"  🎁 Cơ duyên kỳ ngộ! Nhặt được {it['emoji']} {it['name']} x{qty}.\n"}
    return {"kind": "none", "color": None,
            "text": "  🧘 Tĩnh tâm tu luyện, không có gì đặc biệt xảy ra.\n"}
def _cmd_tranphap(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    sub = args[0].lower() if args else ""
    if not sub:
        now = int(time.time())
        active = _tp_active(p)
        lines = [(f"🔮 TRẬN PHÁP ĐÃ KÍCH HOẠT 🔮\n{DIV}\n", COLOR_ORANGE)]
        any_active = False
        for tp in TRAN_PHAP_LIST:
            until = active.get(tp["id"], 0)
            if until > now:
                any_active = True
                remain_min = max(1, (until - now) // 60)
                lines.append((f"  {tp['emoji']} ", None))
                lines.append((tp["name"], tp["color"]))
                lines.append((f"\n     {tp['desc']}: ", None))
                if tp["effect"] == "combat":
                    lines.append((f"+{tp['atk']} công / +{tp['def']} thủ", COLOR_GREEN))
                else:
                    lines.append((f"+{tp['pct']:.0f}%", COLOR_YELLOW))
                lines.append((f"\n     ⏳ Còn hiệu lực: {remain_min} phút\n\n", None))
        if not any_active:
            lines.append(("  ⚪ Chưa kích hoạt Trận Pháp nào.\n\n", None))
        lines.append(("  📜 Danh sách Trận Pháp có thể kích hoạt:\n", None))
        for tp in TRAN_PHAP_LIST:
            lines.append((f"    {tp['emoji']} ", None))
            lines.append((tp["name"], tp["color"]))
            lines.append((f" — {tp['desc']}\n", None))
        lines.append((f"\n  💠 Ngọc Trận Cơ trong kho: {p.get('inventory', {}).get('ngoc_tran_co', 0)}\n", None))
        lines.append((f"  💡 Kích hoạt: {_cc(self)} tp [tên trận pháp] — tốn {TP_ACTIVATE_COST} Ngọc Trận Cơ, hiệu lực {TP_ACTIVATE_MINUTES} phút.\n", None))
        lines.append((f"  📌 VD: {_cc(self)} tp tulinh{DIV}", None))
        _reply_colored(self, data, userId, threadId, type, lines)
        return
    tp = _tranphap_by_keyword(sub)
    if not tp:
        names = " / ".join(f"{t['emoji']}{t['id']}" for t in TRAN_PHAP_LIST)
        body = f"  Không tìm thấy Trận Pháp '{sub}'!\n  Các trận hiện có: {names}\n  Cú pháp: {_cc(self)} tp [tên trận pháp]"
        self.replyMessageStyle(_msg_box("❌", "TRẬN PHÁP", body), data, threadId, type, color="r", title="", userId=userId)
        return
    have = p.get("inventory", {}).get("ngoc_tran_co", 0)
    if have < TP_ACTIVATE_COST:
        body = (
            f"  Không đủ 🔷 Ngọc Trận Cơ để tế luyện!\n"
            f"  Cần: {TP_ACTIVATE_COST} · Đang có: {have}\n"
            f"  Mua tại: {_cc(self)} shop linhbao"
        )
        self.replyMessageStyle(_msg_box("❌", "TRẬN PHÁP", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p["inventory"]["ngoc_tran_co"] -= TP_ACTIVATE_COST
    if p["inventory"]["ngoc_tran_co"] <= 0:
        del p["inventory"]["ngoc_tran_co"]
    active = _tp_active(p)
    now = int(time.time())
    base_ts = active.get(tp["id"], 0) if active.get(tp["id"], 0) > now else now
    active[tp["id"]] = base_ts + TP_ACTIVATE_MINUTES * 60
    p["tp_active"] = active
    _save_player(uid, p)
    remain_min = max(1, (active[tp["id"]] - now) // 60)
    parts = [
        (f"✨ TRẬN PHÁP KHỞI ĐỘNG: {tp['name'].upper()} ✨\n\n", tp["color"]),
        (f"  🔥 Đã tế luyện {TP_ACTIVATE_COST} Ngọc Trận Cơ làm năng lượng.\n", None),
        (f"  ⚡ Linh khí thu tụ ngập trời! Trận pháp {tp['emoji']} {tp['name']} đã kích hoạt!\n\n", None),
        (f"  👉 {tp['desc']}: ", None),
    ]
    if tp["effect"] == "combat":
        parts.append((f"+{tp['atk']} công / +{tp['def']} thủ", COLOR_GREEN))
    else:
        parts.append((f"+{tp['pct']:.0f}%", COLOR_YELLOW))
    parts.append((f"\n  ⏳ Hiệu lực còn: {remain_min} phút", None))
    _reply_colored(self, data, userId, threadId, type, parts)
def _cmd_bq_start(self, data, userId, threadId, type, p):
    uid = str(userId)
    hp_max = _hp_max(p)
    hp_cur = p.get("hp_current", hp_max)
    if hp_cur < hp_max * 0.3:
        hurt_end = p.get("hurt_end_at", 0)
        now_ts   = int(time.time())
        remain_min = max(1, int((hurt_end - now_ts) / 60)) if hurt_end > now_ts else 0
        if remain_min > 0:
            self.replyMessage(Message(text=f"😔 Đạo hữu đang bị trọng thương, cần tịnh dưỡng thêm {remain_min} phút!"), data, threadId, type)
            return
    if p.get("bq_session"):
        body = f"  Ngươi đang bế quan rồi!\n  Dùng {_cc(self)} stop để xuất quan."
        self.replyMessageStyle(_msg_box("⚠️", "BẾ QUAN", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    if p.get("bicanh_current"):
        body = f"  Ngươi đang thám hiểm Bí Cảnh, không thể bế quan!\n  Dùng {_cc(self)} bicanh ve để kết thúc trước."
        self.replyMessageStyle(_msg_box("⚠️", "BẾ QUAN", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    max_min = _bq_max_minutes(p)
    p["bq_session"] = {"entered_at": int(time.time()), "max_min": max_min}
    _save_player(uid, p)
    realm = _get_realm(p["realm"], p.get("dao"))
    parts = [
        ("🧑 BẮT ĐẦU BẾ QUAN\n\n", "b"),
        ("Cảnh giới: ", None),
        (f"{_realm_name_with_tang(realm, p.get('tang', 1))}\n", f"{COLOR_YELLOW}+b"),
        ("Thời gian tối đa: ", None),
        (f"{max_min} phút.\n\n", f"{COLOR_GREEN}+b"),
        ("⚠️ Đừng tu quá giờ kẻo tẩu hỏa nhập ma!\n", f"{COLOR_RED}+b"),
        (f"👉 Dùng {_cc(self)} stop để xuất quan nhận Linh Khí.", None),
    ]
    _reply_rich(self, data, userId, threadId, type, parts)
def _bq_warn_check(self, data, userId, threadId, type, p, player_name):
    sess = p.get("bq_session")
    if not sess: return
    entered_at = sess.get("entered_at", 0)
    max_min    = sess.get("max_min", 60)
    now        = int(time.time())
    elapsed    = (now - entered_at) / 60
    remain     = max_min - elapsed
    if 0 < remain <= 10:
        warn_sent = sess.get("warn_sent", False)
        if not warn_sent:
            sess["warn_sent"] = True
            cc = _cc(self)
            parts = [
                ("⚠️ Đạo hữu ", f"{COLOR_RED}+b"),
                (f"@{player_name}", f"{COLOR_RED}+b"),
                (" đang trong tình trạng sắp tẩu hỏa nhập ma, hãy dùng ", f"{COLOR_RED}+b"),
                (f'"{cc} stop"', f"{COLOR_YELLOW}+b"),
                (" để xuất quan!", f"{COLOR_RED}+b"),
            ]
            _reply_rich(self, data, userId, threadId, type, parts)
def _cmd_bq_stop(self, data, userId, threadId, type, p):
    uid = str(userId)
    sess = p.get("bq_session")
    if not sess:
        _reply_rich(self, data, userId, threadId, type, [
            (f"❓ Đạo hữu có đang tu luyện đâu mà đòi xuất quan?", f"{COLOR_RED}+b"),
        ])
        return
    now = int(time.time())
    max_min = sess.get("max_min", _bq_max_minutes(p))
    max_sec = max_min * 60
    raw_elapsed_sec = max(0, now - sess.get("entered_at", now))
    tau_hoa = raw_elapsed_sec > max_sec
    elapsed_sec = min(max_sec, raw_elapsed_sec)
    elapsed_min = elapsed_sec / 60.0
    ticks = elapsed_sec / BQ_TICK_SECONDS
    bq_ramp = _bq_ramp_factor(elapsed_sec)
    realm    = _get_realm(p["realm"], p.get("dao"))
    base_per_tick = int(50 * realm["multiplier"] * p.get("dao_qi_multi", 1.0) * BQ_QI_NERF_MULT * QI_EARN_MULT)
    base_total = int(base_per_tick * ticks * random.uniform(0.9, 1.1) * bq_ramp)
    equip_pct = _bq_equip_bonus_pct(p)
    tulinh_pct = _take_next_bq_bonus_pct(p)
    rate_pct   = _active_exp_rate_pct(p)
    total_pct  = equip_pct + tulinh_pct + rate_pct
    equip_bonus = int(base_total * total_pct / 100)
    buff_bonus = 0
    buff_line  = ""
    if p.get("active_buff") and p.get("buff_uses", 0) > 0:
        item = _item_by_id(p["active_buff"])
        if item and item.get("qi_bonus", 0) > 0:
            used = min(p["buff_uses"], int(ticks))
            buff_bonus = int(item["qi_bonus"] * used * bq_ramp)
            p["buff_uses"] -= used
            buff_line = f"(Đã gồm +{_format_vn(buff_bonus)} từ {item['name']}) "
            if p["buff_uses"] <= 0:
                p["active_buff"] = None
                p["buff_uses"] = 0
    n_events = min(6, int(elapsed_min // 15))
    event_bonus = 0
    event_stone_bonus = 0
    event_atk_bonus = 0
    event_def_bonus = 0
    event_lines = []
    insight_stacks = 0
    for _ in range(n_events):
        outcome = _roll_bq_encounter(realm)
        kind = outcome["kind"]
        if kind == "qi":
            event_bonus += outcome["qi"]
            event_lines.append((outcome["text"], outcome["color"]))
        elif kind == "stone":
            event_stone_bonus += outcome["stones"]
            event_lines.append((outcome["text"], outcome["color"]))
        elif kind == "insight":
            insight_stacks += 1
            event_bonus += outcome["qi"]
            event_lines.append((outcome["text"], outcome["color"]))
        elif kind == "combat":
            event_atk_bonus += outcome.get("atk", 0)
            event_def_bonus += outcome.get("def", 0)
            event_lines.append((outcome["text"], outcome["color"]))
        elif kind == "item":
            loot_it, loot_qty = outcome["item"], outcome["qty"]
            p.setdefault("inventory", {})[loot_it["id"]] = p["inventory"].get(loot_it["id"], 0) + loot_qty
            event_lines.append((outcome["text"], outcome["color"]))
        else:
            event_lines.append((outcome["text"], outcome["color"]))
    if insight_stacks:
        p["bq_insight"] = min(BQ_INSIGHT_NATURAL_CAP, p.get("bq_insight", 0) + insight_stacks) if p.get("bq_insight", 0) < BQ_INSIGHT_NATURAL_CAP else p.get("bq_insight", 0)
    if event_atk_bonus or event_def_bonus:
        p["atk"] = p.get("atk", 10) + event_atk_bonus
        p["def"] = p.get("def", 10) + event_def_bonus
    total_qi = max(1, base_total + equip_bonus + buff_bonus + event_bonus)
    stone_gain = int(ticks * realm["multiplier"] * random.uniform(0.2, 0.5) * LT_EARN_MULT * bq_ramp) + event_stone_bonus
    tp_exp_pct = _tranphap_effect_pct(p, "bq_exp")
    tp_exp_bonus = int(total_qi * tp_exp_pct / 100)
    total_qi += tp_exp_bonus
    tp_stone_pct = _tranphap_effect_pct(p, "bq_stone")
    tp_stone_bonus = int(stone_gain * tp_stone_pct / 100)
    stone_gain += tp_stone_bonus
    dan_stone_pct = _take_next_bq_stone_bonus_pct(p)
    dan_stone_bonus = int(stone_gain * dan_stone_pct / 100)
    stone_gain += dan_stone_bonus
    lh_exp_pct = _luanhoi_pct(p, "exp_p")
    if lh_exp_pct:
        total_qi += int(total_qi * lh_exp_pct / 100)
    linhkhi_bonus_region = _player_linh_khi_bonus_region(p)
    linhkhi_bonus_amount = 0
    am_han_gained = False
    if linhkhi_bonus_region:
        linhkhi_bonus_amount = int(total_qi * NAM_VUC_LINHKHI_BONUS_PCT / 100)
        total_qi += linhkhi_bonus_amount
        if p.get("the_chat_id") != AM_HAN_THE_CHAT_ID and random.random() < AM_HAN_THE_CHAT_CHANCE:
            p["the_chat_id"] = AM_HAN_THE_CHAT_ID
            am_han_gained = True
    chanhkhi_bonus_region = _player_chanh_khi_bonus_region(p)
    chanhkhi_bonus_amount = 0
    hao_nhien_gained = False
    if chanhkhi_bonus_region:
        chanhkhi_bonus_amount = int(total_qi * TAY_VUC_CHANHKHI_BONUS_PCT / 100)
        total_qi += chanhkhi_bonus_amount
        if p.get("the_chat_id") != HAO_NHIEN_THE_CHAT_ID and random.random() < HAO_NHIEN_THE_CHAT_CHANCE:
            p["the_chat_id"] = HAO_NHIEN_THE_CHAT_ID
            hao_nhien_gained = True
    trungvuc_bonus_region = _player_trungvuc_linhkhi_region(p)
    trungvuc_bonus_amount = 0
    if trungvuc_bonus_region:
        trungvuc_bonus_amount = int(total_qi * TRUNG_VUC_LINHKHI_BONUS_PCT / 100)
        total_qi += trungvuc_bonus_amount
    p["qi"]         += total_qi
    p["qi_total"]    += total_qi
    p["stones"]      = p.get("stones", 0) + stone_gain
    p["bq_session"]  = None
    if tau_hoa:
        hp_max_now = _hp_max(p)
        p["hp_current"] = int(hp_max_now * 0.2)
        p["hurt_end_at"] = now + 1800
    loot_rolls = []
    if elapsed_min >= 30:
        loot_rolls = _roll_bicanh_loot(random.randint(1, 2), (1, max(1, int(elapsed_min // 15))))
        for it, qty in loot_rolls:
            p.setdefault("inventory", {})[it["id"]] = p["inventory"].get(it["id"], 0) + qty
    _save_player(uid, p)
    equip_amount = equip_bonus + buff_bonus
    extra_note = ""
    if tulinh_pct:
        extra_note += f" +{tulinh_pct:.0f}% Tụ Linh Đan"
    if rate_pct:
        extra_note += f" +{rate_pct:.0f}% EXP Rate"
    if dan_stone_bonus:
        extra_note += f" +{dan_stone_pct:.0f}% Tích Thạch Đan"
    if linhkhi_bonus_amount:
        extra_note += f" +{NAM_VUC_LINHKHI_BONUS_PCT:.0f}% (linh khí)"
    if chanhkhi_bonus_amount:
        extra_note += f" +{TAY_VUC_CHANHKHI_BONUS_PCT:.0f}% (chánh khí)"
    if trungvuc_bonus_amount:
        extra_note += f" +{TRUNG_VUC_LINHKHI_BONUS_PCT:.0f}% (thánh địa x4)"
    equip_line = f"(Đã gồm +{total_pct:.0f}% từ Trang bị/Bí kíp{extra_note}) {buff_line}".strip()
    linhkhi_region_line = ""
    if linhkhi_bonus_region:
        linhkhi_region_line = (
            f"  ❄️ {linhkhi_bonus_region['name']} hàn khí nồng đậm, "
            f"bế quan cho +{_format_vn(linhkhi_bonus_amount)} Linh Khí (linh khí)!\n"
        )
    am_han_line = ""
    if am_han_gained:
        tc = _the_chat_by_id(AM_HAN_THE_CHAT_ID)
        am_han_line = f"  🥶 Trong lúc bế quan, ngươi may mắn lĩnh ngộ được {tc['name']}!\n"
    chanhkhi_region_line = ""
    if chanhkhi_bonus_region:
        chanhkhi_region_line = (
            f"  ☀️ {chanhkhi_bonus_region['name']} chánh khí nồng đậm, "
            f"bế quan cho +{_format_vn(chanhkhi_bonus_amount)} Linh Khí (chánh khí)!\n"
        )
    hao_nhien_line = ""
    if hao_nhien_gained:
        tc = _the_chat_by_id(HAO_NHIEN_THE_CHAT_ID)
        hao_nhien_line = f"  🌞 Trong lúc bế quan, ngươi may mắn lĩnh ngộ được {tc['name']}!\n"
    trungvuc_region_line = ""
    if trungvuc_bonus_region:
        trungvuc_region_line = (
            f"  💠 {trungvuc_bonus_region['name']} linh khí hội tụ dày đặc, "
            f"bế quan cho +{_format_vn(trungvuc_bonus_amount)} Linh Khí (x4 thánh địa)!\n"
        )
    tp_line = ""
    if tp_exp_bonus or tp_stone_bonus:
        tp_names = []
        if tp_exp_bonus:
            tp = _tranphap_by_effect("bq_exp")
            if tp:
                tp_names.append(tp["name"])
        if tp_stone_bonus:
            tp = _tranphap_by_effect("bq_stone")
            if tp:
                tp_names.append(tp["name"])
        tp_name = " / ".join(tp_names)
        tp_line = f"  🌀 Trận Pháp ({tp_name}): +{_format_vn(tp_exp_bonus)} EXP, +{_format_vn(tp_stone_bonus)} Linh Thạch\n"
    loot_text = ""
    if loot_rolls:
        loot_text = "  🎒 Vật phẩm: " + ", ".join(f"{it['emoji']} {it['name']} x{qty}" for it, qty in loot_rolls) + "\n"
    short_session_line = ""
    if bq_ramp < 0.5:
        short_session_line = (
            f"  ⚠️ Đạo hữu xuất quan quá sớm nên Linh Khí/Linh Thạch thu được rất ít "
            f"(bế quan càng lâu, tốc độ hấp thụ càng tăng dần)!\n"
        )
    parts = [
        (f"🚩 BẾ QUAN: {_realm_name_with_tang(realm, p.get('tang', 1))}\n{DIV}\n", None),
        (f"  ⚙️ Chế độ: Thủ công | ⏱️ Thời gian: {elapsed_min:.1f} phút\n", None),
    ]
    if tau_hoa:
        parts.append(("  ⚠️ Tẩu Hỏa Nhập Ma! Trọng Thương 30 phút, không thể tự luyện tiếp.\n", f"{COLOR_RED}+b"))
    parts += [
        ("- " * 10 + "\n", None),
        (f"  🆙 EXP: +{_format_vn(total_qi)} ", None),
        (f"{equip_line}\n", COLOR_ORANGE),
        (f"  💰 Linh Thạch: +{_format_vn(stone_gain)}\n", COLOR_ORANGE),
        (short_session_line, COLOR_YELLOW),
        (linhkhi_region_line, COLOR_GREEN),
        (am_han_line, COLOR_YELLOW),
        (chanhkhi_region_line, COLOR_GREEN),
        (hao_nhien_line, COLOR_YELLOW),
        (trungvuc_region_line, COLOR_GREEN),
        (tp_line, COLOR_GREEN),
        (loot_text, None),
    ]
    if event_lines:
        parts.append(("\n  📝 Nhật Ký Sự Kiện:\n", None))
        parts.extend(event_lines)
    parts.append((f"\n{DIV}", None))
    chain_result = _auto_breakthrough_chain(p)
    _save_player(uid, p)
    if chain_result:
        sent_card = _send_chain_breakthrough_result(self, data, userId, threadId, type, p, chain_result)
        if not sent_card:
            parts.extend(_chain_breakthrough_parts(chain_result))
    _reply_colored(self, data, userId, threadId, type, parts)
def _attempt_breakthrough_once(p):
    next_realm = _get_next_realm(p["realm"], p.get("dao"))
    if not next_realm:
        return {"result": "maxed"}
    tang = p.get("tang", 1)
    cost = _tang_cost_for(p, next_realm["required_qi"], tang)
    if p["qi"] < cost:
        return {"result": "fail_qi"}
    roll = random.random()
    acc  = 0
    ev_type = "success"
    for ev in DOTPHA_EVENTS:
        acc += ev["chance"]
        if roll < acc:
            ev_type = ev["type"]
            break
    if ev_type == "backlash" and p.get("bq_insight", 0) > 0:
        p["bq_insight"] -= 1
        ev_type = "success"
    if ev_type == "backlash" and _dp_rate_pct(p) > 0:
        if random.random() < _dp_rate_pct(p) / 100.0:
            ev_type = "success"
    if ev_type == "backlash":
        penalty = int(p["qi"] * 0.10)
        p["qi"] -= penalty
        return {"result": "backlash", "penalty": penalty}
    p["qi"] -= cost
    realm_up = tang >= TANG_MAX
    if realm_up:
        p["realm"] += 1
        p["tang"]   = 1
    else:
        p["tang"] = tang + 1
    bonus_qi = 0
    if ev_type == "insight":
        bonus_qi = int(p["qi"] * 0.20 * QI_EARN_MULT)
        p["qi"] += bonus_qi
    stat_realm = _get_realm(p["realm"], p.get("dao"))
    weight    = _tang_stat_weight(tang)
    atk_gain  = max(1, int(20 * stat_realm["multiplier"] * weight))
    def_gain  = max(1, int(15 * stat_realm["multiplier"] * weight))
    p["atk"] += atk_gain
    p["def"] += def_gain
    return {
        "result": "success", "atk_gain": atk_gain, "def_gain": def_gain, "bonus_qi": bonus_qi,
        "tang_up": not realm_up, "realm_up": realm_up,
    }
def _auto_consume_dotpha_dan(p):
    if not p.get("dp_auto"):
        return 0
    if p.get("bq_insight", 0) > 0:
        return 0
    inv = p.setdefault("inventory", {})
    for item_id in DOTPHA_DAN_IDS_BY_TIER:
        qty = inv.get(item_id, 0)
        if qty > 0:
            item = _item_by_id(item_id)
            gain = item["dotpha_insight"] if item else 1
            inv[item_id] = qty - 1
            if inv[item_id] <= 0:
                del inv[item_id]
            p["bq_insight"] = min(BQ_INSIGHT_CAP, p.get("bq_insight", 0) + gain)
            return 1
    return 0
def _auto_consume_dotpha_rate_dan(p):
    if not p.get("dp_auto"):
        return 0
    if _dp_rate_pct(p) >= BONUS_PCT_CAP:
        return 0
    inv = p.setdefault("inventory", {})
    for item_id in DOTPHA_RATE_DAN_IDS_BY_TIER:
        qty = inv.get(item_id, 0)
        if qty > 0:
            item = _item_by_id(item_id)
            gain = item["dotpha_rate_pct"] if item else 10
            inv[item_id] = qty - 1
            if inv[item_id] <= 0:
                del inv[item_id]
            p["dp_rate_pct"] = min(BONUS_PCT_CAP, p.get("dp_rate_pct", 0) + gain)
            return gain
    return 0
def _auto_breakthrough_chain(p, max_chain=200):
    start_realm = _get_realm(p["realm"], p.get("dao"))
    start_tang  = p.get("tang", 1)
    chain = 0
    total_atk = 0
    total_def = 0
    backlash_stopped = False
    dan_consumed = 0
    rate_dan_consumed = 0
    rate_pct_gained = 0
    for _ in range(max_chain):
        next_realm = _get_next_realm(p["realm"], p.get("dao"))
        if not next_realm:
            break
        cost = _tang_cost_for(p, next_realm["required_qi"], p.get("tang", 1))
        if p["qi"] < cost:
            break
        dan_consumed += _auto_consume_dotpha_dan(p)
        gain = _auto_consume_dotpha_rate_dan(p)
        if gain > 0:
            rate_dan_consumed += 1
            rate_pct_gained += gain
        res = _attempt_breakthrough_once(p)
        if res["result"] != "success":
            if res["result"] == "backlash":
                backlash_stopped = True
            break
        chain += 1
        total_atk += res["atk_gain"]
        total_def += res["def_gain"]
    if chain == 0:
        return None
    end_realm = _get_realm(p["realm"], p.get("dao"))
    end_tang  = p.get("tang", 1)
    return {
        "chain": chain, "start_realm": start_realm, "end_realm": end_realm,
        "start_tang": start_tang, "end_tang": end_tang,
        "atk_gain": total_atk, "def_gain": total_def,
        "backlash_stopped": backlash_stopped,
        "dan_consumed": dan_consumed,
        "rate_dan_consumed": rate_dan_consumed, "rate_pct_gained": rate_pct_gained,
        "dp_rate_pct": _dp_rate_pct(p),
    }
def _chain_breakthrough_parts(chain_result):
    if not chain_result:
        return []
    cr = chain_result
    start_name = _realm_name_with_tang(cr["start_realm"], cr["start_tang"])
    end_name   = _realm_name_with_tang(cr["end_realm"], cr["end_tang"])
    parts = [
        (f"\n\n☯️ [TỰ ĐỘNG ĐỘT PHÁ THÀNH CÔNG CHUỖI]\n", COLOR_YELLOW),
        (f"  Chúc mừng đạo hữu đã liên tục đột phá thành công ", None),
        (f"{cr['chain']} tiểu tầng", COLOR_ORANGE),
        (f" không tì vết!\n\n", None),
        (f"  📈 Cảnh giới ban đầu: {start_name}\n", None),
        (f"  🚀 Cảnh giới hiện tại: {end_name}\n\n", COLOR_GREEN),
        (f"  ✨ Tu vi tăng tiến vượt bậc, chấn động thiên địa!\n", None),
        (f"  ⚔️ +{_format_num(cr['atk_gain'])} công · 🛡️ +{_format_num(cr['def_gain'])} thủ (cộng dồn)", COLOR_ORANGE),
    ]
    if cr.get("dan_consumed", 0) > 0:
        parts.append((
            f"\n  💊 Đã tự động tiêu thụ {cr['dan_consumed']}x Phá Giới Đan (dp auto) để bảo toàn tỉ lệ!",
            COLOR_GREEN,
        ))
    if cr.get("rate_dan_consumed", 0) > 0:
        parts.append((
            f"\n  💊 Đã tự động tiêu thụ {cr['rate_dan_consumed']}x Đột Phá Đan (+{cr['rate_pct_gained']}% tỉ lệ)!",
            COLOR_GREEN,
        ))
    if cr.get("dp_rate_pct", 0) > 0:
        parts.append((
            f"\n  ☯️ Tổng tỉ lệ đột phá cộng dồn hiện có: +{cr['dp_rate_pct']}% (trần {BONUS_PCT_CAP}%)",
            COLOR_YELLOW,
        ))
    if cr.get("backlash_stopped"):
        parts.append((
            "\n\n  💥 Chuỗi đột phá dừng vì tẩu hỏa nhập ma!",
            COLOR_RED,
        ))
    return parts
def _cmd_dp(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    next_realm = _get_next_realm(p["realm"], p.get("dao"))
    if not next_realm:
        body = "Ngươi đã đạt đỉnh Vĩnh Hằng Chí Tôn!\nKhông còn cảnh giới nào cao hơn!"
        self.replyMessageStyle(body, data, threadId, type, color="gr", title="🌸 ĐỘT PHÁ", userId=userId)
        return
    tang = p.get("tang", 1)
    cost = _tang_cost_for(p, next_realm["required_qi"], tang)
    if p["qi"] < cost:
        realm = _get_realm(p["realm"], p.get("dao"))
        parts = [
            (f"⚠️ CHƯA ĐỦ ĐIỀU KIỆN\n\n", f"{COLOR_RED},b"),
            ("Cảnh giới: ", None),
            (f"{realm['name']} - Tầng {tang}\n", "b"),
            ("EXP Hiện tại:\n", None),
            (f"{int(p['qi'])}", f"{COLOR_ORANGE},b,u"),
            ("/", None),
            (f"{int(cost)}\n\n", f"{COLOR_ORANGE},b,u"),
            ("Hãy chăm chỉ tu luyện thêm!", None),
        ]
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    chain_result = _auto_breakthrough_chain(p)
    _save_player(uid, p)
    if not chain_result:
        parts = [
            ("💥 ĐỘT PHÁ THẤT BẠI\n\n", f"{COLOR_RED},b"),
            ("Đột phá thất bại do tẩu hỏa nhập ma! Hãy thử lại sau.", None),
        ]
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    sent_card = _send_chain_breakthrough_result(self, data, userId, threadId, type, p, chain_result)
    if not sent_card:
        parts = _chain_breakthrough_parts(chain_result)
        _reply_colored(self, data, userId, threadId, type, parts)
def _cmd_dotpha_info(self, data, userId, threadId, type, p):
    uid = str(userId)
    next_realm = _get_next_realm(p["realm"], p.get("dao"))
    realm = _get_realm(p["realm"], p.get("dao"))
    tang  = p.get("tang", 1)
    if not next_realm:
        body = "  🌸 Ngươi đã đạt đỉnh Vĩnh Hằng Chí Tôn!\n  Không còn cảnh giới nào cao hơn!"
        self.replyMessageStyle(_msg_box("🌸", "ĐỘT PHÁ", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    cost = _tang_cost_for(p, next_realm["required_qi"], tang)
    qi_to_next = max(0, cost - p["qi"])
    insight = p.get("bq_insight", 0)
    body = (
        f"  Hiện tại: {realm['name']} Tầng {tang}\n"
        f"  💧 Linh khí: {_format_num(p['qi'])} / cần {_format_num(cost)}"
        + (f" (còn thiếu {_format_num(qi_to_next)})" if qi_to_next > 0 else " (đã đủ, gõ {}dp để đột phá ngay!".format(_cc(self)))
        + f"\n  ☯️ Miễn tẩu hỏa còn: {insight} lượt"
        + f"\n  💊 Tỉ lệ đột phá cộng dồn (Đột Phá Đan): +{_dp_rate_pct(p)}% (trần {BONUS_PCT_CAP}%)"
        + f"\n\n  👉 Gõ {_cc(self)} dp để đột phá ngay (liên hoàn nếu dư Linh Khí).\n"
        f"  💊 Dùng Phá Giới Đan / Đột Phá Đan ({_cc(self)} shop danduoc) để tăng tỉ lệ đột phá."
    )
    self.replyMessageStyle(_msg_box("☯️", "ĐỘT PHÁ (TỰ ĐỘNG)", body), data, threadId, type, color="gr", title="", userId=userId)
def _cmd_dotpha(self, data, userId, threadId, type, p):
    uid = str(userId)
    next_realm = _get_next_realm(p["realm"], p.get("dao"))
    if not next_realm:
        body = "  🌸 Ngươi đã đạt đỉnh Vĩnh Hằng Chí Tôn!\n  Không còn cảnh giới nào cao hơn!"
        self.replyMessageStyle(
            _msg_box("🌸", "ĐỘT PHÁ", body),
            data, threadId, type, color="gr", title="", userId=userId
        )
        return
    tang = p.get("tang", 1)
    cost = _tang_cost_for(p, next_realm["required_qi"], tang)
    cur_realm = _get_realm(p["realm"], p.get("dao"))
    cur_name  = _realm_name_with_tang(cur_realm, tang)
    if p["qi"] < cost:
        needed = cost - p["qi"]
        body = (
            f"  Linh khí chưa đủ để đột phá!\n\n"
            f"  ⟶ {cur_name} → Tầng {min(tang+1, TANG_MAX)}/{TANG_MAX}\n"
            f"  Cần: {_format_num(cost)} · Hiện có: {_format_num(p['qi'])}\n"
            f"  Còn thiếu: {_format_num(needed)} LK\n\n"
            f"  Tiếp tục tu luyện thêm nhé!"
        )
        self.replyMessageStyle(
            _msg_box("❌", "ĐỘT PHÁ THẤT BẠI", body),
            data, threadId, type, color="r", title="", userId=userId
        )
        return
    roll   = random.random()
    acc    = 0
    ev_type = "success"
    ev_msg  = ""
    for ev in DOTPHA_EVENTS:
        acc += ev["chance"]
        if roll < acc:
            ev_type = ev["type"]
            ev_msg  = ev["msg"]
            break
    if ev_type == "fail_qi":
        body = f"  {ev_msg}\n\n  💧 Linh khí hiện có: {_format_num(p['qi'])}"
        self.replyMessageStyle(
            _msg_box("⚠️", "ĐỘT PHÁ", body),
            data, threadId, type, color="yl", title="", userId=userId
        )
        return
    if ev_type == "backlash":
        penalty = int(p["qi"] * 0.10)
        p["qi"] -= penalty
        _save_player(uid, p)
        body = (
            f"  {ev_msg}\n\n  Mất {_format_num(penalty)} LK.\n"
            f"  Thử lại sau!"
        )
        self.replyMessageStyle(
            _msg_box("💥", "ĐỘT PHÁ THẤT BẠI", body),
            data, threadId, type, color="r", title="", userId=userId
        )
        return
    old_name = cur_name
    p["qi"] -= cost
    realm_up = tang >= TANG_MAX
    if realm_up:
        p["realm"] += 1
        p["tang"]   = 1
    else:
        p["tang"] = tang + 1
    bonus_qi = 0
    if ev_type == "insight":
        bonus_qi = int(p["qi"] * 0.20 * QI_EARN_MULT)
        p["qi"] += bonus_qi
    new_realm = _get_realm(p["realm"], p.get("dao"))
    weight    = _tang_stat_weight(tang)
    atk_gain  = max(1, int(20 * new_realm["multiplier"] * weight))
    def_gain  = max(1, int(15 * new_realm["multiplier"] * weight))
    p["atk"] += atk_gain
    p["def"] += def_gain
    _save_player(uid, p)
    new_name   = _realm_name_with_tang(new_realm, p["tang"])
    event_text = f"\n  {ev_msg}" if ev_msg else ""
    bonus_text = f"\n  💡 Đốn ngộ: +{_format_num(bonus_qi)} LK" if bonus_qi > 0 else ""
    milestone_text = "\n  🎉 Đột phá trọn vẹn 10 tiểu tầng — chính thức bước sang cảnh giới mới!" if realm_up else ""
    body = (
        f"  {old_name}\n"
        f"         ↓ ĐỘT PHÁ ↓\n"
        f"  {new_name}"
        f"{event_text}{bonus_text}{milestone_text}\n\n"
        f"  ⚔️ +{_format_num(atk_gain)} công · 🛡️ +{_format_num(def_gain)} thủ\n"
        f"  💧 Linh khí dư: {_format_num(p['qi'])}"
    )
    caption = _msg_box("🌟", "ĐỘT PHÁ THÀNH CÔNG", body)
    sent = _send_with_realm_image(self, caption, p["realm"], threadId, type, userId=userId, dao_key=p.get("dao"))
    if not sent:
        self.replyMessageStyle(caption, data, threadId, type, color="gr", title="", userId=userId)
def _pick_avatar_url(d):
    if not isinstance(d, dict):
        return None
    for k in ("avatar", "avt", "avatarUrl", "avatar_url", "avatar_lg", "avatar_25", "avatar_120"):
        v = d.get(k)
        if v and isinstance(v, str) and v.startswith("http"):
            return v
    return None
def _fetch_avatar_local(self, uid):
    try:
        avatar_url = None
        fn = getattr(self, "fetchUserInfo", None)
        if callable(fn):
            try:
                info = fn(str(uid))
            except Exception as e:
                print(f"[TuTien] fetchUserInfo({uid}) error: {e}")
                info = None
            if isinstance(info, dict):
                profiles = info.get("changed_profiles") or info.get("profiles") or {}
                if isinstance(profiles, dict):
                    prof = profiles.get(str(uid))
                    if prof is None and len(profiles) == 1:
                        prof = next(iter(profiles.values()))
                    avatar_url = _pick_avatar_url(prof)
                if not avatar_url:
                    avatar_url = _pick_avatar_url(info)
        if not avatar_url:
            for meth in ("userAvatar", "getAvatar", "getUserAvatar", "avatarUser", "getUserInfo"):
                fn2 = getattr(self, meth, None)
                if not callable(fn2):
                    continue
                try:
                    r = fn2(str(uid))
                except Exception:
                    r = None
                if isinstance(r, str) and r.startswith("http"):
                    avatar_url = r
                    break
                if isinstance(r, dict):
                    avatar_url = _pick_avatar_url(r)
                    if not avatar_url:
                        profiles = r.get("changed_profiles") or {}
                        if isinstance(profiles, dict):
                            avatar_url = _pick_avatar_url(profiles.get(str(uid)))
                    if avatar_url:
                        break
        if not avatar_url or not str(avatar_url).startswith("http"):
            return None
        import urllib.request
        tmp_fd, tmp_path = tempfile.mkstemp(suffix=".jpg")
        os.close(tmp_fd)
        req = urllib.request.Request(str(avatar_url), headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as resp, open(tmp_path, "wb") as f_out:
            f_out.write(resp.read())
        return tmp_path
    except Exception as e:
        print(f"[TuTien] fetch avatar error: {e}")
        return None
def _build_thongtin_caption_text(self, view_p, next_realm):
    cc = _cc(self)
    name = view_p.get("login_name") or view_p.get("name") or "Đạo hữu"
    qi = view_p.get("qi", 0)
    qi_need = next_realm["required_qi"]
    return (
        "🧘 HỒ SƠ TU TIÊN 🧘\n"
        f"👤 Tên: {name}\n"
        f"⚡ EXP: {_format_num(qi)}/{_format_num(qi_need)}\n"
        f"💡 Gõ {cc} start để bắt đầu bế quan tự luyện\n"
        f"📖 Gõ {cc} help để xem hướng dẫn"
    )
def _send_thongtin_caption(self, data, userId, threadId, type, view_p, next_realm):
    cc = _cc(self)
    name = view_p.get("login_name") or view_p.get("name") or "Đạo hữu"
    qi = view_p.get("qi", 0)
    qi_need = next_realm["required_qi"]
    parts = [
        ("🧘 HỒ SƠ TU TIÊN 🧘\n", "b"),
        ("👤 Tên: ", "b"), (f"{name}\n", None),
        ("⚡ EXP: ", "b"), (f"{_format_num(qi)}/{_format_num(qi_need)}\n", f"{COLOR_YELLOW}+b"),
        ("💡 Gõ ", None), (f"{cc} start", f"{COLOR_ORANGE}+b"), (" để bắt đầu bế quan tự luyện\n", None),
        ("📖 Gõ ", None), (f"{cc} help", f"{COLOR_ORANGE}+b"), (" để xem hướng dẫn", None),
    ]
    _reply_colored(self, data, userId, threadId, type, parts)
IMG_SEND_TIMEOUT = 30
def _run_with_timeout(fn, timeout_sec, cancel_event=None):
    result = {}
    def _target():
        try:
            result["value"] = fn()
        except Exception as e:
            result["error"] = e
    th = threading.Thread(target=_target, daemon=True)
    th.start()
    th.join(timeout_sec)
    if th.is_alive():
        if cancel_event is not None:
            cancel_event.set()
        return False, TimeoutError(f"quá {timeout_sec}s, coi như treo")
    if "error" in result:
        return False, result["error"]
    return True, result.get("value")
def _cmd_toggle_infogif(self, data, userId, threadId, type, p, args):
    sub2 = (args[0].lower() if args else "").strip()
    if sub2 in ("on", "bat", "bật", "1", "true"):
        p["xianxia_gif"] = True
    elif sub2 in ("off", "tat", "tắt", "0", "false"):
        p["xianxia_gif"] = False
    else:
        cur = "BẬT (gif)" if p.get("xianxia_gif") else "TẮT (png)"
        self.replyMessageStyle(
            _msg_box("🖼️", "INFO GIF", f"  Trạng thái hiện tại: {cur}\n  Dùng: {_cc(self)}tutien infogif on|off"),
            data, threadId, type, color="yl", title="", userId=userId
        )
        return
    _save_player(str(userId), p)
    trang_thai = "BẬT — lệnh info sẽ gửi ảnh dạng .gif" if p["xianxia_gif"] else "TẮT — lệnh info sẽ gửi ảnh dạng .png (mặc định)"
    self.replyMessageStyle(
        _msg_box("✅", "INFO GIF", f"  Đã {trang_thai}"),
        data, threadId, type, color="gr", title="", userId=userId
    )
def _cmd_thongtin(self, data, userId, threadId, type, p, target_p=None, target_uid=None):
    view_p = target_p if target_p else p
    changed = _ensure_linh_can_the_chat(view_p)
    changed = _ensure_huyet_mach(view_p) or changed
    if changed:
        _save_player(str(target_uid) if target_p else str(userId), view_p)
    realm = _get_realm(view_p.get("realm", 0), view_p.get("dao"))
    hp, atk, def_, spd, luck, crit, ngo_tinh, the_chat, phu_duyen = _derive_stats(view_p)
    dao_key = view_p.get("dao") or "chinh"
    dao_meta = next((v for v in DAO_PATHS.values() if v["key"] == dao_key), None)
    dao_name = dao_meta["name"] if dao_meta else "Chưa Nhập Đạo"
    hm_label = view_p.get("huyet_mach_label") or view_p.get("huyet_mach_name") or "Huyết Mạch Phàm Nhân"
    linh_can_item = _linh_can_by_id(view_p.get("linh_can_id"))
    the_chat_item = _the_chat_by_id(view_p.get("the_chat_id"))
    linh_can_short = f"{linh_can_item['emoji']} {linh_can_item['name']}" if linh_can_item else "Chưa Khai Mở"
    the_chat_short = f"{the_chat_item['emoji']} {the_chat_item['name']}" if the_chat_item else str(the_chat)
    bang = _load_bang(view_p["bang"]) if view_p.get("bang") else None
    sect_name = bang.get("name") if bang else "Chưa Gia Nhập"
    lifesteal_pct = view_p.get("lifesteal_pct_equip", 0)
    now = int(time.time())
    injury_until = view_p.get("injury_until", 0)
    is_dead = _is_tu_tran(view_p)
    if is_dead:
        status_text = "TỬ TRẬN"
    elif injury_until and now < injury_until:
        status_text = "TRỌNG THƯƠNG"
    elif view_p.get("bq_session"):
        status_text = "BẾ QUAN"
    elif view_p.get("bicanh_current"):
        status_text = "THÁM HIỂM"
    else:
        status_text = "ĐANG RẢNH RỖI"
    next_realm = REALMS[min(realm["id"] + 1, len(REALMS) - 1)]
    eq_simple = _equip_slot_simple(view_p)
    card_data = {
        "name": (view_p.get("login_name") or view_p.get("name") or "Đạo hữu")[:22],
        "realm": _realm_name_with_tang(realm, view_p.get("tang", 1)),
        "daoTam": dao_name,
        "linhThach": _format_num(view_p.get("stones", 0)),
        "sect": sect_name,
        "stats": [
            {"label": "LỰC CHIẾN", "value": _format_num(atk + def_), "color": "#f7b503"},
            {"label": "THỂ CHẤT", "value": the_chat_short, "color": "#b06cff"},
            {"label": "LINH CĂN", "value": linh_can_short, "color": "#3fe0ff"},
            {"label": "HUYẾT MẠCH", "value": str(hm_label), "color": "#ff5a5a"},
            {"label": "CÔNG KÍCH", "value": _format_num(atk), "color": "#f7b503"},
            {"label": "THẦN TỐC", "value": str(spd), "color": "#5adc8c"},
            {"label": "PHÁP PHÒNG", "value": _format_num(def_), "color": "#3fe0ff"},
            {"label": "NGỘ TÍNH", "value": str(ngo_tinh), "color": "#9678ff"},
            {"label": "HÚT MÁU", "value": f"{lifesteal_pct}%", "color": "#5adc8c"},
            {"label": "BẠO KÍCH", "value": f"{crit}%", "color": "#ff8c3c"},
        ],
        "progressCur": view_p.get("qi", 0),
        "progressMax": next_realm["required_qi"],
        "statusText": status_text,
        "theLucCur": _display_the_luc(view_p),
        "theLucMax": BICANH_THELUC_MAX,
        "hpCur": _format_num(hp),
        "hpMax": _format_num(hp),
        "hpPercent": 1.0,
        "equipment": [
            {"name": eq_simple["Vũ Khí"] or "Chưa Trang Bị", "slot_type": "THẦN BINH"},
            {"name": eq_simple["Giáp Phục"] or "Chưa Trang Bị", "slot_type": "THÁNH Y"},
            {"name": eq_simple["Pháp Bảo"] or "Chưa Trang Bị", "slot_type": "HỘ PHÁP"},
        ],
    }
    if _draw_xianxia_card is not None:
        _want_gif = bool(view_p.get("xianxia_gif"))
        for _attempt_gif in ([True, False] if _want_gif else [False]):
            tmp_fd, tmp_path = tempfile.mkstemp(suffix=(".gif" if _attempt_gif else ".png"))
            os.close(tmp_fd)
            _xianxia_cancel = threading.Event()
            try:
                def _render_and_send_xianxia(_gif=_attempt_gif):
                    img_w, img_h = _draw_xianxia_card(card_data, tmp_path, as_gif=_gif)
                    if _xianxia_cancel.is_set():
                        return False
                    if _gif:
                        try:
                            upload_res = self._uploadImage(tmp_path, threadId, type)
                        except Exception as e:
                            print(f"[TuTien] _uploadImage (thumbnail cho gif) lỗi: {e}")
                            return False
                        thumb_url = None
                        if isinstance(upload_res, dict):
                            thumb_url = upload_res.get("thumbUrl") or upload_res.get("normalUrl") or upload_res.get("hdUrl")
                        if not thumb_url:
                            print(f"[TuTien] Không lấy được thumbnail URL cho GIF, _uploadImage() trả về: {upload_res!r} -> thử lại bằng ảnh tĩnh")
                            return False
                        if _xianxia_cancel.is_set():
                            return False
                        try:
                            self.sendLocalGif(tmp_path, thumb_url, threadId, type, gifName="tutien_info.gif", width=img_w, height=img_h)
                        except TypeError:
                            self.sendLocalGif(tmp_path, thumb_url, threadId, type)
                        return True
                    else:
                        try:
                            self.sendLocalImage(tmp_path, threadId, type, width=img_w, height=img_h)
                        except TypeError:
                            self.sendLocalImage(tmp_path, threadId, type)
                        return True
                ok, ret = _run_with_timeout(_render_and_send_xianxia, IMG_SEND_TIMEOUT, cancel_event=_xianxia_cancel)
                if ok and ret:
                    return
                if not ok:
                    print(f"[TuTien] xianxia_render treo/lỗi (timeout {IMG_SEND_TIMEOUT}s hoặc exception, gif={_attempt_gif}): {ret}")
            finally:
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass
    if _draw_hoso_card_pillow is not None and _HOSO_BG_PATH and os.path.exists(_HOSO_BG_PATH):
        avatar_uid = str(target_uid) if target_p else str(userId)
        avatar_local = _fetch_avatar_local(self, avatar_uid)
        tmp_fd, tmp_path = tempfile.mkstemp(suffix=".jpg")
        os.close(tmp_fd)
        _hoso_cancel = threading.Event()
        try:
            def _render_and_send_hoso():
                img_w, img_h = _draw_hoso_card_pillow(card_data, tmp_path, _HOSO_BG_PATH, avatar_path=avatar_local)
                if _hoso_cancel.is_set():
                    return False
                try:
                    self.sendLocalImage(tmp_path, threadId, type, width=img_w, height=img_h)
                except TypeError:
                    self.sendLocalImage(tmp_path, threadId, type)
                return True
            ok, ret = _run_with_timeout(_render_and_send_hoso, IMG_SEND_TIMEOUT, cancel_event=_hoso_cancel)
            if ok and ret:
                return
            if not ok:
                print(f"[TuTien] hoso_card_v2 treo/lỗi (timeout {IMG_SEND_TIMEOUT}s hoặc exception): {ret}")
        finally:
            try:
                os.remove(tmp_path)
            except Exception:
                pass
            if avatar_local:
                try:
                    os.remove(avatar_local)
                except Exception:
                    pass
    _cmd_chiso(self, data, userId, threadId, type, p, target_p=target_p, target_uid=target_uid)
def _derive_stats(view_p):
    realm_id = view_p.get("realm", 0)
    atk = view_p.get("atk", 10)
    def_ = view_p.get("def", 10)
    hp   = 40 + def_ * 8 + view_p.get("hp_equip_bonus", 0)
    spd  = 5 + realm_id + view_p.get("spd_equip_bonus", 0)
    luck = 50 + realm_id * 10
    if view_p.get("dao") == "lo":
        luck += 150
    crit = round(min(80.0, 5 + realm_id * 0.4), 1)
    dao_key = view_p.get("dao")
    for cp_id in view_p.get("cong_phap_hoc", []):
        cp = _cong_phap_by_id(cp_id)
        if not cp:
            continue
        bonus = _cong_phap_bonus(cp, dao_key)
        atk  += bonus.get("atk", 0)
        def_ += bonus.get("def", 0)
        hp   += bonus.get("hp", 0)
        spd  += bonus.get("spd", 0)
        luck += bonus.get("luck", 0)
        crit += bonus.get("crit", 0)
    ngo_tinh  = 20 + realm_id * 3 + len(view_p.get("cong_phap_hoc", [])) * 2
    the_chat  = 10 + realm_id * 2
    phu_duyen = 5 + realm_id
    hm_bonus = _huyet_mach_total_bonus(view_p)
    atk       += hm_bonus.get("atk", 0)
    def_      += hm_bonus.get("def", 0)
    hp        += hm_bonus.get("hp", 0)
    spd       += hm_bonus.get("spd", 0)
    luck      += hm_bonus.get("luck", 0)
    crit      += hm_bonus.get("crit", 0)
    the_chat  += hm_bonus.get("the_chat", 0)
    ngo_tinh  += hm_bonus.get("ngo_tinh", 0)
    phu_duyen += hm_bonus.get("phu_duyen", 0)
    km_bonus = _kinh_mach_total_bonus(view_p)
    atk       += km_bonus.get("atk", 0)
    def_      += km_bonus.get("def", 0)
    hp        += km_bonus.get("hp", 0)
    spd       += km_bonus.get("spd", 0)
    luck      += km_bonus.get("luck", 0)
    crit      += km_bonus.get("crit", 0)
    the_chat  += km_bonus.get("the_chat", 0)
    ngo_tinh  += km_bonus.get("ngo_tinh", 0)
    phu_duyen += km_bonus.get("phu_duyen", 0)
    tp_atk, tp_def = _tranphap_combat_bonus(view_p)
    atk += tp_atk
    def_ += tp_def
    bmpb_bonus = _bmpb_total_bonus(view_p)
    atk += bmpb_bonus.get("atk", 0)
    def_ += bmpb_bonus.get("def", 0)
    hp   += bmpb_bonus.get("hp", 0)
    spd  += bmpb_bonus.get("spd", 0)
    th_bonus = _thanhon_total_bonus(view_p)
    atk += th_bonus.get("atk", 0)
    def_ += th_bonus.get("def", 0)
    hp   += th_bonus.get("hp", 0)
    hp += the_chat * 5
    lctc_bonus = _linh_can_the_chat_bonus(view_p)
    atk       *= (1 + lctc_bonus.get("atk_p", 0))
    def_      *= (1 + lctc_bonus.get("def_p", 0))
    hp        *= (1 + lctc_bonus.get("hp_p", 0))
    spd       *= (1 + lctc_bonus.get("spd_p", 0))
    luck      += lctc_bonus.get("luck", 0)
    crit      += lctc_bonus.get("crit", 0)
    ngo_tinh  += lctc_bonus.get("ngo_tinh", 0)
    phu_duyen += lctc_bonus.get("phu_duyen", 0)
    realm_req_qi = REALMS[min(max(realm_id, 0), len(REALMS) - 1)]["required_qi"]
    hp += int(realm_req_qi * HP_QI_SCALE)
    lh = view_p.get("luanhoi")
    if lh:
        atk  *= (1 + lh.get("atk_p", 0)  * LUANHOI_PCT_PER_LEVEL / 100)
        def_ *= (1 + lh.get("def_p", 0)  * LUANHOI_PCT_PER_LEVEL / 100)
        hp   *= (1 + lh.get("hp_p", 0)   * LUANHOI_PCT_PER_LEVEL / 100)
        spd  *= (1 + lh.get("spd_p", 0)  * LUANHOI_PCT_PER_LEVEL / 100)
        luck += lh.get("luck_p", 0) * LUANHOI_LUCK_PER_LEVEL
        crit += lh.get("crit_p", 0) * LUANHOI_PCT_PER_LEVEL
    pt = view_p.get("phithang", 0)
    if pt:
        pt_mult = 1 + pt * PHITHANG_PCT_PER_ASC / 100
        atk *= pt_mult
        def_ *= pt_mult
        hp  *= pt_mult
        spd *= pt_mult
    ch_bonus = _cuonghoa_total_bonus(view_p)
    atk  *= (1 + ch_bonus.get("atk_p", 0))
    def_ *= (1 + ch_bonus.get("def_p", 0))
    hp   *= (1 + ch_bonus.get("hp_p", 0))
    spd  *= (1 + ch_bonus.get("spd_p", 0))
    ng_bonus = _ngoc_total_bonus(view_p)
    atk  *= (1 + ng_bonus.get("atk_p", 0))
    def_ *= (1 + ng_bonus.get("def_p", 0))
    hp   *= (1 + ng_bonus.get("hp_p", 0))
    spd  *= (1 + ng_bonus.get("spd_p", 0))
    luck += ng_bonus.get("luck", 0)
    crit += ng_bonus.get("crit", 0)
    crit = round(min(90.0, crit), 1)
    hp, atk, def_, spd = int(round(hp)), int(round(atk)), int(round(def_)), int(round(spd))
    ngo_tinh  = min(int(round(ngo_tinh)), NGO_TINH_CAP)
    phu_duyen = min(int(round(phu_duyen)), PHU_DUYEN_CAP)
    return hp, atk, def_, spd, luck, crit, ngo_tinh, the_chat, phu_duyen
def _luc_chien_tong(view_p, hp, atk, def_, spd):
    dihoa_bonus, _, _ = _dihoa_power_bonus(view_p)
    core = atk + def_ + int(hp * 0.05) + int(spd * 50)
    return int(core * (1 + dihoa_bonus))
def _hp_max(p):
    hp, *_ = _derive_stats(p)
    return max(1, int(hp))
def _hp_current(p):
    hp_max = _hp_max(p)
    cur = p.get("hp_current")
    if cur is None:
        cur = hp_max
    return max(0, min(int(cur), hp_max))
def _is_tu_tran(p):
    return bool(p.get("tu_tran", False)) or _hp_current(p) <= 0
def _is_injured(p):
    injury_until = p.get("injury_until", 0)
    return bool(injury_until) and int(time.time()) < injury_until
def _apply_hp_damage(p, pct_range):
    hp_max = _hp_max(p)
    cur    = _hp_current(p)
    pct    = random.uniform(*pct_range)
    dmg    = max(1, int(hp_max * pct))
    hp_after = max(0, cur - dmg)
    p["hp_current"] = hp_after
    moi_tu_tran = False
    if hp_after <= 0 and not p.get("tu_tran", False):
        p["tu_tran"] = True
        moi_tu_tran = True
    return dmg, hp_after, moi_tu_tran
def _heal_hp(p, amount, cure_tu_tran=False):
    hp_max = _hp_max(p)
    before = 0 if (cure_tu_tran and p.get("tu_tran")) else _hp_current(p)
    if cure_tu_tran:
        p["tu_tran"] = False
    hp_after = min(hp_max, before + max(0, int(amount)))
    p["hp_current"] = hp_after
    return hp_after - before, hp_after
def _tu_tran_guard_text():
    return "☠️ Ngươi đã Tử Trận! Phải dùng Đan Dược hồi Sinh Lực (VD: Hồi Sinh Đan) trước khi tiếp tục chiến đấu."
def _send_colored_no_reply(self, threadId, type, parts):
    text, style_json = _build_colored(parts)
    try:
        msg = Message(text=text)
        if style_json:
            msg.style = style_json
        self.sendMessage(msg, threadId, type)
    except Exception as e:
        print(f"[TuTien] _send_colored_no_reply lỗi: {e}")
        try:
            self.sendMessage(Message(text=text), threadId, type)
        except Exception as e2:
            print(f"[TuTien] _send_colored_no_reply lỗi cả fallback: {e2}")
_EQUIP_SLOT_ID_OVERRIDE = {
    "cd_8": "vukhi",
    "cd_9": "mu",
    "cd_10": "gangtay",
    "cd_11": "giay",
}
def _equip_slot_key(item):
    _id = item.get("id")
    if _id in _EQUIP_SLOT_ID_OVERRIDE:
        return _EQUIP_SLOT_ID_OVERRIDE[_id]
    name = item.get("name", "")
    if "Kiếm" in name or "Đao" in name or "Thương" in name or "Búa" in name or "Trượng" in name or "Kích" in name or "Châm" in name or "Bút" in name:
        return "vukhi"
    if "Giáp" in name or "Bào" in name or "Khải" in name:
        return "giap"
    if "Nhẫn" in name or "Vòng" in name:
        return "vongco"
    if "Mũ" in name or "Nón" in name or "Miện" in name:
        return "mu"
    if "Găng" in name:
        return "gangtay"
    if "Giày" in name or "Hài" in name or "Ủng" in name:
        return "giay"
    return "phapbao"
_EQUIP_SLOT_LABEL = {
    "vukhi": "Vũ Khí", "giap": "Giáp Phục", "vongco": "Vòng Cổ",
    "mu": "Mũ", "gangtay": "Găng Tay", "giay": "Giày", "phapbao": "Pháp Bảo",
}
def _apply_equip_bonus(p, item, sign=1):
    p["atk"] = max(10, p.get("atk", 10) + sign * item.get("atk_bonus", 0))
    p["def"] = max(10, p.get("def", 10) + sign * item.get("def_bonus", 0))
    p["hp_equip_bonus"]           = max(0, p.get("hp_equip_bonus", 0)           + sign * item.get("hp_bonus", 0))
    p["spd_equip_bonus"]          = max(0, p.get("spd_equip_bonus", 0)          + sign * item.get("speed_bonus", 0))
    p["crit_pct_equip"]           = max(0, p.get("crit_pct_equip", 0)           + sign * item.get("crit_bonus_pct", 0))
    p["lifesteal_pct_equip"]      = max(0, p.get("lifesteal_pct_equip", 0)      + sign * item.get("lifesteal_pct", 0))
    p["dmg_reduction_pct_equip"]  = max(0, p.get("dmg_reduction_pct_equip", 0)  + sign * item.get("dmg_reduction_pct", 0))
    p["reflect_pct_equip"]        = max(0, p.get("reflect_pct_equip", 0)        + sign * item.get("reflect_pct", 0))
    p["dodge_pct_equip"]          = max(0, p.get("dodge_pct_equip", 0)          + sign * item.get("dodge_bonus_pct", 0))
    p["armor_pierce_pct_equip"]   = max(0, p.get("armor_pierce_pct_equip", 0)   + sign * item.get("armor_pierce_pct", 0))
    p["crit_resist_pct_equip"]    = max(0, p.get("crit_resist_pct_equip", 0)    + sign * item.get("crit_resist_pct", 0))
    p["accuracy_pct_equip"]       = max(0, p.get("accuracy_pct_equip", 0)       + sign * item.get("accuracy_bonus_pct", 0))
    p["luck_equip"]               = max(0, p.get("luck_equip", 0)               + sign * item.get("luck_bonus", 0))
def _equip_stat_tags(item):
    tags = []
    if item.get("atk_bonus"):          tags.append(f"⚔️+{_format_vn(item['atk_bonus'])}")
    if item.get("hp_bonus"):
        v = item["hp_bonus"]; tags.append(f"❤️{'+' if v>=0 else ''}{_format_vn(v)}")
    if item.get("def_bonus"):          tags.append(f"🛡️+{_format_vn(item['def_bonus'])}")
    if item.get("speed_bonus"):        tags.append(f"⚡+{_format_vn(item['speed_bonus'])}")
    if item.get("crit_bonus_pct"):     tags.append(f"💥+{item['crit_bonus_pct']}%")
    if item.get("lifesteal_pct"):      tags.append(f"🩸+{item['lifesteal_pct']}%")
    if item.get("dmg_reduction_pct"):  tags.append(f"✨-{item['dmg_reduction_pct']}%dmg")
    if item.get("reflect_pct"):        tags.append(f"💢+{item['reflect_pct']}%phản")
    if item.get("dodge_bonus_pct"):    tags.append(f"👁+{item['dodge_bonus_pct']}%né")
    if item.get("armor_pierce_pct"):   tags.append(f"🗡️+{item['armor_pierce_pct']}%xuyên")
    if item.get("crit_resist_pct"):    tags.append(f"🛡️+{item['crit_resist_pct']}%khángbạo")
    if item.get("accuracy_bonus_pct"): tags.append(f"🎯+{item['accuracy_bonus_pct']}%")
    if item.get("luck_bonus"):         tags.append(f"🍀+{_format_vn(item['luck_bonus'])}")
    return tags
def _equip_slot_simple(view_p):
    slots = {"Vũ Khí": None, "Giáp Phục": None, "Pháp Bảo": None}
    for eq_id in view_p.get("equipment", []):
        item = _item_by_id(eq_id)
        if not item:
            continue
        slot_key = _equip_slot_key(item)
        label = _EQUIP_SLOT_LABEL[slot_key]
        if label not in slots:
            continue
        slots[label] = item["name"]
    return slots
def _equip_slot_text(view_p):
    slots = {"Vũ Khí": None, "Giáp Phục": None, "Pháp Bảo": None, "Mũ": None, "Vòng Cổ": None, "Găng Tay": None, "Giày": None}
    ch_state = view_p.get("cuonghoa", {})
    kham_state = view_p.get("ngoc_kham", {})
    for eq_id in view_p.get("equipment", []):
        item = _item_by_id(eq_id)
        if not item:
            continue
        slot_key = _equip_slot_key(item)
        label = _EQUIP_SLOT_LABEL[slot_key]
        text = f"{item['emoji']} {item['name']}"
        lvl = ch_state.get(slot_key, 0)
        if lvl > 0:
            text += f" (+{lvl})"
        gems = kham_state.get(slot_key, [])
        sockets = _cuonghoa_sockets(lvl)
        socket_icons = "".join(NGOC_TYPES[g]["emoji"] for g in gems if g in NGOC_TYPES)
        socket_icons += "⬜" * max(0, sockets - len(gems))
        if socket_icons:
            text += f" [{socket_icons}]"
        slots[label] = text
    return slots
HOSO_BG_DIR = "backgrounds"
HOSO_DAO_THEME = {
    "ma":    {"center": (46, 8, 14),   "edge": (5, 3, 6),    "body": (8, 4, 6),    "glow": (200, 20, 30),  "eye": (255, 40, 30)},
    "chinh": {"center": (10, 22, 44),  "edge": (3, 4, 8),    "body": (10, 14, 22), "glow": (255, 190, 60), "eye": (255, 220, 120)},
    "nho":   {"center": (6, 30, 26),   "edge": (3, 8, 8),    "body": (6, 16, 14),  "glow": (60, 210, 170), "eye": (140, 255, 220)},
    "quy":   {"center": (26, 8, 40),   "edge": (5, 3, 8),    "body": (10, 5, 16),  "glow": (150, 60, 220), "eye": (200, 140, 255)},
    "yeu":   {"center": (10, 34, 12),  "edge": (4, 8, 4),    "body": (8, 18, 8),   "glow": (110, 210, 60), "eye": (220, 255, 140)},
    "lo":    {"center": (40, 16, 30),  "edge": (8, 4, 8),    "body": (18, 8, 14),  "glow": (255, 120, 170),"eye": (255, 200, 220)},
}
HOSO_FONT_DIR_CANDIDATES = [
    "assets/font/Canva",
    "assets/font/TuTien",
]
def _hoso_font_path(name):
    for d in HOSO_FONT_DIR_CANDIDATES:
        path = f"{d}/{name}"
        if os.path.exists(path):
            return path
    return None
_HOSO_FONT_CACHE = {}
def _hoso_font(name, size, fallback_bold=True):
    key = (name, size)
    if key in _HOSO_FONT_CACHE:
        return _HOSO_FONT_CACHE[key]
    from PIL import ImageFont as _ImgFont
    path = _hoso_font_path(name)
    candidates = [path] if path else []
    candidates += [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if fallback_bold else
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        _FONT_PATH if os.path.exists(_FONT_PATH) else None,
        "/system/fonts/Roboto-Bold.ttf",
    ]
    f = None
    for c in candidates:
        if not c:
            continue
        try:
            f = _ImgFont.truetype(c, size)
            break
        except Exception:
            continue
    if f is None:
        try:
            f = _ImgFont.load_default(size=size)
        except TypeError:
            f = _ImgFont.load_default()
    _HOSO_FONT_CACHE[key] = f
    return f
def _hoso_text_wh(draw, txt, f):
    b = draw.textbbox((0, 0), txt, font=f)
    return b[2] - b[0], b[3] - b[1]
def _hoso_glow_text(base_img, xy, txt, f, fill, glow_color, blur=8, glow_alpha=200, center=False, shimmer=True):
    from PIL import Image as _Img, ImageDraw as _ImgDraw, ImageFilter as _ImgFilter
    d0 = _ImgDraw.Draw(base_img)
    x, y = xy
    if center:
        w, _h = _hoso_text_wh(d0, txt, f)
        x = x - w / 2
    outer = _Img.new("RGBA", base_img.size, (0, 0, 0, 0))
    _ImgDraw.Draw(outer).text((x, y), txt, font=f, fill=(*glow_color, min(255, int(glow_alpha * 0.85))))
    outer = outer.filter(_ImgFilter.GaussianBlur(blur * 2.4))
    base_img.alpha_composite(outer)
    mid = _Img.new("RGBA", base_img.size, (0, 0, 0, 0))
    _ImgDraw.Draw(mid).text((x, y), txt, font=f, fill=(*glow_color, min(255, int(glow_alpha * 1.25))))
    mid = mid.filter(_ImgFilter.GaussianBlur(max(1.0, blur * 0.55)))
    base_img.alpha_composite(mid)
    core_fill = tuple(min(255, int(c * 1.12)) for c in fill[:3]) + (fill[3] if len(fill) > 3 else 255,)
    d0.text((x, y), txt, font=f, fill=core_fill)
    if shimmer:
        tw, th = _hoso_text_wh(d0, txt, f)
        if tw > 0 and th > 0:
            glyph_layer = _Img.new("RGBA", base_img.size, (0, 0, 0, 0))
            _ImgDraw.Draw(glyph_layer).text((x, y), txt, font=f, fill=(255, 255, 255, 255))
            glyph_alpha = glyph_layer.split()[3]
            band_mask = _Img.new("L", base_img.size, 0)
            bmd = _ImgDraw.Draw(band_mask)
            band_y0 = y + th * 0.22
            band_y1 = y + th * 0.52
            bmd.rectangle([x - 6, band_y0, x + tw + 6, band_y1], fill=190)
            band_mask = band_mask.filter(_ImgFilter.GaussianBlur(max(2, th * 0.12)))
            from PIL import ImageChops as _Chops
            shine_alpha = _Chops.multiply(glyph_alpha, band_mask)
            shine = _Img.new("RGBA", base_img.size, (255, 255, 255, 0))
            shine.putalpha(shine_alpha)
            base_img.alpha_composite(shine)
    return x
_NOTO_EMOJI_PATH = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
_HOSO_EMOJI_CACHE = {}
def _hoso_emoji_icon(emoji, px):
    key = (emoji, px)
    if key in _HOSO_EMOJI_CACHE:
        return _HOSO_EMOJI_CACHE[key]
    from PIL import Image as _Img, ImageDraw as _ImgDraw, ImageFont as _ImgFont
    icon = None
    if os.path.exists(_NOTO_EMOJI_PATH):
        try:
            f = _ImgFont.truetype(_NOTO_EMOJI_PATH, 109)
            tmp = _Img.new("RGBA", (140, 140), (0, 0, 0, 0))
            _ImgDraw.Draw(tmp).text((4, 4), emoji, font=f, embedded_color=True)
            bbox = tmp.getbbox()
            if bbox:
                tmp = tmp.crop(bbox)
                icon = tmp.resize((px, int(px * tmp.height / tmp.width)), _Img.LANCZOS)
        except Exception:
            icon = None
    _HOSO_EMOJI_CACHE[key] = icon
    return icon
def _hoso_icon_text(base_img, draw, xy, icon_emoji, txt, f, fill, icon_px, gap=8, center=False):
    icon_img = _hoso_emoji_icon(icon_emoji, icon_px)
    tw, th = _hoso_text_wh(draw, txt, f)
    icon_w = icon_img.width if icon_img else icon_px
    total_w = icon_w + gap + tw
    x, y = xy
    if center:
        x = x - total_w / 2
    if icon_img:
        base_img.paste(icon_img, (int(x), int(y - (icon_img.height - th) / 2)), icon_img)
    else:
        draw.text((x, y), icon_emoji, font=f, fill=fill)
    draw.text((x + icon_w + gap, y), txt, font=f, fill=fill)
    return x
def _hoso_bg_path(dao_key):
    os.makedirs(HOSO_BG_DIR, exist_ok=True)
    own_path = f"{HOSO_BG_DIR}/{dao_key}.jpg"
    if not os.path.exists(own_path):
        theme = HOSO_DAO_THEME.get(dao_key, HOSO_DAO_THEME["ma"])
        _generate_dao_bg(own_path, theme, seed=dao_key)
    return own_path
def _generate_dao_bg(out_path, theme, seed="ma", w=800, h=1240):
    import random as _random
    from PIL import Image as _Img, ImageDraw as _ImgDraw, ImageFilter as _ImgFilter
    def _radial(w, h, center, edge, cx=0.5, cy=0.38, power=1.6):
        try:
            import numpy as np
            yy, xx = np.mgrid[0:h, 0:w]
            cxp, cyp = w*cx, h*cy
            maxd = (max(cxp, w-cxp)**2 + (max(cyp, h-cyp)*1.05)**2) ** 0.5
            dist = (((xx-cxp)**2 + ((yy-cyp)*1.05)**2) ** 0.5) / maxd
            t = np.clip(dist, 0, 1) ** power
            t = t[..., None]
            arr = (np.array(center) * (1-t) + np.array(edge) * t).astype("uint8")
            return _Img.fromarray(arr, "RGB")
        except ImportError:
            sw, sh = max(1, w//6), max(1, h//6)
            small = _Img.new("RGB", (sw, sh))
            px = small.load()
            cxp, cyp = sw*cx, sh*cy
            maxd = (max(cxp, sw-cxp)**2 + (max(cyp, sh-cyp)*1.05)**2) ** 0.5 or 1
            for yy in range(sh):
                for xx in range(sw):
                    d = ((xx-cxp)**2 + ((yy-cyp)*1.05)**2) ** 0.5 / maxd
                    t = min(1.0, d) ** power
                    px[xx, yy] = tuple(int(center[i]*(1-t)+edge[i]*t) for i in range(3))
            return small.resize((w, h), _Img.LANCZOS)
    seed_int = int(hashlib.md5(str(seed).encode("utf-8")).hexdigest(), 16) % (2**31)
    rng = _random.Random(seed_int)
    body_col = theme["body"]
    glow_col = theme["glow"]
    eye_col  = theme["eye"]
    rim_col  = tuple(min(255, int(c*1.05)) for c in glow_col)
    bg = _radial(w, h, theme["center"], theme["edge"]).convert("RGBA")
    smoke = _Img.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = _ImgDraw.Draw(smoke)
    for _ in range(14):
        r = rng.randint(int(w*0.15), int(w*0.38))
        x, y = rng.randint(0, w), rng.randint(0, h)
        a = rng.randint(10, 26)
        col = rng.choice([(*glow_col[:3], a), (*[c//2 for c in body_col], a)])
        sd.ellipse([x-r, y-r, x+r, y+r], fill=col)
    bg = _Img.alpha_composite(bg, smoke.filter(_ImgFilter.GaussianBlur(60)))
    dragon = _Img.new("RGBA", (w, h), (0, 0, 0, 0))
    dd = _ImgDraw.Draw(dragon)
    def spine(t):
        x = w*0.15 + t*w*0.7 + math.sin(t*7.2)*w*0.11
        y = h*0.92 - t*h*0.8 + math.sin(t*4.0+1)*h*0.05
        return x, y
    N = 260
    pts = [spine(i/N) for i in range(N+1)]
    for i in range(N):
        t = i/N
        x0, y0 = pts[i]
        x1, y1 = pts[i+1]
        width = w*0.042 * (0.35+0.65*math.sin(t*math.pi)) * (1-0.25*t)
        dd.line([x0, y0, x1, y1], fill=(*body_col, 235), width=int(width))
        dd.ellipse([x0-width/2, y0-width/2, x0+width/2, y0+width/2], fill=(*body_col, 235))
    for i in range(0, N, 9):
        t = i/N
        x, y = pts[i]
        width = w*0.042 * (0.35+0.65*math.sin(t*math.pi)) * (1-0.25*t)
        nx, ny = pts[min(i+1, N)][0]-x, pts[min(i+1, N)][1]-y
        norm = math.hypot(nx, ny) or 1
        nx, ny = -ny/norm, nx/norm
        spike_len = width*1.1 + 10
        bx, by = x-nx*width*0.3, y-ny*width*0.3
        tipx, tipy = x-nx*(width*0.3+spike_len), y-ny*(width*0.3+spike_len)
        dark_body = tuple(min(255, c+40) for c in body_col)
        dd.polygon([(x-nx*width*0.1, y-ny*width*0.1), (tipx, tipy), (bx, by)], fill=(*dark_body, 230))
    hx, hy = pts[-1]
    dd.polygon([
        (hx-26, hy-6), (hx+60, hy-34), (hx+92, hy-6),
        (hx+60, hy+26), (hx-4, hy+22)
    ], fill=(*body_col, 235))
    horn_col = tuple(min(255, c+40) for c in body_col)
    dd.polygon([(hx+20, hy-24), (hx+34, hy-70), (hx+40, hy-22)], fill=(*horn_col, 230))
    dd.polygon([(hx+40, hy-16), (hx+58, hy-58), (hx+58, hy-14)], fill=(*horn_col, 230))
    dd.polygon([(hx+55, hy+18), (hx+85, hy+4), (hx+80, hy+22)], fill=(*[max(0,c-5) for c in body_col], 235))
    eye_x, eye_y = hx+40, hy-6
    glow = _Img.new("RGBA", (w, h), (0, 0, 0, 0))
    _ImgDraw.Draw(glow).ellipse([eye_x-16, eye_y-16, eye_x+16, eye_y+16], fill=(*glow_col, 255))
    dragon = _Img.alpha_composite(dragon, glow.filter(_ImgFilter.GaussianBlur(14)))
    _ImgDraw.Draw(dragon).ellipse([eye_x-5, eye_y-5, eye_x+5, eye_y+5], fill=(*eye_col, 255))
    rim = _Img.new("RGBA", (w, h), (0, 0, 0, 0))
    rd = _ImgDraw.Draw(rim)
    for i in range(N):
        t = i/N
        x, y = pts[i]
        width = w*0.042 * (0.35+0.65*math.sin(t*math.pi)) * (1-0.25*t)
        rd.ellipse([x-width/2-2, y-width/2-2, x+3, y+3], outline=(*rim_col, 90), width=3)
    dragon = _Img.alpha_composite(dragon, rim.filter(_ImgFilter.GaussianBlur(3)))
    halo_mask = dragon.split()[3].filter(_ImgFilter.GaussianBlur(40))
    halo_img = _Img.new("RGBA", (w, h), (0, 0, 0, 0))
    halo_img.paste(_Img.new("RGBA", (w, h), (*glow_col, 140)), (0, 0), halo_mask)
    bg = _Img.alpha_composite(bg, halo_img)
    bg = _Img.alpha_composite(bg, dragon)
    sparkle = _Img.new("RGBA", (w, h), (0, 0, 0, 0))
    sp = _ImgDraw.Draw(sparkle)
    for _ in range(160):
        x, y = rng.randint(0, w), rng.randint(0, h)
        r = rng.uniform(0.6, 2.6)
        a = rng.randint(80, 220)
        col = rng.choice([(255, 255, 255, a), (*eye_col, a), (*glow_col, a)])
        sp.ellipse([x-r, y-r, x+r, y+r], fill=col)
    bg = _Img.alpha_composite(bg, sparkle.filter(_ImgFilter.GaussianBlur(1.2)))
    bg = _Img.alpha_composite(bg, sparkle)
    vg = _radial(w, h, (0, 0, 0), (255, 255, 255), power=2.2).convert("L")
    dark = _Img.new("RGBA", (w, h), (0, 0, 0, 160))
    bg = _Img.composite(_Img.alpha_composite(bg, dark), bg, vg.point(lambda v: 255-v))
    bg.convert("RGB").save(out_path, quality=92)
    return out_path
def _hoso_rounded(d, box, radius, fill=None, outline=None, width=2):
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)
def _draw_ho_so_card(view_p, realm, dao_key, dao_name, stats_rows, progress_cur, progress_max,
                      status_text, the_luc_show, the_luc_max, out_path, w=800, h=1240):
    from PIL import Image as _Img, ImageDraw as _ImgDraw
    bg_path = _hoso_bg_path(dao_key)
    with _Img.open(bg_path) as src:
        bg = _cover_resize(src.convert("RGB"), w, h)
    img = bg.convert("RGBA")
    draw = _ImgDraw.Draw(img, "RGBA")
    f_title  = _hoso_font("BricolageGrotesque-Bold.ttf", int(h*0.05))
    f_name   = _hoso_font("Outfit-Bold.ttf", int(h*0.027))
    f_sub    = _hoso_font("Outfit-Bold.ttf", int(h*0.018))
    f_label  = _hoso_font("Outfit-Bold.ttf", int(h*0.0135))
    f_value  = _hoso_font("Outfit-Bold.ttf", int(h*0.021))
    f_section= _hoso_font("Outfit-Bold.ttf", int(h*0.0165))
    f_bar    = _hoso_font("Outfit-Bold.ttf", int(h*0.0145))
    f_status = _hoso_font("Outfit-Bold.ttf", int(h*0.0245))
    f_small  = _hoso_font("Outfit-Regular.ttf", int(h*0.0135))
    title = "HỒ SƠ"
    _hoso_glow_text(img, (w/2, h*0.036), title, f_title, (255, 235, 210, 255), (255, 40, 30),
                     blur=int(h*0.008), glow_alpha=220, center=True)
    draw = _ImgDraw.Draw(img, "RGBA")
    pad = int(w*0.032)
    csz = int(w*0.045)
    ccol = (210, 60, 50, 220)
    draw.line([pad, pad, pad, pad+csz], fill=ccol, width=4)
    draw.line([pad, pad, pad+csz, pad], fill=ccol, width=4)
    draw.line([w-pad, pad, w-pad, pad+csz], fill=ccol, width=4)
    draw.line([w-pad, pad, w-pad-csz, pad], fill=ccol, width=4)
    draw.line([pad, h-pad, pad, h-pad-csz], fill=ccol, width=4)
    draw.line([pad, h-pad, pad+csz, h-pad], fill=ccol, width=4)
    draw.line([w-pad, h-pad, w-pad, h-pad-csz], fill=ccol, width=4)
    draw.line([w-pad, h-pad, w-pad-csz, h-pad], fill=ccol, width=4)
    ac_x, ac_y, ac_r = int(w*0.1875), int(h*0.169), int(w*0.115)
    n_dash = 28
    for i in range(n_dash):
        a0 = (i/n_dash)*360
        a1 = a0 + (360/n_dash)*0.55
        draw.arc([ac_x-ac_r-14, ac_y-ac_r-14, ac_x+ac_r+14, ac_y+ac_r+14], a0, a1, fill=(220, 60, 55, 230), width=3)
    draw.ellipse([ac_x-ac_r, ac_y-ac_r, ac_x+ac_r, ac_y+ac_r], fill=(225, 228, 232, 255))
    draw.ellipse([ac_x-ac_r*0.33, ac_y-ac_r*0.46, ac_x+ac_r*0.33, ac_y+ac_r*0.2], fill=(190, 193, 200, 255))
    draw.ellipse([ac_x-ac_r*0.57, ac_y+ac_r*0.37, ac_x+ac_r*0.57, ac_y+ac_r*1.42], fill=(190, 193, 200, 255))
    name_x = int(w*0.3375)
    display_name = (view_p.get("name") or "Đạo hữu")[:22]
    _hoso_glow_text(img, (name_x, h*0.135), display_name, f_name, (255, 255, 255, 255), (200, 200, 200),
                     blur=3, glow_alpha=60)
    draw = _ImgDraw.Draw(img, "RGBA")
    realm_label = "Cảnh Giới: "
    draw.text((name_x, h*0.172), realm_label, font=f_sub, fill=(235, 235, 240, 255))
    lw, _ = _hoso_text_wh(draw, realm_label, f_sub)
    _hoso_glow_text(img, (name_x+lw, h*0.172), realm, f_sub, (255, 90, 140, 255), (255, 60, 120), blur=5, glow_alpha=140)
    draw = _ImgDraw.Draw(img, "RGBA")
    dao_label = "Đạo Tầm: "
    draw.text((name_x, h*0.2), dao_label, font=f_sub, fill=(220, 220, 225, 220))
    lw2, _ = _hoso_text_wh(draw, dao_label, f_sub)
    dao_col = (255, 50, 45) if dao_key == "ma" else (255, 200, 60)
    _hoso_glow_text(img, (name_x+lw2, h*0.2), dao_name, f_sub, (*dao_col, 255), dao_col, blur=6, glow_alpha=180)
    draw = _ImgDraw.Draw(img, "RGBA")
    panel_top = int(h*0.266)
    panel_bottom = int(h*0.613)
    _hoso_rounded(draw, [w*0.05, panel_top, w*0.95, panel_bottom], 22, fill=(10, 8, 10, 150), outline=(150, 40, 40, 180), width=2)
    col_w = (w*0.9 - 24) / 2
    row_h = (panel_bottom - panel_top - 32) / 3
    for i, (icon, label, val, col) in enumerate(stats_rows):
        r, c = divmod(i, 2)
        bx0 = w*0.05 + 12 + c*(col_w) + (0 if c == 0 else 12)
        bx1 = bx0 + col_w - 12
        by0 = panel_top + 16 + r*row_h
        by1 = by0 + row_h - 14
        _hoso_rounded(draw, [bx0, by0, bx1, by1], 14, fill=(20, 16, 18, 190))
        lw3, _ = _hoso_text_wh(draw, label, f_label)
        draw.text((bx0+(bx1-bx0)/2-lw3/2, by0+row_h*0.16), label, font=f_label, fill=(225, 175, 60, 255))
        vf = f_value
        vw, _ = _hoso_text_wh(draw, val, vf)
        if vw > (bx1-bx0-24):
            vf = _hoso_font("Outfit-Bold.ttf", int(f_value.size*0.72))
        _hoso_glow_text(img, (bx0+(bx1-bx0)/2, by0+row_h*0.42), val, vf, (*col, 255), col, blur=4, glow_alpha=130, center=True)
        draw = _ImgDraw.Draw(img, "RGBA")
    pp_top = int(h*0.645)
    pp_bottom = h - pad
    _hoso_rounded(draw, [w*0.05, pp_top, w*0.95, pp_bottom], 22, fill=(8, 6, 8, 165), outline=(150, 40, 40, 170), width=2)
    t_title = "TIẾN ĐỘ ĐỘT PHÁ"
    tw, _ = _hoso_text_wh(draw, t_title, f_section)
    draw.text(((w-tw)/2, pp_top+h*0.021), t_title, font=f_section, fill=(230, 225, 225, 255))
    bar_x0, bar_x1 = w*0.1, w*0.9
    bar_y0, bar_y1 = pp_top+h*0.063, pp_top+h*0.09
    prog = 0.0 if progress_max <= 0 else min(1.0, progress_cur/progress_max)
    _hoso_rounded(draw, [bar_x0, bar_y0, bar_x1, bar_y1], int((bar_y1-bar_y0)/2), fill=(35, 20, 20, 255))
    fill_w = max(1, int((bar_x1-bar_x0)*prog))
    grad = _Img.new("RGBA", (fill_w, int(bar_y1-bar_y0)), (0, 0, 0, 0))
    gd = _ImgDraw.Draw(grad)
    for xx in range(fill_w):
        tt = xx/max(1, fill_w)
        col = tuple(int(a+(b-a)*tt) for a, b in zip((40, 210, 140), (110, 255, 210)))
        gd.line([xx, 0, xx, grad.height], fill=(*col, 255))
    mask = _Img.new("L", grad.size, 0)
    _ImgDraw.Draw(mask).rounded_rectangle([0, 0, grad.width, grad.height], radius=int(grad.height/2), fill=255)
    img.paste(grad, (int(bar_x0), int(bar_y0)), mask)
    draw = _ImgDraw.Draw(img, "RGBA")
    bar_label = f"{_format_num(progress_cur)} / {_format_num(progress_max)}"
    bw, _ = _hoso_text_wh(draw, bar_label, f_bar)
    draw.text(((bar_x0+bar_x1)/2-bw/2, (bar_y0+bar_y1)/2-f_bar.size*0.42), bar_label, font=f_bar, fill=(255, 255, 255, 255))
    status_label = "TRẠNG THÁI HIỆN TẠI"
    slw, _ = _hoso_text_wh(draw, status_label, f_small)
    draw.text(((w-slw)/2, pp_top+h*0.122), status_label, font=f_small, fill=(210, 210, 215, 220))
    _, _, status_word = status_text.partition(" ")
    s_y = pp_top+h*0.148
    _hoso_glow_text(img, (w/2, s_y), status_word, f_status,
                     (235, 235, 240, 255), (200, 200, 210), blur=5, glow_alpha=110, center=True)
    draw = _ImgDraw.Draw(img, "RGBA")
    tl_txt = f"Thể Lực: {the_luc_show} / {the_luc_max}"
    tlw, _ = _hoso_text_wh(draw, tl_txt, f_small)
    draw.text((w/2-tlw/2, pp_top+h*0.186), tl_txt, font=f_small, fill=(120, 235, 150, 255))
    img.convert("RGB").save(out_path, quality=93)
    return w, h
def _draw_ho_so_card_js(card_data, out_path, w=800, h=1240):
    tmp_json = tempfile.mktemp(suffix=".json")
    with open(tmp_json, "w", encoding="utf-8") as f:
        json.dump(card_data, f, ensure_ascii=False)
    try:
        res = subprocess.run(
            ["node", HOSO_CARD_JS, tmp_json, out_path, str(w), str(h)],
            capture_output=True, text=True, timeout=15
        )
        if res.returncode != 0:
            raise RuntimeError(res.stderr.strip() or "node lỗi")
        info = json.loads(res.stdout.strip().splitlines()[-1])
        return info["width"], info["height"]
    finally:
        try:
            os.remove(tmp_json)
        except Exception:
            pass
def _cmd_chiso(self, data, userId, threadId, type, p, target_p=None, target_uid=None):
    view_p = target_p if target_p else p
    changed = _ensure_linh_can_the_chat(view_p)
    changed = _ensure_huyet_mach(view_p) or changed
    if changed:
        _save_player(str(target_uid) if target_p else str(userId), view_p)
    realm  = _get_realm(view_p.get("realm", 0), view_p.get("dao"))
    hp, atk, def_, spd, luck, crit, ngo_tinh, the_chat, phu_duyen = _derive_stats(view_p)
    slots  = _equip_slot_text(view_p)
    bang_text = view_p.get("bang") or "Không"
    n_cp = len(view_p.get("cong_phap_hoc", []))
    hm_state = view_p.get("huyet_mach", {})
    n_hm_opened = sum(1 for lvl in hm_state.values() if lvl > 0)
    n_hm_total  = len(HUYET_MACH_DATA.get(view_p.get("dao"), []))
    hm_cur_item = _huyet_mach_by_id(next(iter(hm_state), None))
    hm_full = f"{hm_cur_item['emoji']} {hm_cur_item['name']}" if hm_cur_item else "Chưa Có"
    injury_until = view_p.get("injury_until", 0)
    now = int(time.time())
    is_dead = _is_tu_tran(view_p)
    hp_cur  = _hp_current(view_p)
    if is_dead:
        status_line = "☠️ Tử Trận"
    elif injury_until and now < injury_until:
        remain_min = max(1, (injury_until - now + 59) // 60)
        status_line = f"⚠️ Trọng Thương (Còn {remain_min}p)"
    else:
        status_line = "✅ Khỏe Mạnh"
    the_luc_show = _display_the_luc(view_p)
    linh_can_item  = _linh_can_by_id(view_p.get("linh_can_id"))
    the_chat_item  = _the_chat_by_id(view_p.get("the_chat_id"))
    linh_can_full  = f"{linh_can_item['emoji']} {linh_can_item['name']} ({linh_can_item['rarity']})" if linh_can_item else "Chưa Khai Mở"
    the_chat_full  = f"{the_chat_item['emoji']} {the_chat_item['name']} ({the_chat_item['rarity']})" if the_chat_item else "Chưa Khai Mở"
    pt = view_p.get("phithang", 0)
    hieu_ung_line = ""
    if pt:
        pct = pt * PHITHANG_PCT_PER_ASC
        denom = 100 + pct
        c_atk = int(atk * pct / denom)
        c_def = int(def_ * pct / denom)
        c_hp  = int(hp * pct / denom)
        c_spd = int(spd * pct / denom)
        hieu_ung_line = (
            f"🔥 Hiệu ứng: ATK +{pct:g}% ({_format_num(c_atk)}p), "
            f"DEF +{pct:g}% ({_format_num(c_def)}p), "
            f"HP +{pct:g}% ({_format_num(c_hp)}p), "
            f"SPD +{pct:g}% ({_format_num(c_spd)}p)\n"
        )
    luc_chien = _luc_chien_tong(view_p, hp, atk, def_, spd)
    status_color = COLOR_RED if is_dead else (COLOR_YELLOW if (injury_until and now < injury_until) else COLOR_GREEN)
    parts = [
        ("📊 CHỈ SỐ TIÊN NHÂN 📊\n", COLOR_ORANGE),
        ("👤 Đạo hữu: ", None), (f"{view_p['name']}\n", COLOR_YELLOW),
        ("🗺️ Cảnh giới: ", None), (f"{_realm_name_with_tang(realm, view_p.get('tang', 1))}\n", COLOR_RED),
        ("🏙️ Tình Trạng: ", None), (f"{status_line}\n", status_color),
    ]
    if hieu_ung_line:
        parts.append((hieu_ung_line, COLOR_GREEN))
    parts += [
        ("🏮 Tông Môn: ", None), (f"{bang_text}\n", None),
        ("🔋 Thể Lực: ", None), (f"{the_luc_show}/{BICANH_THELUC_MAX}\n", COLOR_GREEN),
    ]
    parts += [
        ("\n💰 TÀI SẢN:\n", COLOR_ORANGE),
        ("👑 Cực Phẩm LT: ", None), (f"{_format_num(view_p.get('stones_high', 0))}\n", COLOR_RED),
        ("💎 Trung Phẩm LT: ", None), (f"{_format_num(view_p.get('stones_mid', 0))}\n", COLOR_YELLOW),
        ("💰 Hạ Phẩm LT: ", None), (f"{_format_num(view_p.get('stones', 0))}\n", COLOR_ORANGE),
        ("🗡️ Lực Chiến Tổng: ", None), (f"{_format_num(luc_chien)}\n", COLOR_RED),
        ("⚔️ Sức Mạnh (ATK): ", None), (f"{_format_num(atk)}\n", COLOR_RED),
        ("🛡️ Phòng Thủ (DEF): ", None), (f"{_format_num(def_)}\n", COLOR_GREEN),
        ("❤️ Sinh Lực (HP): ", None), (f"{_format_num(hp_cur)}/{_format_num(hp)}\n", COLOR_GREEN),
        ("⚡ Tốc Độ (SPD): ", None), (f"{_format_num(spd)}\n", COLOR_YELLOW),
        ("🍀 Vận Khí (LUCK): ", None), (f"{luck}\n", COLOR_GREEN),
        ("💥 Bạo Kích (CRIT): ", None), (f"{crit}%\n", COLOR_RED),
        ("🔮 Linh Căn: ", None), (f"{linh_can_full}\n", COLOR_YELLOW),
        ("🧬 Thể Chất: ", None), (f"{the_chat_full}\n", COLOR_YELLOW),
        ("🧠 Ngộ Tính: ", None), (f"{ngo_tinh}\n", None),
        ("💪 Thể Chất (số): ", None), (f"{the_chat}\n", None),
        ("🎋 Phú Duyên: ", None), (f"{phu_duyen}\n", None),
        ("📖 Công Pháp Đã Học: ", None), (f"{n_cp}\n", None),
        ("🩸 Huyết Mạch: ", None), (f"{hm_full}", "b"), (f" ({n_hm_opened}/{n_hm_total or 3})\n\n", None),
        ("🛡️ TRANG BỊ:\n", COLOR_ORANGE),
        ("⚔️ Vũ Khí: ", None), (f"{slots['Vũ Khí'] or 'Không'}\n", COLOR_YELLOW if slots['Vũ Khí'] else None),
        ("🛡️ Giáp Phục: ", None), (f"{slots['Giáp Phục'] or 'Không'}\n", COLOR_YELLOW if slots['Giáp Phục'] else None),
        ("🔮 Pháp Bảo: ", None), (f"{slots['Pháp Bảo'] or 'Không'}\n", COLOR_YELLOW if slots['Pháp Bảo'] else None),
        ("🪖 Mũ: ", None), (f"{slots['Mũ'] or 'Không'}\n", COLOR_YELLOW if slots['Mũ'] else None),
        ("📿 Vòng Cổ: ", None), (f"{slots['Vòng Cổ'] or 'Không'}\n", COLOR_YELLOW if slots['Vòng Cổ'] else None),
        ("🧤 Găng Tay: ", None), (f"{slots['Găng Tay'] or 'Không'}\n", COLOR_YELLOW if slots['Găng Tay'] else None),
        ("👢 Giày: ", None), (f"{slots['Giày'] or 'Không'}\n\n", COLOR_YELLOW if slots['Giày'] else None),
        ("💡 Chỉ số được tính toán dựa trên Cảnh giới, Thể chất, Huyết mạch, Trang bị, Dị Hỏa và Bản Mệnh Pháp Bảo.", None),
    ]
    if is_dead:
        parts.append(("\n☠️ Dùng lệnh use [Hồi Sinh Đan] để giải Tử Trận trước khi PK/đánh Boss!", COLOR_RED))
    _reply_colored(self, data, userId, threadId, type, parts)
SHOP_CATEGORY_LABELS = {
    "danduoc":   ("💊", "Đan dược, thuốc bổ trợ"),
    "congphap":  ("📖", "Bí kíp, công pháp"),
    "vukhi":     ("⚔️", "Vũ khí chiến đấu"),
    "giap":      ("🛡️", "Giáp phục"),
    "mu":        ("👑", "Mũ miện"),
    "gangtay":   ("🧤", "Găng tay trang bị"),
    "giay":      ("👢", "Giày trang bị"),
    "vongco":    ("📿", "Vòng cổ trang bị"),
    "phapbao":   ("🔮", "Các loại Pháp Bảo"),
    "trangbi":   ("🎒", "Xem tất cả trang bị"),
    "nguyenlieu":("🌾", "Thảo dược, khoáng thạch"),
    "linhthu":   ("🐾", "Vật phẩm Linh Thú"),
    "dihoa":     ("🔥", "Dị Hỏa huyền thoại"),
    "caocap":    ("👑", "Vạn Giới Các (VIP)"),
}
SHOP_ALIAS = {
    "linhthu":  "thucung",
    "vip":      "caocap",
    "vgc":      "caocap",
    "chiton":   "caocap",
}
def _cmd_shop(self, data, userId, threadId, type, p, sub_args):
    sub = sub_args[0].lower() if sub_args else ""
    sub = SHOP_ALIAS.get(sub, sub)
    if sub in ("linhbao", "lb", "linh", "nguyenlieu", "nl"):
        _shop_linhbao(self, data, userId, threadId, type, p, sub_args[1:])
    elif sub in ("danduoc", "dd", "dan"):
        _shop_danduoc(self, data, userId, threadId, type, p, sub_args[1:])
    elif sub in ("phapbao", "pb", "phao", "trangbi"):
        _shop_phapbao(self, data, userId, threadId, type, p, sub_args[1:])
    elif sub in ("vukhi", "giap", "mu", "gangtay", "giay", "vongco"):
        _shop_phapbao(self, data, userId, threadId, type, p, sub_args[1:], slot_filter=sub)
    elif sub in ("thucung", "tc", "thu"):
        _shop_thucung(self, data, userId, threadId, type, p, sub_args[1:])
    elif sub in ("dihoa", "dh", "hoa"):
        _shop_dihoa(self, data, userId, threadId, type, p, sub_args[1:])
    elif sub in ("congphap", "cp", "bikip"):
        _shop_congphap(self, data, userId, threadId, type, p, sub_args[1:])
    elif sub == "caocap":
        _shop_vip(self, data, userId, threadId, type, p, sub_args[1:])
    elif sub in SHOP_CATEGORY_LABELS:
        _shop_coming_soon(self, data, userId, threadId, type, p, sub)
    else:
        lines = [
            f"  👉 {_cc(self)} shop {key}   : {label}"
            for key, (_, label) in SHOP_CATEGORY_LABELS.items()
        ]
        body = (
            f"  Vui lòng chọn danh mục để xem:\n"
            + "\n".join(lines)
            + f"\n\n  💠 Linh thạch: {p['stones']}\n"
            f"  💡 Sử dụng: {_cc(self)} buy [ID] [Số lượng] để mua."
        )
        self.replyMessageStyle(
            _msg_box("🏬", "HỆ THỐNG CỬA HÀNG", body),
            data, threadId, type, color="or", title="", userId=userId
        )
def _shop_coming_soon(self, data, userId, threadId, type, p, cat_key):
    emoji, label = SHOP_CATEGORY_LABELS.get(cat_key, ("🏪", cat_key))
    body = (
        f"  {label}\n\n"
        f"  Danh mục này đang được Thiên Đạo bổ sung, hãy quay lại sau!\n"
        f"  Trong lúc chờ, ghé {_cc(self)} shop linhbao / phapbao / thucung nhé."
    )
    self.replyMessageStyle(
        _msg_box(emoji, f"CỬA HÀNG · {label.upper()}", body),
        data, threadId, type, color="yl", title="", userId=userId
    )
def _parse_shop_args(args):
    if not args:
        return None, 1
    raw = args[0].lower().replace(" ", "")
    qty = 1
    if "x" in raw:
        parts = raw.split("x", 1)
        idx_str, qty_str = parts[0], parts[1]
        qty = int(qty_str) if qty_str.isdigit() and int(qty_str) > 0 else 1
    else:
        idx_str = raw
    if idx_str.isdigit():
        return int(idx_str) - 1, qty
    return None, 1
SHOP_ITEMS_PER_PAGE = 8
def _parse_shop_page(args):
    if not args:
        return 1, args
    raw = args[0].lower()
    for prefix in ("trang", "tr", "page", "p", "t"):
        if raw.startswith(prefix) and raw[len(prefix):].isdigit():
            return max(1, int(raw[len(prefix):])), args[1:]
    if raw.isdigit():
        return max(1, int(raw)), args[1:]
    return 1, args
def _parse_shop_page_strict(args):
    if not args:
        return 1, args
    raw = args[0].lower()
    for prefix in ("trang", "tr", "page", "p", "t"):
        if raw.startswith(prefix) and raw[len(prefix):].isdigit():
            return max(1, int(raw[len(prefix):])), args[1:]
    return 1, args
def _shop_item_stats(item):
    stat_parts = []
    if item.get("qi_instant"):
        stat_parts.append(f"💧+{_format_num(item['qi_instant'])}LK")
    if item.get("qi_bonus"):
        stat_parts.append(f"📈+{_format_num(item['qi_bonus'])}LK/lần")
    if item.get("bq_bonus_pct"):
        stat_parts.append(f"🧘+{item['bq_bonus_pct']}%BQ")
    if item.get("dotpha_insight"):
        stat_parts.append(f"☯️+{item['dotpha_insight']}MTH")
    if item.get("dotpha_rate_pct"):
        stat_parts.append(f"💊+{item['dotpha_rate_pct']}%TLĐP")
    if item.get("bicanh_bonus_pct"):
        stat_parts.append(f"🧭+{item['bicanh_bonus_pct']}%BC")
    if item.get("bq_stone_bonus_pct"):
        stat_parts.append(f"🪨+{item['bq_stone_bonus_pct']}%LT(BQ)")
    if item.get("mine_bonus_pct"):
        stat_parts.append(f"⛏️+{item['mine_bonus_pct']}%LT(KT)")
    if item.get("the_luc_instant"):
        stat_parts.append(f"❤️+{item['the_luc_instant']}TL")
    if item.get("hp_pct_instant"):
        cure_txt = "+GTT" if item.get("cure_tu_tran") else ""
        stat_parts.append(f"💗+{item['hp_pct_instant']}%HP{cure_txt}")
    if item.get("exp_rate_pct"):
        stat_parts.append(f"⚡+{item['exp_rate_pct']}%rate")
    return stat_parts
def _shop_item_row(self, p, i, item):
    cur_field = _item_currency(item)
    cur_tag = "" if cur_field == "stones" else (" 💎" if cur_field == "stones_mid" else " 👑")
    affordable = "✓" if _player_currency(p, cur_field) >= item["price"] else "✗"
    stat_parts = _shop_item_stats(item)
    stats = f" [{', '.join(stat_parts)}]" if stat_parts else ""
    extra_desc = f" — {item['desc']}" if not stat_parts else ""
    return [
        (f"  [{i}] {item['name']}{stats} · ", None),
        (f"{_format_num(item['price'])}LT{cur_tag}", COLOR_ORANGE),
        (f" · {item['id']} {affordable}{extra_desc}\n", None),
    ]
def _shorten_desc(text, max_len=42):
    text = (text or "").strip()
    if len(text) <= max_len:
        return text
    cut = text[:max_len].rsplit(" ", 1)[0]
    return (cut or text[:max_len]).rstrip(",.;:") + "…"
def _shop_item_row_v2(self, p, i, item, stat_parts=None, suffix=""):
    cur_field = _item_currency(item)
    cur_tag = "" if cur_field == "stones" else (" 💎" if cur_field == "stones_mid" else " 👑")
    affordable = "✓" if _player_currency(p, cur_field) >= item["price"] else "✗"
    if stat_parts is None:
        stat_parts = _shop_item_stats(item)
    stats = f" [{', '.join(stat_parts)}]" if stat_parts else ""
    return [
        (f"  [{i}] 🆔 {item['name']}{stats}{suffix} - ", None),
        (f"{_format_num(item['price'])} LT{cur_tag}", COLOR_ORANGE),
        (f" (ID: {item['id']})", "b"),
        (f" {affordable}\n      📖 {_shorten_desc(item.get('desc',''))}\n\n", None),
    ]
def _shop_linhbao(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    page, rest = _parse_shop_page(args)
    idx, qty = _parse_shop_args(rest)
    if idx is not None:
        if 0 <= idx < len(LINH_BAO_SHOP):
            _buy_item(self, data, userId, threadId, type, p, LINH_BAO_SHOP[idx], "linhbao", qty=qty)
            return
    total_pages = max(1, math.ceil(len(LINH_BAO_SHOP) / SHOP_ITEMS_PER_PAGE))
    page = min(page, total_pages)
    start = (page - 1) * SHOP_ITEMS_PER_PAGE
    page_items = list(enumerate(LINH_BAO_SHOP, 1))[start:start + SHOP_ITEMS_PER_PAGE]
    parts = [(f"🌿 LINH BẢO CÁC · LINH BẢO (Trang {page}/{total_pages})\n{DIV}\n  💠 {_format_num(p.get('stones',0))} · 💎 {_format_num(p.get('stones_mid',0))} · 👑 {_format_num(p.get('stones_high',0))}\n\n", None)]
    for i, item in page_items:
        parts.extend(_shop_item_row_v2(self, p, i, item))
    parts.append((f"\n  Mua: {_cc(self)} buy [ID/số] [SL]  ·  Đan dược: {_cc(self)} shop danduoc\n", None))
    if total_pages > 1:
        parts.append((f"  Xem tiếp: {_cc(self)} shop linhbao {page + 1 if page < total_pages else 1}\n", None))
    parts.append((DIV, None))
    _reply_colored_big(self, data, userId, threadId, type, parts)
def _shop_danduoc(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    page, rest = _parse_shop_page(args)
    idx, qty = _parse_shop_args(rest)
    if idx is not None:
        if 0 <= idx < len(DAN_DUOC_SHOP):
            _buy_item(self, data, userId, threadId, type, p, DAN_DUOC_SHOP[idx], "linhbao", qty=qty)
            return
    total_pages = max(1, math.ceil(len(DAN_DUOC_SHOP) / SHOP_ITEMS_PER_PAGE))
    page = min(page, total_pages)
    start = (page - 1) * SHOP_ITEMS_PER_PAGE
    page_items = list(enumerate(DAN_DUOC_SHOP, 1))[start:start + SHOP_ITEMS_PER_PAGE]
    parts = [(f"💊 QUẦY TRANG BỊ - ĐAN DƯỢC (Trang {page}/{total_pages})\n{DIV}\n  💠 {_format_num(p.get('stones',0))} · 💎 {_format_num(p.get('stones_mid',0))} · 👑 {_format_num(p.get('stones_high',0))}\n\n", None)]
    for i, item in page_items:
        parts.extend(_shop_item_row_v2(self, p, i, item))
    parts.append((f"  💡 Mua: {_cc(self)} buy [ID] [Số lượng]  ·  Linh bảo: {_cc(self)} shop linhbao\n", None))
    if total_pages > 1:
        parts.append((f"  Xem tiếp: {_cc(self)} shop danduoc {page + 1 if page < total_pages else 1}\n", None))
    parts.append((DIV, None))
    _reply_colored_big(self, data, userId, threadId, type, parts)
def _shop_item_stats_armor(item):
    stat_parts = []
    if item.get("atk_bonus"):          stat_parts.append(f"⚔️+{_format_vn(item['atk_bonus'])}")
    if item.get("def_bonus"):          stat_parts.append(f"🛡️+{_format_vn(item['def_bonus'])}")
    if item.get("hp_bonus"):
        v = item["hp_bonus"]; stat_parts.append(f"❤️{'+' if v >= 0 else ''}{_format_vn(v)}")
    if item.get("speed_bonus"):        stat_parts.append(f"⚡+{_format_vn(item['speed_bonus'])}")
    if item.get("crit_bonus_pct"):     stat_parts.append(f"💥+{item['crit_bonus_pct']}%")
    if item.get("accuracy_bonus_pct"): stat_parts.append(f"🎯+{item['accuracy_bonus_pct']}%")
    if item.get("lifesteal_pct"):      stat_parts.append(f"🩸+{item['lifesteal_pct']}%")
    if item.get("dmg_reduction_pct"):  stat_parts.append(f"✨+{item['dmg_reduction_pct']}%")
    if item.get("reflect_pct"):        stat_parts.append(f"💥+{item['reflect_pct']}%")
    if item.get("dodge_bonus_pct"):    stat_parts.append(f"👁️+{item['dodge_bonus_pct']}%")
    if item.get("armor_pierce_pct"):   stat_parts.append(f"🗡️+{item['armor_pierce_pct']}%")
    if item.get("crit_resist_pct"):    stat_parts.append(f"🌀+{item['crit_resist_pct']}%")
    if item.get("luck_bonus"):         stat_parts.append(f"🍀+{_format_vn(item['luck_bonus'])}")
    return stat_parts
def _shop_item_row_armor(self, p, i, item):
    cur_field = _item_currency(item)
    cur_tag = "" if cur_field == "stones" else (" 💎" if cur_field == "stones_mid" else " 👑")
    affordable = "✓" if _player_currency(p, cur_field) >= item["price"] else "✗"
    stat_parts = _shop_item_stats_armor(item)
    stats = f" [{', '.join(stat_parts)}]" if stat_parts else ""
    return [
        (f"  [{i}] 🆔 {item['name']}{stats} - ", None),
        (f"{_format_vn(item['price'])} LT{cur_tag}", COLOR_ORANGE),
        (f" (ID: {item['id']})", "b"),
        (f" {affordable}\n      📖 {item.get('desc','')}\n\n", None),
    ]
def _shop_phapbao(self, data, userId, threadId, type, p, args, slot_filter=None):
    uid = str(userId)
    items = [it for it in PHAO_BAO_SHOP if slot_filter is None or _equip_slot_key(it) == slot_filter]
    page, rest = _parse_shop_page(args)
    idx, qty = _parse_shop_args(rest)
    if idx is not None:
        if 0 <= idx < len(items):
            _buy_item(self, data, userId, threadId, type, p, items[idx], "phapbao", qty=qty)
            return
    total_pages = max(1, math.ceil(len(items) / SHOP_ITEMS_PER_PAGE))
    page = min(page, total_pages)
    start = (page - 1) * SHOP_ITEMS_PER_PAGE
    page_items = list(enumerate(items, 1))[start:start + SHOP_ITEMS_PER_PAGE]
    cat_emoji, cat_label = SHOP_CATEGORY_LABELS.get(slot_filter, ("⚔️", "PHÁP BẢO"))
    cat_cmd = slot_filter or "phapbao"
    parts = [
        (f"{cat_emoji} TIỆM RÈN - {cat_label.upper()} {cat_emoji}\n", "b"),
        (f"(Trang {page}/{total_pages})\n{DIV}\n  💠 {_format_num(p.get('stones',0))} · 💎 {_format_num(p.get('stones_mid',0))} · 👑 {_format_num(p.get('stones_high',0))}\n\n", None),
    ]
    for i, item in page_items:
        parts.extend(_shop_item_row_armor(self, p, i, item))
    parts.append((f"  💡 Mua: {_cc(self)} buy [ID] [Số lượng]\n", None))
    if total_pages > 1:
        parts.append((f"  Xem tiếp: {_cc(self)} shop {cat_cmd} {page + 1 if page < total_pages else 1}\n", None))
    parts.append((DIV, None))
    _reply_rich(self, data, userId, threadId, type, parts, big=True)
def _shop_thucung(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    page, rest = _parse_shop_page(args)
    idx, qty = _parse_shop_args(rest)
    if idx is not None:
        if 0 <= idx < len(THU_CUNG_SHOP):
            _buy_item(self, data, userId, threadId, type, p, THU_CUNG_SHOP[idx], "thucung", qty=qty)
            return
    current_pet = p.get("pet")
    current_pet_name = "Chưa có"
    if current_pet and _item_by_id(current_pet):
        cpp = _item_by_id(current_pet)
        current_pet_name = f"{cpp['emoji']} {cpp['name']}"
    total_pages = max(1, math.ceil(len(THU_CUNG_SHOP) / SHOP_ITEMS_PER_PAGE))
    page = min(page, total_pages)
    start = (page - 1) * SHOP_ITEMS_PER_PAGE
    page_items = list(enumerate(THU_CUNG_SHOP, 1))[start:start + SHOP_ITEMS_PER_PAGE]
    parts = [(
        f"🐉 LINH BẢO CÁC · THÚ CƯNG (Trang {page}/{total_pages})\n{DIV}\n  💠 Linh thạch: {p['stones']}\n"
        f"  🐾 Thú hiện tại: {current_pet_name}\n\n", None
    )]
    for i, item in page_items:
        pet_tag = " ♥" if item["id"] == current_pet else ""
        affordable = "✓" if p["stones"] >= item["price"] else "✗"
        stat_parts = [f"🔮+{int((item.get('qi_multi',1)-1)*100)}%LK"]
        if item.get("atk_bonus"):
            stat_parts.append(f"⚔️+{item['atk_bonus']}")
        if item.get("def_bonus"):
            stat_parts.append(f"🛡️+{item.get('def_bonus',0)}")
        stats = " ".join(stat_parts)
        parts.append((f"  [{i}] 🆔 {item['name']} [{stats}]{pet_tag} - ", None))
        parts.append((f"{_format_num(item['price'])} LT", COLOR_ORANGE))
        parts.append((f" (ID: {item['id']})", "b"))
        parts.append((f" {affordable}\n\n", None))
    parts.append((f"  Mua/đổi: {_cc(self)} buy [ID/số]\n", None))
    if total_pages > 1:
        parts.append((f"  Xem tiếp: {_cc(self)} shop thucung {page + 1 if page < total_pages else 1}\n", None))
    parts.append((DIV, None))
    _reply_colored_big(self, data, userId, threadId, type, parts)
VIP_ITEMS_PER_PAGE = 15
VIP_ITEMS_PER_MSG  = 10
def _shop_item_stats_vip(item):
    parts = []
    if item.get("atk_bonus"):
        parts.append(f"⚔️+{_format_vn(item['atk_bonus'])}")
    if item.get("hp_bonus"):
        v = item["hp_bonus"]
        parts.append(f"❤️{'+' if v >= 0 else ''}{_format_vn(v)}")
    if item.get("def_bonus"):
        parts.append(f"🛡️+{_format_vn(item['def_bonus'])}")
    if item.get("speed_bonus"):
        parts.append(f"⚡+{_format_vn(item['speed_bonus'])}")
    if item.get("crit_bonus_pct"):
        parts.append(f"💥+{item['crit_bonus_pct']}%")
    if item.get("lifesteal_pct"):
        parts.append(f"🩸+{item['lifesteal_pct']}%")
    return parts
def _shop_item_row_vip(self, p, i, item, suffix=""):
    affordable = "✓" if p.get("stones", 0) >= item["price"] else "✗"
    stat_parts = _shop_item_stats_vip(item)
    stats = f" [{', '.join(stat_parts)}]" if stat_parts else ""
    return [
        (f"[{i}] 🆔 {item['name']}{stats}{suffix} - ", None),
        (f"{_format_vn(item['price'])} LT", COLOR_ORANGE),
        (f" (ID: {item['id']})", "b"),
        (f" {affordable}\n📖 {item.get('desc','')}\n\n", None),
    ]
def _shop_vip(self, data, userId, threadId, type, p, args):
    items = VIP_SHOP
    page, rest = _parse_shop_page(args)
    idx, qty = _parse_shop_args(rest)
    if idx is not None:
        if 0 <= idx < len(items):
            _buy_item(self, data, userId, threadId, type, p, items[idx], "phapbao", qty=qty)
            return
    total_pages = max(1, math.ceil(len(items) / VIP_ITEMS_PER_PAGE))
    page = min(page, total_pages)
    start = (page - 1) * VIP_ITEMS_PER_PAGE
    page_items = list(enumerate(items, 1))[start:start + VIP_ITEMS_PER_PAGE]
    equipped = set(p.get("equipment", []))
    chunks = [page_items[i:i + VIP_ITEMS_PER_MSG] for i in range(0, len(page_items), VIP_ITEMS_PER_MSG)] or [[]]
    for ci, chunk in enumerate(chunks):
        parts = []
        if ci == 0:
            parts.append(("👑 VẠN GIỚI CÁC (CHÍ TÔN) 👑\n\n", None))
        for i, item in chunk:
            eq_tag = " ★ (đang trang bị)" if item["id"] in equipped else ""
            parts.extend(_shop_item_row_vip(self, p, i, item, suffix=eq_tag))
        if ci == len(chunks) - 1:
            next_page = page + 1 if page < total_pages else 1
            parts.append((f"Trang {page}/{total_pages} | Xem tiếp: {_cc(self)} shop vip {next_page}\n", None))
            parts.append((f"💡 Mua: {_cc(self)} buy [ID] [Số lượng]", None))
        _reply_colored_big(self, data, userId, threadId, type, parts)
def _buy_item(self, data, userId, threadId, type, p, item, category, qty=1):
    uid = str(userId)
    qty = max(1, int(qty))
    if category in ("phapbao", "thucung"):
        qty = 1
    cur_field = _item_currency(item)
    cur_label = _currency_label(cur_field)
    total_price = item["price"] * qty
    have = _player_currency(p, cur_field)
    if have < total_price:
        body = (
            f"  {cur_label} không đủ!\n\n"
            f"  {item['emoji']} {item['name']}{f' x{qty}' if qty > 1 else ''}\n"
            f"  Giá: {_format_num(total_price)} · Bạn có: {_format_num(have)}\n"
            f"  Thiếu: {_format_num(total_price - have)} {cur_label}"
        )
        self.replyMessageStyle(
            _msg_box("❌", "KHÔNG ĐỦ LINH THẠCH", body),
            data, threadId, type, color="r", title="", userId=userId
        )
        return
    p[cur_field] = have - total_price
    result_text = ""
    if category == "linhbao" and item.get("is_gem"):
        gid = item["gem_id"]
        inv = _ngoc_inv(p)
        inv[gid] = inv.get(gid, 0) + qty
        _save_player(uid, p)
        g = NGOC_TYPES[gid]
        qty_tag = f"{qty}x " if qty > 1 else "1x "
        _reply_success_gon(
            self, data, userId, threadId, type,
            header="🛒 MUA VẬT PHẨM THÀNH CÔNG!",
            body_parts=[
                ("\nĐạo hữu đã mua thành công ", None),
                (f"{qty_tag}{g['emoji']} {g['name']} ({g['grade']})", "b"),
                ("!\n📦 Túi ngọc hiện có: ", None), (f"{inv[gid]}", "b"), (" viên.\n", None),
                (f"💡 Khảm vào trang bị: ", None), (f"{_cc(self)} kham <vitri> {gid}", "b"),
            ],
            color="or",
        )
        return
    if category == "linhbao":
        p.setdefault("inventory", {})[item["id"]] = p["inventory"].get(item["id"], 0) + qty
        if item.get("qi_instant", 0) > 0:
            result_text = f"  ✦ Đã vào kho! Dùng {_cc(self)} use để nhận +{_format_num(item['qi_instant'])} LK tức thì."
        elif item.get("the_luc_instant", 0) > 0:
            result_text = f"  ✦ Đã vào kho! Dùng {_cc(self)} use để hồi +{item['the_luc_instant']} Thể Lực."
        elif item.get("bq_bonus_pct", 0) > 0:
            result_text = f"  ✦ Đã vào kho! Dùng {_cc(self)} use để +{item['bq_bonus_pct']}% hiệu quả Bế Quan tiếp theo."
        elif item.get("dotpha_insight", 0) > 0:
            result_text = f"  ✦ Đã vào kho! Dùng {_cc(self)} use để miễn +{item['dotpha_insight']} lượt tẩu hỏa khi tự động đột phá."
        elif item.get("dotpha_rate_pct", 0) > 0:
            result_text = f"  ✦ Đã vào kho! Dùng {_cc(self)} use để +{item['dotpha_rate_pct']}% tỉ lệ đột phá thành công (cộng dồn)."
        elif item.get("bicanh_bonus_pct", 0) > 0:
            result_text = f"  ✦ Đã vào kho! Dùng {_cc(self)} use để +{item['bicanh_bonus_pct']}% hiệu ứng Bí Cảnh tiếp theo."
        elif item.get("bq_stone_bonus_pct", 0) > 0:
            result_text = f"  ✦ Đã vào kho! Dùng {_cc(self)} use để +{item['bq_stone_bonus_pct']}% Linh Thạch Bế Quan tiếp theo."
        elif item.get("mine_bonus_pct", 0) > 0:
            result_text = f"  ✦ Đã vào kho! Dùng {_cc(self)} use để +{item['mine_bonus_pct']}% Linh Thạch Khai Thác tiếp theo."
        elif item.get("exp_rate_pct", 0) > 0:
            result_text = f"  ✦ Đã vào kho! Dùng {_cc(self)} use để +{item['exp_rate_pct']}% EXP Rate trong {item.get('exp_rate_minutes',0)} phút."
        elif item.get("qi_bonus", 0) > 0:
            result_text = f"  ✦ Đã vào kho! Dùng {_cc(self)} use để kích hoạt buff +{_format_num(item['qi_bonus'])} LK/lần."
        elif item.get("hm_reroll"):
            result_text = f"  ✦ Đã vào kho! Dùng {_cc(self)} use ngoc_10 để đổi ngẫu nhiên sang 1 dòng Huyết Mạch khác."
        elif item.get("tc_reroll"):
            result_text = f"  ✦ Đã vào kho! Dùng {_cc(self)} use dan_doi_the_chat để đổi ngẫu nhiên sang 1 Thể Chất khác."
        else:
            result_text = f"  ✦ Đã vào kho! Dùng {_cc(self)} use khi cần."
    elif category == "bmpbfeed":
        p.setdefault("inventory", {})[item["id"]] = p["inventory"].get(item["id"], 0) + qty
        result_text = f"  ✦ Đã vào kho! Dùng {_cc(self)} bmpb an {item['id']} [SL] để bồi dưỡng Bản Mệnh Pháp Bảo."
    elif category == "congphap":
        p.setdefault("inventory", {})[item["id"]] = p["inventory"].get(item["id"], 0) + qty
        if item["id"] in p.get("cong_phap_hoc", []):
            result_text = f"  ✦ Đã vào kho! (Đã lĩnh ngộ trước đó, có thể tặng hoặc dùng thử lại)"
        else:
            result_text = f"  ✦ Đã vào kho! Dùng {_cc(self)} use để lĩnh ngộ Công Pháp này."
    elif category == "phapbao":
        p.setdefault("inventory", {})[item["id"]] = p["inventory"].get(item["id"], 0) + 1
        stat_parts = []
        if item.get("atk_bonus"):
            stat_parts.append(f"⚔️+{item['atk_bonus']}")
        if item.get("def_bonus"):
            stat_parts.append(f"🛡️+{item['def_bonus']}")
        result_text = f"  ✦ Đã vào kho! Dùng {_cc(self)} use để trang bị. " + " ".join(stat_parts)
    elif category == "thucung":
        p.setdefault("inventory", {})[item["id"]] = p["inventory"].get(item["id"], 0) + 1
        stat_parts = []
        if item.get("atk_bonus"):
            stat_parts.append(f"⚔️+{item['atk_bonus']}")
        if item.get("def_bonus"):
            stat_parts.append(f"🛡️+{item.get('def_bonus', 0)}")
        stats_txt = ("  " + " ".join(stat_parts)) if stat_parts else ""
        result_text = f"  ✦ {item['name']} đã vào kho! Dùng {_cc(self)} use để mang theo.{stats_txt}"
    _save_player(uid, p)
    qty_tag = f"{qty}x " if qty > 1 else "1x "
    _reply_success_gon(
        self, data, userId, threadId, type,
        header="🛒 MUA VẬT PHẨM THÀNH CÔNG!",
        body_parts=[
            ("\nĐạo hữu đã mua thành công ", None),
            (f"{qty_tag}{item['name']}", "b"),
            ("!", None),
        ],
        color="or",
    )
def _cmd_buy(self, data, userId, threadId, type, p, args):
    if not args:
        body = f"  Cú pháp: {_cc(self)} buy [ID] [Số lượng]\n  VD: {_cc(self)} buy lingcao_1 3"
        self.replyMessageStyle(_msg_box("❌", "MUA VẬT PHẨM", body), data, threadId, type, color="r", title="", userId=userId)
        return
    item_key = args[0]
    qty = 1
    if len(args) >= 2 and args[1].isdigit():
        qty = max(1, int(args[1]))
    dihoa_item = _dihoa_by_id(item_key.lower())
    if dihoa_item:
        _buy_dihoa(self, data, userId, threadId, type, p, dihoa_item)
        return
    item = _item_by_id(item_key)
    idx_shop = None
    if item is None and item_key.isdigit():
        idx = int(item_key) - 1
        idx_shop = idx
    if item:
        category = _item_category(item["id"])
        _buy_item(self, data, userId, threadId, type, p, item, category, qty=qty)
        return
    if idx_shop is not None and 0 <= idx_shop < len(LINH_BAO_SHOP):
        _buy_item(self, data, userId, threadId, type, p, LINH_BAO_SHOP[idx_shop], "linhbao", qty=qty)
        return
    body = f"  Không tìm thấy vật phẩm với ID '{item_key}'!\n  Xem ID trong {_cc(self)} shop [danh mục]."
    self.replyMessageStyle(_msg_box("❌", "MUA VẬT PHẨM", body), data, threadId, type, color="r", title="", userId=userId)
PET_SHOP_ITEMS = [
    {"id": "p_ball_1",          "name": "Thú Quyết (Thường)",   "emoji": "🔮", "price": 2000000,     "type": "ball", "tier": 1, "desc": "Dùng để bắt Linh Thú cấp thấp."},
    {"id": "p_ball_2",          "name": "Thú Quyết (Cao Cấp)",  "emoji": "🔮", "price": 20000000,    "type": "ball", "tier": 2, "desc": "Dùng để bắt Linh Thú cấp cao."},
    {"id": "p_food_1",          "name": "Linh Nhục",            "emoji": "🍖", "price": 20000,       "type": "food", "exp": 500,     "desc": "Tăng 500 EXP cho Linh Thú."},
    {"id": "p_food_2",          "name": "Linh Quả",             "emoji": "🍎", "price": 50000,       "type": "food", "exp": 2500,    "desc": "Tăng 2.500 EXP cho Linh Thú."},
    {"id": "p_ball_mythical",   "name": "Thú Quyết Thái Cổ",    "emoji": "🌌", "price": 500000000,   "type": "ball", "tier": 3, "desc": "Vật phẩm tối thượng để thu phục Thái Cổ Thần Thú. Tỷ lệ cực thấp!"},
    {"id": "p_food_mythical",   "name": "Thái Cổ Linh Quả",     "emoji": "🍇", "price": 20000000,    "type": "food", "exp": 500000,  "desc": "Linh quả vạn năm, tăng 500.000 EXP cho Linh Thú."},
    {"id": "p_evo_1",           "name": "Hóa Hình Đan",         "emoji": "💊", "price": 50000000,    "type": "evo",  "desc": "Giúp Linh Thú đột phá tiến hóa (Tier +1)."},
    {"id": "p_evo_2",           "name": "Huyết Mạch Đan",       "emoji": "💉", "price": 500000000,   "type": "evo",  "desc": "Thức tỉnh Thần Thú (Yêu cầu Lv.50 trở lên)."},
    {"id": "p_gear_claw_1",     "name": "Móng Vuốt Thường",     "emoji": "🐾", "price": 2000000,     "type": "gear", "rate_pct": 10, "desc": "Trang bị Linh Thú: Tăng 10% tốc độ sinh Linh Thạch."},
    {"id": "p_gear_pearl_1",    "name": "Yêu Đan Sơ Cấp",       "emoji": "🔴", "price": 5000000,     "type": "gear", "rate_pct": 5,  "desc": "Trang bị Linh Thú: Tăng 5% Toàn Chỉ Số."},
    {"id": "p_gear_armor_2",    "name": "Bàn Thạch Giáp",       "emoji": "🛡️", "price": 10000000,    "type": "gear", "rate_pct": 25, "desc": "Trang bị Linh Thú: Tăng 25% Sinh Lực & Phòng Thủ."},
    {"id": "p_gear_pearl_2",    "name": "Yêu Đan Trung Cấp",    "emoji": "🔴", "price": 25000000,    "type": "gear", "rate_pct": 15, "desc": "Trang bị Linh Thú: Tăng 15% Toàn Chỉ Số."},
    {"id": "p_gear_claw_mythical","name": "Thái Cổ Trảo",       "emoji": "🦴", "price": 500000000,   "type": "gear", "rate_pct": 50, "desc": "Trang bị Linh Thú tối thượng: Tăng 50% tốc độ sinh Linh Thạch."},
]
PET_POOL = {
    1: [
        {"name": "Linh Miêu",   "emoji": "🐱", "rate": 0.15},
        {"name": "Thỏ Ngọc",    "emoji": "🐇", "rate": 0.15},
        {"name": "Cáo Lửa",     "emoji": "🦊", "rate": 0.18},
        {"name": "Rắn Lục",     "emoji": "🐍", "rate": 0.16},
    ],
    2: [
        {"name": "Gấu Trúc Tu Tiên", "emoji": "🐼", "rate": 1.618},
        {"name": "Bạch Hổ",          "emoji": "🐯", "rate": 1.618},
        {"name": "Lôi Minh Điểu",    "emoji": "🦅", "rate": 1.618},
        {"name": "Thanh Long",       "emoji": "🐉", "rate": 1.646},
    ],
    3: [
        {"name": "Huyền Vũ Thái Cổ",  "emoji": "🐢", "rate": 8.0},
        {"name": "Cửu Vĩ Thiên Hồ",   "emoji": "🦊", "rate": 8.5},
        {"name": "Bàn Cổ Chân Long",  "emoji": "🐲", "rate": 9.0},
    ],
}
PET_TIER_LABEL = {1: "Thường", 2: "Thần Thú", 3: "Thái Cổ"}
PET_BALL_BY_TIER = {1: "p_ball_1", 2: "p_ball_2", 3: "p_ball_mythical"}
PET_ELEMENTS = [
    {"key": "kim", "name": "Kim", "base": (198,205,214), "glow": (255,255,255)},
    {"key": "moc", "name": "Mộc", "base": (58,140,74),   "glow": (140,255,150)},
    {"key": "thuy","name": "Thủy","base": (45,110,190),  "glow": (120,200,255)},
    {"key": "hoa", "name": "Hỏa", "base": (190,60,40),   "glow": (255,150,60)},
    {"key": "tho", "name": "Thổ", "base": (150,110,55),  "glow": (255,210,110)},
]
_PET_ELEM_BY_KEY = {e["key"]: e for e in PET_ELEMENTS}
PET_TIER_FRAME = {1: (160,160,170), 2: (255,196,40), 3: (255,120,220)}
PET_SPECIES_INFO = {
    "Linh Miêu":          {"elem": "moc",  "noi_tai": "Thân pháp linh hoạt: 12% cơ hội né đòn hoàn toàn"},
    "Thỏ Ngọc":           {"elem": "kim",  "noi_tai": "Ngọc thể: Giảm 10% sát thương phải nhận"},
    "Cáo Lửa":            {"elem": "hoa",  "noi_tai": "Vĩ hoả: 20% cơ hội gây Bỏng khi tấn công"},
    "Rắn Lục":            {"elem": "thuy", "noi_tai": "Nọc độc: 15% cơ hội gây Trúng Độc theo thời gian"},
    "Gấu Trúc Tu Tiên":   {"elem": "tho",  "noi_tai": "Thân vững: Tăng 15% Phản Đòn"},
    "Bạch Hổ":            {"elem": "kim",  "noi_tai": "Bạch Hổ hạ sơn: Tăng 15% Công Kích"},
    "Lôi Minh Điểu":      {"elem": "hoa",  "noi_tai": "Lôi kích: 15% cơ hội gây Choáng khi tấn công"},
    "Thanh Long":         {"elem": "moc",  "noi_tai": "Long uy: Tăng 10% Toàn Bộ Chỉ Số"},
    "Huyền Vũ Thái Cổ":   {"elem": "thuy", "noi_tai": "Quy giáp: Giảm 20% sát thương phải nhận"},
    "Cửu Vĩ Thiên Hồ":    {"elem": "hoa",  "noi_tai": "Cửu vĩ ảo hoả: Hồi 12% Sinh Lực mỗi lượt"},
    "Bàn Cổ Chân Long":   {"elem": "tho",  "noi_tai": "Khai Thiên: Tăng 25% Sinh Lực & Phòng Thủ"},
}
def _pet_element(pet):
    name = pet.get("name", "")
    info = PET_SPECIES_INFO.get(name)
    if info:
        elem = dict(_PET_ELEM_BY_KEY[info["elem"]])
        elem["noi_tai"] = info["noi_tai"]
        return elem
    h = int(hashlib.md5(name.encode("utf-8")).hexdigest(), 16)
    elem = dict(PET_ELEMENTS[h % len(PET_ELEMENTS)])
    elem["noi_tai"] = f"Tăng 15% {'Công Kích' if elem['key']=='kim' else 'Phòng Thủ'}"
    return elem
PET_TIER_BASE_ATK = {1: 20, 2: 300, 3: 3000}
PET_TIER_GROWTH = {1: 0.15, 2: 0.18, 3: 0.22}
PET_TIER_EXP_PER_LEVEL = {1: 10000, 2: 25000, 3: 60000}
def _pet_exp_per_level(tier):
    return PET_TIER_EXP_PER_LEVEL.get(tier, 10000)
def _pet_combat_stats(pet):
    tier = pet.get("tier", 1)
    level = pet.get("level", 1)
    base = PET_TIER_BASE_ATK.get(tier, 20)
    grow = 1 + (level - 1) * PET_TIER_GROWTH.get(tier, 0.15)
    atk = int(base * grow)
    dfn = int(atk * 0.25)
    hp  = int(atk * 2.2)
    return atk, dfn, hp
import unicodedata as _unicodedata
def _slugify_vn(name):
    s = _unicodedata.normalize("NFD", name or "")
    s = "".join(c for c in s if _unicodedata.category(c) != "Mn")
    s = s.replace("đ", "d").replace("Đ", "D")
    s = "".join(c if c.isalnum() else "_" for c in s).strip("_").lower()
    while "__" in s:
        s = s.replace("__", "_")
    return s or "pet"
PET_ART_DIR = f"{IMAGE_DIR}/pet_art"
PET_CARD_BG_PATH = f"{IMAGE_DIR}/pet_card_bg.jpg"
PET_ART_DIRS = [
    PET_ART_DIR,
    "data/imgtutien/pet_art",
    "data/imgtutien",
    "data/imagetutien",
]
def _pet_custom_art_path(pet):
    slug = _slugify_vn(pet.get("name", ""))
    exts = ("jpg", "jpeg", "png", "webp")
    for d in PET_ART_DIRS:
        for ext in exts:
            path = f"{d}/{slug}.{ext}"
            if os.path.exists(path):
                return path
    for d in PET_ART_DIRS:
        try:
            entries = os.listdir(d)
        except OSError:
            continue
        for fname in entries:
            base, _, ext = fname.rpartition(".")
            if ext.lower() not in exts:
                continue
            if _slugify_vn(base) == slug or slug in _slugify_vn(base):
                return f"{d}/{fname}"
    return None
def _cover_resize(img, target_w, target_h):
    from PIL import Image as _Img
    sw, sh = img.size
    scale = max(target_w / sw, target_h / sh)
    nw, nh = max(1, int(sw * scale) + 1), max(1, int(sh * scale) + 1)
    img2 = img.resize((nw, nh), _Img.LANCZOS)
    left, top = (nw - target_w) // 2, (nh - target_h) // 2
    return img2.crop((left, top, left + target_w, top + target_h))
def _radial_gradient_bg(w, h, center_col, edge_col, cx_ratio=0.5, cy_ratio=0.42):
    try:
        import numpy as np
        yy, xx = np.mgrid[0:h, 0:w]
        cx, cy = w * cx_ratio, h * cy_ratio
        dist = np.sqrt((xx - cx) ** 2 + ((yy - cy) * 1.15) ** 2)
        dist = dist / dist.max()
        dist = np.clip(dist, 0, 1)[..., None]
        center = np.array(center_col, dtype=np.float32)
        edge = np.array(edge_col, dtype=np.float32)
        arr = (center * (1 - dist) + edge * dist).astype(np.uint8)
        from PIL import Image as _Img
        return _Img.fromarray(arr, "RGB")
    except ImportError:
        from PIL import Image as _Img
        import math as _math
        sw, sh = max(1, w // 8), max(1, h // 8)
        cx, cy = sw * cx_ratio, sh * cy_ratio
        maxd = 0.0
        dists = [[0.0] * sw for _ in range(sh)]
        for yy in range(sh):
            for xx in range(sw):
                d = _math.sqrt((xx - cx) ** 2 + ((yy - cy) * 1.15) ** 2)
                dists[yy][xx] = d
                if d > maxd:
                    maxd = d
        maxd = maxd or 1.0
        small = _Img.new("RGB", (sw, sh))
        px = small.load()
        for yy in range(sh):
            for xx in range(sw):
                t = min(1.0, dists[yy][xx] / maxd)
                px[xx, yy] = tuple(
                    int(center_col[i] * (1 - t) + edge_col[i] * t) for i in range(3)
                )
        return small.resize((w, h), _Img.LANCZOS)
def _glow_layer(w, h, shape_fn, color, blur_radius):
    from PIL import Image as _Img, ImageDraw as _ImgDraw, ImageFilter as _ImgFilter
    layer = _Img.new("RGBA", (w, h), (0, 0, 0, 0))
    d = _ImgDraw.Draw(layer)
    shape_fn(d, color)
    return layer.filter(_ImgFilter.GaussianBlur(blur_radius))
def _strip_checker_bg(img_rgba):
    try:
        import numpy as np
    except ImportError:
        return img_rgba
    from PIL import Image as _Img
    arr = np.array(img_rgba.convert("RGBA"))
    alpha = arr[:, :, 3]
    if (alpha < 250).mean() > 0.02:
        return img_rgba
    rgb = arr[:, :, :3].astype(np.int16)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    maxc = np.maximum(np.maximum(r, g), b)
    minc = np.minimum(np.minimum(r, g), b)
    grayish = (maxc - minc) <= 18
    light   = maxc >= 150
    bg_like = grayish & light
    h, w = bg_like.shape
    reachable = np.zeros((h, w), dtype=bool)
    reachable[0, :]  = bg_like[0, :]
    reachable[-1, :] = bg_like[-1, :]
    reachable[:, 0]  |= bg_like[:, 0]
    reachable[:, -1] |= bg_like[:, -1]
    guard = 0
    max_guard = h + w
    while guard < max_guard:
        grown = reachable.copy()
        grown[1:, :]  |= reachable[:-1, :]
        grown[:-1, :] |= reachable[1:, :]
        grown[:, 1:]  |= reachable[:, :-1]
        grown[:, :-1] |= reachable[:, 1:]
        grown &= bg_like
        if grown.sum() == reachable.sum():
            reachable = grown
            break
        reachable = grown
        guard += 1
    if reachable.sum() < (h * w * 0.03):
        return img_rgba
    arr[..., 3] = np.where(reachable, 0, alpha)
    return _Img.fromarray(arr, "RGBA")
def _draw_pet_card(pet, atk, dfn, hp, exp_cur, out_path, exp_per_level=10000):
    import math, random as _random
    from PIL import Image as _Img, ImageDraw as _ImgDraw, ImageFont as _ImgFont, ImageFilter as _ImgFilter
    W, ART_H, BAR_H = 900, 900, 210
    H = ART_H + BAR_H
    h_seed = int(hashlib.md5(pet.get("name","").encode("utf-8")).hexdigest(), 16)
    rng = _random.Random(h_seed)
    elem = _pet_element(pet)
    tier = pet.get("tier", 1)
    level = pet.get("level", 1)
    frame_col = PET_TIER_FRAME.get(tier, (160,160,170))
    base, glow = elem["base"], elem["glow"]
    font_reg  = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    font_bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    _FONT_CANDIDATES_REG = [
        font_reg,
        _FONT_PATH if os.path.exists(_FONT_PATH) else None,
        "assets/font/Goldman/Goldman-Bold.ttf",
        "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans.ttf",
        "/system/fonts/Roboto-Regular.ttf",
    ]
    _FONT_CANDIDATES_BOLD = [
        font_bold,
        _FONT_PATH if os.path.exists(_FONT_PATH) else None,
        "assets/font/Goldman/Goldman-Bold.ttf",
        "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        "/system/fonts/Roboto-Bold.ttf",
    ]
    def _pet_font(bold, size):
        for path in (_FONT_CANDIDATES_BOLD if bold else _FONT_CANDIDATES_REG):
            if not path:
                continue
            try:
                return _ImgFont.truetype(path, size)
            except Exception:
                continue
        try:
            return _ImgFont.load_default(size=size)
        except TypeError:
            return _ImgFont.load_default()
    def _lerp(a, b, t):
        return tuple(int(a[i] + (b[i]-a[i])*t) for i in range(3))
    img = _Img.new("RGB", (W, H), (10, 12, 20))
    if os.path.exists(PET_CARD_BG_PATH):
        with _Img.open(PET_CARD_BG_PATH) as bg_src:
            bg = _cover_resize(bg_src.convert("RGB"), W, ART_H)
        img.paste(bg, (0, 0))
    else:
        draw0 = _ImgDraw.Draw(img)
        draw0.rectangle([0, 0, W, ART_H], fill=(14, 14, 16))
    draw = _ImgDraw.Draw(img, "RGBA")
    custom_art = _pet_custom_art_path(pet)
    if custom_art:
        with _Img.open(custom_art) as src:
            src = src.convert("RGBA")
        src = _strip_checker_bg(src)
        max_w, max_h = int(W * 0.78), int(ART_H * 0.78)
        pw, ph = src.size
        scale = min(max_w / pw, max_h / ph)
        nw, nh = max(1, int(pw * scale)), max(1, int(ph * scale))
        pet_img = src.resize((nw, nh), _Img.LANCZOS)
        px = (W - nw) // 2
        py = (ART_H - nh) // 2
        img.paste(pet_img, (px, py), pet_img)
        draw = _ImgDraw.Draw(img, "RGBA")
    else:
        box_w, box_h = int(W * 0.5), int(ART_H * 0.5)
        bx0, by0 = (W - box_w)//2, (ART_H - box_h)//2
        draw.rectangle([bx0, by0, bx0+box_w, by0+box_h], fill=(10, 10, 12, 210))
        f_mark = _pet_font(True, 160)
        mark = "?"
        mb = draw.textbbox((0, 0), mark, font=f_mark)
        mx = (W - (mb[2]-mb[0]))//2 - mb[0]
        my = (ART_H - (mb[3]-mb[1]))//2 - mb[1]
        draw.text((mx, my), mark, font=f_mark, fill=(90, 92, 100))
        f_hint = _pet_font(False, 18)
        hint = "Chưa có ảnh cho pet này"
        hb = draw.textbbox((0, 0), hint, font=f_hint)
        draw.text(((W-(hb[2]-hb[0]))//2, by0+box_h - 30), hint, font=f_hint, fill=(150, 152, 160))
    f_title = _pet_font(True, 34)
    f_sub   = _pet_font(True, 24)
    title, sub = pet["name"], f"[{PET_TIER_LABEL.get(tier,'Thường')}] Lv.{level}"
    bar_h = 58
    margin = 14
    draw.rounded_rectangle([margin, margin, W-margin, bar_h], radius=10,
                            fill=(8,8,12,225), outline=frame_col, width=2)
    tb = draw.textbbox((0,0), title, font=f_title)
    sb = draw.textbbox((0,0), sub, font=f_sub)
    total_w = (tb[2]-tb[0]) + 16 + (sb[2]-sb[0])
    sx = (W-total_w)//2
    ty = margin + (bar_h-margin-(tb[3]-tb[1]))//2 - tb[1]
    sy = margin + (bar_h-margin-(sb[3]-sb[1]))//2 - sb[1]
    sub_glow_col = (255, 225, 90)
    def _sub_glow(d, color, sx=sx, tb=tb, sy=sy):
        d.text((sx+(tb[2]-tb[0])+16, sy), sub, font=f_sub, fill=(*color, 200))
    glow_txt = _glow_layer(W, ART_H, _sub_glow, sub_glow_col, blur_radius=4)
    img.paste(glow_txt, (0,0), glow_txt)
    draw = _ImgDraw.Draw(img, "RGBA")
    draw.text((sx, ty), title, font=f_title, fill=(255,255,255))
    draw.text((sx+(tb[2]-tb[0])+16, sy), sub, font=f_sub, fill=sub_glow_col)
    exp_ratio = max(0.0, min(1.0, exp_cur/exp_per_level))
    draw.rectangle([0,bar_h,W,bar_h+6], fill=(30,30,34))
    draw.rectangle([0,bar_h,int(W*exp_ratio),bar_h+6], fill=(255,196,40))
    draw.rectangle([0,ART_H,W,H], fill=(14,16,26))
    draw.line([(0,ART_H),(W,ART_H)], fill=frame_col, width=1)
    cols = [
        ("HỆ", elem["name"], (255,196,40)),
        ("CÔNG", _format_num(atk), (255,90,70)),
        ("THỦ", _format_num(dfn), (100,220,255)),
        ("HP", _format_num(hp), (255,110,110)),
        ("NỘI TẠI", elem["name"], (255,196,40)),
    ]
    f_lbl = _pet_font(False, 18)
    f_val = _pet_font(True, 22)
    col_w = W / len(cols)
    icon_cy = ART_H + 46
    for i, (lbl, val, col) in enumerate(cols):
        ccx = int(col_w*i + col_w/2)
        if lbl == "HỆ":
            draw.ellipse([ccx-16, icon_cy-16, ccx+16, icon_cy+16], outline=col, width=3)
        elif lbl == "CÔNG":
            draw.line([(ccx-16, icon_cy+14),(ccx+16, icon_cy-14)], fill=col, width=5)
            draw.line([(ccx-8, icon_cy-14),(ccx+8, icon_cy-2)], fill=col, width=4)
        elif lbl == "THỦ":
            draw.polygon([(ccx,icon_cy-18),(ccx+16,icon_cy-6),(ccx+12,icon_cy+16),(ccx,icon_cy+20),
                          (ccx-12,icon_cy+16),(ccx-16,icon_cy-6)], outline=col, width=3)
        elif lbl == "HP":
            r = 10
            draw.pieslice([ccx-2*r,icon_cy-r,ccx,icon_cy+r], 180, 360, fill=col)
            draw.pieslice([ccx,icon_cy-r,ccx+2*r,icon_cy+r], 180, 360, fill=col)
            draw.polygon([(ccx-2*r,icon_cy),(ccx+2*r,icon_cy),(ccx,icon_cy+2*r)], fill=col)
        else:
            draw.ellipse([ccx-12,icon_cy-16,ccx+12,icon_cy+8], outline=col, width=3)
            draw.rectangle([ccx-6,icon_cy+6,ccx+6,icon_cy+14], outline=col, width=2)
        lb_bbox = draw.textbbox((0,0), lbl, font=f_lbl)
        draw.text((ccx-(lb_bbox[2]-lb_bbox[0])//2, ART_H+70), lbl, font=f_lbl, fill=(190,190,200))
        val_bbox = draw.textbbox((0,0), val, font=f_val)
        draw.text((ccx-(val_bbox[2]-val_bbox[0])//2, ART_H+94), val, font=f_val, fill=col)
        if i > 0:
            draw.line([(int(col_w*i),ART_H+20),(int(col_w*i),H-20)], fill=(50,50,60), width=1)
    footer = elem["noi_tai"]
    f_foot = _pet_font(False, 18)
    fb = draw.textbbox((0,0), footer, font=f_foot)
    draw.text(((W-(fb[2]-fb[0]))//2, H-32), footer, font=f_foot, fill=(210,210,220))
    draw.rectangle([0, 0, W-1, H-1], outline=frame_col, width=1)
    img.save(out_path, "JPEG", quality=92)
    return W, H
THUVUC_SLOTS = 5
THUVUC_DURATION_MIN = 2880
def _pet_shop_item_by_id(item_id):
    for item in PET_SHOP_ITEMS:
        if item["id"] == item_id:
            return item
    return None
def _pet_thuvuc_slots(p):
    slots = p.get("thuvuc")
    if not isinstance(slots, list):
        slots = []
    slots = list(slots)[:THUVUC_SLOTS] + [None] * max(0, THUVUC_SLOTS - len(slots))
    p["thuvuc"] = slots
    return slots
def _pet_ordered(p):
    pets = p.get("pets", {})
    try:
        return sorted(pets.items(), key=lambda kv: int(kv[0]))
    except (TypeError, ValueError):
        return list(pets.items())
def _pet_effective_rate(pet):
    level_bonus = 1 + max(0, pet.get("level", 1) - 1) * 0.01
    gear_id = pet.get("gear")
    gear_bonus = 1.0
    if gear_id:
        gear_item = _pet_shop_item_by_id(gear_id)
        if gear_item:
            gear_bonus = 1 + gear_item.get("rate_pct", 0) / 100
    return pet.get("rate", 0.1) * level_bonus * gear_bonus
def _pet_apply_exp(pet, exp_gain):
    pet["exp"] = pet.get("exp", 0) + exp_gain
    epl = _pet_exp_per_level(pet.get("tier", 1))
    pet["level"] = 1 + pet["exp"] // epl
def _cmd_pet(self, data, userId, threadId, type, p, args, mentions):
    sub = args[0].lower() if args else ""
    rest = args[1:]
    if sub in ("shop", "cuahang"):
        _pet_shop(self, data, userId, threadId, type, p, rest)
    elif sub in ("buy", "mua"):
        _pet_buy(self, data, userId, threadId, type, p, rest)
    elif sub in ("list", "ds", "danhsach"):
        _pet_list(self, data, userId, threadId, type, p)
    elif sub in ("hunt", "san", "sanbat"):
        _pet_hunt(self, data, userId, threadId, type, p)
    elif sub in ("thuvuc", "tv"):
        _pet_thuvuc_cmd(self, data, userId, threadId, type, p, rest)
    elif sub in ("an", "feed", "cho"):
        _pet_feed(self, data, userId, threadId, type, p, rest)
    elif sub in ("trangbi", "equip", "tb"):
        _pet_equip(self, data, userId, threadId, type, p, rest)
    elif sub in ("tui", "kho", "bag"):
        _pet_tui(self, data, userId, threadId, type, p)
    elif sub in ("info", "ct", "chitiet"):
        _pet_info(self, data, userId, threadId, type, p, rest)
    else:
        body = (
            f"  🐉 {_cc(self)} pet shop         : Xem Cửa Hàng Linh Thú\n"
            f"  🛒 {_cc(self)} pet buy [ID] [SL]: Mua vật phẩm\n"
            f"  🎒 {_cc(self)} pet tui          : Túi đồ Linh Thú (Thú Quyết/Đồ ăn/Trang bị)\n"
            f"  🏹 {_cc(self)} pet hunt         : Dùng Thú Quyết săn bắt Linh Thú\n"
            f"  📜 {_cc(self)} pet list         : Xem chuồng Linh Thú của ngươi\n"
            f"  🔎 {_cc(self)} pet info [STT]   : Xem chi tiết 1 Linh Thú\n"
            f"  🍖 {_cc(self)} pet an [STT] [ID]: Cho Linh Thú ăn để tăng EXP\n"
            f"  🛡️ {_cc(self)} pet trangbi [STT] [ID]: Trang bị cho Linh Thú\n"
            f"  🏝️ {_cc(self)} pet thuvuc       : Xem Hỗn Độn Thú Vực (5 ô treo AFK)\n"
            f"  📤 {_cc(self)} pet thuvuc gui [STT] : Gửi Linh Thú vào Thú Vực tu luyện\n"
            f"  📥 {_cc(self)} pet thuvuc rut   : Rút Linh Thú & nhận thành quả"
        )
        self.replyMessageStyle(_msg_box("🐾", "HỆ THỐNG LINH THÚ", body), data, threadId, type, color="or", title="", userId=userId)
def _pet_shop(self, data, userId, threadId, type, p, args):
    page, rest = _parse_shop_page(args)
    idx, qty = _parse_shop_args(rest)
    if idx is not None and 0 <= idx < len(PET_SHOP_ITEMS):
        _pet_buy_item(self, data, userId, threadId, type, p, PET_SHOP_ITEMS[idx], qty)
        return
    total_pages = max(1, math.ceil(len(PET_SHOP_ITEMS) / SHOP_ITEMS_PER_PAGE))
    page = min(page, total_pages)
    start = (page - 1) * SHOP_ITEMS_PER_PAGE
    page_items = list(enumerate(PET_SHOP_ITEMS, 1))[start:start + SHOP_ITEMS_PER_PAGE]
    parts = [(f"🦁 CỬA HÀNG LINH THÚ (Trang {page}/{total_pages})\n{DIV}\n  💠 Linh thạch: {p['stones']}\n\n", None)]
    for i, item in page_items:
        parts.append((f"  [{i}] 🆔 {item['name']} - ", None))
        parts.append((f"{_format_vn(item['price'])} LT", COLOR_ORANGE))
        parts.append((f" (ID: {item['id']})", "b"))
        parts.append((f"\n      📖 {item['desc']}\n\n", None))
    parts.append((f"  Mua: {_cc(self)} pet buy [ID/số] [Số lượng]\n", None))
    if total_pages > 1:
        parts.append((f"  Xem tiếp: {_cc(self)} pet shop {page + 1 if page < total_pages else 1}\n", None))
    parts.append((DIV, None))
    _reply_colored_big(self, data, userId, threadId, type, parts)
def _pet_buy_item(self, data, userId, threadId, type, p, item, qty=1):
    uid = str(userId)
    qty = max(1, int(qty))
    total_price = item["price"] * qty
    if p["stones"] < total_price:
        body = (
            f"  Linh thạch không đủ!\n\n"
            f"  {item['emoji']} {item['name']}{f' x{qty}' if qty > 1 else ''}\n"
            f"  Giá: {_format_vn(total_price)} · Bạn có: {_format_vn(p['stones'])}\n"
            f"  Thiếu: {_format_vn(total_price - p['stones'])} linh thạch"
        )
        self.replyMessageStyle(_msg_box("❌", "KHÔNG ĐỦ LINH THẠCH", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p["stones"] -= total_price
    p.setdefault("pet_inventory", {})
    p["pet_inventory"][item["id"]] = p["pet_inventory"].get(item["id"], 0) + qty
    _save_player(uid, p)
    qty_tag = f"{qty}x " if qty > 1 else "1x "
    _reply_success_gon(
        self, data, userId, threadId, type,
        header="🛒 MUA VẬT PHẨM THÀNH CÔNG!",
        body_parts=[
            ("\nĐạo hữu đã mua thành công ", None),
            (f"{qty_tag}{item['name']}", "b"),
            ("!", None),
        ],
        color="or",
    )
def _pet_buy(self, data, userId, threadId, type, p, args):
    if not args:
        body = f"  Cú pháp: {_cc(self)} pet buy [ID] [Số lượng]\n  VD: {_cc(self)} pet buy p_ball_1 3"
        self.replyMessageStyle(_msg_box("❌", "MUA VẬT PHẨM LINH THÚ", body), data, threadId, type, color="r", title="", userId=userId)
        return
    item_key = args[0]
    qty = 1
    if len(args) >= 2 and args[1].isdigit():
        qty = max(1, int(args[1]))
    item = _pet_shop_item_by_id(item_key)
    if item is None and item_key.isdigit():
        idx = int(item_key) - 1
        if 0 <= idx < len(PET_SHOP_ITEMS):
            item = PET_SHOP_ITEMS[idx]
    if item is None:
        body = f"  Không tìm thấy vật phẩm với ID '{item_key}'!\n  Xem ID trong {_cc(self)} pet shop."
        self.replyMessageStyle(_msg_box("❌", "MUA VẬT PHẨM LINH THÚ", body), data, threadId, type, color="r", title="", userId=userId)
        return
    _pet_buy_item(self, data, userId, threadId, type, p, item, qty)
def _pet_tui(self, data, userId, threadId, type, p):
    inv = p.get("pet_inventory", {})
    parts = [(f"🎒 TÚI ĐỒ LINH THÚ 🎒\n{DIV}\n", None)]
    if not inv:
        parts.append(("  (Trống — mua đồ tại " + f"{_cc(self)} pet shop)\n", None))
    else:
        for item_id, qty in inv.items():
            item = _pet_shop_item_by_id(item_id)
            if not item:
                continue
            parts.append((f"  ID: ", None))
            parts.append((f"{item_id}", COLOR_YELLOW))
            parts.append((f" - {item['emoji']} {item['name']} ", None))
            parts.append((f"(x{qty})\n", COLOR_ORANGE))
    parts.append((DIV, None))
    _reply_colored(self, data, userId, threadId, type, parts)
def _pet_hunt(self, data, userId, threadId, type, p):
    uid = str(userId)
    inv = p.get("pet_inventory", {})
    chosen = None
    for tier in (3, 2, 1):
        bid = PET_BALL_BY_TIER[tier]
        if inv.get(bid, 0) > 0:
            chosen = (bid, tier)
            break
    if not chosen:
        body = f"  ⚠️ Đạo hữu không có Thú Quyết để săn bắt!\n  Mua tại {_cc(self)} pet shop."
        self.replyMessageStyle(_msg_box("⚠️", "SĂN BẮT LINH THÚ", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    bid, tier = chosen
    inv[bid] -= 1
    if inv[bid] <= 0:
        del inv[bid]
    template = random.choice(PET_POOL[tier])
    p.setdefault("pets", {})
    seq = p.get("pet_seq", 0) + 1
    p["pet_seq"] = seq
    pet_id = str(seq)
    p["pets"][pet_id] = {
        "name": template["name"], "emoji": template["emoji"], "tier": tier,
        "level": 1, "exp": 0, "rate": template["rate"], "gear": None,
    }
    _save_player(uid, p)
    tier_label = PET_TIER_LABEL[tier]
    parts = [
        ("🏹 SĂN BẮT THÀNH CÔNG! 🏹\n", None),
        (f"{DIV}\n  Đạo hữu đã thu phục được: ", None),
        (f"{template['emoji']} {template['name']} ({tier_label})", COLOR_GREEN),
        (f"\n  💠 Tốc độ sinh Linh Thạch: {template['rate']} LT/phút\n", None),
        (f"  📜 Xem chuồng: {_cc(self)} pet list\n{DIV}", None),
    ]
    _reply_colored(self, data, userId, threadId, type, parts)
def _pet_list(self, data, userId, threadId, type, p):
    ordered = _pet_ordered(p)
    if not ordered:
        body = f"  🏚️ Chuồng thú trống không! Đi săn ngay ({_cc(self)} pet hunt)."
        self.replyMessageStyle(_msg_box("🏚️", "CHUỒNG LINH THÚ", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    slots = _pet_thuvuc_slots(p)
    busy_ids = {s["pet_id"] for s in slots if s}
    parts = [(f"🐾 CHUỒNG LINH THÚ CỦA ĐẠO HỮU 🐾\n{DIV}\n", None)]
    for i, (pet_id, pet) in enumerate(ordered, 1):
        tier_label = PET_TIER_LABEL.get(pet.get("tier", 1), "Thường")
        status = "🏝️ Đang ở Thú Vực" if pet_id in busy_ids else "✅ Sẵn sàng"
        rate = _pet_effective_rate(pet)
        parts.append((f"  [{i}] {pet['emoji']} {pet['name']} ", None))
        parts.append((f"({tier_label})", COLOR_YELLOW))
        parts.append((f" Lv.{pet.get('level',1)}\n      💠 {round(rate,3)} LT/phút | {status}\n\n", None))
    parts.append((f"  Gửi đi tu luyện: {_cc(self)} pet thuvuc gui [STT]\n{DIV}", None))
    _reply_colored(self, data, userId, threadId, type, parts)
def _pet_info(self, data, userId, threadId, type, p, args):
    if not args or not args[0].isdigit():
        body = f"  Cú pháp: {_cc(self)} pet info [STT]\n  Xem STT tại {_cc(self)} pet list"
        self.replyMessageStyle(_msg_box("❌", "THÔNG TIN LINH THÚ", body), data, threadId, type, color="r", title="", userId=userId)
        return
    ordered = _pet_ordered(p)
    idx = int(args[0]) - 1
    if not (0 <= idx < len(ordered)):
        body = f"  STT không hợp lệ! Xem {_cc(self)} pet list."
        self.replyMessageStyle(_msg_box("❌", "THÔNG TIN LINH THÚ", body), data, threadId, type, color="r", title="", userId=userId)
        return
    pet_id, pet = ordered[idx]
    tier = pet.get("tier", 1)
    tier_label = PET_TIER_LABEL.get(tier, "Thường")
    level = pet.get("level", 1)
    exp_per_level = _pet_exp_per_level(tier)
    exp_cur = pet.get("exp", 0) % exp_per_level
    element = _pet_element(pet)
    atk, dfn, hp = _pet_combat_stats(pet)
    gear_id = pet.get("gear")
    gear_item = _pet_shop_item_by_id(gear_id) if gear_id else None
    gear_line = f"{gear_item['emoji']} {gear_item['name']}" if gear_item else "Trống"
    caption = (
        f"🐉 THÔNG TIN LINH THÚ 🐉\n{DIV}\n"
        f"Tên: {pet['emoji']} {pet['name']}\n"
        f"Phẩm chất: {tier_label}\n"
        f"Hệ: {element['name']}\n"
        f"Cấp độ: {level} ({_format_num(exp_cur)}/{_format_num(exp_per_level)} EXP)\n"
        f"Độ No: 100/100\n{DIV}\n"
        f"Trang Bị: {gear_line}\n{DIV}\n"
        f"Công kích: {_format_num(atk)}\n"
        f"Phòng thủ: {_format_num(dfn)}\n"
        f"Sinh lực: {_format_num(hp)}\n"
        f"💠 Tốc độ sinh Linh Thạch: {round(_pet_effective_rate(pet), 3)} LT/phút\n{DIV}\n"
        f"Nội Tại ({element['name']}): {element['noi_tai']}"
    )
    import tempfile
    tmp_fd, tmp_path = tempfile.mkstemp(suffix=".jpg")
    os.close(tmp_fd)
    try:
        img_w, img_h = _draw_pet_card(pet, atk, dfn, hp, exp_cur, tmp_path, exp_per_level=exp_per_level)
        try:
            self.sendLocalImage(tmp_path, threadId, type, width=img_w, height=img_h, message=Message(text=caption))
        except TypeError:
            self.sendLocalImage(tmp_path, threadId, type)
        return
    except Exception as e:
        print(f"[TuTien] pet_info image error: {e}")
    finally:
        try:
            os.remove(tmp_path)
        except Exception:
            pass
    self.replyMessageStyle(_msg_box("🐾", "THÔNG TIN LINH THÚ", caption), data, threadId, type, color="or", title="", userId=userId)
def _pet_feed(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if len(args) < 2 or not args[0].isdigit():
        body = f"  Cú pháp: {_cc(self)} pet an [STT Linh Thú] [ID đồ ăn]\n  VD: {_cc(self)} pet an 1 p_food_1"
        self.replyMessageStyle(_msg_box("❌", "CHO LINH THÚ ĂN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    ordered = _pet_ordered(p)
    idx = int(args[0]) - 1
    if not (0 <= idx < len(ordered)):
        body = f"  STT không hợp lệ! Xem {_cc(self)} pet list."
        self.replyMessageStyle(_msg_box("❌", "CHO LINH THÚ ĂN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    pet_id, pet = ordered[idx]
    food_key = args[1]
    food_item = _pet_shop_item_by_id(food_key)
    if food_item is None and food_key.isdigit():
        fidx = int(food_key) - 1
        if 0 <= fidx < len(PET_SHOP_ITEMS):
            food_item = PET_SHOP_ITEMS[fidx]
    if not food_item or food_item.get("type") != "food":
        body = f"  Vật phẩm '{food_key}' không phải đồ ăn hợp lệ!"
        self.replyMessageStyle(_msg_box("❌", "CHO LINH THÚ ĂN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    inv = p.get("pet_inventory", {})
    if inv.get(food_item["id"], 0) <= 0:
        body = f"  Đạo hữu không có {food_item['name']} trong túi! Mua tại {_cc(self)} pet shop."
        self.replyMessageStyle(_msg_box("❌", "CHO LINH THÚ ĂN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    inv[food_item["id"]] -= 1
    if inv[food_item["id"]] <= 0:
        del inv[food_item["id"]]
    old_level = pet.get("level", 1)
    _pet_apply_exp(pet, food_item["exp"])
    _save_player(uid, p)
    lvl_note = f"\n  ✨ Lên cấp! Lv.{old_level} → Lv.{pet['level']}" if pet["level"] > old_level else ""
    parts = [
        ("🍖 CHO ĂN THÀNH CÔNG! 🍖\n", None),
        (f"{DIV}\n  {pet['emoji']} {pet['name']} đã nhận +{_format_vn(food_item['exp'])} EXP!", None),
        (f"{lvl_note}\n{DIV}", None),
    ]
    _reply_colored(self, data, userId, threadId, type, parts)
def _pet_equip(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if len(args) < 2 or not args[0].isdigit():
        body = f"  Cú pháp: {_cc(self)} pet trangbi [STT Linh Thú] [ID trang bị]\n  VD: {_cc(self)} pet trangbi 1 p_gear_claw_1"
        self.replyMessageStyle(_msg_box("❌", "TRANG BỊ LINH THÚ", body), data, threadId, type, color="r", title="", userId=userId)
        return
    ordered = _pet_ordered(p)
    idx = int(args[0]) - 1
    if not (0 <= idx < len(ordered)):
        body = f"  STT không hợp lệ! Xem {_cc(self)} pet list."
        self.replyMessageStyle(_msg_box("❌", "TRANG BỊ LINH THÚ", body), data, threadId, type, color="r", title="", userId=userId)
        return
    pet_id, pet = ordered[idx]
    gear_key = args[1]
    gear_item = _pet_shop_item_by_id(gear_key)
    if gear_item is None and gear_key.isdigit():
        gidx = int(gear_key) - 1
        if 0 <= gidx < len(PET_SHOP_ITEMS):
            gear_item = PET_SHOP_ITEMS[gidx]
    if not gear_item or gear_item.get("type") != "gear":
        body = f"  Vật phẩm '{gear_key}' không phải trang bị Linh Thú hợp lệ!"
        self.replyMessageStyle(_msg_box("❌", "TRANG BỊ LINH THÚ", body), data, threadId, type, color="r", title="", userId=userId)
        return
    inv = p.get("pet_inventory", {})
    if inv.get(gear_item["id"], 0) <= 0:
        body = f"  Đạo hữu không có {gear_item['name']} trong túi! Mua tại {_cc(self)} pet shop."
        self.replyMessageStyle(_msg_box("❌", "TRANG BỊ LINH THÚ", body), data, threadId, type, color="r", title="", userId=userId)
        return
    inv[gear_item["id"]] -= 1
    if inv[gear_item["id"]] <= 0:
        del inv[gear_item["id"]]
    pet["gear"] = gear_item["id"]
    _save_player(uid, p)
    rate = gear_item.get("rate_pct", 0)
    stat_tag = f" (+{rate}% tốc độ)" if rate else ""
    parts = [
        ("🛡️ TRANG BỊ THÀNH CÔNG! 🛡️\n", None),
        (f"{DIV}\n  {pet['emoji']} {pet['name']} đã trang bị ", None),
        (f"{gear_item['emoji']} {gear_item['name']}", COLOR_GREEN),
        (f"{stat_tag}\n{DIV}", None),
    ]
    _reply_colored(self, data, userId, threadId, type, parts)
def _pet_thuvuc_cmd(self, data, userId, threadId, type, p, args):
    sub = args[0].lower() if args else ""
    if sub in ("gui", "send"):
        _pet_thuvuc_gui(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("rut", "thu", "withdraw"):
        _pet_thuvuc_rut(self, data, userId, threadId, type, p)
    else:
        _pet_thuvuc_status(self, data, userId, threadId, type, p)
def _pet_progress_bar(pct, width=10):
    filled = min(width, int(width * pct / 100))
    return "█" * filled + "░" * (width - filled)
def _pet_thuvuc_status(self, data, userId, threadId, type, p):
    slots = _pet_thuvuc_slots(p)
    now = int(time.time())
    parts = [
        ("🏝️ HỖN ĐỘN THÚ VỰC 🏝️\n", f"{COLOR_ORANGE}+b"),
        (f"{DIV}\n  Nơi Linh Thú hấp thụ hỗn độn khí để thu về Linh Thạch và EXP thụ động. (Hỗ trợ treo AFK)\n\n", None),
    ]
    any_slot = False
    for i, slot in enumerate(slots, 1):
        if slot:
            any_slot = True
            pet = p.get("pets", {}).get(slot["pet_id"])
            if not pet:
                parts.append((f"  {i}. (Linh Thú không còn tồn tại)\n\n", None))
                continue
            elapsed_min = max(0, (now - slot["start_ts"]) // 60)
            pct = min(100, elapsed_min / THUVUC_DURATION_MIN * 100)
            rate = _pet_effective_rate(pet)
            earned = int(rate * min(elapsed_min, THUVUC_DURATION_MIN))
            parts.append((f"  {i}. [Linh Thú] ", None))
            parts.append((f"{pet['emoji']} {pet['name']}\n", f"{COLOR_GREEN}+b"))
            parts.append((f"     [{_pet_progress_bar(pct)}] ", None))
            parts.append((f"{min(elapsed_min, THUVUC_DURATION_MIN)}/{THUVUC_DURATION_MIN} phút ({pct:.0f}%)\n", COLOR_YELLOW))
            parts.append(("     ⚡ Tốc độ: ", None))
            parts.append((f"{_format_vn(rate)} LT/ph", COLOR_ORANGE))
            parts.append((" | Đã kiếm: ", None))
            parts.append((f"{_format_vn(earned)} LT\n\n", COLOR_ORANGE))
        else:
            parts.append((f"  {i}. (Trống — dùng {_cc(self)} pet thuvuc gui [STT])\n\n", None))
    if not any_slot:
        parts.append(("  Thú Vực đang trống trải! Ngươi chưa gửi Linh Thú nào.\n\n", None))
    parts.append((f"  📤 Gửi: {_cc(self)} pet thuvuc gui [STT]  (STT xem ở {_cc(self)} pet list)\n", None))
    parts.append((f"  📥 Rút: {_cc(self)} pet thuvuc rut\n{DIV}", None))
    _reply_rich(self, data, userId, threadId, type, parts)
def _pet_thuvuc_gui(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if not args or not args[0].isdigit():
        body = f"  Cú pháp: {_cc(self)} pet thuvuc gui [STT]\n  Xem STT tại {_cc(self)} pet list."
        self.replyMessageStyle(_msg_box("❌", "GỬI VÀO THÚ VỰC", body), data, threadId, type, color="r", title="", userId=userId)
        return
    ordered = _pet_ordered(p)
    idx = int(args[0]) - 1
    if not (0 <= idx < len(ordered)):
        body = f"  STT không hợp lệ! Xem {_cc(self)} pet list."
        self.replyMessageStyle(_msg_box("❌", "GỬI VÀO THÚ VỰC", body), data, threadId, type, color="r", title="", userId=userId)
        return
    pet_id, pet = ordered[idx]
    slots = _pet_thuvuc_slots(p)
    if any(s and s["pet_id"] == pet_id for s in slots):
        body = f"  {pet['emoji']} {pet['name']} đã ở trong Thú Vực rồi!"
        self.replyMessageStyle(_msg_box("❌", "GỬI VÀO THÚ VỰC", body), data, threadId, type, color="r", title="", userId=userId)
        return
    free_idx = next((i for i, s in enumerate(slots) if s is None), None)
    if free_idx is None:
        body = f"  Thú Vực đã đầy ({THUVUC_SLOTS}/{THUVUC_SLOTS})! Hãy {_cc(self)} pet thuvuc rut trước."
        self.replyMessageStyle(_msg_box("❌", "GỬI VÀO THÚ VỰC", body), data, threadId, type, color="r", title="", userId=userId)
        return
    slots[free_idx] = {"pet_id": pet_id, "start_ts": int(time.time())}
    p["thuvuc"] = slots
    _save_player(uid, p)
    parts = [
        ("🏝️ Hỗn Độn Thú Vực:\n", f"{COLOR_ORANGE}+b"),
        (f"  ✨ Đã gửi [Linh Thú] ", None), (f"{pet['emoji']} {pet['name']}", f"{COLOR_GREEN}+b"),
        (" tiến vào Thú Vực bế quan!\n", None),
        (f"  ⏳ Thời gian tu luyện: {THUVUC_DURATION_MIN} phút | 💰 Tốc độ: ", None),
        (f"{round(_pet_effective_rate(pet),3)} LT/phút\n", COLOR_ORANGE),
        (f"  📥 Để triệu hồi về, dùng lệnh: ", None), (f"{_cc(self)} pet thuvuc rut", f"{COLOR_YELLOW}+b"),
    ]
    _reply_rich(self, data, userId, threadId, type, parts)
def _pet_thuvuc_rut(self, data, userId, threadId, type, p):
    uid = str(userId)
    slots = _pet_thuvuc_slots(p)
    now = int(time.time())
    results = []
    total_lt = 0
    for i, slot in enumerate(slots):
        if not slot:
            continue
        pet = p.get("pets", {}).get(slot["pet_id"])
        if not pet:
            slots[i] = None
            continue
        elapsed_min = max(0, (now - slot["start_ts"]) // 60)
        elapsed_min = min(elapsed_min, THUVUC_DURATION_MIN)
        if elapsed_min < 1:
            continue
        lt_gain = int(_pet_effective_rate(pet) * elapsed_min)
        exp_gain = lt_gain * 5
        _pet_apply_exp(pet, exp_gain)
        total_lt += lt_gain
        results.append((pet, elapsed_min, lt_gain, exp_gain))
        slots[i] = None
    if not results:
        body = "  Chưa có Linh Thú nào đủ điều kiện nhận thành quả (cần tối thiểu 1 phút tu luyện)!"
        self.replyMessageStyle(_msg_box("⚠️", "RÚT THÚ VỰC", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    p["stones"] = p.get("stones", 0) + total_lt
    p["thuvuc"] = slots
    _save_player(uid, p)
    parts = [(f"🏝️ TRIỆU HỒI TỪ HỖN ĐỘN THÚ VỰC 🏝️\n", f"{COLOR_ORANGE}+b"), (f"{DIV}\n\n", None)]
    for pet, elapsed_min, lt_gain, exp_gain in results:
        parts.append((f"  • Bế quan {elapsed_min} phút => [Linh Thú] ", None))
        parts.append((f"{pet['emoji']} {pet['name']}", f"{COLOR_GREEN}+b"))
        parts.append((" kiếm được: ", None))
        parts.append((f"{_format_vn(lt_gain)} LT", COLOR_ORANGE))
        parts.append((f", +{_format_vn(exp_gain)} EXP Thú 🎁\n", None))
    parts.append((f"\n  💰 Sinh lời tổng cộng: ", None))
    parts.append((_format_vn(total_lt), f"{COLOR_ORANGE}+b"))
    parts.append((" Linh Thạch\n  ✨ Linh thú đã được chuyển về chuồng an toàn!\n" + DIV, None))
    _reply_rich(self, data, userId, threadId, type, parts)
def _cmd_mine(self, data, userId, threadId, type, p):
    uid = str(userId)
    now = int(time.time())
    bang = _load_bang(p["bang"]) if p.get("bang") else None
    is_leader = bang and bang.get("leader") == uid
    cooldown = 30 if is_leader else 30
    if now - p.get("last_mine", 0) < cooldown:
        remain = cooldown - (now - p["last_mine"])
        body = (
            f"  ⛏️ Linh mạch cần thời gian phục hồi!\n"
            f"  Còn {remain}s nữa."
        )
        self.replyMessageStyle(
            _msg_box("⛏️", "KHAI THÁC LINH THẠCH", body),
            data, threadId, type, color="yl", title="", userId=userId
        )
        return
    roll = random.random()
    acc  = 0
    ev   = MINE_EVENTS[-1]
    for e in MINE_EVENTS:
        acc += e["chance"]
        if roll < acc:
            ev = e
            break
    stone_gain = int(random.randint(*ev["stone"]) * LT_EARN_MULT)
    realm = _get_realm(p.get("realm", 0))
    realm_bonus = int(realm["multiplier"] * 40 + realm.get("required_qi", 0) * 0.0000015)
    realm_note = ""
    if realm_bonus > 0:
        stone_gain += realm_bonus
        realm_note = f"\n  🌋 Linh khí cảnh giới ({realm['name']}): +{_format_vn(realm_bonus)} 💠"
    if p.get("bang_qi_bonus"):
        stone_gain = int(stone_gain * 1.05)
    tp_mine_pct = _tranphap_effect_pct(p, "mine")
    if tp_mine_pct:
        stone_gain += int(stone_gain * tp_mine_pct / 100)
    dan_mine_pct = _take_next_mine_bonus_pct(p)
    dan_mine_note = ""
    if dan_mine_pct:
        dan_bonus = int(stone_gain * dan_mine_pct / 100)
        stone_gain += dan_bonus
        dan_mine_note = f"\n  🍯 Tụ Khoáng Đan: +{dan_bonus} 💠 (+{dan_mine_pct:.0f}%)"
    weather_mult, weather_w = _weather_mine_mult(p)
    weather_note = ""
    if weather_mult != 1.0:
        before = stone_gain
        stone_gain = int(stone_gain * weather_mult)
        weather_note = f"\n  {weather_w['emoji']} Thời tiết {weather_w['name']}: {'+' if stone_gain>=before else ''}{stone_gain-before} 💠"
    p["stones"]    = p.get("stones", 0) + stone_gain
    p["last_mine"] = now
    _save_player(uid, p)
    body = (
        f"  {ev['msg'].format(n=stone_gain)}\n\n"
        f"  +{_format_vn(stone_gain)} 💠 linh thạch{realm_note}{dan_mine_note}{weather_note}\n"
        f"  Tổng: {_format_vn(p['stones'])} linh thạch"
    )
    self.replyMessageStyle(
        _msg_box("⛏️", "KHAI THÁC LINH THẠCH", body),
        data, threadId, type, color="or", title="", userId=userId
    )
def _pk_crit_chance(attacker, defender):
    base = 0.20 + attacker.get("crit_pct_equip", 0) / 100 - defender.get("crit_resist_pct_equip", 0) / 100
    return max(0.05, min(0.90, base))
def _pk_dmg_reduction(defender, attacker):
    net = defender.get("dmg_reduction_pct_equip", 0) / 100 - attacker.get("armor_pierce_pct_equip", 0) / 100
    return max(0.0, min(0.75, net))
def _simulate_pk_rounds(attacker, defender):
    a_hp_max, a_atk, a_def = _derive_stats(attacker)[0:3]
    d_hp_max, d_atk, d_def = _derive_stats(defender)[0:3]
    a_hp, d_hp = a_hp_max, d_hp_max
    a_dodge = _dodge_chance(attacker)
    d_dodge = _dodge_chance(defender)
    a_lifesteal, d_lifesteal = attacker.get("lifesteal_pct_equip", 0) / 100, defender.get("lifesteal_pct_equip", 0) / 100
    a_reflect,   d_reflect   = attacker.get("reflect_pct_equip", 0) / 100,   defender.get("reflect_pct_equip", 0) / 100
    a_fire_bonus, _, _ = _dihoa_power_bonus(attacker)
    d_fire_bonus, _, _ = _dihoa_power_bonus(defender)
    a_total_dmg = 0
    d_total_dmg = 0
    rounds_data = []
    hiep = 0
    MAX_HIEP = 50
    while a_hp > 0 and d_hp > 0 and hiep < MAX_HIEP:
        hiep += 1
        lines = []
        if random.random() < d_dodge:
            lines.append([
                ("  💨 [Hụt] ", f"{COLOR_YELLOW}+b"),
                (defender['name'], "b"), (" thân thủ như điện, né được đòn công của ", None),
                (attacker['name'], "b"), ("!", None),
            ])
        else:
            crit_a = random.random() < _pk_crit_chance(attacker, defender)
            a_dmg  = max(1, int(a_atk * random.uniform(0.85, 1.15)) - int(d_def * 0.35))
            if crit_a:
                a_dmg = int(a_dmg * random.uniform(2.0, 3.0))
            if a_fire_bonus:
                a_dmg = int(a_dmg * (1 + a_fire_bonus))
            a_dmg = max(1, int(a_dmg * (1 - _pk_dmg_reduction(defender, attacker))))
            d_hp -= a_dmg
            a_total_dmg += a_dmg
            heal = 0
            if a_lifesteal > 0:
                heal = int(a_dmg * a_lifesteal)
                a_hp = min(a_hp_max, a_hp + heal)
            heal_parts = [(" (Hút máu: +", COLOR_GREEN), (f"{_format_num(heal)} HP)", f"{COLOR_GREEN}+b")] if heal > 0 else []
            if crit_a:
                line = [
                    ("  ⚡ [CHÍ MẠNG] ", f"{COLOR_RED}+b"),
                    (attacker['name'], "b"), (" -> ", None), (defender['name'], "b"), (": ", None),
                    (f"{_format_num(a_dmg)}", f"{COLOR_ORANGE}+b"), (" 👻⚡", None),
                ] + heal_parts
            else:
                line = [
                    ("  🔸 ", None), (attacker['name'], "b"), (" -> ", None), (defender['name'], "b"), (": ", None),
                    (f"{_format_num(a_dmg)}", f"{COLOR_ORANGE}+b"),
                ] + heal_parts
            lines.append(line)
            if d_reflect > 0 and d_hp > 0:
                rdmg = int(a_dmg * d_reflect)
                a_hp -= rdmg
                d_total_dmg += rdmg
                lines.append([
                    ("  🛡️ [Phản Đòn] ", f"{COLOR_YELLOW}+b"),
                    (defender['name'], "b"), (" phản lại ", None),
                    (f"{_format_num(rdmg)} HP", f"{COLOR_ORANGE}+b"), ("!", None),
                ])
        if d_hp <= 0 or a_hp <= 0:
            rounds_data.append((hiep, lines))
            break
        if random.random() < a_dodge:
            lines.append([
                ("  💨 [Hụt] ", f"{COLOR_YELLOW}+b"),
                (attacker['name'], "b"), (" thân thủ như điện, né được đòn công của ", None),
                (defender['name'], "b"), ("!", None),
            ])
        else:
            crit_d = random.random() < _pk_crit_chance(defender, attacker)
            d_dmg  = max(1, int(d_atk * random.uniform(0.85, 1.15)) - int(a_def * 0.35))
            if crit_d:
                d_dmg = int(d_dmg * random.uniform(2.0, 3.0))
            if d_fire_bonus:
                d_dmg = int(d_dmg * (1 + d_fire_bonus))
            d_dmg = max(1, int(d_dmg * (1 - _pk_dmg_reduction(attacker, defender))))
            a_hp -= d_dmg
            d_total_dmg += d_dmg
            heal2 = 0
            if d_lifesteal > 0:
                heal2 = int(d_dmg * d_lifesteal)
                d_hp = min(d_hp_max, d_hp + heal2)
            heal_parts2 = [(" (Hút máu: +", COLOR_GREEN), (f"{_format_num(heal2)} HP)", f"{COLOR_GREEN}+b")] if heal2 > 0 else []
            if crit_d:
                line = [
                    ("  ⚡ [CHÍ MẠNG] ", f"{COLOR_RED}+b"),
                    (defender['name'], "b"), (" -> ", None), (attacker['name'], "b"), (": ", None),
                    (f"{_format_num(d_dmg)}", f"{COLOR_ORANGE}+b"), (" 👻⚡", None),
                ] + heal_parts2
            else:
                line = [
                    ("  🔸 ", None), (defender['name'], "b"), (" -> ", None), (attacker['name'], "b"), (": ", None),
                    (f"{_format_num(d_dmg)}", f"{COLOR_ORANGE}+b"),
                ] + heal_parts2
            lines.append(line)
            if a_reflect > 0 and a_hp > 0:
                rdmg2 = int(d_dmg * a_reflect)
                d_hp -= rdmg2
                a_total_dmg += rdmg2
                lines.append([
                    ("  🛡️ [Phản Đòn] ", f"{COLOR_YELLOW}+b"),
                    (attacker['name'], "b"), (" phản lại ", None),
                    (f"{_format_num(rdmg2)} HP", f"{COLOR_ORANGE}+b"), ("!", None),
                ])
        rounds_data.append((hiep, lines))
    timed_out = a_hp > 0 and d_hp > 0
    if timed_out:
        winner = "attacker" if a_total_dmg >= d_total_dmg else "defender"
    else:
        winner = "attacker" if d_hp <= 0 else "defender"
    a_final_hp = max(0, a_hp)
    d_final_hp = max(0, d_hp)
    SHOW_HEAD, SHOW_TAIL = 2, 2
    n = len(rounds_data)
    round_parts = []
    def _append_hiep(hiep_num, lines):
        round_parts.append((f"--- Hiệp {hiep_num} ---\n", "b"))
        for line in lines:
            round_parts.extend(line)
            round_parts.append(("\n", None))
        round_parts.append(("\n", None))
    if n <= SHOW_HEAD + SHOW_TAIL:
        for hiep_num, lines in rounds_data:
            _append_hiep(hiep_num, lines)
    else:
        for hiep_num, lines in rounds_data[:SHOW_HEAD]:
            _append_hiep(hiep_num, lines)
        round_parts.append((f"... ⚔️ (Hai bên giao chiến kịch liệt suốt {n} hiệp) ⚔️ ...\n\n", None))
        for hiep_num, lines in rounds_data[-SHOW_TAIL:]:
            _append_hiep(hiep_num, lines)
    return (winner, round_parts, a_final_hp, a_hp_max, d_final_hp, d_hp_max,
            a_total_dmg, d_total_dmg, hiep, timed_out)
def _resolve_pk_uy_ap(attacker, defender):
    a_realm = attacker.get("realm", 0)
    d_realm = defender.get("realm", 0)
    high_side = "attacker" if a_realm > d_realm else "defender"
    low_side  = "defender" if high_side == "attacker" else "attacker"
    low_p     = defender if low_side == "defender" else attacker
    low_name  = low_p["name"]
    high_name = attacker["name"] if high_side == "attacker" else defender["name"]
    skill = _equipped_phapbao_skill(low_p)
    countered = bool(skill) and random.random() < skill["counter_chance"]
    logs = [
        f"\n  ━━━━━🎯 UY ÁP ━━━━━\n"
        f"  Cách biệt cảnh giới quá lớn — {high_name} áp đảo hoàn toàn {low_name}!"
    ]
    if skill:
        logs.append(f"  {low_name} kích hoạt [{skill['name']}] để cưỡng lại...")
    if countered:
        winner_side = low_side
        logs.append(f"  ✨ {low_name} cưỡng thắng thành công, nhưng tự chịu trọng thương!")
        counter_note = "countered"
    else:
        winner_side = high_side
        logs.append(f"  {high_name} hạ gục {low_name} chỉ trong một chiêu!")
        counter_note = None
    a_wins = 1 if winner_side == "attacker" else 0
    d_wins = 1 if winner_side == "defender" else 0
    return winner_side, a_wins, d_wins, logs, counter_note
def _cmd_pk(self, data, userId, threadId, type, p, mentions):
    uid = str(userId)
    if _is_tu_tran(p):
        _send_colored_no_reply(self, threadId, type, [(_tu_tran_guard_text(), COLOR_RED)])
        return
    if _is_injured(p):
        body = "😰 Đạo hữu đang bị thương nặng, hãy hồi phục Sinh Lực trước!"
        _send_colored_no_reply(self, threadId, type, [(body, COLOR_YELLOW)])
        return
    if p.get("realm", 0) == 0:
        body = f"  Ngươi vẫn còn là Phàm Nhân, thân thể chưa tôi luyện Linh Khí, không thể công kích ai!\n  Hãy tu luyện tới ít nhất Ngưng Huyết mới có thể khiêu chiến."
        self.replyMessageStyle(
            _msg_box("⚠️", "THÁCH ĐẤU", body),
            data, threadId, type, color="yl", title="", userId=userId
        )
        return
    if not mentions:
        _help_pk(self, data, userId, threadId, type, p)
        return
    target_uid = str(mentions[0])
    if target_uid == uid:
        body = "  Không thể tự chiến với bản thân!"
        self.replyMessageStyle(
            _msg_box("⚔️", "THÁCH ĐẤU", body),
            data, threadId, type, color="r", title="", userId=userId
        )
        return
    target_p = _load_player(target_uid)
    if not target_p:
        body = "  Đạo hữu kia chưa bắt đầu tu tiên!"
        self.replyMessageStyle(
            _msg_box("⚔️", "THÁCH ĐẤU", body),
            data, threadId, type, color="r", title="", userId=userId
        )
        return
    if _is_tu_tran(target_p):
        body = f"  {target_p['name']} đang Tử Trận, không thể khiêu chiến lúc này!"
        _send_colored_no_reply(self, threadId, type, [(body, COLOR_RED)])
        return
    if _is_injured(target_p):
        body = "⚠️ Đối thủ đang thoi thóp!"
        _send_colored_no_reply(self, threadId, type, [(body, COLOR_YELLOW)])
        return
    if target_p.get("realm", 0) == 0:
        body = f"  {target_p['name']} vẫn còn là Phàm Nhân, chưa tôi luyện Linh Khí, không thể bị khiêu chiến!"
        _reply_colored(self, data, userId, threadId, type, [(body, COLOR_RED)])
        return
    PK_PENDING[target_uid] = {
        "challenger_uid":  uid,
        "challenger_name": p["name"],
        "target_name":     target_p["name"],
        "time":            int(time.time()),
    }
    my_cp    = _calc_combat_power(p)
    their_cp = _calc_combat_power(target_p)
    tier_gap = _realm_tier_gap(p, target_p)
    uy_ap_note = ""
    if tier_gap >= 3:
        higher_name = p['name'] if p.get("realm", 0) > target_p.get("realm", 0) else target_p['name']
        uy_ap_note = f"\n  ⚠️ Cách biệt {tier_gap} tiểu cảnh giới — {higher_name} có thể UY ÁP GIẾT NGƯỜI!\n"
    parts = [
        (f"⚔️ LỜI THÁCH ĐẤU ⚔️\n\n", f"{COLOR_ORANGE}+b"),
        (f"⚔️ {p['name']} muốn so tài với {target_p['name']}!\n", "b"),
        (f"⏳ Hiệu lực: ", None), ("60 giây", f"{COLOR_YELLOW}+b"), (".\n", None),
    ]
    if uy_ap_note.strip():
        parts.append((uy_ap_note.strip() + "\n", f"{COLOR_RED}+b"))
    cc = _cc(self)
    parts.append((f"👉 {target_p['name']}, hãy trả lời ", None))
    parts.append((f"{cc} pk ok", f"{COLOR_GREEN}+b"))
    parts.append((" để bắt đầu!\n", None))
    _reply_rich(self, data, userId, threadId, type, parts)
def _cmd_chapthu(self, data, userId, threadId, type, p):
    uid = str(userId)
    pending = PK_PENDING.get(uid)
    if not pending:
        body = "  Không có lời thách đấu nào đang chờ ngươi!"
        self.replyMessageStyle(
            _msg_box("⚔️", "THÁCH ĐẤU", body),
            data, threadId, type, color="yl", title="", userId=userId
        )
        return
    if int(time.time()) - pending["time"] > 60:
        del PK_PENDING[uid]
        body = "  Lời thách đấu đã hết hạn!"
        self.replyMessageStyle(
            _msg_box("⚔️", "THÁCH ĐẤU", body),
            data, threadId, type, color="yl", title="", userId=userId
        )
        return
    challenger_uid  = pending["challenger_uid"]
    challenger_p    = _load_player(challenger_uid)
    if not challenger_p:
        del PK_PENDING[uid]
        body = "  Người thách đấu không còn tồn tại!"
        self.replyMessageStyle(
            _msg_box("⚔️", "THÁCH ĐẤU", body),
            data, threadId, type, color="r", title="", userId=userId
        )
        return
    if _is_tu_tran(p) or _is_tu_tran(challenger_p):
        del PK_PENDING[uid]
        dead_name = p["name"] if _is_tu_tran(p) else challenger_p["name"]
        body = f"  {dead_name} đang Tử Trận, trận PK bị hủy!"
        _reply_colored(self, data, userId, threadId, type, [(body, COLOR_RED)])
        return
    del PK_PENDING[uid]
    tier_gap = _realm_tier_gap(challenger_p, p)
    if tier_gap >= 3:
        winner_side, a_wins, d_wins, round_logs, counter_note = _resolve_pk_uy_ap(challenger_p, p)
        round_log_parts = [(t + "\n", None) for t in round_logs]
        a_hp_max = _hp_max(challenger_p)
        d_hp_max = _hp_max(p)
        timed_out = False
        hiep_count = 1
        if winner_side == "attacker":
            a_final_hp, a_total_dmg = a_hp_max, d_hp_max
            d_final_hp, d_total_dmg = 0, 0
        else:
            a_final_hp, a_total_dmg = 0, 0
            d_final_hp, d_total_dmg = d_hp_max, a_hp_max
    else:
        counter_note = None
        (winner_side, round_log_parts, a_final_hp, a_hp_max,
         d_final_hp, d_hp_max, a_total_dmg, d_total_dmg,
         hiep_count, timed_out) = _simulate_pk_rounds(challenger_p, p)
    stone_bet = random.randint(10, 40)
    if winner_side == "attacker":
        winner_p   = challenger_p
        loser_p    = p
        winner_uid = challenger_uid
        loser_uid  = uid
        winner_final_hp, winner_hp_max = a_final_hp, a_hp_max
        loser_final_hp,  loser_hp_max  = d_final_hp, d_hp_max
        winner_total_dmg, loser_total_dmg = a_total_dmg, d_total_dmg
    else:
        winner_p   = p
        loser_p    = challenger_p
        winner_uid = uid
        loser_uid  = challenger_uid
        winner_final_hp, winner_hp_max = d_final_hp, d_hp_max
        loser_final_hp,  loser_hp_max  = a_final_hp, a_hp_max
        winner_total_dmg, loser_total_dmg = d_total_dmg, a_total_dmg
    actual_gain = min(stone_bet, loser_p.get("stones", 0))
    winner_p["stones"] = winner_p.get("stones", 0) + actual_gain
    loser_p["stones"]  = max(0, loser_p.get("stones", 0) - actual_gain)
    winner_p["pk_wins"]   = winner_p.get("pk_wins", 0) + 1
    loser_p["pk_losses"]  = loser_p.get("pk_losses", 0) + 1
    dmg, hp_after, moi_tu_tran = _apply_hp_damage(loser_p, PK_HP_LOSS_PCT)
    winner_hurt_note = None
    if counter_note == "countered":
        skill = _equipped_phapbao_skill(winner_p)
        hurt_mult = skill["hurt_mult"] if skill else 1.5
        hurt_pct = tuple(min(0.9, x * hurt_mult) for x in PK_HP_LOSS_PCT)
        wdmg, whp_after, w_tu_tran = _apply_hp_damage(winner_p, hurt_pct)
        w_hp_max = _hp_max(winner_p)
        winner_hurt_note = f"  🩸 {winner_p['name']} cưỡng thắng bằng [{skill['name'] if skill else 'Pháp Bảo'}], tự chịu trọng thương: mất {_format_num(wdmg)} Sinh Lực ({_format_num(whp_after)}/{_format_num(w_hp_max)} HP)"
        if w_tu_tran:
            winner_hurt_note += " ☠️ SUÝT TỬ TRẬN!"
    winner_p.pop("_noi_luc", None)
    loser_p.pop("_noi_luc", None)
    _save_player(winner_uid, winner_p)
    _save_player(loser_uid, loser_p)
    parts = [
        (f"⚔️ QUYẾT CHIẾN: {challenger_p['name']} vs {p['name']} ⚔️\n\n", f"{COLOR_ORANGE}+b"),
    ]
    parts += round_log_parts
    parts.append(("👊 ", None))
    parts.append((f"{loser_p['name']}", "b"))
    parts.append((": Còn ", None))
    parts.append((f"{_format_num(loser_final_hp)} HP", f"{COLOR_RED}+b"))
    parts.append((" | Tổng sát thương gây ra: ", None))
    parts.append((_format_num(loser_total_dmg), f"{COLOR_ORANGE}+b"))
    parts.append(("\n", None))
    parts.append(("🛡️ ", None))
    parts.append((f"{winner_p['name']}", "b"))
    parts.append((": Còn ", None))
    parts.append((f"{_format_num(winner_final_hp)}/{_format_num(winner_hp_max)} HP", f"{COLOR_GREEN}+b"))
    parts.append((" | Tổng sát thương gây ra: ", None))
    parts.append((_format_num(winner_total_dmg), f"{COLOR_ORANGE}+b"))
    parts.append(("\n\n", None))
    if tier_gap >= 3 and counter_note != "countered":
        win_label = f"👑 {winner_p['name']} UY ÁP GIẾT NGƯỜI!"
        win_reason = f"Cách biệt {tier_gap} tiểu cảnh giới, đối phương không thể kháng cự!"
    elif counter_note == "countered":
        win_label = f"✨ {winner_p['name']} CƯỠNG THẮNG!"
        win_reason = "Kích hoạt Pháp Bảo cưỡng thắng dù kém cảnh giới!"
    elif timed_out:
        win_label = f"🏆 {winner_p['name']} CHIẾN THẮNG!"
        win_reason = (f"Đại chiến kết thúc sau {hiep_count} hiệp, chiến thắng bằng tổng sát thương áp đảo: "
                      f"{_format_num(winner_total_dmg)} vs {_format_num(loser_total_dmg)}!")
    else:
        win_label = f"🏆 {winner_p['name']} CHIẾN THẮNG!"
        win_reason = "Đánh bại đối thủ hoàn toàn (đối thủ cạn kiệt sinh lực)!"
    parts.append((f"{win_label}\n", f"{COLOR_YELLOW}+b"))
    parts.append(("ℹ️ Lý do: ", None))
    parts.append((win_reason + "\n", f"{COLOR_GREEN}+b"))
    if timed_out:
        parts.append(("✅ KẾT QUẢ TỐT ĐẸP!\n", f"{COLOR_GREEN}+b"))
    top_realm   = max(challenger_p.get("realm", 0), p.get("realm", 0))
    realm_boost = 1 + top_realm * 0.08
    cam_ngo_exp = int(random.randint(300, 800) * realm_boost)
    rank_pts    = int(random.randint(30, 80) * realm_boost)
    parts.append((f"✨ CẢM NGỘ: {loser_p['name']} nhận ", None))
    parts.append((f"{cam_ngo_exp} EXP", f"{COLOR_YELLOW}+b"))
    parts.append(("!\n", None))
    parts.append((f"🏅 {winner_p['name']} nhận ", None))
    parts.append((f"+{rank_pts} điểm xếp hạng", f"{COLOR_GREEN}+b"))
    parts.append(("!\n", None))
    if winner_hurt_note:
        parts.append(("\n" + winner_hurt_note + "\n", f"{COLOR_RED}"))
    if moi_tu_tran:
        parts.append((f"\n☠️ {loser_p['name']} đã TỬ TRẬN! Dùng đan dược hồi Sinh Lực mới chiến đấu tiếp.", f"{COLOR_RED}+b"))
    loser_p["qi"] = loser_p.get("qi", 0) + cam_ngo_exp
    winner_p["pk_score"] = winner_p.get("pk_score", 0) + rank_pts
    today = _boss_today_str()
    if winner_p.get("pk_daily_date") != today:
        winner_p["pk_daily_date"] = today
        winner_p["pk_score_daily"] = 0
    winner_p["pk_score_daily"] = winner_p.get("pk_score_daily", 0) + rank_pts
    _save_player(winner_uid, winner_p)
    _save_player(loser_uid, loser_p)
    _reply_rich(self, data, userId, threadId, type, parts)
def _cmd_tuchoi(self, data, userId, threadId, type, p):
    uid = str(userId)
    pending = PK_PENDING.get(uid)
    if not pending:
        body = "  Không có lời thách đấu nào đang chờ ngươi!"
        self.replyMessageStyle(
            _msg_box("⚔️", "THÁCH ĐẤU", body),
            data, threadId, type, color="yl", title="", userId=userId
        )
        return
    del PK_PENDING[uid]
    body = (
        f"  {p['name']} đã từ chối lời thách đấu\n"
        f"  của {pending['challenger_name']}.\n\n"
        f"  Đạo hữu chưa muốn động thủ hôm nay... 😌"
    )
    self.replyMessageStyle(
        _msg_box("🚫", "TỪ CHỐI THÁCH ĐẤU", body),
        data, threadId, type, color="yl", title="", userId=userId
    )
KHO_PAGE_SIZE = 6
def _cmd_kho(self, data, userId, threadId, type, p, target_p=None, page=1):
    uid = str(userId)
    view_p = target_p if target_p else p
    is_other = target_p is not None
    title_name = f"TÚI ĐỒ CỦA ĐẠO HỮU — {view_p['name']}" if is_other else "TÚI ĐỒ CỦA ĐẠO HỮU"
    stones_lo  = view_p.get("stones", 0)
    stones_mid = view_p.get("stones_mid", 0)
    stones_hi  = view_p.get("stones_high", 0)
    tong_quy_doi = stones_lo + stones_mid * DOI_RATE + stones_hi * DOI_RATE * DOI_RATE
    parts = [(f"👜 {title_name} 👜\n", f"{COLOR_ORANGE}+b"), (f"{DIV}\n", None)]
    parts.append(("👑 Cực Phẩm LT: ", None))
    parts.append((_format_vn(stones_hi), f"{COLOR_ORANGE}+b"))
    parts.append(("\n💎 Trung Phẩm LT: ", None))
    parts.append((_format_vn(stones_mid), f"{COLOR_ORANGE}+b"))
    parts.append(("\n💰 Hạ Phẩm LT: ", None))
    parts.append((_format_vn(stones_lo), f"{COLOR_ORANGE}+b"))
    parts.append(("\n🌟 Tổng HP LT: ", None))
    parts.append((_format_vn(tong_quy_doi), f"{COLOR_RED}+b"))
    eq_fire_id = view_p.get("dihoa_equipped")
    if eq_fire_id:
        fire_item = _dihoa_by_id(eq_fire_id)
        if fire_item:
            tier = DIHOA_TIERS[fire_item["tier"]]
            lvl = view_p.get("dihoa", {}).get(eq_fire_id, {}).get("level", 1)
            parts.append((f"\n  {tier['emoji']} Dị Hỏa: ", None))
            parts.append((f"{fire_item['name']} Lv.{lvl}", COLOR_YELLOW))
    parts.append(("\n\n", None))
    inv_items = list(view_p.get("inventory", {}).items())
    total_pages = max(1, math.ceil(len(inv_items) / KHO_PAGE_SIZE))
    page = max(1, min(page, total_pages))
    start = (page - 1) * KHO_PAGE_SIZE
    chunk = inv_items[start:start + KHO_PAGE_SIZE]
    quick_ids = []
    if not chunk:
        parts.append(("  (Túi đồ trống)\n", None))
    else:
        for i, (item_id, qty) in enumerate(chunk, 1):
            item = _item_by_id(item_id)
            if not item:
                continue
            quick_ids.append(item_id)
            parts.append((f"[{i}] ID: {item_id} - {item['emoji']} ", None))
            parts.append((f"{item['name']}", "b"))
            parts.append((f" (x{qty})\n", None))
    if not is_other:
        KHO_LAST_LIST[uid] = {"ids": quick_ids, "ts": int(time.time())}
    if view_p.get("active_buff"):
        item = _item_by_id(view_p["active_buff"])
        if item:
            parts.append(("\n  🟢 Buff: ", None))
            parts.append((f"{item['emoji']} {item['name']}", COLOR_GREEN))
            parts.append((f" ({view_p.get('buff_uses',0)} lần còn)\n", None))
    parts.append((f"\nTrang {page}/{total_pages} | Xem trang tiếp: {_cc(self)} bag [trang]\n", None))
    if not is_other:
        parts.append((f"💡 Gõ {_cc(self)} [số_thứ_tự] để SỬ DỤNG TRANG BỊ nhanh!\n", None))
        parts.append((f"Sử dụng: {_cc(self)} use [ID]\n", None))
    parts.append((DIV, None))
    _reply_colored(self, data, userId, threadId, type, parts)
def _cmd_kho_quick(self, data, userId, threadId, type, p, num_str):
    uid = str(userId)
    last = KHO_LAST_LIST.get(uid)
    if not last or int(time.time()) - last["ts"] > KHO_LIST_TTL:
        return False
    if not (1 <= int(num_str) <= len(last["ids"])):
        return False
    item_id = last["ids"][int(num_str) - 1]
    _cmd_sudung(self, data, userId, threadId, type, p, [item_id])
    return True
def _cmd_sudung(self, data, userId, threadId, type, p, args, _skip_gear_block=False):
    uid = str(userId)
    if not args:
        body = f"  Cú pháp: {_cc(self)} use [số] hoặc {_cc(self)} use [tên]\n  VD: {_cc(self)} use 1  hoặc  {_cc(self)} use linh thảo cấp 1"
        self.replyMessageStyle(
            _msg_box("📦", "SỬ DỤNG VẬT PHẨM", body),
            data, threadId, type, color="yl", title="", userId=userId
        )
        return
    use_args = list(args)
    req_qty  = 1
    if len(use_args) >= 2 and use_args[-1].isdigit() and int(use_args[-1]) > 0:
        req_qty = int(use_args[-1])
        use_args = use_args[:-1]
    keyword_raw = " ".join(use_args).strip()
    keyword     = keyword_raw.lower()
    found_item  = None
    found_id    = None
    inv_items   = list(p.get("inventory", {}).items())
    for item_id, qty in inv_items:
        if keyword == item_id.lower():
            item = _item_by_id(item_id)
            if item:
                found_item = item
                found_id   = item_id
                break
    if not found_item and keyword.isdigit():
        idx = int(keyword) - 1
        if 0 <= idx < len(inv_items):
            found_id   = inv_items[idx][0]
            found_item = _item_by_id(found_id)
    if not found_item:
        for item_id, qty in inv_items:
            item = _item_by_id(item_id)
            if item and keyword in item["name"].lower():
                found_item = item
                found_id   = item_id
                break
    if not found_item:
        body = f"  Không tìm thấy vật phẩm '{' '.join(args)}' trong kho!"
        self.replyMessageStyle(
            _msg_box("❌", "VẬT PHẨM KHÔNG HỢP LỆ", body),
            data, threadId, type, color="r", title="", userId=userId
        )
        return
    if any(item["id"] == found_id for item in BMPB_FEED_SHOP):
        body = f"  {found_item['emoji']} {found_item['name']} là nguyên liệu Bản Mệnh Pháp Bảo!\n  Dùng {_cc(self)} bmpb an [ID] để nạp cho Pháp Bảo, không dùng được qua lệnh use."
        self.replyMessageStyle(
            _msg_box("❌", "KHÔNG THỂ DÙNG", body),
            data, threadId, type, color="r", title="", userId=userId
        )
        return
    if found_id in _gear_equip_id_pool() and not _skip_gear_block:
        body = f"  {found_item['emoji']} {found_item['name']} là Vũ Khí/Trang Bị!\n  Dùng {_cc(self)} trangbi [ID] để trang bị, không dùng được qua lệnh use."
        self.replyMessageStyle(
            _msg_box("❌", "KHÔNG THỂ DÙNG", body),
            data, threadId, type, color="r", title="", userId=userId
        )
        return
    is_pet = any(item["id"] == found_id for item in THU_CUNG_SHOP)
    is_thap_gear = found_id in ("thap_1", "thap_3", "thap_4", "thap_6", "thap_7")
    is_phao = any(item["id"] == found_id for item in PHAO_BAO_SHOP) or is_thap_gear or found_id in CHODEN_GEAR_IDS or found_id in LUYENKHI_GEAR_IDS
    is_thap_egg = found_id == "thap_5"
    is_congphap = any(item["id"] == found_id for item in CONG_PHAP_SHOP)
    stackable = not (is_pet or is_phao or is_congphap)
    have_qty = p.get("inventory", {}).get(found_id, 0)
    qty = max(1, min(req_qty, have_qty)) if stackable else 1
    p["inventory"][found_id] = have_qty - qty
    if p["inventory"][found_id] <= 0:
        del p["inventory"][found_id]
    result_text = ""
    if is_thap_egg:
        hatched_list = []
        for _ in range(qty):
            hatched = random.choice(THU_CUNG_SHOP)
            p.setdefault("inventory", {})[hatched["id"]] = p["inventory"].get(hatched["id"], 0) + 1
            hatched_list.append(hatched)
        _save_player(uid, p)
        lines = "\n".join(f"  ✨ {h['emoji']} {h['name']}" for h in hatched_list)
        body = (
            f"  🥚 {qty}x Trứng Pet Thần Ma rung động rồi nứt ra!\n\n"
            f"{lines}\n\n"
            f"  📦 Đã vào kho, dùng {_cc(self)} use [ID] để thu nhận làm bạn đồng hành."
        )
        self.replyMessageStyle(_msg_box("✅", "ẤP TRỨNG THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    if is_congphap:
        cp_item = _cong_phap_by_id(found_id)
        already_learned = found_id in p.get("cong_phap_hoc", [])
        if not already_learned:
            p.setdefault("cong_phap_hoc", []).append(found_id)
        effect_text = _cong_phap_effect_text(cp_item, p.get("dao"))
        _save_player(uid, p)
        title = "LĨNH NGỘ THÀNH CÔNG" if not already_learned else "ÔN LUYỆN CÔNG PHÁP"
        emoji = "✨" if not already_learned else "📖"
        parts = [
            (f"{emoji} {title} {emoji}\n{DIV}\n  Đạo hữu đã lĩnh ngộ được ", None),
            (cp_item["name"], COLOR_GREEN if not already_learned else COLOR_YELLOW),
            ("!\n\n  Hiệu quả: ", None),
            (effect_text, COLOR_ORANGE),
            (f"\n\n  📖 Tổng Công Pháp đã học: {len(p.get('cong_phap_hoc', []))}\n{DIV}", None),
        ]
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    if is_pet:
        old_pet_id = p.get("pet")
        if old_pet_id and old_pet_id != found_id:
            old_pet = _item_by_id(old_pet_id)
            if old_pet:
                p["atk"] = max(10, p.get("atk", 10) - old_pet.get("atk_bonus", 0))
                p["def"] = max(10, p.get("def", 10) - old_pet.get("def_bonus", 0))
        if old_pet_id != found_id:
            p["atk"] = p.get("atk", 10) + found_item.get("atk_bonus", 0)
            p["def"] = p.get("def", 10) + found_item.get("def_bonus", 0)
        p["pet"] = found_id
        p["pet_bonus_synced"] = True
        stat_parts = []
        if found_item.get("atk_bonus"):
            stat_parts.append(f"⚔️+{found_item['atk_bonus']}")
        if found_item.get("def_bonus"):
            stat_parts.append(f"🛡️+{found_item.get('def_bonus',0)}")
        _save_player(uid, p)
        parts = [
            ("🐾 Đã mang theo ", COLOR_GREEN), (f"{found_item['emoji']} {found_item['name']}", COLOR_ORANGE), ("!", COLOR_GREEN),
        ]
        if stat_parts:
            parts.append((" (" + " ".join(stat_parts) + ")", None))
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    elif is_phao:
        if found_item.get("ma_dao") and p.get("dao") != "ma":
            self.sendMessage(Message(text="⚠️ Đạo Hữu đâu phải người Ma Đạo"), threadId, type)
            return
        old_eq = list(p.get("equipment", []))
        new_slot = _equip_slot_key(found_item)
        new_eq = []
        for eid in old_eq:
            old_item = _item_by_id(eid)
            if not old_item:
                new_eq.append(eid)
                continue
            if _equip_slot_key(old_item) == new_slot and eid != found_id:
                _apply_equip_bonus(p, old_item, sign=-1)
                continue
            new_eq.append(eid)
        if found_id not in new_eq:
            new_eq.append(found_id)
        p["equipment"] = new_eq
        _apply_equip_bonus(p, found_item, sign=1)
        stat_parts = _equip_stat_tags(found_item)
        madao_note = ""
        _save_player(uid, p)
        parts = [
            ("🛡️ Đã trang bị ", COLOR_GREEN), (f"{found_item['emoji']} {found_item['name']}", COLOR_ORANGE),
            (f" vào ô {_EQUIP_SLOT_LABEL[new_slot]}!", COLOR_GREEN),
        ]
        if stat_parts:
            parts.append((" (" + " ".join(stat_parts) + ")", None))
        if madao_note:
            parts.append((madao_note, COLOR_RED))
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    elif found_item.get("hm_reroll"):
        dao_key = p.get("dao")
        if not dao_key:
            body = f"  Ngươi cần chọn Đạo trước khi có Huyết Mạch để đổi!"
            self.replyMessageStyle(_msg_box("❌", "NGỌC ĐỔI HUYẾT MẠCH", body), data, threadId, type, color="r", title="", userId=userId)
            p.setdefault("inventory", {})[found_id] = p["inventory"].get(found_id, 0) + qty
            return
        old_id  = next(iter(p.get("huyet_mach", {})), None)
        old_item = _huyet_mach_by_id(old_id)
        cur_id = old_id
        for _ in range(qty):
            cur_id = _roll_huyet_mach(dao_key, exclude_id=cur_id)
        _assign_huyet_mach(p, cur_id)
        new_item = _huyet_mach_by_id(cur_id)
        _save_player(uid, p)
        parts = [
            ("💎 Đã dùng ", None),
            (f"{qty}x {found_item['name']}", "b"),
            ("!\n", None),
        ]
        if old_item:
            parts.append((f"  {old_item['emoji']} {old_item['name']} ➜ ", None))
        else:
            parts.append(("  ", None))
        parts.append((f"{new_item['emoji']} {new_item['name']}", COLOR_GREEN))
        parts.append((f"\n  {new_item['desc']}", None))
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    elif found_item.get("tc_reroll"):
        old_id = p.get("the_chat_id")
        old_item = _the_chat_by_id(old_id)
        new_id = old_id
        for _ in range(qty):
            new_id = _roll_the_chat_reroll(exclude_id=new_id)
        p["the_chat_id"] = new_id
        new_item = _the_chat_by_id(new_id)
        _save_player(uid, p)
        parts = [
            ("🧬 Đã dùng ", None),
            (f"{qty}x {found_item['name']}", "b"),
            ("!\n", None),
        ]
        if old_item:
            parts.append((f"  {old_item['emoji']} {old_item['name']} ({old_item['rarity']}) ➜ ", None))
        else:
            parts.append(("  ", None))
        parts.append((f"{new_item['emoji']} {new_item['name']} ({new_item['rarity']})", COLOR_GREEN))
        parts.append((f"\n  {new_item['desc']}", None))
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    elif found_item.get("tay_tuy_reroll"):
        old_tc_id = p.get("the_chat_id")
        old_lc_id = p.get("linh_can_id")
        new_tc_id = old_tc_id
        new_lc_id = old_lc_id
        got_ultra = False
        for _ in range(qty):
            new_tc_id = _roll_the_chat_tay_tuy(exclude_id=new_tc_id)
            new_lc_id = _roll_linh_can_reroll(exclude_id=new_lc_id)
            if new_tc_id in TAY_TUY_ULTRA_IDS:
                got_ultra = True
        p["the_chat_id"] = new_tc_id
        p["linh_can_id"] = new_lc_id
        _save_player(uid, p)
        parts = [
            ("🌀 ", None),
            (found_item["name"], f"{COLOR_ORANGE}+b"),
            (
                f" đã phát huy tác dụng! Căn cốt và cơ thể đạo hữu đã thay đổi. "
                f"Hãy sử dụng {_cc(self)}tuluyen status để kiểm tra!",
                None,
            ),
        ]
        if got_ultra:
            parts.append((
                "\n\n⚡⚡⚡ Trời đất biến sắc, một luồng khí tức kinh thiên động địa bộc phát từ cơ thể đạo hữu...!",
                f"{COLOR_ORANGE}+b",
            ))
        _reply_rich(self, data, userId, threadId, type, parts)
        return
    elif found_item.get("qi_instant", 0) > 0:
        realm_scale = (1 + p.get("realm", 0) * 0.25) if found_item.get("qi_scale_realm") else 1
        total_qi = int(found_item["qi_instant"] * qty * QI_EARN_MULT * realm_scale)
        p["qi"]       += total_qi
        p["qi_total"] += total_qi
        result_text = f"  ✦ Đã dùng {qty}x! +{_format_num(total_qi)} linh khí ngay lập tức!"
    elif found_item.get("the_luc_instant", 0) > 0:
        before = p.get("the_luc", BICANH_THELUC_MAX)
        p["the_luc"] = min(BICANH_THELUC_MAX, before + found_item["the_luc_instant"] * qty)
        gained = p["the_luc"] - before
        _save_player(uid, p)
        parts = [
            ("💊 Đã dùng ", None),
            (f"{qty}x {found_item['name']}", "b"),
            ("! ", None),
            (f"Hồi phục +{gained} Thể Lực", COLOR_GREEN),
            (f".\n  🔋 Thể Lực hiện tại: {p['the_luc']}/{BICANH_THELUC_MAX}", None),
        ]
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    elif found_item.get("hp_pct_instant", 0) > 0 or found_item.get("cure_tu_tran"):
        hp_max  = _hp_max(p)
        heal_amount = int(hp_max * found_item.get("hp_pct_instant", 0) / 100) * qty
        was_dead = _is_tu_tran(p)
        gained, hp_after = _heal_hp(p, heal_amount, cure_tu_tran=found_item.get("cure_tu_tran", False))
        if found_item.get("injury_cure"):
            p["injury_until"] = 0
        _save_player(uid, p)
        parts = [
            ("💊 Đã dùng ", None),
            (f"{qty}x {found_item['name']}", "b"),
            ("! ", None),
            (f"Hồi phục +{_format_num(gained)} Sinh Lực", COLOR_GREEN),
            (f" ({_format_num(hp_after)}/{_format_num(hp_max)} HP).", None),
        ]
        if found_item.get("cure_tu_tran") and was_dead:
            parts.append(("\n☠️➡️✅ Đã giải trừ Tử Trận, có thể PK/đánh Boss trở lại!", COLOR_GREEN))
        if found_item.get("injury_cure"):
            parts.append(("\n🩹 Đã chữa khỏi Trọng Thương.", COLOR_GREEN))
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    elif found_item.get("dotpha_insight", 0) > 0:
        before = p.get("bq_insight", 0)
        p["bq_insight"] = min(BQ_INSIGHT_CAP, before + found_item["dotpha_insight"] * qty)
        gained = p["bq_insight"] - before
        _save_player(uid, p)
        parts = [
            ("💊 Đã dùng ", None),
            (f"{qty}x {found_item['name']}", "b"),
            ("! ", None),
            (f"Miễn +{gained} lượt", COLOR_GREEN),
            (f" tẩu hỏa nhập ma khi tự động đột phá.", None),
            (f"\n  ☯️ Tổng miễn tẩu hỏa hiện có: {p['bq_insight']} (trần {BQ_INSIGHT_CAP})", COLOR_YELLOW),
        ]
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    elif found_item.get("dotpha_rate_pct", 0) > 0:
        before = _dp_rate_pct(p)
        p["dp_rate_pct"] = min(BONUS_PCT_CAP, p.get("dp_rate_pct", 0) + found_item["dotpha_rate_pct"] * qty)
        gained = p["dp_rate_pct"] - before
        _save_player(uid, p)
        parts = [
            ("💊 Đã dùng ", None),
            (f"{qty}x {found_item['name']}", "b"),
            ("! ", None),
            (f"Tăng +{gained}%", COLOR_GREEN),
            (f" tỉ lệ đột phá thành công (cộng dồn).", None),
            (f"\n  ☯️ Tổng tỉ lệ cộng dồn hiện có: +{p['dp_rate_pct']}% (trần {BONUS_PCT_CAP}%)", COLOR_YELLOW),
        ]
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    elif found_item.get("bq_bonus_pct", 0) > 0:
        p["next_bq_bonus_pct"] = min(BONUS_PCT_CAP, p.get("next_bq_bonus_pct", 0) + found_item["bq_bonus_pct"] * qty)
        _save_player(uid, p)
        parts = [
            ("💊 Đã dùng ", None),
            (f"{qty}x {found_item['name']}", "b"),
            ("! ", None),
            (f"Tăng {found_item['bq_bonus_pct'] * qty}%", COLOR_GREEN),
            (f" hiệu quả tu luyện cho lần Bế Quan tiếp theo.", None),
            (f"\n  Tổng cộng dồn: +{p['next_bq_bonus_pct']}% (trần {BONUS_PCT_CAP}%)", COLOR_YELLOW),
        ]
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    elif found_item.get("bicanh_bonus_pct", 0) > 0:
        p["next_bicanh_bonus_pct"] = min(BONUS_PCT_CAP, p.get("next_bicanh_bonus_pct", 0) + found_item["bicanh_bonus_pct"] * qty)
        _save_player(uid, p)
        parts = [
            ("💊 Đã dùng ", None),
            (f"{qty}x {found_item['name']}", "b"),
            ("! ", None),
            (f"Hiệu ứng Bí Cảnh tăng {found_item['bicanh_bonus_pct'] * qty}%.", COLOR_GREEN),
            (f"\n  Tổng cộng dồn: +{p['next_bicanh_bonus_pct']}% (trần {BONUS_PCT_CAP}%)", COLOR_YELLOW),
        ]
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    elif found_item.get("bq_stone_bonus_pct", 0) > 0:
        p["next_bq_stone_bonus_pct"] = min(BONUS_PCT_CAP, p.get("next_bq_stone_bonus_pct", 0) + found_item["bq_stone_bonus_pct"] * qty)
        _save_player(uid, p)
        parts = [
            ("💊 Đã dùng ", None),
            (f"{qty}x {found_item['name']}", "b"),
            ("! ", None),
            (f"Tăng {found_item['bq_stone_bonus_pct'] * qty}%", COLOR_GREEN),
            (f" Linh Thạch nhận được cho lần Bế Quan tiếp theo.", None),
            (f"\n  Tổng cộng dồn: +{p['next_bq_stone_bonus_pct']}% (trần {BONUS_PCT_CAP}%)", COLOR_YELLOW),
        ]
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    elif found_item.get("mine_bonus_pct", 0) > 0:
        p["next_mine_bonus_pct"] = min(BONUS_PCT_CAP, p.get("next_mine_bonus_pct", 0) + found_item["mine_bonus_pct"] * qty)
        _save_player(uid, p)
        parts = [
            ("💊 Đã dùng ", None),
            (f"{qty}x {found_item['name']}", "b"),
            ("! ", None),
            (f"Tăng {found_item['mine_bonus_pct'] * qty}%", COLOR_GREEN),
            (f" Linh Thạch nhận được cho lần Khai Thác tiếp theo.", None),
            (f"\n  Tổng cộng dồn: +{p['next_mine_bonus_pct']}% (trần {BONUS_PCT_CAP}%)", COLOR_YELLOW),
        ]
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    elif found_item.get("exp_rate_pct", 0) > 0:
        now = int(time.time())
        cur_until = p.get("exp_rate_until", 0)
        base_ts = cur_until if cur_until > now else now
        p["exp_rate_until"] = base_ts + found_item.get("exp_rate_minutes", 0) * 60 * qty
        p["exp_rate_pct"]   = max(p.get("exp_rate_pct", 0), found_item["exp_rate_pct"])
        remain_min = int((p["exp_rate_until"] - now) / 60)
        _save_player(uid, p)
        parts = [
            (f"{found_item['emoji']} Đã sử dụng {qty}x {found_item['name']}!\n", None),
            (f"  Tổng chỉ số hiện tại: EXP Rate +{p['exp_rate_pct']}%\n", COLOR_GREEN),
            (f"  Đã cộng dồn {remain_min} phút.", COLOR_YELLOW),
        ]
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    elif found_item.get("qi_bonus", 0) > 0:
        cur_uses = p.get("buff_uses", 0)
        cur_item = _item_by_id(p["active_buff"]) if p.get("active_buff") else None
        if cur_item and cur_uses > 0:
            if found_item["qi_bonus"] > cur_item.get("qi_bonus", 0):
                p["active_buff"] = found_item["id"]
            p["buff_uses"] = cur_uses + 5 * qty
        else:
            p["active_buff"] = found_item["id"]
            p["buff_uses"]   = 5 * qty
        applied_item = _item_by_id(p["active_buff"])
        result_text = f"  ✦ Đã dùng {qty}x! Buff +{_format_num(applied_item['qi_bonus'])} LK, còn {p['buff_uses']} lần tu luyện (đã cộng dồn)!"
    elif found_id in RUONG_REWARD:
        cfg = RUONG_REWARD[found_id]
        total_lt, total_qi = 0, 0
        pill_names, rare_names = {}, {}
        for _ in range(qty):
            total_lt += random.randint(*cfg["lt"])
            total_qi += random.randint(*cfg["qi"])
            if cfg["pill_pool"] and random.random() < cfg["pill_chance"]:
                pill = random.choice(cfg["pill_pool"])
                p.setdefault("inventory", {})[pill["id"]] = p["inventory"].get(pill["id"], 0) + 1
                pill_names[pill["name"]] = pill_names.get(pill["name"], 0) + 1
            if random.random() < cfg["rare_chance"]:
                rare = random.choice(BICANH_RARE_LOOT)
                p.setdefault("inventory", {})[rare["id"]] = p["inventory"].get(rare["id"], 0) + 1
                rare_names[rare["name"]] = rare_names.get(rare["name"], 0) + 1
        p["stones"]   = p.get("stones", 0) + total_lt
        total_qi       = int(total_qi * QI_EARN_MULT)
        p["qi"]        = p.get("qi", 0) + total_qi
        p["qi_total"]   = p.get("qi_total", 0) + total_qi
        _save_player(uid, p)
        extra_lines = []
        if pill_names:
            extra_lines.append("  💊 Đan xịn: " + ", ".join(f"{n} x{c}" for n, c in pill_names.items()))
        if rare_names:
            extra_lines.append("  🔯 Cơ Duyên: " + ", ".join(f"{n} x{c}" for n, c in rare_names.items()))
        extra_text = ("\n" + "\n".join(extra_lines)) if extra_lines else ""
        parts = [
            ("🎁 Đã mở ", None), (f"{qty}x {cfg['name']}", "b"), ("!\n\n", None),
            (f"  💠 +{_format_num(total_lt)} Linh Thạch\n", COLOR_ORANGE),
            (f"  💧 +{_format_num(total_qi)} Linh Khí", COLOR_GREEN),
            (extra_text, COLOR_YELLOW),
        ]
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    _save_player(uid, p)
    body = (
        f"  {found_item['emoji']} {found_item['name']}\n\n"
        f"{result_text}\n\n"
        f"  💧 Linh khí: {_format_num(p['qi'])}"
    )
    self.replyMessageStyle(
        _msg_box("✅", "SỬ DỤNG THÀNH CÔNG", body),
        data, threadId, type, color="gr", title="", userId=userId
    )
def _use_category_check(p, args, id_pool, cat_label):
    if not args:
        return None, None
    use_args = list(args)
    if len(use_args) >= 2 and use_args[-1].isdigit() and int(use_args[-1]) > 0:
        use_args = use_args[:-1]
    keyword = " ".join(use_args).strip().lower()
    inv_items = list(p.get("inventory", {}).items())
    for item_id, qty in inv_items:
        if keyword == item_id.lower():
            return (item_id in id_pool), item_id
    if keyword.isdigit():
        idx = int(keyword) - 1
        if 0 <= idx < len(inv_items):
            item_id = inv_items[idx][0]
            return (item_id in id_pool), item_id
    for item_id, qty in inv_items:
        item = _item_by_id(item_id)
        if item and keyword in item["name"].lower():
            return (item_id in id_pool), item_id
    return None, None
def _cmd_use_category(self, data, userId, threadId, type, p, args, id_pool, cat_label, cat_cmd):
    if not args:
        body = f"  Cú pháp: {_cc(self)} {cat_cmd} [số] hoặc {_cc(self)} {cat_cmd} [tên]\n  (Chỉ áp dụng cho nhóm: {cat_label})"
        self.replyMessageStyle(_msg_box("📦", f"SỬ DỤNG {cat_label.upper()}", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    ok, found_id = _use_category_check(p, args, id_pool, cat_label)
    if ok is False:
        item = _item_by_id(found_id)
        name = f"{item['emoji']} {item['name']}" if item else found_id
        body = f"  {name} không thuộc nhóm {cat_label}!\n  Dùng {_cc(self)} use [ID] nếu muốn dùng vật phẩm khác nhóm."
        self.replyMessageStyle(_msg_box("❌", "SAI NHÓM VẬT PHẨM", body), data, threadId, type, color="r", title="", userId=userId)
        return
    _cmd_sudung(self, data, userId, threadId, type, p, args, _skip_gear_block=True)
def _gear_equip_id_pool():
    return ({i["id"] for i in PHAO_BAO_SHOP} | {"thap_1", "thap_3", "thap_4", "thap_6", "thap_7"}
            | set(CHODEN_GEAR_IDS) | set(LUYENKHI_GEAR_IDS))
def _cmd_trangbi_use(self, data, userId, threadId, type, p, args):
    _cmd_use_category(self, data, userId, threadId, type, p, args, _gear_equip_id_pool(), "Vũ Khí/Trang Bị", "trangbi")
def _shop_dihoa(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    page, rest = _parse_shop_page_strict(args)
    if rest:
        id_key = rest[0].strip().lower()
        item_by_id = next((it for it in DIHOA_SHOP if it["id"].lower() == id_key), None)
        if item_by_id:
            _buy_dihoa(self, data, userId, threadId, type, p, item_by_id)
            return
    idx, qty = _parse_shop_args(rest)
    if idx is not None and 0 <= idx < len(DIHOA_SHOP):
        _buy_dihoa(self, data, userId, threadId, type, p, DIHOA_SHOP[idx])
        return
    PAGE_SIZE = 6
    total_pages = math.ceil(len(DIHOA_SHOP) / PAGE_SIZE)
    page = min(page, total_pages)
    start = (page - 1) * PAGE_SIZE
    chunk = list(enumerate(DIHOA_SHOP, 1))[start:start + PAGE_SIZE]
    owned = p.get("dihoa", {})
    parts = [
        (f"🔥 HỎA ĐỈNH CÁC · DỊ HỎA (Trang {page}/{total_pages})\n{DIV}\n", None),
        ("  💰 Hạ Phẩm LT: ", None), (f"{_format_num(p.get('stones',0))}\n", COLOR_ORANGE),
        ("  💎 Trung Phẩm LT: ", None), (f"{_format_num(p.get('stones_mid',0))}\n", COLOR_ORANGE),
        ("  👑 Cực Phẩm LT: ", None), (f"{_format_num(p.get('stones_high',0))}\n\n", COLOR_ORANGE),
    ]
    for i, item in chunk:
        tier = DIHOA_TIERS[item["tier"]]
        cur_field = tier["currency"]
        have = p.get(cur_field, 0)
        affordable = "✓" if have >= item["price"] else "✗"
        own_tag = " ✅ (đã sở hữu)" if item["id"] in owned else ""
        stat_bits = [f"💥{item['dmg_mult']}"]
        if item.get("effect"):
            stat_bits.append(f"{item['effect']}: {item['effect_val']}" if item.get("effect_val") else item["effect"])
        parts.append((f"  [{i}] ID {tier['circle']} {item['name']} [{' | '.join(stat_bits)}]{own_tag} - ", None))
        parts.append((f"{_format_num(item['price'])} {tier['label']}", COLOR_ORANGE))
        parts.append((f" (ID: {item['id']})", "b"))
        parts.append((f" {affordable}\n      📖 {_shorten_desc(item['desc'])}\n\n", None))
    parts.append((f"  Trang {page}/{total_pages} | Xem trang tiếp: {_cc(self)} shop dihoa t[trang] (VD: t2)\n", None))
    parts.append((f"  💡 Mua: {_cc(self)} buy [ID] [Số lượng] (VD: {_cc(self)} buy fire_1)\n", None))
    parts.append((f"  💡 Wiki: {_cc(self)} wiki dihoa\n", None))
    parts.append((DIV, None))
    _reply_colored_big(self, data, userId, threadId, type, parts)
def _buy_dihoa(self, data, userId, threadId, type, p, item):
    uid = str(userId)
    tier = DIHOA_TIERS[item["tier"]]
    cur_field = tier["currency"]
    have = p.get(cur_field, 0)
    if item["id"] in p.get("dihoa", {}):
        body = f"  {tier['emoji']} {item['name']} ngươi đã sở hữu rồi!\n  Dùng {_cc(self)} dihoa nangcap {item['id']} để nâng cấp."
        self.replyMessageStyle(_msg_box("❌", "DỊ HỎA", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if have < item["price"]:
        body = (
            f"  {tier['label']} không đủ!\n\n"
            f"  {tier['emoji']} {item['name']}\n"
            f"  Giá: {_format_num(item['price'])} {tier['label']} · Bạn có: {_format_num(have)}\n"
            f"  Thiếu: {_format_num(item['price'] - have)} {tier['label']}"
        )
        self.replyMessageStyle(_msg_box("❌", "KHÔNG ĐỦ LT", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p[cur_field] = have - item["price"]
    p.setdefault("dihoa", {})[item["id"]] = {"level": 1}
    _save_player(uid, p)
    _reply_success_gon(
        self, data, userId, threadId, type,
        header="🛒 MUA VẬT PHẨM THÀNH CÔNG!",
        body_parts=[
            ("\nĐạo hữu đã mua thành công 1x ", None),
            (item["name"], "b"),
            ("!", None),
        ],
        color="or",
    )
FIRE_DIV = "━━━━━━━━━━━━━━"
def _fire_box(self, data, userId, threadId, type, emoji, title, body, color=COLOR_ORANGE):
    body_parts = body if isinstance(body, list) else [(body, None)]
    parts = [
        (f"{emoji} {title}\n", color),
        (f"{FIRE_DIV}\n\n", color),
        *body_parts,
        (f"\n\n{FIRE_DIV}", color),
    ]
    _reply_colored(self, data, userId, threadId, type, parts)
def _cmd_dihoa(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    sub = args[0].lower() if args else "xem"
    if sub in ("xem", "kho", "list"):
        owned = p.get("dihoa", {})
        if not owned:
            body = (
                "Ngươi chưa sở hữu Dị Hỏa nào.\n\n"
                f"▸ Donate để nhận Dị Hỏa VIP\n"
                f"▸ {_cc(self)} shop dihoa — Mua Uncommon\n"
                f"▸ Farm bí cảnh Dị Hỏa Chi Địa"
            )
            _fire_box(self, data, userId, threadId, type, "🔥", "HỎA ĐỈNH CÁC", body)
            return
        equipped = p.get("dihoa_equipped")
        body_parts = []
        for fire_id, info in owned.items():
            item = _dihoa_by_id(fire_id)
            if not item:
                continue
            tier = DIHOA_TIERS[item["tier"]]
            is_equipped = fire_id == equipped
            name_txt = f"{item['name']} Lv.{info.get('level',1)}"
            body_parts.append((f"▸ {tier['circle']} ", None))
            body_parts.append((name_txt, "b" if is_equipped else None))
            if is_equipped:
                body_parts.append((" ⚔ đang dùng", COLOR_GREEN))
            body_parts.append((f" (ID: {fire_id})\n", None))
        body_parts.append((f"\n💡 {_cc(self)} dihoa trangbi/nangcap [id]", None))
        _fire_box(self, data, userId, threadId, type, "🔥", "HỎA ĐỈNH CÁC", body_parts)
        return
    if sub in ("trangbi", "eq", "equip"):
        if len(args) < 2:
            _fire_box(self, data, userId, threadId, type, "❌", "TRANG BỊ DỊ HỎA", f"Cú pháp: {_cc(self)} dihoa trangbi [id]", color=COLOR_RED)
            return
        fire_id = args[1]
        item = _dihoa_by_id(fire_id)
        if not item or fire_id not in p.get("dihoa", {}):
            _fire_box(self, data, userId, threadId, type, "❌", "TRANG BỊ DỊ HỎA", "Ngươi không sở hữu Dị Hỏa này!", color=COLOR_RED)
            return
        p["dihoa_equipped"] = fire_id
        _save_player(uid, p)
        tier = DIHOA_TIERS[item["tier"]]
        body = f"{tier['emoji']} {item['name']} đã bừng cháy trong người ngươi!\n🪬 {tier['desc']}"
        _fire_box(self, data, userId, threadId, type, "✅", "TRANG BỊ THÀNH CÔNG", body, color=COLOR_GREEN)
        return
    if sub in ("nangcap", "upgrade", "nc"):
        if len(args) < 2:
            _fire_box(self, data, userId, threadId, type, "❌", "NÂNG CẤP DỊ HỎA", f"Cú pháp: {_cc(self)} dihoa nangcap [id]", color=COLOR_RED)
            return
        fire_id = args[1]
        item = _dihoa_by_id(fire_id)
        owned = p.get("dihoa", {}).get(fire_id)
        if not item or not owned:
            _fire_box(self, data, userId, threadId, type, "❌", "NÂNG CẤP DỊ HỎA", "Ngươi không sở hữu Dị Hỏa này!", color=COLOR_RED)
            return
        level = owned.get("level", 1)
        if level >= DIHOA_MAX_LEVEL:
            _fire_box(self, data, userId, threadId, type, "🌟", "NÂNG CẤP DỊ HỎA", f"{item['name']} đã đạt cấp tối đa Lv.{DIHOA_MAX_LEVEL}!", color=COLOR_YELLOW)
            return
        tier = DIHOA_TIERS[item["tier"]]
        cur_field = tier["currency"]
        cost = _dihoa_upgrade_cost(item, level)
        have = p.get(cur_field, 0)
        if have < cost:
            body = (
                f"{tier['label']} không đủ để nâng cấp!\n\n"
                f"{item['name']} Lv.{level} ⟶ Lv.{level+1}\n"
                f"Cần: {_format_num(cost)} {tier['label']} · Có: {_format_num(have)}"
            )
            _fire_box(self, data, userId, threadId, type, "❌", "NÂNG CẤP DỊ HỎA", body, color=COLOR_RED)
            return
        p[cur_field] -= cost
        owned["level"] = level + 1
        _save_player(uid, p)
        body = (
            f"{tier['emoji']} {item['name']}\n"
            f"Lv.{level} ⟶ Lv.{level+1}\n\n"
            f"{tier['label']} còn: {_format_num(p[cur_field])}"
        )
        _fire_box(self, data, userId, threadId, type, "🌟", "NÂNG CẤP THÀNH CÔNG", body, color=COLOR_GREEN)
        return
    if sub in ("mua", "buy"):
        if len(args) < 2:
            _fire_box(self, data, userId, threadId, type, "❌", "MUA DỊ HỎA", f"Cú pháp: {_cc(self)} dihoa mua [id] (VD: fire_1)", color=COLOR_RED)
            return
        fire_id = args[1].strip().lower()
        item = next((it for it in DIHOA_SHOP if it["id"].lower() == fire_id), None)
        if not item:
            _fire_box(self, data, userId, threadId, type, "❌", "MUA DỊ HỎA", f"Không tìm thấy Dị Hỏa với ID '{args[1]}'!\nDùng {_cc(self)} shop dihoa để xem danh sách ID.", color=COLOR_RED)
            return
        _buy_dihoa(self, data, userId, threadId, type, p, item)
        return
    if sub in ("top",):
        players = _all_players_sorted()
        ranked = []
        for puid, pl in players:
            eq_id = pl.get("dihoa_equipped")
            if not eq_id:
                continue
            item = _dihoa_by_id(eq_id)
            if not item:
                continue
            level = pl.get("dihoa", {}).get(eq_id, {}).get("level", 1)
            tier = DIHOA_TIERS[item["tier"]]
            score = tier["dmg_bonus"] * 1000 + level
            ranked.append((score, pl.get("name", f"Tu sĩ #{puid[-4:]}"), item, level, tier))
        ranked.sort(key=lambda x: x[0], reverse=True)
        if not ranked:
            _fire_box(self, data, userId, threadId, type, "🏆", "TOP DỊ HỎA", "Chưa có ai sở hữu Dị Hỏa!", color=COLOR_YELLOW)
            return
        medals = ["🥇", "🥈", "🥉"]
        lines = []
        for i, (score, name, item, level, tier) in enumerate(ranked[:10]):
            medal = medals[i] if i < 3 else f"{i+1}."
            lines.append(f"{medal} {name} — {tier['emoji']} {item['name']} Lv.{level}")
        body = "\n".join(lines)
        _fire_box(self, data, userId, threadId, type, "🏆", "TOP NGƯỜI GIỮ DỊ HỎA", body)
        return
    body = (
        f"▸ {_cc(self)} dihoa xem — Xem Dị Hỏa sở hữu\n"
        f"▸ {_cc(self)} dihoa mua [id] — Mua theo ID (VD: fire_1)\n"
        f"▸ {_cc(self)} dihoa trangbi [id] — Trang bị\n"
        f"▸ {_cc(self)} dihoa nangcap [id] — Nâng cấp\n"
        f"▸ {_cc(self)} dihoa top — Top người giữ\n"
        f"▸ {_cc(self)} wiki dihoa — Wiki Dị Hỏa\n"
        f"▸ {_cc(self)} shop dihoa — Cửa hàng Dị Hỏa (mua theo số hoặc ID)"
    )
    _fire_box(self, data, userId, threadId, type, "🔥", "HỆ THỐNG DỊ HỎA", body)
WIKI_DIHOA_PAGE_SIZE = 8
def _shop_congphap(self, data, userId, threadId, type, p, args):
    page, rest = _parse_shop_page(args)
    idx, qty = _parse_shop_args(rest)
    if idx is not None and 0 <= idx < len(CONG_PHAP_SHOP):
        _buy_item(self, data, userId, threadId, type, p, CONG_PHAP_SHOP[idx], "congphap", qty=qty)
        return
    total_pages = max(1, math.ceil(len(CONG_PHAP_SHOP) / CONG_PHAP_PAGE_SIZE))
    page = min(page, total_pages)
    start = (page - 1) * CONG_PHAP_PAGE_SIZE
    page_items = list(enumerate(CONG_PHAP_SHOP, 1))[start:start + CONG_PHAP_PAGE_SIZE]
    learned_set = set(p.get("cong_phap_hoc", []))
    parts = [(f"📚 QUẦY TRANG BỊ - CÔNG PHÁP (Trang {page}/{total_pages})\n{DIV}\n  💠 {_format_num(p.get('stones',0))} · 💎 {_format_num(p.get('stones_mid',0))} · 👑 {_format_num(p.get('stones_high',0))}\n\n", None)]
    for i, cp_item in page_items:
        suffix = " ✅ (đã lĩnh ngộ)" if cp_item["id"] in learned_set else ""
        parts.extend(_shop_item_row_v2(self, p, i, cp_item, stat_parts=[], suffix=suffix))
    parts.append((f"  💡 Mua: {_cc(self)} buy [ID] [Số lượng]  ·  Lĩnh ngộ: {_cc(self)} use [ID]\n", None))
    if total_pages > 1:
        parts.append((f"  Xem tiếp: {_cc(self)} shop congphap {page + 1 if page < total_pages else 1}\n", None))
    parts.append((f"  📔 Đã lĩnh ngộ: {_cc(self)} cp list  ·  Toàn bộ mô tả: {_cc(self)} wiki cp\n", None))
    parts.append((DIV, None))
    _reply_colored_big(self, data, userId, threadId, type, parts)
def _cmd_congphap(self, data, userId, threadId, type, p, args):
    sub = args[0].lower() if args else "list"
    if sub not in ("list", "ds", "danhsach"):
        cp_item = _cong_phap_by_id(sub)
        if not cp_item:
            body = f"  Không tìm thấy Công Pháp với ID '{sub}'!\n  Dùng {_cc(self)} cp list để xem Công Pháp đã lĩnh ngộ, hoặc {_cc(self)} wiki cp để xem toàn bộ."
            self.replyMessageStyle(_msg_box("❌", "CÔNG PHÁP", body), data, threadId, type, color="r", title="", userId=userId)
            return
        learned = cp_item["id"] in p.get("cong_phap_hoc", [])
        trang_thai = "✅ Đã Học" if learned else "❌ Chưa Học"
        effect_text = _cong_phap_effect_text(cp_item, p.get("dao"))
        parts = [
            ("📖 CÔNG PHÁP\n" + DIV + "\n  ", None),
            (f"{cp_item['emoji']} {cp_item['name']}", COLOR_YELLOW),
            (f" (ID: {cp_item['id']})\n  Hiệu quả: {effect_text}\n  Giá: ", None),
            (f"{_format_num(cp_item['price'])} LT", COLOR_ORANGE),
            ("\n  Trạng thái: ", None),
            (trang_thai, COLOR_GREEN if learned else COLOR_RED),
            (f"\n\n  Mua: {_cc(self)} buy {cp_item['id']}   ·   Lĩnh ngộ: {_cc(self)} use {cp_item['id']}\n{DIV}", None),
        ]
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    learned_ids = p.get("cong_phap_hoc", [])
    if not learned_ids:
        body = (
            "  Đạo hữu chưa lĩnh ngộ Công Pháp nào.\n\n"
            f"  ▸ {_cc(self)} shop congphap — Mua Công Pháp\n"
            f"  ▸ Bí Cảnh / Cơ Duyên — có thể nhặt được Công Pháp hiếm\n"
            f"  ▸ {_cc(self)} wiki cp — Xem toàn bộ mô tả Công Pháp"
        )
        self.replyMessageStyle(_msg_box("📚", "CÔNG PHÁP ĐÃ LĨNH NGỘ", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    page, _rest = _parse_shop_page(args[1:])
    total_pages = max(1, math.ceil(len(learned_ids) / CONG_PHAP_PAGE_SIZE))
    page = min(page, total_pages)
    start = (page - 1) * CONG_PHAP_PAGE_SIZE
    chunk_ids = learned_ids[start:start + CONG_PHAP_PAGE_SIZE]
    parts = [(f"📚 CÔNG PHÁP ĐÃ LĨNH NGỘ (Trang {page}/{total_pages})\n{DIV}\n  Tổng: {len(learned_ids)}\n\n", None)]
    for cp_id in chunk_ids:
        cp_item = _cong_phap_by_id(cp_id)
        if not cp_item:
            continue
        effect_text = _cong_phap_effect_text(cp_item, p.get("dao"))
        parts.append(("  ", None))
        parts.append((f"{cp_item['emoji']} {cp_item['name']}", COLOR_YELLOW))
        parts.append((f" (ID: {cp_item['id']})\n    📖 {effect_text}\n\n", None))
    parts.append((
        f"  Mua thêm: {_cc(self)} shop congphap  ·  Xem trang khác: {_cc(self)} cp list [số trang]\n"
        f"  Toàn bộ mô tả (kể cả chưa học): {_cc(self)} wiki cp\n{DIV}", None
    ))
    _reply_colored(self, data, userId, threadId, type, parts)
def _cmd_huyetmach(self, data, userId, threadId, type, p, args):
    dao_key = p.get("dao")
    if not dao_key:
        body = f"  Ngươi cần chọn Đạo trước khi có Huyết Mạch!\n  Dùng {_cc(self)} help coban để xem cách chọn Đạo."
        self.replyMessageStyle(_msg_box("❌", "HUYẾT MẠCH", body), data, threadId, type, color="r", title="", userId=userId)
        return
    _ensure_huyet_mach(p)
    _save_player(str(userId), p)
    dao_info = next((v for v in DAO_PATHS.values() if v["key"] == dao_key), None)
    dao_name = dao_info["name"] if dao_info else dao_key
    hm_list  = HUYET_MACH_DATA.get(dao_key, [])
    hm_state = p.get("huyet_mach", {})
    cur_id   = next(iter(hm_state), None)
    sub = args[0].lower() if args else ""
    if sub and sub not in ("list", "ds", "danhsach"):
        hm_item = next((h for h in hm_list if h["id"] == sub), None)
        if not hm_item:
            body = f"  Không tìm thấy Huyết Mạch '{sub}' thuộc {dao_name}!\n  Dùng {_cc(self)} hm để xem Huyết Mạch hiện tại."
            self.replyMessageStyle(_msg_box("❌", "HUYẾT MẠCH", body), data, threadId, type, color="r", title="", userId=userId)
            return
        bonus_line = " · ".join(f"{k}:+{v}" for k, v in hm_item["per_level"].items())
        owned = hm_item["id"] == cur_id
        lines = [
            f"{hm_item['emoji']} {hm_item['name']} (ID: {hm_item['id']})",
            f"{hm_item['desc']}",
            f"Hiệu quả mỗi cấp: {bonus_line}",
            f"Trạng thái: {'✅ Đang sở hữu (cấp tối đa)' if owned else '— Chưa sở hữu'}",
        ]
        if not owned:
            lines.append(f"Muốn đổi sang dòng này: dùng Ngọc Đổi Huyết Mạch ({_cc(self)} sd ngoc_10) và thử vận may!")
        self.replyMessageStyle(
            _msg_box("🩸", "CHI TIẾT HUYẾT MẠCH", "\n  ".join(lines)),
            data, threadId, type, color="gr", title="", userId=userId
        )
        return
    cur_item = _huyet_mach_by_id(cur_id) if cur_id else None
    parts = [(f"🩸 HUYẾT MẠCH · {dao_name.upper()} 🩸\n{DIV}\n\n", None)]
    if cur_item:
        parts.append(("  Thiên phú hiện tại: ", None))
        parts.append((f"{cur_item['emoji']} {cur_item['name']}", COLOR_GREEN))
        parts.append((f"\n    • {cur_item['desc']}\n    • Hiệu quả: " +
                       " · ".join(f"{k}:+{v}" for k, v in cur_item["per_level"].items()) + "\n\n", None))
    else:
        parts.append(("  Chưa có Huyết Mạch (hiếm khi xảy ra, thử lại lệnh sau).\n\n", None))
    parts.append(("  Cả 3 dòng Huyết Mạch của Đạo này:\n", None))
    for hm in hm_list:
        owned = hm["id"] == cur_id
        parts.append(("  ", None))
        parts.append((f"{hm['emoji']} {hm['name']}", COLOR_YELLOW))
        parts.append((f" (ID: {hm['id']}){' ✅' if owned else ''}\n", None))
    parts.append((
        f"\n  🩸 Huyết Mạch được thiên đạo an bài ngẫu nhiên ngay khi nhập Đạo, không thể tự tay khai mở/nâng cấp.\n"
        f"  Muốn đổi sang dòng khác: mua & dùng Ngọc Đổi Huyết Mạch ({_cc(self)} buy ngoc_10 rồi {_cc(self)} sd ngoc_10).\n"
        f"  Xem chi tiết 1 dòng: {_cc(self)} hm [ID]\n{DIV}", None
    ))
    _reply_colored(self, data, userId, threadId, type, parts)
def _cmd_kinhmach(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    state = _km_state(p)
    sub = args[0].lower() if args else "info"
    if sub in ("xk", "khaithong", "kt"):
        if state.get("done"):
            body = f"  Ngươi đã đả thông toàn bộ 8 Kinh Mạch ({KM_TOTAL_STEPS}/{KM_TOTAL_STEPS})!\n  Dùng {_cc(self)} km dk để khiêu chiến Tâm Ma, đột phá Viên Mãn Cảnh."
            self.replyMessageStyle(_msg_box("✅", "KINH MẠCH", body), data, threadId, type, color="gr", title="", userId=userId)
            return
        mach = KINH_MACH_LIST[state["mach_idx"]]
        step = _km_global_step(state)
        cost = _km_next_cost(step)
        have_dan = p.get("inventory", {}).get("thong_mach_dan", 0)
        if have_dan < 1:
            body = (
                f"  ⚠️ Không đủ Thông Mạch Đan! Cần 1 viên.\n"
                f"  Hiện có: {have_dan} viên.\n"
                f"  👉 Dùng lệnh: {_cc(self)} buy thong_mach_dan 1 để mua thêm."
            )
            self.replyMessageStyle(_msg_box("❌", "KINH MẠCH", body), data, threadId, type, color="r", title="", userId=userId)
            return
        if p.get("qi", 0) < cost:
            body = (
                f"  ⚠️ Không đủ Linh Khí (EXP)! Cần {_format_num(cost)}.\n"
                f"  Hiện có: {_format_num(p.get('qi', 0))}."
            )
            self.replyMessageStyle(_msg_box("❌", "KINH MẠCH", body), data, threadId, type, color="r", title="", userId=userId)
            return
        rate = _km_success_rate(state["tang"], state.get("fail_streak", 0))
        p["qi"] -= cost
        p["inventory"]["thong_mach_dan"] -= 1
        if p["inventory"]["thong_mach_dan"] <= 0:
            del p["inventory"]["thong_mach_dan"]
        success = random.randint(1, 100) <= rate
        if success:
            state["tang"] += 1
            state["fail_streak"] = 0
            mach_label = f"{mach['emoji']} {mach['name']} - Tầng {state['tang']}"
            gain_line = f"{KM_STAT_LABEL.get(mach['stat'], 'Chỉ số')} +{mach['per_tang']}"
            if state["tang"] >= KM_TANG_PER_MACH:
                if state["mach_idx"] + 1 >= len(KINH_MACH_LIST):
                    state["done"] = True
                    finish_note = f"\n  🌟 Toàn bộ {KM_TOTAL_STEPS} bước Kinh Mạch đã khai thông! Dùng {_cc(self)} km dk để đột phá Viên Mãn Cảnh."
                else:
                    state["mach_idx"] += 1
                    state["tang"] = 0
                    finish_note = f"\n  ✅ {mach['name']} đã viên mãn! Chuyển sang {KINH_MACH_LIST[state['mach_idx']]['name']}."
            else:
                finish_note = ""
            _save_player(uid, p)
            parts = [
                (f"🎉 Xung kích thành công!\n", COLOR_GREEN),
                (f"Đạo hữu đã đả thông ", None), (f"{mach_label}", COLOR_ORANGE), ("!\n", None),
                ("Khí huyết lưu thông, tu vi và sức mạnh tăng vọt!\n", None),
                (f"  📈 {gain_line}", COLOR_ORANGE), (f" | Tỉ lệ vừa roll: {rate}%", None),
                (finish_note, COLOR_YELLOW if finish_note else None),
            ]
            _reply_colored(self, data, userId, threadId, type, parts)
        else:
            state["fail_streak"] = state.get("fail_streak", 0) + 1
            next_rate_up = state["fail_streak"] * 5
            _save_player(uid, p)
            parts = [
                (f"💥 Xung kích thất bại!\n", COLOR_RED),
                ("Kinh mạch chấn động, ", None), (f"{_format_num(cost)} EXP", COLOR_RED),
                (" và ", None), ("1 Thông Mạch Đan", COLOR_ORANGE), (" tan thành mây khói.\n", None),
                ("(Tỷ lệ thành công lần sau sẽ tăng thêm ", None), (f"{next_rate_up}%", COLOR_GREEN), (")\n", None),
                (f"  {mach['emoji']} {mach['name']} — vẫn ở Tầng {state['tang']}/{KM_TANG_PER_MACH}", None),
                (f" | Đã hụt {state['fail_streak']} lần liên tiếp\n", None),
                (f"👉 Thử lại: {_cc(self)} km xk", None),
            ]
            _reply_colored(self, data, userId, threadId, type, parts)
        return
    if sub in ("dk", "dotpha", "vienman", "tamma"):
        if not state.get("done"):
            step = _km_global_step(state)
            body = f"  Ngươi cần đả thông toàn bộ {KM_TOTAL_STEPS} bước Kinh Mạch trước! Hiện tại: {step}/{KM_TOTAL_STEPS}."
            self.replyMessageStyle(_msg_box("❌", "KINH MẠCH", body), data, threadId, type, color="r", title="", userId=userId)
            return
        if p.get("kinh_mach_vienman"):
            body = "  Ngươi đã đột phá Viên Mãn Cảnh rồi, không thể khiêu chiến Tâm Ma thêm lần nữa!"
            self.replyMessageStyle(_msg_box("🌟", "KINH MẠCH", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        cp = _calc_combat_power(p)
        tamma_power = int(cp * random.uniform(0.75, 1.05))
        win = cp >= tamma_power
        if win:
            p["kinh_mach_vienman"] = True
            _save_player(uid, p)
            parts = [
                (f"⚔️ KHIÊU CHIẾN TÂM MA — THẮNG!\n{DIV}\n", None),
                (f"  Ngươi đã chiến thắng chính mình, đột phá Viên Mãn Cảnh!\n", COLOR_GREEN),
                (f"  Chiến lực: {_format_num(cp)} vs Tâm Ma: {_format_num(tamma_power)}\n", None),
                (f"  🎁 Toàn bộ chỉ số Kinh Mạch được khóa vĩnh viễn, +20 Phú Duyên.\n{DIV}", COLOR_ORANGE),
            ]
        else:
            parts = [
                (f"⚔️ KHIÊU CHIẾN TÂM MA — THẤT BẠI\n{DIV}\n", None),
                (f"  Tâm ma quá mạnh, ngươi bị đánh lui!\n", COLOR_RED),
                (f"  Chiến lực: {_format_num(cp)} vs Tâm Ma: {_format_num(tamma_power)}\n", None),
                (f"  Hãy tu luyện thêm rồi quay lại {_cc(self)} km dk.\n{DIV}", None),
            ]
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    step = _km_global_step(state)
    if state.get("done"):
        cur_mach_line = f"  🌟 Toàn bộ {KM_TOTAL_STEPS} bước đã khai thông!\n"
        next_line = f"  👉 Lệnh: {_cc(self)} km dk — Khiêu chiến Tâm Ma"
    else:
        mach = KINH_MACH_LIST[state["mach_idx"]]
        bar  = _km_progress_bar(state["tang"])
        cost = _km_next_cost(step)
        rate = _km_success_rate(state["tang"], state.get("fail_streak", 0))
        have_dan = p.get("inventory", {}).get("thong_mach_dan", 0)
        cur_mach_line = (
            f"  [{mach['emoji']} {mach['name']}]\n"
            f"  {bar} ({state['tang']}/{KM_TANG_PER_MACH})\n"
        )
        next_line = (
            f"  🚀 Đột Phá Tiếp Theo: {mach['name']} — Tầng {state['tang']+1}\n"
            f"  • Chi phí: {_format_num(cost)} EXP | 1 Thông Mạch Đan (đang có {have_dan})\n"
            f"  • Tỉ lệ: {rate}% (đã hụt {state.get('fail_streak',0)} lần)\n"
            f"  👉 Lệnh: {_cc(self)} km xk"
        )
    body = (
        f"  👤 Đạo hữu: {p.get('name','Tu sĩ')}\n"
        f"  🔷 Cảnh giới Kinh Mạch: {step}/{KM_TOTAL_STEPS}\n\n"
        f"{cur_mach_line}\n"
        f"{next_line}"
    )
    self.replyMessageStyle(_msg_box("🔄", "BẢN ĐỒ KINH MẠCH", body), data, threadId, type, color="or", title="", userId=userId)
DAO_LABELS = {
    "chinh": "Chính Đạo", "ma": "Ma Đạo", "nho": "Nho Đạo", "yeu": "Yêu Đạo",
    "quy": "Quỷ Đạo", "lo": "Lọ Đạo", "default": "Đạo khác",
}
WIKI_CP_PAGE_SIZE = 4
def _cong_phap_wiki_lines(cp_item):
    stat_abbr = {"atk": "⚔️CÔNG", "def": "🛡️THỦ", "hp": "❤️HP", "spd": "⚡TĐ", "luck": "🍀VK", "crit": "💥BK"}
    lines = [f"{item_txt}" for item_txt in [f"  📖 {cp_item['desc']}"]]
    bonus_dao = cp_item.get("bonus_dao", {})
    for dao_key, bonus in bonus_dao.items():
        label = DAO_LABELS.get(dao_key, dao_key)
        bits = ", ".join(f"{stat_abbr.get(k, k)}+{v}" for k, v in bonus.items())
        lines.append(f"    • {label}: {bits}")
    return lines
def _cmd_wiki(self, data, userId, threadId, type, p, args):
    topic = args[0].lower() if args else ""
    if topic in ("cp", "congphap", "bikip"):
        page, _rest = _parse_shop_page(args[1:])
        total_pages = max(1, math.ceil(len(CONG_PHAP_SHOP) / WIKI_CP_PAGE_SIZE))
        page = min(page, total_pages)
        start = (page - 1) * WIKI_CP_PAGE_SIZE
        chunk = CONG_PHAP_SHOP[start:start + WIKI_CP_PAGE_SIZE]
        learned_set = set(p.get("cong_phap_hoc", []))
        lines = []
        for cp_item in chunk:
            trang_thai = "✅" if cp_item["id"] in learned_set else "❌"
            header = f"{cp_item['emoji']} [{cp_item['id']}] {cp_item['name']} {trang_thai} · {_format_num(cp_item['price'])} LT"
            lines.append("\n".join([header] + _cong_phap_wiki_lines(cp_item)))
        body = (
            "\n\n".join(lines)
            + f"\n\nTổng: {len(CONG_PHAP_SHOP)} Công Pháp\n"
            f"💡 Dùng: {_cc(self)} wiki cp [trang] để xem trang khác.\n"
            f"💡 Mua: {_cc(self)} shop congphap  ·  Đã lĩnh ngộ: {_cc(self)} cp list"
        )
        self.replyMessageStyle(
            _msg_box("📚", f"WIKI CÔNG PHÁP (Trang {page}/{total_pages})", body),
            data, threadId, type, color="or", title="", userId=userId
        )
        return
    if topic in ("canhgioi", "realm", "cg"):
        dao_key = None
        dao_label = "Ma Đạo"
        rest_args = args[1:]
        valid_dao_keys = {v["key"] for v in DAO_PATHS.values()}
        if rest_args and rest_args[0].lower() in valid_dao_keys:
            dao_key = rest_args[0].lower()
            dao_path = next((v for v in DAO_PATHS.values() if v["key"] == dao_key), None)
            dao_label = dao_path["name"] if dao_path else dao_key
            rest_args = rest_args[1:]
        page, _rest = _parse_shop_page(rest_args)
        page_size = 8
        total_pages = max(1, math.ceil(len(REALMS) / page_size))
        page = min(page, total_pages)
        start = (page - 1) * page_size
        chunk = REALMS[start:start + page_size]
        dao_list = "/".join(sorted(valid_dao_keys))
        parts = [
            (f"⚡ DANH SÁCH CẢNH GIỚI ({dao_label}) — Trang {page}/{total_pages} ⚡\n", f"{COLOR_ORANGE}+b"),
            (f"💡 Xem theo Đạo khác: {_cc(self)} wiki canhgioi [{dao_list}]\n", None),
            (f"{DIV}\n", None),
        ]
        for r_base in chunk:
            r = _get_realm(r_base["id"], dao_key) if dao_key else r_base
            parts.append((f"{r['id']}. {r['name']}\n", "b"))
            parts.append(("   - Yêu cầu Linh Khí: ", None))
            parts.append((f"{_format_num(r['required_qi'])}\n", f"{COLOR_YELLOW}+b"))
            parts.append(("   - Hệ số sức mạnh: ", None))
            parts.append((f"x{r['multiplier']}\n", f"{COLOR_YELLOW}+b"))
        if total_pages > 1:
            dao_arg = f" {dao_key}" if dao_key else ""
            parts.append((f"\n💡 Xem trang tiếp: {_cc(self)} wiki canhgioi{dao_arg} {page + 1 if page < total_pages else 1}", None))
        _reply_rich(self, data, userId, threadId, type, parts)
        return
    if topic in ("bicanh", "bc"):
        body = f"  Bí Cảnh không có trang wiki riêng — dùng thẳng:\n  {_cc(self)} bicanh list all   (xem hết {len(BICANH_SITES)} bí cảnh, có phân trang)"
        self.replyMessageStyle(_msg_box("📚", "WIKI BÍ CẢNH", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    if topic not in ("dihoa",):
        parts = [
            ("📖 WIKI TU TIÊN 📖\n", f"{COLOR_ORANGE}+b"),
            (f"{DIV}\n", None),
            (f"Dùng lệnh: {_cc(self)} wiki [chủ đề] [trang]\n\n", None),
            ("Các chủ đề tra cứu:\n", "b"),
            ("  1. canhgioi", f"{COLOR_YELLOW}+b"), (": Danh sách Cảnh Giới & Linh Khí yêu cầu\n", None),
            ("  2. congphap (cp)", f"{COLOR_YELLOW}+b"), (": Hệ thống Công Pháp\n", None),
            ("  3. dihoa", f"{COLOR_YELLOW}+b"), (": Các loại Dị Hỏa\n", None),
            ("  4. bicanh (bc)", f"{COLOR_YELLOW}+b"), (": Cách xem toàn bộ Bí Cảnh\n", None),
        ]
        _reply_rich(self, data, userId, threadId, type, parts)
        return
    page, _rest = _parse_shop_page(args[1:])
    total_pages = math.ceil(len(DIHOA_SHOP) / WIKI_DIHOA_PAGE_SIZE)
    page  = min(page, total_pages)
    start = (page - 1) * WIKI_DIHOA_PAGE_SIZE
    chunk = DIHOA_SHOP[start:start + WIKI_DIHOA_PAGE_SIZE]
    lines = []
    for item in chunk:
        tier   = DIHOA_TIERS[item["tier"]]
        stat_line = f"Sát Thương: {item['dmg_mult']}"
        if item.get("effect"):
            stat_line += f" | {item['effect']}: {item['effect_val']}" if item.get("effect_val") else f" | {item['effect']}"
        lines.append(
            f"{tier['circle']} [{item['id']}] {item['name']}\n"
            f"  {stat_line}\n"
            f"  {item['desc']}"
        )
    body = (
        "\n\n".join(lines)
        + f"\n\nTổng: {len(DIHOA_SHOP)} Dị Hỏa\n"
        f"💡 Dùng: {_cc(self)} wiki dihoa [trang] để xem trang khác."
    )
    self.replyMessageStyle(
        _msg_box("🔥", f"WIKI DỊ HỎA (Trang {page}/{total_pages})", body),
        data, threadId, type, color="or", title="", userId=userId
    )
DOI_RATE = 5000
DOI_TIERS = [
    ("stones",      "💰 Hạ Phẩm LT"),
    ("stones_mid",  "💎 Trung Phẩm LT"),
    ("stones_high", "👑 Cực Phẩm LT"),
]
DOI_KEYS = {"ha": 0, "trung": 1, "cao": 2}
def _cmd_doi(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    ok_args = len(args) >= 2 and args[0].lower() in DOI_KEYS and args[1].lower() in DOI_KEYS
    if not ok_args:
        body = (
            f"  Cú pháp: {_cc(self)} doi [từ] [đến] [số lượng]\n\n"
            f"  ▸ {_cc(self)} doi ha trung [SL]   — Hạ Phẩm ⟶ Trung Phẩm\n"
            f"  ▸ {_cc(self)} doi trung ha [SL]   — Trung Phẩm ⟶ Hạ Phẩm\n"
            f"  ▸ {_cc(self)} doi trung cao [SL]  — Trung Phẩm ⟶ Cực Phẩm\n"
            f"  ▸ {_cc(self)} doi cao trung [SL]  — Cực Phẩm ⟶ Trung Phẩm\n"
            f"  ▸ {_cc(self)} doi ha cao [SL]     — Hạ Phẩm ⟶ Cực Phẩm\n"
            f"  ▸ {_cc(self)} doi cao ha [SL]     — Cực Phẩm ⟶ Hạ Phẩm\n\n"
            f"  Tỉ lệ: {DOI_RATE} phẩm liền kề = 1 phẩm cao hơn 1 bậc (đổi xa hơn nhân dồn theo bậc)\n\n"
            f"  💰 Hạ Phẩm LT: {_format_num(p.get('stones',0))}\n"
            f"  💎 Trung Phẩm LT: {_format_num(p.get('stones_mid',0))}\n"
            f"  👑 Cực Phẩm LT: {_format_num(p.get('stones_high',0))}"
        )
        self.replyMessageStyle(_msg_box("💱", "ĐỔI LINH THẠCH", body), data, threadId, type, color="or", title="", userId=userId)
        return
    src_idx = DOI_KEYS[args[0].lower()]
    dst_idx = DOI_KEYS[args[1].lower()]
    if src_idx == dst_idx:
        body = "  Không thể đổi cùng một loại Linh Thạch!"
        self.replyMessageStyle(_msg_box("❌", "ĐỔI LINH THẠCH", body), data, threadId, type, color="r", title="", userId=userId)
        return
    amount = 1
    if len(args) > 2 and args[2].isdigit():
        amount = max(1, int(args[2]))
    steps = abs(dst_idx - src_idx)
    rate  = DOI_RATE ** steps
    src_field, src_label = DOI_TIERS[src_idx]
    dst_field, dst_label = DOI_TIERS[dst_idx]
    if dst_idx > src_idx:
        need, gain = amount * rate, amount
    else:
        need, gain = amount, amount * rate
    have = p.get(src_field, 0)
    if have < need:
        body = f"  Không đủ {src_label}!\n  Cần: {_format_num(need)} · Có: {_format_num(have)}"
        self.replyMessageStyle(_msg_box("❌", "ĐỔI LINH THẠCH", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p[src_field] = have - need
    p[dst_field] = p.get(dst_field, 0) + gain
    _save_player(uid, p)
    body = (
        f"  Đã đổi {_format_num(need)} {src_label} ⟶ {_format_num(gain)} {dst_label}\n\n"
        f"  {src_label} còn: {_format_num(p[src_field])}\n"
        f"  {dst_label} hiện có: {_format_num(p[dst_field])}"
    )
    self.replyMessageStyle(_msg_box("✅", "ĐỔI THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
def _cmd_tubao(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    now = int(time.time())
    pending = TUBAO_PENDING.get(uid)
    if pending and now - pending.get("ts", 0) > TUBAO_CONFIRM_TIMEOUT:
        del TUBAO_PENDING[uid]
        pending = None
    if p.get("realm", 0) == 0:
        body = "  Ngươi đang là Phàm Nhân, không thể tự bạo thêm được nữa!"
        self.replyMessageStyle(_msg_box("❌", "TỰ BẠO TU VI", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if not pending:
        TUBAO_PENDING[uid] = {"ts": now}
        realm = _get_realm(p["realm"])
        body = (
            f"  ⚠️ CẢNH BÁO: TỰ BẠO sẽ xoá sạch toàn bộ tu vi, cảnh giới và đưa\n"
            f"  ngươi trở về Phàm Nhân. Trang bị, thú cưng, Linh Thạch, Dị Hỏa\n"
            f"  vẫn được giữ nguyên.\n\n"
            f"  Cảnh giới hiện tại: {_realm_name_with_tang(realm, p.get('tang', 1))}\n\n"
            f"  👉 Gõ lại {_cc(self)} tubao một lần nữa để xác nhận (còn {TUBAO_CONFIRM_TIMEOUT}s)"
        )
        self.replyMessageStyle(_msg_box("⚠️", "CẢNH BÁO TỰ BẠO", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    del TUBAO_PENDING[uid]
    old_realm = _get_realm(p["realm"])
    old_tang  = p.get("tang", 1)
    p["realm"]    = 0
    p["qi"]       = 0
    p["atk"]      = 10
    p["def"]      = 10
    p["tang"]     = 1
    p["pet_bonus_synced"] = False
    p = _repair_pet_bonus(uid, p)
    for eq_id in p.get("equipment", []):
        eq_item = _item_by_id(eq_id)
        if eq_item:
            p["atk"] += eq_item.get("atk_bonus", 0)
            p["def"] += eq_item.get("def_bonus", 0)
    _save_player(uid, p)
    body = (
        f"  💥 BÙM! Ngươi đã tự bạo đan điền, phế bỏ toàn bộ tu vi.\n"
        f"  Hiện tại ngươi đã trở thành {REALMS[0]['name']}.\n"
        f"  (Sinh Lực đã được hồi phục về trạng thái ban đầu)\n\n"
        f"  {_realm_name_with_tang(old_realm, old_tang)} → {REALMS[0]['name']}"
    )
    self.replyMessageStyle(_msg_box("💥", "TỰ BẠO THÀNH CÔNG", body), data, threadId, type, color="r", title="", userId=userId)
def _cmd_phithang(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    max_realm_id = len(REALMS) - 1
    top_realm    = _get_realm(max_realm_id)
    cur_realm    = _get_realm(p.get("realm", 0), p.get("dao"))
    kiep         = p.get("phithang", 0)
    now          = int(time.time())
    confirming   = bool(args) and args[0].lower() in ("xacnhan", "confirm", "ok")
    pending      = PHITHANG_PENDING.get(uid)
    if pending and now - pending.get("ts", 0) > PHITHANG_CONFIRM_TIMEOUT:
        del PHITHANG_PENDING[uid]
        pending = None
    if p.get("realm", 0) < max_realm_id:
        need_qi = top_realm["required_qi"] - p.get("qi", 0)
        body_parts = [
            ("  Phải tu đến đỉnh phong ", None),
            (f"{top_realm['name']}", "b"),
            (" mới có thể Độ Kiếp Phi Thăng!\n\n", None),
            ("  Cảnh giới hiện tại: ", None),
            (f"{_realm_name_with_tang(cur_realm, p.get('tang', 1))}\n", "b"),
            ("  Linh Khí còn thiếu: ", None),
            (f"{_format_num(max(0, need_qi))}\n", COLOR_ORANGE),
        ]
        if kiep > 0:
            body_parts += [
                ("\n  🌌 Đã trải qua ", None),
                (f"{kiep} kiếp Phi Thăng", "b"),
                (" (buff vĩnh viễn: ", None),
                (f"+{kiep * PHITHANG_PCT_PER_ASC:g}% ATK/DEF/HP", COLOR_GREEN),
                (")", None),
            ]
        _reply_success_gon(
            self, data, userId, threadId, type,
            header="🚫 TU VI CHƯA ĐỦ!",
            body_parts=body_parts, color="r", show_tutien_header=False,
        )
        return
    if not confirming or not pending:
        PHITHANG_PENDING[uid] = {"stage": 1, "ts": now}
        body_parts = [
            ("  ⚡ Đạo hữu đã tu đến đỉnh phong ", None),
            (f"{top_realm['name']}", "b"),
            ("!\n\n  Độ Kiếp Phi Thăng sẽ:\n", None),
            ("  • Reset Linh Khí, Cảnh Giới về ", None),
            ("Phàm Nhân\n", "b"),
            ("  • Thức tỉnh Huyết Mạch Thần Thánh, nhận buff ", None),
            (f"+{PHITHANG_PCT_PER_ASC:g}% ATK/DEF/HP", COLOR_GREEN),
            (" vĩnh viễn (cộng dồn)\n", None),
            ("  • Giữ nguyên: Trang bị, Thú cưng, Linh Thạch, Dị Hỏa,\n"
             "    Huyết Mạch, Kinh Mạch, Luân Hồi Thiên Phú, Bang Hội\n\n", None),
            ("  ⚠️ KHÔNG THỂ HOÀN TÁC!\n", COLOR_RED),
            (f"  👉 Nhập {_cc(self)} phithang xacnhan để xác nhận (còn {PHITHANG_CONFIRM_TIMEOUT}s)", None),
        ]
        _reply_success_gon(
            self, data, userId, threadId, type,
            header="✨ ĐỘ KIẾP PHI THĂNG",
            body_parts=body_parts, color="yl", show_tutien_header=False,
        )
        return
    if pending["stage"] == 1:
        PHITHANG_PENDING[uid] = {"stage": 2, "ts": now}
        body_parts = [
            ("  Ngươi có ", None),
            ("THỰC SỰ CHẮC CHẮN", "b"),
            (" muốn Độ Kiếp Phi Thăng không?\n", None),
            ("  Toàn bộ tu vi sẽ về vạch xuất phát, đổi lấy sức mạnh vĩnh viễn.\n\n", None),
            (f"  👉 Nhập {_cc(self)} phithang xacnhan MỘT LẦN NỮA để thực hiện (còn {PHITHANG_CONFIRM_TIMEOUT}s)", None),
        ]
        _reply_success_gon(
            self, data, userId, threadId, type,
            header="⚡ XÁC NHẬN LẦN CUỐI!",
            body_parts=body_parts, color="r", show_tutien_header=False,
        )
        return
    del PHITHANG_PENDING[uid]
    old_realm = _get_realm(p["realm"], p.get("dao"))
    old_tang  = p.get("tang", 1)
    new_kiep  = kiep + 1
    p["phithang"] = new_kiep
    p["realm"]    = 0
    p["qi"]       = 0
    p["tang"]     = 1
    p["atk"]      = 10
    p["def"]      = 10
    p["pet_bonus_synced"] = False
    p = _repair_pet_bonus(uid, p)
    for eq_id in p.get("equipment", []):
        eq_item = _item_by_id(eq_id)
        if eq_item:
            p["atk"] += eq_item.get("atk_bonus", 0)
            p["def"] += eq_item.get("def_bonus", 0)
    _save_player(uid, p)
    body_parts = [
        ("  ", None),
        (f"{_realm_name_with_tang(old_realm, old_tang)}", "b"),
        ("\n         ↓ ĐỘ KIẾP PHI THĂNG ↓\n  ", None),
        (f"{REALMS[0]['name']}\n\n", "b"),
        ("  🌟 Huyết Mạch Thần Thánh thức tỉnh!\n", None),
        ("  💪 Buff vĩnh viễn: ", None),
        (f"+{PHITHANG_PCT_PER_ASC:g}% ATK/DEF/HP\n", COLOR_GREEN),
        ("  🌌 Tổng cộng đã trải qua: ", None),
        (f"{new_kiep} kiếp Phi Thăng", "b"),
        (" (tổng buff: ", None),
        (f"+{new_kiep * PHITHANG_PCT_PER_ASC:g}% ATK/DEF/HP", COLOR_ORANGE),
        (")\n\n", None),
        ("  Đạo hữu hãy tu luyện lại từ đầu với sức mạnh mới!", None),
    ]
    _reply_success_gon(
        self, data, userId, threadId, type,
        header="✨ PHI THĂNG THÀNH CÔNG! ✨",
        body_parts=body_parts,
        color="gr",
        show_tutien_header=False,
    )
SECT_CREATE_COST = 500_000_000
BANG_BUILDINGS = {
    "mainhall":   {"name": "Đại Điện",           "emoji": "🏯", "max_level": 20, "base_cost": 75_000_000,  "growth": 1.5, "start_level": 1, "unit": "Max Members", "base": 70, "step": 20, "currency": "quy"},
    "library":    {"name": "Tàng Kinh Các",       "emoji": "📚", "max_level": 10, "base_cost": 100_000_000, "growth": 1.5, "start_level": 0, "unit": "EXP Buff",    "base": 0,  "step": 2,  "suffix": "%", "currency": "quy"},
    "altar":      {"name": "Tế Đàn",              "emoji": "⛩️", "max_level": 10, "base_cost": 150_000_000, "growth": 1.5, "start_level": 0, "unit": "Drop/Luck",   "base": 0,  "step": 1,  "suffix": "%", "luck_step": 5, "currency": "quy"},
    "sect_realm": {"name": "Bí Cảnh Tông Môn",    "emoji": "🌀", "max_level": 10, "base_cost": 200_000_000, "growth": 1.5, "start_level": 0, "unit": "Unlocked Tier", "base": 0, "step": 1, "currency": "quy"},
    "shop":       {"name": "Bảo Khố Tông Môn",    "emoji": "🏪", "max_level": 5,  "base_cost": 200_000_000, "growth": 1.5, "start_level": 0, "unit": "Shop Tier",   "base": 0,  "step": 1,  "currency": "quy"},
    "defense":    {"name": "Đại Trận Hộ Tông",    "emoji": "🛡️", "max_level": 5,  "base_cost": 300_000_000, "growth": 1.5, "start_level": 0, "unit": "Defense Mult", "base": 0, "step": 1, "currency": "quy"},
    "array":      {"name": "Đại Trận Tông Môn (Buff PK)", "emoji": "⚔️", "max_level": 10, "base_cost": 10, "growth": 1.3, "start_level": 0, "unit": "EXP/HP/Dame/Bạo Kích", "base": 0, "step": 1, "currency": "stones_high"},
}
BANG_BUILDING_ALIASES = {
    "mainhall": "mainhall", "dt": "mainhall", "daidien": "mainhall",
    "library": "library", "tkc": "library", "tangkinhcac": "library",
    "altar": "altar", "td": "altar", "tedan": "altar",
    "sect_realm": "sect_realm", "bicanh": "sect_realm", "bctm": "sect_realm",
    "shop": "shop", "bk": "shop", "baokho": "shop",
    "defense": "defense", "dthh": "defense", "dtht": "defense",
    "array": "array", "dttm": "array", "trandiabuff": "array",
}
def _bang_building_cost(code, next_level):
    cfg = BANG_BUILDINGS[code]
    exp = next_level - 1 - cfg["start_level"]
    return int(round(cfg["base_cost"] * (cfg["growth"] ** max(0, exp))))
def _bang_building_level(bang, code):
    cfg = BANG_BUILDINGS[code]
    return bang.get("buildings", {}).get(code, cfg["start_level"])
def _bang_building_effect_text(code, level):
    cfg = BANG_BUILDINGS[code]
    if code == "altar":
        drop = cfg["step"] * level
        luck = cfg["luck_step"] * level
        return f"Drop Rate: +{drop}%, Luck: +{luck}"
    if code == "array":
        exp_p  = 2 * level
        hp_p   = 2 * level
        dame_p = 1 * level
        crit_p = int(0.5 * level)
        return f"EXP +{exp_p}%, HP +{hp_p}%, Dame +{dame_p}%, Bạo Kích +{crit_p}%"
    if code == "defense":
        return f"Defense Mult: x{cfg['step'] * level}"
    val = cfg["base"] + cfg["step"] * (level - cfg["start_level"]) if level >= cfg["start_level"] else 0
    if level == 0 and cfg["start_level"] == 0:
        val = 0
    suf = cfg.get("suffix", "")
    return f"{cfg['unit']}: {val}{suf}"
def _bang_max_members(bang):
    lvl = _bang_building_level(bang, "mainhall")
    cfg = BANG_BUILDINGS["mainhall"]
    return cfg["base"] + cfg["step"] * max(0, lvl - 1)
def _bang_defense_mult(bang):
    lvl = _bang_building_level(bang, "defense")
    return max(1, lvl)
def _bang_exp_buff_pct(bang):
    return 2 * _bang_building_level(bang, "library")
def _bang_array_bonus(bang):
    lvl = _bang_building_level(bang, "array")
    return {"exp": 2*lvl, "hp": 2*lvl, "dame": 1*lvl, "crit": int(0.5*lvl)}
_BANG_ID_COUNTER_PATH = f"{DATA_DIR}/bang_id_counter.json"
def _next_bang_id():
    os.makedirs(DATA_DIR, exist_ok=True)
    n = 1
    try:
        with open(_BANG_ID_COUNTER_PATH, "r", encoding="utf-8") as f:
            n = json.load(f).get("n", 1)
    except Exception:
        pass
    try:
        with open(_BANG_ID_COUNTER_PATH, "w", encoding="utf-8") as f:
            json.dump({"n": n + 1}, f)
    except Exception:
        pass
    return f"TM{n:03d}"
SECT_COLOR_PALETTE = [
    (60, 220, 90), (230, 45, 45), (60, 140, 230), (240, 190, 30),
    (180, 60, 220), (30, 200, 200), (240, 120, 30), (230, 60, 160),
    (140, 200, 40), (100, 100, 240),
]
SECT_COLOR_NAMES = {
    (60, 220, 90): "xanh lá", (230, 45, 45): "đỏ", (60, 140, 230): "xanh dương",
    (240, 190, 30): "vàng", (180, 60, 220): "tím", (30, 200, 200): "xanh ngọc",
    (240, 120, 30): "cam", (230, 60, 160): "hồng", (140, 200, 40): "vàng chanh",
    (100, 100, 240): "chàm",
}
def _all_bangs():
    os.makedirs(DATA_DIR, exist_ok=True)
    out = []
    for fn in os.listdir(DATA_DIR):
        if not fn.startswith("bang_") or not fn.endswith(".json"):
            continue
        try:
            with open(f"{DATA_DIR}/{fn}", "r", encoding="utf-8") as f:
                d = json.load(f)
            try:
                _bang_repair_id(d)
            except Exception:
                pass
            try:
                _bang_repair_color(d)
            except Exception:
                pass
            out.append((d.get("name"), d))
        except Exception:
            continue
    return out
def _find_bang_by_id_or_name(id_or_name):
    if not id_or_name:
        return None
    needle = id_or_name.strip().lower()
    for name, bang in _all_bangs():
        if (bang.get("id") or "").lower() == needle or (name or "").lower() == needle:
            return bang
    return None
_TERRITORY_PATH = f"{DATA_DIR}/territory.json"
_WAR_LOCK = threading.RLock()
def _load_territory():
    try:
        with open(_TERRITORY_PATH, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except Exception:
        return {}
    normalized = {}
    changed = False
    for vid, rec in raw.items():
        key = str(vid).lower()
        if key != vid or key in normalized:
            changed = True
        if key in normalized and (rec.get("hp", 0) or 0) < (normalized[key].get("hp", 0) or 0):
            continue
        normalized[key] = rec
    if changed:
        try:
            _save_territory(normalized)
        except Exception:
            pass
    return normalized
def _save_territory(t):
    os.makedirs(DATA_DIR, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix=".territory_", suffix=".tmp", dir=DATA_DIR)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(t, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, _TERRITORY_PATH)
    except Exception:
        try:
            os.remove(tmp_path)
        except Exception:
            pass
        raise
def _territory_max_hp_for(bang, vung_id):
    beast_lvl = (bang.get("beasts") or {}).get(vung_id, 0)
    return 1000 + _bang_defense_mult(bang) * 2000 + beast_lvl * 1500
def _bang_owned_vungs(bang_id):
    if not bang_id:
        return []
    territory = _load_territory()
    return sorted(vid for vid, rec in territory.items() if rec.get("owner") == bang_id)
def _bang_sync_territory_cache(bang):
    real = _bang_owned_vungs(bang.get("id"))
    if bang.get("territory") != real:
        bang["territory"] = real
        return True
    return False
def _bang_add_contribution(bang, uid, pts):
    contrib = bang.setdefault("contribution", {})
    contrib[uid] = contrib.get(uid, 0) + pts
def _bang_recalc_power(bang):
    bang["total_power"] = sum(
        _calc_combat_power(_load_player(mid) or {})
        for mid in bang.get("members", {})
        if _load_player(mid)
    )
    return bang["total_power"]
def _cmd_bang(self, data, userId, threadId, type, p, args, mentions=None):
    uid = str(userId)
    mentions = mentions or []
    sub = args[0].lower() if args else ""
    if sub in ("tao", "create") and len(args) >= 2:
        _bang_create(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("vao", "join") and len(args) >= 2:
        _bang_join(self, data, userId, threadId, type, p, " ".join(args[1:]).strip())
    elif sub in ("vao", "join"):
        _bang_join_invite(self, data, userId, threadId, type, p)
    elif sub in ("roi", "leave"):
        _bang_leave(self, data, userId, threadId, type, p)
    elif sub in ("xem", "info"):
        _bang_info(self, data, userId, threadId, type, p)
    elif sub in ("list", "ds", "danhsach"):
        page = 1
        if len(args) > 1:
            try:
                page = int(args[1])
            except Exception:
                page = 1
        _bang_list(self, data, userId, threadId, type, p, page)
    elif sub in ("nap", "donate") and len(args) >= 2:
        _bang_donate(self, data, userId, threadId, type, p, args[1])
    elif sub in ("upgrade", "nangcap"):
        _bang_upgrade(self, data, userId, threadId, type, p, args[1] if len(args) > 1 else "")
    elif sub in ("phong", "phongchuc", "promote"):
        _bang_phongchuc(self, data, userId, threadId, type, p, mentions, args[1:])
    elif sub in ("invite", "moi"):
        _bang_invite(self, data, userId, threadId, type, p, mentions)
    elif sub in ("apply", "xin", "xingianhap"):
        _bang_apply(self, data, userId, threadId, type, p, " ".join(args[1:]).strip())
    elif sub in ("accept", "duyet"):
        _bang_accept_reject(self, data, userId, threadId, type, p, mentions, args[1] if len(args) > 1 else "", accept=True)
    elif sub in ("reject", "tuchoidon"):
        _bang_accept_reject(self, data, userId, threadId, type, p, mentions, args[1] if len(args) > 1 else "", accept=False)
    elif sub in ("apps", "dondangky"):
        _bang_apps(self, data, userId, threadId, type, p)
    elif sub in ("tv", "members", "thanhvien"):
        _bang_info(self, data, userId, threadId, type, p)
    elif sub in ("kick", "truc", "truxuat"):
        _bang_kick(self, data, userId, threadId, type, p, mentions)
    elif sub in ("chuyen", "transfer"):
        _bang_transfer(self, data, userId, threadId, type, p, mentions)
    elif sub in ("giaitan", "disband"):
        _bang_disband(self, data, userId, threadId, type, p)
    elif sub in ("nv", "mission", "nhiemvu"):
        _bang_mission(self, data, userId, threadId, type, p)
    elif sub in ("congkich", "attack", "tancong"):
        _bang_congkich(self, data, userId, threadId, type, p, args[1] if len(args) > 1 else "")
    elif sub in ("tuyenchien", "declarewar"):
        _bang_tuyenchien(self, data, userId, threadId, type, p, args[1] if len(args) > 1 else "")
    elif sub in ("beast", "thanthu"):
        _bang_beast(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("tubo", "reinforce"):
        _bang_tubo(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("shop", "cuahang"):
        _bang_shop(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("help", "h", "?"):
        _bang_help(self, data, userId, threadId, type, p)
    else:
        parts = [
            ("🏰 HỆ THỐNG TÔNG MÔN 🏰\n\n", f"{COLOR_ORANGE}+b"),
            (f"🏯 Tông môn hiện tại: {p.get('bang') or 'Chưa gia nhập'}\n\n", None),
            ("🏯 QUẢN LÝ TÔNG MÔN:\n", f"{COLOR_GREEN}+b"),
            (f"🔷 {_cc(self)} sect create [Tên]", "b"), (f": Tạo Tông Môn ({_format_vn(SECT_CREATE_COST)} LT)\n", None),
            (f"🔷 {_cc(self)} sect info", "b"), (": Xem thông tin Tông Môn của bạn\n", None),
            (f"🔷 {_cc(self)} sect list", "b"), (": Danh sách Tông Môn server\n", None),
            (f"🔷 {_cc(self)} sect donate [Số tiền]", "b"), (": Cống hiến xây dựng Tông Môn\n", None),
            (f"🔷 {_cc(self)} sect upgrade [Mã]", "b"), (": Nâng cấp kiến trúc (Tông Chủ/Phó Tông Chủ)\n", None),
            (f"🔷 {_cc(self)} sect phongchuc [@Tag] [pho/truonglao/thanhvien]", "b"), (": Phong chức vụ\n", None),
            (f"🔷 {_cc(self)} sect invite [@Tag]", "b"), (": Mời thành viên\n", None),
            (f"🔷 {_cc(self)} sect join", "b"), (": Chấp nhận lời mời\n", None),
            (f"🔷 {_cc(self)} sect apply [ID/Tên]", "b"), (": Xin gia nhập Tông Môn\n", None),
            (f"🔷 {_cc(self)} sect accept [Tag/ID]", "b"), (": Duyệt đơn xin gia nhập (Quản trị)\n", None),
            (f"🔷 {_cc(self)} sect reject [Tag/ID]", "b"), (": Từ chối đơn (Quản trị)\n", None),
            (f"🔷 {_cc(self)} sect apps", "b"), (": Xem danh sách đơn xin vào\n", None),
            (f"🔷 {_cc(self)} sect leave", "b"), (": Rời Tông Môn (Mất cống hiến)\n", None),
            (f"🔷 {_cc(self)} sect kick [@Tag]", "b"), (": Trục xuất thành viên (Tông Chủ/Phó Tông Chủ)\n", None),
            (f"🔷 {_cc(self)} sect transfer [@Tag]", "b"), (": Chuyển nhượng chức Tông Chủ (Tông Chủ)\n", None),
            (f"🔷 {_cc(self)} sect disband", "b"), (": Giải tán Tông Môn (Tông Chủ)\n", None),
            (f"🔷 {_cc(self)} sect members", "b"), (": Xem danh sách thành viên\n", None),
            (f"🔷 {_cc(self)} sect mission", "b"), (": Nhiệm vụ Tông Môn hàng ngày\n", None),
            (f"🔷 {_cc(self)} sect shop", "b"), (": Mở Bảo Khố (đổi điểm cống hiến)\n\n", None),
            ("⚔️ CÔNG THÀNH CHIẾN (Bản Đồ Đại Thế Giới):\n", f"{COLOR_RED}+b"),
            (f"👉 {_cc(self)} sect congkich [ID_vùng]", "b"), (": Tấn công/chiếm lãnh địa tại vùng đó\n", None),
            (f"👉 {_cc(self)} sect tuyenchien [ID_vùng]", "b"), (": Tuyên chiến với Tông Môn đang trấn giữ vùng đó\n", None),
            (f"👉 {_cc(self)} sect beast [ID_vùng] [loại]", "b"), (": Triệu hồi/Nâng cấp Thần Thú trấn ải\n", None),
            (f"👉 {_cc(self)} sect tubo [ID_vùng] [LT]", "b"), (": Bơm máu/Gia cố Trận Pháp\n", None),
            ("💰 Quyền lợi Lãnh Chúa: ", "b"), ("thu thuế, buff +50% sản lượng thành viên, tự động Đội Tuần Tra chặn địch!\n\n", None),
            ("🎨 CHẤM MÀU BẢN ĐỒ: ", f"{COLOR_ORANGE}+b"), (f"mỗi Tông Môn có 1 màu riêng — gõ {_cc(self)} bando để xem chấm + tên Tông Môn cùng màu tại lãnh địa đang chiếm.\n\n", None),
            (f"💡 Gõ {_cc(self)} tongmon (hoặc {_cc(self)} sect) để xem lại menu này bất cứ lúc nào.", None),
        ]
        _reply_rich(self, data, userId, threadId, type, parts)
def _bang_help(self, data, userId, threadId, type, p):
    cmd = _cc(self)
    rows = [
        (f"sect create [Tên]",              "__SECT_CREATE_COST__"),
        (f"sect info",                       "Xem thông tin Tông Môn của bạn"),
        (f"sect list",                        "Danh sách Tông Môn server"),
        (f"sect donate [Số tiền]",           "Cống hiến xây dựng Tông Môn"),
        (f"sect upgrade [Mã]",               "Nâng cấp kiến trúc (Tông Chủ/Phó Tông Chủ)"),
        (f"sect phongchuc [@Tag] [pho/truonglao/thanhvien]", "Phong chức vụ"),
        (f"sect invite [@Tag]",              "Mời thành viên"),
        (f"sect join",                        "Chấp nhận lời mời"),
        (f"sect apply [ID/Tên]",             "Xin gia nhập Tông Môn"),
        (f"sect accept [Tag/ID]",            "Duyệt đơn xin gia nhập (Quản trị)"),
        (f"sect reject [Tag/ID]",            "Từ chối đơn (Quản trị)"),
        (f"sect apps",                        "Xem danh sách đơn xin vào"),
        (f"sect leave",                       "Rời Tông Môn (Mất cống hiến)"),
        (f"sect kick [@Tag]",                "Trục xuất thành viên (Tông Chủ/Phó Tông Chủ)"),
        (f"sect transfer [@Tag]",            "Chuyển nhượng chức Tông Chủ (Tông Chủ)"),
        (f"sect disband",                    "Giải tán Tông Môn (Tông Chủ)"),
        (f"sect members",                    "Xem danh sách thành viên"),
        (f"sect mission",                    "Nhiệm vụ Tông Môn hàng ngày"),
        (f"sect congkich [ID_vùng]",         "Tấn công chiếm Lãnh địa"),
        (f"sect tuyenchien [ID_vùng]",       "Tuyên chiến với Tông Môn khác"),
        (f"sect beast [ID_vùng] [loại]",     "Triệu hồi/Nâng cấp Thần Thú"),
        (f"sect tubo [ID_vùng] [LT]",        "Bơm máu/Nâng cấp Trận Pháp"),
        (f"sect shop",                        "Mở cửa hàng Tông Môn"),
    ]
    parts = [("🏰 HỆ THỐNG TÔNG MÔN 🏰\n", f"{COLOR_ORANGE}+b")]
    for i, (c, desc) in enumerate(rows):
        parts.append((f"🔷 {cmd} {c}", "b"))
        end = "\n" if i < len(rows) - 1 else ""
        if desc == "__SECT_CREATE_COST__":
            parts.append((f": Tạo Tông Môn ({_format_vn(SECT_CREATE_COST)} LT){end}", None))
        else:
            parts.append((f": {desc}{end}", None))
    _reply_rich(self, data, userId, threadId, type, parts)
def _bang_create(self, data, userId, threadId, type, p, name_parts):
    uid = str(userId)
    if p.get("bang"):
        body = f"  Bạn đang trong Tông Môn '{p['bang']}' — rời trước đã!"
        self.replyMessageStyle(_msg_box("❌", "TÔNG MÔN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if p.get("stones", 0) < SECT_CREATE_COST:
        body = f"  Cần {_format_num(SECT_CREATE_COST)} LT, bạn có {_format_num(p.get('stones',0))} LT."
        self.replyMessageStyle(_msg_box("❌", "TÔNG MÔN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    bang_name = " ".join(name_parts).strip()[:30]
    if not bang_name:
        body = "  Tên Tông Môn không được để trống!"
        self.replyMessageStyle(_msg_box("❌", "TÔNG MÔN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if _load_bang(bang_name):
        body = f"  Tông Môn '{bang_name}' đã tồn tại!"
        self.replyMessageStyle(_msg_box("❌", "TÔNG MÔN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p["stones"] -= SECT_CREATE_COST
    p["bang"]    = bang_name
    bang_id  = _next_bang_id()
    color    = SECT_COLOR_PALETTE[int(hashlib.md5(bang_id.encode()).hexdigest(), 16) % len(SECT_COLOR_PALETTE)]
    bang_data = {
        "name":        bang_name,
        "id":          bang_id,
        "leader":      uid,
        "members":     {uid: {"name": p["name"], "rank": "Tông Chủ"}},
        "created_at":  int(time.time()),
        "total_power": _calc_combat_power(p),
        "quy":         0,
        "last_mission": {},
        "buildings":   {"mainhall": 1},
        "contribution": {},
        "invites":     [],
        "applications": [],
        "territory":   [],
        "beasts":      {},
        "at_war":      [],
        "color":       list(color),
    }
    _save_bang(bang_name, bang_data)
    _save_player(uid, p)
    color_name = SECT_COLOR_NAMES.get(color, "xanh")
    parts = [
        ("🏯 KHAI TÔNG LẬP PHÁI THÀNH CÔNG\n\n", f"{COLOR_GREEN}+b"),
        (f"{bang_name}", f"{COLOR_GREEN}+b"), (f" [{bang_id}]\n", None),
        ("Tông Chủ: ", None), (f"{p['name']}\n", "b"),
        ("Chi phí: ", None), (f"-{_format_num(SECT_CREATE_COST)} LT", f"{COLOR_ORANGE}+b"), (" · Còn: ", None), (f"{_format_num(p['stones'])} LT\n", f"{COLOR_ORANGE}+b"),
        ("🎨 Màu chấm bản đồ: ", None), (f"{color_name}\n\n", "b"),
        (f"👉 {_cc(self)} sect donate [số]", f"{COLOR_YELLOW}+b"), (" nạp quỹ · ", None),
        (f"{_cc(self)} sect upgrade mainhall", f"{COLOR_YELLOW}+b"), (" nâng Đại Điện", None),
    ]
    _reply_rich(self, data, userId, threadId, type, parts)
def _bang_join(self, data, userId, threadId, type, p, bang_name):
    uid = str(userId)
    if p.get("bang"):
        body = f"  Bạn đang trong Tông Môn '{p['bang']}' — rời trước đã!"
        self.replyMessageStyle(_msg_box("❌", "TÔNG MÔN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    bang = _load_bang(bang_name)
    if not bang:
        body = f"  Không tìm thấy Tông Môn '{bang_name}'!"
        self.replyMessageStyle(_msg_box("❌", "TÔNG MÔN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    max_members = _bang_max_members(bang)
    if len(bang.get("members", {})) >= max_members:
        body = f"  '{bang_name}' đã đầy ({max_members} người)! Nhờ Tông Chủ nâng Đại Điện."
        self.replyMessageStyle(_msg_box("❌", "TÔNG MÔN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p["bang"] = bang_name
    p["atk"]  = p.get("atk", 10) + 100
    p["def"]  = p.get("def", 10) + 100
    p["bang_qi_bonus"] = 0.10
    bang["members"][uid] = {"name": p["name"], "rank": "Thành Viên"}
    _bang_recalc_power(bang)
    _save_bang(bang_name, bang)
    _save_player(uid, p)
    parts = [
        ("🏯 GIA NHẬP THÀNH CÔNG\n\n", f"{COLOR_GREEN}+b"),
        (f"{bang_name}", f"{COLOR_GREEN}+b"), (f" · {len(bang['members'])} thành viên\n", None),
        ("Tông Chủ: ", None), (f"{bang['members'].get(bang['leader'],{}).get('name','?')}\n\n", "b"),
        ("✦ Bonus: ", "b"), ("⚔️+100 công · 🛡️+100 thủ · 💧+10% linh khí · 💠+5% linh thạch mine", f"{COLOR_ORANGE}+b"),
    ]
    _reply_rich(self, data, userId, threadId, type, parts)
def _bang_leave(self, data, userId, threadId, type, p):
    uid = str(userId)
    if not p.get("bang"):
        body = "  Bạn chưa gia nhập Tông Môn nào!"
        self.replyMessageStyle(_msg_box("❌", "TÔNG MÔN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    bang_name = p["bang"]
    bang      = _load_bang(bang_name)
    p["bang"] = None
    p["atk"]  = max(10, p.get("atk", 10) - 100)
    p["def"]  = max(10, p.get("def", 10) - 100)
    p.pop("bang_qi_bonus", None)
    _save_player(uid, p)
    if bang:
        bang["members"].pop(uid, None)
        if not bang["members"]:
            try:
                os.remove(_path_bang(bang_name))
            except Exception:
                pass
        else:
            _save_bang(bang_name, bang)
    parts = [("🏯 ĐÃ RỜI ", f"{COLOR_YELLOW}+b"), (f"{bang_name}", f"{COLOR_YELLOW}+b")]
    _reply_rich(self, data, userId, threadId, type, parts)
def _bang_info(self, data, userId, threadId, type, p):
    bang_name = p.get("bang")
    if not bang_name:
        parts = [
            ("🏯 Bạn chưa gia nhập Tông Môn!\n\n", f"{COLOR_YELLOW}+b"),
            (f"{_cc(self)} sect list", f"{COLOR_YELLOW}+b"), (" — xem danh sách\n", None),
            (f"{_cc(self)} sect apply [ID/Tên]", f"{COLOR_YELLOW}+b"), (" — xin gia nhập", None),
        ]
        _reply_rich(self, data, userId, threadId, type, parts)
        return
    bang = _load_bang(bang_name)
    if not bang:
        body = f"  Không tải được thông tin Tông Môn '{bang_name}'!"
        self.replyMessageStyle(_msg_box("❌", "TÔNG MÔN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if _bang_sync_territory_cache(bang):
        _save_bang(bang_name, bang)
    territory = bang.get("territory", [])
    ter_text = ", ".join(v.upper() for v in territory) if territory else "Chưa có"
    max_members = _bang_max_members(bang)
    parts = [
        ("🏯 ", None), (f"{bang_name}", f"{COLOR_ORANGE}+b"), (f" [{bang.get('id','?')}]\n\n", None),
        ("Tông Chủ: ", None), (f"{bang['members'].get(bang['leader'],{}).get('name','?')}\n", "b"),
        ("🏆 Cấp Đại Điện: ", None), (f"{_bang_building_level(bang,'mainhall')}\n", f"{COLOR_GREEN}+b"),
        ("💰 Quỹ: ", None), (f"{_format_num(bang.get('quy',0))} LT\n", f"{COLOR_ORANGE}+b"),
        ("⚡ Chiến lực: ", None), (f"{_format_num(bang.get('total_power',0))}\n", f"{COLOR_ORANGE}+b"),
        ("👤 Thành viên: ", None), (f"{len(bang['members'])}/{max_members}\n", f"{COLOR_GREEN}+b"),
        ("🗺️ Lãnh địa: ", None), (f"{ter_text}\n\n", f"{COLOR_GREEN}+b"),
        ("🏛️ KIẾN TRÚC\n", f"{COLOR_ORANGE}+b"),
    ]
    for code, cfg in BANG_BUILDINGS.items():
        lvl = _bang_building_level(bang, code)
        parts.append((f"{cfg['emoji']} {cfg['name']}", "b"))
        parts.append((f": Lv.{lvl}/{cfg['max_level']} ({_bang_building_effect_text(code, lvl)})\n", None))
    parts.append((f"\n👤 THÀNH VIÊN ({len(bang['members'])})\n", f"{COLOR_ORANGE}+b"))
    for mid, mdata in bang.get("members", {}).items():
        mp       = _load_player(mid)
        realm_txt = _get_realm(mp["realm"])["name"] if mp else "?"
        parts.append((f"{mdata['rank']}", "b"))
        parts.append((f": {mdata['name']} ({realm_txt})\n", None))
    _reply_rich(self, data, userId, threadId, type, parts)
def _bang_donate(self, data, userId, threadId, type, p, amount_str):
    uid = str(userId)
    bang_name = p.get("bang")
    if not bang_name:
        body = "  Bạn chưa gia nhập tông môn nào!"
        self.replyMessageStyle(_msg_box("❌", "CỐNG HIẾN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    amount = _parse_amount_lt(amount_str)
    if not amount or amount <= 0:
        body = f"  Số linh thạch cống hiến không hợp lệ!\n  VD: {_cc(self)} sect donate 1000000 (hoặc 1m/1tỷ)"
        self.replyMessageStyle(_msg_box("❌", "CỐNG HIẾN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if p.get("stones", 0) < amount:
        body = f"  Không đủ linh thạch! Bạn chỉ có {_format_num(p.get('stones',0))} LT."
        self.replyMessageStyle(_msg_box("❌", "CỐNG HIẾN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    bang = _load_bang(bang_name)
    if not bang:
        body = "  Không tải được thông tin tông môn!"
        self.replyMessageStyle(_msg_box("❌", "CỐNG HIẾN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p["stones"] -= amount
    bang["quy"] = bang.get("quy", 0) + amount
    _bang_add_contribution(bang, uid, amount)
    _save_player(uid, p)
    _save_bang(bang_name, bang)
    parts = [
        ("📦 CỐNG HIẾN THÀNH CÔNG\n\n", f"{COLOR_GREEN}+b"),
        ("Đã nạp: ", None), (f"{_format_num(amount)} LT\n", f"{COLOR_ORANGE}+b"),
        ("💰 Quỹ hiện tại: ", None), (f"{_format_num(bang['quy'])} LT\n", f"{COLOR_ORANGE}+b"),
        ("📈 Cống hiến cá nhân: ", None), (f"+{_format_num(amount)}\n", f"{COLOR_YELLOW}+b"),
        ("Linh thạch còn: ", None), (f"{_format_num(p['stones'])} LT", None),
    ]
    _reply_rich(self, data, userId, threadId, type, parts)
def _bang_phongchuc(self, data, userId, threadId, type, p, mentions, role_args):
    uid = str(userId)
    bang_name = p.get("bang")
    if not bang_name:
        body = "  Bạn chưa gia nhập tông môn nào!"
        self.replyMessageStyle(_msg_box("❌", "PHONG CHỨC", body), data, threadId, type, color="r", title="", userId=userId)
        return
    bang = _load_bang(bang_name)
    if not bang or bang.get("leader") != uid:
        body = "  Chỉ Tông Chủ mới có quyền phong chức!"
        self.replyMessageStyle(_msg_box("❌", "PHONG CHỨC", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if not mentions:
        body = f"  Tag người cần phong chức!\n  {_cc(self)} sect phongchuc [@tag] [pho/truonglao/thanhvien]"
        self.replyMessageStyle(_msg_box("❌", "PHONG CHỨC", body), data, threadId, type, color="r", title="", userId=userId)
        return
    target_uid = str(mentions[0])
    if target_uid not in bang.get("members", {}):
        body = "  Người này không phải thành viên tông môn!"
        self.replyMessageStyle(_msg_box("❌", "PHONG CHỨC", body), data, threadId, type, color="r", title="", userId=userId)
        return
    role_key = (role_args[0].lower() if role_args else "thanhvien")
    role_map = {"pho": "Phó Tông Chủ", "truonglao": "Trưởng Lão", "thanhvien": "Thành Viên"}
    role_name = role_map.get(role_key, "Thành Viên")
    bang["members"][target_uid]["rank"] = role_name
    _save_bang(bang_name, bang)
    parts = [
        ("👑 ", None), (f"{bang['members'][target_uid]['name']}", f"{COLOR_GREEN}+b"),
        (" đã được phong làm ", None), (f"{role_name}", f"{COLOR_GREEN}+b"), ("!", None),
    ]
    _reply_rich(self, data, userId, threadId, type, parts)
def _bang_kick(self, data, userId, threadId, type, p, mentions):
    uid = str(userId)
    bang_name = p.get("bang")
    if not bang_name:
        body = "  Bạn chưa gia nhập tông môn nào!"
        self.replyMessageStyle(_msg_box("❌", "TRỤC XUẤT", body), data, threadId, type, color="r", title="", userId=userId)
        return
    bang = _load_bang(bang_name)
    if not bang or bang.get("leader") != uid:
        body = "  Chỉ Tông Chủ mới có quyền trục xuất thành viên!"
        self.replyMessageStyle(_msg_box("❌", "TRỤC XUẤT", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if not mentions:
        body = f"  Tag người cần trục xuất!\n  {_cc(self)} sect kick [@tag]"
        self.replyMessageStyle(_msg_box("❌", "TRỤC XUẤT", body), data, threadId, type, color="r", title="", userId=userId)
        return
    target_uid = str(mentions[0])
    if target_uid == uid:
        body = "  Bạn không thể tự trục xuất chính mình! Dùng lệnh 'giaitan' hoặc 'roi'."
        self.replyMessageStyle(_msg_box("❌", "TRỤC XUẤT", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if target_uid not in bang.get("members", {}):
        body = "  Người này không phải thành viên tông môn!"
        self.replyMessageStyle(_msg_box("❌", "TRỤC XUẤT", body), data, threadId, type, color="r", title="", userId=userId)
        return
    name = bang["members"][target_uid]["name"]
    bang["members"].pop(target_uid, None)
    _save_bang(bang_name, bang)
    target_p = _load_player(target_uid)
    if target_p:
        target_p["bang"] = None
        target_p["atk"] = max(10, target_p.get("atk", 10) - 100)
        target_p["def"] = max(10, target_p.get("def", 10) - 100)
        target_p.pop("bang_qi_bonus", None)
        _save_player(target_uid, target_p)
    parts = [("🚫 ", None), (f"{name}", f"{COLOR_YELLOW}+b"), (" đã bị trục xuất khỏi Tông Môn!", None)]
    _reply_rich(self, data, userId, threadId, type, parts)
def _bang_transfer(self, data, userId, threadId, type, p, mentions):
    uid = str(userId)
    bang_name = p.get("bang")
    if not bang_name:
        body = "  Bạn chưa gia nhập tông môn nào!"
        self.replyMessageStyle(_msg_box("❌", "CHUYỂN NHƯỢNG", body), data, threadId, type, color="r", title="", userId=userId)
        return
    bang = _load_bang(bang_name)
    if not bang or bang.get("leader") != uid:
        body = "  Chỉ Tông Chủ mới có quyền chuyển nhượng chức vị!"
        self.replyMessageStyle(_msg_box("❌", "CHUYỂN NHƯỢNG", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if not mentions:
        body = f"  Tag người kế nhiệm!\n  {_cc(self)} sect transfer [@tag]"
        self.replyMessageStyle(_msg_box("❌", "CHUYỂN NHƯỢNG", body), data, threadId, type, color="r", title="", userId=userId)
        return
    target_uid = str(mentions[0])
    if target_uid not in bang.get("members", {}):
        body = "  Người này không phải thành viên tông môn!"
        self.replyMessageStyle(_msg_box("❌", "CHUYỂN NHƯỢNG", body), data, threadId, type, color="r", title="", userId=userId)
        return
    bang["members"][uid]["rank"] = "Trưởng Lão"
    bang["members"][target_uid]["rank"] = "Tông Chủ"
    bang["leader"] = target_uid
    _save_bang(bang_name, bang)
    parts = [
        ("👑 ", None), (f"{bang['members'][target_uid]['name']}", f"{COLOR_GREEN}+b"),
        (" đã trở thành Tông Chủ mới của ", None), (f"{bang_name}", f"{COLOR_GREEN}+b"), ("!", None),
    ]
    _reply_rich(self, data, userId, threadId, type, parts)
def _bang_disband(self, data, userId, threadId, type, p):
    uid = str(userId)
    bang_name = p.get("bang")
    if not bang_name:
        body = "  Bạn chưa gia nhập tông môn nào!"
        self.replyMessageStyle(_msg_box("❌", "GIẢI TÁN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    bang = _load_bang(bang_name)
    if not bang or bang.get("leader") != uid:
        body = "  Chỉ Tông Chủ mới có quyền giải tán tông môn!"
        self.replyMessageStyle(_msg_box("❌", "GIẢI TÁN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    for mid in list(bang.get("members", {}).keys()):
        mp = _load_player(mid)
        if mp:
            mp["bang"] = None
            mp["atk"] = max(10, mp.get("atk", 10) - 100)
            mp["def"] = max(10, mp.get("def", 10) - 100)
            mp.pop("bang_qi_bonus", None)
            _save_player(mid, mp)
    try:
        os.remove(_path_bang(bang_name))
    except Exception:
        pass
    parts = [("💥 ", None), (f"{bang_name}", f"{COLOR_YELLOW}+b"), (" đã bị giải tán!", None)]
    _reply_rich(self, data, userId, threadId, type, parts)
def _bang_mission(self, data, userId, threadId, type, p):
    uid = str(userId)
    bang_name = p.get("bang")
    if not bang_name:
        body = "  Bạn chưa gia nhập tông môn nào!"
        self.replyMessageStyle(_msg_box("❌", "NHIỆM VỤ TÔNG MÔN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    bang = _load_bang(bang_name)
    if not bang:
        body = "  Không tải được thông tin tông môn!"
        self.replyMessageStyle(_msg_box("❌", "NHIỆM VỤ TÔNG MÔN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    today = int(time.time()) // 86400
    last_map = bang.setdefault("last_mission", {})
    if last_map.get(uid) == today:
        body = "  Bạn đã nhận nhiệm vụ tông môn hôm nay rồi, hãy quay lại vào ngày mai!"
        self.replyMessageStyle(_msg_box("⏳", "NHIỆM VỤ TÔNG MÔN", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    reward_stone = random.randint(20, 60)
    reward_qi    = int(random.randint(200, 600) * QI_EARN_MULT)
    last_map[uid] = today
    bang["quy"] = bang.get("quy", 0) + max(1, reward_stone // 5)
    _save_bang(bang_name, bang)
    p["stones"] = p.get("stones", 0) + reward_stone
    p["qi"] = p.get("qi", 0) + reward_qi
    p["qi_total"] = p.get("qi_total", 0) + reward_qi
    _save_player(uid, p)
    parts = [
        ("📜 HOÀN THÀNH NHIỆM VỤ TÔNG MÔN\n\n", f"{COLOR_GREEN}+b"),
        ("💠 ", None), (f"+{reward_stone} Linh Thạch\n", f"{COLOR_ORANGE}+b"),
        ("💧 ", None), (f"+{reward_qi} Linh Khí\n", f"{COLOR_GREEN}+b"),
        ("📦 Quỹ Tông Môn: ", None), (f"+{max(1, reward_stone // 5)}💠", f"{COLOR_ORANGE}+b"),
    ]
    _reply_rich(self, data, userId, threadId, type, parts)
def _bang_list(self, data, userId, threadId, type, p, page=1):
    bangs = sorted(_all_bangs(), key=lambda x: x[1].get("quy", 0), reverse=True)
    if not bangs:
        body = f"  Chưa có Tông Môn nào được lập!\n\n  👉 {_cc(self)} sect create [Tên] để khai tông lập phái đầu tiên."
        self.replyMessageStyle(_msg_box("🏆", "BẢNG VÀNG TÔNG MÔN", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    per_page = 10
    total_page = max(1, (len(bangs) + per_page - 1) // per_page)
    page = max(1, min(page, total_page))
    chunk = bangs[(page-1)*per_page: page*per_page]
    parts = [(f"🏆 BẢNG VÀNG TÔNG MÔN 🏆\n", f"{COLOR_ORANGE}+b"),
             (f"Trang {page}/{total_page} (Lệnh xem: {_cc(self)} sect list [trang])\n\n", None)]
    for i, (name, bang) in enumerate(chunk, start=(page-1)*per_page+1):
        lvl = _bang_building_level(bang, "mainhall")
        parts.append((f"#{i} [{bang.get('id','?')}] [Lv.{lvl}] ", f"{COLOR_ORANGE}+b"))
        parts.append((f"{name}\n", "b"))
        parts.append(("  💰 Quỹ: ", None)); parts.append((f"{_format_num(bang.get('quy',0))}\n", COLOR_YELLOW))
        parts.append(("  👤 Thành viên: ", None)); parts.append((f"{len(bang.get('members',{}))}/{_bang_max_members(bang)}\n\n", COLOR_GREEN))
    _reply_rich(self, data, userId, threadId, type, parts)
def _bang_upgrade(self, data, userId, threadId, type, p, code_arg):
    uid = str(userId)
    bang_name = p.get("bang")
    if not bang_name:
        body = "  Bạn chưa gia nhập Tông Môn nào!"
        self.replyMessageStyle(_msg_box("❌", "NÂNG CẤP TÔNG MÔN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    bang = _load_bang(bang_name)
    if not bang or bang.get("leader") != uid and bang["members"].get(uid, {}).get("rank") != "Phó Tông Chủ":
        body = "  Chỉ Tông Chủ/Phó Tông Chủ mới có quyền nâng cấp kiến trúc!"
        self.replyMessageStyle(_msg_box("❌", "NÂNG CẤP TÔNG MÔN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    code = BANG_BUILDING_ALIASES.get((code_arg or "").lower())
    if not code:
        parts = [("⚙️ [NÂNG CẤP KIẾN TRÚC TÔNG MÔN]\n\n", f"{COLOR_ORANGE}+b")]
        for c, cfg in BANG_BUILDINGS.items():
            lvl = _bang_building_level(bang, c)
            parts.append((f"◈ {cfg['name']} (Mã: ", None)); parts.append((c, COLOR_YELLOW)); parts.append((")\n", None))
            parts.append((f"  Cấp độ hiện tại: Lv.{lvl}/{cfg['max_level']}\n", COLOR_GREEN))
            parts.append((f"  Hiệu quả hiện tại: {_bang_building_effect_text(c, lvl)}\n", COLOR_ORANGE))
            if lvl < cfg["max_level"]:
                cost = _bang_building_cost(c, lvl+1)
                cur_name = "Cực Phẩm LT (Túi cá nhân)" if cfg["currency"] == "stones_high" else "Linh Thạch (Ngân quỹ)"
                parts.append((f"  Chi phí lên Lv.{lvl+1}: {_format_num(cost)} [{cur_name}]\n", None))
                parts.append((f"  Hiệu quả tiếp theo: {_bang_building_effect_text(c, lvl+1)}\n\n", COLOR_ORANGE))
            else:
                parts.append(("  ✅ Đã đạt cấp tối đa!\n\n", COLOR_YELLOW))
        parts.append((f"👉 Dùng lệnh: {_cc(self)} sect upgrade [Mã]\nVí dụ: {_cc(self)} sect upgrade mainhall", None))
        _reply_rich(self, data, userId, threadId, type, parts)
        return
    cfg = BANG_BUILDINGS[code]
    lvl = _bang_building_level(bang, code)
    if lvl >= cfg["max_level"]:
        body = f"  {cfg['name']} đã đạt cấp tối đa Lv.{cfg['max_level']}!"
        self.replyMessageStyle(_msg_box("✅", "NÂNG CẤP TÔNG MÔN", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    cost = _bang_building_cost(code, lvl+1)
    if cfg["currency"] == "stones_high":
        if p.get("stones_high", 0) < cost:
            body = f"  ⚠️ Cực Phẩm LT cá nhân không đủ!\n  Cần: {_format_num(cost)}.\n  Hiện có: {_format_num(p.get('stones_high',0))}."
            self.replyMessageStyle(_msg_box("⚠️", "NÂNG CẤP TÔNG MÔN", body), data, threadId, type, color="r", title="", userId=userId)
            return
        p["stones_high"] -= cost
        _save_player(uid, p)
    else:
        if bang.get("quy", 0) < cost:
            body = f"  ⚠️ Ngân Quỹ Tông Môn không đủ!\n  Cần: {_format_num(cost)} LT để lên cấp {lvl+1}.\n  Hiện có: {_format_num(bang.get('quy',0))} LT."
            self.replyMessageStyle(_msg_box("⚠️", "NÂNG CẤP TÔNG MÔN", body), data, threadId, type, color="r", title="", userId=userId)
            return
        bang["quy"] -= cost
    bang.setdefault("buildings", {})[code] = lvl + 1
    _save_bang(bang_name, bang)
    parts = [
        ("⚙️ NÂNG CẤP THÀNH CÔNG\n\n", f"{COLOR_GREEN}+b"),
        (f"{cfg['name']}", f"{COLOR_GREEN}+b"), (f" lên Cấp {lvl+1}!\n", None),
        ("💸 Tiêu hao: ", None), (f"-{_format_num(cost)} {'LT cá nhân' if cfg['currency']=='stones_high' else 'LT (Ngân Quỹ)'}\n", f"{COLOR_ORANGE}+b"),
        ("✨ Hiệu ứng mới: ", None), (f"{_bang_building_effect_text(code, lvl+1)}", f"{COLOR_GREEN}+b"),
    ]
    _reply_rich(self, data, userId, threadId, type, parts)
def _bang_invite(self, data, userId, threadId, type, p, mentions):
    uid = str(userId)
    bang_name = p.get("bang")
    if not bang_name:
        body = "  Bạn chưa gia nhập Tông Môn nào!"
        self.replyMessageStyle(_msg_box("❌", "MỜI THÀNH VIÊN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    bang = _load_bang(bang_name)
    rank = bang.get("members", {}).get(uid, {}).get("rank")
    if rank not in ("Tông Chủ", "Phó Tông Chủ"):
        body = "  Chỉ Tông Chủ/Phó Tông Chủ mới có quyền mời thành viên!"
        self.replyMessageStyle(_msg_box("❌", "MỜI THÀNH VIÊN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if not mentions:
        body = f"  Tag người muốn mời!\n  {_cc(self)} sect invite [@Tag]"
        self.replyMessageStyle(_msg_box("❌", "MỜI THÀNH VIÊN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    target_uid = str(mentions[0])
    if target_uid in bang.get("members", {}):
        body = "  Người này đã ở trong Tông Môn rồi!"
        self.replyMessageStyle(_msg_box("❌", "MỜI THÀNH VIÊN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    invites = bang.setdefault("invites", [])
    if target_uid not in invites:
        invites.append(target_uid)
        _save_bang(bang_name, bang)
    parts = [
        ("📨 Đã gửi lời mời gia nhập ", f"{COLOR_GREEN}+b"), (f"{bang_name}", f"{COLOR_GREEN}+b"), ("!\n", None),
        (f"👉 Đối phương gõ {_cc(self)} sect join", f"{COLOR_YELLOW}+b"), (" để chấp nhận.", None),
    ]
    _reply_rich(self, data, userId, threadId, type, parts)
def _bang_join_invite(self, data, userId, threadId, type, p):
    uid = str(userId)
    if p.get("bang"):
        body = f"  Bạn đang trong Tông Môn '{p['bang']}'. Hãy rời trước!"
        self.replyMessageStyle(_msg_box("❌", "TÔNG MÔN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    invited_bang = None
    for name, bang in _all_bangs():
        if uid in bang.get("invites", []):
            invited_bang = (name, bang)
            break
    if not invited_bang:
        body = f"  Bạn chưa có lời mời gia nhập Tông Môn nào!\n  👉 {_cc(self)} sect apply [ID/Tên] để xin gia nhập chủ động."
        self.replyMessageStyle(_msg_box("❌", "CHẤP NHẬN LỜI MỜI", body), data, threadId, type, color="r", title="", userId=userId)
        return
    bang_name, bang = invited_bang
    max_members = _bang_max_members(bang)
    if len(bang.get("members", {})) >= max_members:
        body = f"  Tông Môn '{bang_name}' đã đầy ({max_members} người)!"
        self.replyMessageStyle(_msg_box("❌", "TÔNG MÔN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    bang["invites"].remove(uid)
    bang["members"][uid] = {"name": p["name"], "rank": "Thành Viên"}
    _bang_recalc_power(bang)
    _save_bang(bang_name, bang)
    p["bang"] = bang_name
    p["atk"]  = p.get("atk", 10) + 100
    p["def"]  = p.get("def", 10) + 100
    p["bang_qi_bonus"] = 0.10
    _save_player(uid, p)
    parts = [("🏯 Đã gia nhập ", f"{COLOR_GREEN}+b"), (f"{bang_name}", f"{COLOR_GREEN}+b"), ("!", None)]
    _reply_rich(self, data, userId, threadId, type, parts)
def _bang_apply(self, data, userId, threadId, type, p, id_or_name):
    uid = str(userId)
    if p.get("bang"):
        body = f"  Bạn đang trong Tông Môn '{p['bang']}'. Hãy rời trước!"
        self.replyMessageStyle(_msg_box("❌", "XIN GIA NHẬP", body), data, threadId, type, color="r", title="", userId=userId)
        return
    bang = _find_bang_by_id_or_name(id_or_name)
    if not bang:
        body = f"  Không tìm thấy Tông Môn '{id_or_name}'!\n  👉 {_cc(self)} sect list để xem danh sách."
        self.replyMessageStyle(_msg_box("❌", "XIN GIA NHẬP", body), data, threadId, type, color="r", title="", userId=userId)
        return
    apps = bang.setdefault("applications", [])
    if uid in apps:
        body = "  Bạn đã gửi đơn xin gia nhập rồi, hãy đợi duyệt!"
        self.replyMessageStyle(_msg_box("⏳", "XIN GIA NHẬP", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    apps.append(uid)
    _save_bang(bang["name"], bang)
    parts = [
        ("📨 Đã gửi đơn xin gia nhập ", f"{COLOR_GREEN}+b"), (f"{bang['name']} [{bang.get('id','?')}]", f"{COLOR_GREEN}+b"), ("!\n", None),
        ("👉 Đợi Tông Chủ/Phó Tông Chủ duyệt đơn.", None),
    ]
    _reply_rich(self, data, userId, threadId, type, parts)
def _bang_apps(self, data, userId, threadId, type, p):
    uid = str(userId)
    bang_name = p.get("bang")
    if not bang_name:
        body = "  Bạn chưa gia nhập Tông Môn nào!"
        self.replyMessageStyle(_msg_box("❌", "ĐƠN XIN GIA NHẬP", body), data, threadId, type, color="r", title="", userId=userId)
        return
    bang = _load_bang(bang_name)
    rank = bang.get("members", {}).get(uid, {}).get("rank")
    if rank not in ("Tông Chủ", "Phó Tông Chủ"):
        body = "  Chỉ Tông Chủ/Phó Tông Chủ mới xem được đơn xin gia nhập!"
        self.replyMessageStyle(_msg_box("❌", "ĐƠN XIN GIA NHẬP", body), data, threadId, type, color="r", title="", userId=userId)
        return
    apps = bang.get("applications", [])
    if not apps:
        body = "  Hiện chưa có đơn xin gia nhập nào."
        self.replyMessageStyle(_msg_box("📭", "ĐƠN XIN GIA NHẬP", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    parts = [("📋 ĐƠN XIN GIA NHẬP\n\n", f"{COLOR_ORANGE}+b")]
    for aid in apps:
        ap = _load_player(aid)
        parts.append((f"{ap['name'] if ap else aid}", "b"))
        parts.append((f" (ID: {aid})\n", None))
    parts.append((f"\n👉 {_cc(self)} sect accept [ID]", f"{COLOR_YELLOW}+b"))
    parts.append((" / ", None))
    parts.append((f"{_cc(self)} sect reject [ID]", f"{COLOR_YELLOW}+b"))
    _reply_rich(self, data, userId, threadId, type, parts)
def _bang_accept_reject(self, data, userId, threadId, type, p, mentions, arg, accept=True):
    uid = str(userId)
    bang_name = p.get("bang")
    label = "DUYỆT ĐƠN" if accept else "TỪ CHỐI ĐƠN"
    if not bang_name:
        body = "  Bạn chưa gia nhập Tông Môn nào!"
        self.replyMessageStyle(_msg_box("❌", label, body), data, threadId, type, color="r", title="", userId=userId)
        return
    bang = _load_bang(bang_name)
    rank = bang.get("members", {}).get(uid, {}).get("rank")
    if rank not in ("Tông Chủ", "Phó Tông Chủ"):
        body = "  Chỉ Tông Chủ/Phó Tông Chủ mới có quyền duyệt đơn!"
        self.replyMessageStyle(_msg_box("❌", label, body), data, threadId, type, color="r", title="", userId=userId)
        return
    target_uid = str(mentions[0]) if mentions else (arg or "").strip()
    apps = bang.get("applications", [])
    if not target_uid or target_uid not in apps:
        body = f"  Không tìm thấy đơn xin gia nhập của người này!\n  👉 {_cc(self)} sect apps để xem danh sách."
        self.replyMessageStyle(_msg_box("❌", label, body), data, threadId, type, color="r", title="", userId=userId)
        return
    apps.remove(target_uid)
    if accept:
        max_members = _bang_max_members(bang)
        if len(bang.get("members", {})) >= max_members:
            _save_bang(bang_name, bang)
            body = f"  Tông Môn đã đầy ({max_members} người), không thể duyệt thêm!"
            self.replyMessageStyle(_msg_box("❌", label, body), data, threadId, type, color="r", title="", userId=userId)
            return
        target_p = _load_player(target_uid)
        if target_p and not target_p.get("bang"):
            bang["members"][target_uid] = {"name": target_p["name"], "rank": "Thành Viên"}
            target_p["bang"] = bang_name
            target_p["atk"] = target_p.get("atk", 10) + 100
            target_p["def"] = target_p.get("def", 10) + 100
            target_p["bang_qi_bonus"] = 0.10
            _save_player(target_uid, target_p)
            _bang_recalc_power(bang)
    _save_bang(bang_name, bang)
    color_tag = COLOR_GREEN if accept else COLOR_YELLOW
    parts = [(("✅ " if accept else "🚫 ") + ("Đã duyệt đơn gia nhập!" if accept else "Đã từ chối đơn gia nhập!"), f"{color_tag}+b")]
    _reply_rich(self, data, userId, threadId, type, parts)
def _bang_shop(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    bang_name = p.get("bang")
    if not bang_name:
        body = "  Bạn chưa gia nhập Tông Môn nào!"
        self.replyMessageStyle(_msg_box("❌", "BẢO KHỐ TÔNG MÔN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    bang = _load_bang(bang_name)
    tier = _bang_building_level(bang, "shop")
    contrib = bang.get("contribution", {}).get(uid, 0)
    SECT_SHOP_ITEMS = [
        {"id": "cp1", "name": "Túi Trung Phẩm Linh Thạch", "cost": 500,    "reward": ("stones_mid", 200)},
        {"id": "cp2", "name": "Túi Cực Phẩm Linh Thạch",   "cost": 5000,   "reward": ("stones_high", 50)},
        {"id": "cp3", "name": "Đại Túi Cực Phẩm Linh Thạch","cost": 50000, "reward": ("stones_high", 800)},
    ]
    if not args:
        parts = [("🏪 BẢO KHỐ TÔNG MÔN 🏪\n", f"{COLOR_ORANGE}+b"),
                  (f"Shop Tier: {tier} · Điểm cống hiến của bạn: ", None), (f"{_format_num(contrib)}\n\n", COLOR_YELLOW)]
        for it in SECT_SHOP_ITEMS:
            parts.append((f"◈ [{it['id']}] {it['name']}\n", "b"))
            parts.append((f"  Giá: {_format_num(it['cost'])} điểm cống hiến\n\n", COLOR_ORANGE))
        parts.append((f"👉 {_cc(self)} sect shop [ID] để đổi thưởng.", None))
        _reply_rich(self, data, userId, threadId, type, parts)
        return
    item_id = args[0].lower()
    item = next((x for x in SECT_SHOP_ITEMS if x["id"] == item_id), None)
    if not item:
        body = "  Không tìm thấy vật phẩm này trong Bảo Khố!"
        self.replyMessageStyle(_msg_box("❌", "BẢO KHỐ TÔNG MÔN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if contrib < item["cost"]:
        body = f"  Điểm cống hiến không đủ! Cần {_format_num(item['cost'])}, bạn có {_format_num(contrib)}."
        self.replyMessageStyle(_msg_box("❌", "BẢO KHỐ TÔNG MÔN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    bang["contribution"][uid] = contrib - item["cost"]
    _save_bang(bang_name, bang)
    field, qty = item["reward"]
    p[field] = p.get(field, 0) + qty
    _save_player(uid, p)
    parts = [
        ("🎁 ĐỔI THƯỞNG THÀNH CÔNG\n\n", f"{COLOR_GREEN}+b"),
        (f"{item['name']}", f"{COLOR_GREEN}+b"), ("\n", None),
        ("Nhận: ", None), (f"+{_format_num(qty)} {field}\n", f"{COLOR_ORANGE}+b"),
        ("Cống hiến còn: ", None), (f"{_format_num(bang['contribution'][uid])}", f"{COLOR_YELLOW}+b"),
    ]
    _reply_rich(self, data, userId, threadId, type, parts)
def _bang_tuyenchien(self, data, userId, threadId, type, p, vung_id):
    uid = str(userId)
    bang_name = p.get("bang")
    if not bang_name:
        body = "  Bạn chưa gia nhập Tông Môn nào!"
        self.replyMessageStyle(_msg_box("❌", "TUYÊN CHIẾN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    bang = _load_bang(bang_name)
    rank = bang.get("members", {}).get(uid, {}).get("rank")
    if rank not in ("Tông Chủ", "Phó Tông Chủ"):
        body = "  Chỉ Tông Chủ/Phó Tông Chủ mới có quyền tuyên chiến!"
        self.replyMessageStyle(_msg_box("❌", "TUYÊN CHIẾN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    _, region = _vung_lookup(vung_id)
    if not region:
        body = "  Không tìm thấy vùng đất này! Xem ID vùng qua lệnh bando."
        self.replyMessageStyle(_msg_box("❌", "TUYÊN CHIẾN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    with _WAR_LOCK:
        territory = _load_territory()
        rec = territory.get(vung_id.lower())
        if not rec or not rec.get("owner"):
            body = f"  {region['name']} chưa có Tông Môn nào chiếm giữ, không cần tuyên chiến — dùng {_cc(self)} sect congkich {vung_id} để chiếm luôn!"
            self.replyMessageStyle(_msg_box("❌", "TUYÊN CHIẾN", body), data, threadId, type, color="r", title="", userId=userId)
            return
        if rec["owner"] == bang.get("id"):
            body = "  Đây đã là lãnh địa của chính Tông Môn bạn rồi!"
            self.replyMessageStyle(_msg_box("❌", "TUYÊN CHIẾN", body), data, threadId, type, color="r", title="", userId=userId)
            return
        at_war = bang.setdefault("at_war", [])
        if rec["owner"] not in at_war:
            at_war.append(rec["owner"])
            _save_bang(bang_name, bang)
        enemy = _find_bang_by_id_or_name(rec["owner"])
        enemy_name = enemy["name"] if enemy else rec["owner"]
    parts = [
        ("⚔️ TUYÊN CHIẾN ⚔️\n", f"{COLOR_RED}+b"), (f"{DIV}\n\n", None),
        (f"{bang_name}", f"{COLOR_RED}+b"), (" chính thức TUYÊN CHIẾN với ", None),
        (f"{enemy_name}", f"{COLOR_RED}+b"), ("!\n\n", None),
        ("🎯 Mục tiêu: ", None), (f"{region['name']} ({vung_id.upper()})", "b"), ("\n", None),
        (f"👉 {_cc(self)} sect congkich {vung_id}", f"{COLOR_YELLOW}+b"), (" để phát động Công Thành Chiến.\n", None),
        (f"{DIV}", None),
    ]
    _reply_rich(self, data, userId, threadId, type, parts)
def _congkich_hiep_parts(attacker_bang_name, defender_bang_name, attacker_label, defender_label,
                          atk_power, def_power, attacker_p, defender_p):
    parts = [("📜 DIỄN BIẾN ĐẠI CHIẾN 📜\n\n", f"{COLOR_ORANGE}+b")]
    n_rounds = random.randint(3, 4)
    for i in range(1, n_rounds + 1):
        a_crit = random.random() < 0.22
        d_crit = random.random() < 0.22
        a_pct = random.uniform(9, 20) * (1.8 if a_crit else 1.0)
        d_pct = random.uniform(9, 20) * (1.8 if d_crit else 1.0)
        a_dmg = max(1, int(atk_power * a_pct / 100))
        d_dmg = max(1, int(def_power * d_pct / 100))
        parts.append((f"— Hiệp {i} —\n", "b"))
        parts.append(("⚔️ Đại quân ", None))
        parts.append((f"{attacker_bang_name}", f"{COLOR_RED}+b" if a_crit else "b"))
        parts.append((" [CHÍ MẠNG] " if a_crit else " ", f"{COLOR_RED}+b" if a_crit else None))
        parts.append(("công phá trận doanh ", None))
        parts.append((f"{defender_bang_name}", "b"))
        parts.append((": ", None))
        parts.append((f"-{_format_num(a_dmg)}\n", COLOR_ORANGE))
        parts.append(("🛡️ Đại quân ", None))
        parts.append((f"{defender_bang_name}", f"{COLOR_RED}+b" if d_crit else "b"))
        parts.append((" [CHÍ MẠNG] " if d_crit else " ", f"{COLOR_RED}+b" if d_crit else None))
        parts.append(("phản kích ", None))
        parts.append((f"{attacker_bang_name}", "b"))
        parts.append((": ", None))
        parts.append((f"-{_format_num(d_dmg)}\n\n", COLOR_ORANGE))
    a_hp, a_atk, a_def = _derive_stats(attacker_p)[0:3]
    if defender_p:
        d_hp, d_atk, d_def = _derive_stats(defender_p)[0:3]
    else:
        d_hp, d_atk, d_def = int(def_power * 0.6), max(1, int(def_power * 0.08)), max(1, int(def_power * 0.08))
    duel_crit = random.random() < 0.25
    duel_mult = random.uniform(1.6, 2.1) if duel_crit else random.uniform(0.85, 1.25)
    a_deal = max(1, int(a_atk * random.uniform(1.2, 2.0)) - int(d_def * 0.3))
    d_deal = max(1, int(d_atk * duel_mult) - int(a_def * 0.3))
    parts.append(("⚔️ ĐƠN ĐẤU CHỦ TƯỚNG ⚔️\n", f"{COLOR_ORANGE}+b"))
    parts.append((f"{attacker_label}", "b")); parts.append((" (", None))
    parts.append((f"{attacker_bang_name}", "b")); parts.append((")", None))
    parts.append((" ĐẠI CHIẾN ", None))
    parts.append((f"{defender_label}", "b")); parts.append((" (", None))
    parts.append((f"{defender_bang_name}", "b")); parts.append((")", None))
    parts.append(("!\n", None))
    parts.append((f"⚔️ {attacker_label} tung đòn: ", None))
    parts.append((f"-{_format_num(a_deal)}\n", COLOR_ORANGE))
    parts.append(("⚡ [CHÍ MẠNG] " if duel_crit else "🔸 ", f"{COLOR_RED}+b" if duel_crit else None))
    parts.append((f"{defender_label} phản đòn: ", f"{COLOR_RED}+b" if duel_crit else None))
    parts.append((f"-{_format_num(d_deal)}\n\n", COLOR_ORANGE))
    return parts
def _bang_congkich(self, data, userId, threadId, type, p, vung_id):
    uid = str(userId)
    bang_name = p.get("bang")
    if not bang_name:
        body = "  Bạn chưa gia nhập Tông Môn, không thể phát động Công Thành Chiến!"
        self.replyMessageStyle(_msg_box("🚫", "CÔNG THÀNH CHIẾN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if not vung_id:
        body = f"  Chỉ định vùng cần tấn công!\n  👉 {_cc(self)} sect congkich [ID_vùng]"
        self.replyMessageStyle(_msg_box("❌", "CÔNG THÀNH CHIẾN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    vung_id = vung_id.lower()
    _, region = _vung_lookup(vung_id)
    if not region:
        body = "  Không tìm thấy vùng đất này! Xem ID vùng qua lệnh bando."
        self.replyMessageStyle(_msg_box("❌", "CÔNG THÀNH CHIẾN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if region.get("an_toan"):
        body = "  Không thể chiếm đóng khu vực AN TOÀN — chỉ có thể chiếm Khu Vực Dã Ngoại!"
        self.replyMessageStyle(_msg_box("❌", "CÔNG THÀNH CHIẾN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    try:
        with _WAR_LOCK:
            bang = _load_bang(bang_name)
            _bang_recalc_power(bang)
            _save_bang(bang_name, bang)
            territory = _load_territory()
            rec = territory.get(vung_id)
            atk_power = int(bang.get("total_power", 0) * random.uniform(0.85, 1.15))
            rank = bang.get("members", {}).get(uid, {}).get("rank", "Đệ Tử")
            uname = bang.get("members", {}).get(uid, {}).get("name") or p.get("name", "Đạo hữu")
            if not rec or not rec.get("owner"):
                max_hp = _territory_max_hp_for(bang, vung_id)
                territory[vung_id] = {"owner": bang.get("id"), "hp": max_hp, "max_hp": max_hp}
                _save_territory(territory)
                _bang_sync_territory_cache(bang)
                _bang_add_contribution(bang, uid, 500)
                _save_bang(bang_name, bang)
                parts = [
                    ("⚔️ CÔNG THÀNH CHIẾN ⚔️\n", f"{COLOR_RED}+b"), (f"{DIV}\n\n", None),
                    ("🚩 ", None), (f"{rank} {uname}", "b"), (" thân chinh dẫn ", None),
                    (f"Đạo Binh {bang_name}", "b"), (" tiến vào ", None), (f"{region['name']}", "b"),
                    (", không gặp Tông Môn nào trấn giữ!\n\n", None),
                    (f"{bang_name}", f"{COLOR_GREEN}+b"), (" đã CHIẾM ĐÓNG THÀNH CÔNG khu vực ", COLOR_GREEN),
                    (f"{region['name']} ({vung_id.upper()})", f"{COLOR_GREEN}+b"), ("!\n", COLOR_GREEN),
                    ("📈 Cống hiến cá nhân: ", None), ("+500\n", f"{COLOR_YELLOW}+b"),
                    (f"{DIV}", None),
                ]
                _reply_rich(self, data, userId, threadId, type, parts)
                return
            if rec["owner"] == bang.get("id"):
                body = f"  {region['name']} đã là lãnh địa của chính Tông Môn bạn!\n  👉 Dùng {_cc(self)} sect tubo {vung_id} [LT] để gia cố phòng thủ."
                self.replyMessageStyle(_msg_box("🏳️", "CÔNG THÀNH CHIẾN", body), data, threadId, type, color="yl", title="", userId=userId)
                return
            if rec["owner"] not in bang.get("at_war", []):
                enemy = _find_bang_by_id_or_name(rec["owner"])
                enemy_name = enemy["name"] if enemy else rec["owner"]
                body = f"  {region['name']} đã có Tông Môn '{enemy_name}' trấn giữ!\n  👉 Phải {_cc(self)} sect tuyenchien {vung_id} trước khi công thành."
                self.replyMessageStyle(_msg_box("❌", "CÔNG THÀNH CHIẾN", body), data, threadId, type, color="r", title="", userId=userId)
                return
            enemy = _find_bang_by_id_or_name(rec["owner"])
            enemy_name = enemy["name"] if enemy else rec["owner"]
            def_power = rec.get("hp", 1000) + (_bang_defense_mult(enemy) * 1500 if enemy else 0)
            win_chance = max(0.1, min(0.9, atk_power / max(1, atk_power + def_power)))
            win = random.random() < win_chance
            dmg = int(atk_power * random.uniform(0.3, 0.6))
            attacker_label = f"{rank} {uname}"
            enemy_leader_uid = enemy.get("leader") if enemy else None
            enemy_leader_name = (enemy.get("members", {}).get(enemy_leader_uid, {}).get("name") if enemy else None) or enemy_name
            defender_label = f"Tông Chủ {enemy_leader_name}"
            defender_p = _load_player(enemy_leader_uid) if enemy_leader_uid else None
            parts = [
                ("⚔️ CÔNG THÀNH CHIẾN ⚔️\n", f"{COLOR_RED}+b"), (f"{DIV}\n\n", None),
                (f"{attacker_label}", "b"), (" thống lĩnh ", None), (f"Đạo Binh {bang_name}", "b"),
                (" đánh vào lãnh địa ", None), (f"{region['name']}", "b"), (" của ", None),
                (f"{enemy_name}", "b"), (", hai bên giao chiến kịch liệt!\n\n", None),
                ("⚡ Chiến lực công thành: ", None), (f"{_format_num(atk_power)}\n", f"{COLOR_ORANGE}+b"),
                ("🛡️ Chiến lực phòng thủ: ", None), (f"{_format_num(def_power)}\n\n", f"{COLOR_GREEN}+b"),
            ]
            parts += _congkich_hiep_parts(bang_name, enemy_name, attacker_label, defender_label,
                                           atk_power, def_power, p, defender_p)
            if win:
                rec["owner"] = bang.get("id")
                rec["hp"] = _territory_max_hp_for(bang, vung_id)
                rec["max_hp"] = rec["hp"]
                _save_territory(territory)
                _bang_sync_territory_cache(bang)
                if enemy:
                    _bang_sync_territory_cache(enemy)
                    _save_bang(enemy["name"], enemy)
                _bang_add_contribution(bang, uid, 2000)
                loot = int(def_power * random.uniform(0.15, 0.3))
                p["stones"] = p.get("stones", 0) + loot
                _save_player(uid, p)
                _save_bang(bang_name, bang)
                parts += [
                    ("🏆 CHIẾN THẮNG! ", f"{COLOR_GREEN}+b"), (f"{bang_name}", f"{COLOR_GREEN}+b"),
                    (" đã CHIẾM ĐƯỢC ", COLOR_GREEN), (f"{region['name']}", f"{COLOR_GREEN}+b"), ("!\n", COLOR_GREEN),
                    ("💰 Cướp được ", None), (f"{_format_num(loot)} Linh Thạch", f"{COLOR_ORANGE}+b"), (" từ kho ", None),
                    (f"{enemy_name}", "b"), (".\n", None),
                    ("📈 Cống hiến cá nhân: ", None), ("+2000\n", f"{COLOR_YELLOW}+b"),
                    (f"{DIV}", None),
                ]
                color = "gr"
            else:
                rec["hp"] = max(0, rec.get("hp", 1000) - dmg)
                _save_territory(territory)
                parts += [
                    ("💀 THẤT BẠI! ", f"{COLOR_RED}+b"), (f"Đạo Binh {bang_name}", "b"),
                    (" tổn thất nặng nề, Trận Pháp của ", f"{COLOR_RED}+b"), (f"{enemy_name}", "b"),
                    (" vẫn đứng vững! Tông Môn thiệt hại ", f"{COLOR_RED}+b"),
                    (f"{_format_num(dmg)} Độ Bền", f"{COLOR_ORANGE}+b"), (".\n", f"{COLOR_RED}+b"),
                    (f"{DIV}", None),
                ]
                color = "r"
        _reply_rich(self, data, userId, threadId, type, parts)
    except Exception as e:
        print(f"[TuTien] _bang_congkich lỗi: {e}")
        body = (
            "  Có lỗi phát sinh khi xử lý Công Thành Chiến!\n"
            f"  👉 Dùng {_cc(self)} bando hoặc {_cc(self)} sect info {vung_id} để kiểm tra lại kết quả thực tế "
            "(lệnh có thể đã được xử lý dù không hiện được tường thuật đầy đủ)."
        )
        self.replyMessageStyle(_msg_box("⚠️", "CÔNG THÀNH CHIẾN", body), data, threadId, type, color="yl", title="", userId=userId)
def _bang_beast(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    bang_name = p.get("bang")
    if not bang_name:
        body = "  Bạn chưa gia nhập Tông Môn nào!"
        self.replyMessageStyle(_msg_box("❌", "THẦN THÚ TRẤN ẢI", body), data, threadId, type, color="r", title="", userId=userId)
        return
    bang = _load_bang(bang_name)
    rank = bang.get("members", {}).get(uid, {}).get("rank")
    if rank not in ("Tông Chủ", "Phó Tông Chủ"):
        body = "  Chỉ Tông Chủ/Phó Tông Chủ mới có quyền triệu hồi Thần Thú!"
        self.replyMessageStyle(_msg_box("❌", "THẦN THÚ TRẤN ẢI", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if not args:
        body = f"  👉 {_cc(self)} sect beast [ID_vùng] [loại]\n  VD: {_cc(self)} sect beast e1 hoa"
        self.replyMessageStyle(_msg_box("❌", "THẦN THÚ TRẤN ẢI", body), data, threadId, type, color="r", title="", userId=userId)
        return
    vung_id = args[0].lower()
    loai = args[1].lower() if len(args) > 1 else "hoa"
    with _WAR_LOCK:
        if vung_id not in _bang_owned_vungs(bang.get("id")):
            body = "  Vùng này không phải lãnh địa của Tông Môn bạn!"
            self.replyMessageStyle(_msg_box("❌", "THẦN THÚ TRẤN ẢI", body), data, threadId, type, color="r", title="", userId=userId)
            return
        beasts = bang.setdefault("beasts", {})
        cur_lvl = beasts.get(vung_id, 0)
        cost = int(50_000_000 * (1.5 ** cur_lvl))
        if bang.get("quy", 0) < cost:
            body = f"  ⚠️ Ngân Quỹ Tông Môn không đủ!\n  Cần: {_format_num(cost)} LT.\n  Hiện có: {_format_num(bang.get('quy',0))} LT."
            self.replyMessageStyle(_msg_box("⚠️", "THẦN THÚ TRẤN ẢI", body), data, threadId, type, color="r", title="", userId=userId)
            return
        bang["quy"] -= cost
        beasts[vung_id] = cur_lvl + 1
        territory = _load_territory()
        rec = territory.get(vung_id)
        if rec and rec.get("owner") == bang.get("id"):
            rec["max_hp"] = _territory_max_hp_for(bang, vung_id)
            rec["hp"] = rec["max_hp"]
            _save_territory(territory)
        _save_bang(bang_name, bang)
    parts = [
        ("🐲 THẦN THÚ TRẤN ẢI THĂNG CẤP\n\n", f"{COLOR_GREEN}+b"),
        (f"[{loai.upper()}]", "b"), (f" lên Cấp {cur_lvl+1}!\n", None),
        ("💸 Tiêu hao: ", None), (f"-{_format_num(cost)} LT (Ngân Quỹ)\n", f"{COLOR_ORANGE}+b"),
        ("🛡️ Độ Bền phòng thủ đã hồi đầy & tăng mạnh!", f"{COLOR_GREEN}+b"),
    ]
    _reply_rich(self, data, userId, threadId, type, parts)
def _bang_tubo(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    bang_name = p.get("bang")
    if not bang_name:
        body = "  Bạn chưa gia nhập Tông Môn nào!"
        self.replyMessageStyle(_msg_box("❌", "GIA CỐ TRẬN PHÁP", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if len(args) < 2:
        body = f"  👉 {_cc(self)} sect tubo [ID_vùng] [LT]\n  VD: {_cc(self)} sect tubo e1 1000000"
        self.replyMessageStyle(_msg_box("❌", "GIA CỐ TRẬN PHÁP", body), data, threadId, type, color="r", title="", userId=userId)
        return
    vung_id = args[0].lower()
    amount = _parse_amount_lt(args[1])
    bang = _load_bang(bang_name)
    with _WAR_LOCK:
        if vung_id not in _bang_owned_vungs(bang.get("id")):
            body = "  Vùng này không phải lãnh địa của Tông Môn bạn!"
            self.replyMessageStyle(_msg_box("❌", "GIA CỐ TRẬN PHÁP", body), data, threadId, type, color="r", title="", userId=userId)
            return
        if not amount or amount <= 0:
            body = "  Số Linh Thạch không hợp lệ!"
            self.replyMessageStyle(_msg_box("❌", "GIA CỐ TRẬN PHÁP", body), data, threadId, type, color="r", title="", userId=userId)
            return
        if p.get("stones", 0) < amount:
            body = f"  Không đủ Linh Thạch! Bạn có {_format_num(p.get('stones',0))} LT."
            self.replyMessageStyle(_msg_box("❌", "GIA CỐ TRẬN PHÁP", body), data, threadId, type, color="r", title="", userId=userId)
            return
        territory = _load_territory()
        rec = territory.setdefault(vung_id, {"owner": bang.get("id"), "hp": 0, "max_hp": _territory_max_hp_for(bang, vung_id)})
        p["stones"] -= amount
        heal = amount // 10
        rec["hp"] = min(rec.get("max_hp", 1000), rec.get("hp", 0) + heal)
        _save_territory(territory)
        _bang_add_contribution(bang, uid, amount // 100)
        _save_bang(bang_name, bang)
        _save_player(uid, p)
    parts = [
        ("🛡️ GIA CỐ TRẬN PHÁP THÀNH CÔNG\n\n", f"{COLOR_GREEN}+b"),
        ("Đã bơm: ", None), (f"{_format_num(amount)} LT\n", f"{COLOR_ORANGE}+b"),
        ("❤️ Độ Bền: ", None), (f"{_format_num(rec['hp'])}/{_format_num(rec.get('max_hp', rec['hp']))}\n", f"{COLOR_GREEN}+b"),
        ("📈 Cống hiến cá nhân: ", None), (f"+{_format_num(amount // 100)}", f"{COLOR_YELLOW}+b"),
    ]
    _reply_rich(self, data, userId, threadId, type, parts)
def _bang_map_markers(chau_key):
    territory = _load_territory()
    coords_map = _map_coords_for(chau_key)
    markers = []
    for vid, rec in territory.items():
        if not rec.get("owner"):
            continue
        chau, region = _vung_lookup(vid)
        if chau != chau_key or vid not in coords_map:
            continue
        bang = _find_bang_by_id_or_name(rec["owner"])
        if not bang:
            continue
        color = tuple(bang.get("color") or SECT_COLOR_PALETTE[0])
        x, y = coords_map[vid]
        markers.append({"x": x, "y": y, "label": f"{vid.upper()} {bang['name']}", "color": color})
    return markers
PAY_MIN_AMOUNT  = 1000
PAY_COOLDOWN_SEC = 3
_PAY_LAST_TS = {}
def _parse_amount_lt(s):
    if not s:
        return None
    raw = s.strip().lower().replace(",", "")
    suffixes = [("tỷ", 1_000_000_000), ("ty", 1_000_000_000), ("b", 1_000_000_000),
                ("triệu", 1_000_000), ("tr", 1_000_000), ("m", 1_000_000),
                ("nghìn", 1_000), ("nghin", 1_000), ("k", 1_000)]
    for suf, mult in suffixes:
        if raw.endswith(suf):
            num_part = raw[:-len(suf)].strip()
            if not num_part:
                return None
            try:
                return int(round(float(num_part) * mult))
            except ValueError:
                return None
    raw_nodot = raw.replace(".", "")
    if raw_nodot.isdigit():
        return int(raw_nodot)
    try:
        return int(float(raw))
    except ValueError:
        return None
def _cmd_pay(self, data, userId, threadId, type, p, args, mentions):
    uid = str(userId)
    mentions = mentions or []
    usage = f"  VD: {_cc(self)} pay @Tên 100000  (hoặc 100k / 1.5m / 1tỷ)"
    if not mentions:
        body = f"  Tag người nhận + số lượng Hạ Phẩm LT muốn chuyển!\n{usage}"
        self.replyMessageStyle(_msg_box("❌", "CHUYỂN LT", body), data, threadId, type, color="r", title="", userId=userId)
        return
    target_uid = str(mentions[0])
    if target_uid == uid:
        body = "  Không thể tự chuyển Linh Thạch cho chính mình!"
        self.replyMessageStyle(_msg_box("❌", "CHUYỂN LT", body), data, threadId, type, color="r", title="", userId=userId)
        return
    amount = None
    for tok in reversed(args):
        amount = _parse_amount_lt(tok)
        if amount is not None:
            break
    if not amount or amount < PAY_MIN_AMOUNT:
        body = f"  Số lượng không hợp lệ! Tối thiểu {_format_num(PAY_MIN_AMOUNT)} LT.\n{usage}"
        self.replyMessageStyle(_msg_box("❌", "CHUYỂN LT", body), data, threadId, type, color="r", title="", userId=userId)
        return
    now = time.time()
    if now - _PAY_LAST_TS.get(uid, 0) < PAY_COOLDOWN_SEC:
        body = "  Thao tác quá nhanh, thử lại sau vài giây!"
        self.replyMessageStyle(_msg_box("⏳", "CHUYỂN LT", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    target_p = _load_player(target_uid)
    if not target_p:
        body = "  Người này chưa bắt đầu hành trình tu tiên!"
        self.replyMessageStyle(_msg_box("❌", "CHUYỂN LT", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if p.get("stones", 0) < amount:
        body = f"  Không đủ Hạ Phẩm LT! Cần {_format_num(amount)}, ngươi có {_format_num(p.get('stones', 0))}."
        self.replyMessageStyle(_msg_box("❌", "CHUYỂN LT", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p["stones"] -= amount
    target_p["stones"] = target_p.get("stones", 0) + amount
    _save_player(uid, p)
    _save_player(target_uid, target_p)
    _PAY_LAST_TS[uid] = now
    body = (
        f"  👤 Người gửi: {p.get('name', '?')}\n"
        f"  👤 Người nhận: {target_p.get('name', '?')}\n"
        f"  💠 Số lượng: {_format_num(amount)} LT\n\n"
        f"  💰 LT còn lại của ngươi: {_format_num(p['stones'])}"
    )
    self.replyMessageStyle(_msg_box("💸", "CHUYỂN LT THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
BXH_RANK_BADGE = {
    1: {"bg": (255, 205, 70),  "fg": (40, 28, 10),  "glow": (255, 210, 80), "name_color": (255, 214, 96)},
    2: {"bg": (150, 160, 185), "fg": (30, 32, 42),  "glow": None,            "name_color": (255, 255, 255)},
    3: {"bg": (235, 140, 60),  "fg": (40, 20, 5),   "glow": (255, 150, 60), "name_color": (255, 255, 255)},
}
BXH_ROWS_PER_COL = 10
def _bxh_fetch_avatars_parallel(self, uids, max_workers=6, timeout=10.0):
    results = {}
    lock = threading.Lock()
    queue = list(dict.fromkeys(uids))
    def worker():
        while True:
            with lock:
                if not queue:
                    return
                uid = queue.pop(0)
            path = _fetch_avatar_local(self, uid)
            with lock:
                results[uid] = path
    threads = [threading.Thread(target=worker, daemon=True) for _ in range(max(1, min(max_workers, len(uids))))]
    for t in threads:
        t.start()
    deadline = time.time() + timeout
    for t in threads:
        t.join(max(0.0, deadline - time.time()))
    return results
def _bxh_avatar_circle(size, avatar_path=None, placeholder_letter="?", ring_color=None, ring_w=4):
    from PIL import Image as _Img, ImageDraw as _ImgDraw, ImageOps as _ImgOps
    im = _Img.new("RGBA", (size, size), (0, 0, 0, 0))
    av = None
    if avatar_path and os.path.exists(avatar_path):
        try:
            av = _Img.open(avatar_path).convert("RGB")
            av = _ImgOps.fit(av, (size, size), _Img.LANCZOS).convert("RGBA")
        except Exception:
            av = None
    if av is None:
        av = _Img.new("RGBA", (size, size), (52, 58, 82, 255))
        d = _ImgDraw.Draw(av)
        f = _hoso_font("Outfit-Bold.ttf", int(size * 0.42))
        tw, th = _hoso_text_wh(d, placeholder_letter, f)
        d.text((size / 2 - tw / 2, size / 2 - th / 2), placeholder_letter, font=f, fill=(220, 225, 235, 255))
    mask = _Img.new("L", (size, size), 0)
    _ImgDraw.Draw(mask).ellipse([0, 0, size, size], fill=255)
    im.paste(av, (0, 0), mask)
    if ring_color:
        _ImgDraw.Draw(im).ellipse([ring_w / 2, ring_w / 2, size - ring_w / 2, size - ring_w / 2],
                                   outline=ring_color, width=ring_w)
    return im
def _bxh_bg_gradient(w, h):
    from PIL import Image as _Img, ImageDraw as _ImgDraw, ImageFilter as _ImgFilter
    top, bot = (24, 16, 42), (10, 8, 20)
    img = _Img.new("RGB", (w, h))
    d = _ImgDraw.Draw(img)
    for y in range(h):
        t = y / max(1, h)
        d.line([(0, y), (w, y)], fill=tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)))
    vin = _Img.new("L", (w, h), 0)
    _ImgDraw.Draw(vin).ellipse([-w * 0.25, -h * 0.35, w * 1.25, h * 1.15], fill=95)
    vin = vin.filter(_ImgFilter.GaussianBlur(220))
    img = _Img.composite(img, _Img.new("RGB", (w, h), (0, 0, 0)), vin)
    return img.convert("RGBA")
def _draw_bxh_card(entries, out_path):
    from PIL import Image as _Img, ImageDraw as _ImgDraw, ImageFilter as _ImgFilter
    n = len(entries)
    two_col = n > BXH_ROWS_PER_COL
    rows_in_col = min(n, BXH_ROWS_PER_COL) if not two_col else BXH_ROWS_PER_COL
    row_h, row_gap = 84, 10
    pad, col_gap = 46, 34
    title_h = 168
    footer_h = 50
    content_h = rows_in_col * row_h + max(0, rows_in_col - 1) * row_gap
    w = 1800 if two_col else 1000
    h = title_h + content_h + footer_h
    img = _bxh_bg_gradient(w, h)
    draw = _ImgDraw.Draw(img)
    f_title = _hoso_font("BricolageGrotesque-Bold.ttf", 62)
    f_sub   = _hoso_font("Outfit-Regular.ttf", 28, fallback_bold=False)
    f_rank  = _hoso_font("Outfit-Bold.ttf", 25)
    f_name  = _hoso_font("Outfit-Bold.ttf", 26)
    f_realm = _hoso_font("Outfit-Regular.ttf", 19, fallback_bold=False)
    f_val   = _hoso_font("Outfit-Bold.ttf", 29)
    f_unit  = _hoso_font("Outfit-Regular.ttf", 16, fallback_bold=False)
    f_foot  = _hoso_font("Outfit-Regular.ttf", 18, fallback_bold=False)
    _hoso_glow_text(img, (w / 2, 30), "Top Tu Tiên", f_title, (255, 255, 255, 255), (190, 110, 255),
                     blur=10, glow_alpha=210, center=True)
    sw, _sh = _hoso_text_wh(draw, "Toàn Server", f_sub)
    draw.text((w / 2 - sw / 2, 112), "Toàn Server", font=f_sub, fill=(150, 150, 168, 255))
    col_w = w - pad * 2 if not two_col else (w - pad * 2 - col_gap) / 2
    col_x = [pad] if not two_col else [pad, pad + col_w + col_gap]
    for i, e in enumerate(entries):
        rank = e["rank"]
        col = 0 if i < BXH_ROWS_PER_COL else 1
        row = i if i < BXH_ROWS_PER_COL else i - BXH_ROWS_PER_COL
        x0 = col_x[col]
        y0 = title_h + row * (row_h + row_gap)
        x1, y1 = x0 + col_w, y0 + row_h
        badge = BXH_RANK_BADGE.get(rank)
        border_col = badge["glow"] if badge else None
        if border_col:
            glow_layer = _Img.new("RGBA", (w, h), (0, 0, 0, 0))
            _ImgDraw.Draw(glow_layer).rounded_rectangle([x0, y0, x1, y1], radius=16, outline=border_col, width=6)
            img.alpha_composite(glow_layer.filter(_ImgFilter.GaussianBlur(8)))
        card_fill = (46, 36, 20, 235) if rank == 1 else (34, 30, 52, 225)
        draw.rounded_rectangle([x0, y0, x1, y1], radius=16, fill=card_fill,
                                outline=border_col or (55, 50, 76, 255), width=3 if border_col else 2)
        bsize = 46
        bx0, by0 = x0 + 18, y0 + row_h / 2 - bsize / 2
        badge_bg = badge["bg"] if badge else (46, 50, 72, 255)
        badge_fg = badge["fg"] if badge else (225, 228, 235, 255)
        _ImgDraw.Draw(img).ellipse([bx0, by0, bx0 + bsize, by0 + bsize], fill=badge_bg)
        rtxt = str(rank)
        tw, th = _hoso_text_wh(draw, rtxt, f_rank)
        draw.text((bx0 + bsize / 2 - tw / 2, by0 + bsize / 2 - th / 2), rtxt, font=f_rank, fill=badge_fg)
        asize = 58
        ax0, ay0 = bx0 + bsize + 14, y0 + row_h / 2 - asize / 2
        ring = (255, 205, 70) if rank == 1 else ((255, 150, 60) if rank == 3 else None)
        av_img = _bxh_avatar_circle(asize, e.get("avatar_path"), placeholder_letter=(e["name"][:1] or "?").upper(), ring_color=ring)
        img.alpha_composite(av_img, (int(ax0), int(ay0)))
        tx = ax0 + asize + 18
        name_color = badge["name_color"] if badge else (255, 255, 255)
        draw.text((tx, y0 + 13), e["name"], font=f_name, fill=(*name_color, 255))
        draw.text((tx, y0 + row_h - 36), e["realm_text"], font=f_realm, fill=(150, 150, 168, 255))
        val_txt = e["value_text"]
        vw, vh = _hoso_text_wh(draw, val_txt, f_val)
        vx, vy = x1 - 24 - vw, y0 + 13
        val_color = (255, 215, 90) if rank == 1 else (255, 255, 255)
        draw.text((vx, vy), val_txt, font=f_val, fill=(*val_color, 255))
        uw, uh = _hoso_text_wh(draw, "LK", f_unit)
        draw.text((x1 - 24 - uw, vy + vh + 2), "LK", font=f_unit, fill=(140, 140, 158, 255))
    foot = f"Cập nhật lúc: {time.strftime('%H:%M:%S %d/%m/%Y')}"
    fw, _fh = _hoso_text_wh(draw, foot, f_foot)
    draw.text((w / 2 - fw / 2, h - footer_h + 4), foot, font=f_foot, fill=(120, 120, 138, 255))
    img.convert("RGB").save(out_path, quality=95)
    return w, h
def _cmd_pk_top(self, data, userId, threadId, type, p, period="all"):
    is_daily = period == "daily"
    score_field = "pk_score_daily" if is_daily else "pk_score"
    today = _boss_today_str()
    players = []
    for fname in os.listdir(DATA_DIR):
        if fname.startswith("player_") and fname.endswith(".json"):
            uid = fname[7:-5]
            pp = _load_player(uid)
            if not pp:
                continue
            score = pp.get(score_field, 0) if (not is_daily or pp.get("pk_daily_date") == today) else 0
            if score > 0:
                players.append((uid, pp, score))
    players.sort(key=lambda x: x[2], reverse=True)
    players = players[:20]
    title = "🏆 BXH CHIẾN THẦN (NGÀY) 🏆" if is_daily else "🏆 BXH CAO THỦ VÕ LÂM (Toàn Cầu) 🏆"
    if not players:
        empty_note = "Chưa có ai ghi điểm PK hôm nay cả!" if is_daily else "Chưa có ai ghi điểm PK cả — thắng 1 trận PK để lên bảng!"
        _reply_rich(self, data, userId, threadId, type, [
            (f"{title}\n\n", f"{COLOR_YELLOW}+b"),
            (empty_note, None),
        ])
        return
    medals = ["🥇", "🥈", "🥉"]
    parts = [(f"{title}\n\n", f"{COLOR_YELLOW}+b")]
    for i, (uid, pp, score) in enumerate(players):
        rank = i + 1
        tag = medals[i] if i < 3 else f"{rank}."
        name = (pp.get("name") or "Đạo hữu")[:22]
        realm = _get_realm(pp["realm"], pp.get("dao"))
        realm_text = _realm_name_with_tang(realm, pp.get("tang", 1))
        parts.append((f"{tag} ", "b"))
        parts.append((f"{name}", "b"))
        parts.append((f" — {realm_text} · ", None))
        parts.append((f"{score} điểm\n", f"{COLOR_ORANGE}+b"))
    _reply_rich(self, data, userId, threadId, type, parts)
def _cmd_bxh(self, data, userId, threadId, type):
    players = _all_players_sorted()[:20]
    if not players:
        body = "  Chưa có ai tu tiên!"
        self.replyMessageStyle(
            _msg_box("🏆", "BẢNG XẾP HẠNG", body),
            data, threadId, type, color="yl", title="", userId=userId
        )
        return
    entries = []
    for i, (uid, p) in enumerate(players):
        realm = _get_realm(p["realm"], p.get("dao"))
        entries.append({
            "rank": i + 1,
            "uid": uid,
            "name": (p.get("name") or "Đạo hữu")[:22],
            "realm_text": _realm_name_with_tang(realm, p.get("tang", 1)),
            "value_text": _format_num(p.get("qi", 0)),
            "avatar_path": None,
        })
    avatar_paths = []
    try:
        avatar_map = _bxh_fetch_avatars_parallel(self, [e["uid"] for e in entries])
        for e in entries:
            path = avatar_map.get(e["uid"])
            if path:
                e["avatar_path"] = path
                avatar_paths.append(path)
    except Exception as ex:
        print(f"[TuTien] bxh avatar fetch error: {ex}")
    try:
        tmp_fd, tmp_path = tempfile.mkstemp(suffix=".jpg")
        os.close(tmp_fd)
        try:
            img_w, img_h = _draw_bxh_card(entries, tmp_path)
            try:
                self.sendLocalImage(tmp_path, threadId, type, width=img_w, height=img_h, message=Message(text=""))
            except TypeError:
                self.sendLocalImage(tmp_path, threadId, type)
            return
        finally:
            try:
                os.remove(tmp_path)
            except Exception:
                pass
    except Exception as e:
        print(f"[TuTien] bxh render error: {e}")
    finally:
        for ap in avatar_paths:
            try:
                os.remove(ap)
            except Exception:
                pass
    medals = ["🥇", "🥈", "🥉"]
    lines  = []
    for e in entries:
        medal = medals[e["rank"] - 1] if e["rank"] <= 3 else f"{e['rank']}."
        lines.append(f"  {medal} {e['name']}\n     {e['realm_text']} · 🔮{e['value_text']} LK")
    body = "\n\n".join(lines)
    self.replyMessageStyle(
        _msg_box("🏆", "BẢNG XẾP HẠNG", body),
        data, threadId, type, color="gr", title="", userId=userId
    )
LUANHOI_PCT_PER_LEVEL  = 1.0
LUANHOI_LUCK_PER_LEVEL = 2
LUANHOI_BASE_COST = 1_000_000
LUANHOI_GROWTH    = 1.20
LUANHOI_STATS = [
    {"id": "atk_p",  "emoji": "⚔️", "name": "Thần Lực Vô Song",   "unit": "%"},
    {"id": "def_p",  "emoji": "🛡️", "name": "Kim Cang Bất Hoại",  "unit": "%"},
    {"id": "hp_p",   "emoji": "❤️", "name": "Bất Tử Trường Sinh", "unit": "%"},
    {"id": "spd_p",  "emoji": "⚡", "name": "Thiên Hành Bộ",      "unit": "%"},
    {"id": "exp_p",  "emoji": "🔮", "name": "Tuệ Nhãn Như Minh",  "unit": "%"},
    {"id": "luck_p", "emoji": "🌟", "name": "Khí Vận Phụ Thể",    "unit": ""},
    {"id": "crit_p", "emoji": "💥", "name": "Diệt Thế Nhất Kích", "unit": "%"},
]
def _luanhoi_cost(level):
    return int(LUANHOI_BASE_COST * (LUANHOI_GROWTH ** (level - 1)))
def _luanhoi_stat_by_id(stat_id):
    for s in LUANHOI_STATS:
        if s["id"] == stat_id:
            return s
    return None
def _luanhoi_level(p, stat_id):
    return p.get("luanhoi", {}).get(stat_id, 0)
def _luanhoi_pct(p, stat_id):
    return _luanhoi_level(p, stat_id) * LUANHOI_PCT_PER_LEVEL
def _cmd_luanhoi(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    lh = p.setdefault("luanhoi", {})
    for s in LUANHOI_STATS:
        lh.setdefault(s["id"], 0)
    sub = args[0].lower() if args else "xem"
    if sub in ("upgrade", "nangcap", "nc"):
        if len(args) < 2:
            body = (
                f"  Cú pháp: {_cc(self)} luanhoi upgrade [id] [số lần]\n"
                f"  VD: {_cc(self)} luanhoi upgrade atk_p 5\n\n"
                f"  💡 Gõ {_cc(self)} luanhoi để xem danh sách Thiên Phú."
            )
            self.replyMessageStyle(_msg_box("❌", "LUÂN HỒI THIÊN PHÚ", body), data, threadId, type, color="r", title="", userId=userId)
            return
        stat_id = args[1].lower()
        stat = _luanhoi_stat_by_id(stat_id)
        if not stat:
            body = f"  Không tìm thấy Thiên Phú '{stat_id}'!\n  Dùng {_cc(self)} luanhoi để xem danh sách."
            self.replyMessageStyle(_msg_box("❌", "LUÂN HỒI THIÊN PHÚ", body), data, threadId, type, color="r", title="", userId=userId)
            return
        want = 1
        if len(args) > 2 and args[2].isdigit():
            want = max(1, int(args[2]))
        stones     = p.get("stones", 0)
        lvl        = lh.get(stat_id, 0)
        total_cost = 0
        bought     = 0
        while bought < want:
            cost = _luanhoi_cost(lvl + 1)
            if stones - total_cost < cost:
                break
            total_cost += cost
            lvl += 1
            bought += 1
        if bought == 0:
            need = _luanhoi_cost(lh.get(stat_id, 0) + 1)
            body = (
                f"  Không đủ Linh Thạch để nâng cấp [{stat['name']}]!\n"
                f"  Cần: {_format_num(need)} LT · Hiện có: {_format_num(stones)} LT"
            )
            self.replyMessageStyle(_msg_box("❌", "KHÔNG ĐỦ LINH THẠCH", body), data, threadId, type, color="r", title="", userId=userId)
            return
        p["stones"] = stones - total_cost
        lh[stat_id] = lvl
        _save_player(uid, p)
        body_parts = [
            ("\nĐạo hữu đã nâng cấp thành công [", None),
            (f"{stat['name']}", "b"),
            ("] lên Cấp ", None),
            (f"{lvl}", COLOR_ORANGE),
            ("!\n💰 Tiêu tốn: ", None),
            (f"{_format_num(total_cost)}", COLOR_ORANGE),
            ("  LT.", None),
        ]
        if bought < want:
            body_parts.append((f"\n(Đã nâng {bought}/{want} cấp yêu cầu — hết Linh Thạch)", None))
        _reply_success_gon(
            self, data, userId, threadId, type,
            header="✨ CHÚC MỪNG! ✨",
            body_parts=body_parts,
            color="gr",
            show_tutien_header=False,
        )
        return
    parts = [(f"🔴 [THIÊN PHÚ LUÂN HỒI - {p['name']}] 🔴\n\n", COLOR_RED)]
    for s in LUANHOI_STATS:
        level  = lh.get(s["id"], 0)
        cost   = _luanhoi_cost(level + 1)
        effect = level * (LUANHOI_LUCK_PER_LEVEL if s["id"] == "luck_p" else LUANHOI_PCT_PER_LEVEL)
        eff_txt = f"+{effect:g}%" if s["unit"] == "%" else f"+{effect:g}"
        parts.append((f"{s['emoji']} ", None))
        parts.append((f"[{s['id']}]", COLOR_ORANGE))
        parts.append((f": {s['name']} ", None))
        parts.append((f"(Cấp {level})\n", COLOR_GREEN))
        parts.append(("   └ Hiệu quả: ", None))
        parts.append((f"{eff_txt}\n", COLOR_GREEN))
        parts.append(("   └ Phí nâng cấp: ", None))
        parts.append((f"{_format_num(cost)} LT\n\n", COLOR_YELLOW))
    parts.append((f"💰 Linh thạch hiện có: {_format_num(p.get('stones',0))} LT\n", None))
    parts.append((f"👉 Gõ {_cc(self)} luanhoi upgrade [id] [số lần] để nâng cấp.", None))
    _reply_colored(self, data, userId, threadId, type, parts)
DICHUYEN_CUNG_CHAU_COST   = 15
DICHUYEN_VUOT_CHAU_COST   = 90
TRUYENTONG_CUNG_CHAU_COST = 50000
TRUYENTONG_VUOT_CHAU_COST = 500000000
DEFAULT_VUNG = "e1"
DICHUYEN_TONGMON_CHANCE   = 0.08
TONGMON_PATROL_WIN_CHANCE = 0.12
NPC_SECT_BY_CHAU = {
    "dong":  ["Huyền Thiên Tông", "Thanh Vân Kiếm Phái"],
    "tay":   ["Sa Mạc Ưng Tông"],
    "nam":   ["Huyết Vực Băng Cung"],
    "bac":   ["Thiên Ma Tông", "Ma Vực Tông"],
    "trung": ["Vạn Tượng Tông"],
}
KHATCAI_CHANCE  = 0.15
KHATCAI_AMOUNTS = {"5m": 5_000_000, "15m": 15_000_000}
DAI_LUC_MAP = {
    "dong": {
        "name": "Đông Thắng Thần Châu",
        "regions": {
            "e1":  {"name": "Phù Đảo Thiên Di",      "an_toan": False, "resource": "Linh Thạch"},
            "e2":  {"name": "Phù Đảo Sơn",            "an_toan": False, "resource": "Thảo Dược"},
            "e3":  {"name": "Quần Đảo Đảo Thần Tiên", "an_toan": False, "resource": "Linh Thạch"},
            "e4":  {"name": "Núi Trường Sinh",        "an_toan": False, "resource": "Thảo Dược"},
            "e5":  {"name": "Núi Bích Sơn",           "an_toan": False, "resource": "Khoáng Thạch"},
            "e6":  {"name": "Thành Bích Vân",         "an_toan": True},
            "e7":  {"name": "Thành Phố Thanh Long",   "an_toan": True},
            "e8":  {"name": "Hải Cảng Bạch Long",     "an_toan": True},
            "e9":  {"name": "Đông Hải",               "an_toan": False, "resource": "Khoáng Thạch"},
            "e10": {"name": "Đạo Quán Thiên Lâm",     "an_toan": True},
            "e11": {"name": "Đạo Quán Thiên Vũ",      "an_toan": True},
            "e12": {"name": "Đạo Quán Huyền Vũ",      "an_toan": True},
            "e13": {"name": "Thác Vân Hà",            "an_toan": False, "resource": "Thảo Dược"},
            "e14": {"name": "Sông Thanh Thủy",        "an_toan": False, "resource": "Linh Thạch"},
            "e15": {"name": "Đạo Quán Thái Bình",     "an_toan": True},
            "e16": {"name": "Thác Tiên Nữ",           "an_toan": False, "resource": "Thảo Dược"},
        },
    },
    "tay": {
        "name": "Tây Vực",
        "regions": {
            "t1":  {"name": "Cửu Thiên Thánh Cung", "an_toan": True},
            "t2":  {"name": "Thái Hư Thần Điện",    "an_toan": False, "resource": "Linh Thạch",   "chanh_khi_bonus": True},
            "t3":  {"name": "Vân Lai Tiên Cảnh",    "an_toan": False, "resource": "Thảo Dược"},
            "t4":  {"name": "Tây Hoàng Thiên Thành","an_toan": True},
            "t5":  {"name": "Bạch Hổ Sơn",          "an_toan": False, "resource": "Khoáng Thạch"},
            "t6":  {"name": "Kim Ô Điện",           "an_toan": False, "resource": "Linh Thạch",   "chanh_khi_bonus": True},
            "t7":  {"name": "Thanh Long Hà",        "an_toan": False, "resource": "Linh Thạch"},
            "t8":  {"name": "Tứ Tượng Sơn",         "an_toan": False, "resource": "Khoáng Thạch"},
            "t9":  {"name": "Thiên Kiếm Phong",     "an_toan": False, "resource": "Khoáng Thạch"},
            "t10": {"name": "Đào Nguyên Tiên Cốc",  "an_toan": False, "resource": "Thảo Dược"},
            "t11": {"name": "Đại La Thần Đàn",      "an_toan": True},
            "t12": {"name": "Lôi Âm Các",           "an_toan": False, "resource": "Linh Thạch",   "chanh_khi_bonus": True},
            "t13": {"name": "Phạn Âm Tự",           "an_toan": True},
            "t14": {"name": "Vạn Tiên Trấn",        "an_toan": True},
            "t15": {"name": "Hư Không Cổ Mộ",       "an_toan": False, "resource": "Thảo Dược"},
        },
    },
    "nam": {
        "name": "Nam Vực Băng Huyết",
        "regions": {
            "n1":  {"name": "Băng Phong Tế Đàn",     "an_toan": True},
            "n2":  {"name": "Phiên Miểu Huyết Vực",  "an_toan": True},
            "n3":  {"name": "Huyết Vực Thành",       "an_toan": True},
            "n4":  {"name": "Vực Sương Bạc",         "an_toan": False, "resource": "Linh Thạch"},
            "n5":  {"name": "Băng Hồn Đỉnh",         "an_toan": False, "resource": "Khoáng Thạch"},
            "n6":  {"name": "Cực Quang Huyền Hải",   "an_toan": False, "resource": "Linh Thạch"},
            "n7":  {"name": "Tuyết Ảnh Cốc",         "an_toan": False, "resource": "Thảo Dược"},
            "n8":  {"name": "Hàn Vũ Pháo Đài",       "an_toan": True},
            "n9":  {"name": "Long Tuyết Trấn",       "an_toan": True},
            "n10": {"name": "Âm Hàn Ngục",           "an_toan": False, "resource": "Linh Thạch",   "linh_khi_bonus": True},
            "n11": {"name": "Địa Mạch Băng Hỏa",     "an_toan": False, "resource": "Khoáng Thạch", "linh_khi_bonus": True},
            "n12": {"name": "Băng Huyết Chi Hải",    "an_toan": False, "resource": "Linh Thạch"},
            "n13": {"name": "Bí Cảnh Tận Băng",      "an_toan": False, "resource": "Thảo Dược",    "linh_khi_bonus": True},
            "n14": {"name": "Lãnh Nguyệt Đảo",       "an_toan": True},
            "n15": {"name": "Hàn Hải Cảng",          "an_toan": True},
            "n16": {"name": "Mộ Tuyết Vong Hồn",     "an_toan": False, "resource": "Khoáng Thạch"},
        },
    },
    "bac": {
        "name": "Bắc Vực",
        "regions": {
            "b1": {"name": "U Minh Đầm",       "an_toan": False, "resource": "Linh Thạch"},
            "b2": {"name": "Hắc Phong Sơn",     "an_toan": False, "resource": "Khoáng Thạch"},
            "b3": {"name": "Ma Thần Điện",      "an_toan": True},
            "b4": {"name": "Đoan Hồn Nhai",     "an_toan": False, "resource": "Thảo Dược"},
            "b5": {"name": "Luân Hồi Ma Trận",  "an_toan": False, "resource": "Linh Thạch"},
            "b6": {"name": "Ma Vực Thành",      "an_toan": True},
            "b7": {"name": "Vong Xuyên Độ",     "an_toan": True},
            "b8": {"name": "Hắc Ám Cốc",        "an_toan": False, "resource": "Khoáng Thạch"},
        },
    },
    "trung": {
        "name": "Trung Vực",
        "regions": {
            "c1":  {"name": "Vân Đỉnh Thiên Cung",  "an_toan": True,  "linh_khi_x4": True},
            "c2":  {"name": "Thanh Long Lâm Hải",   "an_toan": False, "resource": "Thảo Dược"},
            "c3":  {"name": "Thiên Cơ Tông",        "an_toan": True},
            "c4":  {"name": "Tàng Kinh Các",        "an_toan": True,  "linh_khi_x4": True},
            "c5":  {"name": "Luyện Khí Các",        "an_toan": True,  "linh_khi_x4": True},
            "c6":  {"name": "Bạch Hổ Thạch Lâm",    "an_toan": False, "resource": "Khoáng Thạch"},
            "c7":  {"name": "Võ Thần Điện",         "an_toan": True},
            "c8":  {"name": "Đấu Pháp Đài",         "an_toan": True},
            "c9":  {"name": "Linh Thú Viên",        "an_toan": False, "resource": "Thảo Dược"},
            "c10": {"name": "Tiên Linh Tổng Bộ",    "an_toan": True,  "linh_khi_x4": True},
            "c11": {"name": "Linh Hà",              "an_toan": False, "resource": "Linh Thạch"},
            "c12": {"name": "Chu Tước Dược Cốc",    "an_toan": False, "resource": "Thảo Dược"},
            "c13": {"name": "Đan Đỉnh Viện",        "an_toan": True,  "linh_khi_x4": True},
            "c14": {"name": "Vạn Bảo Lâu",          "an_toan": True},
            "c15": {"name": "Phi Thăng Đài",        "an_toan": True},
            "c16": {"name": "Huyền Vũ Băng Nguyên", "an_toan": False, "resource": "Khoáng Thạch"},
            "c17": {"name": "Băng Cung",            "an_toan": True},
        },
    },
}
DAI_LUC_ALIAS = {
    "dong": "dong", "đông": "dong", "dongthang": "dong", "east": "dong",
    "tay": "tay", "tây": "tay", "west": "tay",
    "nam": "nam", "south": "nam",
    "bac": "bac", "bắc": "bac", "north": "bac",
    "trung": "trung", "middle": "trung", "central": "trung",
}
WEATHER_TYPES = [
    {"key": "nang_gat",  "name": "Nắng Gắt",  "emoji": "☀️", "mine_mult": 1.15, "note": "Linh mạch ấm áp, Khai Thác thuận lợi hơn"},
    {"key": "mua_rao",   "name": "Mưa Rào",   "emoji": "🌧️", "mine_mult": 1.10, "note": "Mưa tưới nhuần linh khí, Khai Thác nhỉnh hơn"},
    {"key": "suong_mu",  "name": "Sương Mù",  "emoji": "🌫️", "mine_mult": 0.90, "note": "Tầm nhìn hạn chế, Khai Thác hơi khó khăn"},
    {"key": "gio_lon",   "name": "Gió Lớn",   "emoji": "🌪️", "mine_mult": 0.95, "note": "Cuồng phong quét qua, Khai Thác hơi bất lợi"},
    {"key": "quang_dang","name": "Quang Đãng","emoji": "🌤️", "mine_mult": 1.00, "note": "Thời tiết ôn hòa, không ảnh hưởng gì"},
    {"key": "sam_set",   "name": "Sấm Sét",   "emoji": "⛈️", "mine_mult": 1.20, "note": "Lôi khí nồng đậm, Khai Thác tăng mạnh nhưng rủi ro"},
]
def _thienvan_today_str():
    return time.strftime("%d/%m/%Y")
def _path_thienvan():
    os.makedirs(DATA_DIR, exist_ok=True)
    return f"{DATA_DIR}/thienvan.json"
def _load_thienvan():
    try:
        with open(_path_thienvan(), "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None
def _save_thienvan(t):
    with open(_path_thienvan(), "w", encoding="utf-8") as f:
        json.dump(t, f, ensure_ascii=False, indent=2)
def _generate_thienvan():
    return {
        "date": _thienvan_today_str(),
        "weather": {chau_key: random.choice(WEATHER_TYPES)["key"] for chau_key in DAI_LUC_MAP.keys()},
    }
def _get_thienvan():
    t = _load_thienvan()
    if not t or t.get("date") != _thienvan_today_str():
        t = _generate_thienvan()
        _save_thienvan(t)
    return t
def _weather_by_key(key):
    for w in WEATHER_TYPES:
        if w["key"] == key:
            return w
    return WEATHER_TYPES[4]
def _weather_mine_mult(p):
    chau_key = _player_chau_key(p)
    t = _get_thienvan()
    w = _weather_by_key(t["weather"].get(chau_key, "quang_dang"))
    return w["mine_mult"], w
def _cmd_thienvan(self, data, userId, threadId, type, p):
    t = _get_thienvan()
    my_chau = _player_chau_key(p)
    parts = [(f"🌌 THIÊN VĂN CÁC - DỰ BÁO THỜI TIẾT ({t['date']}) 🌌\n\n", None)]
    for chau_key, chau in DAI_LUC_MAP.items():
        w = _weather_by_key(t["weather"].get(chau_key, "quang_dang"))
        mark = " 📍(đang ở)" if chau_key == my_chau else ""
        parts.append((f"📍 {chau['name']}{mark}: ", None))
        parts.append((f"{w['emoji']} {w['name']}\n", COLOR_ORANGE))
    parts.append(("\n💡 Thời tiết ảnh hưởng nhẹ tới sản lượng Khai Thác tại châu lục bạn đang đứng!\n", None))
    parts.append((f"👉 Gõ {_cc(self)} mine để khai thác Linh Thạch.", None))
    _reply_colored(self, data, userId, threadId, type, parts)
def _path_merchant():
    os.makedirs(DATA_DIR, exist_ok=True)
    return f"{DATA_DIR}/merchant.json"
def _load_merchant():
    try:
        with open(_path_merchant(), "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None
def _save_merchant(m):
    with open(_path_merchant(), "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=2)
def _generate_merchant():
    chau_key = random.choice(list(DAI_LUC_MAP.keys()))
    return {"date": _thienvan_today_str(), "chau_key": chau_key}
def _get_merchant():
    m = _load_merchant()
    if not m or m.get("date") != _thienvan_today_str():
        m = _generate_merchant()
        _save_merchant(m)
    return m
def _cmd_merchant(self, data, userId, threadId, type, p):
    m = _get_merchant()
    chau = DAI_LUC_MAP[m["chau_key"]]
    parts = [
        ("🧑 SỰ KIỆN THẾ GIỚI 🧑\n\n", None),
        ("🔴 Thương Nhân Vân Du: ", COLOR_RED),
        (f"Lão phú hào đang cắm trại bán hàng đâu đó ở {chau['name']}...\n", None),
        (f"👉 Hãy dùng lệnh {_cc(self)} tinbao thuongnhan (500.000 LT) để mua tọa độ chính xác của lão!\n", COLOR_YELLOW),
    ]
    _reply_colored(self, data, userId, threadId, type, parts)
MAP_ART_DIR = f"{IMAGE_DIR}/map_art"
MAP_REGION_COORDS = {
    "dong": {
        "e1":  (0.18, 0.20), "e2":  (0.10, 0.42), "e3":  (0.25, 0.62),
        "e4":  (0.55, 0.10), "e5":  (0.12, 0.55), "e6":  (0.65, 0.35),
        "e7":  (0.52, 0.42), "e8":  (0.82, 0.42), "e9":  (0.22, 0.82),
        "e10": (0.45, 0.28), "e11": (0.72, 0.18), "e12": (0.15, 0.06),
        "e13": (0.45, 0.58), "e14": (0.60, 0.68), "e15": (0.78, 0.72),
        "e16": (0.50, 0.78),
    },
    "bac": {
        "b1": (0.34, 0.29),
        "b2": (0.85, 0.30),
        "b3": (0.55, 0.55),
        "b4": (0.84, 0.74),
        "b5": (0.24, 0.85),
        "b6": (0.10, 0.52),
        "b7": (0.42, 0.65),
        "b8": (0.05, 0.15),
    },
    "nam": {
        "n1":  (0.16, 0.22),
        "n2":  (0.47, 0.17),
        "n3":  (0.50, 0.27),
        "n4":  (0.35, 0.30),
        "n5":  (0.65, 0.20),
        "n6":  (0.83, 0.24),
        "n7":  (0.68, 0.35),
        "n8":  (0.85, 0.42),
        "n9":  (0.75, 0.55),
        "n10": (0.63, 0.53),
        "n11": (0.62, 0.66),
        "n12": (0.47, 0.78),
        "n13": (0.38, 0.72),
        "n14": (0.28, 0.45),
        "n15": (0.10, 0.38),
        "n16": (0.12, 0.53),
    },
    "tay": {
        "t1":  (0.50, 0.08), "t2":  (0.72, 0.18), "t3":  (0.85, 0.30),
        "t4":  (0.50, 0.42), "t5":  (0.15, 0.25), "t6":  (0.30, 0.12),
        "t7":  (0.40, 0.55), "t8":  (0.65, 0.50), "t9":  (0.80, 0.60),
        "t10": (0.20, 0.65), "t11": (0.50, 0.70), "t12": (0.75, 0.78),
        "t13": (0.30, 0.80), "t14": (0.10, 0.85), "t15": (0.60, 0.88),
    },
    "trung": {
        "c1":  (0.50, 0.08), "c2":  (0.20, 0.15), "c3":  (0.75, 0.15),
        "c4":  (0.35, 0.25), "c5":  (0.60, 0.25), "c6":  (0.85, 0.30),
        "c7":  (0.15, 0.38), "c8":  (0.45, 0.40), "c9":  (0.70, 0.42),
        "c10": (0.50, 0.50), "c11": (0.25, 0.55), "c12": (0.80, 0.55),
        "c13": (0.55, 0.62), "c14": (0.35, 0.70), "c15": (0.65, 0.75),
        "c16": (0.15, 0.80), "c17": (0.85, 0.82),
    },
}
def _map_image_path(chau_key):
    exts = ("jpg", "jpeg", "png", "webp")
    for ext in exts:
        path = f"{MAP_ART_DIR}/{chau_key}.{ext}"
        if os.path.exists(path):
            return path
    return None
def _path_map_coords_override():
    os.makedirs(DATA_DIR, exist_ok=True)
    return f"{DATA_DIR}/map_coords_override.json"
def _load_map_coords_override():
    try:
        with open(_path_map_coords_override(), "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}
def _save_map_coords_override(data):
    with open(_path_map_coords_override(), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
def _map_coords_for(chau_key):
    coords = dict(MAP_REGION_COORDS.get(chau_key, {}))
    override = _load_map_coords_override().get(chau_key, {})
    for vid, xy in override.items():
        if isinstance(xy, (list, tuple)) and len(xy) == 2:
            coords[vid] = (xy[0], xy[1])
    return coords
def _ocr_detect_region_coords(chau_key):
    try:
        import pytesseract
        from pytesseract import Output
    except ImportError:
        raise RuntimeError(
            "Chưa cài pytesseract để đọc chữ trên ảnh bản đồ.\n"
            "Trên Termux chạy 2 lệnh sau rồi thử lại:\n"
            "  pkg install tesseract\n"
            "  pip install pytesseract --break-system-packages\n"
            "(Muốn đọc đúng tên có dấu tiếng Việt thì cần thêm file\n"
            " vie.traineddata vào thư mục tessdata của tesseract; thiếu\n"
            " file này hàm vẫn chạy được, chỉ khớp kém hơn.)"
        )
    if chau_key not in DAI_LUC_MAP:
        raise RuntimeError(f"Không rõ châu lục '{chau_key}'.")
    img_path = _map_image_path(chau_key)
    if not img_path:
        raise RuntimeError(f"Châu lục '{chau_key}' chưa có ảnh trong {MAP_ART_DIR}/")
    from PIL import Image as _Img
    with _Img.open(img_path) as im:
        im = im.convert("RGB")
        w, h = im.size
        longest = max(w, h)
        if longest > MAP_IMAGE_MAX_DIM:
            scale = MAP_IMAGE_MAX_DIM / longest
            im = im.resize((max(1, int(w * scale)), max(1, int(h * scale))), _Img.LANCZOS)
        ow, oh = im.size
        try:
            data = pytesseract.image_to_data(im, lang="vie", output_type=Output.DICT)
        except Exception:
            data = pytesseract.image_to_data(im, lang="eng", output_type=Output.DICT)
    lines = {}
    n = len(data.get("text", []))
    for i in range(n):
        word = (data["text"][i] or "").strip()
        try:
            conf = float(data.get("conf", ["-1"] * n)[i])
        except Exception:
            conf = -1
        if not word or conf < 35:
            continue
        key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
        x, y, bw, bh = data["left"][i], data["top"][i], data["width"][i], data["height"][i]
        ln = lines.setdefault(key, {"words": [], "x0": x, "y0": y, "x1": x + bw, "y1": y + bh})
        ln["words"].append(word)
        ln["x0"] = min(ln["x0"], x)
        ln["y0"] = min(ln["y0"], y)
        ln["x1"] = max(ln["x1"], x + bw)
        ln["y1"] = max(ln["y1"], y + bh)
    ocr_lines = []
    for ln in lines.values():
        text = _slugify_vn(" ".join(ln["words"])).replace("_", " ").strip()
        if not text:
            continue
        cx = (ln["x0"] + ln["x1"]) / 2 / ow
        cy = (ln["y0"] + ln["y1"]) / 2 / oh
        ocr_lines.append((text, cx, cy))
    import difflib
    coords, matched, unmatched = {}, [], []
    for vid, r in DAI_LUC_MAP[chau_key]["regions"].items():
        target = _slugify_vn(r["name"]).replace("_", " ").strip()
        best_xy, best_score = None, 0.0
        for norm_text, cx, cy in ocr_lines:
            score = difflib.SequenceMatcher(None, target, norm_text).ratio()
            if target in norm_text or norm_text in target:
                score = max(score, 0.86)
            if score > best_score:
                best_score, best_xy = score, (cx, cy)
        if best_xy and best_score >= 0.62:
            coords[vid] = (round(best_xy[0], 3), round(best_xy[1], 3))
            matched.append((vid, r["name"], round(best_score, 2)))
        else:
            unmatched.append(r["name"])
    return coords, matched, unmatched
MAP_IMAGE_MAX_DIM = 1600
MAP_IMAGE_QUALITY = 85
def _draw_map_markers(img, markers):
    from PIL import ImageDraw as _Draw, ImageFont as _Font
    w, h = img.size
    overlay = img.convert("RGBA")
    draw = _Draw.Draw(overlay, "RGBA")
    try:
        font = _Font.truetype(_FONT_PATH, max(9, w // 140))
    except Exception:
        font = _Font.load_default()
    y_push = int(h * 0.06)
    for mk in markers:
        cx = int(mk["x"] * w)
        cy = int(mk["y"] * h) + y_push
        color  = mk.get("color", (60, 220, 90))
        r_out  = max(5, w // 180)
        r_in   = max(2, w // 420)
        for ring_r, alpha in ((int(r_out * 2.2), 40), (int(r_out * 1.5), 90)):
            draw.ellipse([cx - ring_r, cy - ring_r, cx + ring_r, cy + ring_r],
                         outline=(*color, alpha), width=2)
        draw.ellipse([cx - r_out, cy - r_out, cx + r_out, cy + r_out], fill=(*color, 235))
        draw.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], fill=(255, 255, 255, 255))
        label = mk.get("label", "")
        if label:
            bbox = draw.textbbox((0, 0), label, font=font)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            lx = min(max(0, cx - tw // 2), w - tw)
            ly = cy + r_out + 3
            draw.text((lx, ly), label, font=font, fill=(255, 255, 255, 255),
                       stroke_width=max(1, w // 600), stroke_fill=(0, 0, 0, 200))
    return overlay.convert("RGB")
def _draw_calib_grid(img, step=0.1):
    from PIL import ImageDraw as _Draw, ImageFont as _Font
    w, h = img.size
    overlay = img.convert("RGBA")
    draw = _Draw.Draw(overlay, "RGBA")
    try:
        font = _Font.truetype(_FONT_PATH, max(14, w // 55))
    except Exception:
        font = _Font.load_default()
    x = step
    while x < 1.0:
        px = int(x * w)
        draw.line([(px, 0), (px, h)], fill=(255, 40, 40, 150), width=2)
        draw.text((px + 4, 4), f"x={x:.1f}", font=font, fill=(255, 255, 0, 255))
        x += step
    y = step
    while y < 1.0:
        py = int(y * h)
        draw.line([(0, py), (w, py)], fill=(255, 40, 40, 150), width=2)
        draw.text((4, py + 4), f"y={y:.1f}", font=font, fill=(255, 255, 0, 255))
        y += step
    return overlay.convert("RGB")
def _send_map_image(self, caption_text, chau_key, thread_id, thread_type, userId=None, markers=None, calib=False):
    img_path = _map_image_path(chau_key)
    if not img_path:
        return False
    img_w = img_h = 0
    tmp_path = None
    try:
        from PIL import Image as _Img
        with _Img.open(img_path) as im:
            im = im.convert("RGB")
            w, h = im.size
            longest = max(w, h)
            if longest > MAP_IMAGE_MAX_DIM:
                scale = MAP_IMAGE_MAX_DIM / longest
                im = im.resize((max(1, int(w * scale)), max(1, int(h * scale))), _Img.LANCZOS)
            if calib:
                im = _draw_calib_grid(im)
            elif markers:
                im = _draw_map_markers(im, markers)
            img_w, img_h = im.size
            import tempfile
            tmp_fd, tmp_path = tempfile.mkstemp(suffix=".jpg")
            os.close(tmp_fd)
            im.save(tmp_path, "JPEG", quality=MAP_IMAGE_QUALITY)
        try:
            self.sendLocalImage(tmp_path, thread_id, thread_type, width=img_w or 800, height=img_h or 800, message=Message(text=caption_text))
        except TypeError:
            self.sendLocalImage(tmp_path, thread_id, thread_type)
        return True
    except Exception:
        import traceback
        print(f"[TuTien] sendLocalImage error (bando {chau_key}):")
        traceback.print_exc()
        return False
    finally:
        if tmp_path:
            try:
                os.remove(tmp_path)
            except Exception:
                pass
def _vung_lookup(vung_id):
    if not vung_id:
        return None, None
    vid = vung_id.lower()
    for chau_key, chau in DAI_LUC_MAP.items():
        if vid in chau["regions"]:
            return chau_key, chau["regions"][vid]
    return None, None
def _player_vung_id(p):
    vid, region = _vung_lookup(p.get("vung"))
    return p.get("vung") if region else DEFAULT_VUNG
def _track_kham_pha(p, vung_id):
    lst = p.get("kham_pha")
    if not isinstance(lst, list):
        lst = []
    if vung_id not in lst:
        lst.append(vung_id)
    p["kham_pha"] = lst
    return p
def _cmd_khampha(self, data, userId, threadId, type, p):
    _track_kham_pha(p, _player_vung_id(p))
    _save_player(str(userId), p)
    visited = set(p.get("kham_pha") or [])
    total_all = sum(len(chau["regions"]) for chau in DAI_LUC_MAP.values())
    visited_all = sum(1 for chau in DAI_LUC_MAP.values() for vid in chau["regions"] if vid in visited)
    pct_all = int(visited_all / total_all * 100) if total_all else 0
    parts = [
        ("🗺️ HÀNH TRÌNH KHÁM PHÁ 🗺️\n\n", f"{COLOR_ORANGE}+b"),
        ("📊 Tiến trình: ", None),
        (f"{visited_all}/{total_all} vùng ({pct_all}%)\n\n", f"{COLOR_GREEN}+b" if pct_all == 100 else COLOR_YELLOW),
    ]
    for chau in DAI_LUC_MAP.values():
        regions = chau["regions"]
        chau_visited = sum(1 for vid in regions if vid in visited)
        chau_total = len(regions)
        done = chau_visited == chau_total
        mark = "✅" if done else f"{chau_visited}/{chau_total}"
        parts.append((f"🌍 {chau['name']}: ", None))
        parts.append((f"{mark}\n", f"{COLOR_GREEN}+b" if done else COLOR_YELLOW))
        for vid, r in regions.items():
            dot = "🟢" if vid in visited else "⚪"
            parts.append((f"   {dot} [{vid}] {r['name']}\n", None))
        parts.append(("\n", None))
    if pct_all == 100:
        parts.append(("🏆 Đạo hữu đã đặt chân khắp tứ phương thiên hạ!\n", f"{COLOR_GREEN}+b"))
    else:
        parts.append((f"👉 Gõ {_cc(self)} dichuyen [ID vùng] để tới vùng chưa khám phá.\n", None))
    _reply_rich(self, data, userId, threadId, type, parts)
SET_STAT_FIELDS = {
    "atk": "⚔️ Công",
    "def": "🛡️ Thủ",
}
SET_STONE_TIERS = {
    "ha":    ("stones",      "💰 Hạ Phẩm Linh Thạch"),
    "trung": ("stones_mid",  "💎 Trung Phẩm Linh Thạch"),
    "cao":   ("stones_high", "👑 Cực Phẩm Linh Thạch"),
}
def _cmd_set(self, data, userId, threadId, type, p, args, mentions=None):
    if not _is_tutien_admin(self, userId):
        parts = [("🚫 TỪ CHỐI\n", COLOR_RED), ("  Ngươi không có quyền dùng lệnh này!", None)]
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    sub = args[0].lower() if args else ""
    if sub == "buff":
        _cmd_set_buff(self, data, userId, threadId, type, args[1:], mentions)
        return
    if len(args) < 2:
        body = (
            f"  Cú pháp SET (giá trị tuyệt đối):\n"
            f"   • {_cc(self)} set daicanhgioi <id 0..{len(REALMS)-1}> [@mention]\n"
            f"   • {_cc(self)} set tieucanhgioi <tầng ≥1> [@mention]\n"
            f"   • {_cc(self)} set linhthach <số> [@mention]\n"
            f"   • {_cc(self)} set qi <số> [@mention]\n"
            f"   • {_cc(self)} set kiepphithang <số> [@mention]\n\n"
            f"  Cú pháp BUFF (cộng dồn):\n"
            f"   • {_cc(self)} set buff linhkhi <số> [@mention]\n"
            f"   • {_cc(self)} set buff linhthach <số> [ha/trung/cao] [@mention]\n"
            f"   • {_cc(self)} set buff chiso <atk/def> <số> [@mention]"
        )
        parts = [("⚙️ ADMIN SET\n", COLOR_TIENDE), (f"{DIV}\n{body}\n{DIV}", None)]
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    field = sub
    raw_value = args[1]
    target_uid = str(mentions[0]) if mentions else str(userId)
    target_p = _load_player(target_uid)
    if not target_p:
        parts = [("❌ ADMIN SET\n", COLOR_RED), ("  Người này chưa bắt đầu tu tiên!", None)]
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    try:
        if field in ("daicanhgioi", "realm", "canhgioi"):
            val = max(0, min(len(REALMS) - 1, int(float(raw_value))))
            old = target_p.get("realm", 0)
            target_p["realm"] = val
            info_parts = [
                (f"Đại Cảnh Giới của {target_p['name']} được đặt thành ", None),
                (f"[{_get_realm(val)['name']}]", COLOR_ORANGE),
                (f" (trước đó: [{_get_realm(old)['name']}]).", None),
            ]
        elif field in ("tieucanhgioi", "tang"):
            val = max(1, int(float(raw_value)))
            old = target_p.get("tang", 1)
            target_p["tang"] = val
            info_parts = [
                (f"Tiểu Cảnh Giới (Tầng) của {target_p['name']} được đặt thành ", None),
                (f"[Tầng {val}]", COLOR_ORANGE),
                (f" (trước đó: Tầng {old}).", None),
            ]
        elif field in ("linhthach", "stones", "lt"):
            val = int(float(raw_value))
            old = target_p.get("stones", 0)
            target_p["stones"] = max(0, val)
            info_parts = [
                (f"Linh Thạch của {target_p['name']} được đặt thành ", None),
                (f"[{_format_num(val)}]", COLOR_ORANGE),
                (f" (trước đó: {_format_num(old)}).", None),
            ]
        elif field in ("qi", "linhkhi"):
            val = int(float(raw_value))
            old = target_p.get("qi", 0)
            target_p["qi"] = max(0, val)
            info_parts = [
                (f"Linh Khí của {target_p['name']} được đặt thành ", None),
                (f"[{_format_num(val)}]", COLOR_ORANGE),
                (f" (trước đó: {_format_num(old)}).", None),
            ]
        elif field in ("kiepphithang", "phithang", "pt"):
            val = int(float(raw_value))
            old = target_p.get("phithang", 0)
            target_p["phithang"] = max(0, val)
            info_parts = [
                (f"Số Kiếp Phi Thăng của {target_p['name']} được đặt thành ", None),
                (f"[{val}]", COLOR_ORANGE),
                (f" (trước đó: {old}).", None),
            ]
        else:
            body = f"  Không nhận ra field '{field}'. Gõ {_cc(self)} set để xem danh sách field hỗ trợ."
            parts = [("❌ ADMIN SET\n", COLOR_RED), (body, None)]
            _reply_colored(self, data, userId, threadId, type, parts)
            return
    except (ValueError, TypeError):
        body = f"  Giá trị '{raw_value}' không hợp lệ — phải là số."
        parts = [("❌ ADMIN SET\n", COLOR_RED), (body, None)]
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    _save_player(target_uid, target_p)
    parts = [("⚡ ADMIN SET THÀNH CÔNG\n", COLOR_TIENDE), ("  Đã can thiệp Thiên Đạo! ", None)] + info_parts
    _reply_colored(self, data, userId, threadId, type, parts)
def _cmd_set_buff(self, data, userId, threadId, type, args, mentions=None):
    if not args:
        body = (
            f"  Cú pháp:\n"
            f"  {_cc(self)} set buff linhkhi <số> [@mention]\n"
            f"  {_cc(self)} set buff linhthach <số> [ha/trung/cao] [@mention]\n"
            f"  {_cc(self)} set buff chiso <atk/def> <số> [@mention]"
        )
        parts = [("⚙️ ADMIN BUFF\n", COLOR_TIENDE), (f"{DIV}\n{body}\n{DIV}", None)]
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    kind = args[0].lower()
    rest = args[1:]
    target_uid = str(mentions[0]) if mentions else str(userId)
    target_p = _load_player(target_uid)
    if not target_p:
        parts = [("❌ ADMIN BUFF\n", COLOR_RED), ("  Tu sĩ đó chưa bắt đầu hành trình tu tiên!", None)]
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    if kind in ("linhkhi", "qi", "lk"):
        amount = int(rest[0]) if rest and rest[0].lstrip("-").isdigit() else 0
        if amount == 0:
            body = f"  Cú pháp: {_cc(self)} set buff linhkhi <số> [@mention]"
            _reply_colored(self, data, userId, threadId, type, [("⚙️ ADMIN BUFF\n", COLOR_TIENDE), (body, None)])
            return
        target_p["qi"] = max(0, target_p.get("qi", 0) + amount)
        if amount > 0:
            target_p["qi_total"] = target_p.get("qi_total", 0) + amount
        _save_player(target_uid, target_p)
        verb = "cộng" if amount > 0 else "trừ"
        parts = [
            ("⚡ ADMIN BUFF THÀNH CÔNG\n", COLOR_TIENDE),
            (f"  Đã {verb} ", None), (f"{_format_vn(abs(amount))} Linh Khí", COLOR_ORANGE),
            (f" cho {target_p.get('name','Đạo hữu')}. Hiện tại: {_format_vn(target_p['qi'])}", None),
        ]
        _reply_colored(self, data, userId, threadId, type, parts)
    elif kind in ("linhthach", "lt", "stones"):
        amount = int(rest[0]) if rest and rest[0].lstrip("-").isdigit() else 0
        tier_key = rest[1].lower() if len(rest) > 1 else "ha"
        field, field_label = SET_STONE_TIERS.get(tier_key, SET_STONE_TIERS["ha"])
        if amount == 0:
            body = f"  Cú pháp: {_cc(self)} set buff linhthach <số> [ha/trung/cao] [@mention]"
            _reply_colored(self, data, userId, threadId, type, [("⚙️ ADMIN BUFF\n", COLOR_TIENDE), (body, None)])
            return
        target_p[field] = max(0, target_p.get(field, 0) + amount)
        _save_player(target_uid, target_p)
        verb = "cộng" if amount > 0 else "trừ"
        parts = [
            ("⚡ ADMIN BUFF THÀNH CÔNG\n", COLOR_TIENDE),
            (f"  Đã {verb} ", None), (f"{_format_vn(abs(amount))} {field_label}", COLOR_ORANGE),
            (f" cho {target_p.get('name','Đạo hữu')}. Hiện có: {_format_vn(target_p[field])}", None),
        ]
        _reply_colored(self, data, userId, threadId, type, parts)
    elif kind in ("chiso", "stat"):
        stat_key = rest[0].lower() if rest else ""
        amount = int(rest[1]) if len(rest) > 1 and rest[1].lstrip("-").isdigit() else 0
        if stat_key not in SET_STAT_FIELDS or amount == 0:
            body = f"  Cú pháp: {_cc(self)} set buff chiso <atk/def> <số> [@mention]"
            _reply_colored(self, data, userId, threadId, type, [("⚙️ ADMIN BUFF\n", COLOR_TIENDE), (body, None)])
            return
        target_p[stat_key] = max(0, target_p.get(stat_key, 10) + amount)
        _save_player(target_uid, target_p)
        verb = "cộng" if amount > 0 else "trừ"
        parts = [
            ("⚡ ADMIN BUFF THÀNH CÔNG\n", COLOR_TIENDE),
            (f"  Đã {verb} ", None), (f"{abs(amount)} {SET_STAT_FIELDS[stat_key]}", COLOR_ORANGE),
            (f" cho {target_p.get('name','Đạo hữu')}. Hiện tại: {target_p[stat_key]}", None),
        ]
        _reply_colored(self, data, userId, threadId, type, parts)
    else:
        body = f"  Loại buff '{kind}' không hợp lệ! Dùng: linhkhi / linhthach / chiso."
        _reply_colored(self, data, userId, threadId, type, [("❌ ADMIN BUFF\n", COLOR_RED), (body, None)])
def _player_chau_key(p):
    chau_key, _ = _vung_lookup(_player_vung_id(p))
    return chau_key or "dong"
def _cmd_bando(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    arg = args[0].lower() if args else ""
    if arg in ("calib", "cal", "grid"):
        if not _is_tutien_admin(self, userId):
            body = f"  Lệnh '{arg}' không tồn tại!\n\n  Dùng {_cc(self)} help để xem hướng dẫn."
            self.replyMessageStyle(_msg_box("❓", "LỆNH KHÔNG HỢP LỆ", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        chau_arg = args[1].lower() if len(args) > 1 else ""
        chau_key = DAI_LUC_ALIAS.get(chau_arg) or _player_chau_key(p)
        if not _map_image_path(chau_key):
            body = f"  Châu lục '{chau_key}' chưa có ảnh trong {MAP_ART_DIR}/"
            self.replyMessageStyle(_msg_box("❌", "HIỆU CHỈNH BẢN ĐỒ", body), data, threadId, type, color="r", title="", userId=userId)
            return
        caption = (
            f"🗺️ LƯỚI HIỆU CHỈNH · {DAI_LUC_MAP[chau_key]['name'].upper()}\n\n"
            f"  Đọc toạ độ (x, y) tại vị trí từng địa danh rồi cập nhật vào\n"
            f"  MAP_REGION_COORDS['{chau_key}'] trong code."
        )
        _send_map_image(self, caption, chau_key, threadId, type, userId=userId, calib=True)
        return
    if arg in ("autocalib", "auto", "ocr"):
        if not _is_tutien_admin(self, userId):
            body = f"  Lệnh '{arg}' không tồn tại!\n\n  Dùng {_cc(self)} help để xem hướng dẫn."
            self.replyMessageStyle(_msg_box("❓", "LỆNH KHÔNG HỢP LỆ", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        rest = [a.lower() for a in args[1:]]
        do_apply = "apply" in rest
        chau_arg = next((a for a in rest if a != "apply"), "")
        chau_key = DAI_LUC_ALIAS.get(chau_arg) or _player_chau_key(p)
        try:
            coords, matched, unmatched = _ocr_detect_region_coords(chau_key)
        except Exception as e:
            self.replyMessageStyle(_msg_box("❌", "NHẬN DIỆN BẢN ĐỒ", f"  {e}"), data, threadId, type, color="r", title="", userId=userId)
            return
        if do_apply and coords:
            override = _load_map_coords_override()
            override.setdefault(chau_key, {})
            override[chau_key].update({vid: list(xy) for vid, xy in coords.items()})
            _save_map_coords_override(override)
        lines = [f"  🔎 Khớp được {len(matched)}/{len(matched) + len(unmatched)} địa danh trên ảnh.\n"]
        if unmatched:
            lines.append("  ❓ Chưa nhận ra: " + ", ".join(unmatched) + "\n")
        if do_apply:
            lines.append(f"\n  💾 Đã lưu toạ độ — bản đồ '{chau_key}' dùng ngay, không cần sửa code.")
        else:
            lines.append(f"\n  👉 Marker dưới đây là vị trí máy vừa nhận diện được. Nếu khớp đúng ảnh,")
            lines.append(f"\n  gõ {_cc(self)} bando autocalib {chau_key} apply để lưu lại.")
        caption = f"🧭 NHẬN DIỆN BẢN ĐỒ (OCR) · {DAI_LUC_MAP[chau_key]['name'].upper()}\n\n" + "".join(lines)
        markers = [{"x": x, "y": y, "label": vid, "color": (60, 220, 90)} for vid, (x, y) in coords.items()]
        if _send_map_image(self, caption, chau_key, threadId, type, userId=userId, markers=markers):
            return
        self.replyMessageStyle(_msg_box("🧭", "NHẬN DIỆN BẢN ĐỒ", "".join(lines)), data, threadId, type, color="gr", title="", userId=userId)
        return
    chau_key = DAI_LUC_ALIAS.get(arg) or _player_chau_key(p)
    chau = DAI_LUC_MAP[chau_key]
    cur_vung = _player_vung_id(p)
    safe_list = [(vid, r) for vid, r in chau["regions"].items() if r["an_toan"]]
    wild_list = [(vid, r) for vid, r in chau["regions"].items() if not r["an_toan"]]
    lines = [f"  Tổng số vùng: {len(chau['regions'])}\n\n"]
    lines.append("  🏙️ KHU VỰC AN TOÀN:\n")
    for vid, r in safe_list:
        mark = " 📍(đang ở)" if vid == cur_vung else ""
        lines.append(f"  - [{vid}] {r['name']}{mark}\n")
    lines.append("\n  🌲 KHU VỰC DÃ NGOẠI:\n")
    for vid, r in wild_list:
        mark = " 📍(đang ở)" if vid == cur_vung else ""
        lines.append(f"  - [{vid}] {r['name']} ({r['resource']}){mark}\n")
    lines.append(f"\n  🌍 XEM CHÂU LỤC KHÁC: {_cc(self)} bando [dong/tay/nam/bac/trung]\n")
    lines.append(f"  👣 {_cc(self)} dichuyen [ID vùng]: di chuyển bằng chân (tốn Thể Lực)\n")
    lines.append(f"  💫 {_cc(self)} truyentong [ID vùng]: dịch chuyển tức thời (tốn Linh Thạch)\n")
    lines.append(f"  ⛏️ {_cc(self)} thuthap: thu thập tài nguyên tại vùng dã ngoại đang đứng")
    body = "".join(lines)
    rich_parts = [(f"  Tổng số vùng: {len(chau['regions'])}\n\n", None)]
    rich_parts.append(("  🏙️ KHU VỰC AN TOÀN:\n", f"{COLOR_GREEN}+b"))
    for vid, r in safe_list:
        rich_parts.append((f"  - [{vid}] ", f"{COLOR_ORANGE}+b"))
        rich_parts.append((r["name"], "b"))
        if vid == cur_vung:
            rich_parts.append((" 📍(đang ở)", f"{COLOR_YELLOW}+b"))
        rich_parts.append(("\n", None))
    rich_parts.append(("\n  🌲 KHU VỰC DÃ NGOẠI:\n", f"{COLOR_RED}+b"))
    for vid, r in wild_list:
        rich_parts.append((f"  - [{vid}] ", f"{COLOR_ORANGE}+b"))
        rich_parts.append((r["name"], "b"))
        rich_parts.append((" (", None))
        rich_parts.append((r["resource"], COLOR_ORANGE))
        rich_parts.append((")", None))
        if vid == cur_vung:
            rich_parts.append((" 📍(đang ở)", f"{COLOR_YELLOW}+b"))
        rich_parts.append(("\n", None))
    rich_parts.append((f"\n  🌍 XEM CHÂU LỤC KHÁC: {_cc(self)} bando [dong/tay/nam/bac/trung]\n", None))
    rich_parts.append((f"  👣 {_cc(self)} dichuyen [ID vùng]: di chuyển bằng chân (tốn Thể Lực)\n", None))
    rich_parts.append((f"  💫 {_cc(self)} truyentong [ID vùng]: dịch chuyển tức thời (tốn Linh Thạch)\n", None))
    rich_parts.append((f"  ⛏️ {_cc(self)} thuthap: thu thập tài nguyên tại vùng dã ngoại đang đứng", None))
    coords_map = _map_coords_for(chau_key)
    markers = []
    if cur_vung in coords_map:
        x, y = coords_map[cur_vung]
        markers.append({"x": x, "y": y, "label": "📍 VỊ TRÍ CỦA BẠN", "color": (60, 220, 90)})
    cd = _get_choden()
    if cd.get("chau_key") == chau_key and uid in cd.get("revealed", []):
        cd_vung = cd.get("vung_id")
        if cd_vung in coords_map:
            x, y = coords_map[cd_vung]
            markers.append({"x": x, "y": y, "label": "⚫ CHỢ ĐEN", "color": (230, 45, 45)})
    markers.extend(_bang_map_markers(chau_key))
    if _send_map_image(self, f"🗺️ BẢN ĐỒ: {chau['name'].upper()}\n\n{body}", chau_key, threadId, type, userId=userId, markers=markers):
        return
    header_parts = [(f"🗺️ BẢN ĐỒ · {chau['name'].upper()}\n{DIV}\n", f"{COLOR_ORANGE}+b")]
    header_parts.extend(rich_parts)
    header_parts.append((f"\n{DIV}", None))
    _reply_rich(self, data, userId, threadId, type, header_parts)
def _tongmon_patrol_encounter(self, data, userId, threadId, type, p, uid, cur_id, cur_region, dest_id, dest_region, dest_chau_key):
    real_owner_bang = None
    territory_rec = _load_territory().get(dest_id)
    if territory_rec and territory_rec.get("owner"):
        real_owner_bang = _find_bang_by_id_or_name(territory_rec["owner"])
    if real_owner_bang:
        sect_name = real_owner_bang["name"]
    else:
        sects = NPC_SECT_BY_CHAU.get(dest_chau_key) or []
        if not sects:
            return False
        sect_name = random.choice(sects)
    if random.random() >= DICHUYEN_TONGMON_CHANCE:
        return False
    tag = f"👤 Đội Tuần Tra [{sect_name}]"
    hp_max, atk, def_, *_rest = _derive_stats(p)
    hp_max = int(hp_max)
    p_hp   = _hp_current(p)
    sect_mult = 1.0
    if real_owner_bang:
        sect_mult = 1.0 + min(2.0, _bang_defense_mult(real_owner_bang) * 0.12
                                    + real_owner_bang.get("total_power", 0) / 5_000_000)
    patrol_atk = max(1, int(atk * random.uniform(2.5, 5.0) * sect_mult))
    patrol_def = max(0, int(def_ * random.uniform(1.0, 2.0) * sect_mult))
    patrol_hp  = max(1, int(hp_max * random.uniform(3.0, 6.0) * sect_mult))
    crit      = random.random() < 0.7
    dmg_dealt = max(1, int(atk * random.uniform(1.5, 3.0)) - int(patrol_def * 0.3))
    mult      = random.uniform(1.6, 2.2) if crit else random.uniform(0.8, 1.2)
    dmg_taken = max(1, int(patrol_atk * mult) - int(def_ * 0.3))
    patrol_hp_left = max(0, patrol_hp - dmg_dealt)
    p_hp_left      = max(0, p_hp - dmg_taken)
    win = random.random() < TONGMON_PATROL_WIN_CHANCE
    parts = [
        ("🚨 CẢNH BÁO XÂM NHẬP 🚨\n\n", f"{COLOR_RED}+b"),
        ("Đạo hữu vừa bước chân vào Lãnh Địa của Tông Môn ", None),
        (f"[{sect_name}]", "b"),
        (", lập tức bị Đội Tuần Tra phát hiện và tấn công!\n\n", None),
        (f"⚔️ QUYẾT CHIẾN: {p['name']} vs {tag} ⚔️\n\n", None),
        ("--- Hiệp 1 ---\n", None),
        (f"⚔️ {p['name']} -> {tag}: ", None),
        (f"{_format_num(dmg_dealt)}\n", COLOR_ORANGE),
        (f"⚡ [CHÍ MẠNG] {tag} -> {p['name']}: " if crit else f"🔸 {tag} -> {p['name']}: ", COLOR_RED if crit else None),
        (f"{_format_num(dmg_taken)}\n\n", COLOR_RED),
        ("📜 [KẾT QUẢ SAU 1 HIỆP]\n", None),
        (f"👊 {p['name']}: Còn {_format_num(p_hp_left)} HP | Tổng sát thương gây ra: {_format_num(dmg_dealt)}\n", None),
        (f"🛡️ {tag}: Còn {_format_num(patrol_hp_left)} HP | Tổng sát thương gây ra: {_format_num(dmg_taken)}\n\n", None),
    ]
    if win:
        reward = int(500 + p.get("realm", 0) * 100 * random.uniform(0.8, 1.2))
        p["stones"] = p.get("stones", 0) + reward
        parts += [
            ("🏆 ", None), (f"{p['name']} CHIẾN THẮNG!\n", COLOR_GREEN),
            ("ℹ️ Lý do: Áp đảo Đội Tuần Tra, phá vây thành công!\n\n", COLOR_GREEN),
            ("✅ THÀNH CÔNG: Đạo hữu vẫn trụ vững tại ", None),
            (dest_region["name"], "b"),
            ("! Tông Môn nể phục, tặng thêm ", None),
            (f"+{_format_num(reward)} LT", COLOR_ORANGE),
            (" đền bù thiện chí.", None),
        ]
    else:
        p["vung"] = cur_id
        parts += [
            ("🏆 ", None), (f"{tag} CHIẾN THẮNG!\n", COLOR_ORANGE),
            ("ℹ️ Lý do: Đánh bại đối thủ hoàn toàn (đối thủ cạn kiệt sinh lực)!\n\n", COLOR_GREEN),
            ("💀 THẤT BẠI: ", COLOR_RED),
            ("Đạo hữu bị Đội Tuần Tra đánh trọng thương, phải chạy bán xới khỏi ", None),
            (dest_region["name"], "b"),
            (", quay về ", None),
            (cur_region["name"], "b"),
            ("!", None),
        ]
    _save_player(uid, p)
    _reply_rich(self, data, userId, threadId, type, parts)
    return True
def _cmd_bothi(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    cur_vung = _player_vung_id(p)
    if p.get("khatcai_vung") != cur_vung:
        body = f"  Không có Lão Khất Cái nào ở đây!\n\n  👉 {_cc(self)} dichuyen [ID vùng] tới vùng khác, may ra sẽ gặp lão."
        self.replyMessageStyle(_msg_box("🧓", "BỐ THÍ", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    key = (args[0].lower() if args else "")
    amount = KHATCAI_AMOUNTS.get(key)
    if amount is None:
        body = (
            "  🧓 **LÃO KHẤT CÁI**: *\"Tiểu nhi, keo kiệt thế sao? Ta chỉ nhận loại xu lẻ "
            "**5M** hoặc **15M** thôi! Lão rụng hết răng rồi không đếm nổi số nhỏ!\"*\n"
            f"  👉 Dùng lệnh: `{_cc(self)} bothi 5m` hoặc `{_cc(self)} bothi 15m`"
        )
        self.replyMessageStyle(_msg_box("🧓", "BỐ THÍ", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    if p.get("stones", 0) < amount:
        body = f"  💰 Hạ Phẩm Linh Thạch không đủ! Cần {_format_num(amount)} LT, ngươi có {_format_num(p.get('stones',0))} LT."
        self.replyMessageStyle(_msg_box("💰", "BỐ THÍ", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p["stones"] -= amount
    p["khatcai_vung"] = None
    roll = random.random()
    if roll < 0.10:
        tier, mult, msg = "Đại Cát", random.uniform(5.0, 10.0), "Lão Khất Cái bỗng biến thành một vị Tán Tiên, cười lớn ban phúc rồi biến mất trong làn khói!"
        color = COLOR_ORANGE
    elif roll < 0.40:
        tier, mult, msg = "Cát", random.uniform(1.5, 3.0), "Lão Khất Cái vui vẻ nhận rượu, dúi lại cho đạo hữu một túi Linh Thạch tạ ơn."
        color = COLOR_GREEN
    elif roll < 0.75:
        tier, mult, msg = "Bình", random.uniform(0.5, 1.0), "Lão Khất Cái gật đầu cảm ơn, cho lại chút ít gọi là lộc."
        color = COLOR_YELLOW
    else:
        tier, mult, msg = "Hung", 0.0, "Lão Khất Cái cầm Linh Thạch rồi lẳng lặng bỏ đi, không nói thêm lời nào..."
        color = COLOR_RED
    reward = int(amount * mult)
    p["stones"] = p.get("stones", 0) + reward
    p["danh_vong"] = p.get("danh_vong", 0) + 10
    _save_player(uid, p)
    body_parts = [
        ("🧓 Đạo hữu bố thí ", None),
        (f"{_format_num(amount)} LT", COLOR_RED),
        (" cho Lão Khất Cái...\n", None),
        (f"{msg}\n\n", None),
        (f"🎴 Vận may: {tier}\n", color),
        ("🎁 Nhận lại: ", None),
        (f"{_format_num(reward)} LT\n", COLOR_GREEN if reward > 0 else COLOR_RED),
        ("💰 Linh Thạch hiện có: ", None),
        (f"{_format_num(p['stones'])} LT", COLOR_ORANGE),
    ]
    _reply_success_gon(
        self, data, userId, threadId, type,
        header="🧓 KẾT QUẢ BỐ THÍ 🧓",
        body_parts=body_parts,
        color="gr" if reward >= amount else "yl",
        show_tutien_header=False,
    )
def _cmd_dichuyen(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if not args:
        body = (
            f"  Cú pháp: {_cc(self)} dichuyen [ID vùng]\n"
            f"  VD: {_cc(self)} dichuyen e14\n\n"
            f"  👉 Gõ {_cc(self)} bando để xem ID các vùng."
        )
        self.replyMessageStyle(_msg_box("👣", "DI CHUYỂN", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    dest_id = args[0].lower()
    dest_chau_key, dest_region = _vung_lookup(dest_id)
    if not dest_region:
        body = f"  Không tìm thấy vùng đất '{args[0]}'!\n\n  👉 Gõ {_cc(self)} bando để xem ID các vùng."
        self.replyMessageStyle(_msg_box("❌", "DI CHUYỂN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    cur_id = _player_vung_id(p)
    if dest_id == cur_id:
        body = f"  Đạo hữu đang ở ngay tại [{dest_id}] {dest_region['name']} rồi!"
        self.replyMessageStyle(_msg_box("👣", "DI CHUYỂN", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    cur_chau_key, cur_region = _vung_lookup(cur_id)
    p = _sync_the_luc(p)
    cross = dest_chau_key != cur_chau_key
    cost  = DICHUYEN_VUOT_CHAU_COST if cross else DICHUYEN_CUNG_CHAU_COST
    if p.get("the_luc", BICANH_THELUC_MAX) < cost:
        body = (
            f"  🔋 Thể lực không đủ! Cần {cost} TL, ngươi còn {p.get('the_luc',0)}/{BICANH_THELUC_MAX} TL.\n"
            f"  Thể lực hồi tự nhiên theo thời gian, hoặc dùng Hồi Huyết Đan."
        )
        self.replyMessageStyle(_msg_box("🔋", "DI CHUYỂN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p["the_luc"] -= cost
    p["vung"] = dest_id
    _track_kham_pha(p, dest_id)
    _save_player(uid, p)
    if not dest_region["an_toan"]:
        if _tongmon_patrol_encounter(self, data, userId, threadId, type, p, uid, cur_id, cur_region, dest_id, dest_region, dest_chau_key):
            return
    loai_vung = dest_region["resource"] if (not dest_region["an_toan"] and dest_region.get("resource")) else "an toàn"
    body_parts = [
        ("📍 Bạn đã tới: ", None),
        (dest_region["name"], "b"),
        (f" ({DAI_LUC_MAP[dest_chau_key]['name']})\n", None),
        ("🔋 Tiêu tốn: ", None),
        (f"-{cost}", COLOR_RED),
        (" Thể lực. Còn lại: ", None),
        (f"{p['the_luc']}/{BICANH_THELUC_MAX}\n", COLOR_GREEN),
        ("🎭 Loại vùng: ", None),
        (f"{loai_vung}\n", COLOR_ORANGE if loai_vung != "an toàn" else COLOR_GREEN),
    ]
    if cross:
        body_parts.append(("🌏 Đạo hữu vừa vượt ngàn dặm hải giác thiên nhai, đặt chân tới ", None))
        body_parts.append((DAI_LUC_MAP[dest_chau_key]['name'], COLOR_YELLOW))
        body_parts.append(("!\n", None))
    body_parts.append((f"👉 Quay lại bản đồ: {_cc(self)} bando", None))
    if dest_region["an_toan"] and random.random() < KHATCAI_CHANCE:
        p["khatcai_vung"] = dest_id
        _save_player(uid, p)
        body_parts += [
            ("\n\n🧓 ", None),
            ("KỲ NGỘ", f"{COLOR_ORANGE}+b"),
            (": Ở ngã ba đường phía trước, một Lão Khất Cái đang khoanh chân ăn mày. "
             "Gió lạnh thấu xương, lão thều thào gào: \"Tiểu nhi... có tới 5 Triệu hoặc "
             "15 Triệu Linh Thạch bố thí để mua một vò rượu nồng không? Lẽ nào lại tàn "
             "nhẫn để lão chết rét thế sao?\" (Dùng lệnh ", None),
            (f"{_cc(self)} bothi [5m/15m]", COLOR_ORANGE),
            (" để cược vận may)", None),
        ]
    elif dest_chau_key == "trung" and random.random() < TRUNG_VUC_LOOT_CHANCE:
        loot_item = _roll_trungvuc_pb_loot()
        p.setdefault("inventory", {})[loot_item["id"]] = p["inventory"].get(loot_item["id"], 0) + 1
        _save_player(uid, p)
        body_parts += [
            ("\n\n✨ ", None),
            ("CƠ DUYÊN", f"{COLOR_GREEN}+b"),
            (": Trên đường tới đây, đạo hữu tình cờ nhặt được ", None),
            (f"{loot_item['emoji']} {loot_item['name']}", COLOR_GREEN),
            (" rơi rớt giữa linh khí dày đặc của Trung Vực!", None),
        ]
    elif dest_chau_key == "trung" and random.random() < LUKHACH_CHANCE:
        lukhach_item, lukhach_price = _roll_lukhach_offer()
        p["lukhach_vung"] = dest_id
        p["lukhach_offer"] = {"item_id": lukhach_item["id"], "price": lukhach_price}
        _save_player(uid, p)
        body_parts += [
            ("\n\n🧳 ", None),
            ("KỲ NGỘ", f"{COLOR_ORANGE}+b"),
            (": Một Lữ Khách Lang Thang tình cờ ghé qua, mang theo ", None),
            (f"{lukhach_item['emoji']} {lukhach_item['name']}", COLOR_ORANGE),
            (f" chào bán giá hời chỉ {_format_num(lukhach_price)} LT (giá gốc {_format_num(lukhach_item['price'])} LT). "
             "(Dùng lệnh ", None),
            (f"{_cc(self)} lukhach mua", COLOR_ORANGE),
            (" để lấy hàng)", None),
        ]
    _reply_success_gon(
        self, data, userId, threadId, type,
        header="✨ DI CHUYỂN THÀNH CÔNG ✨",
        body_parts=body_parts,
        color="gr",
        show_tutien_header=False,
    )
TRUYENTONG_FAIL_CHANCE   = 0.15
TRUYENTONG_FAIL_COST_PCT = 0.35
def _cmd_truyentong(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if not args:
        body = (
            f"  Cú pháp: {_cc(self)} truyentong [ID vùng]\n"
            f"  VD: {_cc(self)} truyentong e14\n\n"
            f"  💰 Phí: {_format_num(TRUYENTONG_CUNG_CHAU_COST)} LT (cùng châu) / {_format_num(TRUYENTONG_VUOT_CHAU_COST)} LT (khác châu)\n"
            f"  ⚠️ Trận pháp có {int(TRUYENTONG_FAIL_CHANCE*100)}% khả năng bất ổn, dẫn đến thất bại (vẫn mất {int(TRUYENTONG_FAIL_COST_PCT*100)}% phí).\n"
            f"  👉 Gõ {_cc(self)} bando để xem ID các vùng."
        )
        self.replyMessageStyle(_msg_box("💫", "TRUYỀN TỐNG", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    dest_id = args[0].lower()
    dest_chau_key, dest_region = _vung_lookup(dest_id)
    if not dest_region:
        body = f"  Không tìm thấy vùng đất '{args[0]}'!\n\n  👉 Gõ {_cc(self)} bando để xem ID các vùng."
        self.replyMessageStyle(_msg_box("❌", "TRUYỀN TỐNG", body), data, threadId, type, color="r", title="", userId=userId)
        return
    cur_id = _player_vung_id(p)
    if dest_id == cur_id:
        body = f"  Đạo hữu đang ở ngay tại [{dest_id}] {dest_region['name']} rồi!"
        self.replyMessageStyle(_msg_box("💫", "TRUYỀN TỐNG", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    cur_chau_key, _cur_region = _vung_lookup(cur_id)
    cross = dest_chau_key != cur_chau_key
    cost = TRUYENTONG_VUOT_CHAU_COST if cross else TRUYENTONG_CUNG_CHAU_COST
    if p.get("stones", 0) < cost:
        body = f"  💰 Hạ Phẩm Linh Thạch không đủ! Cần {_format_num(cost)} LT, ngươi có {_format_num(p.get('stones',0))} LT."
        self.replyMessageStyle(_msg_box("💰", "TRUYỀN TỐNG", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if random.random() < TRUYENTONG_FAIL_CHANCE:
        fail_cost = max(1, int(cost * TRUYENTONG_FAIL_COST_PCT))
        p["stones"] -= fail_cost
        _save_player(uid, p)
        parts = []
        if type == ThreadType.GROUP:
            uname = self.userName(str(userId)) or str(userId)
            parts.append((uname + "\n", None))
        parts += [
            ("🔄 TRUYỀN TỐNG TRẬN - KHỞI ĐỘNG 🔄\n", f"{COLOR_ORANGE}+b"),
            ("\nKhông gian vặn xoắn, chớp mắt ngàn dặm...\n", None),
            ("⚡ Trận pháp đột ngột hỗn loạn, dòng linh khí phản phệ dữ dội!\n", COLOR_RED),
            ("💥 Truyền Tống Trận Bất Thành!\n", f"{COLOR_RED}+b"),
            ("💸 Linh thạch ổn định trận pháp đã tiêu hao: ", None),
            (f"-{_format_num(fail_cost)} LT\n", COLOR_RED),
            ("📍 Đạo hữu vẫn đứng nguyên tại vị trí cũ, chưa dịch chuyển được.\n", None),
            (f"\n👉 Thử lại: {_cc(self)} truyentong {dest_id}", None),
        ]
        _reply_rich(self, data, userId, threadId, type, parts)
        return
    p["stones"] -= cost
    p["vung"] = dest_id
    _track_kham_pha(p, dest_id)
    _save_player(uid, p)
    loai_vung = dest_region["resource"] if (not dest_region["an_toan"] and dest_region.get("resource")) else "an toàn"
    parts = []
    if type == ThreadType.GROUP:
        uname = self.userName(str(userId)) or str(userId)
        parts.append((uname + "\n", None))
    parts += [
        ("🔄 TRUYỀN TỐNG TRẬN - KHỞI ĐỘNG 🔄\n", f"{COLOR_ORANGE}+b"),
        ("\nKhông gian vặn xoắn, chớp mắt ngàn dặm.\n", None),
        ("📍 Bạn đã đáp xuống: ", None),
        (f"{dest_region['name']}", f"{COLOR_GREEN}+b"),
        (f" ({DAI_LUC_MAP[dest_chau_key]['name']})\n", None),
        ("💸 Đã thanh toán: ", None),
        (f"-{_format_num(cost)} LT", f"{COLOR_RED}+b"),
        (" · Còn lại: ", None),
        (f"{_format_num(p['stones'])} LT\n", COLOR_GREEN),
        ("🎭 Loại vùng: ", None),
        (f"{loai_vung}\n", COLOR_ORANGE if loai_vung != "an toàn" else COLOR_GREEN),
        ("🗺️ Đã xua tan sương mù, khám phá vùng đất mới!\n", COLOR_YELLOW),
        (f"\n👉 Quay lại bản đồ: {_cc(self)} bando", None),
    ]
    _reply_rich(self, data, userId, threadId, type, parts)
THUTHAP_COST            = 15
THUTHAP_DAILY_CAP       = 50
THUTHAP_DANHVONG_GAIN   = 5
THUTHAP_DANGER_CHANCE   = 0.30
THUTHAP_SPAM_WINDOW     = 3
THUTHAP_BLOCK_SECONDS   = 60
NGUYEN_LIEU_ITEMS = [
    {"id": "1",   "name": "Huyết Khí Đan",  "emoji": "🩸",  "desc": "Đan dược thô chứa huyết khí yêu thú, dùng để luyện đan cấp thấp."},
    {"id": "101", "name": "Linh Thạch Thô", "emoji": "💠",  "desc": "Linh thạch chưa tinh luyện, có thể tinh luyện thành Linh Thạch sử dụng được."},
    {"id": "102", "name": "Linh Thảo",      "emoji": "🌿",  "desc": "Cỏ linh khí phổ biến, nguyên liệu luyện đan cấp thấp."},
    {"id": "103", "name": "Khoáng Thạch",   "emoji": "⛏️",  "desc": "Khoáng thạch thô, dùng để rèn luyện pháp bảo."},
    {"id": "107", "name": "Hà Thủ Ô",       "emoji": "🍠",  "desc": "Dược liệu quý bồi bổ khí huyết."},
]
def _nguyenlieu_by_id(item_id):
    for item in NGUYEN_LIEU_ITEMS:
        if item["id"] == item_id:
            return item
    return None
LUYENKHI_PAGE_SIZE     = 3
LUYENKHI_TIER_REALMS   = [0, 2, 4, 6, 9, 12, 15, 18]
LUYENKHI_TIER_LABELS   = ["Sơ Cấp", "Trung Cấp", "Cao Cấp", "Tuyệt Phẩm", "Địa Giai", "Thiên Giai", "Huyền Giai", "Thần Giai"]
LUYENKHI_TIER_SUCCESS  = [0.80, 0.70, 0.60, 0.50, 0.40, 0.30, 0.18, 0.08]
LUYENKHI_TIER_EXPLODE  = [0.10, 0.12, 0.15, 0.20, 0.28, 0.38, 0.50, 0.65]
LUYENKHI_TIER_THELUC   = [10, 15, 20, 25, 30, 40, 50, 60]
LUYENKHI_TIER_MATERIALS = [
    [("lingcao_1", 6), ("chu_qua", 3)],
    [("lingcao_2", 8), ("tuyet_lien_hoa", 5)],
    [("lingcao_3", 10), ("huyet_bo_de", 2)],
    [("huyet_bo_de", 5), ("loot_hbd", 8)],
    [("vay_rong", 3), ("loot_vr", 12), ("loot_thc", 8)],
    [("tu_hon_chau", 3), ("loot_vr", 20), ("loot_thc", 20)],
    [("thien_tinh_thach", 3), ("loot_thc", 30), ("cd_12", 3)],
    [("thien_tinh_thach", 6), ("loot_thc", 45), ("cd_12", 8), ("cd_13", 4)],
]
def _build_luyenkhi_recipes():
    recipes = []
    for idx, realm_id in enumerate(LUYENKHI_TIER_REALMS):
        mult  = REALMS[realm_id]["multiplier"]
        label = LUYENKHI_TIER_LABELS[idx]
        mats  = LUYENKHI_TIER_MATERIALS[idx]
        specs = [
            ("w", f"lk_w{idx}", "⚔️", f"{label} Luyện Khí Kiếm",
             int(30 * mult * 2.2) + 10, int(20 * mult * 0.4) + 2),
            ("a", f"lk_a{idx}", "🛡️", f"{label} Luyện Khí Giáp",
             int(30 * mult * 0.3) + 2,  int(20 * mult * 2.4) + 10),
            ("r", f"lk_r{idx}", "💍", f"{label} Luyện Khí Vòng",
             int(30 * mult * 1.1) + 5,  int(20 * mult * 1.1) + 5),
        ]
        for _tag, rid, emoji, name, atk, df in specs:
            recipes.append({
                "id": rid, "name": name, "emoji": emoji,
                "tier": idx, "realm_id": realm_id,
                "atk_bonus": atk, "def_bonus": df,
                "materials": mats,
                "success": LUYENKHI_TIER_SUCCESS[idx],
                "explode": LUYENKHI_TIER_EXPLODE[idx],
                "the_luc_cost": LUYENKHI_TIER_THELUC[idx],
                "desc": f"Trang bị Luyện Khí độc quyền, +{atk} công +{df} thủ. Chỉ chế được, Shop chính không bán.",
            })
    return recipes
LUYENKHI_RECIPES  = _build_luyenkhi_recipes()
LUYENKHI_GEAR_IDS = {r["id"] for r in LUYENKHI_RECIPES}
def _luyenkhi_by_id(rid):
    for r in LUYENKHI_RECIPES:
        if r["id"] == rid:
            return r
    return None
def _luyenkhi_mat_name(mid):
    it = _item_by_id(mid)
    return (it["emoji"] + " " + it["name"]) if it else mid
def _cmd_luyenkhi(self, data, userId, threadId, type, p, args):
    sub = args[0].lower() if args else ""
    if sub in ("che", "luyen", "craft", "lam", "tuluyen"):
        _luyenkhi_craft(self, data, userId, threadId, type, p, args[1:])
        return
    if sub in ("chitiet", "ct", "info", "xem"):
        _luyenkhi_detail(self, data, userId, threadId, type, p, args[1:])
        return
    page, _rest = _parse_shop_page(args)
    realm_id = p.get("realm", 0)
    dao_key  = p.get("dao")
    tiers = []
    for r in LUYENKHI_RECIPES:
        if not tiers or tiers[-1]["tier"] != r["tier"]:
            tiers.append({"tier": r["tier"], "realm_id": r["realm_id"], "recipes": []})
        tiers[-1]["recipes"].append(r)
    total_pages = max(1, math.ceil(len(tiers) / LUYENKHI_PAGE_SIZE))
    page  = max(1, min(page, total_pages))
    start = (page - 1) * LUYENKHI_PAGE_SIZE
    chunk = tiers[start:start + LUYENKHI_PAGE_SIZE]
    parts = [(f"⚒️ DANH SÁCH CÔNG THỨC LUYỆN KHÍ ⚒️\n{DIV}\n", COLOR_ORANGE)]
    for tier in chunk:
        realm_name = _get_realm(tier["realm_id"], dao_key)["name"]
        parts.append((f"\n— Yêu cầu: {realm_name} —\n", "b"))
        for r in tier["recipes"]:
            unlocked   = realm_id >= r["realm_id"]
            lock       = "" if unlocked else " 🔒"
            name_color = "b" if unlocked else f"{COLOR_RED}+b"
            parts.append((f"  {r['emoji']} {r['id']} · ", None))
            parts.append((f"{r['name']}{lock}\n", name_color))
            parts.append((f"     +{_format_num(r['atk_bonus'])} công / +{_format_num(r['def_bonus'])} thủ\n",
                           COLOR_GREEN if unlocked else None))
            parts.append((f"     ⚡TL {r['the_luc_cost']} · ✅{r['success']*100:.0f}% · 💥{r['explode']*100:.0f}%\n\n", None))
    parts.append((f"  Trang {page}/{total_pages} | Xem trang tiếp: {_cc(self)} luyenkhi [trang]\n", None))
    parts.append((
        f"  📖 Xem nguyên liệu: {_cc(self)} luyenkhi chitiet [ID]\n"
        f"  🔨 Chế tạo: {_cc(self)} luyenkhi che [ID]\n",
        None
    ))
    _reply_colored(self, data, userId, threadId, type, parts)
def _luyenkhi_detail(self, data, userId, threadId, type, p, args):
    if not args:
        body = f"  Cú pháp: {_cc(self)} luyenkhi chitiet [ID]\n  VD: {_cc(self)} luyenkhi chitiet lk_w0"
        self.replyMessageStyle(_msg_box("❌", "LUYỆN KHÍ", body), data, threadId, type, color="r", title="", userId=userId)
        return
    r = _luyenkhi_by_id(args[0].lower())
    if not r:
        body = f"  Không tìm thấy công thức '{args[0]}'!\n  Gõ {_cc(self)} luyenkhi để xem danh sách."
        self.replyMessageStyle(_msg_box("❌", "LUYỆN KHÍ", body), data, threadId, type, color="r", title="", userId=userId)
        return
    realm_name = _get_realm(r["realm_id"], p.get("dao"))["name"]
    unlocked   = p.get("realm", 0) >= r["realm_id"]
    inv = p.get("inventory", {})
    mat_lines = []
    for mid, q in r["materials"]:
        have = inv.get(mid, 0)
        ok   = "✅" if have >= q else "❌"
        mat_lines.append(f"  {_luyenkhi_mat_name(mid)} x{q} (đang có {have}) {ok}")
    body = (
        f"  {r['emoji']} {r['name']}\n\n"
        f"  Yêu cầu cảnh giới: {realm_name}{'' if unlocked else ' 🔒 (chưa đủ)'}\n"
        f"  +{_format_num(r['atk_bonus'])} công / +{_format_num(r['def_bonus'])} thủ\n"
        f"  ⚡ Thể Lực: {r['the_luc_cost']} · ✅ Thành công: {r['success']*100:.0f}% · 💥 Nổ lò: {r['explode']*100:.0f}%\n\n"
        f"  📦 Nguyên liệu cần:\n" + "\n".join(mat_lines) +
        f"\n\n  🔨 Chế ngay: {_cc(self)} luyenkhi che {r['id']}"
    )
    self.replyMessageStyle(_msg_box("⚒️", f"LUYỆN KHÍ · {r['name'].upper()}", body), data, threadId, type, color="or", title="", userId=userId)
def _luyenkhi_craft(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if not args:
        body = f"  Cú pháp: {_cc(self)} luyenkhi che [ID]\n  VD: {_cc(self)} luyenkhi che lk_w0\n  Xem danh sách: {_cc(self)} luyenkhi"
        self.replyMessageStyle(_msg_box("❌", "LUYỆN KHÍ", body), data, threadId, type, color="r", title="", userId=userId)
        return
    r = _luyenkhi_by_id(args[0].lower())
    if not r:
        body = f"  Không tìm thấy công thức '{args[0]}'!\n  Gõ {_cc(self)} luyenkhi để xem danh sách."
        self.replyMessageStyle(_msg_box("❌", "LUYỆN KHÍ", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if p.get("realm", 0) < r["realm_id"]:
        realm_name = _get_realm(r["realm_id"], p.get("dao"))["name"]
        body = f"  Cảnh giới chưa đủ! Cần đạt {realm_name} mới luyện được {r['name']}."
        self.replyMessageStyle(_msg_box("🔒", "LUYỆN KHÍ", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p = _sync_the_luc(p)
    if p.get("the_luc", 0) < r["the_luc_cost"]:
        body = f"  🔋 Thể lực không đủ! Cần {r['the_luc_cost']} TL, ngươi còn {p.get('the_luc',0)}/{BICANH_THELUC_MAX} TL."
        self.replyMessageStyle(_msg_box("❌", "LUYỆN KHÍ", body), data, threadId, type, color="r", title="", userId=userId)
        return
    inv = p.setdefault("inventory", {})
    missing = [(mid, q) for mid, q in r["materials"] if inv.get(mid, 0) < q]
    if missing:
        miss_txt = ", ".join(f"{_luyenkhi_mat_name(mid)} x{q} (đang có {inv.get(mid,0)})" for mid, q in missing)
        body = (
            f"  Thiếu nguyên liệu để luyện {r['name']}!\n"
            f"  📦 Còn thiếu: {miss_txt}\n"
            f"  💡 Nguyên liệu mua ở Shop / nhặt Bí Cảnh / mua Chợ Đen."
        )
        self.replyMessageStyle(_msg_box("❌", "LUYỆN KHÍ", body), data, threadId, type, color="r", title="", userId=userId)
        return
    for mid, q in r["materials"]:
        inv[mid] -= q
        if inv[mid] <= 0:
            del inv[mid]
    p["the_luc"] -= r["the_luc_cost"]
    roll = random.random()
    if roll < r["success"]:
        inv[r["id"]] = inv.get(r["id"], 0) + 1
        _save_player(uid, p)
        body = (
            f"  🎉 Luyện chế THÀNH CÔNG!\n\n"
            f"  {r['emoji']} {r['name']}\n"
            f"  +{_format_num(r['atk_bonus'])} công / +{_format_num(r['def_bonus'])} thủ\n\n"
            f"  🎒 Đã cho vào kho đồ. Trang bị ngay: {_cc(self)} use {r['id']}"
        )
        self.replyMessageStyle(_msg_box("⚒️", "LUYỆN KHÍ THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
    else:
        exploded = roll < r["success"] + r["explode"]
        _save_player(uid, p)
        if exploded:
            body = (
                f"  💥 LÒ LUYỆN PHÁT NỔ! Toàn bộ nguyên liệu tan thành tro bụi, {r['name']} luyện hỏng hoàn toàn.\n"
                f"  Thử lại khi đã gom đủ nguyên liệu nhé, Đạo hữu!"
            )
            self.replyMessageStyle(_msg_box("💥", "LUYỆN KHÍ THẤT BẠI", body), data, threadId, type, color="r", title="", userId=userId)
        else:
            body = (
                f"  😥 Luyện chế thất bại, {r['name']} không thành hình, nguyên liệu đã tiêu hao.\n"
                f"  Gom thêm nguyên liệu rồi thử lại: {_cc(self)} luyenkhi chitiet {r['id']}"
            )
            self.replyMessageStyle(_msg_box("❌", "LUYỆN KHÍ THẤT BẠI", body), data, threadId, type, color="yl", title="", userId=userId)
LUYENDAN_TIER_REALMS   = [0,    2,    4,    6,    9,    12]
LUYENDAN_TIER_LABELS   = ["Sơ Cấp", "Trung Cấp", "Cao Cấp", "Tuyệt Phẩm", "Địa Giai", "Thiên Giai"]
LUYENDAN_TIER_SUCCESS  = [0.85, 0.70, 0.55, 0.40, 0.28, 0.15]
LUYENDAN_TIER_EXPLODE  = [0.03, 0.08, 0.15, 0.22, 0.32, 0.45]
LUYENDAN_TIER_THELUC   = [5,    15,   25,   40,   60,   80]
LUYENDAN_CP_PRICE      = [3000, 15000, 60000, 250000, 900000, 3500000]
LUYENDAN_TIER_MATERIALS = [
    [("chu_qua", 2)],
    [("chu_qua", 4), ("tuyet_lien_hoa", 2)],
    [("tuyet_lien_hoa", 4), ("huyet_bo_de", 2)],
    [("huyet_bo_de", 4), ("loot_hbd", 4)],
    [("vay_rong", 2), ("loot_vr", 4)],
    [("tu_hon_chau", 2), ("loot_thc", 6)],
]
def _build_luyendan_congphap():
    cps = []
    for idx, realm_id in enumerate(LUYENDAN_TIER_REALMS):
        label = LUYENDAN_TIER_LABELS[idx]
        cps.append({
            "id": f"cpld_{idx}", "tier": idx, "realm_id": realm_id,
            "name": f"Đan Đạo Công Pháp ({label})", "emoji": "📜",
            "price": LUYENDAN_CP_PRICE[idx],
            "desc": f"Lĩnh ngộ để có thể luyện chế Đan Dược bậc {label}.",
        })
    return cps
LUYENDAN_CONGPHAP = _build_luyendan_congphap()
def _luyendan_cp_by_id(cid):
    for c in LUYENDAN_CONGPHAP:
        if c["id"] == cid:
            return c
    return None
def _luyendan_cp_hoc(p):
    return set(p.get("luyendan_cp", []))
def _build_luyendan_recipes():
    specs = [
        [("ld_hkd0", "Hồi Khí Đan", "💊", {"qi_instant": 800}),
         ("ld_hhd0", "Hồi Huyết Thảo Đan", "🩸", {"the_luc_instant": 25})],
        [("ld_tld1", "Tụ Linh Đan (Đan Đạo)", "🍃", {"qi_instant": 8000})],
        [("ld_hmd2", "Hộ Mạch Đan (Đan Đạo)", "🛡️", {"dotpha_rate_pct": 20})],
        [("ld_bqd3", "Bế Quan Đan (Đan Đạo)", "☯️", {"bq_bonus_pct": 55})],
        [("ld_pgd4", "Phá Giới Đan Thượng", "🌀", {"dotpha_insight": 4})],
        [("ld_dhs5", "Đại Hồi Sinh Đan", "💗", {"hp_pct_instant": 100, "cure_tu_tran": True})],
    ]
    recipes = []
    for idx, realm_id in enumerate(LUYENDAN_TIER_REALMS):
        mats = LUYENDAN_TIER_MATERIALS[idx]
        for rid, name, emoji, effect in specs[idx]:
            desc_bits = []
            if effect.get("qi_instant"):        desc_bits.append(f"Dùng ngay +{_format_num(effect['qi_instant'])} LK")
            if effect.get("the_luc_instant"):    desc_bits.append(f"Hồi +{effect['the_luc_instant']} Thể Lực")
            if effect.get("bq_bonus_pct"):       desc_bits.append(f"+{effect['bq_bonus_pct']}% hiệu quả Bế Quan kế tiếp")
            if effect.get("dotpha_rate_pct"):    desc_bits.append(f"+{effect['dotpha_rate_pct']}% tỉ lệ đột phá thành công")
            if effect.get("dotpha_insight"):     desc_bits.append(f"Miễn {effect['dotpha_insight']} lượt tẩu hỏa khi đột phá")
            if effect.get("hp_pct_instant"):     desc_bits.append(f"Hồi {effect['hp_pct_instant']}% HP" + (", giải Tử Trận" if effect.get("cure_tu_tran") else ""))
            recipe = {
                "id": rid, "name": name, "emoji": emoji,
                "tier": idx, "realm_id": realm_id, "materials": mats,
                "success": LUYENDAN_TIER_SUCCESS[idx], "explode": LUYENDAN_TIER_EXPLODE[idx],
                "the_luc_cost": LUYENDAN_TIER_THELUC[idx],
                "desc": "Đan tự luyện chế: " + "; ".join(desc_bits) + ".",
            }
            recipe.update(effect)
            recipes.append(recipe)
    return recipes
LUYENDAN_RECIPES = _build_luyendan_recipes()
LUYENDAN_PILL_IDS = {r["id"] for r in LUYENDAN_RECIPES}
def _luyendan_by_id(rid):
    for r in LUYENDAN_RECIPES:
        if r["id"] == rid:
            return r
    return None
def _cmd_luyendan(self, data, userId, threadId, type, p, args):
    sub = args[0].lower() if args else ""
    if sub in ("che", "luyen", "craft", "lam", "ld"):
        _luyendan_craft(self, data, userId, threadId, type, p, args[1:])
        return
    if sub in ("chitiet", "ct", "info", "xem"):
        _luyendan_detail(self, data, userId, threadId, type, p, args[1:])
        return
    if sub in ("hoc", "learn", "linhngo"):
        _luyendan_hoc(self, data, userId, threadId, type, p, args[1:])
        return
    if sub in ("cp", "congphap", "dandao"):
        _luyendan_cp_list(self, data, userId, threadId, type, p)
        return
    page, _rest = _parse_shop_page(args)
    realm_id = p.get("realm", 0)
    dao_key  = p.get("dao")
    hoc_set  = _luyendan_cp_hoc(p)
    tiers = []
    for r in LUYENDAN_RECIPES:
        if not tiers or tiers[-1]["tier"] != r["tier"]:
            tiers.append({"tier": r["tier"], "realm_id": r["realm_id"], "recipes": []})
        tiers[-1]["recipes"].append(r)
    total_pages = max(1, math.ceil(len(tiers) / LUYENKHI_PAGE_SIZE))
    page  = max(1, min(page, total_pages))
    start = (page - 1) * LUYENKHI_PAGE_SIZE
    chunk = tiers[start:start + LUYENKHI_PAGE_SIZE]
    parts = [(f"📜 DANH SÁCH CÔNG THỨC LUYỆN ĐAN 📜\n{DIV}\n", COLOR_ORANGE)]
    for tier in chunk:
        realm_name  = _get_realm(tier["realm_id"], dao_key)["name"]
        cp_learned  = tier["tier"] in hoc_set
        cp_id       = f"cpld_{tier['tier']}"
        cp_lock_txt = "" if cp_learned else f" 🔒 Cần học: {_cc(self)} luyendan hoc {cp_id}"
        parts.append((f"\n— Yêu cầu: {realm_name} —{cp_lock_txt}\n", "b" if cp_learned else f"{COLOR_RED}+b"))
        for r in tier["recipes"]:
            unlocked   = realm_id >= r["realm_id"] and cp_learned
            lock       = "" if unlocked else " 🔒"
            name_color = "b" if unlocked else f"{COLOR_RED}+b"
            parts.append((f"  {r['emoji']} {r['id']} · ", None))
            parts.append((f"{r['name']}{lock}\n", name_color))
            parts.append((f"     {r['desc']}\n", COLOR_GREEN if unlocked else None))
            parts.append((f"     ⚡TL {r['the_luc_cost']} · ✅{r['success']*100:.0f}% · 💥{r['explode']*100:.0f}%\n\n", None))
    parts.append((f"  Trang {page}/{total_pages} | Xem trang tiếp: {_cc(self)} luyendan [trang]\n", None))
    parts.append((
        f"  📜 Xem Công Pháp Đan Đạo: {_cc(self)} luyendan cp\n"
        f"  📖 Xem nguyên liệu: {_cc(self)} luyendan chitiet [ID]\n"
        f"  🔥 Luyện chế: {_cc(self)} luyendan che [ID]\n",
        None
    ))
    _reply_colored(self, data, userId, threadId, type, parts)
def _luyendan_cp_list(self, data, userId, threadId, type, p):
    realm_id = p.get("realm", 0)
    hoc_set  = _luyendan_cp_hoc(p)
    dao_key  = p.get("dao")
    parts = [(f"📜 CÔNG PHÁP ĐAN ĐẠO 📜\n{DIV}\n", COLOR_ORANGE)]
    for c in LUYENDAN_CONGPHAP:
        learned    = c["tier"] in hoc_set
        realm_name = _get_realm(c["realm_id"], dao_key)["name"]
        status     = "✅ Đã lĩnh ngộ" if learned else ("🔒 Cần " + realm_name if realm_id < c["realm_id"] else f"❌ Chưa học ({_format_num(c['price'])} LT)")
        parts.append((f"  {c['emoji']} {c['id']} · {c['name']}\n", "b" if learned else None))
        parts.append((f"     {status}\n\n", COLOR_GREEN if learned else COLOR_YELLOW))
    parts.append((f"  👉 Lĩnh ngộ: {_cc(self)} luyendan hoc [ID]\n", None))
    _reply_colored(self, data, userId, threadId, type, parts)
def _luyendan_hoc(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if not args:
        body = f"  Cú pháp: {_cc(self)} luyendan hoc [ID/bậc]\n  VD: {_cc(self)} luyendan hoc cpld_0\n  Xem danh sách: {_cc(self)} luyendan cp"
        self.replyMessageStyle(_msg_box("❌", "ĐAN ĐẠO CÔNG PHÁP", body), data, threadId, type, color="r", title="", userId=userId)
        return
    key = args[0].lower()
    cid = key if key.startswith("cpld_") else f"cpld_{key}"
    c = _luyendan_cp_by_id(cid)
    if not c:
        body = f"  Không tìm thấy Công Pháp Đan Đạo '{args[0]}'!\n  Gõ {_cc(self)} luyendan cp để xem danh sách."
        self.replyMessageStyle(_msg_box("❌", "ĐAN ĐẠO CÔNG PHÁP", body), data, threadId, type, color="r", title="", userId=userId)
        return
    hoc_set = _luyendan_cp_hoc(p)
    if c["tier"] in hoc_set:
        body = f"  Đạo hữu đã lĩnh ngộ {c['name']} rồi!"
        self.replyMessageStyle(_msg_box("⚠️", "ĐAN ĐẠO CÔNG PHÁP", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    if p.get("realm", 0) < c["realm_id"]:
        realm_name = _get_realm(c["realm_id"], p.get("dao"))["name"]
        body = f"  Cảnh giới chưa đủ! Cần đạt {realm_name} mới lĩnh ngộ được {c['name']}."
        self.replyMessageStyle(_msg_box("🔒", "ĐAN ĐẠO CÔNG PHÁP", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if p.get("stones", 0) < c["price"]:
        body = f"  💰 Hạ Phẩm LT không đủ! Cần {_format_num(c['price'])} LT, ngươi có {_format_num(p.get('stones',0))} LT."
        self.replyMessageStyle(_msg_box("❌", "ĐAN ĐẠO CÔNG PHÁP", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p["stones"] = p.get("stones", 0) - c["price"]
    p.setdefault("luyendan_cp", [])
    if c["tier"] not in p["luyendan_cp"]:
        p["luyendan_cp"].append(c["tier"])
    _save_player(uid, p)
    parts = [
        ("✨ LĨNH NGỘ THÀNH CÔNG ✨\n\n", COLOR_GREEN),
        ("Đạo hữu đã lĩnh ngộ ", None), (c["name"], COLOR_ORANGE), ("!\n", None),
        (f"👉 Giờ có thể luyện chế các loại Đan bậc {LUYENDAN_TIER_LABELS[c['tier']]}: {_cc(self)} luyendan\n", None),
    ]
    _reply_colored(self, data, userId, threadId, type, parts)
def _luyendan_detail(self, data, userId, threadId, type, p, args):
    if not args:
        body = f"  Cú pháp: {_cc(self)} luyendan chitiet [ID]\n  VD: {_cc(self)} luyendan chitiet ld_hkd0"
        self.replyMessageStyle(_msg_box("❌", "LUYỆN ĐAN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    r = _luyendan_by_id(args[0].lower())
    if not r:
        body = f"  Không tìm thấy công thức '{args[0]}'!\n  Gõ {_cc(self)} luyendan để xem danh sách."
        self.replyMessageStyle(_msg_box("❌", "LUYỆN ĐAN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    realm_name = _get_realm(r["realm_id"], p.get("dao"))["name"]
    cp_learned = r["tier"] in _luyendan_cp_hoc(p)
    unlocked   = p.get("realm", 0) >= r["realm_id"] and cp_learned
    inv = p.get("inventory", {})
    mat_lines = []
    for mid, q in r["materials"]:
        have = inv.get(mid, 0)
        ok   = "✅" if have >= q else "❌"
        mat_lines.append(f"  {_luyenkhi_mat_name(mid)} x{q} (đang có {have}) {ok}")
    lock_note = "" if unlocked else (f" 🔒 (chưa đủ cảnh giới)" if p.get("realm",0) < r["realm_id"] else f" 🔒 (chưa học Đan Đạo Công Pháp: {_cc(self)} luyendan hoc cpld_{r['tier']})")
    body = (
        f"  {r['emoji']} {r['name']}\n\n"
        f"  Yêu cầu cảnh giới: {realm_name}{lock_note}\n"
        f"  Hiệu ứng: {r['desc']}\n"
        f"  ⚡ Thể Lực: {r['the_luc_cost']} · ✅ Thành công: {r['success']*100:.0f}% · 💥 Nổ lò: {r['explode']*100:.0f}%\n\n"
        f"  📦 Nguyên liệu cần:\n" + "\n".join(mat_lines) +
        f"\n\n  🔥 Luyện ngay: {_cc(self)} luyendan che {r['id']}"
    )
    self.replyMessageStyle(_msg_box("📜", f"LUYỆN ĐAN · {r['name'].upper()}", body), data, threadId, type, color="or", title="", userId=userId)
def _luyendan_craft(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if not args:
        body = f"  Cú pháp: {_cc(self)} luyendan che [ID]\n  VD: {_cc(self)} luyendan che ld_hkd0\n  Xem danh sách: {_cc(self)} luyendan"
        self.replyMessageStyle(_msg_box("❌", "LUYỆN ĐAN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    r = _luyendan_by_id(args[0].lower())
    if not r:
        body = f"  Không tìm thấy công thức '{args[0]}'!\n  Gõ {_cc(self)} luyendan để xem danh sách."
        self.replyMessageStyle(_msg_box("❌", "LUYỆN ĐAN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if p.get("realm", 0) < r["realm_id"]:
        realm_name = _get_realm(r["realm_id"], p.get("dao"))["name"]
        body = f"  Cảnh giới chưa đủ! Cần đạt {realm_name} mới luyện được {r['name']}."
        self.replyMessageStyle(_msg_box("🔒", "LUYỆN ĐAN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if r["tier"] not in _luyendan_cp_hoc(p):
        body = f"  Đạo hữu chưa lĩnh ngộ Đan Đạo Công Pháp bậc {LUYENDAN_TIER_LABELS[r['tier']]}!\n  Học ngay: {_cc(self)} luyendan hoc cpld_{r['tier']}"
        self.replyMessageStyle(_msg_box("🔒", "LUYỆN ĐAN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p = _sync_the_luc(p)
    if p.get("the_luc", 0) < r["the_luc_cost"]:
        body = f"  🔋 Thể lực không đủ! Cần {r['the_luc_cost']} TL, ngươi còn {p.get('the_luc',0)}/{BICANH_THELUC_MAX} TL."
        self.replyMessageStyle(_msg_box("❌", "LUYỆN ĐAN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    inv = p.setdefault("inventory", {})
    missing = [(mid, q) for mid, q in r["materials"] if inv.get(mid, 0) < q]
    if missing:
        miss_txt = ", ".join(f"{_luyenkhi_mat_name(mid)} x{q} (đang có {inv.get(mid,0)})" for mid, q in missing)
        body = (
            f"  Thiếu nguyên liệu để luyện {r['name']}!\n"
            f"  📦 Còn thiếu: {miss_txt}\n"
            f"  💡 Nguyên liệu mua ở Shop / nhặt Bí Cảnh / mua Chợ Đen."
        )
        self.replyMessageStyle(_msg_box("❌", "LUYỆN ĐAN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    for mid, q in r["materials"]:
        inv[mid] -= q
        if inv[mid] <= 0:
            del inv[mid]
    p["the_luc"] -= r["the_luc_cost"]
    roll = random.random()
    if roll < r["success"]:
        inv[r["id"]] = inv.get(r["id"], 0) + 1
        _save_player(uid, p)
        parts = [
            ("🎉 LUYỆN ĐAN THÀNH CÔNG! 🎉\n\n", COLOR_GREEN),
            (f"{r['emoji']} {r['name']}\n", "b"),
            (f"{r['desc']}\n\n", COLOR_ORANGE),
            (f"🎒 Đã cho vào kho đồ. Dùng ngay: {_cc(self)} use {r['id']}", None),
        ]
        _reply_colored(self, data, userId, threadId, type, parts)
    else:
        exploded = roll < r["success"] + r["explode"]
        _save_player(uid, p)
        if exploded:
            body = (
                f"  💥 LÒ LUYỆN PHÁT NỔ! Toàn bộ nguyên liệu tan thành tro bụi, {r['name']} luyện hỏng hoàn toàn.\n"
                f"  Thử lại khi đã gom đủ nguyên liệu nhé, Đạo hữu!"
            )
            self.replyMessageStyle(_msg_box("💥", "LUYỆN ĐAN THẤT BẠI", body), data, threadId, type, color="r", title="", userId=userId)
        else:
            body = (
                f"  😥 Luyện chế thất bại, {r['name']} không thành hình, nguyên liệu đã tiêu hao.\n"
                f"  Gom thêm nguyên liệu rồi thử lại: {_cc(self)} luyendan chitiet {r['id']}"
            )
            self.replyMessageStyle(_msg_box("❌", "LUYỆN ĐAN THẤT BẠI", body), data, threadId, type, color="yl", title="", userId=userId)
RESOURCE_DROP_TABLE = {
    "Linh Thạch":   [("101", 0.55, (1, 3)), ("102", 0.30, (1, 2)), ("1", 0.15, (1, 1))],
    "Thảo Dược":    [("102", 0.55, (1, 3)), ("107", 0.30, (1, 2)), ("1", 0.15, (1, 1))],
    "Khoáng Thạch": [("103", 0.55, (1, 3)), ("101", 0.30, (1, 2)), ("1", 0.15, (1, 1))],
}
DANH_VONG_TIERS = [
    (0,    "Khách Lạ"),
    (100,  "Quen Mặt"),
    (300,  "Thân Quen"),
    (700,  "Tâm Phúc"),
    (1500, "Truyền Kỳ"),
]
def _danh_vong_tier(dv):
    name = DANH_VONG_TIERS[0][1]
    for threshold, tname in DANH_VONG_TIERS:
        if dv >= threshold:
            name = tname
    return name
MOB_TIER_INFO = {
    1: {"label": "Vô Danh",       "hp_mult": (0.15, 0.30), "atk_mult": (0.01, 0.03), "def_mult": (0.05, 0.12), "reward_mult": 1.0,  "weight": 40},
    2: {"label": "Nguy Hiểm",     "hp_mult": (0.30, 0.55), "atk_mult": (0.03, 0.06), "def_mult": (0.10, 0.20), "reward_mult": 1.8,  "weight": 30},
    3: {"label": "Cường Địch",    "hp_mult": (0.55, 0.90), "atk_mult": (0.06, 0.10), "def_mult": (0.18, 0.30), "reward_mult": 3.0,  "weight": 18},
    4: {"label": "Đầu Lĩnh",      "hp_mult": (0.90, 1.40), "atk_mult": (0.10, 0.16), "def_mult": (0.28, 0.42), "reward_mult": 5.5,  "weight": 9},
    5: {"label": "Đại Yêu",       "hp_mult": (1.40, 2.20), "atk_mult": (0.16, 0.24), "def_mult": (0.40, 0.60), "reward_mult": 10.0, "weight": 3},
}
MOB_POOL_THUTHAP = [
    {"name": "Thổ Phỉ",           "display": "👤 [THỔ PHỈ]",            "tier": 1},
    {"name": "Sơn Tặc",           "display": "👤 [SƠN TẶC]",            "tier": 1},
    {"name": "Hắc Y Nhân",        "display": "🥷 [HẮC Y NHÂN]",         "tier": 1},
    {"name": "Yêu Lang",          "display": "Yêu Lang",                "tier": 1},
    {"name": "Tiên Hạc",          "display": "Tiên Hạc",                "tier": 2},
    {"name": "Dã Nhân",           "display": "👹 [DÃ NHÂN]",            "tier": 2},
    {"name": "Hắc Hùng",          "display": "Hắc Hùng",                "tier": 2},
    {"name": "Ma Vật Rừng Sâu",   "display": "👻 [MA VẬT RỪNG SÂU]",    "tier": 3},
    {"name": "Huyết Lang Vương",  "display": "🐺 [HUYẾT LANG VƯƠNG]",   "tier": 3},
    {"name": "Thi Biến Yêu Tăng", "display": "🧟 [THI BIẾN YÊU TĂNG]",  "tier": 3},
    {"name": "Sơn Trại Đầu Lĩnh", "display": "🗡️ [SƠN TRẠI ĐẦU LĨNH]",  "tier": 4},
    {"name": "Cổ Mộ Âm Tăng",     "display": "☠️ [CỔ MỘ ÂM TĂNG]",      "tier": 4},
    {"name": "Hắc Long Yêu Tu",   "display": "🐉 [HẮC LONG YÊU TU]",    "tier": 5},
    {"name": "Thượng Cổ Ma Ảnh",  "display": "👁️ [THƯỢNG CỔ MA ẢNH]",   "tier": 5},
]
def _thuthap_pick_mob():
    weights = [MOB_TIER_INFO.get(m.get("tier", 1), MOB_TIER_INFO[1])["weight"] for m in MOB_POOL_THUTHAP]
    return random.choices(MOB_POOL_THUTHAP, weights=weights, k=1)[0]
def _thuthap_resolve_combat(p, mob):
    tier      = mob.get("tier", 1)
    tier_info = MOB_TIER_INFO.get(tier, MOB_TIER_INFO[1])
    hp_max, atk, def_, *_rest = _derive_stats(p)
    hp_max = int(hp_max)
    p_hp   = _hp_current(p)
    mob_hp  = max(1, int(hp_max * random.uniform(*tier_info["hp_mult"])))
    mob_atk = max(1, int(atk * random.uniform(*tier_info["atk_mult"])))
    mob_def = max(0, int(def_ * random.uniform(*tier_info["def_mult"])))
    total_dealt = 0
    total_taken = 0
    hiep_lines  = []
    hiep = 0
    while mob_hp > 0 and p_hp > 0 and hiep < 5:
        hiep += 1
        crit = random.random() < 0.55
        dmg  = max(1, int(atk * random.uniform(1.5, 3.0)) - int(mob_def * 0.3))
        heal = int(dmg * random.uniform(0.4, 0.7))
        mob_hp = max(0, mob_hp - dmg)
        p_hp   = min(hp_max, p_hp + heal)
        total_dealt += dmg
        tag = "⚡ [CHÍ MẠNG] " if crit else "🔹 "
        hiep_lines.append(
            f"\n  --- Hiệp {hiep} ---\n"
            f"  {tag}{p['name']} -> {mob['display']}:\n"
            f"  {_format_num(dmg)} ⚡ (Hút máu: +{_format_num(heal)} HP)"
        )
        if mob_hp <= 0:
            break
        if random.random() < _dodge_chance(p):
            hiep_lines.append(f"\n  🌀 {p['name']} né đòn phản công của {mob['display']}!")
            continue
        mdmg = max(0, int(mob_atk * random.uniform(0.8, 1.2)) - int(def_ * 0.3))
        p_hp = max(0, p_hp - mdmg)
        total_taken += mdmg
        hiep_lines.append(f"\n  🔸 {mob['display']} phản đòn: {_format_num(mdmg)} sát thương lên {p['name']}")
    win = mob_hp <= 0
    p["hp_current"] = p_hp
    if p_hp <= 0:
        p["tu_tran"] = True
    summary = (
        f"\n\n  📜 [KẾT QUẢ SAU {hiep} HIỆP]\n"
        f"  👊 {p['name']}: Còn {_format_num(p_hp)} HP | Tổng sát thương gây ra: {_format_num(total_dealt)}\n"
        f"  🛡️ {mob['display']}: Còn {_format_num(mob_hp)} HP | Tổng sát thương gây ra: {_format_num(total_taken)}\n"
    )
    exp_gain = 0
    lt_gain  = 0
    if win:
        realm_id = p.get("realm", 0)
        rmult    = tier_info["reward_mult"]
        exp_gain = int((500 + realm_id * 150 * random.uniform(0.8, 1.2)) * rmult * QI_EARN_MULT)
        lt_gain  = int((50 + realm_id * 15 * random.uniform(0.8, 1.2)) * rmult)
        summary += (
            f"\n  🏆 {p['name']} CHIẾN THẮNG!\n"
            f"  ℹ️ Lý do: Đánh bại đối thủ hoàn toàn (đối thủ cạn kiệt sinh lực)!\n\n"
            f"  🏆 CHIẾN THẮNG: Đạo hữu đã đánh bại {mob['name']}!\n"
            f"  ✨ Nhận được: +{_format_vn(exp_gain)} EXP, +{_format_vn(lt_gain)} LT."
        )
    else:
        summary += (
            f"\n  💀 {p['name']} không cầm cự nổi, đành phải rút lui trong tơi tả...\n"
            f"  (Không nhận thêm EXP/LT thưởng, nhưng vẫn có thể tiếp tục thu thập.)"
        )
    body = (
        f"  📍 Đạo hữu bất ngờ bị {mob['display']} [Tầng: {tier_info['label']}] chặn đường tấn công!\n\n"
        f"  ⚔️ QUYẾT CHIẾN: {p['name']} vs {mob['display']}\n  ⚔️\n"
        + "".join(hiep_lines) + summary
    )
    return win, body, exp_gain, lt_gain
def _cmd_thuthap(self, data, userId, threadId, type, p):
    uid = str(userId)
    now = int(time.time())
    if now < p.get("thuthap_block_until", 0):
        remain = p["thuthap_block_until"] - now
        body = f"  🚫 Đạo hữu đang bị chặn tương tác thu thập do spam lệnh quá nhanh!\n  Còn {remain}s nữa."
        self.replyMessageStyle(_msg_box("🚫", "BỊ CHẶN TƯƠNG TÁC", body), data, threadId, type, color="r", title="", userId=userId)
        return
    warn_body = None
    last = p.get("last_thuthap", 0)
    if now - last < THUTHAP_SPAM_WINDOW:
        strikes = p.get("thuthap_spam_strikes", 0) + 1
        if strikes >= 2:
            p["thuthap_block_until"]  = now + THUTHAP_BLOCK_SECONDS
            p["thuthap_spam_strikes"] = 0
            p["last_thuthap"]         = now
            _save_player(uid, p)
            body = f"  🚫 Đạo hữu thao tác quá nhanh liên tục, bị chặn tương tác thu thập trong {THUTHAP_BLOCK_SECONDS}s!"
            self.replyMessageStyle(_msg_box("🚫", "BỊ CHẶN TƯƠNG TÁC", body), data, threadId, type, color="r", title="", userId=userId)
            return
        p["thuthap_spam_strikes"] = strikes
        warn_body = (
            f"  Cảnh báo {p['name']} ({strikes}/2)!\n"
            f"  Bạn đang spam lệnh \"{_cc(self)} thuthap\" quá nhanh. Nếu tiếp tục sẽ bị chặn tương tác."
        )
    else:
        p["thuthap_spam_strikes"] = 0
    p["last_thuthap"] = now
    vung_id = _player_vung_id(p)
    _chau_key, region = _vung_lookup(vung_id)
    if not region or region.get("an_toan") or not region.get("resource"):
        _save_player(uid, p)
        body = (
            f"  ⚠️ Nơi đây không có tài nguyên để thu thập!\n\n"
            f"  👉 Dùng {_cc(self)} bando để xem các Khu Vực Dã Ngoại có tài nguyên.\n"
            f"  👣 Rồi {_cc(self)} dichuyen [ID vùng] để di chuyển tới đó."
        )
        self.replyMessageStyle(_msg_box("⚠️", "THU THẬP", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    p = _sync_the_luc(p)
    if p.get("the_luc", BICANH_THELUC_MAX) < THUTHAP_COST:
        _save_player(uid, p)
        body = f"  🔋 Thể lực không đủ! Cần {THUTHAP_COST} TL, ngươi còn {p.get('the_luc',0)}/{BICANH_THELUC_MAX} TL."
        self.replyMessageStyle(_msg_box("🔋", "THU THẬP", body), data, threadId, type, color="r", title="", userId=userId)
        return
    today = now // 86400
    if p.get("thuthap_day") != today:
        p["thuthap_day"]   = today
        p["thuthap_count"] = 0
    if p.get("thuthap_count", 0) >= THUTHAP_DAILY_CAP:
        _save_player(uid, p)
        body = f"  ⛏️ Đã đạt sản lượng thu thập tối đa hôm nay ({THUTHAP_DAILY_CAP}/{THUTHAP_DAILY_CAP})!\n  Hãy quay lại vào ngày mai."
        self.replyMessageStyle(_msg_box("⛏️", "THU THẬP", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    encounter_body = None
    if random.random() < THUTHAP_DANGER_CHANCE:
        mob = _thuthap_pick_mob()
        win, encounter_body, exp_gain, lt_gain = _thuthap_resolve_combat(p, mob)
        if win:
            p["qi"]       = p.get("qi", 0) + exp_gain
            p["qi_total"] = p.get("qi_total", 0) + exp_gain
            p["stones"]   = p.get("stones", 0) + lt_gain
    pool = RESOURCE_DROP_TABLE.get(region["resource"], [])
    roll, acc, chosen = random.random(), 0.0, (pool[-1] if pool else None)
    for item_id, chance, qty_range in pool:
        acc += chance
        if roll < acc:
            chosen = (item_id, chance, qty_range)
            break
    item_id, _c, qty_range = chosen
    qty  = random.randint(*qty_range)
    item = _nguyenlieu_by_id(item_id)
    p.setdefault("inventory", {})
    p["inventory"][item_id] = p["inventory"].get(item_id, 0) + qty
    p["the_luc"]       = p.get("the_luc", BICANH_THELUC_MAX) - THUTHAP_COST
    p["thuthap_count"] = p.get("thuthap_count", 0) + 1
    p["danh_vong"]     = p.get("danh_vong", 0) + THUTHAP_DANHVONG_GAIN
    _save_player(uid, p)
    if warn_body:
        self.replyMessageStyle(_msg_box("⚠️", f"CẢNH BÁO {p['name'].upper()}", warn_body), data, threadId, type, color="yl", title="", userId=userId)
    if encounter_body:
        self.replyMessageStyle(_msg_box("⚠️", "NGUY HIỂM LUÔN RÌNH RẬP", encounter_body), data, threadId, type, color="or", title="", userId=userId)
    tier = _danh_vong_tier(p["danh_vong"])
    body = (
        f"  📍 Tại: {region['name']}\n"
        f"  🎁 Nhận được: {qty}x {item['name']}\n"
        f"  🔋 Tiêu tốn: -{THUTHAP_COST} Thể lực.\n"
        f"  ⛏️ Sản lượng hôm nay: {p['thuthap_count']}/{THUTHAP_DAILY_CAP}\n"
        f"  ⭐ Danh vọng: +{THUTHAP_DANHVONG_GAIN} (★ {tier})\n"
        f"  ⚖️ Thuế lãnh địa: Miễn phí (Thiên đạo ban ân)"
    )
    self.replyMessageStyle(_msg_box("⛏️", "THU THẬP THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
CHODEN_DURATION_MINUTES     = 60
CHODEN_TINBAO_COST          = 1_000_000
CHODEN_REQUIRED_DV_TIER_IDX = 2
CHODEN_STOCK_MIN            = 1
CHODEN_STOCK_MAX            = 3
CHODEN_SHOP_ITEMS = [
    {"id": "cd_1", "name": "Phá Giới Đan (Hàng Lậu)",   "emoji": "💊", "price": 3_000_000,
     "dotpha_insight": 2,   "desc": "Đan dược trộm từ Đan Các, miễn 2 lượt tẩu hỏa khi tự động đột phá."},
    {"id": "cd_2", "name": "Huyết Long Tinh Hoa",        "emoji": "🩸", "price": 8_000_000,
     "qi_instant": 50000,   "desc": "Tinh huyết yêu thú thượng cổ, dùng ngay +50.000 Linh Khí."},
    {"id": "cd_3", "name": "Hắc Thị Lệnh Bài",           "emoji": "🎫", "price": 15_000_000,
     "bicanh_bonus_pct": 300, "desc": "Lệnh bài thông hành bí mật, +300% hiệu ứng Bí Cảnh kế tiếp."},
    {"id": "cd_4", "name": "Cổ Đồng Khoáng Thạch",       "emoji": "⚱️", "price": 12_000_000,
     "mine_bonus_pct": 80,  "desc": "Khoáng thạch cổ xưa hiếm có, +80% Linh Thạch Khai Thác kế tiếp."},
    {"id": "cd_5", "name": "Thiên Cơ Bí Lục (Tàn Trang)","emoji": "📜", "price": 25_000_000,
     "exp_rate_pct": 150, "exp_rate_minutes": 30, "desc": "Trang sách rách từ bí tịch thất truyền, +150% EXP Rate trong 30 phút."},
    {"id": "cd_6", "name": "U Minh Hộ Thân Phù",         "emoji": "🔯", "price": 20_000_000,
     "the_luc_instant": 800, "desc": "Phù chú hắc ám trấn thân, dùng ngay hồi +800 Thể Lực."},
    {"id": "cd_7", "name": "Thái Cổ Thú Quyết (Hàng Lậu)", "emoji": "🌌", "price": 120_000_000,
     "grant_pet_tier": 3, "desc": "Trộm từ Thú Vực cấm địa — dùng ngay, trực tiếp thu phục 1 Thái Cổ Thần Thú ngẫu nhiên (không cần săn bắt)."},
    {"id": "cd_8", "name": "Vô Danh Thần Khí",            "emoji": "🗡️", "price": 60_000_000,
     "atk_bonus": 6000, "def_bonus": 1200, "ma_dao": True, "ma_dao_risk": 0.25,
     "active_skill": {"name": "Ám Sát Chi Đạo", "counter_chance": 0.35, "hurt_mult": 1.75,
                       "desc": "35% cơ hội cưỡng thắng khi thua cảnh giới, nhưng chịu trọng thương gấp 1.75x"},
     "desc": "Thần khí vô chủ trộm từ mộ cổ, không rõ lai lịch. +6000 công +1200 thủ. Shop chính không bán. ⚠️ Hàng Ma Đạo: 25% dính Ma Khí khi trang bị."},
    {"id": "cd_9", "name": "Huyền Ảnh Mũ",                "emoji": "🎩", "price": 35_000_000,
     "atk_bonus": 400, "def_bonus": 1800, "ma_dao": True, "ma_dao_risk": 0.20,
     "desc": "Mũ trận pháp lấy trộm từ Tông Môn ẩn thế, +400 công +1800 thủ. Shop chính không bán. ⚠️ Hàng Ma Đạo: 20% dính Ma Khí khi trang bị."},
    {"id": "cd_10", "name": "Quỷ Vực Găng",               "emoji": "🖤", "price": 30_000_000,
     "atk_bonus": 900, "def_bonus": 150, "ma_dao": True, "ma_dao_risk": 0.20,
     "desc": "Găng tay luyện từ Quỷ Vực, +900 công +150 thủ. Shop chính không bán. ⚠️ Hàng Ma Đạo: 20% dính Ma Khí khi trang bị."},
    {"id": "cd_11", "name": "U Minh Hài",                 "emoji": "🥾", "price": 30_000_000,
     "atk_bonus": 150, "def_bonus": 900, "ma_dao": True, "ma_dao_risk": 0.20,
     "desc": "Giày trận vong hồn dẫn lối, +150 công +900 thủ. Shop chính không bán. ⚠️ Hàng Ma Đạo: 20% dính Ma Khí khi trang bị."},
    {"id": "cd_12", "name": "Tinh Thiết Vẫn Thạch",       "emoji": "☄️", "price": 40_000_000,
     "desc": "Mảnh vẫn thạch rơi từ Thiên Ngoại, chứa Tinh Thiết cực phẩm. Nguyên liệu Luyện Khí tier cao, Shop chính không bán."},
    {"id": "cd_13", "name": "Hắc Diệu Ma Tinh",           "emoji": "🖤", "price": 100_000_000,
     "desc": "Tinh hoa Ma Khí kết tinh ngàn năm, cực hiếm. Nguyên liệu Luyện Khí tier cao nhất, Shop chính không bán."},
]
CHODEN_GEAR_IDS = {"cd_8", "cd_9", "cd_10", "cd_11"}
def _cd_item_by_id(item_id):
    for item in CHODEN_SHOP_ITEMS:
        if item["id"] == item_id:
            return item
    return None
def _path_choden():
    os.makedirs(DATA_DIR, exist_ok=True)
    return f"{DATA_DIR}/cho_den.json"
def _load_choden():
    try:
        with open(_path_choden(), "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None
def _save_choden(m):
    with open(_path_choden(), "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=2)
def _generate_choden():
    all_regions = []
    for chau_key, chau in DAI_LUC_MAP.items():
        for vid in chau["regions"]:
            all_regions.append((chau_key, vid))
    chau_key, vid = random.choice(all_regions)
    return {
        "spawn_time": time.time(),
        "chau_key":   chau_key,
        "vung_id":    vid,
        "revealed":   [],
        "stock":      {item["id"]: random.randint(CHODEN_STOCK_MIN, CHODEN_STOCK_MAX) for item in CHODEN_SHOP_ITEMS},
    }
def _choden_expired(m):
    return (time.time() - m.get("spawn_time", 0)) >= CHODEN_DURATION_MINUTES * 60
def _get_choden():
    m = _load_choden()
    if not m or _choden_expired(m):
        m = _generate_choden()
        _save_choden(m)
    return m
def _choden_remaining_minutes(m):
    elapsed = time.time() - m.get("spawn_time", 0)
    remain  = CHODEN_DURATION_MINUTES * 60 - elapsed
    return max(0, int(remain // 60))
def _danh_vong_tier_idx(dv):
    idx = 0
    for i, (threshold, _tname) in enumerate(DANH_VONG_TIERS):
        if dv >= threshold:
            idx = i
    return idx
def _cmd_tinbao(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    sub = args[0].lower() if args else ""
    if sub in ("choden", "cd"):
        m = _get_choden()
        chau   = DAI_LUC_MAP[m["chau_key"]]
        region = chau["regions"][m["vung_id"]]
        if uid in m["revealed"]:
            body = (
                f"  Đạo hữu đã mua tin của phiên chợ này rồi!\n\n"
                f"  📍 Bọn buôn lậu đang tụ tập tại {region['name']} [{m['vung_id']}] thuộc {chau['name']}!\n"
                f"  ⏳ Thời gian hoạt động còn lại: {_choden_remaining_minutes(m)} phút."
            )
            self.replyMessageStyle(_msg_box("📜", "MẬT TỊCH THIÊN TIÊU CÁC", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        if p.get("stones", 0) < CHODEN_TINBAO_COST:
            body = f"  💰 Hạ Phẩm Linh Thạch không đủ! Cần {_format_num(CHODEN_TINBAO_COST)} LT, ngươi có {_format_num(p.get('stones',0))} LT."
            self.replyMessageStyle(_msg_box("❌", "MẬT TỊCH THIÊN TIÊU CÁC", body), data, threadId, type, color="r", title="", userId=userId)
            return
        p["stones"] -= CHODEN_TINBAO_COST
        _save_player(uid, p)
        m = _get_choden()
        if uid not in m["revealed"]:
            m["revealed"].append(uid)
            _save_choden(m)
        body = (
            f"  💸 Đã thanh toán: -{_format_num(CHODEN_TINBAO_COST)} LT.\n\n"
            f"  Khoác áo tàng hình, mật thám rỉ tai đạo hữu:\n"
            f"  \"Bọn buôn lậu đang tụ tập tại {region['name']} [{m['vung_id']}] thuộc {chau['name']}! Nhanh chân lên, bọn chúng sắp rút rồi!\""
        )
        self.replyMessageStyle(_msg_box("📜", "MẬT TỊCH THIÊN TIÊU CÁC", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    if sub in ("thuongnhan", "tn", "khobau", "kb"):
        body = "  🔒 Tính năng đang được Thiên Đạo bí mật hoàn thiện, sẽ ra mắt trong thời gian tới!"
        self.replyMessageStyle(_msg_box("🔒", "SẮP RA MẮT", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    body = (
        f"  Cú pháp: {_cc(self)} tinbao [choden/thuongnhan/khobau]\n\n"
        f"  👉 {_cc(self)} tinbao choden ({_format_num(CHODEN_TINBAO_COST)} LT): Biết vị trí Chợ Đen.\n"
        f"  🔒 {_cc(self)} tinbao thuongnhan (500.000 LT): Sắp ra mắt.\n"
        f"  🔒 {_cc(self)} tinbao khobau (2.000.000 LT): Sắp ra mắt."
    )
    self.replyMessageStyle(_msg_box("💎", "THIÊN TIÊU CÁC", body), data, threadId, type, color="gr", title="", userId=userId)
def _cmd_choden(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    sub = args[0].lower() if args else ""
    if sub in ("buy", "mua"):
        _cmd_choden_buy(self, data, userId, threadId, type, p, args[1:])
        return
    m      = _get_choden()
    remain = _choden_remaining_minutes(m)
    if uid not in m["revealed"]:
        body = (
            f"  🕵️ Bọn buôn lậu đang hoạt động bí mật ở một Lục địa nào đó...\n"
            f"  ⏳ Thời gian hoạt động còn lại: {remain} phút.\n\n"
            f"  👉 Hãy dùng lệnh {_cc(self)} tinbao choden ({_format_num(CHODEN_TINBAO_COST)} LT) để mua Trích Tinh Đồ định vị chỗ bọn chúng đang nấp!"
        )
        self.replyMessageStyle(_msg_box("⚫", "CHỢ ĐEN VẠN GIỚI", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    chau   = DAI_LUC_MAP[m["chau_key"]]
    region = chau["regions"][m["vung_id"]]
    cur_id = _player_vung_id(p)
    if cur_id != m["vung_id"]:
        body = (
            f"  📍 Bọn buôn lậu đang tụ tập tại {region['name']} [{m['vung_id']}] thuộc {chau['name']}!\n"
            f"  ⏳ Thời gian hoạt động còn lại: {remain} phút.\n\n"
            f"  👣 {_cc(self)} dichuyen {m['vung_id']} hoặc 💫 {_cc(self)} truyentong {m['vung_id']} để tới đó."
        )
        self.replyMessageStyle(_msg_box("⚫", "CHỢ ĐEN VẠN GIỚI", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    cur_tier_idx = _danh_vong_tier_idx(p.get("danh_vong", 0))
    if cur_tier_idx < CHODEN_REQUIRED_DV_TIER_IDX:
        cur_tier_name = _danh_vong_tier(p.get("danh_vong", 0))
        req_tier_name = DANH_VONG_TIERS[CHODEN_REQUIRED_DV_TIER_IDX][1]
        body = (
            f"  Tên gác cổng Chợ Đen hất hàm: \"Kẻ lạ mặt như ngươi không có tư cách vào đây! "
            f"Hãy tích lũy thêm Danh Vọng tại vùng {m['vung_id']} (Cần Cấp {CHODEN_REQUIRED_DV_TIER_IDX}) rồi quay lại.\"\n\n"
            f"  ⭐ Danh Vọng hiện tại: {cur_tier_name} · Cần đạt: {req_tier_name}\n"
            f"  👉 Gõ {_cc(self)} thuthap tại vùng dã ngoại để tích Danh Vọng."
        )
        self.replyMessageStyle(_msg_box("🚫", "BỊ CHẶN LẠI!", body), data, threadId, type, color="r", title="", userId=userId)
        return
    parts = [
        ("⚫ CHỢ ĐEN VẠN GIỚI ⚫\n", "b"),
        (f"  📍 Tại: {region['name']} [{m['vung_id']}] · ⏳ Còn lại: {remain} phút\n\n", None),
    ]
    for item in CHODEN_SHOP_ITEMS:
        left   = m["stock"].get(item["id"], 0)
        status = f"còn {left}" if left > 0 else "HẾT HÀNG"
        parts.append((f"  {item['emoji']} {item['name']} - ", None))
        parts.append((f"{_format_num(item['price'])} LT", COLOR_ORANGE))
        parts.append((f" (ID: {item['id']})", "b"))
        parts.append((f" · {status}\n     📖 {item['desc']}\n\n", None))
    parts.append((f"  👉 {_cc(self)} choden buy [ID] [SL]: mua hàng", None))
    _reply_rich(self, data, userId, threadId, type, parts, big=True)
def _cmd_choden_buy(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if not args:
        body = f"  Cú pháp: {_cc(self)} choden buy [ID] [SL]\n  VD: {_cc(self)} choden buy cd_1 2"
        self.replyMessageStyle(_msg_box("❌", "CHỢ ĐEN VẠN GIỚI", body), data, threadId, type, color="r", title="", userId=userId)
        return
    item_key = args[0].lower()
    qty = 1
    if len(args) >= 2 and args[1].isdigit():
        qty = max(1, int(args[1]))
    item = _cd_item_by_id(item_key)
    if not item:
        body = f"  Không tìm thấy vật phẩm '{args[0]}' trong Chợ Đen!\n  Gõ {_cc(self)} choden để xem sạp hàng."
        self.replyMessageStyle(_msg_box("❌", "CHỢ ĐEN VẠN GIỚI", body), data, threadId, type, color="r", title="", userId=userId)
        return
    m = _get_choden()
    if uid not in m["revealed"] or _player_vung_id(p) != m["vung_id"]:
        body = f"  Đạo hữu không có mặt tại Chợ Đen! Gõ {_cc(self)} choden để xem tình trạng."
        self.replyMessageStyle(_msg_box("❌", "CHỢ ĐEN VẠN GIỚI", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if _danh_vong_tier_idx(p.get("danh_vong", 0)) < CHODEN_REQUIRED_DV_TIER_IDX:
        body = "  🚫 Ngươi chưa đủ Danh Vọng để giao dịch tại đây!"
        self.replyMessageStyle(_msg_box("⛔", "CHỢ ĐEN VẠN GIỚI", body), data, threadId, type, color="r", title="", userId=userId)
        return
    left = m["stock"].get(item["id"], 0)
    if left <= 0:
        body = f"  {item['emoji']} {item['name']} đã HẾT HÀNG ở phiên chợ này!"
        self.replyMessageStyle(_msg_box("❌", "CHỢ ĐEN VẠN GIỚI", body), data, threadId, type, color="r", title="", userId=userId)
        return
    qty = min(qty, left)
    total_price = item["price"] * qty
    if p.get("stones", 0) < total_price:
        body = f"  💰 Hạ Phẩm Linh Thạch không đủ!\n  Giá: {_format_num(total_price)} LT · Bạn có: {_format_num(p.get('stones',0))} LT"
        self.replyMessageStyle(_msg_box("❌", "CHỢ ĐEN VẠN GIỚI", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p["stones"] -= total_price
    pet_lines = []
    if item.get("grant_pet_tier"):
        tier = item["grant_pet_tier"]
        p.setdefault("pets", {})
        for _ in range(qty):
            template = random.choice(PET_POOL[tier])
            seq = p.get("pet_seq", 0) + 1
            p["pet_seq"] = seq
            pet_id = str(seq)
            p["pets"][pet_id] = {
                "name": template["name"], "emoji": template["emoji"], "tier": tier,
                "level": 1, "exp": 0, "rate": template["rate"], "gear": None,
            }
            pet_lines.append(f"  ✨ {template['emoji']} {template['name']} ({PET_TIER_LABEL[tier]})")
    else:
        p.setdefault("inventory", {})[item["id"]] = p["inventory"].get(item["id"], 0) + qty
    _save_player(uid, p)
    m["stock"][item["id"]] = left - qty
    _save_choden(m)
    extra = ""
    if pet_lines:
        extra = "\n\n  🐾 Thu phục ngay:\n" + "\n".join(pet_lines) + f"\n  📜 Xem chuồng: {_cc(self)} pet list"
    body = (
        f"  Đạo hữu đã mua thành công {qty}x {item['emoji']} {item['name']}!\n"
        f"  💰 Đã tốn: {_format_num(total_price)} LT · Còn lại: {_format_num(p['stones'])} LT"
        + (f"\n  🎒 Dùng {_cc(self)} use để sử dụng vật phẩm." if not pet_lines else "")
        + extra
    )
    self.replyMessageStyle(_msg_box("🛒", "GIAO DỊCH THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
VIP_FEATURES = [
    {"cmd": "phithang",  "emoji": "✨", "name": "Độ Kiếp Phi Thăng",
     "desc": f"Tu đến đỉnh phong Vĩnh Hằng Chí Tôn, reset về Phàm Nhân, nhận buff ATK/DEF/HP vĩnh viễn cộng dồn. Dùng ngay: {{cc}} phithang",
     "ready": True},
    {"cmd": "phude",     "emoji": "🏡", "name": "Mảnh Đất Riêng (AFK)",
     "desc": f"{{cc}} phude mua — kiến tạo đất, tự sinh Cực Phẩm LT, đóng thuế hàng tuần. 7 cấp, cấp 7 tối cao được đặt tên riêng.",
     "ready": True},
    {"cmd": "thanhon",   "emoji": "🔮", "name": "Thần Hồn Diện Cảnh",
     "desc": f"Tu luyện Thần Hồn (10 Cấp), tăng Sát/Kháng Thần Hồn và chỉ số Đạo Lộ. Nguyên liệu: Tinh Thể Sát Ý ({{cc}} buy tinh_the_sat_y). Dùng ngay: {{cc}} thanhon",
     "ready": True},
    {"cmd": "vongquay",  "emoji": "🎰", "name": "Vòng Quay Vạn Giới",
     "desc": f"Quay bằng Cực Phẩm LT (1 viên/lượt): đa số ra Linh Khí/Hạ Phẩm LT/vật phẩm thường, hiếm mới ra đồ xịn hoặc 1 viên Cực Phẩm LT. 100 điểm nổ Đại Jackpot. Dùng ngay: {{cc}} vongquay [số lượt]",
     "ready": True},
    {"cmd": "tranphap",  "emoji": "💎", "name": "Khảm Ngọc (Trận Pháp)",
     "desc": f"Khảm ngọc Vũ Khí/Giáp, ghép đúng loại kích hoạt Trận Pháp bí mật. Dùng ngay: {{cc}} tranphap",
     "ready": True},
    {"cmd": "bmpb",      "emoji": "🔥", "name": "Bản Mệnh Pháp Bảo",
     "desc": f"Nuôi dưỡng Pháp Bảo bản mệnh. Cần đạt tối thiểu {{realm}} mới ngưng tụ được. Dùng ngay: {{cc}} bmpb help",
     "ready": True},
    {"cmd": "luyenkhi",  "emoji": "⚒️", "name": "Luyện Khí (Chế Tạo Trang Bị)",
     "desc": f"Chế Thần Trang độc quyền theo cảnh giới, nguyên liệu mua Shop/nhặt Bí Cảnh/mua Chợ Đen. Dùng ngay: {{cc}} luyenkhi",
     "ready": True},
    {"cmd": "luyendan",  "emoji": "💊", "name": "Luyện Đan (Chế Tạo Tiên Đan)",
     "desc": f"Học Đan Đạo Công Pháp theo bậc rồi luyện chế Tiên Đan cao cấp. Dùng ngay: {{cc}} luyendan",
     "ready": True},
    {"cmd": "luanhoi",   "emoji": "🔄", "name": "Luân Hồi Thiên Phú",
     "desc": f"Dùng Linh Thạch nâng cấp vĩnh viễn 7 Thiên Phú ATK/DEF/HP/SPD/EXP/LUCK/CRIT. Dùng ngay: {{cc}} luanhoi",
     "ready": True},
    {"cmd": "km",        "emoji": "🌀", "name": "Kinh Mạch",
     "desc": f"Khai thông 8 mạch Kinh Mạch, bức phá giới hạn thân thể để nhận vô vàn chỉ số sức mạnh. Dùng ngay: {{cc}} km info",
     "ready": True},
    {"cmd": "tt",        "emoji": "🩸", "name": "Huyết Mạch",
     "desc": f"Thiên phú Huyết Mạch riêng theo Đạo, an bài ngẫu nhiên khi nhập Đạo. Xem ngay: {{cc}} tt (hồ sơ) · Đổi dòng: {{cc}} buy ngoc_10",
     "ready": True},
    {"cmd": "tt", "cmd2": "buy dan_doi_the_chat", "emoji": "🧬", "name": "Thể Chất",
     "desc": f"Thể chất bẩm sinh, ngẫu nhiên khi mới nhập môn. Xem ngay: {{cc}} tt (hồ sơ) · Đổi thể chất: {{cc}} buy dan_doi_the_chat",
     "ready": True},
    {"cmd": "dihoa",     "emoji": "🔥", "name": "Dị Hỏa",
     "desc": f"Săn & nâng cấp Dị Hỏa qua {{cc}} shop dihoa. Dùng ngay: {{cc}} dihoa xem (còn: trangbi/nangcap/top, {{cc}} wiki dihoa)",
     "ready": True},
]
PHU_DE_TIERS = [
    {"level": 1, "name": "Túp Lều Tranh",      "cost": 50,   "currency": "stones_mid",  "tax": 0,  "yield_hr": 1,  "cap_hr": 6},
    {"level": 2, "name": "Tiểu Trang Viện",    "cost": 30,   "currency": "stones_high", "tax": 1,  "yield_hr": 2,  "cap_hr": 8},
    {"level": 3, "name": "Bao La Linh Cốc",    "cost": 100,  "currency": "stones_high", "tax": 1,  "yield_hr": 3,  "cap_hr": 12},
    {"level": 4, "name": "Chân Tiên Phủ",      "cost": 300,  "currency": "stones_high", "tax": 3,  "yield_hr": 5,  "cap_hr": 16},
    {"level": 5, "name": "Vạn Cổ Đạo Tràng",   "cost": 800,  "currency": "stones_high", "tax": 5,  "yield_hr": 8,  "cap_hr": 20},
    {"level": 6, "name": "Cửu Thiên Tiên Phủ", "cost": 2000, "currency": "stones_high", "tax": 8,  "yield_hr": 12, "cap_hr": 24},
    {"level": 7, "name": "Vĩnh Hằng Đế Cung",  "cost": 5000, "currency": "stones_high", "tax": 12, "yield_hr": 18, "cap_hr": 24},
]
PHU_DE_TAX_PERIOD = 7 * 86400
def _phude_state(p):
    st = p.get("phude")
    if not st:
        st = {"level": 0, "name": None, "last_harvest": 0, "tax_due": 0}
        p["phude"] = st
    return st
def _fmt_dur(secs):
    secs = max(0, int(secs))
    h, r = divmod(secs, 3600)
    m, s = divmod(r, 60)
    return f"{h}h {m}p {s}s"
def _cmd_phude(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    st = _phude_state(p)
    sub = args[0].lower() if args else ""
    now = int(time.time())
    if sub in ("mua", "buy"):
        if st["level"] > 0:
            body = f"  Đạo hữu đã có {PHU_DE_TIERS[st['level']-1]['name']} rồi!\n  Dùng {_cc(self)} phude nangcap để nâng cấp."
            self.replyMessageStyle(_msg_box("❌", "MẢNH ĐẤT RIÊNG", body), data, threadId, type, color="r", title="", userId=userId)
            return
        tier = PHU_DE_TIERS[0]
        cur = p.get(tier["currency"], 0)
        if cur < tier["cost"]:
            body = f"  Cần {_format_num(tier['cost'])} {_currency_label(tier['currency'])} để tậu {tier['name']}!\n  Hiện có: {_format_num(cur)}"
            self.replyMessageStyle(_msg_box("❌", "MẢNH ĐẤT RIÊNG", body), data, threadId, type, color="r", title="", userId=userId)
            return
        p[tier["currency"]] = cur - tier["cost"]
        st.update({"level": 1, "name": None, "last_harvest": now, "tax_due": now + PHU_DE_TAX_PERIOD})
        _save_player(uid, p)
        parts = [
            ("🏡 ", None), (tier["name"], COLOR_YELLOW), (" đã được kiến tạo!\n", None),
            (f"  💰 Sinh: {tier['yield_hr']} ", None), ("👑 Cực Phẩm LT", COLOR_ORANGE), (f"/giờ (tích lũy tối đa {tier['cap_hr']}h)\n", None),
            ("  📅 Hạn nộp thuế đầu: 7 ngày.\n", None),
            (f"  Gõ {_cc(self)} phude thuhoach để nhận thành quả.", None),
        ]
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    if st["level"] == 0:
        t0 = PHU_DE_TIERS[0]
        body = (
            f"  Đạo hữu hiện đang là kẻ lang bạt, chưa có chốn nương thân.\n"
            f"  Gõ {_cc(self)} phude mua để tậu {t0['name']} đầu tiên (Giá: {_format_num(t0['cost'])} {_currency_label(t0['currency'])})."
        )
        self.replyMessageStyle(_msg_box("🏠", "MẢNH ĐẤT RIÊNG", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    tier = PHU_DE_TIERS[st["level"] - 1]
    if sub in ("thuhoach", "harvest"):
        elapsed_h = (now - st["last_harvest"]) / 3600
        if elapsed_h < 0.05:
            body = "  Chưa đủ thời gian tích lũy, quay lại sau nhé!"
            self.replyMessageStyle(_msg_box("⏳", "THU HOẠCH PHỦ ĐỆ", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        overdue = st["tax_due"] > 0 and now >= st["tax_due"]
        eff_h = min(elapsed_h, tier["cap_hr"])
        gain = int(eff_h * tier["yield_hr"] * (0.5 if overdue else 1))
        p["stones_high"] = p.get("stones_high", 0) + gain
        st["last_harvest"] = now
        _save_player(uid, p)
        parts = [("🎁 THU HOẠCH PHỦ ĐỆ\n", None), (f"  Nhận: {_format_num(gain)} ", None), ("👑 Cực Phẩm LT", COLOR_ORANGE)]
        if overdue:
            parts.append(("\n  ⚠️ Đang nợ thuế, sản lượng giảm 50%! Gõ ", COLOR_RED))
            parts.append((f"{_cc(self)} phude dongthue", COLOR_RED))
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    if sub in ("dongthue", "thue", "tax"):
        cost = tier["tax"]
        if cost <= 0:
            body = "  Cấp phủ đệ hiện tại chưa cần đóng thuế."
            self.replyMessageStyle(_msg_box("ℹ️", "ĐÓNG THUẾ PHỦ ĐỆ", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        cur = p.get("stones_high", 0)
        if cur < cost:
            body = f"  Cần {_format_num(cost)} 👑 Cực Phẩm LT để đóng thuế, hiện chỉ có {_format_num(cur)}!"
            self.replyMessageStyle(_msg_box("❌", "ĐÓNG THUẾ PHỦ ĐỆ", body), data, threadId, type, color="r", title="", userId=userId)
            return
        p["stones_high"] = cur - cost
        st["tax_due"] = now + PHU_DE_TAX_PERIOD
        _save_player(uid, p)
        body = f"  Đã đóng {_format_num(cost)} Cực Phẩm LT thuế bảo hộ.\n  Hạn kế tiếp: 7 ngày sau."
        self.replyMessageStyle(_msg_box("✅", "ĐÓNG THUẾ THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
        return
    if sub in ("nangcap", "upgrade", "nc"):
        if st["level"] >= len(PHU_DE_TIERS):
            body = f"  {tier['name']} đã đạt cảnh giới tối cao, không thể nâng cấp thêm!"
            self.replyMessageStyle(_msg_box("👑", "PHỦ ĐỆ TỐI CAO", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        nxt = PHU_DE_TIERS[st["level"]]
        cur = p.get(nxt["currency"], 0)
        if cur < nxt["cost"]:
            body = f"  Cần {_format_num(nxt['cost'])} {_currency_label(nxt['currency'])} để nâng cấp lên {nxt['name']}!\n  Hiện có: {_format_num(cur)}"
            self.replyMessageStyle(_msg_box("❌", "NÂNG CẤP PHỦ ĐỆ", body), data, threadId, type, color="r", title="", userId=userId)
            return
        p[nxt["currency"]] = cur - nxt["cost"]
        st["level"] = nxt["level"]
        _save_player(uid, p)
        parts = [("✨ Phủ đệ đã thăng cấp thành ", None), (nxt["name"], COLOR_YELLOW), ("!\n", None)]
        if nxt["level"] == len(PHU_DE_TIERS):
            parts.append((f"  👑 Phủ đệ đã đạt cảnh giới tối cao! Dùng {_cc(self)} phude doiten [tên] để đặt tên riêng.", COLOR_ORANGE))
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    if sub in ("doiten", "rename", "datten"):
        if st["level"] < len(PHU_DE_TIERS):
            body = "  Chỉ Phủ Đệ đạt cảnh giới tối cao (cấp 7) mới được đặt tên riêng!"
            self.replyMessageStyle(_msg_box("❌", "ĐẶT TÊN PHỦ ĐỆ", body), data, threadId, type, color="r", title="", userId=userId)
            return
        new_name = " ".join(args[1:]).strip()[:30]
        if not new_name:
            body = f"  Cú pháp: {_cc(self)} phude doiten [tên riêng]"
            self.replyMessageStyle(_msg_box("❌", "ĐẶT TÊN PHỦ ĐỆ", body), data, threadId, type, color="r", title="", userId=userId)
            return
        st["name"] = new_name
        _save_player(uid, p)
        parts = [("👑 Phủ đệ đã được đặt tên: ", None), (new_name, COLOR_ORANGE)]
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    disp_name = st["name"] or tier["name"]
    next_tier = PHU_DE_TIERS[st["level"]] if st["level"] < len(PHU_DE_TIERS) else None
    tax_left = st["tax_due"] - now
    parts = [
        ("🏡 ", None), (disp_name, COLOR_YELLOW), (f" [Cấp {st['level']}]\n", None),
        (f"  ⏳ Thu hoạch: {_cc(self)} phude thuhoach\n", None),
        ("  💰 Hạn nộp thuế: ", None),
        (_fmt_dur(tax_left) if tax_left > 0 else "QUÁ HẠN!", COLOR_ORANGE if tax_left > 0 else COLOR_RED),
        ("\n", None),
        ("  🧾 Mức thuế: ", None), (f"{tier['tax']} 👑 Cực Phẩm LT", COLOR_ORANGE), (f" ({_cc(self)} phude dongthue)\n", None),
    ]
    if next_tier:
        parts.append(("\n  ✨ Nâng cấp tiếp theo: ", None))
        parts.append((next_tier["name"], COLOR_YELLOW))
        parts.append((f"\n  📈 Chi phí: {_format_num(next_tier['cost'])} {_currency_label(next_tier['currency'])} (Gõ {_cc(self)} phude nangcap)", COLOR_ORANGE))
    else:
        parts.append(("\n  🏯 Phủ đệ đã đạt cảnh giới tối cao!", COLOR_ORANGE))
    _reply_colored(self, data, userId, threadId, type, parts)
def _cmd_help_vip(self, data, userId, threadId, type, p):
    realm_min = _get_realm(HUYET_MACH_MIN_REALM)
    parts = [("👑 TÍNH NĂNG CAO CẤP (VIP) 👑\n\n", None)]
    for f in VIP_FEATURES:
        if f.get("hidden"):
            continue
        desc = f["desc"].replace("{cc}", _cc(self)).replace("{realm}", realm_min["name"])
        lock = "" if f["ready"] else " 🔒"
        color = COLOR_YELLOW if f["ready"] else COLOR_ORANGE
        parts.append((f"{f['emoji']} ", None))
        parts.append((f"`{_cc(self)} {f['cmd']}`", color))
        if f.get("cmd2"):
            parts.append((" & ", None))
            parts.append((f"`{_cc(self)} {f['cmd2']}`", color))
        parts.append((f"{lock}\n   → {desc}\n", None))
    parts.append((f"\n💡 Gõ {_cc(self)} help vip để mở lại menu này.", None))
    _reply_colored(self, data, userId, threadId, type, parts)
VONGQUAY_COST_CURRENCY = "stones_high"
VONGQUAY_COST_PER_SPIN = 1
VONGQUAY_MAX_SPIN_PER_CMD = 20
VONGQUAY_LUCK_CAP = 100
VONGQUAY_LUCK_PER_SPIN = 3
VONGQUAY_PRIZE_POOL = [
    {"type": "qi",         "weight": 350, "label": "Linh Khí",       "emoji": "💧"},
    {"type": "stones",     "weight": 300, "label": "Hạ Phẩm LT",     "emoji": "💰"},
    {"type": "item",       "weight": 150, "label": "Vật Phẩm",       "emoji": "🎁", "item_id": "lingcao_1"},
    {"type": "item",       "weight": 100, "label": "Vật Phẩm",       "emoji": "🎁", "item_id": "hoilinh_pham"},
    {"type": "stones_mid", "weight": 70,  "label": "Trung Phẩm LT",  "emoji": "💎"},
    {"type": "item",       "weight": 20,  "label": "Vật Phẩm Xịn",   "emoji": "✨", "item_id": "thong_mach_dan"},
    {"type": "item",       "weight": 8,   "label": "Vật Phẩm Xịn",   "emoji": "✨", "item_id": "ngoc_10"},
    {"type": "stones_high","weight": 2,   "label": "Cực Phẩm LT",    "emoji": "👑", "amount": 1},
]
def _vongquay_roll_prize(realm_id):
    realm_mult = 1 + realm_id * 0.05
    prize = random.choices(VONGQUAY_PRIZE_POOL, weights=[t["weight"] for t in VONGQUAY_PRIZE_POOL], k=1)[0]
    result = dict(prize)
    if prize["type"] == "qi":
        result["amount"] = max(1, int(random.randint(300, 1500) * realm_mult * QI_EARN_MULT))
    elif prize["type"] == "stones":
        result["amount"] = max(1, int(random.randint(100, 600) * realm_mult))
    elif prize["type"] == "stones_mid":
        result["amount"] = max(1, int(random.randint(3, 15) * realm_mult))
    elif prize["type"] == "stones_high":
        result["amount"] = prize.get("amount", 1)
    elif prize["type"] == "item":
        result["amount"] = 1
    return result
def _vongquay_apply_prize(p, prize):
    ptype = prize["type"]
    amount = prize.get("amount", 1)
    if ptype == "qi":
        p["qi"] = p.get("qi", 0) + amount
        p["qi_total"] = p.get("qi_total", 0) + amount
        return f"+{_format_num(amount)} 💧 Linh Khí"
    if ptype == "stones":
        p["stones"] = p.get("stones", 0) + amount
        return f"+{_format_num(amount)} 💰 Hạ Phẩm LT"
    if ptype == "stones_mid":
        p["stones_mid"] = p.get("stones_mid", 0) + amount
        return f"+{_format_num(amount)} 💎 Trung Phẩm LT"
    if ptype == "stones_high":
        p["stones_high"] = p.get("stones_high", 0) + amount
        return f"+{_format_num(amount)} 👑 Cực Phẩm LT"
    if ptype == "item":
        item = _item_by_id(prize["item_id"])
        p.setdefault("inventory", {})[prize["item_id"]] = p["inventory"].get(prize["item_id"], 0) + amount
        name = item["name"] if item else prize["item_id"]
        emoji = item["emoji"] if item else "🎁"
        return f"+{amount}x {emoji} {name}"
    return "?"
def _cmd_vongquay(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    n = 1
    if args and args[0].isdigit():
        n = max(1, min(VONGQUAY_MAX_SPIN_PER_CMD, int(args[0])))
    total_cost = VONGQUAY_COST_PER_SPIN * n
    have = p.get(VONGQUAY_COST_CURRENCY, 0)
    if have < total_cost:
        body = (
            f"  Mỗi lượt quay tốn {_format_num(VONGQUAY_COST_PER_SPIN)} 👑 Cực Phẩm LT.\n"
            f"  Đạo hữu muốn quay {n} lượt cần {_format_num(total_cost)} 👑, hiện có {_format_num(have)} 👑.\n\n"
            f"  💡 Cú pháp: {_cc(self)} vongquay [số lượt] (mặc định 1, tối đa {VONGQUAY_MAX_SPIN_PER_CMD})."
        )
        self.replyMessageStyle(_msg_box("❌", "VÒNG QUAY VẠN GIỚI", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p[VONGQUAY_COST_CURRENCY] = have - total_cost
    realm_id = p.get("realm", 0)
    luck = p.get("vongquay_luck", 0)
    lines = []
    jackpot_hits = 0
    for i in range(1, n + 1):
        luck += VONGQUAY_LUCK_PER_SPIN
        if luck >= VONGQUAY_LUCK_CAP:
            jackpot_stones = random.randint(3, 8)
            p["stones_high"] = p.get("stones_high", 0) + jackpot_stones
            bonus_item_id = random.choice(["thong_mach_dan", "ngoc_10"])
            bonus_line = _vongquay_apply_prize(p, {"type": "item", "item_id": bonus_item_id, "amount": 1})
            luck = 0
            jackpot_hits += 1
            lines.append((f"  🎆 Lượt {i}: ĐẠI JACKPOT! +{jackpot_stones} 👑 Cực Phẩm LT & {bonus_line}\n", COLOR_RED))
        else:
            prize = _vongquay_roll_prize(realm_id)
            line = _vongquay_apply_prize(p, prize)
            color = COLOR_RED if prize["type"] == "stones_high" else (COLOR_ORANGE if prize["type"] == "item" else None)
            lines.append((f"  🎁 Lượt {i}: {line}\n", color))
    p["vongquay_luck"] = luck
    _save_player(uid, p)
    header = (
        f"🎰 KẾT QUẢ VÒNG QUAY (x{n}) 🎰\n"
        f"💸 Đã trừ: {_format_num(total_cost)} 👑 Cực Phẩm LT\n\n"
    )
    footer = (
        f"\n🍀 Điểm may mắn hiện tại: {luck}/{VONGQUAY_LUCK_CAP}\n"
        + (f"🎆 Số lần nổ Đại Jackpot: {jackpot_hits}\n" if jackpot_hits else "")
        + f"\n💡 Quay thêm: {_cc(self)} vongquay [số lượt]"
    )
    if n > 10:
        lines = lines[:10] + [(f"  … và {n - 10} lượt khác (đã cộng đủ vào tài khoản)\n", None)]
    parts = [(header, COLOR_ORANGE)] + lines + [(footer, COLOR_GREEN)]
    _reply_colored(self, data, userId, threadId, type, parts)
THANHON_MATERIAL_ID = "tinh_the_sat_y"
THANHON_BASE_DMG    = 1_500_000
THANHON_BASE_RES    = 1_200_000
THANHON_GROWTH      = 2.2
THANHON_NAMES = [
    "Thần Hồn Sơ Tỉnh", "Thần Hồn Giác Ngộ", "Thần Hồn Ngưng Tụ", "Thần Hồn Hóa Hình",
    "Thần Hồn Linh Quang", "Thần Hồn Tách Thể", "Thần Hồn Hợp Nhất", "Thần Hồn Đại Viên Mãn",
    "Thần Hồn Bất Diệt", "Thần Hồn Chí Tôn",
]
THANHON_BAC = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
THANHON_DAOLO_CYCLE = [
    ("atk", "Tăng Công", "⚔️"), ("def", "Tăng Thủ", "🛡️"), ("hp", "Tăng Sinh Lực", "❤️"),
]
def _build_thanhon_levels():
    levels = []
    for i in range(10):
        lvl = i + 1
        dmg = int(THANHON_BASE_DMG * (THANHON_GROWTH ** i))
        res = int(THANHON_BASE_RES * (THANHON_GROWTH ** i))
        daolo_key, daolo_label, daolo_emoji = THANHON_DAOLO_CYCLE[i % 3]
        levels.append({
            "level": lvl, "name": THANHON_NAMES[i], "bac": THANHON_BAC[i],
            "dmg": dmg, "res": res,
            "daolo_key": daolo_key, "daolo_label": daolo_label, "daolo_emoji": daolo_emoji,
            "daolo_amount": max(1, int(dmg / 30)),
            "need": 10 * lvl,
        })
    return levels
THANHON_LEVELS = _build_thanhon_levels()
def _thanhon_total_bonus(p):
    bonus = {"atk": 0, "def": 0, "hp": 0}
    lvl = p.get("thanhon_level", 0)
    if lvl <= 0:
        return bonus
    lvl = min(lvl, len(THANHON_LEVELS))
    cur = THANHON_LEVELS[lvl - 1]
    bonus["atk"] += cur["dmg"]
    bonus["def"] += cur["res"]
    for i in range(lvl):
        d = THANHON_LEVELS[i]
        bonus[d["daolo_key"]] = bonus.get(d["daolo_key"], 0) + d["daolo_amount"]
    return bonus
def _cmd_thanhon(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    sub = args[0].lower() if args else ""
    cur_level = p.get("thanhon_level", 0)
    if sub in ("tu", "len", "thangcap", "levelup"):
        if cur_level >= len(THANHON_LEVELS):
            body = f"  Đạo hữu đã đạt {THANHON_LEVELS[-1]['name']} (Cấp {len(THANHON_LEVELS)}/{len(THANHON_LEVELS)}) — Thần Hồn đã viên mãn!"
            self.replyMessageStyle(_msg_box("🔮", "THẦN HỒN DIỆN CẢNH", body), data, threadId, type, color="yl", title="", userId=userId)
            return
        nxt  = THANHON_LEVELS[cur_level]
        have = p.get("inventory", {}).get(THANHON_MATERIAL_ID, 0)
        need = nxt["need"]
        if have < need:
            item = _item_by_id(THANHON_MATERIAL_ID)
            body = (
                f"  Cần {need} {item['emoji']} {item['name']} để thăng lên {nxt['name']} (Bậc {nxt['bac']})!\n"
                f"  Hiện có: {have}/{need} mảnh.\n\n"
                f"  💡 Mua thêm: {_cc(self)} buy {THANHON_MATERIAL_ID} [số lượng]"
            )
            self.replyMessageStyle(_msg_box("❌", "THẦN HỒN DIỆN CẢNH", body), data, threadId, type, color="r", title="", userId=userId)
            return
        p.setdefault("inventory", {})
        p["inventory"][THANHON_MATERIAL_ID] = have - need
        if p["inventory"][THANHON_MATERIAL_ID] <= 0:
            del p["inventory"][THANHON_MATERIAL_ID]
        p["thanhon_level"] = cur_level + 1
        _save_player(uid, p)
        parts = [
            ("✨ THẦN HỒN THĂNG CẤP THÀNH CÔNG! ✨\n", COLOR_GREEN),
            (f"  {nxt['name']} (Bậc {nxt['bac']}) — Cấp {cur_level + 1}/{len(THANHON_LEVELS)}\n\n", COLOR_YELLOW),
            ("  👺 Sát Thương Thần Hồn: ", None), (f"+{_format_num(nxt['dmg'])}\n", COLOR_RED),
            ("  🛡️ Kháng Thần Hồn: ", None), (f"+{_format_num(nxt['res'])}\n", COLOR_GREEN),
            (f"  {nxt['daolo_emoji']} Bổ trợ Đạo Lộ ({nxt['daolo_label']}): ", None), (f"+{_format_num(nxt['daolo_amount'])}\n", COLOR_ORANGE),
        ]
        _reply_colored(self, data, userId, threadId, type, parts)
        return
    if cur_level <= 0:
        cur_name_line = "Phàm Nhân Chi Hồn (Cấp 0/{})".format(len(THANHON_LEVELS))
        cur_dmg_text, cur_res_text, daolo_line = "+0", "+0", "  ✨ Bổ trợ Đạo Lộ: Chưa có chỉ số bổ trợ.\n"
    else:
        cur = THANHON_LEVELS[cur_level - 1]
        cur_name_line = f"{cur['name']} (Cấp {cur_level}/{len(THANHON_LEVELS)})"
        cur_dmg_text = f"+{_format_num(cur['dmg'])}"
        cur_res_text = f"+{_format_num(cur['res'])}"
        daolo_line = f"  {cur['daolo_emoji']} Bổ trợ Đạo Lộ: {cur['daolo_label']} +{_format_num(cur['daolo_amount'])}\n"
    parts = [
        ("✨ THẦN HỒN DIỆN CẢNH ✨\n", COLOR_ORANGE), (f"{DIV}\n", None),
        ("👤 Tu sĩ: ", None), (f"{p.get('name','Đạo hữu')}\n", COLOR_YELLOW),
        ("🔮 Thần Hồn Hiện Tại: ", None), (f"{cur_name_line}\n\n", COLOR_YELLOW),
        ("📊 Thuộc tính bổ trợ hiện tại:\n", COLOR_ORANGE),
        ("  👺 Sát thương Thần Hồn: ", None), (f"{cur_dmg_text}\n", None),
        ("  🛡️ Kháng Thần Hồn: ", None), (f"{cur_res_text}\n", None),
        (daolo_line, None),
    ]
    if cur_level >= len(THANHON_LEVELS):
        parts.append((f"\n🏆 Đã đạt cấp tối đa ({len(THANHON_LEVELS)}/{len(THANHON_LEVELS)}) — Thần Hồn viên mãn!\n", COLOR_RED))
    else:
        nxt  = THANHON_LEVELS[cur_level]
        have = p.get("inventory", {}).get(THANHON_MATERIAL_ID, 0)
        need = nxt["need"]
        item = _item_by_id(THANHON_MATERIAL_ID)
        parts += [
            ("\n📈 Cấp kế tiếp: ", COLOR_GREEN), (f"{nxt['name']} (Bậc {nxt['bac']})\n", COLOR_YELLOW),
            ("  👺 Sát thương Thần Hồn: ", None), (f"+{_format_num(nxt['dmg'])}\n", None),
            ("  🛡️ Kháng Thần Hồn: ", None), (f"+{_format_num(nxt['res'])}\n", None),
            (f"  {nxt['daolo_emoji']} Bổ trợ Đạo Lộ: ", None), (f"{nxt['daolo_label']} +{_format_num(nxt['daolo_amount'])}\n\n", None),
            ("🎁 Yêu cầu tu luyện:\n", COLOR_ORANGE),
            ("  📦 Nguyên liệu: ", None), (f"{item['emoji']} {item['name']}\n", COLOR_YELLOW),
            ("  🧾 Cần thiết: ", None), (f"{min(have, need)}/{need} mảnh\n\n", COLOR_GREEN if have >= need else COLOR_YELLOW),
            (f"👉 Gõ {_cc(self)} thanhon tu để thăng cấp Thần Hồn.", COLOR_GREEN),
        ]
    _reply_colored(self, data, userId, threadId, type, parts)
DAUGIA_TAX_PCT          = 0.14
DAUGIA_LISTING_PCT      = 0.02
DAUGIA_LISTING_MIN      = 1000
DAUGIA_PRICE_CEIL_MULT  = 50
DAUGIA_MAX_LISTING      = 10
DAUGIA_PAGE_SIZE        = 10
def _path_daugia():
    os.makedirs(DATA_DIR, exist_ok=True)
    return f"{DATA_DIR}/daugia.json"
def _load_daugia():
    try:
        with open(_path_daugia(), "r", encoding="utf-8") as f:
            m = json.load(f)
            m.setdefault("next_id", 1)
            m.setdefault("listings", {})
            return m
    except Exception:
        return {"next_id": 1, "listings": {}}
def _save_daugia(m):
    os.makedirs(DATA_DIR, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix=".daugia_", suffix=".tmp", dir=DATA_DIR)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(m, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, _path_daugia())
    except Exception:
        try:
            os.remove(tmp_path)
        except Exception:
            pass
        raise
def _daugia_gen_code(m):
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    while True:
        code = "".join(random.choice(alphabet) for _ in range(4))
        if code not in m["listings"]:
            return code
def _daugia_is_vip_item(item_id):
    return any(i["id"] == item_id for i in VIP_SHOP)
def _cmd_daugia(self, data, userId, threadId, type, p, args):
    sub = args[0].lower() if args else "list"
    if sub in ("sell", "ban", "niemyet"):
        _daugia_sell(self, data, userId, threadId, type, p, args[1:])
        return
    if sub in ("buy", "mua"):
        _daugia_buy(self, data, userId, threadId, type, p, args[1:])
        return
    if sub in ("huy", "cancel", "rut"):
        _daugia_cancel(self, data, userId, threadId, type, p, args[1:])
        return
    if sub in ("cuatoi", "mine", "tacuahang"):
        _daugia_mine(self, data, userId, threadId, type, p)
        return
    page = 1
    if sub not in ("list",) and sub.isdigit():
        page = max(1, int(sub))
    elif len(args) >= 2 and args[1].isdigit():
        page = max(1, int(args[1]))
    _daugia_list(self, data, userId, threadId, type, p, page)
def _daugia_list(self, data, userId, threadId, type, p, page=1):
    m = _load_daugia()
    listings = sorted(m["listings"].values(), key=lambda x: x.get("listed_at", 0))
    if not listings:
        body = (
            "  ⚠️ Hiện tại không có vật phẩm nào đang được niêm yết.\n\n"
            f"  👉 {_cc(self)} dg sell [ID] [Giá] để niêm yết vật phẩm đầu tiên!"
        )
        self.replyMessageStyle(
            _msg_box("🏛️", "CHỢ ĐẤU GIÁ THIÊN ĐẠO", body),
            data, threadId, type, color="yl", title="", userId=userId
        )
        return
    total_pages = max(1, (len(listings) + DAUGIA_PAGE_SIZE - 1) // DAUGIA_PAGE_SIZE)
    page = min(page, total_pages)
    chunk = listings[(page - 1) * DAUGIA_PAGE_SIZE: page * DAUGIA_PAGE_SIZE]
    lines = [f"  📄 Trang {page}/{total_pages} — Tổng {len(listings)} vật phẩm\n"]
    for lst in chunk:
        item = _item_by_id(lst["item_id"])
        name = f"{item['emoji']} {item['name']}" if item else lst["item_id"]
        qty = lst.get("qty", 1)
        lines.append(
            f"  🔖 [{lst['id']}] {name}" + (f" x{qty}" if qty > 1 else "") +
            f" — {_format_num(lst['price'])} LT (Người bán: {lst.get('seller_name', '?')})"
        )
    lines.append(f"\n  💡 {_cc(self)} dg buy [Mã] để mua · {_cc(self)} dg sell [ID] [Giá] để bán")
    body = "\n".join(lines)
    self.replyMessageStyle(
        _msg_box("🏛️", "CHỢ ĐẤU GIÁ THIÊN ĐẠO", body),
        data, threadId, type, color="gr", title="", userId=userId
    )
def _daugia_sell(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    usage = f"  Cú pháp: {_cc(self)} dg sell [ID vật phẩm] [Giá] [SL]\n  VD: {_cc(self)} dg sell linhcao_1 50000 3"
    if len(args) < 2:
        self.replyMessageStyle(_msg_box("❌", "NIÊM YẾT VẬT PHẨM", usage), data, threadId, type, color="r", title="", userId=userId)
        return
    item_key = args[0]
    price = _parse_amount_lt(args[1])
    qty = 1
    if len(args) >= 3 and args[2].isdigit():
        qty = max(1, int(args[2]))
    if price is None or price <= 0:
        self.replyMessageStyle(_msg_box("❌", "NIÊM YẾT VẬT PHẨM", f"  Giá không hợp lệ!\n{usage}"), data, threadId, type, color="r", title="", userId=userId)
        return
    item = _item_by_id(item_key)
    if not item:
        body = f"  Không tìm thấy vật phẩm '{item_key}'!\n  Xem ID vật phẩm trong túi đồ: {_cc(self)} kho"
        self.replyMessageStyle(_msg_box("❌", "NIÊM YẾT VẬT PHẨM", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if _daugia_is_vip_item(item["id"]):
        body = "  Vật phẩm VIP không được hỗ trợ giao dịch qua Chợ Đấu Giá!"
        self.replyMessageStyle(_msg_box("❌", "NIÊM YẾT VẬT PHẨM", body), data, threadId, type, color="r", title="", userId=userId)
        return
    have = p.get("inventory", {}).get(item["id"], 0)
    if have < qty:
        body = f"  Không đủ vật phẩm! Cần {qty}x {item['emoji']} {item['name']}, ngươi có {have}."
        self.replyMessageStyle(_msg_box("❌", "NIÊM YẾT VẬT PHẨM", body), data, threadId, type, color="r", title="", userId=userId)
        return
    shop_price = item.get("price", 0) or 0
    ceiling = shop_price * DAUGIA_PRICE_CEIL_MULT
    if ceiling > 0 and price > ceiling:
        body = f"  Giá vượt giá trần! Tối đa {_format_num(ceiling)} LT (x{DAUGIA_PRICE_CEIL_MULT} giá Shop) cho vật phẩm này."
        self.replyMessageStyle(_msg_box("❌", "NIÊM YẾT VẬT PHẨM", body), data, threadId, type, color="r", title="", userId=userId)
        return
    m = _load_daugia()
    my_count = sum(1 for l in m["listings"].values() if l.get("seller_uid") == uid)
    if my_count >= DAUGIA_MAX_LISTING:
        body = f"  Ngươi đang niêm yết tối đa {DAUGIA_MAX_LISTING} vật phẩm! Hủy bớt trước khi đăng thêm."
        self.replyMessageStyle(_msg_box("❌", "NIÊM YẾT VẬT PHẨM", body), data, threadId, type, color="r", title="", userId=userId)
        return
    listing_fee = max(int(round(price * DAUGIA_LISTING_PCT)), DAUGIA_LISTING_MIN)
    if p.get("stones", 0) < listing_fee:
        body = f"  Không đủ Hạ Phẩm LT trả phí niêm yết! Cần {_format_num(listing_fee)} LT (2%, tối thiểu {_format_num(DAUGIA_LISTING_MIN)})."
        self.replyMessageStyle(_msg_box("❌", "NIÊM YẾT VẬT PHẨM", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p["inventory"][item["id"]] = have - qty
    if p["inventory"][item["id"]] <= 0:
        del p["inventory"][item["id"]]
    p["stones"] = p.get("stones", 0) - listing_fee
    _save_player(uid, p)
    code = _daugia_gen_code(m)
    m["listings"][code] = {
        "id": code,
        "seller_uid": uid,
        "seller_name": p.get("name", "?"),
        "item_id": item["id"],
        "qty": qty,
        "price": price,
        "listed_at": time.time(),
    }
    _save_daugia(m)
    body = (
        f"  🔖 Mã niêm yết: {code}\n"
        f"  📦 Vật phẩm: {item['emoji']} {item['name']} x{qty}\n"
        f"  💰 Giá bán: {_format_num(price)} LT\n"
        f"  💸 Phí niêm yết đã trừ: {_format_num(listing_fee)} LT (2%)\n"
        f"  ⚖️ Thuế giao dịch khi bán thành công: {int(DAUGIA_TAX_PCT * 100)}% (tự động trừ)\n\n"
        f"  💡 {_cc(self)} dg huy {code} để hủy niêm yết nếu chưa ai mua."
    )
    self.replyMessageStyle(_msg_box("✅", "NIÊM YẾT THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
def _daugia_buy(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if not args:
        self.replyMessageStyle(_msg_box("❌", "MUA VẬT PHẨM", f"  Cú pháp: {_cc(self)} dg buy [Mã]"), data, threadId, type, color="r", title="", userId=userId)
        return
    code = args[0].upper()
    m = _load_daugia()
    listing = m["listings"].get(code)
    if not listing:
        body = "  Không tìm thấy vật phẩm với Mã này! Có thể đã được mua hoặc hủy."
        self.replyMessageStyle(_msg_box("❌", "MUA VẬT PHẨM", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if listing["seller_uid"] == uid:
        self.replyMessageStyle(_msg_box("❌", "MUA VẬT PHẨM", "  Không thể tự mua vật phẩm của chính mình!"), data, threadId, type, color="r", title="", userId=userId)
        return
    price = listing["price"]
    if p.get("stones", 0) < price:
        body = f"  Không đủ Hạ Phẩm LT! Cần {_format_num(price)}, ngươi có {_format_num(p.get('stones', 0))}."
        self.replyMessageStyle(_msg_box("❌", "MUA VẬT PHẨM", body), data, threadId, type, color="r", title="", userId=userId)
        return
    seller_uid = listing["seller_uid"]
    seller_p = _load_player(seller_uid)
    item = _item_by_id(listing["item_id"])
    p["stones"] -= price
    p.setdefault("inventory", {})[listing["item_id"]] = p["inventory"].get(listing["item_id"], 0) + listing.get("qty", 1)
    _save_player(uid, p)
    tax = int(round(price * DAUGIA_TAX_PCT))
    seller_receive = max(0, price - tax)
    if seller_p:
        seller_p["stones"] = seller_p.get("stones", 0) + seller_receive
        _save_player(seller_uid, seller_p)
    del m["listings"][code]
    _save_daugia(m)
    name = f"{item['emoji']} {item['name']}" if item else listing["item_id"]
    body = (
        f"  📦 Vật phẩm: {name} x{listing.get('qty', 1)}\n"
        f"  💰 Đã thanh toán: {_format_num(price)} LT\n"
        f"  👤 Người bán: {listing.get('seller_name', '?')} (nhận {_format_num(seller_receive)} LT sau thuế {int(DAUGIA_TAX_PCT * 100)}%)\n\n"
        f"  💰 LT còn lại của ngươi: {_format_num(p['stones'])}"
    )
    self.replyMessageStyle(_msg_box("🛒", "MUA VẬT PHẨM THÀNH CÔNG", body), data, threadId, type, color="gr", title="", userId=userId)
def _daugia_cancel(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if not args:
        self.replyMessageStyle(_msg_box("❌", "HỦY NIÊM YẾT", f"  Cú pháp: {_cc(self)} dg huy [Mã]"), data, threadId, type, color="r", title="", userId=userId)
        return
    code = args[0].upper()
    m = _load_daugia()
    listing = m["listings"].get(code)
    if not listing:
        self.replyMessageStyle(_msg_box("❌", "HỦY NIÊM YẾT", "  Không tìm thấy vật phẩm với Mã này!"), data, threadId, type, color="r", title="", userId=userId)
        return
    if listing["seller_uid"] != uid:
        self.replyMessageStyle(_msg_box("❌", "HỦY NIÊM YẾT", "  Đây không phải vật phẩm ngươi niêm yết!"), data, threadId, type, color="r", title="", userId=userId)
        return
    item = _item_by_id(listing["item_id"])
    p.setdefault("inventory", {})[listing["item_id"]] = p["inventory"].get(listing["item_id"], 0) + listing.get("qty", 1)
    _save_player(uid, p)
    del m["listings"][code]
    _save_daugia(m)
    name = f"{item['emoji']} {item['name']}" if item else listing["item_id"]
    body = f"  Đã rút {name} x{listing.get('qty', 1)} về túi đồ.\n  ⚠️ Phí niêm yết đã trả trước đó không được hoàn lại."
    self.replyMessageStyle(_msg_box("↩️", "HỦY NIÊM YẾT THÀNH CÔNG", body), data, threadId, type, color="yl", title="", userId=userId)
def _daugia_mine(self, data, userId, threadId, type, p):
    uid = str(userId)
    m = _load_daugia()
    mine = sorted((l for l in m["listings"].values() if l.get("seller_uid") == uid), key=lambda x: x.get("listed_at", 0))
    if not mine:
        body = f"  Ngươi chưa niêm yết vật phẩm nào trên Chợ Đấu Giá.\n  👉 {_cc(self)} dg sell [ID] [Giá] để bắt đầu bán."
        self.replyMessageStyle(_msg_box("🏛️", "NIÊM YẾT CỦA TA", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    lines = []
    for lst in mine:
        item = _item_by_id(lst["item_id"])
        name = f"{item['emoji']} {item['name']}" if item else lst["item_id"]
        qty = lst.get("qty", 1)
        lines.append(f"  🔖 [{lst['id']}] {name}" + (f" x{qty}" if qty > 1 else "") + f" — {_format_num(lst['price'])} LT")
    lines.append(f"\n  💡 {_cc(self)} dg huy [Mã] để rút vật phẩm về túi đồ.")
    body = "\n".join(lines)
    self.replyMessageStyle(_msg_box("🏛️", "NIÊM YẾT CỦA TA", body), data, threadId, type, color="gr", title="", userId=userId)
def _cmd_vip_coming_soon(self, data, userId, threadId, type, p, cmd_key):
    f = next((x for x in VIP_FEATURES if x["cmd"] == cmd_key), None)
    if not f:
        return
    body = (
        f"  {f['name']}\n\n"
        f"  {f['desc'].replace('{cc}', _cc(self)).replace('{realm}', _get_realm(HUYET_MACH_MIN_REALM)['name'])}\n\n"
        f"  🔒 Tính năng đang được Thiên Đạo bổ sung, hãy quay lại sau!\n"
        f"  Trong lúc chờ, ghé {_cc(self)} hm để xem Huyết Mạch của mình nhé."
    )
    self.replyMessageStyle(
        _msg_box(f["emoji"], f"VIP · {f['name'].upper()}", body),
        data, threadId, type, color="yl", title="", userId=userId
    )
def _cmd_help(self, data, userId, threadId, type, p, args=None):
    args = args or []
    cat  = args[0].lower() if args else ""
    if cat in ("luat", "noiquy", "quydinh", "rule"):
        _help_luat(self, data, userId, threadId, type, p)
        return
    if cat in ("kinhte", "shop_help", "vatpham2"):
        _help_kinhte(self, data, userId, threadId, type, p)
        return
    if cat in ("coban", "tanthu", "basic"):
        _help_coban(self, data, userId, threadId, type, p)
        return
    if cat in ("vip", "caocap"):
        _cmd_help_vip(self, data, userId, threadId, type, p)
        return
    if cat in ("thegioi", "dtg", "world"):
        _help_thegioi(self, data, userId, threadId, type, p)
        return
    if cat in ("pet", "linhthu"):
        _help_pet(self, data, userId, threadId, type, p)
        return
    if cat in ("loidai", "arena", "dautruong", "tranhphong"):
        _help_loidai(self, data, userId, threadId, type, p)
        return
    if cat in ("pk", "chiendau", "thachdau", "danhnhau"):
        _help_pk(self, data, userId, threadId, type, p)
        return
    if cat in ("tongmon", "tm", "sect", "bang", "hb"):
        _help_tongmon(self, data, userId, threadId, type, p)
        return
    if cat in ("boss",):
        _help_boss(self, data, userId, threadId, type, p)
        return
    if cat in ("bicanh", "bc"):
        _help_bicanh(self, data, userId, threadId, type, p)
        return
    if cat in ("trangbi", "vatpham", "chkham", "cuonghoa", "khamngoc", "tranphap", "tp", "kham"):
        _help_trangbi(self, data, userId, threadId, type, p)
        return
    if cat in ("thanhon", "thanhhon"):
        _help_thanhon(self, data, userId, threadId, type, p)
        return
    if cat in ("daugia", "dg", "chodaugia"):
        _help_daugia(self, data, userId, threadId, type, p)
        return
    if cat in ("lenhnhanh", "phimtat", "tat", "shortcut", "nhanh"):
        _help_lenhnhanh(self, data, userId, threadId, type, p)
        return
    _reply_help_menu_gon(self, data, userId, threadId, type, p)
def _reply_help_menu_gon(self, data, userId, threadId, type, p):
    rows = [
        ("⚖️", "luat",    "TIÊN QUY & ĐIỀU LỆ (Bắt buộc đọc)", "c_db342e,b,f_12"),
        ("📗", "coban",   "Hướng dẫn Tân Thủ & Lệnh Tu Luyện", "b"),
        ("💰", "kinhte",  "Tiền tệ, Cửa hàng & Vật phẩm", "b"),
        ("⚔️", "pk",      "Chiến Đấu & Bảng Xếp Hạng", "b"),
        ("🏔️", "bicanh",  "Lịch Luyện, Đi Tháp, Săn Boss", "b"),
        ("⛩️", "tongmon", "Tổ đội, Tông Môn & Công Pháp", "b"),
        ("👑", "vip",     "Tính Năng Cao Cấp (VIP)", "b"),
        ("🌍", "thegioi", "Cẩm Nang Đại Thế Giới", "b"),
        ("🐾", "pet",     "Cẩm Nang Linh Thú", "b"),
        ("⚔️", "loidai",  "Đấu Trường & Tranh Phong", "b"),
        ("👹", "boss",    "Boss Thế Giới", "b"),
        ("🎒", "trangbi", "Túi Đồ, Cường Hóa & Khảm Ngọc", "b"),
    ]
    parts = []
    if userId is not None and type == ThreadType.GROUP:
        uname = self.userName(str(userId)) or str(userId)
        parts.append((uname + "\n", None))
    parts.append(("✦ THIÊN ĐẠO CHI LỘ ✦\n", "c_f7b503,b,f_12"))
    parts.append(("Gõ lệnh [Mục] (hoặc " + f"{_cc(self)} help [Mục]" + ") để xem chi tiết.\n\n", None))
    for icon, key, label, style in rows:
        cmd = f"`{_cc(self)} help {key}`"
        parts.append((f"{icon} ", None))
        parts.append((cmd, "b"))
        parts.append((f" - {label}\n", style))
    parts.append((f"\n➜ {_cc(self)} start · {_cc(self)} status · {_cc(self)} shop · {_cc(self)} thap\n", None))
    parts.append((f"💡 Xem lệnh cơ bản nhanh: {_cc(self)} help coban", None))
    cursor = 0
    styles = []
    out = []
    for t, c in parts:
        if c == "b":
            styles.append({"start": cursor, "len": _dem_utf16(t), "st": "b,f_12"})
        elif c:
            styles.append({"start": cursor, "len": _dem_utf16(t), "st": c})
        out.append(t)
        cursor += _dem_utf16(t)
    full_text = "".join(out)
    style_json = json.dumps({"styles": styles, "ver": 0}) if styles else None
    msg = Message(text=full_text)
    if style_json:
        msg.style = style_json
    self.replyMessage(msg, data, threadId, type)
def _help_luat(self, data, userId, threadId, type, p):
    body = (
        "  Đây là mục Tiên Quy & Điều Lệ — vui lòng đọc kỹ trước khi tu luyện.\n\n"
        "  1️⃣ KHÔNG WAR TRONG BOX\n"
        "     Cấm khiêu khích, cãi vã, gây war trong box vì lệnh/kết quả PK\n"
        "     hay bất kỳ lý do gì liên quan tới game.\n\n"
        "  2️⃣ KHÔNG LỢI DỤNG BUG\n"
        "     Phát hiện lỗi/bug phải báo ngay cho Tiên Đế, cấm khai thác để\n"
        "     trục lợi (nhân đôi vật phẩm, Linh Khí, Linh Thạch...).\n\n"
        "  ⚠️ HÌNH PHẠT\n"
        "     Đạo hữu nào vi phạm Thiên Đạo sẽ bị PHẾ BỎ TU VI, đày xuống\n"
        "     Hạ Giới, tu luyện lại từ đầu.\n\n"
        "  Tuân thủ Tiên Quy là trách nhiệm của mọi Đạo hữu trong Vạn Cổ\n"
        "  Tiên Đạo."
    )
    self.replyMessageStyle(
        _msg_box("⚖️", "TIÊN QUY & ĐIỀU LỆ", body),
        data, threadId, type, color="r", title="", userId=userId
    )
def _help_kinhte(self, data, userId, threadId, type, p):
    parts = [
        ("💰 KINH TẾ & CỬA HÀNG\n", "c_15a85f,b,f_12"), (f"{DIV}\n", None),
        ("  💰 TIỀN TỆ & CỬA HÀNG\n", None),
        (f"  ➜ {_cc(self)} shop: Menu shop (mỗi món có ID riêng)\n", None),
        (f"  ➜ {_cc(self)} tracuu [ID/tên]: Tra cứu nhanh mọi vật phẩm\n", None),
        (f"  ➜ {_cc(self)} buy [ID] [SL]: Mua theo ID\n", None),
        (f"  ➜ {_cc(self)} use [ID/STT]: Dùng Đan Dược/Linh Bảo/Rương\n", None),
        (f"  ➜ {_cc(self)} trangbi [ID/STT]: Trang bị Vũ Khí/Giáp/Pháp Bảo\n", None),
        (f"  ➜ {_cc(self)} pay @người [SL]: Chuyển Hạ Phẩm LT (VD: 100k/1.5m/1tỷ)\n\n", None),
        ("  📚 XEM THÊM CHI TIẾT:\n", None),
        ("  🔮 ", None), (f"{_cc(self)} help thanhon", "b"), (": Hệ Thống Thần Hồn Bứt Phá Sức Mạnh\n", None),
        ("  💎 ", None), (f"{_cc(self)} help tranphap", "b"), (": Khảm Ngọc & Cường Hóa Trang Bị\n", None),
        ("  🏛️ ", None), (f"{_cc(self)} help daugia", "b"), (": Chợ Đấu Giá — Mua Bán Giữa Người Chơi\n", None),
        ("  🎒 ", None), (f"{_cc(self)} help trangbi", "b"), (": Túi Đồ, Cường Hóa & Khảm Ngọc (đầy đủ)\n", None),
        ("  ⚡ ", None), (f"{_cc(self)} help lenhnhanh", "b"), (": Phím Tắt & Menu Chọn Nhanh Số\n", None),
        (f"{DIV}", None),
    ]
    cursor = 0
    styles = []
    out = []
    for t, c in parts:
        if c == "b":
            styles.append({"start": cursor, "len": _dem_utf16(t), "st": "b,f_12"})
        elif c:
            styles.append({"start": cursor, "len": _dem_utf16(t), "st": c})
        out.append(t)
        cursor += _dem_utf16(t)
    full_text = "".join(out)
    style_json = json.dumps({"styles": styles, "ver": 0}) if styles else None
    msg = Message(text=full_text)
    if style_json:
        msg.style = style_json
    self.replyMessage(msg, data, threadId, type)
def _help_coban(self, data, userId, threadId, type, p):
    body = (
        f"  🌟 CHÀO MỪNG ĐẠO HỮU GIA NHẬP GIỚI TU TIÊN!\n"
        f"  Để bắt đầu hành trình nghịch thiên cải mệnh, hãy nắm vững các bước sau:\n\n"
        f"  1️⃣ BƯỚC 1: KHỞI ĐẦU (CHỌN ĐẠO)\n"
        f"  Chỉ thực hiện được khi đang ở [Phàm Nhân]:\n"
        f"  😈 {_cc(self)} nhapma — Sát thương bùng nổ (Ma Đạo)\n"
        f"  ☀️ {_cc(self)} nhapdao — Cân bằng, ổn định (Chính Đạo)\n"
        f"  📖 {_cc(self)} nhapnho — Phòng thủ kiên cố (Nho Đạo)\n"
        f"  👻 {_cc(self)} nhapquy — Tốc độ xuất thần (Quỷ Đạo)\n"
        f"  🐾 {_cc(self)} nhapyeu — Sinh mệnh dồi dào (Yêu Đạo)\n"
        f"  🧴 {_cc(self)} nhaplo — May mắn dị thường (Lọ Đạo)\n\n"
        f"  2️⃣ BƯỚC 2: TU LUYỆN (TÍCH LŨY LINH KHÍ)\n"
        f"  📊 {_cc(self)} status — Kiểm tra trạng thái & chỉ số bản thân\n\n"
        f"  3️⃣ BƯỚC 3: ĐỘT PHÁ (TỰ ĐỘNG)\n"
        f"  🚀 Đủ Linh Khí thì {_cc(self)} stop sẽ tự đột phá liên hoàn, không cần lệnh riêng\n"
        f"  ⚠️ Vẫn có tỉ lệ tẩu hỏa nhập ma nhỏ — dùng Phá Giới Đan để giảm rủi ro!\n\n"
        f"  4️⃣ BƯỚC 4: TRANG BỊ & THÚ CƯNG\n"
        f"  🏪 {_cc(self)} shop — Xem cửa hàng theo danh mục (mỗi món có ID riêng)\n"
        f"  🛍️ {_cc(self)} buy [ID] [Số lượng] — Mua vật phẩm theo ID\n"
        f"  🎒 {_cc(self)} kho — Xem kho đồ, {_cc(self)} use [số] — Dùng Đan/Linh Bảo, {_cc(self)} trangbi [số] — Trang bị\n\n"
        f"  5️⃣ BƯỚC 5: BÍ CẢNH & THÁP\n"
        f"  ⛏️ {_cc(self)} mine — Khai thác linh thạch\n"
        f"  🗼 {_cc(self)} leothap — Leo Thông Thiên Tháp\n\n"
        f"  6️⃣ BƯỚC 6: CÔNG PHÁP\n"
        f"  📚 {_cc(self)} shop congphap — Mua Công Pháp, {_cc(self)} cp list — Đã lĩnh ngộ, {_cc(self)} use [ID] để lĩnh ngộ\n\n"
        f"  7️⃣ BƯỚC 7: HUYẾT MẠCH & THỂ CHẤT\n"
        f"  🩸 Huyết Mạch & 🧬 Thể Chất được an bài ngẫu nhiên, xem trong {_cc(self)} tt (hồ sơ)\n"
        f"  🩸 Muốn đổi Huyết Mạch: {_cc(self)} buy ngoc_10 rồi {_cc(self)} sd ngoc_10\n"
        f"  🧬 Muốn đổi Thể Chất: {_cc(self)} buy dan_doi_the_chat rồi {_cc(self)} sd dan_doi_the_chat\n\n"
        f"  💡 MẸO NHỎ CHO TÂN THỦ:\n"
        f"  - Gõ {_cc(self)} diemdanh mỗi ngày để nhận miễn phí Linh Thạch.\n"
        f"  - Gõ {_cc(self)} titles để xem và đổi danh hiệu cá nhân.\n"
        f"  - Gõ {_cc(self)} sect để lập/gia nhập Tông Môn cùng bạn bè.\n"
        f"  - Gõ {_cc(self)} bxh để xem Bảng Xếp Hạng tu tiên.\n"
        f"  - Gõ {_cc(self)} help để xem toàn bộ danh mục bí tịch."
    )
    self.replyMessageStyle(
        _msg_box("📜", "BÍ TỊCH · HƯỚNG DẪN TÂN THỦ", body),
        data, threadId, type, color="gr", title="", userId=userId
    )
def _help_thegioi(self, data, userId, threadId, type, p):
    body = (
        f"  🗺️ BẢN ĐỒ & DI CHUYỂN:\n"
        f"  - Bản đồ Tu Tiên gồm 5 Đại lục & hàng chục vùng đất.\n"
        f"  👉 Xem bản đồ: {_cc(self)} bando [tên_lục_địa] (ảnh tự chấm 📍 vị trí của bạn & ⚫ Chợ Đen nếu đã biết vị trí)\n"
        f"  👉 Di chuyển tay: {_cc(self)} dichuyen [ID_vùng] (tu vi nào cũng đi được, chỉ tốn Thể Lực — vượt châu lục tốn nhiều hơn)\n"
        f"  👉 Dịch chuyển tức thời: {_cc(self)} truyentong [ID] (Không tốn thể lực và an toàn, phí: 500M LT nếu khác châu, 50.000 LT cùng châu)\n\n"
        f"  💎 THIÊN TIÊU CÁC (TÌNH BÁO):\n"
        f"  - Mua tọa độ tuyệt mật từ Thiên Đạo!\n"
        f"  👉 {_cc(self)} tinbao choden ({_format_num(CHODEN_TINBAO_COST)} LT): Biết vị trí Chợ Đen.\n"
        f"  🔒 (sắp ra mắt) {_cc(self)} tinbao thuongnhan (500.000 LT): Biết vị trí Thương Nhân.\n"
        f"  🔒 (sắp ra mắt) {_cc(self)} tinbao khobau (2.000.000 LT): Xem kho báu hôm nay ở đâu.\n\n"
        f"  🏪 SỰ KIỆN THẾ GIỚI:\n"
        f"  🏪 {_cc(self)} choden - Mở Chợ Đen (Cần đúng tọa độ + Danh Vọng)\n"
        f"  🧑 {_cc(self)} merchant - Tin đồn Thương Nhân Vân Du hôm nay đang ở châu nào\n"
        f"  🌌 {_cc(self)} thienvan - Xem dự báo thời tiết 5 Đại lục (ảnh hưởng Khai Thác)\n\n"
        f"  🧓 KỲ NGỘ LÃO KHẤT CÁI:\n"
        f"  - Lão ẩn nấp ngẫu nhiên ở 1 vùng đất trên Bản Đồ! Đi ngang qua hãy dùng {_cc(self)} bothi 5m hoặc {_cc(self)} bothi 15m để rước may mắn!\n\n"
        f"  🏯 CHIẾM ĐÓNG LÃNH THỔ & TÔNG MÔN:\n"
        f"  - Tham gia chiến tranh giành Linh mạch để xưng bá Ngũ Châu! Chỉ chiếm được Khu Vực Dã Ngoại.\n"
        f"  👉 Tuyên chiến: {_cc(self)} sect tuyenchien [ID_vùng] - Bắt buộc trước khi công thành vùng đã có chủ.\n"
        f"  👉 Phát động tấn công: {_cc(self)} sect congkich [ID_vùng] - Chiếm vùng trống hoặc phá Trận pháp Tông môn địch.\n"
        f"  👉 Thần Thú trấn ải: {_cc(self)} sect beast [ID_vùng] [loại] - Tăng phòng thủ lãnh địa đang chiếm.\n"
        f"  👉 Gia cố: {_cc(self)} sect tubo [ID_vùng] [LT] - Bơm máu Trận Pháp nhà.\n"
        f"  👉 Đổi thưởng: {_cc(self)} sect shop - Dùng điểm cống hiến đổi đồ hiếm.\n"
        f"  👉 Quyền lợi Chủ Đất: Tự động thu thuế 5.000 LT từ người lạ khai thác, buff +50% sản lượng cho thành viên, triệu hồi Đội Tuần Tra chặn đường địch nhân!\n"
        f"  🎨 Trên {_cc(self)} bando, mỗi Tông Môn chiếm đất sẽ hiện 1 chấm màu riêng + tên Tông Môn cùng màu đó.\n"
        f"  👉 Xem toàn bộ lệnh: {_cc(self)} help tongmon\n\n"
        f"  🌾 TÀI NGUYÊN:\n"
        f"  👉 {_cc(self)} thuthap - Thu thập tài nguyên tại Khu Vực Dã Ngoại (tốn {THUTHAP_COST} TL, có thể gặp nguy hiểm rình rập)\n\n"
        f"  💡 Gõ {_cc(self)} help để quay về danh mục chính."
    )
    self.replyMessageStyle(
        _msg_box("🌍", "CẨM NANG: ĐẠI THẾ GIỚI", body),
        data, threadId, type, color="gr", title="", userId=userId
    )
def _help_pet(self, data, userId, threadId, type, p):
    body = (
        f"  🐾 TỔNG QUAN:\n"
        f"  ➜ {_cc(self)} pet: Menu Linh Thú đầy đủ\n\n"
        f"  🏪 CỬA HÀNG:\n"
        f"  ➜ {_cc(self)} pet shop: Cửa Hàng Linh Thú (Thú Quyết, đồ ăn, trang bị)\n"
        f"  ➜ {_cc(self)} pet buy [ID]: Mua vật phẩm theo ID\n\n"
        f"  🎯 SĂN BẮT:\n"
        f"  ➜ {_cc(self)} pet hunt: Săn bắt Linh Thú bằng Thú Quyết\n"
        f"  ➜ {_cc(self)} pet list: Xem chuồng Linh Thú\n\n"
        f"  🌀 HỖN ĐỘN THÚ VỰC (AFK):\n"
        f"  ➜ {_cc(self)} pet thuvuc: Xem Thú Vực\n"
        f"  ➜ {_cc(self)} pet gui [STT]: Gửi Linh Thú vào Thú Vực để treo AFK\n"
        f"  ➜ {_cc(self)} pet rut: Rút Linh Thú khỏi Thú Vực\n\n"
        f"  💡 Gõ {_cc(self)} help để quay về danh mục chính."
    )
    self.replyMessageStyle(
        _msg_box("🐾", "CẨM NANG: LINH THÚ", body),
        data, threadId, type, color="gr", title="", userId=userId
    )
def _help_tongmon(self, data, userId, threadId, type, p):
    cc = _cc(self)
    parts1 = [
        ("🏛️ KIẾN TRÚC CÓ THỂ NÂNG CẤP\n\n", f"{COLOR_ORANGE}+b"),
    ]
    for code, cfg in BANG_BUILDINGS.items():
        parts1.append((f"{cfg['emoji']} {cfg['name']}", "b"))
        parts1.append((f" (Mã: {code}, tối đa Lv.{cfg['max_level']})\n", None))
    parts1.append((f"\n👉 {cc} sect upgrade [Mã]", f"{COLOR_YELLOW}+b"))
    parts1.append((" — Nâng cấp (Tông Chủ/Phó Tông Chủ)", None))
    _reply_rich(self, data, userId, threadId, type, parts1)
    parts2 = [
        ("⚔️ CÔNG THÀNH CHIẾN\n\n", f"{COLOR_RED}+b"),
        (f"👉 {cc} sect tuyenchien [ID_vùng]", f"{COLOR_YELLOW}+b"), (" — Tuyên chiến, bắt buộc trước khi công thành vùng đã có chủ\n", None),
        (f"👉 {cc} sect congkich [ID_vùng]", f"{COLOR_YELLOW}+b"), (" — Đánh chiếm, nhận Cống Hiến + Linh Thạch nếu thắng\n", None),
        (f"👉 {cc} sect beast [ID_vùng] [loại]", f"{COLOR_YELLOW}+b"), (" — Triệu hồi/nâng cấp Thần Thú trấn ải\n", None),
        (f"👉 {cc} sect tubo [ID_vùng] [Số Tiền]", f"{COLOR_YELLOW}+b"), (" — Bơm máu Trận Pháp nhà\n\n", None),
        ("💰 Quyền lợi Lãnh Chúa: ", "b"), ("thu thuế 5.000 LT/lượt khai thác đất nhà, buff +50% sản lượng, tự động thả Đội Tuần Tra chặn địch.\n\n", None),
        ("🎨 CHẤM MÀU BẢN ĐỒ\n", f"{COLOR_GREEN}+b"),
        (f"Mỗi Tông Môn chiếm đất có 1 chấm màu riêng trên {cc} bando, tên Tông Môn hiện cùng màu với chấm.\n\n", None),
        ("📖 CÔNG PHÁP & NHIỆM VỤ\n", f"{COLOR_ORANGE}+b"),
        (f"📘 {cc} congphap", "b"), (" — Xem & mua Bí Kíp Công Pháp\n", None),
        (f"📋 {cc} nhiemvu", "b"), (" — Nhiệm Vụ Hàng Ngày cá nhân\n\n", None),
        (f"💡 Gõ {cc} help để quay về danh mục chính.", None),
    ]
    _reply_rich(self, data, userId, threadId, type, parts2)
def _help_boss(self, data, userId, threadId, type, p):
    body = (
        f"  👹 BOSS THẾ GIỚI:\n"
        f"  ➜ {_cc(self)} boss: Xem trạng thái Boss Thế Giới\n"
        f"  ➜ {_cc(self)} boss fight: Khiêu chiến Boss (Tốn {BOSS_FIGHT_COST} TL)\n"
        f"  ➜ {_cc(self)} boss top: BXH sát thương Boss\n\n"
        f"  💡 Gõ {_cc(self)} help để quay về danh mục chính."
    )
    self.replyMessageStyle(
        _msg_box("👹", "CẨM NANG: BOSS THẾ GIỚI", body),
        data, threadId, type, color="gr", title="", userId=userId
    )
def _help_bicanh(self, data, userId, threadId, type, p):
    body = (
        f"  🏔️ BÍ CẢNH:\n"
        f"  ➜ {_cc(self)} bicanh list: Bản đồ Bí Cảnh (gõ số để đi nhanh)\n"
        f"  ➜ {_cc(self)} bicanh di [ID]: Thám hiểm Bí Cảnh\n"
        f"  ➜ {_cc(self)} bicanh ve: Kết thúc, nhận chiến lợi phẩm\n"
        f"  ➜ {_cc(self)} bicanh t [ID]: Tự động cày liên tục đến khi thua/hết TL\n\n"
        f"  💡 Gõ {_cc(self)} help để quay về danh mục chính."
    )
    self.replyMessageStyle(
        _msg_box("🏔️", "CẨM NANG: BÍ CẢNH", body),
        data, threadId, type, color="gr", title="", userId=userId
    )
def _help_trangbi(self, data, userId, threadId, type, p):
    body = (
        f"  🎒 VẬT PHẨM:\n"
        f"  ➜ {_cc(self)} kho / {_cc(self)} b: Xem Túi đồ\n"
        f"  ➜ {_cc(self)} use [số/tên]: Dùng Đan Dược/Linh Bảo/Rương\n"
        f"  ➜ {_cc(self)} trangbi [số/tên] hoặc {_cc(self)} eq [số/tên]: Trang bị Vũ Khí/Giáp/Pháp Bảo/Mũ/Vòng Cổ/Găng Tay/Giày\n"
        f"  ➜ {_cc(self)} doi trung/cao [SL]: Đổi LT lên phẩm cao hơn\n\n"
        f"  🔨 CƯỜNG HÓA:\n"
        f"  ➜ {_cc(self)} ch <vitri> [bua]: Cường hóa trang bị (VD: {_cc(self)} ch vukhi bua)\n"
        f"  ➜ {_cc(self)} ch info: Xem cấp cường hóa từng trang bị\n"
        f"  ➜ {_cc(self)} ch muabua [sl]: Mua Bùa Chúc Phúc\n\n"
        f"  💎 KHẢM NGỌC (TRẬN PHÁP):\n"
        f"  ➜ {_cc(self)} shop linhbao: Mua Linh Ngọc (VD: {_cc(self)} buy ngoc_hong)\n"
        f"  ➜ {_cc(self)} kham <vitri> <ma_ngoc>: Khảm Linh Ngọc (VD: {_cc(self)} kham vukhi hong)\n"
        f"  ➜ {_cc(self)} kham thao <vitri> / {_cc(self)} kham info\n\n"
        f"  💡 Gõ {_cc(self)} help để quay về danh mục chính."
    )
    self.replyMessageStyle(
        _msg_box("🎒", "CẨM NANG: TRANG BỊ & VẬT PHẨM", body),
        data, threadId, type, color="gr", title="", userId=userId
    )
def _help_thanhon(self, data, userId, threadId, type, p):
    item = _item_by_id(THANHON_MATERIAL_ID)
    mat_name = f"{item['emoji']} {item['name']}" if item else "Tinh Thể Sát Ý"
    body = (
        f"  🔮 THẦN HỒN DIỆN CẢNH ({len(THANHON_LEVELS)} Cấp):\n"
        f"  Tu luyện Thần Hồn giúp tăng Sát Thương/Kháng Thần Hồn và cộng thêm\n"
        f"  chỉ số Đạo Lộ bản thân.\n\n"
        f"  ➜ {_cc(self)} thanhon: Xem cấp Thần Hồn hiện tại & yêu cầu cấp kế tiếp\n"
        f"  ➜ {_cc(self)} thanhon tu: Thăng cấp Thần Hồn (tốn nguyên liệu)\n"
        f"  ➜ {_cc(self)} buy {THANHON_MATERIAL_ID} [SL]: Mua nguyên liệu {mat_name}\n\n"
        f"  💡 Gõ {_cc(self)} help kinhte để quay về mục Kinh Tế."
    )
    self.replyMessageStyle(
        _msg_box("🔮", "CẨM NANG: THẦN HỒN DIỆN CẢNH", body),
        data, threadId, type, color="gr", title="", userId=userId
    )
def _help_daugia(self, data, userId, threadId, type, p):
    parts = [
        ("🏛️ CHỢ ĐẤU GIÁ THIÊN ĐẠO\n", "c_15a85f,b,f_12"), (f"{DIV}\n", None),
        (f"  {_cc(self)} dg list", "b"), (": Xem danh sách vật phẩm đang niêm yết.\n", None),
        (f"  {_cc(self)} dg sell [ID] [Giá] [SL]", "b"), (": Niêm yết vật phẩm (SL mặc định 1).\n", None),
        (f"  {_cc(self)} dg buy [Mã]", "b"), (": Mua vật phẩm từ chợ theo Mã niêm yết.\n", None),
        (f"  {_cc(self)} dg huy [Mã]", "b"), (": Hủy niêm yết, rút vật phẩm về túi đồ.\n", None),
        (f"  {_cc(self)} dg cuatoi", "b"), (": Xem các vật phẩm ngươi đang niêm yết.\n\n", None),
        ("  ⚠️ QUY ĐỊNH KINH TẾ:\n", "b"),
        ("  • Thuế giao dịch: ", None), (f"{int(DAUGIA_TAX_PCT * 100)}%", "b"), (" (Người bán chịu, trừ khi bán thành công)\n", None),
        ("  • Phí niêm yết: ", None), (f"{int(DAUGIA_LISTING_PCT * 100)}%", "b"), (f" (Tối thiểu {_format_num(DAUGIA_LISTING_MIN)} LT, trừ ngay khi đăng)\n", None),
        ("  • Giá trần: ", None), (f"x{DAUGIA_PRICE_CEIL_MULT} giá Shop", "b"), (". Không hỗ trợ đồ VIP.\n", None),
        ("  • Tối đa: ", None), (f"{DAUGIA_MAX_LISTING} vật phẩm", "b"), (" niêm yết cùng lúc / người.\n\n", None),
        ("  💡 Ví dụ: ", None), (f"{_cc(self)} dg sell linhcao_1 50000 3", "b"), ("\n", None),
        (f"  Gõ {_cc(self)} help kinhte để quay về mục Kinh Tế.\n", None),
        (f"{DIV}", None),
    ]
    cursor = 0
    styles = []
    out = []
    for t, c in parts:
        if c == "b":
            styles.append({"start": cursor, "len": _dem_utf16(t), "st": "b,f_12"})
        elif c:
            styles.append({"start": cursor, "len": _dem_utf16(t), "st": c})
        out.append(t)
        cursor += _dem_utf16(t)
    full_text = "".join(out)
    style_json = json.dumps({"styles": styles, "ver": 0}) if styles else None
    msg = Message(text=full_text)
    if style_json:
        msg.style = style_json
    self.replyMessage(msg, data, threadId, type)
def _help_lenhnhanh(self, data, userId, threadId, type, p):
    parts = [
        ("⚡ LỆNH NHANH & PHÍM TẮT ⚡\n", "c_f7b503,b,f_12"), (f"{DIV}\n", None),
        ("🪄 Menu Chọn Nhanh Số:\n", "b"),
        (f"  Sau khi xem {_cc(self)} kho hoặc {_cc(self)} bicanh, đạo hữu không cần\n", None),
        ("  gõ lại lệnh dài mà chỉ cần gõ số thứ tự hiển thị trên màn hình!\n", None),
        ("  (Hiệu lực trong 5 phút).\n", None),
        ("  🎒 Túi đồ: ", None), (f"Gõ {_cc(self)} [số thứ tự]", "b"), (" để lập tức SỬ DỤNG hoặc TRANG BỊ vật phẩm.\n", None),
        ("  🏞️ Bí cảnh: ", None), (f"Gõ {_cc(self)} [số thứ tự]", "b"), (" để khởi hành đi bí cảnh đó.\n\n", None),
        ("🚀 Phím Tắt Lệnh (thay cho lệnh đầy đủ):\n", "b"),
        ("Cơ bản:\n", "b"),
        (f"  {_cc(self)} tu", "b"), (" = Tu luyện / Bế quan\n", None),
        (f"  {_cc(self)} tt", "b"), (" hoặc ", None), (f"{_cc(self)} i", "b"), (" = Xem trạng thái / chỉ số\n", None),
        (f"  {_cc(self)} db", "b"), (" hoặc ", None), (f"{_cc(self)} dp", "b"), (" = Đột phá cảnh giới\n", None),
        (f"  {_cc(self)} dd", "b"), (" = Điểm danh nhận Linh Thạch\n\n", None),
        ("Túi & Shop:\n", "b"),
        (f"  {_cc(self)} b", "b"), (" hoặc ", None), (f"{_cc(self)} kho", "b"), (" = Mở túi đồ\n", None),
        (f"  {_cc(self)} shop", "b"), (" = Mở cửa hàng\n", None),
        (f"  {_cc(self)} buy", "b"), (" = Mua vật phẩm theo ID\n", None),
        (f"  {_cc(self)} dg", "b"), (" = Mở Chợ Đấu Giá (mua bán giữa người chơi)\n\n", None),
        ("Thám Hiểm & Tính Năng:\n", "b"),
        (f"  {_cc(self)} bc", "b"), (" = Mở danh sách bí cảnh\n", None),
        (f"  {_cc(self)} pet", "b"), (" = Quản lý linh thú\n", None),
        (f"  {_cc(self)} cp", "b"), (" = Xem công pháp hiện tại\n", None),
        (f"  {_cc(self)} km", "b"), (" = Xem kinh mạch\n", None),
        (f"  {_cc(self)} hb", "b"), (" = Tông môn / Bang hội\n\n", None),
        ("Luyện Khí / Luyện Đan / Trận Pháp:\n", "b"),
        (f"  {_cc(self)} lk", "b"), (" = Mở tiệm rèn (luyện khí)\n", None),
        (f"  {_cc(self)} ld", "b"), (" = Mở lò luyện đan\n", None),
        (f"  {_cc(self)} ch", "b"), (" = Cường hóa trang bị\n", None),
        (f"  {_cc(self)} kham", "b"), (" = Khảm ngọc / trận pháp\n\n", None),
        ("💡 Ví dụ: ", None), ("thay vì gõ lệnh đầy đủ, đạo hữu chỉ cần gõ ", None), (f"{_cc(self)} tt", "b"), (" hoặc ", None), (f"{_cc(self)} i", "b"), (".\n", None),
        (f"{DIV}", None),
    ]
    cursor = 0
    styles = []
    out = []
    for t, c in parts:
        if c == "b":
            styles.append({"start": cursor, "len": _dem_utf16(t), "st": "b,f_12"})
        elif c:
            styles.append({"start": cursor, "len": _dem_utf16(t), "st": c})
        out.append(t)
        cursor += _dem_utf16(t)
    full_text = "".join(out)
    style_json = json.dumps({"styles": styles, "ver": 0}) if styles else None
    msg = Message(text=full_text)
    if style_json:
        msg.style = style_json
    self.replyMessage(msg, data, threadId, type)
def _repair_pet_bonus(uid, p):
    if not p or p.get("pet_bonus_synced"):
        return p
    pet_id = p.get("pet")
    if pet_id:
        pet = _item_by_id(pet_id)
        if pet:
            p["atk"] = p.get("atk", 10) + pet.get("atk_bonus", 0)
            p["def"] = p.get("def", 10) + pet.get("def_bonus", 0)
    p["pet_bonus_synced"] = True
    _save_player(uid, p)
    return p
LOIDAI_MAX_TICKETS = 20
LOIDAI_TARGET_TTL  = 300
LOIDAI_WIN_ELO     = (10, 20)
LOIDAI_LOSE_ELO    = (3, 8)
LOIDAI_ELO_FLOOR   = 500
LOIDAI_BOT_NAMES = [
    "Bạch Vô Trần", "ToaVong", "Lao Gia Bể", "Hắc Y Nhân", "Cuồng Đao Khách",
    "Vô Diện Nhân", "Ảnh Sát Thủ", "Băng Phách Tiên Tử", "Huyết Nguyệt Ma Quân",
    "Tàn Ảnh", "Thiết Diện Quỷ", "U Minh Lão Tổ",
]
LOIDAI_TITLES = [
    (0,    "Vô Danh Tiểu Tốt"),
    (1100, "Tân Binh Lôi Đài"),
    (1300, "Cao Thủ Nhất Phương"),
    (1600, "Tuyệt Đỉnh Cao Thủ"),
    (2000, "Đỉnh Phong Chiến Thần"),
]
TUONGDAI_DAOS = [
    ("chinh", "Chính Đạo"),
    ("ma",    "Ma Đạo"),
    ("nho",   "Nho Đạo"),
    ("quy",   "Quỷ Đạo"),
    ("yeu",   "Yêu Đạo"),
    ("lo",    "Lọ Đạo"),
]
VIENG_COST       = 1_000_000
VIENG_SHARE_PCT  = 0.5
VIENG_BUFFS = [
    {"name": "Sát Khí Cường Nộ",  "stat": "ATK", "pct": 10},
    {"name": "Thanh Y Khí Huyết", "stat": "HP",  "pct": 20},
    {"name": "Thần Tốc Chi Ấn",   "stat": "SPD", "pct": 15},
    {"name": "Hộ Thể Kim Cang",   "stat": "DEF", "pct": 15},
]
THULUC_THE_LUC_COST = 5
THULUC_DAILY_LIMIT  = 2
def _iter_all_players():
    out = []
    for fname in os.listdir(DATA_DIR):
        if fname.startswith("player_") and fname.endswith(".json"):
            uid = fname[7:-5]
            pl = _load_player(uid)
            if pl:
                out.append((uid, pl))
    return out
def _loidai_today_str():
    return time.strftime("%Y-%m-%d", time.localtime())
def _loidai_ensure(p):
    p.setdefault("loidai_elo", 1000)
    p.setdefault("loidai_wins", 0)
    p.setdefault("loidai_losses", 0)
    p.setdefault("loidai_targets", None)
    p.setdefault("thuluc_best", 0)
    p.setdefault("vieng_buff", None)
    today = _loidai_today_str()
    if p.get("loidai_tickets_date") != today:
        p["loidai_tickets_date"] = today
        p["loidai_tickets"] = LOIDAI_MAX_TICKETS
    p.setdefault("loidai_tickets", LOIDAI_MAX_TICKETS)
    return p
def _loidai_ranking():
    ranked = _iter_all_players()
    for _, pl in ranked:
        _loidai_ensure(pl)
    ranked.sort(key=lambda x: x[1].get("loidai_elo", 1000), reverse=True)
    return ranked
def _loidai_title_for(elo, is_rank1=False):
    if is_rank1:
        return "Thiên Hạ Bá Chủ"
    title = LOIDAI_TITLES[0][1]
    for threshold, name in LOIDAI_TITLES:
        if elo >= threshold:
            title = name
    return title
def _vieng_buff_bonus(p, stat):
    buff = p.get("vieng_buff")
    if not buff or buff.get("until", 0) < time.time():
        return 0.0
    if buff.get("stat") != stat:
        return 0.0
    return buff.get("pct", 0) / 100.0
def _loidai_combat_power(p):
    cp = _calc_combat_power(p)
    buff = p.get("vieng_buff")
    if buff and buff.get("until", 0) >= time.time():
        cp *= (1 + buff.get("pct", 0) / 100.0)
    return cp
def _cmd_loidai(self, data, userId, threadId, type, p):
    uid = str(userId)
    _loidai_ensure(p)
    _save_player(uid, p)
    ranking = _loidai_ranking()
    is_rank1 = bool(ranking) and ranking[0][0] == uid
    title = _loidai_title_for(p["loidai_elo"], is_rank1)
    parts = [
        ("⚔️ THIÊN HẠ LÔI ĐÀI - ẢO ẢNH TRANH PHONG ⚔️\n\n", f"{COLOR_RED}+b"),
        ("👤 Đấu Sĩ: ", None), (p['name'], "b"), ("\n", None),
        ("⭐ Điểm Cống Hiến (ELO): ", None), (str(p['loidai_elo']), f"{COLOR_ORANGE}+b"), ("\n", None),
        ("🎖️ Danh hiệu: ", None), (f"[{title}]", f"{COLOR_YELLOW}+b"), ("\n", None),
        ("🎫 Vé khiêu chiến còn lại: ", None),
        (f"{p['loidai_tickets']}/{LOIDAI_MAX_TICKETS}", f"{COLOR_GREEN}+b"), ("\n\n", None),
        (f"=> Tìm địch: {_cc(self)} timdich\n", None),
        (f"=> Bảng vàng: {_cc(self)} top loidai\n\n", None),
        ("💡 Thắng nhận Cống Hiến, Thua mất Rất ÍT điểm, Thủ offline không bị trừ điểm!", None),
    ]
    _reply_rich(self, data, userId, threadId, type, parts)
def _cmd_timdich(self, data, userId, threadId, type, p):
    uid = str(userId)
    _loidai_ensure(p)
    my_elo = p["loidai_elo"]
    my_cp  = _loidai_combat_power(p)
    names  = random.sample(LOIDAI_BOT_NAMES, 3)
    targets = []
    for name in names:
        diff  = random.randint(-60, 60)
        elo   = max(LOIDAI_ELO_FLOOR, my_elo + diff)
        power = my_cp * random.uniform(0.82, 1.18)
        targets.append({"name": name, "elo": elo, "power": power})
    p["loidai_targets"] = {"list": targets, "ts": int(time.time())}
    _save_player(uid, p)
    parts = [("🔮 HỆ THỐNG DO THÁM ẢO ẢNH 🔮\n\n", f"{COLOR_ORANGE}+b")]
    for i, t in enumerate(targets, 1):
        diff = t["elo"] - my_elo
        sign = "+" if diff >= 0 else ""
        diff_color = COLOR_GREEN if diff <= 0 else COLOR_RED
        parts.append((f"[{i}] Ảo Ảnh: ", None))
        parts.append((t['name'], "b"))
        parts.append(("\n  ➜ ELO: ", None))
        parts.append((str(t['elo']), f"{COLOR_YELLOW}+b"))
        parts.append((" (Chênh lệch: ", None))
        parts.append((f"{sign}{diff}", f"{diff_color}+b"))
        parts.append((")\n", None))
    parts.append(("\nĐạo hữu muốn xuất thủ với ai?\nGõ: ", None))
    parts.append((f"{_cc(self)} thachda [1/2/3]", f"{COLOR_ORANGE}+b"))
    _reply_rich(self, data, userId, threadId, type, parts)
def _cmd_thachda(self, data, userId, threadId, type, p, num_str):
    uid = str(userId)
    if _is_tu_tran(p):
        _reply_colored(self, data, userId, threadId, type, [(_tu_tran_guard_text(), COLOR_RED)])
        return
    _loidai_ensure(p)
    if not num_str or not num_str.isdigit() or int(num_str) not in (1, 2, 3):
        body = f"  Cần chọn đối thủ hợp lệ!\n\n  {_cc(self)} thachda [1/2/3]"
        self.replyMessageStyle(
            _msg_box("⚔️", "KHIÊU CHIẾN ẢO ẢNH", body),
            data, threadId, type, color="yl", title="", userId=userId
        )
        return
    cache = p.get("loidai_targets")
    if not cache or int(time.time()) - cache.get("ts", 0) > LOIDAI_TARGET_TTL:
        body = f"  Danh sách đối thủ đã hết hạn hoặc chưa có!\n\n  Dùng {_cc(self)} timdich để tìm lại."
        self.replyMessageStyle(
            _msg_box("⚔️", "KHIÊU CHIẾN ẢO ẢNH", body),
            data, threadId, type, color="yl", title="", userId=userId
        )
        return
    if p.get("loidai_tickets", 0) <= 0:
        body = f"  Đã hết vé khiêu chiến hôm nay! ({LOIDAI_MAX_TICKETS}/{LOIDAI_MAX_TICKETS} vé sẽ đầy lại vào ngày mai)"
        self.replyMessageStyle(
            _msg_box("🎫", "HẾT VÉ KHIÊU CHIẾN", body),
            data, threadId, type, color="yl", title="", userId=userId
        )
        return
    target = cache["list"][int(num_str) - 1]
    p["loidai_tickets"] -= 1
    max_hp    = 100
    my_power  = _loidai_combat_power(p) * random.uniform(0.85, 1.15)
    opp_power = target["power"] * random.uniform(0.85, 1.15)
    total     = max(1.0, my_power + opp_power)
    win       = my_power >= opp_power
    if win:
        loser_share = opp_power / total
        my_hp, opp_hp   = max(1, round(max_hp * (1 - loser_share))), 0
        my_dmg, opp_dmg = max_hp, round(max_hp * (1 - loser_share))
    else:
        winner_share    = my_power / total
        opp_hp, my_hp   = max(1, round(max_hp * winner_share)), 0
        opp_dmg, my_dmg = max_hp, round(max_hp * winner_share)
    gain = random.randint(*LOIDAI_WIN_ELO)
    loss = random.randint(*LOIDAI_LOSE_ELO)
    if win:
        p["loidai_elo"]  = p.get("loidai_elo", 1000) + gain
        p["loidai_wins"] = p.get("loidai_wins", 0) + 1
        winner_name = p["name"]
        reason = "Đánh bại đối thủ hoàn toàn (đối thủ cạn kiệt sinh lực)!"
    else:
        p["loidai_elo"]    = max(LOIDAI_ELO_FLOOR, p.get("loidai_elo", 1000) - loss)
        p["loidai_losses"] = p.get("loidai_losses", 0) + 1
        winner_name = target["name"]
        reason = "Ảo Ảnh của đối thủ quá mạnh, đạo hữu cạn kiệt sinh lực!"
    _save_player(uid, p)
    win_color = COLOR_GREEN if win else COLOR_RED
    parts = [
        (f"⚔️ QUYẾT CHIẾN: {p['name']} vs {target['name']} ⚔️\n\n", f"{COLOR_ORANGE}+b"),
        ("--- Hiệp 1 ---\n\n", "b"),
        ("📜 [KẾT QUẢ SAU 1 HIỆP]\n", "b"),
        ("🥊 ", None), (p['name'], "b"), (": Còn ", None), (f"{my_hp} HP", f"{COLOR_YELLOW}+b"),
        (" | Tổng sát thương gây ra: ", None), (str(my_dmg), COLOR_ORANGE), ("\n", None),
        ("🛡️ ", None), (target['name'], "b"), (": Còn ", None), (f"{opp_hp} HP", f"{COLOR_YELLOW}+b"),
        (" | Tổng sát thương gây ra: ", None), (str(opp_dmg), COLOR_ORANGE), ("\n\n", None),
        ("🏆 ", None), (f"{winner_name} CHIẾN THẮNG!", f"{win_color}+b"), ("\n", None),
        ("ℹ️ Lý do: ", None), (reason, None), ("\n\n", None),
    ]
    if win:
        parts.append((f"✅ THẮNG LỢI VẺ VANG!\n🎉 {target['name']} không phải đối thủ của ngươi!\n", f"{COLOR_GREEN}+b"))
        parts.append(("📈 Được cộng: ", None))
        parts.append((f"+{gain} Điểm Lôi Đài!", f"{COLOR_GREEN}+b"))
        parts.append((f" (Hiện tại: {p['loidai_elo']} Đ)\n\n", None))
    else:
        parts.append((f"❌ THẤT BẠI THẢM HẠI!\n😵 Ảo Ảnh của {target['name']} quá mạnh, đạo hữu bị đánh văng khỏi Lôi Đài!\n", f"{COLOR_RED}+b"))
        parts.append(("📉 Bị trừ: ", None))
        parts.append((f"-{loss} Điểm Lôi Đài!", f"{COLOR_RED}+b"))
        parts.append((f" (Hiện tại: {p['loidai_elo']} Đ)\n\n", None))
    parts.append(("🎫 Vé khiêu chiến còn lại: ", None))
    parts.append((f"{p['loidai_tickets']}/{LOIDAI_MAX_TICKETS}", f"{COLOR_YELLOW}+b"))
    _reply_rich(self, data, userId, threadId, type, parts)
def _cmd_loidai_top(self, data, userId, threadId, type):
    ranked = _loidai_ranking()[:10]
    if not ranked:
        self.replyMessageStyle("Chưa ai tham gia Lôi Đài!", data, threadId, type, color="yl", title="", userId=userId)
        return
    medals = ["🥇", "🥈", "🥉"]
    parts = [("🏆 BẢNG VÀNG THIÊN HẠ - LÔI ĐÀI ẢO ẢNH 🏆\n\n", f"{COLOR_ORANGE}+b")]
    for i, (ruid, rp) in enumerate(ranked):
        medal = medals[i] if i < 3 else f"{i+1}."
        elo   = rp.get("loidai_elo", 1000)
        title = _loidai_title_for(elo, is_rank1=(i == 0))
        parts.append((f"  {medal} ", None))
        parts.append((rp['name'], "b"))
        parts.append((" — ", None))
        parts.append((f"{elo} Đ", f"{COLOR_RED}+b"))
        parts.append((f" [{title}]\n", f"{COLOR_YELLOW}"))
    _reply_rich(self, data, userId, threadId, type, parts)
def _cmd_tuongdai(self, data, userId, threadId, type):
    all_players = _all_players_sorted()
    parts = [("🗿 THÁNH ĐỊA TƯỢNG ĐÀI - LỤC ĐẠI CHÍ TÔN 🗿\n\n", f"{COLOR_ORANGE}+b")]
    for i, (dao_key, dao_name) in enumerate(TUONGDAI_DAOS, 1):
        champion = next((pl for _, pl in all_players if pl.get("dao") == dao_key), None)
        parts.append((f"[{i}] ", None))
        if champion:
            realm = _get_realm(champion.get("realm", 0), dao_key)
            tang  = champion.get("tang", 1)
            parts.append((f"{dao_name} Chí Tôn: ", f"{COLOR_ORANGE}+b"))
            parts.append((champion['name'], "b"))
            parts.append((f"\n    Tu vi: {realm['name']} Tầng {tang}\n\n", COLOR_YELLOW))
        else:
            parts.append((f"{dao_name}: ", f"{COLOR_ORANGE}+b"))
            parts.append(("Chưa có ai xưng bá\n\n", None))
    parts.append((f"(Thắp nhang viếng bái: {_cc(self)} vieng [1-6]. Phí: ", None))
    parts.append((f"{_format_vn(VIENG_COST)} LT", f"{COLOR_GREEN}+b"))
    parts.append((f". Tôn sư nhận {int(VIENG_SHARE_PCT * 100)}% tiền cúng dường)", None))
    _reply_rich(self, data, userId, threadId, type, parts)
def _cmd_vieng(self, data, userId, threadId, type, p, num_str):
    uid = str(userId)
    if not num_str or not num_str.isdigit() or not (1 <= int(num_str) <= len(TUONGDAI_DAOS)):
        body = f"  Nhập sai cú pháp! Hãy dùng: {_cc(self)} vieng [1-{len(TUONGDAI_DAOS)}]"
        self.replyMessageStyle(
            _msg_box("⚠️", "DÂNG HƯƠNG TƯỢNG ĐÀI", body),
            data, threadId, type, color="yl", title="", userId=userId
        )
        return
    dao_key, dao_name = TUONGDAI_DAOS[int(num_str) - 1]
    if p.get("stones", 0) < VIENG_COST:
        body = f"  Cúng dường Chí Tôn ít nhất cần {_format_vn(VIENG_COST)} Linh Thạch. Hãy cày thêm!"
        self.replyMessageStyle(
            _msg_box("💸", "DÂNG HƯƠNG TƯỢNG ĐÀI", body),
            data, threadId, type, color="yl", title="", userId=userId
        )
        return
    all_players = _all_players_sorted()
    champion = next(((cuid, pl) for cuid, pl in all_players if pl.get("dao") == dao_key), None)
    if not champion:
        body = f"  🗿 Tượng đài {dao_name} này chưa có Chí Tôn tọa trấn!"
        self.replyMessageStyle(
            _msg_box("⚠️", "DÂNG HƯƠNG TƯỢNG ĐÀI", body),
            data, threadId, type, color="yl", title="", userId=userId
        )
        return
    champ_uid, champ_p = champion
    p["stones"] -= VIENG_COST
    buff = dict(random.choice(VIENG_BUFFS))
    now_t = time.localtime()
    end_of_day = int(time.mktime((now_t.tm_year, now_t.tm_mon, now_t.tm_mday, 23, 59, 59, 0, 0, -1)))
    buff["until"] = end_of_day
    p["vieng_buff"] = buff
    share = int(VIENG_COST * VIENG_SHARE_PCT)
    if champ_uid != uid:
        champ_p["stones"] = champ_p.get("stones", 0) + share
        _save_player(champ_uid, champ_p)
    else:
        p["stones"] += share
    _save_player(uid, p)
    parts = [
        ("🙏 Đạo hữu thành tâm thành ý thả ", None),
        (f"{_format_vn(VIENG_COST)} LT", f"{COLOR_ORANGE}+b"),
        (" vào hòm công đức trước tượng ", None),
        (champ_p['name'], "b"),
        (f" ({dao_name}).\n", COLOR_ORANGE),
        ("✨ Tượng đá phát sáng! Đạo hữu được ban phước ", None),
        (f"[{buff['name']}]", f"{COLOR_YELLOW}+b"),
        (", Cộng ", None),
        (f"{buff['pct']}% {buff['stat']}", f"{COLOR_GREEN}+b"),
        (" trong hôm nay.\n", None),
        (f"(Vị Chí Tôn ở phương xa mỉm cười nhận vào túi {_format_num(share)} LT)", None),
    ]
    _reply_rich(self, data, userId, threadId, type, parts)
def _cmd_thuluc(self, data, userId, threadId, type, p):
    uid = str(userId)
    if _is_tu_tran(p):
        _reply_colored(self, data, userId, threadId, type, [(_tu_tran_guard_text(), COLOR_RED)])
        return
    _loidai_ensure(p)
    p = _sync_the_luc(p)
    today = _loidai_today_str()
    if p.get("thuluc_daily_date") != today:
        p["thuluc_daily_date"]  = today
        p["thuluc_daily_count"] = 0
    if p.get("thuluc_daily_count", 0) >= THULUC_DAILY_LIMIT:
        body = f"  Hôm nay ngươi đã thử sức đủ {THULUC_DAILY_LIMIT} lần rồi!\n  Thạch Bi cần thời gian bình ổn, mai quay lại nhé."
        self.replyMessageStyle(_msg_box("⏳", "THẠCH BI HỖN ĐỘN", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    if p.get("the_luc", BICANH_THELUC_MAX) < THULUC_THE_LUC_COST:
        body = f"🔋 Thể lực không đủ! Cần {THULUC_THE_LUC_COST} TL, ngươi còn {p.get('the_luc', 0)} TL."
        self.replyMessageStyle(body, data, threadId, type, color="yl", title="", userId=userId)
        return
    p["the_luc"] -= THULUC_THE_LUC_COST
    p["thuluc_daily_count"] = p.get("thuluc_daily_count", 0) + 1
    cp   = _loidai_combat_power(p)
    crit = random.random() < 0.08
    mult = random.uniform(2.5, 4.0) if crit else random.uniform(0.7, 1.4)
    dmg  = max(1, int(cp * mult / 10))
    is_record = dmg > p.get("thuluc_best", 0)
    if is_record:
        p["thuluc_best"] = dmg
    _save_player(uid, p)
    luot_con_lai = THULUC_DAILY_LIMIT - p["thuluc_daily_count"]
    record_line = (
        f"🌟 Đột phá bạo kích! Kỷ lục cá nhân mới của Đạo hữu là [{_format_num(dmg)}] sát thương!\n"
        if is_record else ""
    )
    parts = [
        ("💥 THẠCH BI HỖN ĐỘN:\n", f"{COLOR_ORANGE}+b"),
        ("Đạo hữu vung toàn lực giáng một đòn chí mạng vào Thạch Bi!\n", None),
        ("=> Gây ra ", None), (f"{_format_num(dmg)} sát thương!", f"{COLOR_RED}+b"), ("\n", None),
    ]
    if is_record:
        parts.append((record_line, f"{COLOR_GREEN}+b"))
    parts.append((f"(Tiêu hao {THULUC_THE_LUC_COST} Thể Lực, không nhận Linh Khí)\n", COLOR_YELLOW))
    parts.append((f"Lượt thử hôm nay còn lại: {luot_con_lai}/{THULUC_DAILY_LIMIT}", None))
    _reply_rich(self, data, userId, threadId, type, parts)
def _cmd_thuluc_top(self, data, userId, threadId, type):
    players = [(uid, pl) for uid, pl in _iter_all_players() if pl.get("thuluc_best", 0) > 0]
    players.sort(key=lambda x: x[1].get("thuluc_best", 0), reverse=True)
    top = players[:10]
    if not top:
        self.replyMessageStyle("Chưa ai lưu danh trên Thạch Bi!", data, threadId, type, color="yl", title="", userId=userId)
        return
    medals = ["🥇", "🥈", "🥉"]
    parts = [("🎯 BẢNG VÀNG TOP SÁT THƯƠNG - THẠCH BI HỖN ĐỘN 🎯\n\n", f"{COLOR_ORANGE}+b")]
    for i, (ruid, rp) in enumerate(top):
        medal = medals[i] if i < 3 else f"{i+1}."
        parts.append((f"  {medal} ", None))
        parts.append((rp['name'], "b"))
        parts.append((" — ", None))
        parts.append((f"{_format_num(rp.get('thuluc_best', 0))} sát thương\n", f"{COLOR_RED}+b"))
    _reply_rich(self, data, userId, threadId, type, parts)
def _help_pk(self, data, userId, threadId, type, p):
    cc = _cc(self)
    parts = [
        ("⚔️ PK THÁCH ĐẤU ⚔️\n\n", f"{COLOR_ORANGE}+b"),
        ("+ THÁCH ĐẤU:\n", "b"),
        ("- ", None), (f"{cc} pk @người", f"{COLOR_YELLOW}+b"), (" : Thách đấu người chơi khác (đặt cược Linh Thạch)\n", None),
        ("- ", None), (f"{cc} chapthu", f"{COLOR_YELLOW}+b"), (" : Chấp thuận lời thách đấu\n", None),
        ("- ", None), (f"{cc} tuchoi", f"{COLOR_YELLOW}+b"), (" : Từ chối lời thách đấu\n", None),
        ("⚠️ Cách biệt ≥3 tiểu cảnh giới có thể bị UY ÁP GIẾT NGƯỜI, cẩn thận trước khi ra tay!\n\n", f"{COLOR_RED}+b"),
        ("+ XEM SỨC MẠNH:\n", "b"),
        ("- ", None), (f"{cc} i", f"{COLOR_GREEN}+b"), (" : Chỉ số chiến đấu (ATK/DEF/HP/SPD/LUCK/CRIT)\n", None),
        ("- ", None), (f"{cc} status", f"{COLOR_GREEN}+b"), (" : Hồ sơ tu sĩ tổng quan\n", None),
        ("- ", None), (f"{cc} pk top", f"{COLOR_GREEN}+b"), (" : 🏆 BXH Cao Thủ theo điểm PK\n\n", None),
        ("+ ĐẤU TRƯỜNG & TÔNG MÔN:\n", "b"),
        ("- ", None), (f"{cc} help loidai", f"{COLOR_GREEN}+b"), (" : ⚔️ Lôi Đài, Tượng Đài, Thạch Bi\n", None),
        ("- ", None), (f"{cc} sect tuyenchien [ID_vùng]", f"{COLOR_GREEN}+b"), (" : Tuyên chiến Tông Môn địch\n", None),
        ("- ", None), (f"{cc} sect congkich [ID_vùng]", f"{COLOR_GREEN}+b"), (" : Công thành chiếm lãnh địa\n\n", None),
        ("💡 Gõ ", None), (f"{cc} help", f"{COLOR_ORANGE}+b"), (" để quay về danh mục chính.", None),
    ]
    _reply_rich(self, data, userId, threadId, type, parts)
def _help_loidai(self, data, userId, threadId, type, p):
    body = (
        f"⚔️ ĐẤU TRƯỜNG & TRANH PHONG ⚔️\n\n"
        f"+ LÔI ĐÀI ẢO ẢNH:\n"
        f"- {_cc(self)} loidai - Xem hồ sơ đấu sĩ, ELO và cấp bậc\n"
        f"- {_cc(self)} timdich - Tìm kiếm đối thủ Ảo Ảnh xứng tầm\n"
        f"- {_cc(self)} thachda [1/2/3] - Khiêu chiến đối thủ đã tìm thấy\n"
        f"- {_cc(self)} top loidai - Bảng Vàng Thiên Hạ (Nhận lương tuần)\n\n"
        f"+ TÔN VINH & THUẾ TƯỢNG ĐÀI:\n"
        f"- {_cc(self)} tuongdai - Xem 6 vị Đỉnh Cấp mỗi hệ phái\n"
        f"- {_cc(self)} vieng [1-6] - Dâng hương Tượng Đài (Phí 1M, nhận Buff hiếm)\n"
        f"- {_cc(self)} thuluc - Thử thách sức mạnh bản thân trên Thạch Bi\n"
        f"- {_cc(self)} thuluc top - Bảng vàng Top Sát Thương toàn server"
    )
    self.replyMessageStyle(body, data, threadId, type, color="gr", title="", userId=userId)
def _cmd_dangky(self, data, userId, threadId, type, p, args):
    uid = str(userId)
    if len(args) < 2:
        body = (
            f"  Cách dùng: {_cc(self)} dangky <tên> <mật khẩu>\n"
            f"  VD: {_cc(self)} dangky ThanhTuu abc123\n\n"
            f"  Tên đăng nhập sẽ thay tên Zalo ở hồ sơ tu tiên."
        )
        self.replyMessageStyle(_msg_box("💡", "ĐĂNG KÝ HỘ CHIẾU", body),
                                data, threadId, type, color="or", title="", userId=userId)
        return
    name = args[0].strip()
    password = " ".join(args[1:]).strip()
    if not (3 <= len(name) <= 20):
        return self.replyMessageStyle(
            _msg_box("⚠️", "ĐĂNG KÝ HỘ CHIẾU", "  Tên đăng nhập phải từ 3-20 ký tự."),
            data, threadId, type, color="yl", title="", userId=userId
        )
    if not re.match(r'^[A-Za-z0-9_\u00C0-\u1EF9 ]+$', name):
        return self.replyMessageStyle(
            _msg_box("⚠️", "ĐĂNG KÝ HỘ CHIẾU", "  Tên đăng nhập chỉ được chứa chữ/số/dấu gạch dưới."),
            data, threadId, type, color="yl", title="", userId=userId
        )
    if len(password) < 4:
        return self.replyMessageStyle(
            _msg_box("⚠️", "ĐĂNG KÝ HỘ CHIẾU", "  Mật khẩu phải từ 4 ký tự trở lên."),
            data, threadId, type, color="yl", title="", userId=userId
        )
    salt = uid
    pass_hash = hashlib.sha256(f"{salt}:{password}".encode("utf-8")).hexdigest()
    p["login_name"] = name
    p["login_pass_hash"] = pass_hash
    p["login_registered_at"] = int(time.time())
    _save_player(uid, p)
    body = (
        f"  Đã đăng ký hộ chiếu tu tiên thành công!\n\n"
        f"  👤 Tên đăng nhập: {name}\n"
        f"  🔒 Mật khẩu: đã lưu (không hiển thị lại)\n\n"
        f"  Dùng {_cc(self)} tt để xem hồ sơ với tên mới."
    )
    self.replyMessageStyle(_msg_box("✅", "ĐĂNG KÝ HỘ CHIẾU", body),
                            data, threadId, type, color="gr", title="", userId=userId)
def _tutien_command_impl(self, message, data, userId, threadId, type):
    uid  = str(userId)
    raw  = (getattr(message, "text", "") or "").strip()
    parts = raw.split()
    args  = parts[1:] if len(parts) > 1 else []
    sub   = args[0].lower() if args else ""
    p = _load_player(uid)
    if p:
        p = _repair_pet_bonus(uid, p)
        if _thien_dao_kiem_tra(p):
            _save_player(uid, p)
            _reply_colored(self, data, userId, threadId, type, [
                ("⚡ THIÊN ĐẠO GIÁNG TỘI ⚡\n", f"{COLOR_RED}+b"),
                (f"{DIV}\n", None),
                ("Thiên Đạo phát hiện tu vi của ngươi tồn tại dữ liệu trái quy luật (nghi vấn bug/gian lận Linh Khí)!\n", COLOR_RED),
                ("Thiên uy giáng xuống: toàn bộ Linh Khí bị xóa sạch, tu vi rớt thẳng về Phàm Nhân để thanh tẩy nghiệp lực.\n", COLOR_RED),
                (f"{DIV}\n", None),
                (f"💡 Linh Thạch và vật phẩm trong kho không bị ảnh hưởng. Dùng {_cc(self)} tt để xem lại hồ sơ.", COLOR_YELLOW),
            ])
            return
    mentions = extractUids(data)
    if sub in ("start", "bắt đầu", "batdau", ""):
        if sub == "" and not p:
            _cmd_help(self, data, userId, threadId, type, p)
        elif sub == "" and p:
            _cmd_thongtin(self, data, userId, threadId, type, p)
        else:
            _cmd_start(self, data, userId, threadId, type, p)
        return
    if not p and sub not in ("help", "?", "h", "hd", "huongdan"):
        body = (
            f"  Ngươi chưa bắt đầu hành trình tu tiên!\n\n"
            f"  Dùng {_cc(self)} start để bắt đầu."
        )
        self.replyMessageStyle(
            _msg_box("⚠️", "CHƯA BẮT ĐẦU", body),
            data, threadId, type, color="yl", title="", userId=userId
        )
        return
    if sub in ("ok", "huy") and uid in TOWER_PET_PENDING:
        _cmd_thu_phuc_pet(self, data, userId, threadId, type, p, sub)
        return
    if sub == "ok" and uid in PK_PENDING:
        _cmd_chapthu(self, data, userId, threadId, type, p)
        return
    if sub.isdigit() and (uid in BICANH_LAST_LIST or uid in KHO_LAST_LIST):
        bc_ts  = BICANH_LAST_LIST.get(uid, {}).get("ts", -1)
        kho_ts = KHO_LAST_LIST.get(uid, {}).get("ts", -1)
        if kho_ts >= bc_ts:
            if _cmd_kho_quick(self, data, userId, threadId, type, p, sub):
                return
            if uid in BICANH_LAST_LIST:
                _cmd_bicanh_quick(self, data, userId, threadId, type, p, sub)
                return
        else:
            _cmd_bicanh_quick(self, data, userId, threadId, type, p, sub)
            return
    if sub in ("tuluy", "tu", "tuluyện"):
        _cmd_tuluy(self, data, userId, threadId, type, p)
    elif sub in ("start", "bequan", "beq"):
        _cmd_bq_start(self, data, userId, threadId, type, p)
    elif sub in ("stop", "xuatquan", "xq"):
        _cmd_bq_stop(self, data, userId, threadId, type, p)
    elif sub in ("db", "dotpha", "đotpha", "breakthrough"):
        _cmd_dotpha_info(self, data, userId, threadId, type, p)
    elif sub == "dp":
        _cmd_dp(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("infogif", "gifinfo", "tlgif"):
        _cmd_toggle_infogif(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("tt", "thongtin", "info", "stat", "status"):
        if mentions:
            target_uid = str(mentions[0])
            target_p = _load_player(target_uid)
            if not target_p:
                self.replyMessageStyle(_msg_box("❌","THÔNG TIN",f"  Đạo hữu đó chưa bắt đầu tu tiên!"),data,threadId,type,color="r",title="",userId=userId)
            else:
                _cmd_thongtin(self, data, userId, threadId, type, p, target_p=target_p, target_uid=target_uid)
        else:
            _cmd_thongtin(self, data, userId, threadId, type, p)
    elif sub in ("dangky", "register"):
        _cmd_dangky(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("i", "chiso", "cs"):
        if mentions:
            target_uid = str(mentions[0])
            target_p = _load_player(target_uid)
            if not target_p:
                self.replyMessageStyle(_msg_box("❌","CHỈ SỐ",f"  Đạo hữu đó chưa bắt đầu tu tiên!"),data,threadId,type,color="r",title="",userId=userId)
            else:
                _cmd_chiso(self, data, userId, threadId, type, p, target_p=target_p, target_uid=target_uid)
        else:
            _cmd_chiso(self, data, userId, threadId, type, p)
    elif sub in ("shop", "cua", "hang"):
        _cmd_shop(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("buy", "mua"):
        _cmd_buy(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("mine", "khai", "dao", "khaithac"):
        _cmd_mine(self, data, userId, threadId, type, p)
    elif sub in ("pk", "fight", "pvp", "danh", "thach"):
        sub2 = args[1].lower() if len(args) > 1 else ""
        if sub2 in ("ok", "chapthu", "chapnhan", "accept", "ct"):
            _cmd_chapthu(self, data, userId, threadId, type, p)
        elif sub2 in ("top", "bxh", "rank", "xephang"):
            sub3 = args[2].lower() if len(args) > 2 else ""
            period = "daily" if sub3 in ("daily", "ngay", "ngày", "today", "homnay") else "all"
            _cmd_pk_top(self, data, userId, threadId, type, p, period=period)
        else:
            _cmd_pk(self, data, userId, threadId, type, p, mentions)
    elif sub in ("chapthu", "chapnhan", "accept", "ct"):
        _cmd_chapthu(self, data, userId, threadId, type, p)
    elif sub in ("tuchoi", "refuse", "deny", "tc"):
        _cmd_tuchoi(self, data, userId, threadId, type, p)
    elif sub in ("kho", "inventory", "bag", "tui", "b"):
        page, _rest = _parse_shop_page(args[1:])
        if mentions:
            target_uid = str(mentions[0])
            target_p = _load_player(target_uid)
            if not target_p:
                self.replyMessageStyle(_msg_box("❌","KHO ĐỒ",f"  Đạo hữu đó chưa bắt đầu tu tiên!"),data,threadId,type,color="r",title="",userId=userId)
            else:
                _cmd_kho(self, data, userId, threadId, type, p, target_p=target_p, page=page)
        else:
            _cmd_kho(self, data, userId, threadId, type, p, page=page)
    elif sub in ("sd", "dung", "use", "sudung"):
        _cmd_sudung(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("trangbi", "eq", "dungvk", "usevk"):
        _cmd_trangbi_use(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("pet",):
        _cmd_pet(self, data, userId, threadId, type, p, args[1:], mentions)
    elif sub in DAO_PATHS:
        _cmd_nhapdao(self, data, userId, threadId, type, p, sub)
    elif sub in ("diemdanh", "daily", "dd"):
        _cmd_diemdanh(self, data, userId, threadId, type, p)
    elif sub in ("titles", "title", "danhhieu", "dh"):
        _cmd_titles(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("hb", "bang", "guild", "sect", "tongmon"):
        _cmd_bang(self, data, userId, threadId, type, p, args[1:], mentions)
    elif sub in ("bxh", "rank", "top", "xephang"):
        if len(args) > 1 and args[1].lower() in ("loidai", "loi_dai"):
            _cmd_loidai_top(self, data, userId, threadId, type)
        else:
            _cmd_bxh(self, data, userId, threadId, type)
    elif sub in ("loidai",):
        _cmd_loidai(self, data, userId, threadId, type, p)
    elif sub in ("timdich",):
        _cmd_timdich(self, data, userId, threadId, type, p)
    elif sub in ("thachda",):
        _cmd_thachda(self, data, userId, threadId, type, p, args[1] if len(args) > 1 else "")
    elif sub in ("tuongdai",):
        _cmd_tuongdai(self, data, userId, threadId, type)
    elif sub in ("vieng",):
        _cmd_vieng(self, data, userId, threadId, type, p, args[1] if len(args) > 1 else "")
    elif sub in ("thuluc",):
        if len(args) > 1 and args[1].lower() == "top":
            _cmd_thuluc_top(self, data, userId, threadId, type)
        else:
            _cmd_thuluc(self, data, userId, threadId, type, p)
    elif sub in ("leothap", "lt", "leo"):
        _cmd_leothap(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("soithap", "st", "soi"):
        _cmd_soithap(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("bxhthap", "bxht", "rankthap"):
        _cmd_bxhthap(self, data, userId, threadId, type)
    elif sub in ("thap", "tuluyenthap"):
        _cmd_thap(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("help", "?", "h", "hd", "huongdan"):
        _cmd_help(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("boss",):
        _cmd_boss(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("bicanh", "bc"):
        _cmd_bicanh(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("dihoa", "dh"):
        _cmd_dihoa(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("wiki",):
        _cmd_wiki(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("cp", "congphap", "bikip", "taikinh"):
        _cmd_congphap(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("km", "kinhmach"):
        _cmd_kinhmach(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("tranphap", "tp"):
        _cmd_tranphap(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("luanhoi",):
        _cmd_luanhoi(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("phithang",):
        _cmd_phithang(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("ch", "cuonghoa", "upgrade"):
        _cmd_cuonghoa(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("kham", "khamngoc"):
        _cmd_khamngoc(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("bmpb",):
        _cmd_bmpb(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("luyenkhi", "lk"):
        _cmd_luyenkhi(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("phude",):
        _cmd_phude(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("vongquay", "vq"):
        _cmd_vongquay(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("thanhon",):
        _cmd_thanhon(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("dg", "daugia"):
        _cmd_daugia(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("luyendan", "ld"):
        _cmd_luyendan(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("bando", "map"):
        _cmd_bando(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("dichuyen", "dc", "di"):
        _cmd_dichuyen(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("khampha", "kp", "explore"):
        _cmd_khampha(self, data, userId, threadId, type, p)
    elif sub in ("set",):
        _cmd_set(self, data, userId, threadId, type, p, args[1:], mentions=mentions)
    elif sub in ("truyentong",):
        _cmd_truyentong(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("thuthap", "thu"):
        _cmd_thuthap(self, data, userId, threadId, type, p)
    elif sub in ("tracuu", "tc", "search", "tra"):
        _cmd_tracuu(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("tinbao",):
        _cmd_tinbao(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("thienvan", "thoitiet", "tv"):
        _cmd_thienvan(self, data, userId, threadId, type, p)
    elif sub in ("merchant", "thuongnhan"):
        _cmd_merchant(self, data, userId, threadId, type, p)
    elif sub in ("choden",):
        _cmd_choden(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("bothi",):
        _cmd_bothi(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("lukhach",):
        _cmd_lukhach(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("doi", "doilt", "exchange"):
        _cmd_doi(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("tubao", "tubaotuvi", "reset"):
        _cmd_tubao(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("pay", "chuyenlt", "tll"):
        _cmd_pay(self, data, userId, threadId, type, p, args[1:], mentions)
    else:
        body = (
            f"  Lệnh '{sub}' không tồn tại!\n\n"
            f"  Dùng {_cc(self)} help để xem hướng dẫn."
        )
        self.replyMessageStyle(
            _msg_box("❓", "LỆNH KHÔNG HỢP LỆ", body),
            data, threadId, type, color="yl", title="", userId=userId
        )
TUTIEN_PROCESSING_LOCK = threading.Lock()
TUTIEN_PROCESSING_UIDS = set()
RATE_LIMIT_WINDOW = 3
RATE_LIMIT_MAX = 6
RATE_LIMIT_PENALTY = 7
TUTIEN_RATE_LOCK = threading.Lock()
TUTIEN_RATE_LOG = {}
TUTIEN_RATE_COOLDOWN_UNTIL = {}
def _tutien_rate_limit_check(uid):
    now = time.time()
    with TUTIEN_RATE_LOCK:
        until = TUTIEN_RATE_COOLDOWN_UNTIL.get(uid, 0)
        if until > now:
            return False, until - now
        log = [t for t in TUTIEN_RATE_LOG.get(uid, []) if now - t <= RATE_LIMIT_WINDOW]
        log.append(now)
        if len(log) > RATE_LIMIT_MAX:
            TUTIEN_RATE_COOLDOWN_UNTIL[uid] = now + RATE_LIMIT_PENALTY
            TUTIEN_RATE_LOG[uid] = []
            return False, float(RATE_LIMIT_PENALTY)
        TUTIEN_RATE_LOG[uid] = log
        return True, 0.0
def tutienCommand(self, message, data, userId, threadId, type):
    uid = str(userId)
    allowed, remain = _tutien_rate_limit_check(uid)
    if not allowed:
        body = f"  Đạo hữu thao tác quá nhanh! Tạm khoá lệnh tu tiên trong {math.ceil(remain)} giây."
        self.replyMessageStyle(
            _msg_box("⏳", "THAO TÁC QUÁ NHANH", body),
            data, threadId, type, color="r", title="", userId=userId
        )
        return
    with TUTIEN_PROCESSING_LOCK:
        busy = uid in TUTIEN_PROCESSING_UIDS
        if not busy:
            TUTIEN_PROCESSING_UIDS.add(uid)
    if busy:
        body = "  Thao tác trước của Đạo hữu vẫn đang được xử lý, xin chờ trong giây lát rồi thử lại!"
        self.replyMessageStyle(
            _msg_box("⚠️", "HỆ THỐNG THIÊN ĐẠO ĐANG XỬ LÝ", body),
            data, threadId, type, color="yl", title="", userId=userId
        )
        return
    try:
        return _tutien_command_impl(self, message, data, userId, threadId, type)
    finally:
        with TUTIEN_PROCESSING_LOCK:
            TUTIEN_PROCESSING_UIDS.discard(uid)
dependencies = {
    "name":        "tutien",
    "permission":  0,
    "cooldown":    0,
    "description": "Game tu tiên nhập vai - Thiên Đạo Chi Lộ",
    "alias":       ["tt", "thiendao", "start", "tuluyen"],
    "main":        tutienCommand,
}