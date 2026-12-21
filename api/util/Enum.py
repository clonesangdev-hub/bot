import enum
class Enum(enum.Enum):
    def __repr__(self):
        return "{}.{}".format(type(self).__name__, self.name)
class PermissionLevel(Enum):
    USER        = 0
    GROUP_ADMIN = 1
    BOT_ADMIN   = 2
    HIGH_ADMIN  = 3
    DEVELOPER   = 4
    OWNER       = 5
    ROOT_OWNER  = 6
    @classmethod
    def label(cls, level: int) -> str:
        _map = {
            0: "Người dùng",
            1: "Admin Nhóm",
            2: "Admin Bot",
            3: "Super Admin",
            4: "Developer",
            5: "Owner Phụ",
            6: "Owner Gốc",
        }
        return _map.get(level, "Không xác định")
    @classmethod
    def from_int(cls, level: int) -> "PermissionLevel":
        try:
            return cls(level)
        except ValueError:
            return cls.USER
class MsgStyle(Enum):
    SUCCESS = "gr"
    WARNING = "yl"
    ERROR   = "r"
    INFO    = "or"
    @property
    def title(self) -> str:
        return self.name
class CommandStatus(Enum):
    ENABLED  = True
    DISABLED = False
class ThreadType(Enum):
    USER  = 0
    GROUP = 1