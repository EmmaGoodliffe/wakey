from __future__ import annotations
from menu import MenuApp, MenuDropdown, MenuItem
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from main import Wakey

class SettingsApp(MenuApp):
    def __init__(self, wakey: Wakey):
        def adjust_volume(steps: int):
            wakey.volume += steps

        def refresh():
            wakey.refresh()

        super().__init__(
            wakey,
            "Settings",
            [
                MenuItem("volume", lambda: str(self.wakey.volume), on_adjust=adjust_volume),
                MenuDropdown(
                    "postcode",
                    ["SW7 4HJ", "GL7 5RP", "OX1 3BH", "CB2 1RF"],
                    lambda i, postcode: print("chose", postcode),
                ),
                MenuItem("refresh", on_select=refresh),
            ],
        )



