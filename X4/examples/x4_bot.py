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
    TICKS_PER_MM = TICKS_PER_REV / WHEEL_CIRCUMFERENCE # 約 3.82 Ticks/mm
    
    def __init__(self, pin_ma, pin_mb, pin_enc_a, pin_enc_b):
        self.motor = DCMotor(pin_ma, pin_mb)
        self.enc_a = Pin(pin_enc_a, Pin.IN, Pin.PULL_UP)
        self.enc_b = Pin(pin_enc_b, Pin.IN, Pin.PULL_UP)
        self.pulse_count = 0
        self.curr_speed = 0
        self.last_pulse_count = 0
        # PID 參數 (需要根據你的馬達進行調校)
        self.kp = 0.8  # 比例
        self.ki = 0.1  # 積分
        self.error_sum = 0
        self.target_speed = 0 # 單位: Ticks / 20ms
        
    def _encoder_handler(self, pin):
        if self.enc_a.value() != self.enc_b.value():
            self.pulse_count += 1
        else:
            self.pulse_count -= 1
            
    def update_pid(self):
        """ 此函式需定時(如每20ms)調用一次 """
        # 計算當前實際速度 (兩次取樣間的脈衝差)
        current_speed = self.pulse_count - self.last_pulse_count
        self.last_pulse_count = self.pulse_count
        
        # 計算誤差
        error = self.target_speed - current_speed
        self.error_sum += error
        
        # 簡單 PID 計算 (這裡先示範 PI)
        output = (error * self.kp) + (self.error_sum * self.ki)
        
        # 限制輸出範圍並驅動馬達
        final_pwm = max(min(output, 100), -100)
        self.motor.speed(final_pwm)
            
    def encoder_enable(self):
        self.enc_a.irq(trigger=Pin.IRQ_RISING | Pin.IRQ_FALLING, handler=self._encoder_handler)
        self.pulse_count = 0
        
    def encoder_disable(self):
        self.enc_a.irq(handler=None)
        
    def set_motor_speed(self, speed):
        self.curr_speed = speed 
        self.motor.speed(self.curr_speed)

    def stop(self):
        self.motor.speed(0)
        self.curr_speed = 0


class FourWheelCar:
    def __init__(self, m1_pins, m2_pins, m3_pins, m4_pins):
        # 初始化四個馬達
        self.m1 = EncodeMotor(*m1_pins)
        self.m2 = EncodeMotor(*m2_pins)
        self.m3 = EncodeMotor(*m3_pins)
        self.m4 = EncodeMotor(*m4_pins)
        
        # 將馬達放入串列方便批次操作
        self.motors = [self.m1, self.m2, self.m3, self.m4]
        
    def enable_all_encoders(self):
        for m in self.motors:
            m.encoder_enable()

    def disable_all_encoders(self):
        for m in self.motors:
            m.encoder_disable()

    def stop_all(self):
        for m in self.motors:
            m.stop()
            
    def speed_all(self, speed):
        for m in self.motors:
            m.set_motor_speed(speed)

    def move_distance(self, target_cm, speed=100):
        # 計算所需的目標脈衝數 (取絕對值)
        target_ticks = abs(target_cm * 10 * EncodeMotor.TICKS_PER_MM)
        print(f"目標距離: {target_cm} cm, 每個輪子需要脈衝: {int(target_ticks)}")

        # 決定方向與速度
        actual_speed = speed if target_cm > 0 else -speed

        # 重置所有計數器並啟動馬達
        for m in self.motors:
            m.pulse_count = 0
            m.set_motor_speed(actual_speed)

        # 追蹤每個輪子是否還在移動
        active_motors = [True, True, True, True]

        # 主監控迴圈：只要還有輪子沒到達目標，就繼續檢查
        while any(active_motors):
            for i, m in enumerate(self.motors):
                if active_motors[i]:
                    # 檢查該輪脈衝數是否達標 (使用絕對值以相容後退)
                    if abs(m.pulse_count) >= target_ticks:
                        m.stop()              # 該輪達標，獨立剎車
                        active_motors[i] = False # 標記為已停止
            
            # 短暫延遲，避免 while 迴圈過度佔用 CPU 資源並觸發 Watchdog
            time.sleep_ms(5) 
            
        print("--- 四輪皆已抵達目標並停止 ---")
        time.sleep_ms(100) # 給予車體一點靜止緩衝時間


if __name__ == '__main__':
    '''
    X4 板子腳位:
    電機: M1(0,1), M2(2,3), M3(4,5), M4(6,7)
    編碼器: EC1(12,13), EC2(14,15), EC3(16,17), EC4(18,19)
    (腳位順序: pin_ma, pin_mb, pin_enc_a, pin_enc_b)
    '''
    print("初始化小車...")
    car = FourWheelCar(
        m1_pins=(0, 1, 12, 13),
        m2_pins=(2, 3, 14, 15),
        m3_pins=(4, 5, 16, 17),
        m4_pins=(6, 7, 18, 19)
    )
    
    car.enable_all_encoders()
    
    print("開始直線移動 20 公分...")
    car.move_distance(target_cm=20, speed=100)
    
    time.sleep(1)
    
    print("開始後退 10 公分...")
    car.move_distance(target_cm=-10, speed=80)
    
    print("------ 程式結束 -------------")