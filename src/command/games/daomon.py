from app.core.index import *
import os
import sys as _sys
import random
import time
import math
import json
import bisect
_DAOMON_DIR = os.path.dirname(os.path.abspath(__file__))
if _DAOMON_DIR not in _sys.path:
    _sys.path.insert(0, _DAOMON_DIR)
try:
    from tutien import (
        _load_player, _save_player, _new_player,
        _cmd_dangky, _cmd_start, _cmd_bq_start, _cmd_bq_stop, _cmd_chiso, _cmd_thongtin,
        _cmd_bando, _cmd_dichuyen, _cmd_pk, _cmd_chapthu, _cmd_tuchoi,
        _cmd_shop, _cmd_buy, _cmd_boss, _cmd_bmpb, _cmd_kho, _cmd_sudung,
        _cmd_bxh, _cmd_diemdanh, _cmd_mine, _cmd_congphap, _cmd_khampha,
        _cmd_tracuu, _cmd_wiki, _cmd_daugia,
        _cmd_trangbi_use, _cmd_buy,
        _msg_box, _reply_colored, _reply_colored_big, _reply_success_gon, _cc, DIV, _dem_utf16,
        COLOR_RED, COLOR_GREEN, COLOR_YELLOW, COLOR_ORANGE,
        _equip_slot_text, _realm_name_with_tang,
        PHAO_BAO_SHOP, DAN_DUOC_SHOP, NGUYEN_LIEU_ITEMS,
        _EQUIP_SLOT_ID_OVERRIDE,
        _item_by_id, _item_currency, _player_currency, _currency_label,
        _parse_shop_page_strict, _parse_shop_args,
        _shop_item_row_v2, _format_num,
    )
    _TUTIEN_IMPORT_ERROR = None
except Exception as _e:
    _TUTIEN_IMPORT_ERROR = f"{type(_e).__name__}: {_e}"
    print(f"[DaoMon] Lỗi import tutien.py: {_TUTIEN_IMPORT_ERROR}")
