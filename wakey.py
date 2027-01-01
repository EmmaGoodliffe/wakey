from __future__ import annotations
from adc import ADC
from app import App
from bed import BedSensor
from datetime import date, datetime, timedelta
from epd import MyEpd
from gpiozero import Button, PWMLED
from home import HomeApp
from knob import DebouncedKnob
from requests import get
from schedule import schedule
from scheduler import ManualAlarm
from sun import Sun
from threading import Timer
from time import sleep
from typing import Literal
from util import clamp, comma, first, not_none, sleep_mins
from vlc import MediaPlayer
from weather import get_rain_time


class Wakey:

    def __init__(
        self,
        left_knob: DebouncedKnob,
        right_knob: DebouncedKnob,
        snooze_button: Button,
        bed_sensor: BedSensor,
        sun: Sun,
        epd: MyEpd,
    ):
        # Defaults
        self.sunrise_mins = 30
        self.prep_mins = 60  # time between first event and wake-up
        self.volume = 50
        self.buzzing = False
        self.snoozed = False
        self.next_event: dict[Literal["title", "start", "end", "location", "description", "calendar"], str] | None = (
            None
        )
        self.area = "London"
        self.rain_time: str | None = None
        self.last_refresh = datetime.now()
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
        self.bed_sensor = bed_sensor
        self.snooze_button.when_pressed = self.snooze
        # Outputs
        self.sun = sun
        self.epd = epd

        # Start
        self.app = None
        self.refresh()
        self.open_app(HomeApp)

    def refresh(self):
        """refresh calendar and weather"""
        now = datetime.now()
        self.last_refresh = datetime.now()
        events = get(
            "https://script.google.com/macros/s/AKfycbxTzUSqvx5wJibsXQjuRCXmXVXd-A_DSNcxDAfjo5JfoiMmTAd4qhx4OaqKUnTJZoW1RA/exec"
        ).json()
        print("📆", events)
        start_times = [ev["start"] for ev in events]
        pos_start_times = [t for t in start_times if t.split("T")[1] != "00:00:00.000Z"]
        next_time = first(sorted(pos_start_times))
        self.next_event = first([ev for ev in events if ev["start"] == next_time])
        # self.next_event = {
        #     "title": "Dummy event",  # TODO: try long text
        #     "start": "2026-12-21T18:00:00.0Z",
        #     "location": "The definitely super real place",
        #     "description": "Placeholder data for the description of an event, which is 100% real",
        #     "calendar": "dummy data",
        # }
        self.rain_time = get_rain_time(self.area)
        if now.hour <= 4 or now.hour > 12:
            self.sun.off()
        print("🌐 refreshed")
        self.last_refresh = now
        if self.app:
            self.app.on_refresh()
        sunrise_time = self.get_sunrise_time()
        if sunrise_time == None:  # if no alarm, refresh later
            self.schedule_refresh(self.max_secs_until_refresh())
        elif now < sunrise_time:  # if before alarm, refresh when it's time
            self.schedule_refresh(clamp((sunrise_time - now).seconds, 1, self.max_secs_until_refresh()))
        elif self.last_alarmed_day == now.date():  # if already alarmed today, refresh later
            print("🔕 already alarmed today")
            self.schedule_refresh(self.max_secs_until_refresh())
        elif now.hour > 12:  # if past noon, refresh later
            print("🔕 past noon")
            self.schedule_refresh(self.max_secs_until_refresh())
        else:  # otherwise, sunrise!
            self.sunrise()

    def schedule_refresh(self, secs: float):
        print(f"🔄️ refreshing in {comma(secs)} secs at ~ {str(datetime.now() + timedelta(seconds=secs))}")
        Timer(secs, self.refresh).start()

    def open_app(self, ChosenApp: type[App]):
        if self.app:
            self.app.close()
        print("opening", ChosenApp)
        self.epd.reset()
        self.app = ChosenApp(self)
        self.app.open()

    def open_home_app(self):
        self.open_app(HomeApp)

    def is_auto_alarm_silenced(self):
        return self.auto_alarm_silent_until != None and datetime.now().date() <= self.auto_alarm_silent_until

    def get_sunrise_time(self):
        if self.last_alarmed_day == datetime.now().date():  # if already alarmed today, don't repeat
            return None
        alarm_times = [alarm.time.to_dt() for alarm in self.manual_alarms if alarm.active and alarm.is_triggered()]
        if self.next_event != None and self.auto_alarm_active and not self.is_auto_alarm_silenced():
            next_event_time = datetime.strptime(self.next_event["start"], "%Y-%m-%dT%H:%M:%S.%fZ")
            alarm_times.append(next_event_time + timedelta(minutes=-(self.sunrise_mins + self.prep_mins)))
        return first(sorted(alarm_times))

    def get_buzz_time(self):
        sunrise_time = self.get_sunrise_time()
        if sunrise_time == None:
            return None
        return sunrise_time + timedelta(minutes=self.sunrise_mins)

    def max_secs_until_refresh(self):
        """get seconds until next refresh should be done if there's no scheduled alarm"""
        now = datetime.now()
        if 5 <= now.hour <= 11:
            return 1 * 60 * 60  # in the morning (05:00-11:59), refresh regularly (every hour)
        if 0 <= now.hour <= 4:
            return 3 * 60 * 60  # in the small hours (00:00-04:59), refresh semi-regularly (every 3 hours)
        return (24 - now.hour) * 60 * 60  # at any other time (afternoon or evening), refresh around midnight

    def sunrise(self, sunrise_mins: float | None = None):
        self.sun.sunrise(mins=sunrise_mins or self.sunrise_mins, volume=self.volume, after=self.buzz)

    def buzz(self):
        while self.bed_sensor.in_bed():
            if self.snoozed:
                print("🤫 (snoozed)")
            else:
                print("⏰ BUZZ!")
                self.buzzing = True
                not_none(MediaPlayer("./buzz.wav")).play()
            sleep(0.5)
        self.buzzing = False
        print("🧍 out of bed")
        if datetime.now().hour > 12:
            self.sun.off()
        else:
            schedule(datetime.now().replace(hour=12), self.sun.off)

    def snooze(self):
        print("🤫 SNOOZE!")
        if self.buzzing:
            self.snoozed = True
            if isinstance(self.app, HomeApp):
                self.open_home_app()
            sleep_mins(2)
            print("🔊 snooze off")
            self.snoozed = False
            if isinstance(self.app, HomeApp):
                self.open_home_app()


wakey = Wakey(
    DebouncedKnob(5, 6, 26),
    DebouncedKnob(2, 3, 4),
    Button(22, bounce_time=0.05),
    BedSensor(ADC(0, 1), 220),
    Sun(PWMLED(12), PWMLED(13)),
    MyEpd(),
)
