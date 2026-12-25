from debounce import debounce
from gpiozero import Button, RotaryEncoder
from time import sleep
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
        self.has_rotated_clockwise = False
        self.has_rotated_anti_clockwise = False
        self.last_rotation = 0
        self.after_rotation = lambda _: None

        @debounce(0.1)
        async def when_rotated():
            steps = self.rotor.steps + 0
            self.rotor.steps = 0
            self.after_rotation(steps)

        self.rotor.when_rotated = when_rotated

    def wait_for_clockwise_rotation(self):
        prev_after_rotation = self.after_rotation
        self.has_rotated_clockwise = False
        self.has_rotated_anti_clockwise = False

        def f(steps: int):
            self.last_rotation = steps
            if steps > 0:
                self.has_rotated_clockwise = True
            elif steps < 0:
                self.has_rotated_anti_clockwise = True

        self.after_rotation = f
        while not self.has_rotated_clockwise:
            sleep(0.2)
        self.after_rotation = prev_after_rotation
        return self.last_rotation

    def wait_for_anti_clockwise_rotation(self):
        prev_after_rotation = self.after_rotation
        self.has_rotated_clockwise = False
        self.has_rotated_anti_clockwise = False

        def f(steps: int):
            self.last_rotation = steps
            if steps > 0:
                self.has_rotated_clockwise = True
            elif steps < 0:
                self.has_rotated_anti_clockwise = True

        self.after_rotation = f
        while not self.has_rotated_anti_clockwise:
            sleep(0.2)
        self.after_rotation = prev_after_rotation
        return self.last_rotation