des = {
    'version': "0.2.0",
    'credits': "taipham",
    'description': "ĐẠO MÔN TRẤN TÀ - Đạo sĩ trừ tà, bắt ma, trấn cương thi",
    'category': "Game",
}
DAOMON_REALMS = [
    {"id": 0, "name": "Người Phàm", "dai_canh_gioi": "PHÀM ĐẠO", "required_qi": 0, "multiplier": 1.0},
    {"id": 1, "name": "Học Đồ", "dai_canh_gioi": "PHÀM ĐẠO", "required_qi": 500, "multiplier": 1.27},
    {"id": 2, "name": "Tiểu Đạo Đồng", "dai_canh_gioi": "PHÀM ĐẠO", "required_qi": 2000, "multiplier": 2.03},
    {"id": 3, "name": "Đạo Đồng", "dai_canh_gioi": "PHÀM ĐẠO", "required_qi": 10000, "multiplier": 3.5},
    {"id": 4, "name": "Tập Sự Đạo Sĩ", "dai_canh_gioi": "PHÀM ĐẠO", "required_qi": 50000, "multiplier": 6.01},
    {"id": 5, "name": "Sơ Nhập Huyền Môn", "dai_canh_gioi": "PHÀM ĐẠO", "required_qi": 200000, "multiplier": 9.6},
    {"id": 6, "name": "Huyền Môn Đệ Tử", "dai_canh_gioi": "PHÀM ĐẠO", "required_qi": 800000, "multiplier": 15.32},
    {"id": 7, "name": "Tu Đạo Nhập Môn", "dai_canh_gioi": "PHÀM ĐẠO", "required_qi": 3000000, "multiplier": 23.92},
    {"id": 8, "name": "Linh Cảm Đạo Sĩ", "dai_canh_gioi": "PHÀM ĐẠO", "required_qi": 10000000, "multiplier": 35.91},
    {"id": 9, "name": "Thông Linh Đạo Sĩ", "dai_canh_gioi": "PHÀM ĐẠO", "required_qi": 50000000, "multiplier": 61.79},
    {"id": 10, "name": "Pháp Sư Nhất Trọng", "dai_canh_gioi": "PHÁP SƯ", "required_qi": 200000000, "multiplier": 98.61},
    {"id": 11, "name": "Pháp Sư Nhị Trọng", "dai_canh_gioi": "PHÁP SƯ", "required_qi": 500000000, "multiplier": 134.31},
    {"id": 12, "name": "Pháp Sư Tam Trọng", "dai_canh_gioi": "PHÁP SƯ", "required_qi": 1000000000, "multiplier": 169.68},
    {"id": 13, "name": "Pháp Sư Tứ Trọng", "dai_canh_gioi": "PHÁP SƯ", "required_qi": 2500000000, "multiplier": 231.11},
    {"id": 14, "name": "Pháp Sư Ngũ Trọng", "dai_canh_gioi": "PHÁP SƯ", "required_qi": 5000000000, "multiplier": 291.97},
    {"id": 15, "name": "Pháp Sư Lục Trọng", "dai_canh_gioi": "PHÁP SƯ", "required_qi": 10000000000, "multiplier": 368.85},
    {"id": 16, "name": "Pháp Sư Thất Trọng", "dai_canh_gioi": "PHÁP SƯ", "required_qi": 25000000000, "multiplier": 502.39},
    {"id": 17, "name": "Pháp Sư Bát Trọng", "dai_canh_gioi": "PHÁP SƯ", "required_qi": 50000000000, "multiplier": 634.68},
    {"id": 18, "name": "Pháp Sư Cửu Trọng", "dai_canh_gioi": "PHÁP SƯ", "required_qi": 100000000000, "multiplier": 801.81},
    {"id": 19, "name": "Đại Pháp Sư", "dai_canh_gioi": "PHÁP SƯ", "required_qi": 500000000000, "multiplier": 1379.68},
    {"id": 20, "name": "Linh Sư Nhất Trọng", "dai_canh_gioi": "LINH SƯ", "required_qi": 1000000000000, "multiplier": 1742.99},
    {"id": 21, "name": "Linh Sư Nhị Trọng", "dai_canh_gioi": "LINH SƯ", "required_qi": 5000000000000, "multiplier": 2999.19},
    {"id": 22, "name": "Linh Sư Tam Trọng", "dai_canh_gioi": "LINH SƯ", "required_qi": 20000000000000, "multiplier": 4786.66},
    {"id": 23, "name": "Linh Sư Tứ Trọng", "dai_canh_gioi": "LINH SƯ", "required_qi": 50000000000000, "multiplier": 6519.7},
    {"id": 24, "name": "Linh Sư Ngũ Trọng", "dai_canh_gioi": "LINH SƯ", "required_qi": 100000000000000, "multiplier": 8236.5},
    {"id": 25, "name": "Linh Sư Lục Trọng", "dai_canh_gioi": "LINH SƯ", "required_qi": 500000000000000, "multiplier": 14172.68},
    {"id": 26, "name": "Linh Sư Thất Trọng", "dai_canh_gioi": "LINH SƯ", "required_qi": 1000000000000000.0, "multiplier": 17904.68},
    {"id": 27, "name": "Linh Sư Bát Trọng", "dai_canh_gioi": "LINH SƯ", "required_qi": 5000000000000000.0, "multiplier": 30808.89},
    {"id": 28, "name": "Linh Sư Cửu Trọng", "dai_canh_gioi": "LINH SƯ", "required_qi": 2e+16, "multiplier": 49170.56},
    {"id": 29, "name": "Đại Linh Sư", "dai_canh_gioi": "LINH SƯ", "required_qi": 1e+17, "multiplier": 84608.62},
    {"id": 30, "name": "Địa Sư Nhất Trọng", "dai_canh_gioi": "ĐỊA SƯ", "required_qi": 5e+17, "multiplier": 145587.51},
    {"id": 31, "name": "Địa Sư Nhị Trọng", "dai_canh_gioi": "ĐỊA SƯ", "required_qi": 1e+18, "multiplier": 183924.12},
    {"id": 32, "name": "Địa Sư Tam Trọng", "dai_canh_gioi": "ĐỊA SƯ", "required_qi": 1e+20, "multiplier": 869134.07},
    {"id": 33, "name": "Địa Sư Tứ Trọng", "dai_canh_gioi": "ĐỊA SƯ", "required_qi": 1e+22, "multiplier": 4107096.19},
    {"id": 34, "name": "Địa Sư Ngũ Trọng", "dai_canh_gioi": "ĐỊA SƯ", "required_qi": 1e+24, "multiplier": 19408097.89},
    {"id": 35, "name": "Địa Sư Lục Trọng", "dai_canh_gioi": "ĐỊA SƯ", "required_qi": 1e+26, "multiplier": 91713036.6},
    {"id": 36, "name": "Địa Sư Thất Trọng", "dai_canh_gioi": "ĐỊA SƯ", "required_qi": 1e+28, "multiplier": 433390285.46},
    {"id": 37, "name": "Địa Sư Bát Trọng", "dai_canh_gioi": "ĐỊA SƯ", "required_qi": 1e+30, "multiplier": 2047987358.01},
    {"id": 38, "name": "Địa Sư Cửu Trọng", "dai_canh_gioi": "ĐỊA SƯ", "required_qi": 1e+32, "multiplier": 9677771651.27},
    {"id": 39, "name": "Địa Sư Đại Thành", "dai_canh_gioi": "ĐỊA SƯ", "required_qi": 1e+34, "multiplier": 45732344864.27},
    {"id": 40, "name": "Thiên Sư Nhất Trọng", "dai_canh_gioi": "THIÊN SƯ", "required_qi": 1e+36, "multiplier": 216108360699.94},
    {"id": 41, "name": "Thiên Sư Nhị Trọng", "dai_canh_gioi": "THIÊN SƯ", "required_qi": 1e+38, "multiplier": 1021220838402.65},
    {"id": 42, "name": "Thiên Sư Tam Trọng", "dai_canh_gioi": "THIÊN SƯ", "required_qi": 1e+40, "multiplier": 4825782757363.36},
    {"id": 43, "name": "Thiên Sư Tứ Trọng", "dai_canh_gioi": "THIÊN SƯ", "required_qi": 1e+42, "multiplier": 22804253835724.66},
    {"id": 44, "name": "Thiên Sư Ngũ Trọng", "dai_canh_gioi": "THIÊN SƯ", "required_qi": 1e+44, "multiplier": 107761583799161.47},
    {"id": 45, "name": "Thiên Sư Lục Trọng", "dai_canh_gioi": "THIÊN SƯ", "required_qi": 1e+46, "multiplier": 509227753144534.44},
    {"id": 46, "name": "Thiên Sư Thất Trọng", "dai_canh_gioi": "THIÊN SƯ", "required_qi": 1e+48, "multiplier": 2406357585240407.0},
    {"id": 47, "name": "Thiên Sư Bát Trọng", "dai_canh_gioi": "THIÊN SƯ", "required_qi": 1e+50, "multiplier": 1.1371251453375726e+16},
    {"id": 48, "name": "Thiên Sư Cửu Trọng", "dai_canh_gioi": "THIÊN SƯ", "required_qi": 1e+52, "multiplier": 5.373488978072282e+16},
    {"id": 49, "name": "Đại Thiên Sư", "dai_canh_gioi": "THIÊN SƯ", "required_qi": 1e+54, "multiplier": 2.539244155830558e+17},
    {"id": 50, "name": "Chân Nhân Nhất Trọng", "dai_canh_gioi": "CHÂN NHÂN", "required_qi": 1e+56, "multiplier": 1.1999207422274842e+18},
    {"id": 51, "name": "Chân Nhân Nhị Trọng", "dai_canh_gioi": "CHÂN NHÂN", "required_qi": 1e+58, "multiplier": 5.670229797799065e+18},
    {"id": 52, "name": "Chân Nhân Tam Trọng", "dai_canh_gioi": "CHÂN NHÂN", "required_qi": 1e+60, "multiplier": 2.6794691372834685e+19},
    {"id": 53, "name": "Chân Nhân Tứ Trọng", "dai_canh_gioi": "CHÂN NHÂN", "required_qi": 1e+62, "multiplier": 1.266184107818957e+20},
    {"id": 54, "name": "Chân Nhân Ngũ Trọng", "dai_canh_gioi": "CHÂN NHÂN", "required_qi": 1e+65, "multiplier": 1.3006756415346374e+21},
    {"id": 55, "name": "Chân Nhân Lục Trọng", "dai_canh_gioi": "CHÂN NHÂN", "required_qi": 1e+68, "multiplier": 1.33610674311467e+22},
    {"id": 56, "name": "Chân Nhân Thất Trọng", "dai_canh_gioi": "CHÂN NHÂN", "required_qi": 1e+71, "multiplier": 1.3725030068912351e+23},
    {"id": 57, "name": "Chân Nhân Bát Trọng", "dai_canh_gioi": "CHÂN NHÂN", "required_qi": 1e+75, "multiplier": 3.064851967611582e+24},
    {"id": 58, "name": "Chân Nhân Cửu Trọng", "dai_canh_gioi": "CHÂN NHÂN", "required_qi": 1e+80, "multiplier": 1.4877492872425378e+26},
    {"id": 59, "name": "Đại Chân Nhân", "dai_canh_gioi": "CHÂN NHÂN", "required_qi": 1e+85, "multiplier": 7.221875526391458e+27},
    {"id": 60, "name": "Đạo Quân Nhất Trọng", "dai_canh_gioi": "ĐẠO QUÂN", "required_qi": 1e+90, "multiplier": 3.5056636602635975e+29},
    {"id": 61, "name": "Đạo Quân Nhị Trọng", "dai_canh_gioi": "ĐẠO QUÂN", "required_qi": 1e+95, "multiplier": 1.701729371266736e+31},
    {"id": 62, "name": "Đạo Quân Tam Trọng", "dai_canh_gioi": "ĐẠO QUÂN", "required_qi": 1e+100, "multiplier": 8.260583825700238e+32},
    {"id": 63, "name": "Đạo Quân Tứ Trọng", "dai_canh_gioi": "ĐẠO QUÂN", "required_qi": 1e+105, "multiplier": 4.0098764406132233e+34},
    {"id": 64, "name": "Đạo Quân Ngũ Trọng", "dai_canh_gioi": "ĐẠO QUÂN", "required_qi": 1e+110, "multiplier": 1.946485794255828e+36},
    {"id": 65, "name": "Đạo Quân Lục Trọng", "dai_canh_gioi": "ĐẠO QUÂN", "required_qi": 1e+115, "multiplier": 9.448687517813705e+37},
    {"id": 66, "name": "Đạo Quân Thất Trọng", "dai_canh_gioi": "ĐẠO QUÂN", "required_qi": 1e+120, "multiplier": 4.586609163691369e+39},
    {"id": 67, "name": "Đạo Quân Bát Trọng", "dai_canh_gioi": "ĐẠO QUÂN", "required_qi": 1e+125, "multiplier": 2.226445057135898e+41},
    {"id": 68, "name": "Đạo Quân Cửu Trọng", "dai_canh_gioi": "ĐẠO QUÂN", "required_qi": 1e+130, "multiplier": 1.0807673851275524e+43},
    {"id": 69, "name": "Đại Đạo Quân", "dai_canh_gioi": "ĐẠO QUÂN", "required_qi": 1e+135, "multiplier": 5.2462922316980005e+44},
    {"id": 70, "name": "Thiên Tôn Nhất Trọng", "dai_canh_gioi": "THIÊN TÔN", "required_qi": 1e+140, "multiplier": 2.546670315844741e+46},
    {"id": 71, "name": "Thiên Tôn Nhị Trọng", "dai_canh_gioi": "THIÊN TÔN", "required_qi": 1e+145, "multiplier": 1.2362120543760985e+48},
    {"id": 72, "name": "Thiên Tôn Tam Trọng", "dai_canh_gioi": "THIÊN TÔN", "required_qi": 1e+150, "multiplier": 6.000856231278143e+49},
    {"id": 73, "name": "Thiên Tôn Tứ Trọng", "dai_canh_gioi": "THIÊN TÔN", "required_qi": 1e+155, "multiplier": 2.9129529501832183e+51},
    {"id": 74, "name": "Thiên Tôn Ngũ Trọng", "dai_canh_gioi": "THIÊN TÔN", "required_qi": 1e+160, "multiplier": 1.4140140278237932e+53},
    {"id": 75, "name": "Thiên Tôn Lục Trọng", "dai_canh_gioi": "THIÊN TÔN", "required_qi": 1e+165, "multiplier": 6.863947702130606e+54},
    {"id": 76, "name": "Thiên Tôn Thất Trọng", "dai_canh_gioi": "THIÊN TÔN", "required_qi": 1e+170, "multiplier": 3.3319173028356324e+56},
    {"id": 77, "name": "Thiên Tôn Bát Trọng", "dai_canh_gioi": "THIÊN TÔN", "required_qi": 1e+175, "multiplier": 1.6173889130142468e+58},
    {"id": 78, "name": "Thiên Tôn Cửu Trọng", "dai_canh_gioi": "THIÊN TÔN", "required_qi": 1e+180, "multiplier": 7.851175939195907e+59},
    {"id": 79, "name": "Đại Thiên Tôn", "dai_canh_gioi": "THIÊN TÔN", "required_qi": 1e+185, "multiplier": 3.8111404828002407e+61},
    {"id": 80, "name": "Đạo Tổ Nhất Trọng", "dai_canh_gioi": "ĐẠO TỔ", "required_qi": 1e+190, "multiplier": 1.8500148120647867e+63},
    {"id": 81, "name": "Đạo Tổ Nhị Trọng", "dai_canh_gioi": "ĐẠO TỔ", "required_qi": 1e+195, "multiplier": 8.980395291921448e+64},
    {"id": 82, "name": "Đạo Tổ Tam Trọng", "dai_canh_gioi": "ĐẠO TỔ", "required_qi": 1e+200, "multiplier": 4.35928939991323e+66},
    {"id": 83, "name": "Đạo Tổ Tứ Trọng", "dai_canh_gioi": "ĐẠO TỔ", "required_qi": 1e+205, "multiplier": 2.1160988413606765e+68},
    {"id": 84, "name": "Đạo Tổ Ngũ Trọng", "dai_canh_gioi": "ĐẠO TỔ", "required_qi": 1e+210, "multiplier": 1.027202806608143e+70},
    {"id": 85, "name": "Đạo Tổ Lục Trọng", "dai_canh_gioi": "ĐẠO TỔ", "required_qi": 1e+215, "multiplier": 4.986277508782033e+71},
    {"id": 86, "name": "Đạo Tổ Thất Trọng", "dai_canh_gioi": "ĐẠO TỔ", "required_qi": 1e+220, "multiplier": 2.4204532186476273e+73},
    {"id": 87, "name": "Đạo Tổ Bát Trọng", "dai_canh_gioi": "ĐẠO TỔ", "required_qi": 1e+225, "multiplier": 1.1749433867937086e+75},
    {"id": 88, "name": "Đạo Tổ Cửu Trọng", "dai_canh_gioi": "ĐẠO TỔ", "required_qi": 1e+230, "multiplier": 5.703444096893509e+76},
    {"id": 89, "name": "Đại Đạo Tổ", "dai_canh_gioi": "ĐẠO TỔ", "required_qi": 1e+235, "multiplier": 2.7685822935825213e+78},
    {"id": 90, "name": "Huyền Đạo", "dai_canh_gioi": "VÔ THƯỢNG ĐẠO CẢNH", "required_qi": 1e+240, "multiplier": 1.34393320704477e+80},
    {"id": 91, "name": "Thiên Đạo", "dai_canh_gioi": "VÔ THƯỢNG ĐẠO CẢNH", "required_qi": 1e+245, "multiplier": 6.5237593593815435e+81},
    {"id": 92, "name": "Đại Đạo", "dai_canh_gioi": "VÔ THƯỢNG ĐẠO CẢNH", "required_qi": 1e+250, "multiplier": 3.166782095719072e+83},
    {"id": 93, "name": "Vô Cực Đạo", "dai_canh_gioi": "VÔ THƯỢNG ĐẠO CẢNH", "required_qi": 1e+255, "multiplier": 1.537228504197553e+85},
    {"id": 94, "name": "Thái Sơ Đạo", "dai_canh_gioi": "VÔ THƯỢNG ĐẠO CẢNH", "required_qi": 1e+260, "multiplier": 7.462058969298519e+86},
    {"id": 95, "name": "Thái Thượng Đạo", "dai_canh_gioi": "VÔ THƯỢNG ĐẠO CẢNH", "required_qi": 1e+265, "multiplier": 3.6222542002859326e+88},
    {"id": 96, "name": "Vô Thượng Đạo", "dai_canh_gioi": "VÔ THƯỢNG ĐẠO CẢNH", "required_qi": 1e+270, "multiplier": 1.758325087683207e+90},
    {"id": 97, "name": "Chí Cao Đạo", "dai_canh_gioi": "VÔ THƯỢNG ĐẠO CẢNH", "required_qi": 1e+280, "multiplier": 4.143235971059068e+93},
    {"id": 98, "name": "Đạo Ngoài Đạo", "dai_canh_gioi": "VÔ THƯỢNG ĐẠO CẢNH", "required_qi": 1e+300, "multiplier": 2.3004916448002947e+100},
    {"id": 99, "name": "Vô Thượng Thiên Sư", "dai_canh_gioi": "VÔ THƯỢNG ĐẠO CẢNH", "required_qi": 1e+305, "multiplier": 1.2773257050196904e+107},
]
DAOMON_DAI_CANH_GIOI = [
    {"name": "PHÀM ĐẠO",            "lo": 0,  "hi": 9},
    {"name": "PHÁP SƯ",             "lo": 10, "hi": 19},
    {"name": "LINH SƯ",             "lo": 20, "hi": 29},
    {"name": "ĐỊA SƯ",              "lo": 30, "hi": 39},
    {"name": "THIÊN SƯ",            "lo": 40, "hi": 49},
    {"name": "CHÂN NHÂN",           "lo": 50, "hi": 59},
    {"name": "ĐẠO QUÂN",            "lo": 60, "hi": 69},
    {"name": "THIÊN TÔN",           "lo": 70, "hi": 79},
    {"name": "ĐẠO TỔ",              "lo": 80, "hi": 89},
    {"name": "VÔ THƯỢNG ĐẠO CẢNH",  "lo": 90, "hi": 99},
]
def get_realm_by_id(realm_id):
    if realm_id < 0:
        realm_id = 0
    elif realm_id >= len(DAOMON_REALMS):
        realm_id = len(DAOMON_REALMS) - 1
    return DAOMON_REALMS[realm_id]
def get_dai_canh_gioi(realm_id):
    for dai in DAOMON_DAI_CANH_GIOI:
        if dai["lo"] <= realm_id <= dai["hi"]:
            return dai["name"]
    return DAOMON_DAI_CANH_GIOI[-1]["name"]
def realm_id_from_qi(qi):
    thresholds = [r["required_qi"] for r in DAOMON_REALMS]
    idx = bisect.bisect_right(thresholds, qi) - 1
    if idx < 0:
        idx = 0
    return idx
