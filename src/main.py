from machine import Pin, I2C
import time, json
import framebuf
from micropython import const

# ==============================
# I2C (RDA + OLED 同居) : GP4/GP5
# ==============================
i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=400_000)
Pin(23, Pin.OUT).value(1)

WADDR = 0x10
RADDR = 0x11
OLED_ADDR = 0x3C

# ==============================
# SSD1306 minimal driver
# ==============================
SET_CONTRAST        = const(0x81)
SET_ENTIRE_ON       = const(0xA4)
SET_NORM_INV        = const(0xA6)
SET_DISP            = const(0xAE)
SET_MEM_ADDR        = const(0x20)
SET_COL_ADDR        = const(0x21)
SET_PAGE_ADDR       = const(0x22)
SET_DISP_START_LINE = const(0x40)
SET_SEG_REMAP       = const(0xA1)
SET_MUX_RATIO       = const(0xA8)
SET_COM_OUT_DIR     = const(0xC8)
SET_DISP_OFFSET     = const(0xD3)
SET_COM_PIN_CFG     = const(0xDA)
SET_DISP_CLK_DIV    = const(0xD5)
SET_PRECHARGE       = const(0xD9)
SET_VCOM_DESEL      = const(0xDB)
SET_CHARGE_PUMP     = const(0x8D)

class SSD1306_I2C(framebuf.FrameBuffer):
    def __init__(self, width, height, i2c, addr=0x3C):
        self.width = width
        self.height = height
        self.i2c = i2c
        self.addr = addr
        self.pages = self.height // 8
        self.buf = bytearray(self.pages * self.width)
        super().__init__(self.buf, self.width, self.height, framebuf.MONO_VLSB)
        self.init_display()

    def write_cmd(self, cmd):
        self.i2c.writeto(self.addr, bytearray([0x80, cmd]))

    def init_display(self):
        for cmd in (
            SET_DISP | 0x00,
            SET_MEM_ADDR, 0x00,
            SET_DISP_START_LINE | 0x00,
            SET_SEG_REMAP,
            SET_MUX_RATIO, self.height - 1,
            SET_COM_OUT_DIR,
            SET_DISP_OFFSET, 0x00,
            SET_COM_PIN_CFG, 0x12 if self.height == 64 else 0x02,
            SET_DISP_CLK_DIV, 0x80,
            SET_PRECHARGE, 0xF1,
            SET_VCOM_DESEL, 0x30,
            SET_CONTRAST, 0xFF,
            SET_ENTIRE_ON,
            SET_NORM_INV,
            SET_CHARGE_PUMP, 0x14,
            SET_DISP | 0x01,
        ):
            self.write_cmd(cmd)
        self.fill(0)
        self.show()

    def show(self):
        self.write_cmd(SET_COL_ADDR); self.write_cmd(0); self.write_cmd(self.width - 1)
        self.write_cmd(SET_PAGE_ADDR); self.write_cmd(0); self.write_cmd(self.pages - 1)
        self.i2c.writeto(self.addr, b"\x40" + self.buf)

oled = SSD1306_I2C(128, 64, i2c, addr=OLED_ADDR)

# ==============================
# Buttons
# ==============================
btn_p    = Pin(14, Pin.IN, Pin.PULL_UP)  # +
btn_m    = Pin(15, Pin.IN, Pin.PULL_UP)  # -
btn_mode = Pin(16, Pin.IN, Pin.PULL_UP)  # MODE

def edge(btn, last):
    now = btn.value()
    return (last == 1 and now == 0), now

# ==============================
# RDA regs/bits
# ==============================
REG_CONFIG = 0x02
REG_TUNE   = 0x03
REG_STAT   = 0x0A

DHIZ=0x8000; DMUTE=0x4000; NEW=0x0004; RESET=0x0002; ENABLE=0x0001
SEEKUP=0x0200; SEEK=0x0100; TUNE=0x0010
BASE = (2<<2) | 0  # 76-108, 100kHz

# ==============================
# low-level RDA I2C
# ==============================
def w16(words):
    b = bytearray()
    for w in words:
        b += bytes([(w>>8)&0xFF, w&0xFF])
    i2c.writeto(WADDR, b)

