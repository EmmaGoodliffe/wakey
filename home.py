from __future__ import annotations
from app import App
from applist import AppList
from datetime import datetime, timedelta
from re import search, sub
from schedule import schedule
from threading import Timer
from typing import TYPE_CHECKING
from util import not_none

if TYPE_CHECKING:
    from wakey import Wakey


class HomeApp(App):
    def __init__(self, wakey: Wakey):
        super().__init__(wakey)
        wakey.left_knob.after_rotation = lambda _: wakey.open_app(AppList)
        wakey.left_knob.button.when_pressed = lambda: wakey.open_app(AppList)
        wakey.right_knob.after_rotation = lambda _: wakey.open_app(AppList)
        wakey.right_knob.button.when_pressed = lambda: wakey.open_app(AppList)
        self.timer: Timer | None = None

    def open(self):
        buzz_time = self.wakey.get_buzz_time()
        icons: list[str | None] = [
            "bed" if self.wakey.bed_sensor.in_bed() else None,
            "snooze" if self.wakey.snoozed else "alarm",
            "refresh",
            None if self.wakey.rain_time == None else "rain",
        ]
        annotations = [
            "",
            "" if buzz_time == None else buzz_time.strftime("%H:%M"),
            "" if self.wakey.last_refresh == None else self.wakey.last_refresh.strftime("%H:%M"),
            "" if self.wakey.rain_time == None else self.wakey.rain_time,
        ]
        epd = self.wakey.epd
        w, h = epd.epd.height, epd.epd.width  # 296x128
        pad = 7
        dim = 24
        spacing = 6
        for i, icon in enumerate(icons):
            x = w - dim
            y = pad + i * (dim + spacing)
            if icon != None:
                epd.draw_image(x, y, f"./icons/{icon} 24x24 mono.bmp")
            epd.draw_text(x - 36, y + 4, annotations[i], size=dim // 2)
        epd.draw.line((224, 0, 224, h))
        event = self.wakey.next_event
        if event != None:
            y = 0
            epd.draw_text(0, y, datetime.strptime(event["start"], "%Y-%m-%dT%H:%M:%S.%fZ").strftime("%H:%M"), size=16)
            y += 16
            trunc_title_lines = epd.draw_truncated_text(0, y, 224, event["title"], size=24, font="Poly.ttf")
            y += 24 + 4
            if event["location"]:
                epd.draw_image(0, y, "./icons/directions 24x24 mono.bmp")
                y += 4
                epd.draw_truncated_text(dim + 4, y, 224 - (dim + 4), event["location"], size=12)
                y += 12 + 8
            cal = not_none(search(r"(\w+)\b", event["calendar"])).groups()[0]
            lines = trunc_title_lines + sub(r"http(.*?)(\s|$)", "↗ ", event["description"]).split("\n")
            desc = " // ".join([l.strip() for l in lines if len(l.strip())])
            epd.draw_wrapped_text(0, y, 224, f"({cal}) {desc}", size=12)
        epd.base_update()
        self.draw_time()

    def draw_time(self):
        if isinstance(self.wakey.app, HomeApp):
            now = datetime.now()
            print(f"🕰️ time {now.strftime('%H:%M:%S')}")
            epd = self.wakey.epd
            epd.draw_rect(224 - 48, 128 - 16, 224 - 1, 128, fill=255)
            epd.draw_text(224 - 48, 128 - 16, now.strftime("%H:%M"), size=16)
            epd.partial_update()
            self.timer = schedule(now.replace(second=1) + timedelta(minutes=1), self.draw_time)

    def close(self):
        if self.timer:
            self.timer.cancel()

    def on_refresh(self):
        self.open()
