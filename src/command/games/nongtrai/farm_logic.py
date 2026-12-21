import os
import time
import importlib.util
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
SOIL_STATUS = data.SOIL_STATUS
FERTILIZER_KEYS = data.FERTILIZER_KEYS
DATA_DIR = "modules/cache/nongtr"
os.makedirs(DATA_DIR, exist_ok=True)
DEFAULT_PLOT_COUNT = 4
WATER_DECAY_PER_HOUR = 10
def _new_plot():
    return {
        "crop": None,
        "plantedAt": None,
        "waterLevel": 100,
        "lastWateredAt": time.time(),
        "status": SOIL_STATUS["GOOD"],
        "fertilized": [],
    }
def _migrate_old_schema(old):
    old_slots = old.get("slots") or {}
    plot_count = max(len(old_slots), DEFAULT_PLOT_COUNT)
    farm = {
        "bag": dict(old.get("inventory") or {}),
        "plots": [_new_plot() for _ in range(plot_count)],
        "_migrated_gold": old.get("gold", 0),
    }
    return farm
def load_farm(user_id):
    path = os.path.join(DATA_DIR, f"{user_id}.json")
    if not os.path.exists(path):
        farm = {"bag": {}, "plots": [_new_plot() for _ in range(DEFAULT_PLOT_COUNT)]}
        save_farm(user_id, farm)
        return farm
    import json
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except Exception:
        raw = {}
    if "plots" not in raw:
        farm = _migrate_old_schema(raw)
        migrated_gold = farm.pop("_migrated_gold", 0)
        save_farm(user_id, farm)
        return farm, migrated_gold
    if "bag" not in raw:
        raw["bag"] = {}
    return raw, 0
def save_farm(user_id, farm):
    import json
    path = os.path.join(DATA_DIR, f"{user_id}.json")
    tmp = farm.copy()
    tmp.pop("_migrated_gold", None)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(tmp, f, ensure_ascii=False, indent=2)
def update_player_bag(farm, item_key, quantity):
    farm["bag"][item_key] = farm["bag"].get(item_key, 0) + quantity
    if farm["bag"][item_key] <= 0:
        farm["bag"].pop(item_key, None)
    return farm["bag"].get(item_key, 0)
