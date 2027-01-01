from datetime import datetime
from gpiozero import PWMLED
from math import exp, sqrt
from threading import Timer
from time import sleep
from typing import Callable
from util import not_none
from vlc import MediaPlayer


class Sun:
    def __init__(self, warm: PWMLED, neutral: PWMLED):
        """
        Artificial sun consisting of warm and neutral LED strips.

        ```
        .       GND
                 |
               [10k]
                 |    +--------+
        input ---+--- | gate   ‖
        + --- [x] --- | drain  ‖ IRLZ44N
        - --- GND --- | source ‖
                      +--------+
        ```
        """
        self.dawn: datetime | None = None
        self.warm = warm
        self.neutral = neutral
        self.birdsong = None

    def sunrise(self, mins=30.0, refresh_secs=10, volume=100, after: Callable[[], None] = lambda: None):
        Timer(1, lambda: self.sunrise_sync(mins, refresh_secs, volume, after)).start()

    def sunrise_sync(self, mins: float, refresh_secs: int, volume: int, after: Callable[[], None] = lambda: None):
        """fade in light for `mins` minutes, refreshing the brightness every `refresh_secs` seconds"""
        print(f"🌅 sun rising for {mins} mins")
        if self.dawn != None:
            raise Exception("already dawn")
        self.dawn = datetime.now()
        secs = mins * 60
        s = secs / sqrt(12)
        t = s / 2
        while True:
            sleep(refresh_secs)
            x = (datetime.now() - self.dawn).seconds
            if secs - x < 5 * 60:  # in last 5 mins, play birdsong
                self.play_birdsong(volume)
            if x > secs:
                self.warm.value = 1
                self.neutral.value = 1
                self.dawn = None
                print("☀️ sun risen")
                after()
                return None
            self.warm.value = exp(-((x - secs) ** 2) / (2 * s**2))
            self.neutral.value = exp(-((x - secs) ** 2) / (2 * t**2))
            print(f"warm = {self.warm.value:.2f}; neutral = {self.neutral.value:.2f}")

    def off(self):
        self.warm.off()
        self.neutral.off()
        if self.birdsong:
            self.birdsong.stop()
            self.birdsong = None

    def play_birdsong(self, volume: int):
        if self.birdsong != None:
            return None
        print("🐦 BIRDSONG!")
        self.birdsong = not_none(MediaPlayer("https://a1.radio.co/s5c5da6a36/listen"))
        self.birdsong.audio_set_volume(volume)
        self.birdsong.play()
