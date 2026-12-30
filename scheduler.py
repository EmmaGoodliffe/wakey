from __future__ import annotations
from datetime import datetime, timedelta
from menu import MenuApp, MenuDropdown, MenuItem
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from wakey import Wakey


class SchedulerApp(MenuApp):
    def __init__(self, wakey: Wakey):
        def test_alarm():
            wakey.sunrise(sunrise_mins=1 / 4)
            wakey.open_home_app()

        super().__init__(
            wakey,
            "Alarm scheduler",
            [
                MenuItem("Auto (calendar)", on_select=lambda: wakey.open_app(AutoSchedulerApp)),
                MenuItem("Manual", on_select=lambda: wakey.open_app(ManualSchedulerApp)),
                MenuItem("test alarm", on_select=test_alarm),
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
