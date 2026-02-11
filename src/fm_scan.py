from machine import Pin, I2C
import time

i2c = I2C(0, sda=Pin(0), scl=Pin(1), freq=100000)
ADDR = 0x10

def write_regs(regs):
    buf = bytearray()
    for r in regs:
        buf.append((r >> 8) & 0xFF)
        buf.append(r & 0xFF)
    i2c.writeto(ADDR, buf)

# 受信動作はさせず、Enable + unmute だけを何回も書く
reg02 = (1<<0) | (1<<14) | (1<<2)   # ENABLE, DMUTE, NEW_METHOD
reg03 = (2<<14) | (0<<12)           # BAND, SPACE (TUNEしない)
reg04 = 0x0400
reg05 = 0x000F                       # 音量最大（意味は薄いが）
reg06 = 0x0000
reg07 = 0x0000

for i in range(50):
    write_regs([reg02, reg03, reg04, reg05, reg06, reg07])
    print("write ok", i)
    time.sleep_ms(100)

