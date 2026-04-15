from machine import Pin, I2C
import time

# Pico: GP4=SDA, GP5=SCL
i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=400_000)

# (重要) PicoのSMPSノイズ対策：GPIO23=1
Pin(23, Pin.OUT).value(1)

RANDOM = 0x11  # ランダムアクセス（レジスタ指定）
#SEQUENTIAL = 0x10  # 今回は使わない

# --- レジスタ/ビット（実績ある定義） ---
REG_CONFIG = 0x02
DHIZ   = 0x8000  # 1=Hi-Z解除（Normal）  ←ここがあなたの逆だった
DMUTE  = 0x4000  # 1=ミュート解除
NEW    = 0x0004
RESET  = 0x0002
ENABLE = 0x0001

REG_TUNE = 0x03
TUNE   = 0x0010
BAND_WIDE = 0x0008  # 76–108MHz
SPACE_100K = 0x0000

REG_GPIO = 0x04
DE_50US = 0x0800
SOFTMUTE_EN = 0x0200

REG_VOL = 0x05
INTMODE = 0x8000
SEEKTH  = 0x0800    # だいたい固定でOK

def write_reg(reg, val):
    i2c.writeto(RANDOM, bytes([reg, (val >> 8) & 0xFF, val & 0xFF]))

def read_reg(reg):
    i2c.writeto(RANDOM, bytes([reg]))
    d = i2c.readfrom(RANDOM, 2)
    return (d[0] << 8) | d[1]

def init_radio():
    cfg = DHIZ | DMUTE | ENABLE
    write_reg(REG_CONFIG, cfg | RESET)   # リセット
    time.sleep_ms(80)
    write_reg(REG_TUNE, BAND_WIDE | SPACE_100K)          # バンド/ステップ
    write_reg(REG_GPIO, DE_50US | SOFTMUTE_EN)           # 日本向け
    write_reg(REG_VOL, INTMODE | SEEKTH | 0x000F)        # 音量MAX
    write_reg(REG_CONFIG, cfg | NEW)                     # NEW有効
    time.sleep_ms(80)

def set_freq_mhz(mhz):
    chan = round((mhz - 76.0) / 0.1)
    val = ((int(chan) & 0x03FF) << 6) | TUNE | BAND_WIDE | SPACE_100K
    write_reg(REG_TUNE, val)
    # TUNEビットが自動で落ちるのを待つ（安定化）
    while read_reg(REG_TUNE) & TUNE:
        time.sleep_ms(10)

def mute(on):
    v = read_reg(REG_CONFIG)
    if on:
        v &= ~DMUTE
    else:
        v |= DMUTE
    write_reg(REG_CONFIG, v)

print("i2c scan:", [hex(a) for a in i2c.scan()])
init_radio()

# まずはクリック確認（ここで鳴れば“音声経路”は生きてる）
for _ in range(6):
    mute(True);  time.sleep(0.5)
    mute(False); time.sleep(0.5)

# 強い局に固定（例：89.7 interfm / 81.3 J-WAVEなど）
set_freq_mhz(89.7)

while True:
    time.sleep(1)
