from __future__ import annotations
from bed import BedCalibratorApp
from menu import MenuApp, MenuDropdown, MenuItem
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from wakey import Wakey


class SettingsApp(MenuApp):
    def __init__(self, wakey: Wakey):
        def adjust_volume(steps: int):
            wakey.volume += steps

        def refresh():
            wakey.refresh()
            wakey.open_home_app()

        def choose_area(i: int, area: str):
            wakey.area = area

        super().__init__(
            wakey,
            "Settings",
            [
                MenuItem("volume", lambda: str(self.wakey.volume), on_adjust=adjust_volume),
                MenuDropdown("area", ["London", "Cirencester", "Oxford", "Cambridge"], choose_area),
                MenuItem(
                    "calibrate bed sensor",
                    lambda: str(wakey.bed_sensor.threshold_ohms) + " Ω",
                    on_select=lambda: wakey.open_app(BedCalibratorApp),
                ),
                MenuItem("refresh", on_select=refresh),
            ],
        )
