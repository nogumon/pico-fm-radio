from machine import Pin, I2C
import time

# I2C0: GP4(SDA) GP5(SCL)
i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=100_000)
WADDR = 0x10
RADDR = 0x11
LED = Pin("LED", Pin.OUT)

# reg02 bits
DMUTE  = 1 << 14
SEEKUP = 1 << 9
SEEK   = 1 << 8
ENABLE = 1 << 0

# status bits (common)
STC = 1 << 14
SF  = 1 << 13

BASE = 76.0
STEP = 0.1

def w16(words):
    b = bytearray()
    for w in words:
        b += bytes([(w >> 8) & 0xFF, w & 0xFF])
    i2c.writeto(WADDR, b)

def r16(nwords=6):
    d = i2c.readfrom(RADDR, nwords * 2)
    return [(d[i] << 8) | d[i+1] for i in range(0, len(d), 2)]

def blink(n, dt=120):
    for _ in range(n):
        LED.value(1); time.sleep_ms(dt)
        LED.value(0); time.sleep_ms(dt)

def init_radio(vol=15):
    # 最低限：ENABLE + UNMUTE + 音量
    reg02 = ENABLE | DMUTE
    reg03 = 0x0000
    reg04 = 0x0400
    reg05 = vol & 0x0F
    w16([reg02, reg03, reg04, reg05, 0x0000, 0x0000])
    time.sleep_ms(250)

def seek_once(up=True, timeout_ms=8000):
    st = r16(6)
    reg02 = (st[0] | ENABLE | DMUTE)
    reg03 = st[1]

    if up:
        reg02 |= SEEKUP
    else:
        reg02 &= ~SEEKUP
    reg02 |= SEEK

    w16([reg02, reg03])

    t0 = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), t0) < timeout_ms:
        st = r16(6)
        if st[0] & STC:
            break
        time.sleep_ms(60)

    # SEEK止める
    reg02 &= ~SEEK
    w16([reg02, reg03])
    time.sleep_ms(200)

    st = r16(6)
    # READCHANは個体差あるので st[0] と st[2] 両方で候補を作る
    ch0 = st[0] & 0x03FF
    ch2 = st[2] & 0x03FF
    f0 = BASE + ch0 * STEP
    f2 = BASE + ch2 * STEP

    # SFが立ってたら失敗
    fail = bool(st[0] & SF)
    return fail, f0, f2, st

def main():
    addrs = i2c.scan()
    # 記事の通り 0x10/0x11/0x60 が出るのが正常 :contentReference[oaicite:1]{index=1}
    if 0x10 not in addrs and 0x11 not in addrs:
        # I2C未接続：高速点滅
        while True:
            blink(1, 60)

    init_radio(vol=15)

    # ループ：SEEKして、見つかったらしばらく聴く
    while True:
        blink(2, 120)  # SEEK開始合図
        fail, f0, f2, st = seek_once(up=True)

        if fail:
            # 見つからない：長点滅→場所/アンテナ姿勢変えて
            blink(1, 500)
            time.sleep_ms(500)
            continue

        # 見つかった：短点滅連打で合図して10秒待つ（聴く時間）
        blink(6, 70)
        time.sleep(10)

main()