def r16_words_from(reg, nwords):
    i2c.writeto(RADDR, bytes([reg]))
    d = i2c.readfrom(RADDR, nwords*2)
    out=[]
    for i in range(0, len(d), 2):
        out.append((d[i]<<8) | d[i+1])
    return out

def w_reg(reg, val):
    i2c.writeto(RADDR, bytes([reg, (val>>8)&0xFF, val&0xFF]))

def r_reg(reg):
    i2c.writeto(RADDR, bytes([reg]))
    d = i2c.readfrom(RADDR, 2)
    return (d[0]<<8) | d[1]

def wait_stc(timeout_ms=1200):
    t0=time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), t0) < timeout_ms:
        if r_reg(REG_STAT) & (1<<14):
            return True
        time.sleep_ms(10)
    return False

# ==============================
# Presets (Kanto, ASCII only)
# ==============================
PRESETS = [
    # ===== Wide FM (AM simulcast) =====
    ("TBS RADIO",        90.5),
    ("BUNKA HOUSOU",     91.6),
    ("NIPPON HOUSOU",    93.0),

    # ===== TOKYO FM =====
    ("TOKYO FM",         80.0),
    ("TOKYO FM HINOHARA",86.6),
    ("TOKYO FM OME",     83.6),
    ("TOKYO FM HACHIOJI",80.5),
    ("TOKYO FM NIIJIMA", 76.7),
    ("TOKYO FM HACHIJO", 84.3),

    # ===== J-WAVE =====
    ("J-WAVE",           81.3),
    ("J-WAVE MINATO",    88.3),

    # ===== interfm =====
    ("INTERFM",          89.7),
    ("INTERFM YOKOHAMA", 76.5),

    # ===== NACK5 =====
    ("NACK5",            79.5),
    ("NACK5 CHICHIBU",   77.5),

    # ===== bayfm =====
    ("BAYFM",            78.0),
    ("BAYFM CHOSHI",     79.3),
    ("BAYFM KATSUURA",   87.4),
    ("BAYFM TATEYAMA",   77.7),
    ("BAYFM SHIRAKO",    79.7),

    # ===== FM YOKOHAMA =====
    ("FM YOKOHAMA",      84.7),
    ("FM YOKOHAMA ODAWARA",80.4),
    ("FM YOKOHAMA ISOGO",  87.0),  # ※画像に87.0が見えてる分（局所名が不明なので仮名）

    # ===== FM GUNMA =====
    ("FM GUNMA",         86.3),
    ("FM GUNMA KIRYU",   82.2),
    ("FM GUNMA NUMATA",  77.8),
    ("FM GUNMA NAGANO",  82.0),
    ("FM GUNMA TONE",    79.4),
    ("FM GUNMA KUSATSU", 76.7),
    ("FM GUNMA MINAKAMI",87.1),
    ("FM GUNMA MANZA",   88.0),

    # ===== RADIO BERRY (FM TOCHIGI) =====
    ("RADIO BERRY TOCHIGI",   76.4),
    ("RADIO BERRY ASHIKAGA",  78.3),
    ("RADIO BERRY IMAICHI",   79.1),
    ("RADIO BERRY KUZU",      84.4),
    ("RADIO BERRY SHIOBARA",  78.5),

    # ===== CRT TOCHIGI (画像の左列) =====
    ("CRT TOCHIGI",      94.1),
    ("CRT ASHIKAGA",     91.1),
    ("CRT NASU",         93.4),
    ("CRT IMAICHI",      93.4),
    ("CRT SHIOBARA",     93.4),

    # ===== RADIO NIKKEI =====
    ("RADIO NIKKEI",     92.4),

    # ===== FM FUJI (YAMANASHI) =====
    ("FM FUJI",            83.0),
    ("FM FUJI MINOBU",     80.5),
    ("FM FUJI MITSUTOGE",  78.6),

    # ===== YBS (YAMANASHI) =====
    ("YBS YAMANASHI",       90.9),
    ("YBS MITSUTOGE",       90.9),
    ("YBS MINOBU",          90.9),

    # ===== LuckyFM (IBARAKI) =====
    ("LUCKYFM IBARAKI",    94.6),
    ("LUCKYFM Mt.TAKASUZU",88.1),
    ("LUCKYFM Mt.HOKYO",   88.1),

    # ===== NHK-FM =====
    ("NHK-FM TOKYO",     82.5),
]
PRESET_BY_FREQ = {int(round(f*10)): name for name, f in PRESETS}

