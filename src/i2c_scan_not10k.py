from machine import Pin, I2C
import time

WADDR = 0x10  # sequential write
i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=100_000)

def w16(words):
    b = bytearray()
    for w in words:
        b += bytes([(w >> 8) & 0xFF, w & 0xFF])
    i2c.writeto(WADDR, b)

def init():
    # REG02..REG07 をまとめて投入（“読んでから加工”しない）
    # 0xC001 = DHIZ(1) + DMUTE(1) + ENABLE(1)  ←これが超重要
    w16([
        0xC001,  # REG02
        0x0000,  # REG03 (あとでCHN入れる)
        0x0400,  # REG04 (de-emphasis等、まずはこのまま)
        0x000F,  # REG05 (音量=15にしておく)
        0x0000,  # REG06
        0x0000,  # REG07
    ])
    time.sleep_ms(200)

def tune_mhz(mhz):
    base = 76.0
    step = 0.1
    chan = int(round((mhz - base) / step))

    reg02 = 0xC001
    reg03 = ((chan & 0x03FF) << 6) | (1 << 4)  # TUNE=1
    w16([reg02, reg03])
    time.sleep_ms(120)

    reg03 &= ~(1 << 4)  # TUNE=0
    w16([reg02, reg03])
    time.sleep_ms(120)

print("scan:", [hex(a) for a in i2c.scan()])
init()
tune_mhz(80.0)   # まず東京FM(80.0)あたり
print("tuned.")
