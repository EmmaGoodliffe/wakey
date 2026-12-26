from __future__ import annotations
from app import App
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from wakey import Wakey


class LoggerApp(App):
    def __init__(self, wakey: Wakey, title: str):
        super().__init__(wakey)
        self.title = title
        self.logs = []
        self.y = 0

    def open(self):
        self.draw_title()

    def draw_title(self):
        epd = self.wakey.epd
        self.y = 0
        print("drawing log title with open app", self.wakey.app)
        epd.draw_text(0, self.y, self.title, size=20)
        self.y += 20 + 4
        epd.base_update()

    def log(self, x: str):
        epd = self.wakey.epd
        if self.y + 12 > 128:  # overflowing
            epd.reset()
            self.draw_title()
            for log in self.logs[-3:]:
                epd.draw_text(0, self.y, log, size=12)
                self.y += 12 + 4
            epd.base_update()
        epd.draw_text(0, self.y, x, size=12)
        self.y += 12 + 4
        epd.partial_update()
        self.logs.append(x)
