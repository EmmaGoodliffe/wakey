from adc import ADC, bar
from math import exp, log
from time import sleep


class ForceSensor:
    def __init__(self, adc: ADC, ref_ohms: int):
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
        # from extrapolation of data sheet
        m = -0.65
        c = 4.6
        return exp((log(ohms) - c) / m)

    def scale(self):
        while True:
            kg = self.approx_kg()
            print(bar(kg / 150), f"{kg:.0f}kg")
            sleep(0.2)
