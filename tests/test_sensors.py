from unittest.mock import patch, MagicMock
import pytest


def test_sensor_hub_returns_dict():
    with patch('hardware.sensors.adafruit_dht') as mock_dht, \
         patch('hardware.sensors.smbus2') as mock_bus, \
         patch('hardware.sensors.GPIO') as mock_gpio, \
         patch('hardware.sensors.board'):
        mock_dht.DHT22.return_value.temperature = 25.0
        mock_dht.DHT22.return_value.humidity = 60.0
        mock_gpio.input.return_value = 1  # 土壤干燥
        mock_gpio.BCM = 11
        mock_gpio.IN = 1
        mock_gpio.HIGH = 1
        mock_bus.SMBus.return_value.read_i2c_block_data.return_value = [0x20, 0x00]
        from hardware.sensors import SensorHub
        hub = SensorHub()
        data = hub.read_all()
        assert 'temperature' in data
        assert 'humidity' in data
        assert 'soil_moisture_raw' in data
        assert 'light_lux' in data
        assert isinstance(data['temperature'], float)


def test_soil_dry_flag():
    with patch('hardware.sensors.adafruit_dht'), \
         patch('hardware.sensors.smbus2'), \
         patch('hardware.sensors.board'), \
         patch('hardware.sensors.GPIO') as mock_gpio:
        mock_gpio.BCM = 11
        mock_gpio.IN = 1
        mock_gpio.HIGH = 1
        mock_gpio.input.return_value = 1  # HIGH = 干燥
        from hardware.sensors import SensorHub
        hub = SensorHub()
        assert hub.is_soil_dry() is True


def test_temperature_read_failure_returns_none():
    with patch('hardware.sensors.adafruit_dht') as mock_dht, \
         patch('hardware.sensors.smbus2'), \
         patch('hardware.sensors.board'), \
         patch('hardware.sensors.GPIO') as mock_gpio:
        mock_gpio.BCM = 11
        mock_gpio.IN = 1
        mock_gpio.HIGH = 1
        mock_dht.DHT22.return_value.temperature = property(
            lambda self: (_ for _ in ()).throw(RuntimeError("sensor error")))
        # 让 temperature 属性访问抛出 RuntimeError
        type(mock_dht.DHT22.return_value).temperature = property(
            lambda self: (_ for _ in ()).throw(RuntimeError("fail")))
        from hardware.sensors import SensorHub
        hub = SensorHub()
        result = hub._read_temperature()
        # RuntimeError 应被捕获，返回 None
        assert result is None
