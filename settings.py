from __future__ import annotations
from bed import BedCalibratorApp
from menu import MenuApp, MenuDropdown, MenuItem
from typing import TYPE_CHECKING
from util import comma

if TYPE_CHECKING:
    from wakey import Wakey


class SettingsApp(MenuApp):
    def __init__(self, wakey: Wakey):
        def adjust_volume(steps: int):
            wakey.volume += steps

        def choose_area(i: int, area: str):
            wakey.area = area

        def reset():
            wakey.epd.clear()
            wakey.open_home_app()
            wakey.refresh()

        super().__init__(
            wakey,
            "Settings",
            [
                MenuItem("volume", lambda: str(self.wakey.volume), on_adjust=adjust_volume),
                MenuDropdown("area", ["London", "Cirencester", "Oxford", "Cambridge"], choose_area),
                MenuItem(
                    "calibrate bed",
                    lambda: comma(wakey.bed_sensor.threshold_ohms) + " Ω",
                    on_select=lambda: wakey.open_app(BedCalibratorApp),
                ),
                MenuItem("reset", on_select=reset),
            ],
        )
