from gpiozero import RotaryEncoder

rotor = RotaryEncoder(16, 20)

rotor.when_rotated = lambda: print(rotor.steps)
