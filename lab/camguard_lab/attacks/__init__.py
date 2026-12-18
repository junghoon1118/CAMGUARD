from .slow_scan import SlowScan
from .slow_login import SlowLogin
from .trickle import Trickle

ATTACKS = {cls.name: cls for cls in (SlowScan, SlowLogin, Trickle)}