def station_name(mhz):
    return PRESET_BY_FREQ.get(int(round(mhz*10)), "")

# ==============================
# Save/Load
# ==============================
STATE_FILE = "fm_state.json"
_save_due_ms = None

def load_state():
    try:
        with open(STATE_FILE, "r") as f:
            d = json.load(f)
        mhz = float(d.get("mhz", 93.0))
        vol = int(d.get("vol", 8))
        return mhz, vol
    except:
        return 93.0, 8

def request_save():
    global _save_due_ms
    _save_due_ms = time.ticks_add(time.ticks_ms(), 500)

def maybe_save(curr_mhz, curr_vol):
    global _save_due_ms
    if _save_due_ms is None:
        return
    if time.ticks_diff(time.ticks_ms(), _save_due_ms) < 0:
        return
    try:
        with open(STATE_FILE, "w") as f:
            json.dump({"mhz": float(curr_mhz), "vol": int(curr_vol)}, f)
    except:
        pass
    _save_due_ms = None

# ==============================
# Shadow regs + state
# ==============================
regs = [0]*6  # reg02..reg07
CH_MIN = 0
CH_MAX = 320
chan = int(round((93.0 - 76.0) / 0.1))
vol  = 8

modes = ["TUNE", "SEEK", "VOL", "PRESET"]
mode_i = 0
status_line = ""

preset_i = 0  # PRESETモードで使う

def commit():
    w16(regs)

def mhz_of(ch):
    return 76.0 + ch*0.1

def set_status(msg):
    global status_line
    status_line = msg
    draw()

def draw():
    oled.fill(0)
    mhz = mhz_of(chan)
    mode = modes[mode_i]
    name = station_name(mhz)

    # 1行目：局名 or タイトル
    oled.text(name if name else "PICO FM RADIO", 0, 0)

    # 2行目：周波数
    oled.text(f"{mhz:5.1f} MHz", 0, 18)

    # 3行目：MODE/VOL
    oled.text(f"MODE:{mode}", 0, 36)
    oled.text(f"VOL:{vol:2d}", 0, 48)

    # 4行目：ステータス or PRESET名
    if mode == "PRESET":
        n, f = PRESETS[preset_i]
        oled.text(f"SEL:{n[:15]}", 0, 56)
    elif status_line:
        oled.text(status_line[:21], 0, 56)

    oled.show()

def init_radio_and_capture_regs():
    # クリア初期化→reg02..reg07読み取り→shadow確定
    w_reg(REG_CONFIG, DHIZ|DMUTE|ENABLE|RESET)
    time.sleep_ms(80)
    w_reg(REG_TUNE, BASE)
    time.sleep_ms(10)
    w_reg(REG_CONFIG, DHIZ|DMUTE|ENABLE|NEW)
    time.sleep_ms(80)

    global regs
    regs = r16_words_from(0x02, 6)
    commit()

def tune_channel(ch):
    global chan
    chan = max(CH_MIN, min(CH_MAX, int(ch)))
    set_status("TUNING...")
    regs[1] = ((chan & 0x03FF) << 6) | TUNE | BASE
    commit()
    wait_stc(700)
    regs[1] = ((chan & 0x03FF) << 6) | BASE
    commit()
    time.sleep_ms(80)
    set_status("")
    draw()

# UI vol(0..15) -> HW vol(0..15) 変換テーブル
# 低音量域を細かく・上は伸びやすく
VOL_MAP = [0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8]

def set_volume(v):
    global vol
    vol = max(0, min(15, int(v)))

    if vol == 0:
        regs[0] = regs[0] & ~DMUTE   # mute
        hw = 0
    else:
        regs[0] = regs[0] | DMUTE    # unmute
        hw = VOL_MAP[vol]

    regs[3] = (regs[3] & 0xFFF0) | (hw & 0x0F)
    commit()
    draw()

