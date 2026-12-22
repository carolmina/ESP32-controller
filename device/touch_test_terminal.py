
from machine import Pin, TouchPad
import time

touch = TouchPad(Pin(4))

print("Calibrating... don't touch the wire.")

# Measure the untouched sensor
baseline = touch.read()
time.sleep(2)

threshold = baseline * 0.7

print("Ready! Touch the wire.")
count = 0
was_touched = False

while True:
    value = touch.read()

    if value < threshold and not was_touched:
        count += 1
        print("touches:", count)
        was_touched = True

    elif value >= threshold:
        was_touched = False

    time.sleep_ms(50)
