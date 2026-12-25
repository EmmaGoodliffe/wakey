from datetime import datetime
from gpiozero import PWMLED
from math import exp, sqrt
from time import sleep
from vlc import MediaPlayer


class Sun:
    def __init__(self, warm: PWMLED, neutral: PWMLED):
        self.dawn: datetime | None = None
        self.warm = warm
        self.neutral = neutral

    def sunrise(self, mins=30, refresh_secs=20):
        """fade in light for `mins` minutes, refreshing the brightness every `refresh_secs` seconds"""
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
                print("🐦 BIRDSONG!")
                birdsong = MediaPlayer("...")  # birdsong.fm URL
                if birdsong == None:
                    raise Exception("no birdsong URL")
                birdsong.play()
            if x > secs:
                self.warm.value = 1
                self.neutral.value = 1
                print("☀️ ☀️ ☀️")
                self.dawn = None
                return None
            self.warm.value = exp(-((x - secs) ** 2) / (2 * s**2))
            self.neutral.value = exp(-((x - secs) ** 2) / (2 * t**2))
            print(f"warm = {self.warm.value:.2f}; neutral = {self.neutral.value:.2f}")

    def off(self):
        self.warm.off()
        self.neutral.off()
