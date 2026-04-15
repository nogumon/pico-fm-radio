from machine import Pin, I2C
import time

i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=100_000)

WADDR = 0x10  # sequential write
RADDR = 0x11  # random read

def w16(words):
    b = bytearray()
    for w in words:
        b += bytes([(w >> 8) & 0xFF, w & 0xFF])
    i2c.writeto(WADDR, b)

def r16(nwords):
    d = i2c.readfrom(RADDR, nwords * 2)
    return [(d[i] << 8) | d[i+1] for i in range(0, len(d), 2)]

# reg02 bits
DHIZ   = 0x8000
DMUTE  = 0x4000
ENABLE = 0x0001
RESET  = 0x0002

# reg03 bits
TUNE = 0x0010

def init():
    # 1) enable + unmute + normal out + reset
    w16([DHIZ | DMUTE | ENABLE | RESET, 0x0000, 0x0400, 0x000F, 0x0000, 0x0000])
    time.sleep_ms(100)

    # 2) clear reset (重要)
    w16([DHIZ | DMUTE | ENABLE, 0x0000])
    time.sleep_ms(100)

    # 3) volume max (reg05 low 4bit = volume)
    st = r16(6)
    reg05 = st[3]  # 0x0D? 個体差あるので後で調整してもOK、まずはこれで
    reg05 = (reg05 & 0xFFF0) | 0x000F
    w16([0x0000, 0x0000, 0x0000, reg05])  # sequential writeで reg02以降に入る流儀を前提
    time.sleep_ms(50)

def tune_mhz(mhz):
    base = 76.0
    step = 0.1
    chan = int(round((mhz - base) / step))
    reg03 = ((chan & 0x03FF) << 6) | TUNE  # band/spaceはモジュール依存、まずは最小
    w16([0x0000, reg03])
    time.sleep_ms(200)
    # clear TUNE
    reg03 &= ~TUNE
    w16([0x0000, reg03])
    time.sleep_ms(200)

print("scan:", [hex(a) for a in i2c.scan()])
init()

for f in [76.3, 80.0, 81.3, 90.0, 95.0]:
    tune_mhz(f)
    st = r16(6)  # 0x0A.. 読める前提
    print("f=", f, "st=", [hex(x) for x in st])
