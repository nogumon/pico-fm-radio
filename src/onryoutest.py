from machine import Pin, I2C
import time

i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=400_000)
Pin(23, Pin.OUT).value(1)

RDA = 0x11
REG_CONFIG = 0x02
REG_TUNE   = 0x03
REG_STAT   = 0x0A
REG_VOL    = 0x05

DHIZ=0x8000; DMUTE=0x4000; NEW=0x0004; RESET=0x0002; ENABLE=0x0001
TUNE=0x0010
BASE=(2<<2) | 0  # 76-108, 100k

btn_test = Pin(16, Pin.IN, Pin.PULL_UP)  # 押すたびに次の候補

def w(reg, val):
    i2c.writeto(RDA, bytes([reg, (val>>8)&0xFF, val&0xFF]))

def r(reg):
    i2c.writeto(RDA, bytes([reg]))
    d = i2c.readfrom(RDA, 2)
    return (d[0]<<8) | d[1]

def wait_stc(ms=600):
    t0=time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), t0) < ms:
        if r(REG_STAT) & (1<<14):
            return True
        time.sleep_ms(10)
    return False

def init_radio():
    w(REG_CONFIG, DHIZ|DMUTE|ENABLE|RESET)
    time.sleep_ms(80)
    w(REG_TUNE, BASE)
    time.sleep_ms(10)
    w(REG_VOL, 0x880F)  # いまクリアなやつ
    w(REG_CONFIG, DHIZ|DMUTE|ENABLE|NEW)
    time.sleep_ms(80)

def tune_mhz(mhz):
    ch = int(round((mhz-76.0)/0.1))
    w(REG_TUNE, ((ch&0x3FF)<<6) | TUNE | BASE)
    wait_stc(600)
    w(REG_TUNE, ((ch&0x3FF)<<6) | BASE)
    time.sleep_ms(80)

# 上位ビット候補（よく使われる/崩れにくい順）
VOL_PREFIXES = [
    0x8800,  # 今あなたが使ってる系
    0x8000,
    0x8400,
    0x0000,
]

idx = 0
vol = 15

def apply_volume():
    global idx, vol
    val = VOL_PREFIXES[idx] | (vol & 0x0F)
    w(REG_VOL, val)
    print("VOL reg05 =", hex(val), "prefix", hex(VOL_PREFIXES[idx]), "vol", vol)

init_radio()
tune_mhz(93.0)
apply_volume()

last = 1
while True:
    now = btn_test.value()
    if last == 1 and now == 0:
        # ボタン押下で prefix を次に送る（音が崩れるやつは即やめる）
        idx = (idx + 1) % len(VOL_PREFIXES)
        apply_volume()
        time.sleep_ms(300)
    last = now
    time.sleep_ms(10)