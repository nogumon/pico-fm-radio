from machine import Pin, I2C
import time

i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=400_000)
Pin(23, Pin.OUT).value(1)
ADDR = 0x11

REG_CONFIG = 0x02
REG_TUNE   = 0x03
REG_STAT   = 0x0A
REG_RSSI   = 0x0B

DHIZ=0x8000; DMUTE=0x4000; ENABLE=0x0001; NEW=0x0004; RESET=0x0002
TUNE=0x0010
BAND_WW_76_108 = (2<<2)
SPACE_100K = 0
BASE = BAND_WW_76_108 | SPACE_100K

def w(reg, val):
    i2c.writeto(ADDR, bytes([reg, (val>>8)&0xFF, val&0xFF]))

def r(reg):
    i2c.writeto(ADDR, bytes([reg]))
    d = i2c.readfrom(ADDR, 2)
    return (d[0]<<8)|d[1]

def init():
    w(REG_CONFIG, DHIZ|DMUTE|ENABLE|RESET)
    time.sleep_ms(80)
    w(REG_TUNE, BASE)
    w(0x05, 0x880F)  # vol max
    w(REG_CONFIG, DHIZ|DMUTE|ENABLE|NEW)
    time.sleep_ms(80)

def tune(mhz):
    ch = int(round((mhz-76.0)/0.1))
    w(REG_TUNE, ((ch&0x3FF)<<6) | TUNE | BASE)
    t0=time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), t0) < 500:
        if r(REG_STAT) & (1<<14):  # STC
            break
        time.sleep_ms(10)
    w(REG_TUNE, ((ch&0x3FF)<<6) | BASE)  # TUNE=0
    time.sleep_ms(50)

def status():
    a = r(REG_STAT)
    b = r(REG_RSSI)
    st = 1 if (a & (1<<12)) else 0
    sfbl = 1 if (a & (1<<13)) else 0
    rssi = (b >> 9) & 0x7F
    return rssi, st, sfbl

init()

for f in [93.0, 80.0, 81.3, 82.5]:
    tune(f)
    time.sleep_ms(200)
    rssi, st, sfbl = status()
    print(f"{f:.1f}MHz  RSSI={rssi}  ST={st}  SFBL={sfbl}")
    time.sleep(1)