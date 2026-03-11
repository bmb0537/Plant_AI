import time
import RPi.GPIO as GPIO
from config import ACTUATOR_PINS, MAX_WATER_SECONDS


class ActuatorController:
    """控制水泵、LED补光灯、风扇的统一接口"""

    PIN_PUMP = ACTUATOR_PINS['pump']
    PIN_LED  = ACTUATOR_PINS['led']
    PIN_FAN  = ACTUATOR_PINS['fan']

    def __init__(self):
        GPIO.setmode(GPIO.BCM)
        for pin in [self.PIN_PUMP, self.PIN_LED, self.PIN_FAN]:
            GPIO.setup(pin, GPIO.OUT, initial=GPIO.HIGH)  # 继电器高电平=断开

    # ---- 水泵 ----
    def pump_on(self):
        GPIO.output(self.PIN_PUMP, GPIO.LOW)

    def pump_off(self):
        GPIO.output(self.PIN_PUMP, GPIO.HIGH)

    def water_for_seconds(self, seconds: int):
        """浇水指定秒数，最长不超过 MAX_WATER_SECONDS"""
        duration = min(int(seconds), MAX_WATER_SECONDS)
        self.pump_on()
        time.sleep(duration)
        self.pump_off()

    # ---- LED 补光灯 ----
    def led_on(self):
        GPIO.output(self.PIN_LED, GPIO.LOW)

    def led_off(self):
        GPIO.output(self.PIN_LED, GPIO.HIGH)

    # ---- 风扇 ----
    def fan_on(self):
        GPIO.output(self.PIN_FAN, GPIO.LOW)

    def fan_off(self):
        GPIO.output(self.PIN_FAN, GPIO.HIGH)

    def get_status(self) -> dict:
        """返回所有执行器当前状态"""
        return {
            'pump':  GPIO.input(self.PIN_PUMP) == GPIO.LOW,
            'led':   GPIO.input(self.PIN_LED) == GPIO.LOW,
            'fan':   GPIO.input(self.PIN_FAN) == GPIO.LOW,
        }

    def cleanup(self):
        # 关闭所有执行器后释放 GPIO
        for pin in [self.PIN_PUMP, self.PIN_LED, self.PIN_FAN]:
            GPIO.output(pin, GPIO.HIGH)
        GPIO.cleanup()
