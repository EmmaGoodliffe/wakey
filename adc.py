from gpiozero import MCP3008
from time import sleep
from util import comma, parse_si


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
        ref = ref_ohm or parse_si(input("ref resistor's resistance (Ω): "))
        print(f"ref = {ref:.0f}Ω")
        while True:
            ohms = self.ohms(ref)
            print(bar(self.value), f"=> {'∞' if ohms == None else comma(round(ohms))}Ω")
            sleep(0.2)
