from machine import Pin, I2C
import time

WADDR = 0x11
i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=100_000)

def write_regs(reg_values):
    """レジスタ値を書き込む（REG02から順に）"""
    b = bytearray()
    for val in reg_values:
        b.append((val >> 8) & 0xFF)
        b.append(val & 0xFF)
    i2c.writeto(WADDR, b)

def read_regs(num_regs=6):
    """レジスタを読み込む（REG0Aから）"""
    return i2c.readfrom(WADDR, num_regs * 2)

def init():
    """RDA5807Mを初期化"""
    # ソフトリセット
    write_regs([0xC002])
    time.sleep_ms(100)
    
    # パワーアップして有効化
    write_regs([
        0xD009,  # REG02: ENABLE=1, DMUTE=1, MONO=0, BASS=1
        0x0000,  # REG03: 周波数は後で設定
        0x0A00,  # REG04: DE=50μs(日本), SOFTBLEND=1
        0x88AF,  # REG05: INT_MODE=1, SEEKTH=1000, volume=15
        0x0000,  # REG06
        0x4200,  # REG07: TH_SOFRBLEND=0100, BLEND_EN=1
    ])
    time.sleep_ms(500)
    print("Init complete")

def tune(freq_mhz):
    """指定周波数にチューニング"""
    # 周波数をチャンネル番号に変換
    channel = int((freq_mhz - 76.0) / 0.1)
    
    # REG03を設定: CHAN[9:0] + TUNE=1 + BAND=00
    reg03 = ((channel & 0x3FF) << 6) | 0x0010
    
    # REG02とREG03を書き込み
    write_regs([
        0xD009,  # REG02
        reg03,   # REG03: TUNE=1
    ])
    
    # TUNEが完了するまで待つ
    for _ in range(50):
        time.sleep_ms(10)
        data = read_regs(1)
        stc = (data[0] >> 6) & 1  # STCビット
        if stc:
            break
    
    # TUNEビットをクリア
    reg03 &= ~0x0010
    write_regs([
        0xD009,  # REG02
        reg03,   # REG03: TUNE=0
    ])
    time.sleep_ms(50)

def get_status():
    """現在の状態を取得"""
    data = read_regs(6)
    
    # REG0A
    rdsr = (data[0] >> 7) & 1
    stc = (data[0] >> 6) & 1
    sf = (data[0] >> 5) & 1
    rdss = (data[0] >> 4) & 1
    st = (data[0] >> 2) & 1
    readchan = ((data[0] & 0x03) << 8) | data[1]
    
    # REG0B
    rssi = data[2] >> 1
    fm_true = (data[3] >> 0) & 1
    fm_ready = (data[3] >> 7) & 1
    
    freq = 76.0 + readchan * 0.1
    
    return {
        'freq': freq,
        'rssi': rssi,
        'stereo': st,
        'fm_true': fm_true,
        'fm_ready': fm_ready,
    }

# メインプログラム
print("I2C scan:", [hex(a) for a in i2c.scan()])

init()

# 東京の主要FM局
stations = [
    (80.0, "TOKYO FM"),
    (81.3, "J-WAVE"),
    (79.5, "NACK5"),
    (78.0, "bayfm"),
    (76.1, "InterFM"),
]

print("\n=== FM局スキャン ===")
for freq, name in stations:
    tune(freq)
    time.sleep(0.3)
    status = get_status()
    print(f"{freq}MHz {name:12s} RSSI:{status['rssi']:2d} FM_TRUE:{status['fm_true']} FM_READY:{status['fm_ready']}")

# 最も強い局にチューニング
print("\n=== 80.0MHz (TOKYO FM) にチューニング ===")
tune(80.0)
time.sleep(0.5)
status = get_status()
print(f"周波数: {status['freq']:.1f}MHz")
print(f"RSSI: {status['rssi']}")
print(f"ステレオ: {status['stereo']}")
print(f"FM_TRUE: {status['fm_true']}")
print(f"FM_READY: {status['fm_ready']}")