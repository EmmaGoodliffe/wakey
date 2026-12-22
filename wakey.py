from __future__ import annotations

from datetime import date, datetime, timedelta
from epd import MyEpd
from gpiozero import Button
from knob import DebouncedKnob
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


class SchedulerApp(MenuApp):
    def __init__(self, wakey: Wakey):
        super().__init__(
            wakey,
            "Alarm scheduler",
            [
                MenuItem("Auto (calendar)", on_select=lambda: wakey.open_app(AutoSchedulerApp)),
                MenuItem("Manual", on_select=lambda: wakey.open_app(ManualSchedulerApp)),
            ],
        )


class AutoSchedulerApp(MenuApp):
    def __init__(self, wakey: Wakey):
        def toggle_auto_alarm():
            wakey.auto_alarm_active = not wakey.auto_alarm_active

        def toggle_auto_alarm_silent():
            if wakey.auto_alarm_silent_until == None:
                wakey.auto_alarm_silent_until = datetime.now().date()
            else:
                wakey.auto_alarm_silent_until = None

        def adjust_auto_alarm_silent(steps):
            if wakey.auto_alarm_silent_until == None:
                wakey.auto_alarm_silent_until = datetime.now().date() + timedelta(days=steps)
            else:
                wakey.auto_alarm_silent_until += timedelta(days=steps)
            print("silent until", wakey.auto_alarm_silent_until)

        super().__init__(
            wakey,
            "Auto alarm scheduler",
            [
                MenuItem(
                    "Auto alarm",
                    lambda: "on" if wakey.auto_alarm_active else "off",
                    toggle_auto_alarm,
                    lambda _: toggle_auto_alarm(),
                ),
                MenuItem(
                    "Silence auto alarm",
                    lambda: (
                        "never"
                        if wakey.auto_alarm_silent_until == None
                        else ("until " + wakey.auto_alarm_silent_until.strftime("%d %h %Y"))
                    ),
                    toggle_auto_alarm_silent,
                    adjust_auto_alarm_silent,
                ),
            ],
        )


class DailyTime:
    def __init__(self, hour: int, mins: int):
        if hour > 23:
            raise Exception(f"can't have time with hour {hour}")
        if mins > 59:
            raise Exception(f"can't have time with min {mins}")
        self.hour = hour
        self.mins = mins

    def __repr__(self) -> str:
        return str(self.hour).rjust(2, "0") + ":" + str(self.mins).rjust(2, "0")

    def to_dt(self):
        return datetime.now().replace(hour=self.hour, minute=self.mins)


class ManualAlarm:
    def __init__(self, time: DailyTime, trigger_day: str):
        self.active = True
        self.time = time
        self.trigger_day = trigger_day

    def is_triggered(self):
        if self.trigger_day == "every day":
            return True
        return self.trigger_day == datetime.now().strftime("%a")


class ManualSchedulerApp(MenuApp):
    def __init__(self, wakey: Wakey):
        def add_alarm():
            wakey.manual_alarms.append(ManualAlarm(DailyTime(8, 0), "every day"))
            wakey.editing_manual_alarm = len(wakey.manual_alarms) - 1
            wakey.open_app(EditManualAlarmApp)

        def edit_alarm(i: int):
            wakey.editing_manual_alarm = i
            wakey.open_app(EditManualAlarmApp)

        super().__init__(
            wakey,
            "Manual alarm scheduler",
            [MenuItem("+ Add alarm", on_select=add_alarm)]
            + [
                MenuItem(f"Alarm {i} ({alarm.time})", on_select=lambda: edit_alarm(i))
                for i, alarm in enumerate(wakey.manual_alarms)
            ],
        )