DAOMON_NEW_STAT_DEFAULTS = {
    "phap_luc":      100,
    "phap_luc_max":  100,
    "duong_khi":     50,
    "am_khi":        0,
    "tinh_than":     50,
    "cong_duc":      0,
    "nghiep_luc":    0,
    "khang_am":      0,
    "khang_ta":      0,
    "tau_hoa_level": 0,
    "nhap_ta":       False,
    "daomon_con_duong": None,
    "am_nhan_active": False,
    "su_mon_id":     None,
    "su_mon_chuc":   None,
}
TONG_MON_CHUC_VU = [
    "Đệ Tử Tạp Dịch",
    "Đệ Tử Ngoại Môn",
    "Đệ Tử Nội Môn",
    "Đệ Tử Chân Truyền",
    "Trưởng Lão",
    "Tông Chủ",
]
NGU_HANH = ["Hỏa", "Thủy", "Mộc", "Kim", "Thổ"]
NGU_HANH_EMOJI = {"Hỏa": "🔥", "Thủy": "💧", "Mộc": "🌳", "Kim": "⚔️", "Thổ": "⛰️"}
NGU_HANH_KHAC_CHE = {
    "Hỏa": "Kim",
    "Kim": "Mộc",
    "Mộc": "Thổ",
    "Thổ": "Thủy",
    "Thủy": "Hỏa",
}
NGU_HANH_KHAC_CHE_BONUS = 0.20
NGU_HANH_BI_KHAC_PENALTY = 0.15
def ngu_hanh_khac_che_bonus(he_cong, he_thu):
    if not he_cong or not he_thu:
        return 1.0
    if NGU_HANH_KHAC_CHE.get(he_cong) == he_thu:
        return 1.0 + NGU_HANH_KHAC_CHE_BONUS
    if NGU_HANH_KHAC_CHE.get(he_thu) == he_cong:
        return 1.0 - NGU_HANH_BI_KHAC_PENALTY
    return 1.0
TONG_MON = [
    {
        "id": "mao_son",
        "name": "Mao Sơn",
        "chuyen_mon": "Phù thuật + trấn/khắc chế Cương Thi",
        "he_ngu_hanh_uu_tien": None,
        "mo_ta": "Tổ đình phù lục, chuyên trị cương thi và tà vật quấy nhiễu dân gian.",
    },
    {
        "id": "long_ho_son",
        "name": "Long Hổ Sơn",
        "chuyen_mon": "Chính đạo trấn tà",
        "he_ngu_hanh_uu_tien": "Kim",
        "mo_ta": "Đạo thống chính tông, trọng lễ nghi và trừ tà quang minh chính đại.",
    },
    {
        "id": "vo_dang",
        "name": "Võ Đang",
        "chuyen_mon": "Kiếm pháp + thân pháp",
        "he_ngu_hanh_uu_tien": "Mộc",
        "mo_ta": "Kiếm đạo dung hợp đạo pháp, thân pháp linh động.",
    },
    {
        "id": "than_tieu",
        "name": "Thần Tiêu Phái",
        "chuyen_mon": "Lôi pháp",
        "he_ngu_hanh_uu_tien": "Hỏa",
        "mo_ta": "Sấm sét chính pháp, khắc chế mạnh với tà vật và cương thi cấp cao.",
    },
    {
        "id": "huyen_mon",
        "name": "Huyền Môn",
        "chuyen_mon": "Trận pháp",
        "he_ngu_hanh_uu_tien": "Thổ",
        "mo_ta": "Bố trận, phá trận, giỏi phòng ngự tập thể và trấn thủ địa vực.",
    },
    {
        "id": "u_minh_dao",
        "name": "U Minh Đạo",
        "chuyen_mon": "Linh hồn + quỷ thuật",
        "he_ngu_hanh_uu_tien": "Thủy",
        "mo_ta": "Đi giữa ranh giới chính - tà, thông thạo linh hồn và ngự quỷ thuật; "
                 "dễ bị các sư môn chính thống dòm ngó nếu Nghiệp Lực quá cao.",
    },
]
TUYEN_DE_TU_SO_TONG_MOI_NGAY = (2, 4)
MA_QUY = [
    {"id": "oan_hon",   "name": "Oán Hồn",  "mo_ta": "Ma chết mang oán khí.",
     "tier": 1, "bat_phuc": True,  "chi_sieu_do": False, "can_phap_khi": None},
    {"id": "le_quy",    "name": "Lệ Quỷ",   "mo_ta": "Oán khí cực mạnh.",
     "tier": 2, "bat_phuc": True,  "chi_sieu_do": False, "can_phap_khi": None},
    {"id": "ac_quy",    "name": "Ác Quỷ",   "mo_ta": "Chủ động săn người.",
     "tier": 3, "bat_phuc": False, "chi_sieu_do": False, "can_phap_khi": None},
    {"id": "hong_y",    "name": "Hồng Y",   "mo_ta": "Linh thể đặc biệt.",
     "tier": 3, "bat_phuc": False, "chi_sieu_do": True,  "can_phap_khi": None},
    {"id": "cuong_thi", "name": "Cương Thi", "mo_ta": "Xác chết bị âm khí điều khiển.",
     "tier": 2, "bat_phuc": False, "chi_sieu_do": False, "can_phap_khi": "trấn_thi_kỳ",
     "canh_bao": "Bị cắn khi PK/chiến đấu có xác suất kích hoạt tẩu hoả nhập ma."},
    {"id": "phi_cuong", "name": "Phi Cương", "mo_ta": "Cương thi cấp cao.",
     "tier": 4, "bat_phuc": False, "chi_sieu_do": False, "can_phap_khi": "trấn_thi_kỳ"},
    {"id": "thi_vuong", "name": "Thi Vương", "mo_ta": "Boss cương thi.",
     "tier": 6, "bat_phuc": False, "chi_sieu_do": False, "can_phap_khi": "trấn_thi_kỳ", "boss": "khu_vuc"},
    {"id": "yeu_linh",  "name": "Yêu Linh", "mo_ta": "Sinh vật tu luyện thành yêu.",
     "tier": 2, "bat_phuc": True,  "chi_sieu_do": False, "can_phap_khi": None},
    {"id": "dai_yeu",   "name": "Đại Yêu",  "mo_ta": "Yêu quái cấp cao.",
     "tier": 5, "bat_phuc": True,  "chi_sieu_do": False, "can_phap_khi": None},
    {"id": "quy_vuong", "name": "Quỷ Vương", "mo_ta": "Boss khu vực.",
     "tier": 6, "bat_phuc": False, "chi_sieu_do": False, "can_phap_khi": None, "boss": "khu_vuc"},
    {"id": "quy_de",    "name": "Quỷ Đế",   "mo_ta": "Boss cấp server.",
     "tier": 10, "bat_phuc": False, "chi_sieu_do": False, "can_phap_khi": None, "boss": "server"},
]
PHAP_KHI_PHAM_CHAT = ["Phàm", "Linh", "Huyền", "Địa", "Thiên", "Thánh", "Tiên", "Đạo"]
PHAP_KHI = [
    {"id": "kiem_go_dao",     "name": "Kiếm Gỗ Đào",     "loai": "vũ khí", "khac_che": "Cương Thi/Ma"},
    {"id": "tien_ngu_de",     "name": "Tiền Ngũ Đế",     "loai": "bùa/phụ trợ", "khac_che": "Âm vật"},
    {"id": "chuong_tran_hon", "name": "Chuông Trấn Hồn", "loai": "pháp bảo", "khac_che": "Oán Hồn/Lệ Quỷ"},
    {"id": "ho_lo_thu_yeu",   "name": "Hồ Lô Thu Yêu",   "loai": "pháp bảo bắt giữ", "khac_che": None},
    {"id": "phat_tran",       "name": "Phất Trần",       "loai": "vũ khí", "khac_che": "Mê hoặc"},
    {"id": "la_ban_am_duong", "name": "La Bàn Âm Dương", "loai": "trinh sát", "khac_che": None},
    {"id": "kinh_chieu_yeu",  "name": "Kính Chiếu Yêu",  "loai": "trinh sát", "khac_che": "Yêu Linh/Đại Yêu ẩn thân"},
    {"id": "dao_moc_kiem",    "name": "Đào Mộc Kiếm",    "loai": "vũ khí", "khac_che": "Tà vật"},
    {"id": "thien_su_an",     "name": "Thiên Sư Ấn",     "loai": "pháp bảo", "khac_che": None},
    {"id": "tran_quy_ky",     "name": "Trấn Quỷ Kỳ",     "loai": "trận pháp", "khac_che": "Quỷ loại"},
    {"id": "loi_phap_kiem",   "name": "Lôi Pháp Kiếm",   "loai": "vũ khí hệ Hỏa/Lôi", "khac_che": "Cương Thi cấp cao"},
    {"id": "trấn_thi_kỳ",     "name": "Trấn Thi Kỳ",     "loai": "pháp bảo khắc chế cương thi", "khac_che": "Cương Thi/Phi Cương/Thi Vương"},
    {"id": "can_khon_ho_lo",  "name": "Càn Khôn Hồ Lô",  "loai": "pháp bảo cất trữ/không gian", "khac_che": None},
]
DAO_PHAP = [
    {"id": "hoa_phu",       "name": "Hỏa Phù",        "nhom": "Phù Thuật",     "he": "Hỏa",
     "hieu_ung": "Gây sát thương hệ Hỏa."},
    {"id": "thien_loi_chu", "name": "Thiên Lôi Chú",  "nhom": "Lôi Pháp",      "he": "Hỏa",
     "hieu_ung": "Sát thương cực mạnh đối với tà vật."},
    {"id": "dinh_hon_chu",  "name": "Định Hồn Chú",   "nhom": "Bí Thuật",      "he": None,
     "hieu_ung": "Có tỷ lệ khiến ma không thể hành động."},
    {"id": "tran_thi_chu",  "name": "Trấn Thi Chú",   "nhom": "Trấn Thi Thuật", "he": None,
     "hieu_ung": "Khắc chế cương thi."},
    {"id": "kim_quang_chu", "name": "Kim Quang Chú",  "nhom": "Đạo Pháp",      "he": "Kim",
     "hieu_ung": "Tăng phòng ngự và kháng âm."},
    {"id": "ngu_loi_chinh_phap", "name": "Ngũ Lôi Chính Pháp", "nhom": "Lôi Pháp", "he": "Hỏa",
     "hieu_ung": "Đạo pháp cấp cao.", "cap_do": "cao cấp"},
]
MAP_ZONES = {
    "dau": ["Thanh Phong Trấn", "Nghĩa Trang Hoang", "Miếu Hoang", "Rừng Đào", "Thôn Vô Danh"],
    "trung_ky": ["Hắc Phong Sơn", "Quỷ Vụ Cốc", "Vạn Thi Quật", "Hồ Yêu Sơn", "Âm Phong Lĩnh"],
    "cao_cap": ["Phong Đô Quỷ Thành", "Hoàng Tuyền", "Vong Xuyên", "U Minh Giới", "Quỷ Đế Cung"],
    "endgame": ["Thiên Ngoại Đạo Cảnh", "Cửu Thiên", "U Minh Thâm Uyên", "Vạn Giới Âm Môn"],
}
DAOMON_DEFAULT_VUNG = MAP_ZONES["dau"][0]
SHOP_DATA = [
    {"id": "bua",          "name": "Bùa",           "loai": "tiêu hao"},
    {"id": "chu_sa",       "name": "Chu Sa",        "loai": "nguyên liệu chế phù"},
    {"id": "giay_vang",    "name": "Giấy Vàng",     "loai": "nguyên liệu chế phù"},
    {"id": "go_dao",       "name": "Gỗ Đào",        "loai": "nguyên liệu"},
    {"id": "tien_ngu_de",  "name": "Tiền Ngũ Đế",   "loai": "pháp khí/nguyên liệu"},
    {"id": "linh_phu",     "name": "Linh Phù",      "loai": "tiêu hao"},
    {"id": "phap_khi",     "name": "Pháp Khí",      "loai": "trang bị"},
    {"id": "dan_duoc",     "name": "Đan Dược",      "loai": "tiêu hao"},
    {"id": "ho_than_phu",  "name": "Hộ Thân Phù",   "loai": "tiêu hao phòng thủ"},
    {"id": "ho_lo",        "name": "Hồ Lô",         "loai": "pháp bảo"},
    {"id": "tran_ky",      "name": "Trận Kỳ",       "loai": "trận pháp"},
]
CHO_DEN_POOL = ["phap_khi", "dan_duoc", "linh_phu", "tran_ky"]
CHO_DO_CU_POOL = ["bua", "chu_sa", "giay_vang", "go_dao", "ho_lo"]
_DAOMON_SO_UID_COUNTER = 0
def _daomon_next_so_uid():
    global _DAOMON_SO_UID_COUNTER
    _DAOMON_SO_UID_COUNTER += 1
    return str(_DAOMON_SO_UID_COUNTER)
