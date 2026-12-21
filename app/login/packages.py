import importlib
from app.library.packages import *
from app.module.apiQr import *

logindb = os.path.join(os.environ.get("DATA_DIR", "data/config"), "login.json")
clientlist: Dict[str, object] = {}
mainclient = None
lock = threading.Lock()
shutdown_event = threading.Event()


def get_zrcapis_cls():
    """Lazily resolve zrcapis without circular or duplicate main.py imports."""
    main_mod = sys.modules.get("__main__")
    if main_mod is not None and hasattr(main_mod, "zrcapis"):
        return getattr(main_mod, "zrcapis")
    mod = sys.modules.get("main")
    if mod is not None and hasattr(mod, "zrcapis"):
        return getattr(mod, "zrcapis")
    return importlib.import_module("main").zrcapis