def seek_once(up=True):
    set_status("SEEKING...")
    r02 = regs[0]
    r02 = (r02 | SEEKUP) if up else (r02 & ~SEEKUP)
    r02 |= SEEK
    regs[0] = r02
    commit()

    ok = wait_stc(2500)

    regs[0] = regs[0] & ~SEEK
    commit()

    if not ok:
        set_status("SEEK TIMEOUT")
        time.sleep_ms(600)
        set_status("")
        return

    reg0A = r_reg(REG_STAT)
    readchan = reg0A & 0x03FF
    global chan
    chan = readchan
    tune_channel(chan)
    set_status("")
    draw()

def sync_preset_index_to_current():
    """今の周波数に一番近いプリセットを選択状態にする"""
    global preset_i
    mhz = mhz_of(chan)
    best = 0
    best_d = 1e9
    for i, (_, f) in enumerate(PRESETS):
        d = abs(f - mhz)
        if d < best_d:
            best_d = d
            best = i
    preset_i = best

def preset_apply():
    """選択中のプリセットへ選局"""
    global chan
    name, f = PRESETS[preset_i]
    chan = int(round((f - 76.0) / 0.1))
    tune_channel(chan)

# ==============================
# Start
# ==============================
oled.fill(0)
oled.text("Booting...", 0, 0)
oled.text("scan:", 0, 12)
oled.text(str([hex(a) for a in i2c.scan()])[:21], 0, 24)
oled.show()
time.sleep_ms(400)

init_radio_and_capture_regs()

# 前回復元
mhz_last, vol_last = load_state()
chan = int(round((mhz_last - 76.0) / 0.1))
vol  = vol_last

tune_channel(chan)
set_volume(vol)
sync_preset_index_to_current()
draw()

lp = lm = lmo = 1

# ループの外に1回だけ（edgeと同じ階層）置く
def pressed(btn):
    return btn.value() == 0

# --- whileの前に追加（状態変数）---
mode_down = False
mode_t0 = 0
LONG_MS = 600  # 長押し判定

lp = lm = lmo = 1  # 既にあるならそのまま
# lmo は使わなくてもOKだけど残しても害なし

while True:
    # --- + / - はエッジでOK ---
    ep, lp = edge(btn_p, lp)
    em, lm = edge(btn_m, lm)

    mode = modes[mode_i]  # 現在モード

    # --- MODEボタン：非ブロッキング長押し判定 ---
    if pressed(btn_mode):
        if not mode_down:
            # 押し始め
            mode_down = True
            mode_t0 = time.ticks_ms()
    else:
        if mode_down:
            # 離した瞬間に短押し/長押しを確定
            dt = time.ticks_diff(time.ticks_ms(), mode_t0)
            mode_down = False

            if dt >= LONG_MS:
                # 長押し：PRESET中だけ確定
                if mode == "PRESET":
                    preset_apply()
                    request_save()
                    draw()
            else:
                # 短押し：モード切替（統一）
                mode_i = (mode_i + 1) % len(modes)
                if modes[mode_i] == "PRESET":
                    sync_preset_index_to_current()
                draw()
            time.sleep_ms(200)  # チャタリング抑制

    # --- + ボタン ---
    if ep:
        if mode == "TUNE":
            tune_channel(chan + 1)
            request_save()
        elif mode == "SEEK":
            seek_once(True)
            request_save()
        elif mode == "VOL":
            set_volume(vol + 1)
            request_save()
        elif mode == "PRESET":
            preset_i = (preset_i + 1) % len(PRESETS)
            draw()
        time.sleep_ms(120)

    # --- - ボタン ---
    if em:
        if mode == "TUNE":
            tune_channel(chan - 1)
            request_save()
        elif mode == "SEEK":
            seek_once(False)
            request_save()
        elif mode == "VOL":
            set_volume(vol - 1)
            request_save()
        elif mode == "PRESET":
            preset_i = (preset_i - 1) % len(PRESETS)
            draw()
        time.sleep_ms(120)

    maybe_save(mhz_of(chan), vol)
    time.sleep_ms(10)