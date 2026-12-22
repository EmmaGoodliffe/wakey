from datetime import datetime
from debounce import debounce
from gpiozero import Button, RotaryEncoder
from time import sleep
from typing import Callable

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
		 G c
		=====
		a G b
		```
		`G` = ground
		"""
		self.rotor = RotaryEncoder(a, b)
		self.button = Button(c,bounce_time=0.05)

class DebouncedKnob(Knob):
	def __init__(self, a: int, b: int, c: int):
		"""
		# Knob with debounced rotary encoder and button
		
		Use these functions to detect inputs:
		- `.rotor.after_rotation`
		- `.button.when_pressed`
		
		# Pinout
		```
		 G c
		=====
		a G b
		```
		`G` = ground
		"""
		super().__init__(a,b,c)
		self.after_rotation = lambda x: print(x, 'debounced steps')
		
		@debounce(0.5)
		async def when_rotated():
			print('done rotation', self.rotor.steps)
			self.after_rotation(self.rotor.steps)
			self.rotor.steps = 0

		self.rotor.when_rotated = when_rotated
