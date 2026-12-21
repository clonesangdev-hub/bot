import config
from utils import load_json
class Form:
    __slots__ = ("id", "race_id", "name", "color", "power_multiplier",
                 "image", "aura", "unlock_power")
    def __init__(self, raw):
        self.id = raw["id"]
        self.race_id = raw["race_id"]
        self.name = raw["name"]
        self.color = raw.get("color", "#FFFFFF")
        self.power_multiplier = raw.get("power_multiplier", 1)
        self.image = raw.get("image", "")
        self.aura = raw.get("aura", "")
        self.unlock_power = raw.get("unlock_power", 0)
    def __repr__(self):
        return f"Form({self.id!r}, {self.name!r}, x{self.power_multiplier})"
class TransformManager:
    def __init__(self, json_path=None):
        raw = load_json(json_path or config.FORMS_JSON)
        self._forms = {fid: Form(fdata) for fid, fdata in raw.items()}
    def get(self, form_id):
        form = self._forms.get(form_id)
        if form is None:
            raise KeyError(f"Form khong ton tai: {form_id!r}")
        return form
    def exists(self, form_id):
        return form_id in self._forms
    def forms_for_race(self, race, sort_by_power=False):
        form_ids = race.form_ids if hasattr(race, "form_ids") else\
            _race_form_ids_fallback(race)
        forms = [self.get(fid) for fid in form_ids]
        if sort_by_power:
            forms.sort(key=lambda f: f.power_multiplier)
        return forms
    def unlocked_forms(self, race, current_power):
        return [f for f in self.forms_for_race(race) if current_power >= f.unlock_power]
    def strongest_unlocked(self, race, current_power):
        unlocked = self.unlocked_forms(race, current_power)
        if not unlocked:
            return None
        return max(unlocked, key=lambda f: f.power_multiplier)
    def base_form(self, race):
        forms = self.forms_for_race(race)
        zero = [f for f in forms if f.unlock_power == 0]
        if zero:
            return min(zero, key=lambda f: f.power_multiplier)
        return min(forms, key=lambda f: f.power_multiplier) if forms else None
def _race_form_ids_fallback(race_id):
    import race_manager
    return race_manager.get_race(race_id).form_ids
_manager = None
def get_manager():
    global _manager
    if _manager is None:
        _manager = TransformManager()
    return _manager
def get_form(form_id):
    return get_manager().get(form_id)
def forms_for_race(race):
    return get_manager().forms_for_race(race)
def unlocked_forms(race, current_power):
    return get_manager().unlocked_forms(race, current_power)
def strongest_unlocked(race, current_power):
    return get_manager().strongest_unlocked(race, current_power)
def base_form(race):
    return get_manager().base_form(race)