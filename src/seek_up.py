from machine import Pin, I2C
import time

Pin(23, Pin.OUT).value(1)

i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=50_000)

WADDR=0x10
RADDR=0x11

def w16(words):
    b=bytearray()
    for w in words:
        b += bytes([(w>>8)&0xFF, w&0xFF])
    i2c.writeto(WADDR, b)

def r16(nwords):
    d=i2c.readfrom(RADDR, nwords*2)
    return [(d[i]<<8)|d[i+1] for i in range(0,len(d),2)]

def init():
    # ① ENABLEだけ先に立てる（起動させる）
    w16([0x0001])
    time.sleep_ms(300)

    # ② ENABLE + DMUTE（ミュート解除）
    w16([0x4001])
    time.sleep_ms(100)

    # ③ 残り設定（band/spaceは後でtune/seekで上書きされるので最低限）
    w16([0x4001, 0x0000, 0x0400, 0x000F, 0x000F, 0x0000])
    time.sleep_ms(200)

def set_mute(on: bool):
    st = r16(6)
    reg02 = st[0]
    if on:
        reg02 &= ~(1<<14)  # DMUTE=0
    else:
        reg02 |= (1<<14)   # DMUTE=1
    w16([reg02, st[1]])
    time.sleep_ms(50)

def seek(up=True, timeout_ms=8000):
    # まず現在の reg02/reg03 を読む
    st = r16(6)
    reg02 = st[0]
    reg03 = st[1]

    # SEEKUP(bit9), SEEK(bit8)
    if up:
        reg03 |= (1<<9)
    else:
        reg03 &= ~(1<<9)
    reg03 |= (1<<8)

    # 書き込み（reg02/reg03）
    w16([reg02, reg03])

    # STC待ち（st[0]とst[2]の両方を見て、先に立った方でOKにする）
    t0 = time.ticks_ms()
    last = None
    while time.ticks_diff(time.ticks_ms(), t0) < timeout_ms:
        st = r16(6)
        # 候補: st[0] bit14 / st[2] bit14
        stc0 = bool(st[0] & (1<<14))
        stc2 = bool(st[2] & (1<<14))
        if st != last:
            # 変化が見えるように最低限だけ表示
            print("st:", [hex(x) for x in st], "STC0", stc0, "STC2", stc2)
            last = st
        if stc0 or stc2:
            break
        time.sleep_ms(80)

    # SEEK bitを落とす（忘れると次が動かない）
    reg03 &= ~(1<<8)
    w16([reg02, reg03])
    time.sleep_ms(200)

    # 最終状態を読む
    st = r16(6)
    # READCHANは st[0] 下位10bit で計算（あなたの元コードと同じ）
    readchan = st[2] & 0x03FF
    mhz = 76.0 + readchan * 0.1

    # RSSIは st[1] 側で読む（今までの方法でOK）
    rssi_b = (st[1] >> 9) & 0x7F
    stereo = 1 if (st[0] & (1<<12)) else 0

    return mhz, rssi_b, stereo, [hex(x) for x in st[:3]]

print("scan:", [hex(a) for a in i2c.scan()])
init()
res = seek(up=True)
print("SEEK UP:", res)

