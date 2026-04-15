from machine import Pin, I2C
import time

i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=50_000)

counts = {}
for _ in range(20):
    for a in i2c.scan():
        counts[a] = counts.get(a, 0) + 1
    time.sleep_ms(50)

print({hex(k): v for k, v in sorted(counts.items())})
