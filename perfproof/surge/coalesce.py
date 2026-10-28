import threading
import time
from typing import Any, Callable

_lock = threading.Lock()
_in_flight = {}


def single_flight(key: str, fn: Callable[[], Any], ttl_sec: float = 2.0) -> Any:
    """Coalesces identical concurrent invocations into a single execution.
    Subsequent callers within ttl_sec wait on the result of the first caller."""
    with _lock:
        if key in _in_flight:
            event, result_box = _in_flight[key]
            is_leader = False
        else:
            event = threading.Event()
            result_box = [None, None]  # [result, exception]
            _in_flight[key] = (event, result_box)
            is_leader = True

    if not is_leader:
        event.wait(timeout=ttl_sec)
        res, exc = result_box
        if exc:
            raise exc
        return res

    try:
        res = fn()
        result_box[0] = res
        return res
    except Exception as e:
        result_box[1] = e
        raise
    finally:
        event.set()
        # Clean up after brief delay
        time.sleep(0.05)
        with _lock:
            _in_flight.pop(key, None)

