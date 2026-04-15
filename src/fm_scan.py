from machine import Pin, I2C
import time

i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=50000)
ADDR = 0x10

def write_bytes(buf):
    i2c.writeto(ADDR, buf)

# reg02..07: Enable+Unmuteだけ（TUNEしない）
reg02 = 0xC001
reg03 = 0x8000  # BAND/SPACE系は後で。まず書けるか
reg04 = 0x0400
reg05 = 0x000F
reg06 = 0x0000
reg07 = 0x0000

buf = bytearray([
    reg02>>8, reg02&0xFF,
    reg03>>8, reg03&0xFF,
    reg04>>8, reg04&0xFF,
    reg05>>8, reg05&0xFF,
    reg06>>8, reg06&0xFF,
    reg07>>8, reg07&0xFF
])

for i in range(100):
    write_bytes(buf)
    print("ok", i)
    time.sleep_ms(50)

