import os
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
RACES_JSON = os.path.join(DATA_DIR, "races.json")
FORMS_JSON = os.path.join(DATA_DIR, "forms.json")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
ASSETS_BACKGROUND_DIR = os.path.join(ASSETS_DIR, "background")
ASSETS_MODEL_DIR = os.path.join(ASSETS_DIR, "model")
ASSETS_AURA_DIR = os.path.join(ASSETS_DIR, "aura")
ASSETS_RACE_DIR = os.path.join(ASSETS_DIR, "race")
ASSETS_FORM_DIR = os.path.join(ASSETS_DIR, "form")
FONT_DIR = os.path.join(BASE_DIR, "assets", "font")
CANVAS_WIDTH = 1600
CANVAS_HEIGHT = 2200
HUD_BASE_COLOR = "#0A0E14"
HUD_LINE_COLOR = "#3FE0FF"
HUD_TEXT_COLOR = "#E8F6FF"
HUD_DIM_TEXT_COLOR = "#7C93A3"
CORE_FIELDS = [
    ("name", "TEN", "text"),
    ("race_name", "CHUNG TOC", "text"),
    ("form_name", "FORM", "text"),
    ("power_level", "POWER LEVEL", "power"),
    ("level", "LEVEL", "number"),
    ("exp", "EXP", "power"),
]
COMBAT_FIELDS = [
    ("hp", "HP", "power"),
    ("ki", "KI", "power"),
    ("atk", "ATK", "power"),
    ("def_", "DEF", "power"),
    ("spd", "SPD", "power"),
    ("critical", "CRITICAL", "percent"),
    ("critical_damage", "CRITICAL DAMAGE", "percent"),
    ("dodge", "DODGE", "percent"),
    ("block", "BLOCK", "percent"),
    ("penetration", "PENETRATION", "percent"),
    ("life_steal", "LIFE STEAL", "percent"),
]
PROGRESS_FIELDS = [
    ("mastery_form", "MASTERY FORM", "percent"),
    ("transformation_pct", "TRANSFORMATION", "percent"),
    ("rank", "RANK", "text"),
]
LOADOUT_FIELDS = [
    ("weapon", "WEAPON", "text"),
    ("armor", "ARMOR", "text"),
    ("pet", "PET", "text"),
    ("master", "MASTER", "text"),
    ("guild", "GUILD", "text"),
]
ECONOMY_FIELDS = [
    ("money", "MONEY", "power"),
    ("dragon_stone", "DRAGON STONE", "power"),
]
ALL_FIELDS = CORE_FIELDS + COMBAT_FIELDS + PROGRESS_FIELDS + LOADOUT_FIELDS + ECONOMY_FIELDS