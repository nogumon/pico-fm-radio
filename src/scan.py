from machine import Pin, I2C
import time
i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=50_000)
time.sleep_ms(100)
print([hex(a) for a in i2c.scan()])