class EditManualAlarmApp(MenuApp):
    def __init__(self, wakey: Wakey):
        if wakey.editing_manual_alarm == None:
            raise Exception("not editing anything")
        this_alarm = wakey.manual_alarms[wakey.editing_manual_alarm]

        def toggle_active():
            this_alarm.active = not this_alarm.active

        def inc_mins():
            this_alarm.time.mins = (this_alarm.time.mins + 15) % 60

        def adjust_hours(steps):
            this_alarm.time.hour = (this_alarm.time.hour + steps) % 24

        def delete_alarm():
            wakey.manual_alarms = [
                alarm for j, alarm in enumerate(wakey.manual_alarms) if j != wakey.editing_manual_alarm
            ]
            wakey.open_app(ManualSchedulerApp)

        def adjust_trigger_day(i, trigger_day):
            print("new trigger day", trigger_day)

        super().__init__(
            wakey,
            "Alarm editor",
            [
                MenuItem(
                    "active", lambda: "on" if this_alarm.active else "off", toggle_active, lambda _: toggle_active()
                ),
                MenuItem("time", lambda: str(this_alarm.time), inc_mins, adjust_hours),
                MenuDropdown("day", ["every day", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], adjust_trigger_day),
                MenuItem("delete", on_select=delete_alarm),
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
                MenuItem("volume", lambda: str(self.wakey.volume), on_adjust=adjust_volume),
                MenuDropdown(
                    "postcode",
                    ["SW7 4HJ", "GL7 5RP", "OX1 3BH", "CB2 1RF"],
                    lambda i, postcode: print("chose", postcode),
                ),
                MenuItem("refresh", on_select=refresh),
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
        icons = ["bed", "snooze" if wakey.snoozed else "alarm", "refresh", "rain"]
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


class Wakey:

    def __init__(self, left_knob: DebouncedKnob, right_knob: DebouncedKnob, snooze_button: Button):
        # Defaults
        self.volume = 50
        self.in_bed = False
        self.snoozed = False
        self.next_event: dict[Literal["title", "start", "end", "location", "description"], str] | None = None
        self.postcode = "SW7 4HJ"
        self.rain_time: datetime | None = None
        # Scheduling
        self.last_alarmed_day: date | None = None
        self.auto_alarm_active = True
        self.auto_alarm_silent_until: date | None = None
        self.manual_alarms: list[ManualAlarm] = []
        self.editing_manual_alarm: int | None = None  # index of manual alarm currently being edited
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
            if i > 0:
                self.refresh()
            alarm_time = self.get_alarm_time()
            if alarm_time == None:  # if there are no alarms, sleep
                sleep_mins(self.max_mins_until_refresh())
            else:  # otherwise, decide whether to ring alarm or when next to refresh
                mins_until_alarm = (alarm_time - now).seconds / 60
                if mins_until_alarm < 1:  # if alarm time, ring alarm
                    self.last_alarmed_day = datetime.date(now)
                    self.alarm()
                else:  # if not alarm time yet, sleep until it is
                    sleep_mins(clamp(mins_until_alarm - 1, 1, self.max_mins_until_refresh()))
            print("---")

    def refresh(self):
        """refresh calendar and weather"""
        now = datetime.now()
        # TODO: use real data
        # ~ self.last_refresh = datetime.now()
        # ~ response = get(
        # ~ "https://script.google.com/macros/s/AKfycbw1DcOFfDlzauCE_aGuxveMv6iR2EiAZCOYfDwESsR5WJqIkM2xGrKtCm9v-cV_1o_wBw/exec"
        # ~ )
        # ~ events = response.json()
        # ~ start_times = [ev["start"] for ev in events]
        # ~ pos_start_times = [t for t in start_times if t.split("T")[1] != "00:00:00.000Z"]
        # ~ next_time = sorted(pos_start_times)[0]
        # ~ self.next_event = first([ev for ev in events if ev["start"] == next_time])
        self.next_event = {"title": "Fake", "start": "2026-12-21T18:00:00.0Z", "location": "?", "description": "..."}
        print("🌐 refreshed")
        self.last_refresh = now
        if self.app:
            self.app.on_refresh()

    def open_app(self, ChosenApp: type[App]):
        print("opening", ChosenApp)
        self.epd.reset()
        self.app = ChosenApp(self)
        self.app.open()

    def is_auto_alarm_silenced(self):
        return self.auto_alarm_silent_until != None and datetime.now().date() <= self.auto_alarm_silent_until

    def get_alarm_time(self):
        if self.last_alarmed_day == datetime.now().date():  # if already alarmed today, don't repeat
            return None
        alarm_times = [alarm.time.to_dt() for alarm in self.manual_alarms if alarm.active and alarm.is_triggered()]
        if self.next_event != None and self.auto_alarm_active and not self.is_auto_alarm_silenced():
            next_event_time = datetime.strptime(self.next_event["start"], "%Y-%m-%dT%H:%M:%S.%fZ")
            alarm_times.append(next_event_time + timedelta(minutes=-60))
        return first(sorted(alarm_times))

    def max_mins_until_refresh(self):
        """get minutes until next refresh should be done if there's no scheduled alarm"""
        now = datetime.now()
        if 5 <= now.hour <= 11:
            return 60  # in the morning (05:00-11:59), refresh regularly (every hour)
        if 0 <= now.hour <= 4:
            return 3 * 60  # in the small hours (00:00-04:59), refresh semi-regularly (every 3 hours)
        return (24 - now.hour) * 60  # any other time (afternoon or evening), refresh around midnight

    def alarm(self):
        print("⏰ ALARM!")

    def snooze(self):
        print("💤 SNOOZE!")


wakey = Wakey(DebouncedKnob(2, 3, 4), DebouncedKnob(5, 6, 13), Button(26, bounce_time=0.05))
