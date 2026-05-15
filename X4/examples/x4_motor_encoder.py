from machine import Pin
from mango import DCMotor
import time
import math


class EncodeMotor:
    WHEEL_DIAMETER = 65.0  # mm
    GEAR_RATIO = 30.0
    ENCODER_LINES = 13.0
    TICKS_PER_REV = ENCODER_LINES * 2 * GEAR_RATIO # 雙沿觸發 = 780
    WHEEL_CIRCUMFERENCE = WHEEL_DIAMETER * math.pi # 204.2 mm
    # 計算每 mm 有多少脈衝
    TICKS_PER_MM = TICKS_PER_REV / WHEEL_CIRCUMFERENCE # 約 3.82 Ticks/mm
    
    def __init__(self, pin_ma, pin_mb, pin_enc_a, pin_enc_b):
        self.name = 'M1'
        self.motor = DCMotor(pin_ma, pin_mb)
        self.enc_a = Pin(pin_enc_a, Pin.IN, Pin.PULL_UP)
        self.enc_b = Pin(pin_enc_b, Pin.IN, Pin.PULL_UP)
        self.pulse_count = 0
        self.curr_speed = 0
        self.target_ticks = 0
        
    def _encoder_handler(self, pin):
        # 判斷方向：當 A 改變時，如果 A != B 則是正轉，否則反轉
        if self.enc_a.value() != self.enc_b.value():
            self.pulse_count += 1
        else:
            self.pulse_count -= 1
        print(f"{self.name} pulse count = {self.pulse_count}")
        # 監測直到脈衝數達標
        if self.target_ticks > 0:
            if abs(self.pulse_count) < self.target_ticks:
                # 這裡可以加入超音波避障或其他邏輯
                time.sleep_ms(1)
                # 抵達目標，主動剎車
                self.set_motor_speed(0)
                # 建議給一點反向短暫力矩或等待靜止，提升精度
                time.sleep_ms(100)
                self.target_ticks = 0
            
    def encoder_enable(self):
        self.enc_a.irq(trigger=Pin.IRQ_RISING | Pin.IRQ_FALLING, handler=self._encoder_handler)
        self.pulse_count = 0
        
    def encoder_disable(self):
        self.enc_a.irq(handler=None)
        
    def set_speed(self, speed):
        self.curr_speed = speed
        
    def set_motor_speed(self, speed=None):
        if speed != None:
            self.curr_speed = speed 
        self.motor.speed(self.curr_speed)
    
    def move_distance(self, target_cm, speed=None):
        if speed != None:
            self.curr_speed = speed
        # 轉換單位：cm -> mm -> ticks
        self.target_ticks = abs(target_cm * 10 * self.TICKS_PER_MM)        
        print(f"目標距離: {target_cm} cm, 需要脈衝: {int(self.target_ticks)}")
        # 重置計數
        self.pulse_count = 0         
        # 開始驅動 (根據正負號決定方向)
        if target_cm > 0:
            self.set_motor_speed(self.curr_speed)
        else:
            self.set_motor_speed(-self.curr_speed)            
        
        

if __name__ == '__main__':
    '''
    X4 板子腳位:
    電機: M1(0,1), M2(2,3), M3(4,5), M4(6,7)
    編碼器: EC1(12,13), EC2(14,15), EC3(16,17), EC4(18,19)
    若電機旋轉方向反了, 把 ma, mb 腳號對調
    若編碼器計數反向了, 把 enc_a, enc_b 腳位對調
    '''
    m1 = EncodeMotor(pin_ma=1, pin_mb=0, pin_enc_a=12, pin_enc_b=13)
    m2 = EncodeMotor(pin_ma=3, pin_mb=2, pin_enc_a=14, pin_enc_b=15)
    m3 = EncodeMotor(pin_ma=4, pin_mb=5, pin_enc_a=16, pin_enc_b=17)
    m4 = EncodeMotor(pin_ma=6, pin_mb=7, pin_enc_a=18, pin_enc_b=19)
    m1.name = 'M1'
    m2.name = 'M2'
    m3.name = 'M3'
    m4.name = 'M4'
    m1.set_motor_speed(100)
    m2.set_motor_speed(100)
    m3.set_motor_speed(100)
    m4.set_motor_speed(100)
    time.sleep(3)
    m1.set_motor_speed(0)
    m2.set_motor_speed(0)
    m3.set_motor_speed(0)
    m4.set_motor_speed(0)
    time.sleep(1)
    
    m1.encoder_enable()
    m1.move_distance(target_cm=20, speed=100)    
    m4.encoder_enable()
    m4.move_distance(target_cm=20, speed=100)
    
    m1_arrivied = False
    m4_arrivied = False
    while True:
        if m1.target_ticks == 0:
            m1_arrivied = True            
            print(f"--- {m1.name} 抵達 ---")
        if m4.target_ticks == 0:
            m4_arrivied = True            
            print(f"--- {m4.name} 抵達 ---")
        if m1_arrivied and m4_arrivied:
            break
    
    # m1.encoder_disable()
    # m4.encoder_disable()
    print("------ 程式結束 -------------")
 
