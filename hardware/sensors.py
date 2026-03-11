import time
import board
import adafruit_dht
import smbus2
import RPi.GPIO as GPIO
from config import SENSOR_PINS


class SensorHub:
    """读取所有传感器数据的统一接口"""

    BH1750_ADDR = 0x23
    BH1750_CMD_CONTINUOUS = 0x10

    def __init__(self):
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(SENSOR_PINS['soil_do'], GPIO.IN)
        self._dht = adafruit_dht.DHT22(board.D4)  # GPIO 4
        self._bus = smbus2.SMBus(1)

    def read_all(self) -> dict:
        """返回所有传感器当前读数，失败字段返回 None"""
        return {
            'temperature': self._read_temperature(),
            'humidity': self._read_humidity(),
            'soil_moisture_raw': GPIO.input(SENSOR_PINS['soil_do']),
            'light_lux': self._read_light(),
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
        }

    def is_soil_dry(self) -> bool:
        return GPIO.input(SENSOR_PINS['soil_do']) == GPIO.HIGH

    def _read_temperature(self) -> float | None:
        try:
            return round(self._dht.temperature, 1)
        except RuntimeError:
            return None

    def _read_humidity(self) -> float | None:
        try:
            return round(self._dht.humidity, 1)
        except RuntimeError:
            return None

    def _read_light(self) -> float | None:
        try:
            data = self._bus.read_i2c_block_data(
                self.BH1750_ADDR, self.BH1750_CMD_CONTINUOUS, 2)
            return round((data[0] << 8 | data[1]) / 1.2, 1)
        except Exception:
            return None

    def cleanup(self):
        self._dht.exit()
        GPIO.cleanup()
