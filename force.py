from adc import ADC, bar
from math import exp, log
from time import sleep


class ForceSensor:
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

    def approx_kg(self):
        ohms = self.adc.ohms(self.ref_ohms)
        m = -0.65
        c = 4.6
        g = 0 if ohms == None else exp((log(ohms * 1e-3) - c) / m)
        return g * 10e-3

    def scale(self):
        while True:
            kg = self.approx_kg()
            print(bar(kg / 150), f"{kg:.0f}kg")
            sleep(0.2)
