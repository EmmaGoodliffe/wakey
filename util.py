from __future__ import annotations
from datetime import datetime
from time import sleep
from typing import Sequence, TypeVar

T = TypeVar("T")


def clamp(x: float, bottom: float, top: float):
    """get a clamped `x` value, guaranteed to be between `bottom` and `top`"""
    return max(min(x, top), bottom)


def first(xs: Sequence[T]):
    """get first element of `xs` (or `None` if there aren't any elements)"""
    return None if len(xs) == 0 else xs[0]


def only(xs: Sequence[T]):
    """get only element of `xs` (or error if there is not one element)"""
    if len(xs) == 1:
        return xs[0]
    raise Exception(f"not one element in {xs}")


def sleep_mins(mins: float):
    """same as `sleep(secs * 60)` except a `KeyboardInterrupt` will work"""
    print(f"😴 sleeping for {mins:.2f} mins")
    secs = mins * 60
    start = datetime.now()
    try:
        if secs < 2:
            sleep(secs)
        else:
            for i in range(int(secs // 2)):
                sleep(2)
            sleep(secs % 2)
    except KeyboardInterrupt:
        raise Exception("⛔ sleep was interrupted")
    diff = datetime.now() - start
    if abs(diff.seconds - secs) > 3:
        raise Exception(f"accidentally slept for {diff.seconds} secs when {secs} were requested")


def error(message: str):
    """throw error"""
    raise Exception(message)


def mean(xs: list[float]):
    return sum(xs) / len(xs)


def not_none(x: T | None) -> T:
    """error if `x` is `None`"""
    if x == None:
        raise Exception("got None")
    return x
