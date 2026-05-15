from machine import Pin, I2C
from mango import DCMotor
import time
import math

# ==========================================
# 1. 輕量級 MPU6050 陀螺儀驅動類別
# ==========================================
class SimpleMPU6050:
    def __init__(self, i2c, addr=0x68):
        self.i2c = i2c
        self.addr = addr
        # 喚醒 MPU6050 (解除休眠模式)
        self.i2c.writeto_mem(self.addr, 0x6B, b'\x00') 
        self.gz_offset = 0.0
        self.yaw = 0.0
        self.last_time = time.ticks_ms()

    def calibrate(self, samples=200):
        print("陀螺儀校準中，請勿移動小車...")
        total = 0
        for _ in range(samples):
            total += self.read_raw_gz()
            time.sleep_ms(5)
        self.gz_offset = total / samples
        print(f"校準完成！Z軸靜態偏移量: {self.gz_offset:.2f}")
        self.last_time = time.ticks_ms() # 重置時間

    def read_raw_gz(self):
        # 讀取 Z 軸角速度暫存器 (0x47, 0x48)
        data = self.i2c.readfrom_mem(self.addr, 0x47, 2)
        val = (data[0] << 8) | data[1]
        # 將 16-bit 無號數轉為有號數
        if val > 32767:
            val -= 65536
        return val

    def update_yaw(self):
        now = time.ticks_ms()
        # 計算時間差 dt (秒)
        dt = time.ticks_diff(now, self.last_time) / 1000.0
        self.last_time = now

        raw_gz = self.read_raw_gz()
        # 減去誤差，並除以靈敏度 131 LSB/(deg/s) (預設 +-250 deg/s)
        gz_dps = (raw_gz - self.gz_offset) / 131.0

        # 加入死區(Deadband)濾波，忽略極小的雜訊漂移
        if abs(gz_dps) > 1.0:
            self.yaw += gz_dps * dt  # 積分：角度 = 角速度 * 時間
            
        return self.yaw

# ==========================================
# 2. 編碼電機類別 (保留之前設定)
# ==========================================
class EncodeMotor:
    TICKS_PER_MM = 3.82 # 假設參數
    def __init__(self, pin_ma, pin_mb, pin_enc_a, pin_enc_b):
        self.motor = DCMotor(pin_ma, pin_mb)
        self.enc_a = Pin(pin_enc_a, Pin.IN, Pin.PULL_UP)
        self.enc_b = Pin(pin_enc_b, Pin.IN, Pin.PULL_UP)
        self.pulse_count = 0
        
    def _encoder_handler(self, pin):
        if self.enc_a.value() != self.enc_b.value():
            self.pulse_count += 1
        else:
            self.pulse_count -= 1
            
    def encoder_enable(self):
        self.enc_a.irq(trigger=Pin.IRQ_RISING | Pin.IRQ_FALLING, handler=self._encoder_handler)
        self.pulse_count = 0
        
    def set_motor_speed(self, speed):
        self.motor.speed(speed)

    def stop(self):
        self.motor.speed(0)

# ==========================================
# 3. 四輪小車導航類別
# ==========================================
class FourWheelCar:
    def __init__(self, m1_pins, m2_pins, m3_pins, m4_pins, imu):
        self.m1 = EncodeMotor(*m1_pins) # 左前
        self.m2 = EncodeMotor(*m2_pins) # 右前
        self.m3 = EncodeMotor(*m3_pins) # 左後
        self.m4 = EncodeMotor(*m4_pins) # 右後
        self.motors = [self.m1, self.m2, self.m3, self.m4]
        self.imu = imu
        
        # 導航 PID 參數
        self.kp_heading = 1.2 # 比例控制常數 (需根據實際狀況微調)

    def enable_all_encoders(self):
        for m in self.motors: m.encoder_enable()

    def stop_all(self):
        for m in self.motors: m.stop()

    def move_straight_with_gyro(self, target_cm, base_speed=80):
        """ 結合陀螺儀與編碼器的直線導航 """
        target_ticks = abs(target_cm * 10 * EncodeMotor.TICKS_PER_MM)
        
        # 1. 鎖定當前航向作為「目標角度」
        target_yaw = self.imu.yaw 
        actual_speed = base_speed if target_cm > 0 else -base_speed

        # 2. 重置編碼器
        for m in self.motors: m.pulse_count = 0

        print(f"開始直線導航: 目標 {target_cm}cm, 鎖定航向 {target_yaw:.1f}度")

        while True:
            # --- 讀取感測器 ---
            current_yaw = self.imu.update_yaw()
            
            # --- 計算平均行走距離 ---
            avg_ticks = sum([abs(m.pulse_count) for m in self.motors]) / 4
            if avg_ticks >= target_ticks:
                break # 抵達目標距離

            # --- 陀螺儀 PID 修正邏輯 ---
            error = target_yaw - current_yaw
            correction = error * self.kp_heading

            # 分配左右輪速度 (假設：左邊=M1,M3；右邊=M2,M4)
            # 若車頭向右偏 (current_yaw 變大, error 為負數), 左輪減速、右輪加速來拉回車頭
            left_speed = actual_speed - correction
            right_speed = actual_speed + correction

            # 限制 PWM 不超過 100
            left_speed = max(min(left_speed, 100), -100)
            right_speed = max(min(right_speed, 100), -100)

            # 驅動馬達
            self.m1.set_motor_speed(left_speed)
            self.m3.set_motor_speed(left_speed)
            self.m2.set_motor_speed(right_speed)
            self.m4.set_motor_speed(right_speed)

            # 迴圈小延遲，確保陀螺儀積分的 dt 合理
            time.sleep_ms(10)

        # 抵達終點，全面剎車
        self.stop_all()
        print("抵達目標，導航結束。")


# ==========================================
# 主程式執行區
# ==========================================
if __name__ == '__main__':
    # 1. 初始化 I2C 與 MPU6050 (請確認 SDA/SCL 腳位)
    i2c = I2C(0, scl=Pin(21), sda=Pin(20), freq=400000)
    imu = SimpleMPU6050(i2c)
    
    # 校準陀螺儀 (非常重要！開機時車子必須靜止)
    imu.calibrate()

    # 2. 初始化小車
    # 腳位順序: pin_ma, pin_mb, pin_enc_a, pin_enc_b
    car = FourWheelCar(
        m1_pins=(0, 1, 12, 13), # 左前
        m2_pins=(2, 3, 14, 15), # 右前
        m3_pins=(4, 5, 16, 17), # 左後
        m4_pins=(6, 7, 18, 19), # 右後
        imu=imu
    )
    
    car.enable_all_encoders()
    
    # 3. 執行任務：走一條又長又直的 150 公分
    time.sleep(1) # 給予緩衝時間
    car.move_straight_with_gyro(target_cm=150, base_speed=70)
    
    print("------ 程式結束 -------------")