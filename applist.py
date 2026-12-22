from __future__ import annotations
from app import App
from datetime import datetime
from menu import MenuApp, MenuItem, MenuDropdown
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


class HomeApp(App):
    def __init__(self, wakey: Wakey):
        super().__init__(wakey)
        open_app_list = lambda: wakey.open_app(AppList)
        wakey.left_knob.after_rotation = lambda _: open_app_list()
        wakey.left_knob.button.when_pressed = open_app_list
        wakey.right_knob.after_rotation = lambda _: open_app_list()
        wakey.right_knob.button.when_pressed = open_app_list

    def open(self):
        alarm_time = self.wakey.get_alarm_time()
        icons = ["bed", "snooze" if self.wakey.snoozed else "alarm", "refresh", "rain"]
        annotations = [
            "",
            "" if alarm_time == None else alarm_time.strftime("%H:%M"),
            "" if self.wakey.last_refresh == None else self.wakey.last_refresh.strftime("%H:%M"),
            "" if self.wakey.rain_time == None else self.wakey.rain_time.strftime("%H:%M"),
        ]
        epd = self.wakey.epd
        w, h = epd.epd.height, epd.epd.width  # 296x128
        pad = 7
        dim = 24
        spacing = 6
        for i, icon in enumerate(icons):
            x = w - (dim + pad)
            y = pad + i * (dim + spacing)
            epd.draw_image(x, y, f"./icons/{icon} 24x24 mono.bmp")
            epd.draw_text(x - 32, y + 4, annotations[i], size=dim // 2)
        epd.draw.line((224, 0, 224, h))
        event = self.wakey.next_event
        if event != None:
            y = pad
            epd.draw_text(pad, y, datetime.strptime(event["start"], "%Y-%m-%dT%H:%M:%S.%fZ").strftime("%H:%M"), size=16)
            y += 16
            epd.draw_text(pad, y, event["title"], size=36)
            y += 36 + 4
            epd.draw_image(pad, y, "./icons/directions 24x24 mono.bmp")
            y += 4
            epd.draw_text(pad + dim, y, event["location"], size=12)
            y += 12 + 8
            epd.draw_text(pad, y, event["description"], size=12)
        epd.full_update()

    def on_refresh(self):
        self.open()
