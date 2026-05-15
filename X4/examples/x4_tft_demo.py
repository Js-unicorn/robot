from machine import Pin, PWM, SPI
from mango import st7789
from fonts import vga2_8x8 as font1
from fonts import vga2_8x16 as font2
from fonts import vga2_bold_16x16 as font3
from fonts import vga2_bold_16x32 as font4
import time
import gc

# --- 1. 定義 SPI ---
# 硬體：SDA(MOSI)=27, SCL(SCK)=26
spi = SPI(1, baudrate=40000000, polarity=1, phase=1, sck=Pin(26), mosi=Pin(27))

# --- 2. 控制腳位設定 ---
cs = Pin(33, Pin.OUT)
dc = Pin(34, Pin.OUT)
rst = Pin(35, Pin.OUT)
bl = Pin(32, Pin.OUT)
bl.value(1) # 開啟背光

# --- 3. 建立顯示物件 ---
# 請注意：SoftSPI 的傳輸效率較低，若畫面有位移，可調低 baudrate
display = st7789.ST7789(
    spi, 
    240, 
    240, 
    reset=rst, 
    dc=dc, 
    cs=cs,
    backlight=bl,
    rotation=1
)backlight=bl,

def test_screen():
    print("啟動 SPI 螢幕測試...")
    try:
        # 測試色彩填充
        colors = [st7789.RED, st7789.GREEN, st7789.BLUE, st7789.BLACK]
        for color in colors:
            display.fill(color)
            time.sleep_ms(100)
        
        # 畫個方塊驗證解析度
        display.rect(60, 60, 120, 120, st7789.WHITE)
        # 文字
        
        print("測試完畢，螢幕應顯示藍底白方塊")
    except Exception as e:
        print(f"螢幕顯示失敗: {e}")
    
def draw_raw_image_dma(filename, x, y, width, height):
    """
    使用 DMA 高速將 RAW RGB565 影像檔直接輸出到 TFT
    """
    print(f"Loading {filename}...")
    
    # 計算需要的位元組數 (每個像素 2 bytes)
    buffer_size = width * height * 2 
    img_buffer = None
    try:
        with open(filename, 'rb') as f:
            # 一次把圖檔讀進 RAM 裡面 (RP2350 的 520KB RAM 綽綽有餘)
            # 這會建立一個連續的 bytearray
            img_buffer = f.read(buffer_size) 
            
            # blit_buffer 會呼叫底層 C API
            # 因為 img_buffer 是一大段連續記憶體，RP2 底層會自動啟動 DMA 傳輸到 SPI！
            display.blit_buffer(img_buffer, x, y, width, height)
            
            print("DMA 傳輸完成！")
            
    except Exception as e:
        print(f"讀取圖檔失敗: {e}")
        
    finally:
        # 釋放記憶體，避免連續讀圖造成 RAM 不足
        if img_buffer != None:
            del img_buffer
        gc.collect()

# 測試呼叫 (假設你有一個 100x100 的圖檔)
display.fill(st7789.GREEN)
char = 'MANGO X4'
display.text(font2, char, 30, 0, st7789.GREEN, st7789.BLACK)
time.sleep(3)
draw_raw_image_dma('mango_240x240.bin', 0, 0, 240, 240)
# time.sleep(3)
# display.fill(st7789.BLACK)
