from datetime import datetime
from threading import Timer
from typing import Callable


def schedule(time: datetime, f: Callable[[], None]):
    """run `f` at time `time`"""

    def run():
        print(f"running {f}")
        f()

    Timer((time - datetime.now()).seconds, run).start()
