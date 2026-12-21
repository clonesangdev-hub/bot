import config
from utils import load_json
class Race:
    __slots__ = ("id", "name", "description", "primary_color", "background",
                 "default_image", "stat_bonus", "form_ids")
    def __init__(self, raw):
        self.id = raw["id"]
        self.name = raw["name"]
        self.description = raw.get("description", "")
        self.primary_color = raw.get("primary_color", "#FFFFFF")
        self.background = raw.get("background", "")
        self.default_image = raw.get("default_image", "")
        self.stat_bonus = raw.get("stat_bonus", {})
        self.form_ids = list(raw.get("forms", []))
    def apply_stat_bonus(self, base_stats):
        result = dict(base_stats)
        for stat_key, mult_key in (
            ("atk", "atk_mult"), ("def_", "def_mult"), ("spd", "spd_mult"),
            ("hp", "hp_mult"), ("ki", "ki_mult"),
        ):
            if stat_key in result and mult_key in self.stat_bonus:
                result[stat_key] = result[stat_key] * self.stat_bonus[mult_key]
        return result
    def __repr__(self):
        return f"Race({self.id!r}, {self.name!r})"
class RaceManager:
    def __init__(self, json_path=None):
        raw = load_json(json_path or config.RACES_JSON)
        self._races = {rid: Race(rdata) for rid, rdata in raw.items()}
    def get(self, race_id):
        race = self._races.get(race_id)
        if race is None:
            raise KeyError(f"Chung toc khong ton tai: {race_id!r} "
                            f"(cac chung toc hop le: {sorted(self._races)})")
        return race
    def exists(self, race_id):
        return race_id in self._races
    def all(self):
        return list(self._races.values())
    def all_ids(self):
        return list(self._races.keys())
    def count(self):
        return len(self._races)
_manager = None
def get_manager():
    global _manager
    if _manager is None:
        _manager = RaceManager()
    return _manager
def get_race(race_id):
    return get_manager().get(race_id)
def list_races():
    return get_manager().all()