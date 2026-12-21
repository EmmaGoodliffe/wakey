from gpiozero import Button, RotaryEncoder

class Knob():
	def __init__(self, a: int, b: int, c: int):
		"""
		# Knob with rotary encoder and button
		
		Use these functions to detect inputs:
		- `.rotor.when_rotated_clockwise`
		- `.rotor.when_rotated_counter_clockwise`
		- `.button.when_pressed`
		
		# Pinout
		```
		a G b
		=====
		 c G
		```
		`G` = ground
		"""
		self.rotor = RotaryEncoder(a, b)
		self.button = Button(c,bounce_time=0.05)
