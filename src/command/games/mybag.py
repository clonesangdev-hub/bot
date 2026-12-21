from app.core.index import *
from src.command.games._nongtrai_impl import mybagCommand as _main
dependencies = {
    "name":        "mybag",
    "alias":       ['bag', 'tuido'],
    "permission":  0,
    "cooldown":    5,
    "description": "Xem túi đồ nông sản của bạn",
    "main":        _main,
}