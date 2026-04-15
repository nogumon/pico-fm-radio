from machine import Pin, I2C
import time

i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=400_000)
Pin(23, Pin.OUT).value(1)

WADDR = 0x10  # sequential write (0x02..0x07 を連続で送る)
RADDR = 0x11  # random access/read

# regs
REG_CONFIG = 0x02
REG_TUNE   = 0x03
REG_STAT   = 0x0A
REG_VOL    = 0x05

DHIZ=0x8000; DMUTE=0x4000; NEW=0x0004; RESET=0x0002; ENABLE=0x0001
TUNE=0x0010
BASE = (2<<2) | 0  # 76-108, 100k

def w16(words):
    b = bytearray()
    for w in words:
        b += bytes([(w>>8)&0xFF, w&0xFF])
    i2c.writeto(WADDR, b)

def r16_words_from(reg, nwords):
    # 「読みたい先頭レジスタ」を一度指定してから読む（効く個体では0x02..が取れる）
    i2c.writeto(RADDR, bytes([reg]))
    d = i2c.readfrom(RADDR, nwords*2)
    out=[]
    for i in range(0,len(d),2):
        out.append((d[i]<<8)|d[i+1])
    return out

def w_reg(reg, val):
    i2c.writeto(RADDR, bytes([reg, (val>>8)&0xFF, val&0xFF]))

def r_reg(reg):
    i2c.writeto(RADDR, bytes([reg]))
    d=i2c.readfrom(RADDR,2)
    return (d[0]<<8)|d[1]

def wait_stc(timeout=800):
    t0=time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), t0) < timeout:
        if r_reg(REG_STAT) & (1<<14):
            return True
        time.sleep_ms(10)
    return False

def init_clear():
    # いままで「クリアだった最小初期化」
    w_reg(REG_CONFIG, DHIZ|DMUTE|ENABLE|RESET)
    time.sleep_ms(80)
    w_reg(REG_TUNE, BASE)
    time.sleep_ms(10)
    # ここがあなたの“クリア条件”なら、固定のまま
    w_reg(REG_VOL, 0x880F)
    w_reg(REG_CONFIG, DHIZ|DMUTE|ENABLE|NEW)
    time.sleep_ms(80)

def tune_93():
    ch = int(round((93.0-76.0)/0.1))
    w_reg(REG_TUNE, ((ch&0x3FF)<<6) | TUNE | BASE)
    wait_stc(800)
    w_reg(REG_TUNE, ((ch&0x3FF)<<6) | BASE)
    time.sleep_ms(80)

print("scan:", [hex(a) for a in i2c.scan()])

print("1) init/tune to clear")
init_clear()
tune_93()
print("   -> listen now (should be clear)")

time.sleep(2)

print("2) try read regs 0x02..0x07")
regs = r16_words_from(0x02, 6)   # reg02..reg07 を狙う
print("   read:", [hex(x) for x in regs])

print("3) write back SAME regs via 0x10 sequential")
w16(regs)
print("   -> listen. If noise now, 'write method' is the issue.")
time.sleep(2)

print("4) change ONLY reg05 low nibble (volume) and write back")
regs2 = regs[:]
regs2[3] = (regs2[3] & 0xFFF0) | 0x0008  # vol=8にしてみる
w16(regs2)
print("   wrote reg05:", hex(regs2[3]))
print("   -> listen. If noise now, reg05 write requires different upper bits.")