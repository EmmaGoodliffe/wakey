from __future__ import annotations
from typing import Callable


class App:
    open: Callable[[], None]
    on_refresh: Callable[[], None]

    def __init__(self, wakey: Wakey):
        self.wakey = wakey


from wakey import Wakey