def _current_water_level(plot, now):
    hours_elapsed = int((now - plot["lastWateredAt"]) // 3600)
    return max(0, 100 - hours_elapsed * WATER_DECAY_PER_HOUR)
def _status_from_water(level):
    if level <= 0:
        return SOIL_STATUS["DRY"]
    if level <= 40:
        return SOIL_STATUS["LOW_WATER"]
    return SOIL_STATUS["GOOD"]
def update_soil_status(farm):
    now = time.time()
    changed = False
    for plot in farm["plots"]:
        if not plot.get("lastWateredAt"):
            continue
        level = _current_water_level(plot, now)
        status = _status_from_water(level)
        if plot["waterLevel"] != level or plot["status"] != status:
            plot["waterLevel"] = level
            plot["status"] = status
            changed = True
    return changed
def dig_soil(farm, plot_index):
    plots = farm["plots"]
    if plot_index < 0 or plot_index >= len(plots):
        return {"success": False, "message": "Ô đất không tồn tại!", "plotIndex": plot_index}
    plot = plots[plot_index]
    now = time.time()
    level = _current_water_level(plot, now)
    plot["status"] = _status_from_water(level)
    plot["waterLevel"] = level
    if plot["status"] != SOIL_STATUS["DRY"]:
        return {"success": False, "message": "Chỉ có thể cuốc đất khi đất ở trạng thái khô cằn!", "plotIndex": plot_index}
    if farm["bag"].get("S1", 0) <= 0:
        return {"success": False, "message": "Bạn không có cuốc trong túi đồ! Hãy mua cuốc (S1) từ shop.", "plotIndex": plot_index}
    update_player_bag(farm, "S1", -1)
    plot["waterLevel"] = 10
    plot["status"] = SOIL_STATUS["LOW_WATER"]
    plot["lastWateredAt"] = now - 3600 * 9
    return {"success": True, "message": "Đã cuốc đất thành công! Hãy tưới nước để đất trở nên tốt hơn.", "plotIndex": plot_index}
def water_plot(farm, plot_index):
    plots = farm["plots"]
    if plot_index < 0 or plot_index >= len(plots):
        return {"success": False, "message": "Ô đất không tồn tại!", "plotIndex": plot_index}
    plot = plots[plot_index]
    now = time.time()
    level = _current_water_level(plot, now)
    plot["status"] = _status_from_water(level)
    plot["waterLevel"] = level
    if plot["status"] == SOIL_STATUS["DRY"]:
        return {"success": False, "message": "Đất đã khô cằn, cần dùng cuốc (S1) để cuốc đất trước khi tưới nước!", "plotIndex": plot_index}
    if level >= 100:
        return {"success": False, "message": "Độ ẩm đã đạt tối đa (100%), không cần tưới thêm nước!", "plotIndex": plot_index}
    if farm["bag"].get("W1", 0) <= 0:
        return {"success": False, "message": "Bạn không có bình nước trong túi đồ! Hãy mua bình nước (W1) từ shop.", "plotIndex": plot_index}
    update_player_bag(farm, "W1", -1)
    target_level = min(100, level + 60)
    hours_needed = (100 - target_level) / WATER_DECAY_PER_HOUR
    plot["lastWateredAt"] = now - hours_needed * 3600
    plot["waterLevel"] = target_level
    plot["status"] = SOIL_STATUS["GOOD"] if target_level > 40 else SOIL_STATUS["LOW_WATER"]
    return {"success": True, "message": "Tưới nước thành công! Đất đã trở nên tươi tốt.", "plotIndex": plot_index}
def remove_seed(farm, plot_index):
    plots = farm["plots"]
    if plot_index < 0 or plot_index >= len(plots):
        return {"success": False, "message": "Ô đất không tồn tại!", "plotIndex": plot_index}
    plot = plots[plot_index]
    if not plot["crop"]:
        return {"success": False, "message": "Không có cây để xóa hạt!", "plotIndex": plot_index}
    crop_info = CROPS[plot["crop"]]
    now = time.time()
    growth_time = plot["plantedAt"] + crop_info["growthTime"]
    progress = (now - plot["plantedAt"]) / crop_info["growthTime"]
    if now >= growth_time:
        return {"success": False, "message": "Cây đã sẵn sàng thu hoạch, không thể đào hạt giống!", "plotIndex": plot_index}
    if progress >= 0.33:
        return {"success": False, "message": "Hạt đã nảy mầm, không thể đào hạt giống, vui lòng dùng xẻng để phá cây!", "plotIndex": plot_index}
    if farm["bag"].get("S2", 0) <= 0:
        return {"success": False, "message": "Bạn không có cuốc chim trong túi đồ! Hãy mua cuốc chim (S2) từ shop.", "plotIndex": plot_index}
    update_player_bag(farm, "S2", -1)
    plot["crop"] = None
    plot["plantedAt"] = None
    plot["fertilized"] = []
    return {"success": True, "message": f"Đã xóa hạt {crop_info['icon']} {crop_info['name']} thành công!", "plotIndex": plot_index}
def destroy_plant(farm, plot_index):
    plots = farm["plots"]
    if plot_index < 0 or plot_index >= len(plots):
        return {"success": False, "message": "Ô đất không tồn tại!", "plotIndex": plot_index}
    plot = plots[plot_index]
    if not plot["crop"]:
        return {"success": False, "message": "Không có cây để phá!", "plotIndex": plot_index}
    crop_info = CROPS[plot["crop"]]
    now = time.time()
    growth_time = plot["plantedAt"] + crop_info["growthTime"]
    progress = (now - plot["plantedAt"]) / crop_info["growthTime"]
    if now >= growth_time:
        return {"success": False, "message": "Cây đã sẵn sàng thu hoạch, hãy thu hoạch thay vì phá cây!", "plotIndex": plot_index}
    if progress < 0.33:
        return {"success": False, "message": "Hạt giống chưa nảy mầm, vui lòng dùng cuốc chim để đào hạt giống!", "plotIndex": plot_index}
    if farm["bag"].get("S3", 0) <= 0:
        return {"success": False, "message": "Bạn không có xẻng trong túi đồ! Hãy mua xẻng (S3) từ shop.", "plotIndex": plot_index}
    update_player_bag(farm, "S3", -1)
    plot["crop"] = None
    plot["plantedAt"] = None
    plot["fertilized"] = []
    return {"success": True, "message": f"Đã phá cây {crop_info['icon']} {crop_info['name']} thành công!", "plotIndex": plot_index}
def plant_crop(farm, plot_index, crop_code):
    plots = farm["plots"]
    if plot_index < 0 or plot_index >= len(plots):
        return {"success": False, "message": "Ô đất không tồn tại!", "plotIndex": plot_index}
    plot = plots[plot_index]
    if plot["crop"]:
        return {"success": False, "message": "Ô đất này đã có cây đang trồng!", "plotIndex": plot_index}
    if plot["status"] == SOIL_STATUS["DRY"]:
        return {"success": False, "message": "Đất đã khô cằn, cần phải cuốc đất và tưới nước trước khi trồng cây!", "plotIndex": plot_index}
    if plot["waterLevel"] <= 40:
        return {"success": False, "message": "Độ ẩm đất quá thấp (≤40%), hãy tưới nước trước khi trồng cây!", "plotIndex": plot_index}
    product_info = PRODUCT_CODES.get(crop_code)
    if not product_info or product_info["type"] != "CROP":
        return {"success": False, "message": "Mã hạt giống không hợp lệ!", "plotIndex": plot_index}
    if farm["bag"].get(crop_code, 0) <= 0:
        return {"success": False, "message": "Bạn không có hạt giống này trong túi đồ!", "plotIndex": plot_index}
    update_player_bag(farm, crop_code, -1)
    plot["crop"] = product_info["key"]
    plot["plantedAt"] = time.time()
    plot["fertilized"] = []
    crop_info = CROPS[product_info["key"]]
    return {
        "success": True,
        "message": f"Đã trồng thành công {crop_info['icon']} {crop_info['name']}!\nThu hoạch sau {crop_info['growthTime'] // 60} phút.",
        "plotIndex": plot_index,
    }
def use_fertilizer_or_tool(farm, plot_index, item_key):
    item = SHOP_ITEMS.get(item_key)
    if not item:
        return {"success": False, "message": "Vật phẩm không tồn tại!", "plotIndex": plot_index}
    if item_key == "WATER":
        return water_plot(farm, plot_index)
    if item_key == "SHOVEL":
        return dig_soil(farm, plot_index)
    if item_key in FERTILIZER_KEYS:
        plots = farm["plots"]
        if plot_index < 0 or plot_index >= len(plots):
            return {"success": False, "message": "Ô đất không tồn tại!", "plotIndex": plot_index}
        plot = plots[plot_index]
        if not plot["crop"]:
            return {"success": False, "message": "Không có cây để bón phân!", "plotIndex": plot_index}
        plot.setdefault("fertilized", [])
        if item_key in plot["fertilized"]:
            return {"success": False, "message": f"Cây này đã được bón {item['name']} rồi!", "plotIndex": plot_index}
        now = time.time()
        total_growth = CROPS[plot["crop"]]["growthTime"]
        time_left = plot["plantedAt"] + total_growth - now
        if time_left <= 0:
            return {"success": False, "message": "Cây đã sẵn sàng thu hoạch, không thể bón phân!", "plotIndex": plot_index}
        reduction = time_left * item["effect"]
        plot["plantedAt"] -= reduction
        plot["fertilized"].append(item_key)
        reduced_minutes = round(reduction / 60)
        return {"success": True, "message": f"Đã bón {item['name']}, giảm {reduced_minutes} phút thời gian phát triển!", "plotIndex": plot_index}
    return {"success": False, "message": "Không thể sử dụng vật phẩm này!", "plotIndex": plot_index}
def harvest_crop(farm, plot_index):
    plots = farm["plots"]
    if plot_index < 0 or plot_index >= len(plots):
        return {"success": False, "message": "Ô đất không tồn tại!", "plotIndex": plot_index}
    plot = plots[plot_index]
    if not plot["crop"]:
        return {"success": False, "message": "Không có cây để thu hoạch!", "plotIndex": plot_index}
    crop_info = CROPS[plot["crop"]]
    now = time.time()
    growth_time = plot["plantedAt"] + crop_info["growthTime"]
    if now < growth_time:
        time_left = int(growth_time - now) + 1
        return {"success": False, "message": f"Cây chưa đủ thời gian thu hoạch!\nCòn {format_seconds(time_left)} nữa.", "plotIndex": plot_index}
    harvest_code = f"{crop_info['code']}_TP"
    update_player_bag(farm, harvest_code, 1)
    plot["crop"] = None
    plot["plantedAt"] = None
    plot["fertilized"] = []
    return {
        "success": True,
        "message": f"Thu hoạch thành công {crop_info['icon']} {crop_info['name']}!",
        "product": {"name": crop_info["name"], "icon": crop_info["icon"], "code": harvest_code},
        "plotIndex": plot_index,
    }
def is_valid_slot_input(text):
    parts = text.strip().split()
    if not parts:
        return False
    for part in parts:
        if part.isdigit():
            if int(part) <= 0:
                return False
        elif "-" in part:
            bits = part.split("-")
            if len(bits) != 2 or not all(b.isdigit() for b in bits):
                return False
            start, end = int(bits[0]), int(bits[1])
            if start <= 0 or end <= 0:
                return False
        else:
            return False
    return True
def parse_slot_ranges(text):
    slots = set()
    for part in text.strip().split():
        if "-" in part and not part.startswith("-"):
            bits = part.split("-")
            if len(bits) == 2 and all(b.isdigit() for b in bits):
                start, end = int(bits[0]), int(bits[1])
                for i in range(min(start, end), max(start, end) + 1):
                    slots.add(i - 1)
                continue
        if part.isdigit():
            slots.add(int(part) - 1)
    return sorted(slots)
def format_seconds(total_seconds):
    total_seconds = max(0, int(total_seconds))
    h, rem = divmod(total_seconds, 3600)
    m, s = divmod(rem, 60)
    parts = []
    if h:
        parts.append(f"{h} giờ")
    if m:
        parts.append(f"{m} phút")
    if s or not parts:
        parts.append(f"{s} giây")
    return " ".join(parts)
def group_consecutive_results(results):
    if not results:
        return ""
    grouped = []
    current = {"start": results[0]["plotIndex"], "message": results[0]["message"], "success": results[0]["success"]}
    for i in range(1, len(results) + 1):
        if (
            i < len(results)
            and results[i]["message"] == current["message"]
            and results[i]["success"] == current["success"]
            and results[i]["plotIndex"] == results[i - 1]["plotIndex"] + 1
        ):
            continue
        start_plot = current["start"] + 1
        end_plot = results[i - 1]["plotIndex"] + 1
        mark = "✅" if current["success"] else "❌"
        if start_plot == end_plot:
            grouped.append(f"Ô {start_plot}: {mark} {current['message']}")
        else:
            grouped.append(f"Ô {start_plot}->{end_plot}: {mark} {current['message']}")
        if i < len(results):
            current = {"start": results[i]["plotIndex"], "message": results[i]["message"], "success": results[i]["success"]}
    return "\n\n".join(grouped)
def format_status_text(farm):
    text = "🌾 NÔNG TRẠI CỦA BẠN 🌾\n\n"
    results = []
    now = time.time()
    for index, plot in enumerate(farm["plots"]):
        if plot["crop"]:
            crop_info = CROPS[plot["crop"]]
            time_left = max(0, plot["plantedAt"] + crop_info["growthTime"] - now)
            msg = f"Đang trồng {crop_info['icon']} {crop_info['name']} : "
            msg += "✨ Có thể thu hoạch\n" if time_left <= 0 else f"⏳ Còn {format_seconds(time_left)}\n"
            if plot.get("fertilized"):
                names = ", ".join(SHOP_ITEMS[t]["name"] for t in plot["fertilized"])
                msg += f"Đã bón: {names}\n"
        else:
            msg = "Chưa trồng cây 🚜\n"
        msg += f"Độ ẩm: {plot['waterLevel']}% ({plot['status']})"
        results.append({"plotIndex": index, "success": True, "message": msg})
    text += group_consecutive_results(results)
    return text