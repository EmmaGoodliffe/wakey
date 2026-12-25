from gpiozero import MCP3008
from time import sleep
import re


def si_input(x: str) -> float:
    """interpret SI scaled numbers, e.g. `"1.23k"` -> `1230`"""
    matched = re.search(r"([.\d]+)(\w?)", x.strip())
    if matched == None:
        raise Exception(f"couldn't interpret: {x}")
    num, scale_unit = matched.groups()
    scale = {"u": 1e-6, "m": 1e-3, "": 1, "k": 1e3, "M": 1e6}[scale_unit]
    return float(num) * scale


def comma(x_: int | float | None):
    """add commas to int for readability, e.g. `1234` -> `"1,234"`"""
    if x_ == None:
        return None
    x = round(x_)
    return ",".join([str(x)[i * 3 : (i + 1) * 3] for i in range(len(str(x)) // 3)])


def bar(x: float):
    """print bar visualisation of number"""
    bar = ["-"] * 20
    bar[min(20 - 1, int(x * 20))] = "■"
    return "".join(bar) + f" {x:.3f}"


class ADC(MCP3008):
    def __init__(self, channel=0, port: int | None = None, **spi_args):
        """
        # Analogue to Digital Converter via MCP3008

        ```
        .   +---+   pi
        x - |   | - VCC
            |   | - VCC
            |   | - GND
            |   | - CLK
            |   | - MISO
            |   | - MOSI
            |   | - CS
            |   | - GND
            +---+
        ```
        """
        if port == 1:
            super().__init__(channel, clock_pin=21, mosi_pin=20, miso_pin=19, select_pin=16, **spi_args)
        else:
            super().__init__(channel, port=port, **spi_args)

    def volts(self, vcc: float) -> float:
        return self.value * vcc

    def voltmeter(self, vcc: float):
        """continuously print voltage of input"""
        while True:
            value = self.value
            print(bar(value), f"=> {vcc*value:.2f}V")
            sleep(0.2)

    def ohms(self, ref_ohm: int | float) -> float | None:
        value = self.value
        if abs(value - 1) < 1e-5:
            return None
        return ref_ohm / (1 / value - 1)

    def ohmmeter(self, ref_ohm: int | None = None):
        """
        continuously print resistance of component given reference resistor

        ```
                     ADC
                      |
        VCC---[ref]---+---[x]---GND
        ```
        """
        ref = ref_ohm or si_input(input("ref resistor's resistance (Ω): "))
        print(f"ref = {ref:.0f}Ω")
        while True:
            ohms = self.ohms(ref)
            print(bar(self.value), f"=> {'∞' if ohms == None else comma(round(ohms))}Ω")
            sleep(0.2)
