# Sharp IR distance sensor 
from machine import ADC


class SharpIR:
    '''
    Model: GP2Y0A21YK0F
    Measurement Distance: 10-80 cm
    '''
    MIN_DISTANCE = 10
    MAX_DISTANCE = 80
    
    def __init__(self, pin=40, voltage=5):
        self.adc = ADC(pin)
        self._voltage = voltage
        
    @property
    def voltage(self):
        # Read raw 16-bit value (0-65535)
        raw_value = self.adc.read_u16()
        # Convert to voltage (5V logic)
        voltage_value = (raw_value / 65535) * self._voltage
        return voltage_value
    
    @property
    def distance(self):
        dist = 27 / (voltage - 0.4)
        if dist < 0:
            dist = 0
        return dist


if __name__ == '__main__':
    import time
    
    sensor = SharpIR(pin=40)
    while True:
        voltage = sensor.voltage
        distance = sensor.distance    
        print(f"Voltage: {voltage:.2f}V, distance:{distance:.2f}")
        time.sleep(0.5)