DAOMON_DAOBAO_SHOP = [
    {"id": "w_dao_1", "name": "Vải Bào Sơ Nhập", "emoji": "👘", "price": 1200,
     "atk_bonus": 0, "def_bonus": 20, "desc": "Đạo bào vải thô cho đệ tử mới nhập môn, +20 thủ"},
    {"id": "w_dao_2", "name": "Thanh Vân Đạo Bào", "emoji": "👘", "price": 6000,
     "atk_bonus": 10, "def_bonus": 80, "desc": "Đạo bào dệt từ tơ Thanh Vân, +10 công +80 thủ"},
    {"id": "w_dao_3", "name": "Huyền Vũ Đạo Bào", "emoji": "🥋", "price": 22000,
     "atk_bonus": 30, "def_bonus": 220, "desc": "Trấn theo Huyền Vũ phù văn, +30 công +220 thủ"},
    {"id": "w_dao_4", "name": "Thiên Cang Đạo Bào", "emoji": "🥻", "price": 70000,
     "atk_bonus": 80, "def_bonus": 500, "desc": "Dệt bằng tơ Thiên Cang, kháng âm khí, +80 công +500 thủ"},
    {"id": "w_dao_5", "name": "Cửu Thiên Huyền Bào", "emoji": "🌌", "price": 260000,
     "atk_bonus": 200, "def_bonus": 1200, "desc": "Đạo bào tối thượng của Sơn Môn, +200 công +1200 thủ"},
]
DAOMON_QUANBAO_SHOP = [
    {"id": "a_quan_1", "name": "Hắc Sa Quần Bào", "emoji": "🖤", "pham": "Tà Đạo",
     "price": 1500, "atk_bonus": 15, "def_bonus": 15,
     "desc": "Quần bào nhuộm Hắc Sa, dành cho kẻ đã Nhập Tà Đạo, +15 công +15 thủ"},
    {"id": "a_quan_2", "name": "U Minh Quần Bào", "emoji": "🌑", "pham": "Tà Đạo",
     "price": 8000, "atk_bonus": 60, "def_bonus": 40,
     "desc": "Thấm đẫm âm khí U Minh, +60 công +40 thủ"},
    {"id": "a_quan_3", "name": "Huyết Sát Quần Bào", "emoji": "🩸", "pham": "Tà Đạo",
     "price": 30000, "atk_bonus": 180, "def_bonus": 90,
     "desc": "Nhuộm bằng huyết khí sát phạt, +180 công +90 thủ"},
    {"id": "a_quan_4", "name": "Cửu U Ma Quần", "emoji": "😈", "pham": "Tà Đạo",
     "price": 95000, "atk_bonus": 450, "def_bonus": 200,
     "desc": "Luyện chế nơi Cửu U, sát khí ngút trời, +450 công +200 thủ"},
]
DAOMON_MU_SHOP = [
    {"id": "mu_daoquan_1", "name": "Đạo Quan Sơ Cấp", "emoji": "🎩", "price": 1000,
     "atk_bonus": 5, "def_bonus": 15, "desc": "Đạo quan vải sơ sài, +5 công +15 thủ"},
    {"id": "mu_daoquan_2", "name": "Ngọc Bối Đạo Quan", "emoji": "🎩", "price": 7500,
     "atk_bonus": 35, "def_bonus": 75, "desc": "Đạo quan cẩn ngọc bối, +35 công +75 thủ"},
    {"id": "mu_daoquan_3", "name": "Cửu Cung Đạo Quan", "emoji": "🎩", "price": 26000,
     "atk_bonus": 100, "def_bonus": 250, "desc": "Khắc trận Cửu Cung, +100 công +250 thủ"},
]
DAOMON_GIAY_SHOP = [
    {"id": "giay_dao_1", "name": "Vân Hài Sơ Cấp", "emoji": "👢", "price": 1000,
     "atk_bonus": 5, "def_bonus": 15, "desc": "Hài vải nhẹ nhàng, +5 công +15 thủ"},
    {"id": "giay_dao_2", "name": "Phi Vân Hài", "emoji": "👢", "price": 7500,
     "atk_bonus": 25, "def_bonus": 85, "desc": "Đạp mây lướt gió, +25 công +85 thủ"},
    {"id": "giay_dao_3", "name": "Đằng Vân Bảo Hài", "emoji": "👢", "price": 26000,
     "atk_bonus": 70, "def_bonus": 280, "desc": "Bảo vật đằng vân giá vụ, +70 công +280 thủ"},
]
DAOMON_DANDUOC_SHOP = [
    {"id": _daomon_next_so_uid(), "name": "Trừ Tà Đan", "emoji": "💊", "price": 2000,
     "qi_instant": 1000, "desc": "Dùng ngay +1.000 Đạo Hạnh, thanh lọc tà khí nhẹ"},
    {"id": _daomon_next_so_uid(), "name": "Định Thần Đan", "emoji": "🧠", "price": 5000,
     "the_luc_instant": 25, "desc": "Ổn định tâm thần, hồi phục +25 Thể Lực"},
    {"id": _daomon_next_so_uid(), "name": "Hồi Dương Đan", "emoji": "☀️", "price": 12000,
     "qi_instant": 6000, "desc": "Dùng ngay +6.000 Đạo Hạnh"},
    {"id": _daomon_next_so_uid(), "name": "Trấn Hồn Đan", "emoji": "👻", "price": 30000,
     "qi_instant": 18000, "desc": "Dùng ngay +18.000 Đạo Hạnh, trấn định hồn phách"},
    {"id": _daomon_next_so_uid(), "name": "Kim Cang Bất Hoại Đan", "emoji": "💎", "price": 80000,
     "qi_instant": 55000, "desc": "Dùng ngay +55.000 Đạo Hạnh"},
]
DAOMON_NGUYENLIEU_SHOP = [
    {"id": _daomon_next_so_uid(), "name": "Chu Sa", "emoji": "🔴", "price": 300,
     "desc": "Nguyên liệu chế phù cơ bản"},
    {"id": _daomon_next_so_uid(), "name": "Giấy Vàng", "emoji": "📜", "price": 300,
     "desc": "Nguyên liệu chế phù cơ bản"},
    {"id": _daomon_next_so_uid(), "name": "Gỗ Đào", "emoji": "🪵", "price": 500,
     "desc": "Khắc chế cương thi, nguyên liệu chế kiếm gỗ đào"},
    {"id": _daomon_next_so_uid(), "name": "Tiền Ngũ Đế", "emoji": "🪙", "price": 1500,
     "desc": "Nguyên liệu luyện chế pháp khí phòng thân"},
    {"id": _daomon_next_so_uid(), "name": "Linh Thạch Thô", "emoji": "🪨", "price": 800,
     "desc": "Nguyên liệu luyện đan cấp thấp"},
]
DAOMON_PHAPBAO_SHOP = [
    {"id": "a_1", "name": "Kiếm Gỗ Đào", "emoji": "🗡️", "price": 4000,
     "atk_bonus": 90, "def_bonus": 10, "desc": "Khắc chế Cương Thi/Ma, +90 công +10 thủ"},
    {"id": "a_2", "name": "Chuông Trấn Hồn", "emoji": "🔔", "price": 15000,
     "atk_bonus": 150, "def_bonus": 60, "desc": "Khắc Oán Hồn/Lệ Quỷ, +150 công +60 thủ"},
    {"id": "a_3", "name": "Hồ Lô Thu Yêu", "emoji": "🏺", "price": 45000,
     "atk_bonus": 250, "def_bonus": 150, "desc": "Pháp bảo bắt giữ yêu ma, +250 công +150 thủ"},
    {"id": "a_4", "name": "Trấn Thi Kỳ", "emoji": "🚩", "price": 120000,
     "atk_bonus": 500, "def_bonus": 300, "desc": "Khắc Cương Thi/Phi Cương/Thi Vương, +500 công +300 thủ"},
    {"id": "a_5", "name": "Huyết Linh Phan", "emoji": "🩸", "pham": "Tà Đạo", "price": 20000,
     "atk_bonus": 220, "def_bonus": 40, "desc": "[Tà Đạo] Phan cờ luyện từ huyết khí oán linh, +220 công +40 thủ"},
    {"id": "a_6", "name": "Cửu U La Bàn", "emoji": "🧭", "pham": "Tà Đạo", "price": 60000,
     "atk_bonus": 380, "def_bonus": 100, "desc": "[Tà Đạo] Dẫn dắt âm khí Cửu U, +380 công +100 thủ"},
    {"id": "a_7", "name": "Ma Ấn Thiên Sát", "emoji": "🈵", "pham": "Tà Đạo", "price": 150000,
     "atk_bonus": 650, "def_bonus": 200, "desc": "[Tà Đạo] Ấn ma cấm kỵ, sát khí ngút trời, +650 công +200 thủ"},
]
def _daomon_shop_register_all():
    existing_ids = {it["id"] for it in PHAO_BAO_SHOP}
    for it in (DAOMON_DAOBAO_SHOP + DAOMON_QUANBAO_SHOP + DAOMON_MU_SHOP
               + DAOMON_GIAY_SHOP + DAOMON_PHAPBAO_SHOP):
        if it["id"] not in existing_ids:
            PHAO_BAO_SHOP.append(it)
            existing_ids.add(it["id"])
    existing_dd_ids = {it["id"] for it in DAN_DUOC_SHOP}
    for it in DAOMON_DANDUOC_SHOP:
        if it["id"] not in existing_dd_ids:
            DAN_DUOC_SHOP.append(it)
            existing_dd_ids.add(it["id"])
    existing_nl_ids = {it["id"] for it in NGUYEN_LIEU_ITEMS}
    for it in DAOMON_NGUYENLIEU_SHOP:
        if it["id"] not in existing_nl_ids:
            NGUYEN_LIEU_ITEMS.append(it)
            existing_nl_ids.add(it["id"])
    for it in DAOMON_DAOBAO_SHOP:
        _EQUIP_SLOT_ID_OVERRIDE[it["id"]] = "giap"
    for it in DAOMON_QUANBAO_SHOP:
        _EQUIP_SLOT_ID_OVERRIDE[it["id"]] = "giap"
    for it in DAOMON_MU_SHOP:
        _EQUIP_SLOT_ID_OVERRIDE[it["id"]] = "mu"
    for it in DAOMON_GIAY_SHOP:
        _EQUIP_SLOT_ID_OVERRIDE[it["id"]] = "giay"
    for it in DAOMON_PHAPBAO_SHOP:
        _EQUIP_SLOT_ID_OVERRIDE[it["id"]] = "phapbao"
