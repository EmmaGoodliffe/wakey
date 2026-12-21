from __future__ import annotations

from datetime import date, datetime, timedelta
from epd import MyEpd
from gpiozero import Button
from knob import Knob
from requests import get
from time import sleep
from typing import Callable, Literal, Sequence, TypeVar

T = TypeVar("T")


def clamp(x: float, bottom: float, top: float):
    """get a clamped `x` value, guaranteed to be between `bottom` and `top`"""
    return max(min(x, top), bottom)


def first(xs: Sequence[T]):
    """get first element of `xs` (or `None` if there aren't any elements)"""
    return None if len(xs) == 0 else xs[0]


def sleep_mins(mins: float):
    """same as `sleep(secs * 60)` except a `KeyboardInterrupt` will work"""
    print(f"😴 sleeping for {mins:.2f} mins")
    secs = mins * 60
    start = datetime.now()
    try:
        if secs < 2:
            sleep(secs)
        else:
            for i in range(int(secs // 2)):
                sleep(2)
            sleep(secs % 2)
    except KeyboardInterrupt:
        raise Exception("⛔ sleep was interrupted")
    diff = datetime.now() - start
    if abs(diff.seconds - secs) > 3:
        raise Exception(f"accidentally slept for {diff.seconds} secs when {secs} were requested")


def error(message: str):
    raise Exception(message)


class DailyTime:
    def __init__(self, hour: int, min: int):
        if hour > 23:
            raise Exception(f"can't have time with hour {hour}")
        if min > 59:
            raise Exception(f"can't have time with min {min}")
        self.hour = hour
        self.min = min

    def __repr__(self) -> str:
        return str(self.hour).rjust(2, "0") + ":" + str(self.min).rjust(2, "0")


class ManualAlarm:
    def __init__(self, time: DailyTime, trigger: Callable[[], bool]):
        self.time = time
        self.trigger = trigger


class App:
    open: Callable[[], None]
    on_refresh: Callable[[], None]

    def __init__(self, wakey: Wakey):
        self.wakey = wakey



class MenuItem:
    on_adjust: Callable[[int], None]

    def __init__(
        self,
        label: str,
        value: Callable[[], str],
        on_select: Callable[[], None] = (lambda: None),
        on_adjust: Callable[[int], None] = (lambda _:None),
    ):
        self.label = label
        self.value = value
        self.on_select = on_select
        self.on_adjust = on_adjust


class MenuDropdown(MenuItem):
    def __init__(self, label: str, options: list[str]):
        self.selected = 0

        def adjust(steps):
            self.selected += steps
            self.selected = self.selected % len(options)

        super().__init__(label, lambda: options[self.selected], lambda: None, adjust)


class MenuApp(App):
    def __init__(self, wakey: Wakey, title: str, items: list[MenuItem]):
        super().__init__(wakey)
        self.title = title
        self.items = items
        self.focused = 0
        self.on_refresh = lambda: None
        self.wakey.left_knob.rotor.when_rotated_clockwise = self.focus_down
        self.wakey.left_knob.rotor.when_rotated_counter_clockwise = self.focus_up
        self.wakey.left_knob.button.when_pressed = self.select
        self.wakey.right_knob.rotor.when_rotated_clockwise = self.adjust_up
        self.wakey.right_knob.rotor.when_rotated_counter_clockwise = self.adjust_down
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
        if self.wakey.app == self: # only update value if still in this app
            epd = self.wakey.epd
            x1 = 148
            y1 = 20 + 4 + (i * (12 + 4))
            epd.draw_rect(x1, y1, 296, y1 + 12, fill=255)
            epd.draw_text(x1, y1, self.items[i].value(), size=12)
            epd.partial_update()

    def focus_up(self):
        self.focused -= 1
        self.focused = self.focused % len(self.items)
        self.display_updated_focus()
    
    def focus_down(self):
        self.focused += 1
        self.focused = self.focused % len(self.items)
        self.display_updated_focus()
    
    def display_updated_focus(self):
        epd = self.wakey.epd
        epd.draw.rectangle((0, 20, 12, 128), fill=255)
        epd.draw_image(0, 20 + 4 + (self.focused * (12 + 4)), "./icons/pointer 12x12 mono.bmp")
        epd.partial_update()

    def adjust_up(self):
        print('adjusting up')
        self.items[self.focused].on_adjust(1)
        self.display_updated_value(self.focused)

    def adjust_down(self):
        print('adjusting down')
        self.items[self.focused].on_adjust(-1)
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
                MenuItem("Home", lambda: "", lambda: wakey.open_app(HomeApp)),
                MenuItem("Scheduler", lambda: "", lambda: wakey.open_app(HomeApp)),
                MenuItem("Settings", lambda: "", lambda: wakey.open_app(SettingsApp)),
                # TODO: bed calibrator
            ],
        )


class SettingsApp(MenuApp):
    def __init__(self, wakey: Wakey):
        def adjust_volume(steps: int):
            wakey.volume += steps
        
        def refresh():
            wakey.refresh()
            wakey.open_app(HomeApp)

        super().__init__(
            wakey,
            "Settings",
            [
                MenuItem("volume", lambda: str(self.wakey.volume), lambda: None, adjust_volume),
                MenuDropdown("postcode", ["SW7 4HJ", "GL7 5RP", "OX1 3BH", "CB2 1RF"]),
                MenuItem("refresh", lambda: "", refresh),
                MenuItem("home", lambda: "", refresh),
            ],
        )


