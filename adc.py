from gpiozero import MCP3008
from time import sleep

adc = MCP3008(channel=0, clock_pin=21, mosi_pin=20, miso_pin=19, select_pin=16)

print("             ADC")
print("              |")
print("VCC---[ref]---+---[x]---GND ")
print("")
ref = int(input("ref resistor's resistance (Ω): ") or 0)

history = [0,0,0,0,0]

while True:
    history = [adc.value] + history[:-1]
    value = sum(history) / len(history)
    x=ref/(1/value - 1)
    bar = ['-']*20
    bar[min(20-1,int(value*20))] = 'x'
    print(''.join(bar) + f' {value:.4f} => {x:.0f}Ω')
    sleep(0.2)