_daomon_shop_register_all()
DAOMON_SHOP_CATEGORIES = {
    "daobao":     ("👘", "Đạo Bào", DAOMON_DAOBAO_SHOP),
    "quan":       ("🖤", "Quần Bào (Tà Đạo)", DAOMON_QUANBAO_SHOP),
    "mu":         ("🎩", "Đạo Quan (Mũ)", DAOMON_MU_SHOP),
    "giay":       ("👢", "Giày", DAOMON_GIAY_SHOP),
    "danduoc":    ("💊", "Đan Dược", DAOMON_DANDUOC_SHOP),
    "phapbao":    ("✨", "Pháp Bảo", DAOMON_PHAPBAO_SHOP),
    "nguyenlieu": ("🌾", "Nguyên Liệu", DAOMON_NGUYENLIEU_SHOP),
}
def _daomon_buy_by_id(self, data, userId, threadId, type, p, item, qty=1):
    uid = str(userId)
    qty = max(1, int(qty))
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
        self.replyMessageStyle(_msg_box("❌", "KHÔNG ĐỦ LINH THẠCH", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p[cur_field] = have - total_price
    p.setdefault("inventory", {})[item["id"]] = p["inventory"].get(item["id"], 0) + qty
    _save_player(uid, p)
    qty_tag = f"{qty}x " if qty > 1 else "1x "
    _reply_success_gon(
        self, data, userId, threadId, type,
        header="🛒 MUA VẬT PHẨM THÀNH CÔNG!",
        body_parts=[
            ("\nĐạo hữu đã mua thành công ", None),
            (f"{qty_tag}{item['name']}", "b"),
            ("!\n", None),
            (f"💡 Dùng {_cc(self)} equip {item['id']} để trang bị ngay." if item in
             (DAOMON_DAOBAO_SHOP + DAOMON_QUANBAO_SHOP + DAOMON_MU_SHOP + DAOMON_GIAY_SHOP + DAOMON_PHAPBAO_SHOP)
             else f"💡 Dùng {_cc(self)} sd {item['id']} khi cần.", None),
        ],
        color="or",
    )
def _cmd_daomon_buy(self, data, userId, threadId, type, p, args):
    if not args:
        _cmd_buy(self, data, userId, threadId, type, p, args)
        return
    item_key = args[0]
    item = _item_by_id(item_key)
    if item and item in DAOMON_NGUYENLIEU_SHOP:
        qty = 1
        if len(args) >= 2 and args[1].isdigit():
            qty = max(1, int(args[1]))
        _daomon_buy_by_id(self, data, userId, threadId, type, p, item, qty)
        return
    _cmd_buy(self, data, userId, threadId, type, p, args)
def _cmd_daomon_shop(self, data, userId, threadId, type, p, args):
    sub = args[0].lower() if args else ""
    if sub not in DAOMON_SHOP_CATEGORIES:
        lines = [
            f"  👉 {_cc(self)} shop {key}   : {label}"
            for key, (_, label, _items) in DAOMON_SHOP_CATEGORIES.items()
        ]
        body = (
            "  Vui lòng chọn danh mục để xem:\n"
            + "\n".join(lines)
            + f"\n\n  💠 Linh thạch: {_format_num(p.get('stones', 0))}\n"
            f"  💡 Sử dụng: {_cc(self)} buy [ID] [Số lượng] để mua."
        )
        self.replyMessageStyle(_msg_box("🏬", "CỬA HÀNG ĐẠO MÔN", body), data, threadId, type, color="or", title="", userId=userId)
        return
    emoji, label, items = DAOMON_SHOP_CATEGORIES[sub]
    rest_args = args[1:]
    page, rest = _parse_shop_page_strict(rest_args)
    idx, qty = _parse_shop_args(rest)
    if idx is not None:
        if 0 <= idx < len(items):
            item = items[idx]
            _daomon_buy_by_id(self, data, userId, threadId, type, p, item, qty)
            return
    total_pages = max(1, math.ceil(len(items) / 8))
    page = min(page, total_pages)
    start = (page - 1) * 8
    page_items = list(enumerate(items, 1))[start:start + 8]
    parts = [(
        f"{emoji} CỬA HÀNG ĐẠO MÔN · {label.upper()} (Trang {page}/{total_pages})\n{DIV}\n"
        f"  💠 {_format_num(p.get('stones', 0))} · 💎 {_format_num(p.get('stones_mid', 0))} · 👑 {_format_num(p.get('stones_high', 0))}\n\n",
        None
    )]
    for i, item in page_items:
        parts.extend(_shop_item_row_v2(self, p, i, item))
    parts.append((f"  💡 Mua: {_cc(self)} buy [ID] [Số lượng]  (hoặc gõ số thứ tự [1]/[2]/... ngay sau tên danh mục)\n", None))
    if total_pages > 1:
        parts.append((f"  Xem tiếp: {_cc(self)} shop {sub} trang{page + 1 if page < total_pages else 1}\n", None))
    parts.append((DIV, None))
    _reply_colored_big(self, data, userId, threadId, type, parts)
DAOMON_EQUIP_SLOTS = [
    {"key": "vukhi",   "label": "Pháp Khí",  "icon": "🗡️"},
    {"key": "giap",    "label": "Đạo Bào",   "icon": "👘"},
    {"key": "mu",      "label": "Đạo Quan",  "icon": "🎩"},
    {"key": "vongco",  "label": "Ngọc Bội",  "icon": "📿"},
    {"key": "gangtay", "label": "Găng Tay",  "icon": "🧤"},
    {"key": "giay",    "label": "Giày",      "icon": "👢"},
    {"key": "phapbao", "label": "Pháp Bảo",  "icon": "✨"},
]
_OLD_LABEL_TO_DAOMON_KEY = {
    "Vũ Khí": "vukhi", "Giáp Phục": "giap", "Vòng Cổ": "vongco",
    "Mũ": "mu", "Găng Tay": "gangtay", "Giày": "giay", "Pháp Bảo": "phapbao",
}
def build_equip_status_parts(equip_slot_text_dict, color_green, color_red):
    parts = [("🎒 TRANG BỊ:\n", None)]
    for slot in DAOMON_EQUIP_SLOTS:
        old_label = next((k for k, v in _OLD_LABEL_TO_DAOMON_KEY.items() if v == slot["key"]), None)
        text = equip_slot_text_dict.get(old_label) if old_label else None
        parts.append((f"{slot['icon']} {slot['label']}: ", None))
        if text:
            parts.append((f"✅ Đã trang bị {text}\n", color_green))
        else:
            parts.append(("❌ Chưa trang bị\n", color_red))
    return parts
def _daomon_ensure_fields(p):
    changed = False
    for key, default in DAOMON_NEW_STAT_DEFAULTS.items():
        if key not in p:
            p[key] = default
            changed = True
    return changed
def _today_str():
    return time.strftime("%Y-%m-%d", time.localtime())
_SONMON_TUYEN_CACHE = {}
def _sonmon_dang_tuyen_hom_nay():
    today = _today_str()
    if today in _SONMON_TUYEN_CACHE:
        return _SONMON_TUYEN_CACHE[today]
    rng = random.Random(today)
    lo, hi = TUYEN_DE_TU_SO_TONG_MOI_NGAY
    n = rng.randint(lo, min(hi, len(TONG_MON)))
    chosen = rng.sample([t["id"] for t in TONG_MON], n)
    _SONMON_TUYEN_CACHE.clear()
    _SONMON_TUYEN_CACHE[today] = chosen
    return chosen
def _sonmon_by_id(sect_id):
    return next((t for t in TONG_MON if t["id"] == sect_id), None)
def _sonmon_tag_all(self, data, threadId, type, text):
    self.replyMessageStyle(text, data, threadId, type, color="yl", title="", userId=None)
def _reply_daomon_path(self, data, userId, threadId, type, emoji, header, body, color_hex, bold=True):
    full_text = f"{emoji} {header}\n{body}"
    style_str = f"{color_hex},b,f_12" if bold else f"{color_hex},f_12"
    styles = [{"start": 0, "len": _dem_utf16(full_text), "st": style_str}]
    style_json = json.dumps({"styles": styles, "ver": 0})
    msg = Message(text=full_text)
    msg.style = style_json
    self.replyMessage(msg, data, threadId, type)
def _cmd_daomon_nhapchinh(self, data, userId, threadId, type, p):
    uid = str(userId)
    if p.get("daomon_con_duong") == "chinh":
        body = "  Đạo hữu đã Nhập Chính Đạo rồi, không thể chọn lại!"
        self.replyMessageStyle(_msg_box("❌", "NHẬP CHÍNH ĐẠO", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if p.get("daomon_con_duong") == "ta":
        body = "  Đạo hữu đã Nhập Tà Đạo, không thể quay đầu chọn Chính Đạo!"
        self.replyMessageStyle(_msg_box("❌", "NHẬP CHÍNH ĐẠO", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p["daomon_con_duong"] = "chinh"
    p["nhap_ta"] = False
    _save_player(uid, p)
    _reply_daomon_path(
        self, data, userId, threadId, type,
        "🌞", "ĐẠO NHÂN ĐÃ NHẬP CHÍNH ĐẠO",
        "Tiền đồ rộng mờ,con đường hàng yêu phục ma sẽ trở nên gian khó",
        COLOR_GREEN,
    )
def _cmd_daomon_nhapta(self, data, userId, threadId, type, p):
    uid = str(userId)
    if p.get("daomon_con_duong") == "ta":
        body = "  Đạo hữu đã Nhập Tà Đạo rồi, không thể chọn lại!"
        self.replyMessageStyle(_msg_box("❌", "NHẬP TÀ ĐẠO", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if p.get("daomon_con_duong") == "chinh":
        body = "  Đạo hữu đã Nhập Chính Đạo, không thể sa vào Tà Đạo!"
        self.replyMessageStyle(_msg_box("❌", "NHẬP TÀ ĐẠO", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p["daomon_con_duong"] = "ta"
    p["nhap_ta"] = True
    _save_player(uid, p)
    _reply_daomon_path(
        self, data, userId, threadId, type,
        "😈", "ĐẠO NHÂN ĐÃ NHẬP TÀ ĐẠO",
        "Từ nay con đường thành thi vương sẽ có nhiều nguy hiểm trùng trùng",
        COLOR_RED,
    )
def _cmd_daomon_chiso(self, data, userId, threadId, type, p):
    from tutien import _derive_stats, _hp_current, _is_tu_tran, _display_the_luc, _luc_chien_tong, _format_num, BICANH_THELUC_MAX
    realm = get_realm_by_id(p.get("realm", 0))
    hp, atk, def_, spd, luck, crit, ngo_tinh, the_chat, phu_duyen = _derive_stats(p)
    slots = _equip_slot_text(p)
    is_dead = _is_tu_tran(p)
    hp_cur = _hp_current(p)
    injury_until = p.get("injury_until", 0)
    now = int(time.time())
    if is_dead:
        status_line, status_color = "☠️ Tử Trận", COLOR_RED
    elif injury_until and now < injury_until:
        remain_min = max(1, (injury_until - now + 59) // 60)
        status_line, status_color = f"⚠️ Trọng Thương (Còn {remain_min}p)", COLOR_YELLOW
    else:
        status_line, status_color = "✅ Khỏe Mạnh", COLOR_GREEN
    con_duong = p.get("daomon_con_duong")
    if con_duong == "chinh":
        cd_text, cd_color = "🌞 Chính Đạo", COLOR_GREEN
    elif con_duong == "ta":
        cd_text, cd_color = "😈 Tà Đạo", COLOR_RED
    else:
        cd_text, cd_color = "◽ Chưa chọn (dùng nhapchinh/nhapta)", COLOR_YELLOW
    luc_chien = _luc_chien_tong(p, hp, atk, def_, spd)
    the_luc_show = _display_the_luc(p)
    su_mon_id = p.get("su_mon_id")
    sect = _sonmon_by_id(su_mon_id) if su_mon_id else None
    sect_text = sect["name"] if sect else "Tản Tu"
    parts = [
        ("☯️ CHỈ SỐ ĐẠO NHÂN ☯️\n", f"{COLOR_ORANGE}+b"), (f"{DIV}\n", None),
        ("👤 Đạo hữu: ", "b"), (f"{p['name']}\n", f"{COLOR_YELLOW}+b"),
        ("🗺️ Cảnh giới: ", "b"), (f"{_realm_name_with_tang(realm, p.get('tang', 1))}\n", f"{COLOR_RED}+b"),
        ("🌓 Con Đường: ", "b"), (f"{cd_text}\n", f"{cd_color}+b"),
        ("🏙️ Tình Trạng: ", "b"), (f"{status_line}\n", f"{status_color}+b"),
        ("⛩️ Sư Môn: ", "b"), (f"{sect_text}\n", "b"),
        ("🔋 Thể Lực: ", "b"), (f"{the_luc_show}/{BICANH_THELUC_MAX}\n", f"{COLOR_GREEN}+b"),
        ("\n💰 TÀI SẢN:\n", f"{COLOR_ORANGE}+b"),
        ("👑 Cực Phẩm LT: ", "b"), (f"{_format_num(p.get('stones_high', 0))}\n", f"{COLOR_RED}+b"),
        ("💎 Trung Phẩm LT: ", "b"), (f"{_format_num(p.get('stones_mid', 0))}\n", f"{COLOR_YELLOW}+b"),
        ("💰 Hạ Phẩm LT: ", "b"), (f"{_format_num(p.get('stones', 0))}\n", f"{COLOR_ORANGE}+b"),
        ("🗡️ Lực Chiến Tổng: ", "b"), (f"{_format_num(luc_chien)}\n", f"{COLOR_RED}+b"),
        ("⚔️ Pháp Công (ATK): ", "b"), (f"{_format_num(atk)}\n", f"{COLOR_RED}+b"),
        ("🛡️ Phòng Ngự (DEF): ", "b"), (f"{_format_num(def_)}\n", f"{COLOR_GREEN}+b"),
        ("❤️ Sinh Lực (HP): ", "b"), (f"{_format_num(hp_cur)}/{_format_num(hp)}\n", f"{COLOR_GREEN}+b"),
        ("⚡ Tốc Độ (SPD): ", "b"), (f"{_format_num(spd)}\n", f"{COLOR_YELLOW}+b"),
        ("🍀 Vận Khí (LUCK): ", "b"), (f"{luck}\n", f"{COLOR_GREEN}+b"),
        ("💥 Bạo Kích (CRIT): ", "b"), (f"{crit}%\n", f"{COLOR_RED}+b"),
        ("🔮 Pháp Lực: ", "b"), (f"{p.get('phap_luc', 100)}/{p.get('phap_luc_max', 100)}\n", f"{COLOR_YELLOW}+b"),
        ("☀️ Dương Khí: ", "b"), (f"{p.get('duong_khi', 50)}\n", f"{COLOR_YELLOW}+b"),
        ("🌑 Âm Khí: ", "b"), (f"{p.get('am_khi', 0)}\n", "b"),
        ("🧠 Tinh Thần: ", "b"), (f"{p.get('tinh_than', 50)}\n", "b"),
        ("🙏 Công Đức: ", "b"), (f"{p.get('cong_duc', 0)}\n", f"{COLOR_GREEN}+b"),
        ("⚖️ Nghiệp Lực: ", "b"), (f"{p.get('nghiep_luc', 0)}\n\n", f"{COLOR_RED}+b"),
    ]
    parts.extend(build_equip_status_parts(slots, f"{COLOR_GREEN}+b", f"{COLOR_RED}+b"))
    parts.append(("\n💡 Chỉ số tính theo Cảnh giới, Thể chất, Trang bị (dùng chung engine Thiên Đạo).", None))
    if is_dead:
        parts.append((f"\n☠️ Dùng lệnh {_cc(self)} sd [Hồi Sinh Đan] để giải Tử Trận trước khi PK/đánh Boss!", f"{COLOR_RED}+b"))
    from tutien import _reply_rich
    _reply_rich(self, data, userId, threadId, type, parts)
WIKI_CANHGIOI_PAGE_SIZE = 10
def _cmd_daomon_wiki_canhgioi(self, data, userId, threadId, type, p, args):
    page = 1
    if args:
        try:
            page = max(1, int(args[0]))
        except ValueError:
            pass
    total_pages = math.ceil(len(DAOMON_REALMS) / WIKI_CANHGIOI_PAGE_SIZE)
    page = min(page, total_pages)
    start = (page - 1) * WIKI_CANHGIOI_PAGE_SIZE
    chunk = DAOMON_REALMS[start:start + WIKI_CANHGIOI_PAGE_SIZE]
    cur_realm_id = p.get("realm", 0) if p else -1
    parts = [("☯️ WIKI — 100 CẢNH GIỚI ĐẠO MÔN ☯️\n", f"{COLOR_ORANGE}+b"), (f"{DIV}\n", None)]
    last_dai = None
    for r in chunk:
        if r["dai_canh_gioi"] != last_dai:
            parts.append((f"\n【{r['dai_canh_gioi']}】\n", f"{COLOR_YELLOW}+b"))
            last_dai = r["dai_canh_gioi"]
        mark = " 👈 (Đạo hữu)" if r["id"] == cur_realm_id else ""
        color = COLOR_GREEN if r["id"] == cur_realm_id else None
        parts.append((f"  [{r['id']+1}] {r['name']}{mark}\n", color))
    parts.append((f"\nTrang {page}/{total_pages} — Xem tiếp: {_cc(self)} wiki canhgioi {page+1}\n", None))
    parts.append((DIV, None))
    _reply_colored(self, data, userId, threadId, type, parts)
def _cmd_daomon_wiki(self, data, userId, threadId, type, p, args):
    sub = args[0].lower() if args else ""
    if sub in ("canhgioi", "cg", "cảnhgiới"):
        _cmd_daomon_wiki_canhgioi(self, data, userId, threadId, type, p, args[1:])
    elif sub in ("maquy", "ma", "quy"):
        parts = [("👻 WIKI — MA QUỶ 👻\n", f"{COLOR_ORANGE}+b"), (f"{DIV}\n", None)]
        for m in MA_QUY:
            tag = "🔒 Chỉ siêu độ" if m["chi_sieu_do"] else ("🎯 Thu phục được" if m["bat_phuc"] else "⚔️ Chỉ trấn áp")
            parts.append((f"  {m['name']} (bậc {m['tier']}) — {m['mo_ta']}\n", None))
            parts.append((f"    {tag}\n", COLOR_YELLOW))
        _reply_colored(self, data, userId, threadId, type, parts)
    elif sub in ("phapkhi", "phápkhí"):
        parts = [("🗡️ WIKI — PHÁP KHÍ 🗡️\n", f"{COLOR_ORANGE}+b"), (f"{DIV}\n", None)]
        for pk in PHAP_KHI:
            parts.append((f"  {pk['name']} ({pk['loai']})", None))
            if pk.get("khac_che"):
                parts.append((f" — khắc: {pk['khac_che']}", COLOR_YELLOW))
            parts.append(("\n", None))
        _reply_colored(self, data, userId, threadId, type, parts)
    else:
        body = (
            f"  {_cc(self)} wiki canhgioi [trang] — 100 cảnh giới\n"
            f"  {_cc(self)} wiki maquy — các loại ma quỷ\n"
            f"  {_cc(self)} wiki phapkhi — các loại pháp khí"
        )
        self.replyMessageStyle(_msg_box("📖", "WIKI ĐẠO MÔN", body), data, threadId, type, color="yl", title="", userId=userId)
def _cmd_daomon_sonmon(self, data, userId, threadId, type, p, args):
    sub = args[0].lower() if args else ""
    if sub in ("giatam", "gianhap", "nhapmon", "join"):
        _cmd_daomon_sonmon_gianhap(self, data, userId, threadId, type, p, args[1:])
        return
    dang_tuyen = _sonmon_dang_tuyen_hom_nay()
    su_mon_id = p.get("su_mon_id")
    parts = [("⛩️ SƠN MÔN ĐẠO MÔN TRẤN TÀ ⛩️\n", f"{COLOR_ORANGE}+b"), (f"{DIV}\n", None)]
    if su_mon_id:
        sect = _sonmon_by_id(su_mon_id)
        chuc = p.get("su_mon_chuc") or TONG_MON_CHUC_VU[0]
        parts.append(("Đạo hữu hiện là: ", None))
        parts.append((f"{chuc} của {sect['name'] if sect else '???'}\n\n", COLOR_GREEN))
    else:
        parts.append(("Đạo hữu hiện là Tản Tu (chưa gia nhập sư môn nào).\n\n", COLOR_YELLOW))
    parts.append(("Hôm nay đang mở tuyển:\n", None))
    for sect in TONG_MON:
        if sect["id"] in dang_tuyen:
            parts.append((f"  🟢 {sect['name']} — {sect['chuyen_mon']}\n", COLOR_GREEN))
        else:
            parts.append((f"  ⚪ {sect['name']} — {sect['chuyen_mon']} (đóng cửa hôm nay)\n", None))
    parts.append((f"\nGia nhập: {_cc(self)} sonmon giatam <tên sư môn>\n", None))
    parts.append((DIV, None))
    _reply_colored(self, data, userId, threadId, type, parts)
def _canco_duyen_phap_roll(p):
    ngo_tinh = p.get("ngo_tinh", 0) or 0
    phu_duyen = p.get("phu_duyen", 0) or 0
    ti_le = max(30, min(90, 50 + (ngo_tinh + phu_duyen) // 10))
    return random.randint(1, 100) <= ti_le, ti_le
def _cmd_daomon_sonmon_gianhap(self, data, userId, threadId, type, p, args):
    if not args:
        body = f"  Cú pháp: {_cc(self)} sonmon giatam <tên sư môn>\n  VD: {_cc(self)} sonmon giatam Mao Sơn"
        self.replyMessageStyle(_msg_box("❌", "GIA NHẬP SƠN MÔN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    if p.get("su_mon_id"):
        cur = _sonmon_by_id(p["su_mon_id"])
        body = f"  Đạo hữu đã là đệ tử {cur['name'] if cur else '???'}, không thể gia nhập sư môn khác!"
        self.replyMessageStyle(_msg_box("❌", "GIA NHẬP SƠN MÔN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    ten_can_tim = " ".join(args).lower()
    sect = next((t for t in TONG_MON if t["name"].lower() == ten_can_tim or t["id"] == ten_can_tim), None)
    if not sect:
        body = "  Không tìm thấy sư môn này. Xem danh sách: " + f"{_cc(self)} sonmon"
        self.replyMessageStyle(_msg_box("❌", "GIA NHẬP SƠN MÔN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    dang_tuyen = _sonmon_dang_tuyen_hom_nay()
    if sect["id"] not in dang_tuyen:
        body = f"  {sect['name']} hôm nay KHÔNG mở tuyển đệ tử. Quay lại vào ngày khác!"
        self.replyMessageStyle(_msg_box("❌", "GIA NHẬP SƠN MÔN", body), data, threadId, type, color="r", title="", userId=userId)
        return
    dau, ti_le = _canco_duyen_phap_roll(p)
    if not dau:
        body = f"  Kiểm tra căn cơ/duyên pháp KHÔNG đạt (tỉ lệ {ti_le}%). Đạo hữu có thể thử lại vào lần tuyển kế tiếp."
        self.replyMessageStyle(_msg_box("😔", "KHÔNG ĐỦ DUYÊN PHÁP", body), data, threadId, type, color="r", title="", userId=userId)
        return
    p["su_mon_id"] = sect["id"]
    p["su_mon_chuc"] = TONG_MON_CHUC_VU[0]
    _save_player(str(userId), p)
    parts = [
        ("🎉 GIA NHẬP THÀNH CÔNG 🎉\n", f"{COLOR_GREEN}+b"), (f"{DIV}\n", None),
        ("Chúc mừng Đạo hữu đã trở thành ", None), (f"{TONG_MON_CHUC_VU[0]}", COLOR_YELLOW),
        (f" của {sect['name']}!\n", None),
        (f"Chuyên môn sư môn: {sect['chuyen_mon']}\n", None),
        (DIV, None),
    ]
    _reply_colored(self, data, userId, threadId, type, parts)
def _reply_dang_phat_trien(self, data, userId, threadId, type, emoji, ten_muc):
    body = (
        f"  Mục [{ten_muc}] đang được Đạo Môn hoàn thiện thêm phần diễn giải/skin riêng.\n"
        f"  Các lệnh liên quan vẫn CHẠY BÌNH THƯỜNG (dùng chung engine với Thiên Đạo Chi Lộ),\n"
        f"  chỉ phần nội dung/lore Đạo Môn Trấn Tà là đang tiếp tục bổ sung."
    )
    parts = [
        (f"{emoji} {ten_muc.upper()} — ĐANG PHÁT TRIỂN\n", f"{COLOR_ORANGE}+b"),
        (f"{DIV}\n", None),
        (body, COLOR_ORANGE),
        (f"\n{DIV}", None),
    ]
    _reply_colored(self, data, userId, threadId, type, parts)
def _build_help_box(title_emoji, title, body, title_color=None):
    color = title_color or COLOR_ORANGE
    parts = [(f"{title_emoji} {title}\n\n", color), (body, None)]
    cursor = 0
    styles = []
    out = []
    for t, c in parts:
        if c:
            styles.append({"start": cursor, "len": _dem_utf16(t), "st": c})
        out.append(t)
        cursor += _dem_utf16(t)
    full_text = "".join(out)
    style_json = json.dumps({"styles": styles, "ver": 0}) if styles else None
    return full_text, style_json
def _send_help_box(self, threadId, type, title_emoji, title, body, title_color=None):
    full_text, style_json = _build_help_box(title_emoji, title, body, title_color)
    msg = Message(text=full_text)
    if style_json:
        msg.style = style_json
    self.sendMessage(msg, threadId, type)
HELP_CATEGORIES = {
    "kinhte": {
        "title": "KINH TẾ",
        "lines": [
            ("shop", "Xem cửa hàng (chọn danh mục bên dưới)"),
            ("shop daobao", "Mua Đạo Bào (giáp phục đạo sĩ)"),
            ("shop quan", "Mua Quần Bào — dành riêng cho Tà Đạo"),
            ("shop mu", "Mua Đạo Quan (mũ)"),
            ("shop giay", "Mua Giày"),
            ("shop danduoc", "Mua Đan Dược (UID số)"),
            ("shop nguyenlieu", "Mua Nguyên Liệu luyện đan/chế phù (UID số)"),
            ("shop phapbao", "Mua Pháp Bảo (gồm cả Pháp Bảo Tà Đạo)"),
            ("buy / mua [ID] [SL]", "Mua vật phẩm theo ID"),
            ("b / bag / tui / kho", "Xem túi đồ (Linh Thạch hiện màu cam)"),
            ("equip / trangbi", "Trang bị Pháp Khí/Đạo Bào/Pháp Bảo"),
            ("mine / khai", "Đào khoáng/khai thác"),
            ("diemdanh / daily", "Điểm danh nhận thưởng"),
            ("dg / daugia", "Chợ Đấu Giá — nhiều vật phẩm đang được niêm yết để mua/đấu giá"),
            ("dg sell [ID] [Giá] [SL]", "Niêm yết (rao bán) vật phẩm lên Chợ Đấu Giá"),
            ("dg buy [Mã]", "Mua vật phẩm theo Mã niêm yết"),
            ("dg huy [Mã] / dg cuatoi", "Hủy niêm yết / xem các vật phẩm mình đang rao bán"),
        ],
    },
    "chiendau": {
        "title": "CHIẾN ĐẤU",
        "lines": [
            ("pk", "Thách đấu người chơi khác"),
            ("boss", "Đánh boss"),
            ("pet / bmpb", "Quản lý Linh Sủng/Yêu Thú"),
            ("nhiemvu / nv", "Nhiệm vụ (⚙️ đang phát triển)"),
            ("khampha / kp", "Khám phá bí cảnh"),
        ],
    },
    "thamhiem": {
        "title": "THÁM HIỂM",
        "lines": [
            ("map / bando", "Xem bản đồ 4 giai đoạn"),
            ("di / dichuyen", "Di chuyển vùng"),
            ("khampha / kp", "Khám phá bí cảnh"),
            ("dao / daokhobau", "Đào kho báu (⚙️ đang phát triển)"),
        ],
    },
    "xephang": {
        "title": "XẾP HẠNG",
        "lines": [
            ("bxh", "Bảng xếp hạng tổng"),
        ],
    },
}
_HELP_MENU_ROWS = [
    ("📗", "coban",    "Hướng Dẫn Tân Thủ & Lệnh Cơ Bản"),
    ("💰", "kinhte",   "Tiền Tệ, Cửa Hàng & Vật Phẩm"),
    ("⚔️", "chiendau", "Chiến Đấu, Boss & Linh Sủng"),
    ("🌍", "thamhiem", "Bản Đồ & Thám Hiểm"),
    ("⛩️", "sonmon",   "Sơn Môn — Tông Phái Đạo Sĩ"),
    ("🏆", "xephang",  "Bảng Xếp Hạng"),
    ("👻", "wiki",     "Wiki Cảnh Giới, Ma Quỷ, Pháp Khí"),
]
def _cmd_daomon_help(self, data, userId, threadId, type, p, args):
    mục = args[0].lower() if args else ""
    mục = {"co_ban": "coban", "cơ_bản": "coban", "kinh_te": "kinhte", "kinh_tế": "kinhte",
           "chien_dau": "chiendau", "chiến_đấu": "chiendau", "xep_hang": "xephang",
           "tham_hiem": "thamhiem", "thám_hiểm": "thamhiem"}.get(mục, mục)
    if mục in ("sonmon", "sơnmôn", "sm"):
        body = (
            f"{_cc(self)} sonmon — Xem 6 Sơn Môn & sư môn đang mở tuyển hôm nay\n"
            f"{_cc(self)} sonmon giatam <tên> — Gia nhập sư môn\n\n"
            "6 Sơn Môn: Mao Sơn, Long Hổ Sơn, Võ Đang, Thần Tiêu Phái, Huyền Môn, U Minh Đạo."
        )
        _send_help_box(self, threadId, type, "⛩️", "SƠN MÔN", body, COLOR_ORANGE)
        return
    if mục in ("wiki",):
        body = (
            f"{_cc(self)} wiki canhgioi [trang] — 100 cảnh giới\n"
            f"{_cc(self)} wiki maquy — các loại ma quỷ\n"
            f"{_cc(self)} wiki phapkhi — các loại pháp khí"
        )
        _send_help_box(self, threadId, type, "📖", "WIKI ĐẠO MÔN", body, COLOR_YELLOW)
        return
    if mục == "coban":
        body = (
            f"{_cc(self)} dangky / dk <tên> — Nhập môn, tạo nhân vật đạo sĩ\n"
            f"{_cc(self)} i / info — Xem chỉ số Đạo Nhân\n"
            f"{_cc(self)} start / nhapdinh — Bắt đầu nhập định (tự tu luyện)\n"
            f"{_cc(self)} stop / xuatquan — Xuất quan, dừng nhập định\n\n"
            "1️⃣ NHẬP ĐẠO\n"
            f"☀️ {_cc(self)} nhapchinh — Nhập Chính Đạo (chọn 1 lần, không đổi được)\n"
            f"😈 {_cc(self)} nhapta — Nhập Tà Đạo (chọn 1 lần, không đổi được)\n\n"
            "2️⃣ SHOP\n"
            f"🏪 {_cc(self)} shop — Xem cửa hàng theo danh mục\n"
            f"🛍️ {_cc(self)} buy / mua — Mua vật phẩm theo ID\n"
            f"🎒 {_cc(self)} b / bag / tui / kho — Xem túi đồ\n"
            f"⚔️ {_cc(self)} equip / trangbi [ID/STT] — Trang bị Pháp Khí/Đạo Bào/Pháp Bảo\n"
            f"⛏️ {_cc(self)} mine / khai — Đào khoáng, khai thác\n"
            f"📅 {_cc(self)} diemdanh / daily — Điểm danh nhận thưởng\n"
            f"💠 {_cc(self)} dg / daugia — Chợ Đấu Giá (chi tiết: {_cc(self)} help kinhte)\n\n"
            "3️⃣ PK\n"
            f"⚔️ {_cc(self)} pk @người — Thách đấu người chơi khác\n"
            f"👹 {_cc(self)} boss — Đánh boss\n"
            f"🐾 {_cc(self)} pet / bmpb — Quản lý Linh Sủng/Yêu Thú\n\n"
            "4️⃣ THÁM HIỂM\n"
            f"🗺️ {_cc(self)} map / bando — Xem bản đồ\n"
            f"🚶 {_cc(self)} di / dichuyen — Di chuyển vùng\n"
            f"🔍 {_cc(self)} khampha / kp — Khám phá bí cảnh\n"
            f"💰 {_cc(self)} dao / daokhobau — Đào kho báu (⚙️ đang phát triển)\n\n"
            "5️⃣ NHIỆM VỤ\n"
            f"⛩️ {_cc(self)} sonmon — Xem/gia nhập Sơn Môn (chi tiết: {_cc(self)} help sonmon)\n"
            f"📜 {_cc(self)} nhiemvu / nv — Nhiệm vụ (⚙️ đang phát triển)\n\n"
            "6️⃣ CÔNG PHÁP (⚙️ chưa update)\n"
            f"📚 {_cc(self)} congphap / cp — Xem, mua & lĩnh ngộ Công Pháp\n"
            "Lệnh đã chạy được bình thường (dùng chung engine Thiên Đạo Chi Lộ),\n"
            "chỉ phần diễn giải/lore riêng của Đạo Môn Trấn Tà còn đang bổ sung.\n\n"
            f"💡 Xem toàn bộ danh mục: {_cc(self)} help"
        )
        _send_help_box(self, threadId, type, "📗", "HƯỚNG DẪN TÂN THỦ & LỆNH CƠ BẢN", body, COLOR_GREEN)
        return
    if mục in HELP_CATEGORIES:
        cat = HELP_CATEGORIES[mục]
        body = "\n".join(f"{_cc(self)} {cmd} — {desc}" for cmd, desc in cat["lines"])
        _send_help_box(self, threadId, type, "☯️", f"HELP — {cat['title']}", body, COLOR_ORANGE)
        return
    parts = [
        ("☯️ ĐẠO MÔN TRẤN TÀ — TRỢ GIÚP ☯️\n", COLOR_ORANGE),
        ('"Một bước nhập đạo, vạn quỷ lui."\n\n', COLOR_YELLOW),
        ("Gõ lệnh " + f"{_cc(self)} help [Mục]" + " để xem chi tiết từng mục:\n\n", None),
    ]
    for icon, key, label in _HELP_MENU_ROWS:
        cmd = f"{_cc(self)} help {key}"
        parts.append((f"{icon} ", None))
        parts.append((cmd, None))
        parts.append((f" - {label}\n", None))
    parts.append((f"\n➜ {_cc(self)} start · {_cc(self)} i · {_cc(self)} shop · {_cc(self)} map\n", None))
    parts.append((f"➜ {_cc(self)} nhapchinh (Chính Đạo) hoặc {_cc(self)} nhapta (Tà Đạo)\n", None))
    parts.append((f"💡 Xem lệnh cơ bản nhanh: {_cc(self)} help coban", None))
    cursor = 0
    styles = []
    out = []
    for t, c in parts:
        if c:
            styles.append({"start": cursor, "len": _dem_utf16(t), "st": c})
        out.append(t)
        cursor += _dem_utf16(t)
    full_text = "".join(out)
    style_json = json.dumps({"styles": styles, "ver": 0}) if styles else None
    msg = Message(text=full_text)
    if style_json:
        msg.style = style_json
    self.sendMessage(msg, threadId, type)
def _daomon_realm_swap_map(p):
    from tutien import _get_realm as _tt_get_realm
    tang = p.get("tang", 1) if p else 1
    dao_key = p.get("dao") if p else None
    mapping = {}
    for rid in range(len(DAOMON_REALMS)):
        tt_realm = _tt_get_realm(rid, dao_key)
        dm_realm = get_realm_by_id(rid)
        if tt_realm["name"] == dm_realm["name"]:
            continue
        mapping[_realm_name_with_tang(tt_realm, tang)] = _realm_name_with_tang(dm_realm, tang)
        mapping[tt_realm["name"]] = dm_realm["name"]
    return mapping
def _apply_realm_swap(full_text, style_json, mapping):
    if not full_text or not mapping:
        return full_text, style_json
    styles = None
    if style_json:
        try:
            styles = json.loads(style_json).get("styles", [])
        except Exception:
            styles = None
    for old, new in sorted(mapping.items(), key=lambda kv: -len(kv[0])):
        if not old or old == new:
            continue
        pidx = full_text.find(old)
        if pidx < 0:
            continue
        u_idx = _dem_utf16(full_text[:pidx])
        u_old_len = _dem_utf16(old)
        u_new_len = _dem_utf16(new)
        u_end = u_idx + u_old_len
        delta = u_new_len - u_old_len
        full_text = full_text[:pidx] + new + full_text[pidx + len(old):]
        if styles is not None:
            for st in styles:
                s0 = st.get("start", 0)
                s1 = s0 + st.get("len", 0)
                if s0 <= u_idx and s1 >= u_end:
                    st["len"] = st.get("len", 0) + delta
                elif s0 >= u_end:
                    st["start"] = s0 + delta
    if styles is not None:
        style_json = json.dumps({"styles": styles, "ver": 0})
    return full_text, style_json
def _daomon_patch_self_realm_names(self, p):
    if not p:
        return lambda: None
    try:
        mapping = _daomon_realm_swap_map(p)
    except Exception:
        return lambda: None
    if not mapping:
        return lambda: None
    orig_reply = self.replyMessage
    orig_send = getattr(self, "sendMessage", None)
    orig_reply_style = getattr(self, "replyMessageStyle", None)
    def _patch_msg(msg):
        try:
            if hasattr(msg, "text") and msg.text:
                new_text, new_style = _apply_realm_swap(msg.text, getattr(msg, "style", None), mapping)
                msg.text = new_text
                if new_style is not None:
                    msg.style = new_style
        except Exception:
            pass
        return msg
    def patched_reply(msg, *a, **kw):
        return orig_reply(_patch_msg(msg), *a, **kw)
    def patched_send(msg, *a, **kw):
        return orig_send(_patch_msg(msg), *a, **kw)
    def patched_reply_style(text, *a, **kw):
        try:
            if isinstance(text, str):
                text, _sj = _apply_realm_swap(text, None, mapping)
        except Exception:
            pass
        return orig_reply_style(text, *a, **kw)
    self.replyMessage = patched_reply
    if orig_send:
        self.sendMessage = patched_send
    if orig_reply_style:
        self.replyMessageStyle = patched_reply_style
    def restore():
        self.replyMessage = orig_reply
        if orig_send:
            self.sendMessage = orig_send
        if orig_reply_style:
            self.replyMessageStyle = orig_reply_style
    return restore
def _daomon_command_impl(self, message, data, userId, threadId, type):
    if _TUTIEN_IMPORT_ERROR:
        body = (
            "  Đạo Môn Trấn Tà chưa sẵn sàng (lỗi nạp module):\n"
            f"  {_TUTIEN_IMPORT_ERROR}\n\n"
            "  Kiểm tra lại tutien.py có nằm CÙNG THƯ MỤC với daomon.py không."
        )
        self.replyMessageStyle(_msg_box("⚠️", "LỖI HỆ THỐNG", body), data, threadId, type, color="r", title="", userId=userId)
        return
    uid = str(userId)
    raw = (getattr(message, "text", "") or "").strip()
    parts_raw = raw.split()
    args = parts_raw[1:] if len(parts_raw) > 1 else []
    sub = args[0].lower() if args else ""
    mentions = extractUids(data)
    p = _load_player(uid)
    if sub in ("help", "?", "h", "hd", "huongdan"):
        _cmd_daomon_help(self, data, userId, threadId, type, p, args[1:])
        return
    if sub in ("wiki",):
        _cmd_daomon_wiki(self, data, userId, threadId, type, p, args[1:])
        return
    if sub in ("dangky", "dk", "nhapmon", "register", ""):
        if sub == "" and p:
            _cmd_daomon_chiso(self, data, userId, threadId, type, p)
            return
        if sub == "" and not p:
            _cmd_daomon_help(self, data, userId, threadId, type, p, [])
            return
        _cmd_start(self, data, userId, threadId, type, p)
        return
    if sub in ("hochieu", "taikhoan", "matkhau"):
        _cmd_dangky(self, data, userId, threadId, type, p, args[1:])
        return
    if not p:
        body = f"  Đạo hữu chưa nhập môn!\n\n  Dùng {_cc(self)} dangky <tên> để bắt đầu."
        self.replyMessageStyle(_msg_box("⚠️", "CHƯA NHẬP MÔN", body), data, threadId, type, color="yl", title="", userId=userId)
        return
    if _daomon_ensure_fields(p):
        _save_player(uid, p)
    _restore_realm_patch = _daomon_patch_self_realm_names(self, p)
    try:
        if sub in ("start", "nhapdinh", "nhậpđịnh", "tinhtu", "tĩnhtu", "bq", "bequan"):
            _cmd_bq_start(self, data, userId, threadId, type, p)
        elif sub in ("stop", "xuatquan", "xq"):
            _cmd_bq_stop(self, data, userId, threadId, type, p)
        elif sub in ("nhapchinh", "nhapchính", "chinhdao", "chínhđạo"):
            _cmd_daomon_nhapchinh(self, data, userId, threadId, type, p)
        elif sub in ("nhapta", "nhậptà", "tadao", "tàđạo"):
            _cmd_daomon_nhapta(self, data, userId, threadId, type, p)
        elif sub in ("i", "info", "chiso", "cs"):
            _cmd_daomon_chiso(self, data, userId, threadId, type, p)
        elif sub in ("tt", "thongtin"):
            _cmd_thongtin(self, data, userId, threadId, type, p)
        elif sub in ("b", "bag", "tui", "kho"):
            _cmd_kho(self, data, userId, threadId, type, p)
        elif sub in ("equip", "trangbi", "tb", "eq"):
            _cmd_trangbi_use(self, data, userId, threadId, type, p, args[1:])
        elif sub in ("sd", "use", "dung"):
            _cmd_sudung(self, data, userId, threadId, type, p, args[1:])
        elif sub in ("sonmon", "sơnmôn", "sm"):
            _cmd_daomon_sonmon(self, data, userId, threadId, type, p, args[1:])
        elif sub in ("map", "bando"):
            _cmd_bando(self, data, userId, threadId, type, p, args[1:])
        elif sub in ("di", "dichuyen", "dc"):
            _cmd_dichuyen(self, data, userId, threadId, type, p, args[1:])
        elif sub in ("khampha", "kp", "thamhiem"):
            _cmd_khampha(self, data, userId, threadId, type, p)
        elif sub in ("pk", "danh", "thach"):
            _cmd_pk(self, data, userId, threadId, type, p, mentions)
        elif sub in ("chapthu", "ct", "chapnhan"):
            _cmd_chapthu(self, data, userId, threadId, type, p)
        elif sub in ("tuchoi",):
            _cmd_tuchoi(self, data, userId, threadId, type, p)
        elif sub in ("boss",):
            _cmd_boss(self, data, userId, threadId, type, p, args[1:])
        elif sub in ("pet", "bmpb"):
            _cmd_bmpb(self, data, userId, threadId, type, p, args[1:])
        elif sub in ("nhiemvu", "nv"):
            _reply_dang_phat_trien(self, data, userId, threadId, type, "📋", "Nhiệm Vụ")
        elif sub in ("shop", "cua", "hang"):
            _cmd_daomon_shop(self, data, userId, threadId, type, p, args[1:])
        elif sub in ("buy", "mua"):
            _cmd_daomon_buy(self, data, userId, threadId, type, p, args[1:])
        elif sub in ("mine", "khai"):
            _cmd_mine(self, data, userId, threadId, type, p)
        elif sub in ("diemdanh", "daily", "dd"):
            _cmd_diemdanh(self, data, userId, threadId, type, p)
        elif sub in ("dao", "daokhobau"):
            _reply_dang_phat_trien(self, data, userId, threadId, type, "💰", "Đào Kho Báu")
        elif sub in ("dg", "daugia", "chodaugia"):
            _cmd_daugia(self, data, userId, threadId, type, p, args[1:])
        elif sub in ("congphap", "cp", "daophap"):
            _cmd_congphap(self, data, userId, threadId, type, p, args[1:])
        elif sub in ("tracuu", "tc", "tra"):
            _cmd_tracuu(self, data, userId, threadId, type, p, args[1:])
        elif sub in ("bxh", "top", "rank"):
            _cmd_bxh(self, data, userId, threadId, type)
        else:
            body = f"  Lệnh '{sub}' không tồn tại!\n\n  Dùng {_cc(self)} help để xem hướng dẫn."
            self.replyMessageStyle(_msg_box("❓", "LỆNH KHÔNG HỢP LỆ", body), data, threadId, type, color="yl", title="", userId=userId)
    finally:
        _restore_realm_patch()
def daomonCommand(self, message, data, userId, threadId, type):
    try:
        return _daomon_command_impl(self, message, data, userId, threadId, type)
    except Exception as _e:
        print(f"[DaoMon] Lỗi xử lý lệnh: {_e.__class__.__name__}: {_e}")
        try:
            self.replyMessageStyle(
                _msg_box("⚠️", "LỖI HỆ THỐNG", "  Đã có lỗi xảy ra, thử lại sau hoặc báo admin."),
                data, threadId, type, color="r", title="", userId=userId
            )
        except Exception:
            pass
dependencies = {
    "name":        "daomon",
    "permission":  0,
    "cooldown":    0,
    "description": "ĐẠO MÔN TRẤN TÀ - Đạo sĩ trừ tà nhập vai",
    "alias":       ["ds", "dt", "daosi", "daomon"],
    "main":        daomonCommand,
}