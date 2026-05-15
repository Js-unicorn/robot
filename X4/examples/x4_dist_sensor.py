from machine import Pin, ADC
from mango import WS2812B
import time


dist_sensor = ADC(44)
rgb_ledstrip = WS2812B(pin=45, leds=6, channel=4)
rgb_ledstrip.set_brightness(30)


def get_voltage(adc_value):
    # 將 ADC 值 (0-65535) 轉換為電壓 (0-3.3V)
    # Pico ADC 接收 0V ~ 3.3V
    return adc_value * (3.3 / 65535)

def get_distance(voltage):
    # 將電壓轉換為近似距離 (cm)
    # 注意：此為非線性關係，以下公式為近似值
    if voltage < 0.3: # 低於此電壓可能超出範圍
        return 30.0
    # 這是基於該型號典型曲線的近似倒數關係公式
    distance = 13.0 / (voltage - 0.15)
    return distance


rgb_ledstrip.show_all((0,255,0))
while True:
    adc_val = dist_sensor.read_u16()
    voltage = get_voltage(adc_val)
    distance = get_distance(voltage)
    print(f"ADC: {adc_val}, 電壓: {voltage:.2f}V, 近似距離: {distance:.1f} cm")
    if distance < 10:
        rgb_ledstrip.show_all((255,0,0))
    elif distance > 9 and distance < 20:
        rgb_ledstrip.show_all((0,0,255))
    elif distance > 19:
        rgb_ledstrip.show_all((0,255,0))
    time.sleep_ms(100)