class HomeApp(App):
    def __init__(self, wakey: Wakey):
        super().__init__(wakey)
        open_app_list = lambda: wakey.open_app(AppList)
        wakey.left_knob.rotor.when_rotated_clockwise = open_app_list
        wakey.left_knob.rotor.when_rotated_counter_clockwise = open_app_list
        wakey.left_knob.button.when_pressed = open_app_list
        wakey.right_knob.rotor.when_rotated_clockwise = open_app_list
        wakey.right_knob.rotor.when_rotated_counter_clockwise = open_app_list
        wakey.right_knob.button.when_pressed = open_app_list

    def open(self):
        icons = ["bed", "alarm", "refresh", "rain"]
        annotations = [
            "",
            "" if self.wakey.alarm_time == None else self.wakey.alarm_time.strftime("%H:%M"),
            "" if self.wakey.last_refresh == None else self.wakey.last_refresh.strftime("%H:%M"),
            "" if self.wakey.rain_time == None else self.wakey.rain_time.strftime("%H:%M"),
        ]
        epd = self.wakey.epd
        w, h = epd.epd.height, epd.epd.width  # 296x128
        pad = 7
        dim = 24
        spacing = 6
        for i, icon in enumerate(icons):  # icons
            x = w - (dim + pad)
            y = pad + i * (dim + spacing)
            epd.draw_image(x, y, f"./icons/{icon} 24x24 mono.bmp")
            epd.draw_text(x - 32, y + 4, annotations[i], size=dim // 2)
        epd.draw.line((224, 0, 224, h))
        event = self.wakey.next_event
        if event != None:  # event
            y = pad
            epd.draw_text(pad, y, datetime.strptime(event["start"], "%Y-%m-%dT%H:%M:%S.%fZ").strftime('%H:%M'), size=16)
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



class Wakey:
    # state
    in_bed: bool
    snoozed: bool
    # next event & alarm
    next_event: dict[Literal["title", "start", "end", "location", "description"], str] | None
    # scheduling settings
    auto_alarm: bool  # whether to automatically alarm from calendar (unless silenced)
    auto_alarm_silent_until: datetime | None
    manual_alarms: list[ManualAlarm]
    fallback_alarm_time: DailyTime  # time at which to alarm if none explicitly set
    # other settings
    postcode: str | None

    def __init__(self, left_knob: Knob, right_knob: Knob, snooze_button: Button):
        # Defaults
        self.volume = 50
        self.alarm_time: datetime | None = None
        self.last_alarmed_day : date | None = None
        self.rain_time: datetime | None = None
        # Inputs
        self.left_knob = left_knob
        self.right_knob = right_knob
        self.snooze_button = snooze_button
        self.snooze_button.when_pressed = self.snooze
        # Outputs
        self.epd = MyEpd()
        
        # Start
        self.app = None
        self.refresh()
        self.open_app(HomeApp)
        for i in range(10):  # TODO: continue indefinitely
            now = datetime.now()
            if i > 0: self.refresh()
            if self.next_event == None:  # if there are no upcoming events, sleep
                sleep_mins(self.max_mins_until_refresh())
            else:
                # calculate required alarm time
                next_event_time = datetime.strptime(self.next_event["start"], "%Y-%m-%dT%H:%M:%S.%fZ")
                print(f"🗓️ {self.next_event}")
                self.alarm_time = next_event_time + timedelta(minutes=-60)
                diff = self.alarm_time - now
                mins_until_alarm = diff.seconds / 60
                # decide whether to ring alarm and when next to refresh
                if self.last_alarmed_day == datetime.date(now):  # if already alarmed today, refresh around midnight
                    sleep_mins((24 - now.hour) * 60)
                elif mins_until_alarm < 1:  # if alarm time, ring alarm
                    self.last_alarmed_day = datetime.date(now)
                    self.alarm()
                else:  # if not alarm time yet, sleep until it is
                    sleep_mins(clamp(mins_until_alarm - 1, 1, self.max_mins_until_refresh()))
            print("---")

    def refresh(self):
        """refresh calendar and weather"""
        now = datetime.now()
        # ~ self.last_refresh = datetime.now()
        # ~ response = get(
            # ~ "https://script.google.com/macros/s/AKfycbw1DcOFfDlzauCE_aGuxveMv6iR2EiAZCOYfDwESsR5WJqIkM2xGrKtCm9v-cV_1o_wBw/exec"
        # ~ )
        # ~ events = response.json()
        # ~ start_times = [ev["start"] for ev in events]
        # ~ pos_start_times = [t for t in start_times if t.split("T")[1] != "00:00:00.000Z"]
        # ~ next_time = sorted(pos_start_times)[0]
        # ~ self.next_event = first([ev for ev in events if ev["start"] == next_time])
        self.next_event = {'title': 'Fake', 'start': '2026-12-21T18:00:00.0Z', 'location': '?', 'description': '...'}
        print("🌐 refreshed")
        self.last_refresh = now
        if self.app: self.app.on_refresh()

    def open_app(self, ChosenApp: type[App]):
        print('opening', ChosenApp)
        self.epd.reset()
        self.app = ChosenApp(self)
        self.app.open()

    def max_mins_until_refresh(self):
        """get minutes until next refresh should be done if there's no upcoming event yet"""
        now = datetime.now()
        if 5 <= now.hour <= 11:
            return 60  # in the morning (05:00-11:59), refresh regularly (every hour)
        if 0 <= now.hour <= 4:
            return 3 * 60  # in the small hours (00:00-04:59), refresh semi-regularly (every 3 hours)
        return (24 - now.hour) * 60  # any other time (afternoon or evening), refresh around midnight

    def alarm(self):
        print("⏰ ALARM!")
    
    def snooze(self):
        print('SNOOZE!')

wakey = Wakey(Knob(2,3,4), Knob(5,6,13), Button(26,bounce_time=0.05))
