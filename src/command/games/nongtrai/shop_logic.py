import os
import json
import time
import importlib.util
from threading import Lock
_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
def _load_sibling(name):
    path = os.path.join(_MODULE_DIR, f"{name}.py")
    spec = importlib.util.spec_from_file_location(f"_nongtrai_{name}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
data = _load_sibling("data")
CROPS = data.CROPS
SHOP_ITEMS = data.SHOP_ITEMS
PRODUCT_CODES = data.PRODUCT_CODES
MONEY_FILE = "data/money/money.json"
_money_lock = Lock()
def _load_money():
    if not os.path.exists(MONEY_FILE):
        return {}
    try:
        with open(MONEY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}
def _save_money(money_data):
    os.makedirs(os.path.dirname(MONEY_FILE), exist_ok=True)
    with open(MONEY_FILE, "w", encoding="utf-8") as f:
        json.dump(money_data, f, ensure_ascii=False, indent=4)
def get_balance(user_id):
    with _money_lock:
        return _load_money().get(str(user_id), 0)
def add_balance(user_id, amount):
    with _money_lock:
        money_data = _load_money()
        uid = str(user_id)
        money_data[uid] = money_data.get(uid, 0) + amount
        _save_money(money_data)
        return money_data[uid]
def format_vnd(amount):
    return f"{int(amount):,}".replace(",", ".")
def calculate_land_price(current_plots):
    base_price = SHOP_ITEMS["LAND"]["price"]
    if current_plots >= 4:
        return int(base_price * (2 ** (current_plots - 4)))
    return base_price
def calculate_bonus(plot_count):
    if plot_count < 6:
        return 0
    if plot_count >= 12:
        milestone = (plot_count - 12) // 6 + 2
    else:
        milestone = 1
    bonus_percent = min(milestone * 2.0, 30.0)
    return bonus_percent
def buy_item(user_id, item_key, quantity, current_plots):
    item = SHOP_ITEMS.get(item_key)
    if not item:
        return {"success": False, "message": "Vật phẩm không tồn tại!"}
    if item_key == "LAND":
        if quantity != 1:
            return {"success": False, "message": "Chỉ có thể mua 1 mảnh đất mỗi lần!"}
        total_cost = calculate_land_price(current_plots)
    else:
        total_cost = item["price"] * quantity
    balance = get_balance(user_id)
    if balance < total_cost:
        return {"success": False, "message": f"Bạn không đủ tiền! Cần {format_vnd(total_cost)} VNĐ, bạn chỉ có {format_vnd(balance)} VNĐ"}
    add_balance(user_id, -total_cost)
    return {"success": True, "message": f"Đã mua thành công {quantity} {item['name']} với giá {format_vnd(total_cost)} VNĐ!", "item": item}
def buy_seed(user_id, crop_key, quantity):
    crop = CROPS.get(crop_key)
    if not crop:
        return {"success": False, "message": "Loại cây không tồn tại!"}
    total_cost = crop["seedPrice"] * quantity
    balance = get_balance(user_id)
    if balance < total_cost:
        return {"success": False, "message": f"Bạn không đủ tiền! Cần {format_vnd(total_cost)} VNĐ, bạn chỉ có {format_vnd(balance)} VNĐ"}
    add_balance(user_id, -total_cost)
    return {"success": True, "message": f"Đã mua thành công {quantity} hạt giống {crop['name']} với giá {format_vnd(total_cost)} VNĐ!", "crop": crop}
def handle_buy_product(user_id, farm, buy_code, quantity, update_bag_fn, expand_farm_fn):
    product = PRODUCT_CODES.get(buy_code)
    if not product:
        return {"success": False, "message": "Mã sản phẩm không tồn tại! Dùng lệnh shop để xem danh sách."}
    if not isinstance(quantity, int) or quantity < 1:
        return {"success": False, "message": "Số lượng mua phải là số nguyên dương!"}
    if product["type"] == "ITEM":
        if product["key"] == "LAND":
            result = buy_item(user_id, "LAND", 1, len(farm["plots"]))
            if result["success"]:
                expand_farm_fn(farm)
                result["message"] += f"\nSố ô đất hiện tại: {len(farm['plots'])}"
            return result
        result = buy_item(user_id, product["key"], quantity, len(farm["plots"]))
        if result["success"]:
            update_bag_fn(farm, buy_code, quantity)
        return result
    if product["type"] == "CROP":
        result = buy_seed(user_id, product["key"], quantity)
        if result["success"]:
            update_bag_fn(farm, buy_code, quantity)
        return result
    return {"success": False, "message": "Mã sản phẩm không hợp lệ!"}
def sell_product(user_id, farm, product_code, quantity, check_qty_fn, update_bag_fn):
    current_quantity = check_qty_fn(farm, product_code)
    if current_quantity <= 0:
        return {"success": False, "message": "Bạn không có sản phẩm này trong túi!"}
    sell_quantity = current_quantity if quantity == "all" else quantity
    product_info = PRODUCT_CODES.get(product_code)
    if not product_info:
        return {"success": False, "message": "Mã sản phẩm không hợp lệ!"}
    if sell_quantity > current_quantity:
        return {"success": False, "message": f"Bạn chỉ có {current_quantity}, không đủ để bán {sell_quantity}!"}
    plot_count = len(farm["plots"]) if farm else 4
    bonus_msg = ""
    if product_info["type"] == "PRODUCT":
        crop_info = CROPS[product_info["key"]]
        bonus = calculate_bonus(plot_count)
        base_value = crop_info["harvestValue"] * sell_quantity
        sell_value = int(base_value * (1 + bonus))
        if bonus > 0:
            bonus_msg = f"\n\n💎 Tiền bán nông sản đã tăng thêm {int(bonus * 100)}% nhờ có {plot_count} ô đất!"
        item_name, item_icon = crop_info["name"], crop_info["icon"]
    elif product_info["type"] == "CROP":
        seed_info = CROPS[product_info["key"]]
        sell_value = int(seed_info["seedPrice"] * 0.9) * sell_quantity
        item_name, item_icon = f"Hạt giống {seed_info['name']}", seed_info["icon"]
    elif product_info["type"] == "ITEM":
        item_info = SHOP_ITEMS[product_info["key"]]
        sell_value = int(item_info["price"] * 0.9) * sell_quantity
        item_name, item_icon = item_info["name"], item_info["icon"]
    else:
        return {"success": False, "message": "Loại sản phẩm không hợp lệ!"}
    update_bag_fn(farm, product_code, -sell_quantity)
    add_balance(user_id, sell_value)
    return {
        "success": True,
        "message": f"Đã bán {sell_quantity} {item_icon} {item_name} với giá {format_vnd(sell_value)} VNĐ!{bonus_msg}",
    }
def format_shop_items(land_price):
    msg = "🏪 NÔNG TRẠI SHOP 🏪\n\n📦 VẬT PHẨM:\n"
    for _, item in SHOP_ITEMS.items():
        price = land_price if item["code"] == "L0" else item["price"]
        msg += f"{item['icon']} [{item['code']}] {item['name']}: {format_vnd(price)} VNĐ\n"
        msg += f"➥ {item['description']}\n\n"
    msg += "🌱 HẠT GIỐNG:\n"
    for _, crop in CROPS.items():
        msg += f"{crop['icon']} [{crop['code']}] {crop['name']}: {format_vnd(crop['seedPrice'])} VNĐ\n"
        msg += f"➥ Thu hoạch sau {crop['growthTime'] // 60} phút\n"
        msg += f"➥ Thu hoạch được {format_vnd(crop['harvestValue'])} VNĐ\n\n"
    return msg