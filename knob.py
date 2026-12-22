from debounce import debounce
from gpiozero import Button, RotaryEncoder
from typing import Callable


class Knob:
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
        self.button = Button(c, bounce_time=0.1)


class DebouncedKnob(Knob):
    after_rotation: Callable[[int], None]

    def __init__(self, a: int, b: int, c: int):
        """
        # Knob with debounced rotary encoder and button

        Use these functions to detect inputs:
        - `.rotor.after_rotation`
        - `.button.when_pressed`

        # Pinout
        ```
        |  G c  |
        | ===== |
        | a G b |
        ```
        `G` = ground
        """
        super().__init__(a, b, c)

        @debounce(0.1)
        async def when_rotated():
            steps= self.rotor.steps + 0
            print('after rotation', steps)
            self.rotor.steps = 0
            self.after_rotation(steps)

        self.rotor.when_rotated = when_rotated
