from app.core.index import *
import os
import time
import importlib.util
des = {"version": "4.0.0", "description": "Nông Trại"}
_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
def _load_sibling(name):
    path = os.path.join(_MODULE_DIR, f"{name}.py")
    spec = importlib.util.spec_from_file_location(f"_nongtrai_{name}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
ntdata = _load_sibling("data")
farm_logic = _load_sibling("farm_logic")
shop_logic = _load_sibling("shop_logic")
render = _load_sibling("render")
CROPS = ntdata.CROPS
SHOP_ITEMS = ntdata.SHOP_ITEMS
PRODUCT_CODES = ntdata.PRODUCT_CODES
DATA_DIR = farm_logic.DATA_DIR
def _expand_farm(farm):
    farm["plots"].append(farm_logic._new_plot())
def _load_player_farm(user_id):
    result = farm_logic.load_farm(user_id)
    if isinstance(result, tuple):
        farm, migrated_gold = result
        if migrated_gold:
            shop_logic.add_balance(user_id, migrated_gold)
        return farm
    return result
def _send_farm_image(self, data, threadId, type, farm, userId, caption=None):
    out_path = os.path.join(DATA_DIR, f"tmp_farm_{userId}_{int(time.time() * 1000)}.png")
    try:
        _, img_w, img_h = render.draw_farm(farm, out_path)
        msg = Message(text=caption) if caption else None
        self.sendLocalImage(out_path, threadId, type, message=msg, width=img_w, height=img_h)
    except Exception as e:
        logger.errorw(f"[nongtrai] Lỗi vẽ ảnh nông trại: {e}")
        if caption:
            self.replyMessage(Message(text=caption), data, threadId, type)
    finally:
        try:
            os.remove(out_path)
        except Exception:
            pass
def _bag_breakdown_text(farm):
    bag = farm["bag"]
    if not bag:
        return "🎒 TÚI ĐỒ CỦA BẠN 🎒\n\nTúi đồ trống!"
    seeds, products, items = [], [], []
    for code, qty in bag.items():
        info = PRODUCT_CODES.get(code)
        if not info:
            continue
        if info["type"] == "CROP":
            c = CROPS[info["key"]]
            seeds.append(f"{c['icon']} [{code}] {c['name']} (Hạt giống): {qty}")
        elif info["type"] == "PRODUCT":
            c = CROPS[info["key"]]
            products.append(f"{c['icon']} [{code}] {c['name']} (Thu hoạch): {qty}")
        elif info["type"] == "ITEM":
            it = SHOP_ITEMS[info["key"]]
            items.append(f"{it['icon']} [{code}] {it['name']}: {qty}")
    msg = "🎒 TÚI ĐỒ CỦA BẠN 🎒\n\n"
    if seeds:
        msg += "🌱 HẠT GIỐNG:\n" + "\n".join(seeds) + "\n\n"
    if products:
        msg += "🌾 THÀNH PHẨM:\n" + "\n".join(products) + "\n\n"
    if items:
        msg += "🛠️ VẬT PHẨM:\n" + "\n".join(items)
    return msg.strip()
def _seed_bag_text(farm, prefix, cmd_name):
    bag = farm["bag"]
    seeds = []
    for code, qty in bag.items():
        info = PRODUCT_CODES.get(code)
        if info and info["type"] == "CROP":
            c = CROPS[info["key"]]
            seeds.append(f"{c['icon']} [{code}] {c['name']}: {qty} hạt")
    msg = "🌱 HẠT GIỐNG TRONG TÚI 🌱\n\n"
    if seeds:
        msg += "\n".join(seeds)
        msg += f"\n\nCách dùng: {prefix}{cmd_name} gieohat [mã hạt giống] [ô đất...]"
    else:
        msg += f"Bạn chưa có hạt giống nào!\nDùng {prefix}{cmd_name} shop để mua hạt giống."
    return msg
def _parse_slots_or_reply(self, data, threadId, type, raw_input, prefix, cmd_name, example):
    if not raw_input or not farm_logic.is_valid_slot_input(raw_input):
        self.replyMessageStyle(f"Định dạng ô đất không hợp lệ!\nCú pháp: {prefix}{cmd_name} {example}", data, threadId, type, color="yl", title="WARNING", userId=None)
        return None
    return farm_logic.parse_slot_ranges(raw_input)
def _cmd_farm(self, data, threadId, type, userId, farm):
    status = farm_logic.format_status_text(farm)
    _send_farm_image(self, data, threadId, type, farm, userId, caption=status)
def _cmd_shop(self, data, threadId, type, userId, farm):
    land_price = shop_logic.calculate_land_price(len(farm["plots"]))
    out_path = os.path.join(DATA_DIR, f"tmp_shop_{userId}_{int(time.time() * 1000)}.png")
    try:
        _, img_w, img_h = render.draw_shop(land_price, out_path)
        caption = f"🏪 NÔNG TRẠI SHOP 🏪\nDùng lệnh {getattr(self, 'prefix', ',')}nongtrai buy [mã] [số lượng] để mua hàng"
        self.sendLocalImage(out_path, threadId, type, message=Message(text=caption), width=img_w, height=img_h)
    except Exception as e:
        logger.errorw(f"[nongtrai] Lỗi vẽ ảnh shop: {e}")
        self.replyMessage(Message(text=shop_logic.format_shop_items(land_price)), data, threadId, type)
    finally:
        try:
            os.remove(out_path)
        except Exception:
            pass
def _cmd_tuoinuoc(self, data, threadId, type, userId, farm, parts, prefix, cmd_name):
    slots = _parse_slots_or_reply(self, data, threadId, type, " ".join(parts[2:]), prefix, cmd_name, "tuoinuoc 1-4")
    if slots is None:
        return
    results = [farm_logic.water_plot(farm, i) for i in slots]
    ok = sum(1 for r in results if r["success"])
    msg = "💧 KẾT QUẢ TƯỚI NƯỚC 💧\n\n" + farm_logic.group_consecutive_results(results)
    msg += f"\n\n📊 Đã tưới thành công: {ok}/{len(slots)} ô\n"
    _send_farm_image(self, data, threadId, type, farm, userId, caption=msg)
def _cmd_cuocdat(self, data, threadId, type, userId, farm, parts, prefix, cmd_name):
    slots = _parse_slots_or_reply(self, data, threadId, type, " ".join(parts[2:]), prefix, cmd_name, "cuocdat 1-4")
    if slots is None:
        return
    results = [farm_logic.dig_soil(farm, i) for i in slots]
    ok = sum(1 for r in results if r["success"])
    msg = "⛏️ KẾT QUẢ CUỐC ĐẤT ⛏️\n\n" + farm_logic.group_consecutive_results(results)
    msg += f"\n\n📊 Đã cuốc thành công: {ok}/{len(slots)} ô\n"
    if farm["bag"].get("S1"):
        msg += f"Cuốc còn lại: {farm['bag']['S1']} cái\n"
    _send_farm_image(self, data, threadId, type, farm, userId, caption=msg)
def _cmd_xoahat(self, data, threadId, type, userId, farm, parts, prefix, cmd_name):
    slots = _parse_slots_or_reply(self, data, threadId, type, " ".join(parts[2:]), prefix, cmd_name, "xoahat 1-4")
    if slots is None:
        return
    results = [farm_logic.remove_seed(farm, i) for i in slots]
    ok = sum(1 for r in results if r["success"])
    msg = "🌱 KẾT QUẢ XÓA HẠT 🌱\n\n" + farm_logic.group_consecutive_results(results)
    msg += f"\n\n📊 Đã xóa hạt thành công: {ok}/{len(slots)} ô\n"
    if farm["bag"].get("S2"):
        msg += f"Cuốc chim còn lại: {farm['bag']['S2']} cái\n"
    _send_farm_image(self, data, threadId, type, farm, userId, caption=msg)
def _cmd_phacay(self, data, threadId, type, userId, farm, parts, prefix, cmd_name):
    slots = _parse_slots_or_reply(self, data, threadId, type, " ".join(parts[2:]), prefix, cmd_name, "phacay 1-4")
    if slots is None:
        return
    results = [farm_logic.destroy_plant(farm, i) for i in slots]
    ok = sum(1 for r in results if r["success"])
    msg = "🪓 KẾT QUẢ PHÁ CÂY 🪓\n\n" + farm_logic.group_consecutive_results(results)
    msg += f"\n\n📊 Đã phá cây thành công: {ok}/{len(slots)} ô\n"
    if farm["bag"].get("S3"):
        msg += f"Xẻng còn lại: {farm['bag']['S3']} cái\n"
    _send_farm_image(self, data, threadId, type, farm, userId, caption=msg)
def _cmd_gieohat(self, data, threadId, type, userId, farm, parts, prefix, cmd_name):
    if len(parts) < 3:
        self.replyMessageStyle(_seed_bag_text(farm, prefix, cmd_name), data, threadId, type, color="yl", title="WARNING", userId=userId)
        return
    code = parts[2].upper()
    slots = _parse_slots_or_reply(self, data, threadId, type, " ".join(parts[3:]), prefix, cmd_name, "gieohat L1 1 2 3 4-10")
    if slots is None:
        return
    product_info = PRODUCT_CODES.get(code)
    if not product_info or product_info["type"] != "CROP":
        self.replyMessageStyle("❌ Mã hạt giống không hợp lệ!", data, threadId, type, color="r", title="ERROR", userId=userId)
        return
    seed_count = farm["bag"].get(code, 0)
    if seed_count < len(slots):
        self.replyMessageStyle(f"Bạn chỉ có {seed_count} hạt giống {CROPS[product_info['key']]['name']}, không đủ để trồng {len(slots)} ô!", data, threadId, type, color="r", title="ERROR", userId=userId)
        return
    results = [farm_logic.plant_crop(farm, i, code) for i in slots]
    ok = sum(1 for r in results if r["success"])
    crop_info = CROPS[product_info["key"]]
    msg = "🌱 KẾT QUẢ TRỒNG CÂY 🌱\n\n" + farm_logic.group_consecutive_results(results)
    msg += f"\n\n📊 Đã trồng thành công: {ok}/{len(slots)} ô\n"
    msg += f"Loại cây: {crop_info['icon']} {crop_info['name']}\n"
    msg += f"Hạt giống còn lại: {farm['bag'].get(code, 0)} hạt\n"
    _send_farm_image(self, data, threadId, type, farm, userId, caption=msg)
def _cmd_use(self, data, threadId, type, userId, farm, parts, prefix, cmd_name):
    if len(parts) < 4:
        self.replyMessageStyle(f"❌ {prefix}{cmd_name} use [mã SP] [ô đất...]", data, threadId, type, color="yl", title="WARNING", userId=userId)
        return
    code = parts[2].upper()
    slots = _parse_slots_or_reply(self, data, threadId, type, " ".join(parts[3:]), prefix, cmd_name, "use W1 1-4")
    if slots is None:
        return
    product = PRODUCT_CODES.get(code)
    if not product:
        self.replyMessageStyle("❌ Mã sản phẩm không hợp lệ!", data, threadId, type, color="r", title="ERROR", userId=userId)
        return
    qty_have = farm["bag"].get(code, 0)
    if qty_have < len(slots):
        name = CROPS[product["key"]]["name"] if product["type"] == "CROP" else SHOP_ITEMS[product["key"]]["name"]
        self.replyMessageStyle(f"Bạn chỉ có {qty_have} {name}, không đủ để dùng cho {len(slots)} ô!", data, threadId, type, color="r", title="ERROR", userId=userId)
        return
    results = []
    for i in slots:
        if i < 0 or i >= len(farm["plots"]):
            results.append({"success": False, "message": "Ô đất không tồn tại!", "plotIndex": i})
            continue
        if product["type"] == "CROP":
            r = farm_logic.plant_crop(farm, i, code)
        else:
            r = farm_logic.use_fertilizer_or_tool(farm, i, product["key"])
        results.append(r)
    ok = sum(1 for r in results if r["success"])
    msg = "🛠️ KẾT QUẢ SỬ DỤNG VẬT PHẨM 🛠️\n\n" + farm_logic.group_consecutive_results(results)
    msg += f"\n\n📊 Đã sử dụng thành công: {ok}/{len(slots)} ô\n"
    label = "Hạt giống" if product["type"] == "CROP" else "Vật phẩm"
    msg += f"{label} còn lại: {farm['bag'].get(code, 0)} cái\n"
    _send_farm_image(self, data, threadId, type, farm, userId, caption=msg)
def _cmd_thuhoach(self, data, threadId, type, userId, farm, parts, prefix, cmd_name):
    slots = _parse_slots_or_reply(self, data, threadId, type, " ".join(parts[2:]), prefix, cmd_name, "thuhoach 1-4")
    if slots is None:
        return
    results = [farm_logic.harvest_crop(farm, i) for i in slots]
    ok = 0
    harvested = {}
    for r in results:
        if r["success"]:
            ok += 1
            if r.get("product"):
                name = r["product"]["name"]
                harvested[name] = harvested.get(name, 0) + 1
    msg = "🌾 KẾT QUẢ THU HOẠCH 🌾\n\n" + farm_logic.group_consecutive_results(results)
    msg += f"\n\n📊 Đã thu hoạch thành công: {ok}/{len(slots)} ô\n"
    if harvested:
        msg += "Sản phẩm thu được:\n"
        for name, cnt in harvested.items():
            msg += f"  • {name}: {cnt}\n"
    _send_farm_image(self, data, threadId, type, farm, userId, caption=msg)
def _cmd_buy(self, data, threadId, type, userId, farm, parts):
    if len(parts) < 3:
        self.replyMessageStyle(f"❌ {getattr(self, 'prefix', ',')}nongtrai buy [mã SP] [SL]", data, threadId, type, color="r", title="ERROR", userId=userId)
        return
    code = parts[2].upper()
    qty = int(parts[3]) if len(parts) > 3 and parts[3].isdigit() else 1
    if qty < 1:
        self.replyMessageStyle("Số lượng mua phải là số nguyên dương!", data, threadId, type, color="r", title="ERROR", userId=userId)
        return
    result = shop_logic.handle_buy_product(userId, farm, code, qty, farm_logic.update_player_bag, _expand_farm)
    self.replyMessageStyle(result["message"], data, threadId, type, color=("gr" if result["success"] else "r"), title=("SUCCESS" if result["success"] else "ERROR"), userId=userId)
def _cmd_sell(self, data, threadId, type, userId, farm, parts):
    if len(parts) < 3:
        self.replyMessageStyle(f"❌ {getattr(self, 'prefix', ',')}nongtrai sell [mã SP] [SL|all]", data, threadId, type, color="r", title="ERROR", userId=userId)
        return
    code = parts[2].upper()
    raw_qty = parts[3]
    if raw_qty.lower() == "all":
        qty = "all"
    elif raw_qty.isdigit() and int(raw_qty) > 0:
        qty = int(raw_qty)
    else:
        self.replyMessageStyle("Số lượng không hợp lệ!", data, threadId, type, color="r", title="ERROR", userId=userId)
        return
    def _check_qty(f, c):
        return f["bag"].get(c, 0)
    result = shop_logic.sell_product(userId, farm, code, qty, _check_qty, farm_logic.update_player_bag)
    self.replyMessageStyle(result["message"], data, threadId, type, color=("gr" if result["success"] else "r"), title=("SUCCESS" if result["success"] else "ERROR"), userId=userId)
def nongtr_command(self, message, data, userId, threadId, type):
    msg_text = (getattr(message, "text", "") or str(message)).strip()
    if not msg_text:
        return
    parts = msg_text.split()
    prefix = getattr(self, "prefix", ",") or ","
    cmd_name = parts[0].lstrip(prefix) if parts[0].startswith(prefix) else parts[0]
    if len(parts) < 2:
        return _send_menu(self, data, threadId, type, prefix, cmd_name)
    action = parts[1].lower()
    if action in ("help", "menu", "huongdan", "?"):
        return _send_menu(self, data, threadId, type, prefix, cmd_name)
    farm = _load_player_farm(userId)
    farm_logic.update_soil_status(farm)
    try:
        if action in ("farm", "check", "f"):
            _cmd_farm(self, data, threadId, type, userId, farm)
        elif action in ("tuoinuoc", "tn"):
            _cmd_tuoinuoc(self, data, threadId, type, userId, farm, parts, prefix, cmd_name)
        elif action in ("cuocdat", "cd"):
            _cmd_cuocdat(self, data, threadId, type, userId, farm, parts, prefix, cmd_name)
        elif action in ("xoahat", "bohat", "xh"):
            _cmd_xoahat(self, data, threadId, type, userId, farm, parts, prefix, cmd_name)
        elif action in ("phacay", "pc"):
            _cmd_phacay(self, data, threadId, type, userId, farm, parts, prefix, cmd_name)
        elif action in ("gieohat", "gh"):
            _cmd_gieohat(self, data, threadId, type, userId, farm, parts, prefix, cmd_name)
        elif action in ("use", "u"):
            _cmd_use(self, data, threadId, type, userId, farm, parts, prefix, cmd_name)
        elif action in ("thuhoach", "th"):
            _cmd_thuhoach(self, data, threadId, type, userId, farm, parts, prefix, cmd_name)
        elif action in ("shop", "cuahang"):
            _cmd_shop(self, data, threadId, type, userId, farm)
        elif action in ("buy", "b", "mua"):
            _cmd_buy(self, data, threadId, type, userId, farm, parts)
        elif action == "sell":
            _cmd_sell(self, data, threadId, type, userId, farm, parts)
        elif action in ("kho", "bag"):
            self.replyMessage(Message(text=_bag_breakdown_text(farm)), data, threadId, type)
        elif action == "status":
            self.replyMessage(Message(text=farm_logic.format_status_text(farm)), data, threadId, type)
        else:
            _send_menu(self, data, threadId, type, prefix, cmd_name, note=f'❌ Không có lệnh con "{action}". Xem hướng dẫn bên dưới:')
            return
    finally:
        farm_logic.save_farm(userId, farm)
def make_menu(prefix, cmd_name):
    return (
        "🌾 HƯỚNG DẪN NÔNG TRẠI 🌾\n\n"
        f"1. {prefix}{cmd_name} farm - Xem trạng thái nông trại\n"
        f"2. {prefix}{cmd_name} cuocdat [các ô đất] - Cuốc đất\n"
        f"3. {prefix}{cmd_name} tuoinuoc [các ô đất] - Tưới nước\n"
        f"4. {prefix}{cmd_name} gieohat [mã hạt giống] [các ô đất] - Trồng hạt giống\n"
        f"5. {prefix}{cmd_name} use [mã SP] [các ô đất] - Sử dụng vật phẩm (nước/phân bón)\n"
        f"6. {prefix}{cmd_name} thuhoach [các ô đất] - Thu hoạch\n"
        f"7. {prefix}{cmd_name} xoahat [các ô đất] - Đào bỏ hạt vừa gieo (cần cuốc chim S2)\n"
        f"8. {prefix}{cmd_name} phacay [các ô đất] - Phá bỏ cây đang lớn (cần xẻng S3)\n"
        f"9. {prefix}{cmd_name} shop - Xem cửa hàng\n"
        f"10. {prefix}{cmd_name} buy [mã SP] [SL] - Mua vật phẩm/hạt giống/đất\n"
        f"11. {prefix}{cmd_name} sell [mã SP] [SL|all] - Bán sản phẩm\n"
        f"12. {prefix}{cmd_name} kho - Xem vật phẩm trong kho\n\n"
        "Ô đất có thể nhập nhiều/khoảng: \"1 3-5 7\"\n\n"
        "Lưu ý:\n"
        "- Độ ẩm giảm 10%/giờ nếu không tưới\n"
        "- Đất khô cằn (0% ẩm) cần cuốc (S1) trước khi tưới lại\n"
        "- Hạt chưa nảy mầm (<33% thời gian) chỉ đào được bằng cuốc chim (S2)\n"
        "- Cây đã nảy mầm chỉ phá được bằng xẻng (S3)\n"
        "- Bón phân chỉ dùng được 1 lần/cây, giảm % thời gian sinh trưởng\n"
        "- Từ ô đất thứ 6 trở lên, bán nông sản được cộng thêm % tiền\n"
        f"- Dùng lệnh ntr nếu bạn thấy {cmd_name} là quá dài!!!"
    )
def _send_menu(self, data, threadId, type, prefix=",", cmd_name="nongtrai", note=None):
    caption = make_menu(prefix, cmd_name)
    if note:
        caption = note + "\n\n" + caption
    out_path = os.path.join(DATA_DIR, f"tmp_bg_{int(time.time() * 1000)}.png")
    try:
        result, img_w, img_h = render.draw_background(out_path)
        if result:
            self.sendLocalImage(out_path, threadId, type, message=Message(text=caption), width=img_w, height=img_h)
            return
    except Exception as e:
        logger.errorw(f"[nongtrai] Lỗi vẽ ảnh menu: {e}")
    finally:
        try:
            os.remove(out_path)
        except Exception:
            pass
    self.replyMessageStyle(caption, data, threadId, type, color="yl", title="WARNING", userId=None)
dependencies = {
    "name": "nongtrai",
    "permission": 0,
    "cooldown": 1,
    "description": "Nông Trại - Farming Game",
    "alias": ["nongtrai", "nongtr", "ntr"],
    "main": nongtr_command,
}