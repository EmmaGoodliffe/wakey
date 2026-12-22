import asyncio
import threading


def debounce(wait_time):
    """
    Decorator that will debounce a function so that it is called after `wait_time` seconds
    If it is called multiple times, will wait for the last call to be debounced and run only this one.

    Use as follows:
    ```python
    @debounce(1)
    def f():
      print('foo')

    # these three calls will only print once
    f()
    f()
    f()
    ```
    """

    # TODO: typing
    def decorator(a_f):
        def debounced(*args, **kwargs):
            def call_function():
                debounced._timer = None
                return asyncio.run(a_f(*args, **kwargs))

            # if already called, reset timer
            if debounced._timer is not None:
                debounced._timer.cancel()
            # after wait_time, call the function
            debounced._timer = threading.Timer(wait_time, call_function)
            debounced._timer.start()

        debounced._timer = None
        return debounced

    return decorator
