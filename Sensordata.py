"""MicroPython program for a BBC micro:bit V2.

Flash this file to the micro:bit. It writes one JSON reading per second to its
USB serial connection for WebAppSensor.py to consume.
"""

import ujson
from microbit import display, sleep, temperature, running_time


display.clear()

while True:
    reading = {
        "light_level": display.read_light_level(),
        "temperature_c": temperature(),
        "device_time_ms": running_time(),
    }
    print(ujson.dumps(reading))
    sleep(1000)
