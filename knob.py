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

@debounce(1)
async def f():
	print('yo')

class DebouncedKnob(Knob):
	def __init__(self, a: int, b: int, c: int):
		super().__init__(a,b,c)
		self.after_rotation = lambda x: print(x, 'steps')
		self.rotor.when_rotated_clockwise = self.when_rotated
		self.rotor.when_rotated_counter_clockwise = self.when_rotated
	
	def when_rotated(self):
		print('rot')

f()
f()
f()

# ~ dk = DebouncedKnob(5,6,13)
# ~ sleep(10)
print('exited')
