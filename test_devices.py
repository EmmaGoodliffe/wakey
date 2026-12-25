from adc import ADC
from bed import BedSensor
from gpiozero import Button
from knob import DebouncedKnob
from time import sleep

left_knob = DebouncedKnob(5, 6, 13)
right_knob = DebouncedKnob(2, 3, 4)
snooze_button = Button(26, bounce_time=0.05)
bed_sensor = BedSensor(ADC(0, 1), 220)

print("🔃 left knob")
print("    turn clockwise")
print(" " * 8, left_knob.wait_for_clockwise_rotation())
print("    turn anticlockwise")
print(" " * 8, left_knob.wait_for_anti_clockwise_rotation())
print("    press")
while not left_knob.button.is_pressed:  # type: ignore
    sleep(0.2)

print("🔁 right knob")
print("    turn clockwise")
print(" " * 8, right_knob.wait_for_clockwise_rotation())
print("    turn anticlockwise")
print(" " * 8, right_knob.wait_for_anti_clockwise_rotation())
print("    press")
while not right_knob.button.is_pressed:  # type: ignore
    sleep(0.2)

print("😴 snooze button")
print("    press")
snooze_button.wait_for_press()  # type: ignore
snooze_button.wait_for_release()  # type: ignore

print("🛌 bed sensor")
print("    release bed sensor and press snooze button")
snooze_button.wait_for_press()  # type: ignore
snooze_button.wait_for_release()  # type: ignore
before = bed_sensor.adc.ohms(bed_sensor.ref_ohms)
print("    pressurise bed sensor and press snooze button")
snooze_button.wait_for_press()  # type: ignore
snooze_button.wait_for_release()  # type: ignore
after = bed_sensor.adc.ohms(bed_sensor.ref_ohms)
pressurised = (after != None) and (before == None or after < before)
if pressurised:
    print(f"    {before:.0f}Ω -> {after:.0f}Ω")
else:
    raise Exception(f"    no decrease in resistance: {before:.0f}Ω -> {after:.0f}Ω")

print("📺 e-paper display")
import test_epd

print("")
print("⛵ ship shape")
