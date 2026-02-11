from machine import Pin, I2C
import time

i2c = I2C(0, sda=Pin(0), scl=Pin(1), freq=100000)

addrs = i2c.scan()
print("I2C:", [hex(a) for a in addrs])

ADDR = 0x10

def write_regs(regs):
    buf = bytearray()
    for r in regs:
        buf.append((r >> 8) & 0xFF)
        buf.append(r & 0xFF)
    i2c.writeto(ADDR, buf)

def tune(freq_mhz, volume=8):
    base = 76.0
    step = 0.1
    chan = int((freq_mhz - base) / step)

    reg02 = (1<<0) | (1<<14) | (1<<2)
    reg03 = (2<<14) | (0<<12) | (1<<11) | (chan & 0x03FF)
    reg04 = 0x0400
    reg05 = volume & 0x0F
    reg06 = 0x0000
    reg07 = 0x0000

    write_regs([reg02, reg03, reg04, reg05, reg06, reg07])
    time.sleep_ms(300)

    reg03 &= ~(1<<11)
    write_regs([reg02, reg03, reg04, reg05, reg06, reg07])

tune(79.5, volume=8)

print("79.5MHz set")

led = Pin(25, Pin.OUT)
while True:
    led.toggle()
    time.sleep(1)
