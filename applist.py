from menu import MenuApp, MenuItem
from scheduler import SchedulerApp
from settings import SettingsApp
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from wakey import Wakey


class AppList(MenuApp):
    def __init__(self, wakey: Wakey):
        super().__init__(
            wakey,
            "Apps",
            [
                MenuItem("Scheduler", on_select=lambda: wakey.open_app(SchedulerApp)),
                MenuItem("Settings", on_select=lambda: wakey.open_app(SettingsApp)),
                # TODO: bed calibrator
            ],
        )
