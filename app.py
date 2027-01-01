from __future__ import annotations
from typing import Callable, TYPE_CHECKING

if TYPE_CHECKING:
    from wakey import Wakey


class App:
    open: Callable[[], None]
    on_refresh: Callable[[], None]

    def __init__(self, wakey: Wakey):
        self.wakey = wakey

    def close(self):
        print("closed", self)
