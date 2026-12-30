from __future__ import annotations
from adc import ADC, bar
from gpiozero import Button
from logger import LoggerApp
from math import exp, log
from time import sleep
from typing import Callable, TYPE_CHECKING
from util import comma, mean, not_none

if TYPE_CHECKING:
    from wakey import Wakey


class BedSensor:
    def __init__(self, adc: ADC, ref_ohms: int | float):
        """
        # Force sensor using force sensitive resistor

        A smaller reference resistor will give better resolution at large weights.

        ```
                     ADC
                      |
        VCC---[ref]---+---FSR---GND
        ```
        """
        self.adc = adc
        self.ref_ohms = ref_ohms
        self.threshold_ohms = 1800

    def approx_kg(self):
        ohms = self.adc.ohms(self.ref_ohms)
        # from extrapolating data sheet
        m = -0.65
        c = 4.6
        g = 0 if ohms == None else exp((log(ohms * 1e-3) - c) / m)
        return g * 10e-3

    def scale(self):
        while True:
            kg = self.approx_kg()
            print(bar(kg / 150), f"{kg:.0f}kg")
            sleep(0.2)

    def in_bed(self):
        """continuously print whether in bed"""
        ohms = self.adc.ohms(self.ref_ohms)
        if ohms == None:
            return False
        return ohms < self.threshold_ohms

    def calibrate(self, snooze_button: Button, log: Callable[[str], None] = print):
        standing_ohms = []
        in_bed_ohms = []
        for i in range(3):
            log("🧍 stand and press snooze button")
            while not snooze_button.is_pressed:  # type: ignore
                sleep(0.1)
            standing_ohms.append(int(not_none(self.adc.ohms(self.ref_ohms))))
            log(f"✍️ recorded {standing_ohms}")
            sleep(1)
            log("🛌 get in and press snooze button")
            while not snooze_button.is_pressed:  # type: ignore
                sleep(0.1)
            in_bed_ohms.append(int(not_none(self.adc.ohms(self.ref_ohms))))
            log(f"✍️ recorded {in_bed_ohms}")
            sleep(1)
        log(f"🧍 standing {standing_ohms} Ω")
        log(f"🛌 in bed {in_bed_ohms} Ω")
        self.threshold_ohms = mean([mean(standing_ohms), mean(in_bed_ohms)])
        log(f"🧮 threshold = {comma(self.threshold_ohms)}Ω")

    def bed_o_meter(self):
        while True:
            print("🛌 in bed" if self.in_bed() else "🧍 out of bed")
            sleep(1)


class BedCalibratorApp(LoggerApp):
    def __init__(self, wakey: Wakey):
        super().__init__(wakey, "Bed calibrator")

    def open(self):
        super().open()
        self.wakey.bed_sensor.calibrate(self.wakey.snooze_button, self.log)
        sleep(3)
        self.wakey.open_home_app()
