from __future__ import annotations
from app import App
from home import HomeApp
from scheduler import SchedulerApp
from settings import SettingsApp
from typing import Callable


class MenuItem:
    on_adjust: Callable[[int], None]

    def __init__(
        self,
        label: str,
        value: Callable[[], str] = (lambda: ""),
        on_select: Callable[[], None] = (lambda: None),
        on_adjust: Callable[[int], None] = (lambda _: None),
    ):
        self.label = label
        self.value = value
        self.on_select = on_select
        self.on_adjust = on_adjust


class MenuDropdown(MenuItem):
    def __init__(self, label: str, options: list[str], on_choose: Callable[[int, str], None]):
        self.selected = 0

        def adjust(steps):
            self.selected += steps
            self.selected = self.selected % len(options)
            on_choose(self.selected, options[self.selected])

        super().__init__(label, lambda: options[self.selected], on_adjust=adjust)


class MenuApp(App):
    def __init__(self, wakey: Wakey, title: str, items: list[MenuItem]):
        super().__init__(wakey)
        self.title = title
        self.items = items + [MenuItem("↪ Home", on_select=lambda: wakey.open_app(HomeApp))]
        self.focused = 0
        self.on_refresh = lambda: None
        self.wakey.left_knob.after_rotation = self.move_focus
        self.wakey.left_knob.button.when_pressed = self.select
        self.wakey.right_knob.after_rotation = self.adjust
        self.wakey.right_knob.button.when_pressed = self.select

    def open(self):
        epd = self.wakey.epd
        epd.draw_text(0, 0, self.title, size=20)
        for i, item in enumerate(self.items):
            epd.draw_text(12 + 4, 20 + 4 + (i * (12 + 4)), item.label, size=12)
            epd.draw_text(148, 20 + 4 + (i * (12 + 4)), item.value(), size=12)
        epd.base_update()
        self.display_updated_focus()

    def display_updated_value(self, i: int):
        if self.wakey.app == self:  # only update value if still in this app
            epd = self.wakey.epd
            x1 = 148
            y1 = 20 + 4 + (i * (12 + 4))
            epd.draw_rect(x1, y1, 296, y1 + 12, fill=255)
            epd.draw_text(x1, y1, self.items[i].value(), size=12)
            epd.partial_update()

    def move_focus(self, steps):
        self.focused += steps
        self.focused = self.focused % len(self.items)
        self.display_updated_focus()

    def display_updated_focus(self):
        epd = self.wakey.epd
        epd.draw.rectangle((0, 20, 12, 128), fill=255)
        epd.draw_image(0, 20 + 4 + (self.focused * (12 + 4)), "./icons/pointer 12x12 mono.bmp")
        epd.partial_update()

    def adjust(self, steps):
        self.items[self.focused].on_adjust(steps)
        self.display_updated_value(self.focused)

    def select(self):
        self.items[self.focused].on_select()
        self.display_updated_value(self.focused)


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


from wakey import Wakey
