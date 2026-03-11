from unittest.mock import patch, call, MagicMock
import pytest


def test_pump_on_off():
    with patch('hardware.actuators.GPIO') as mock_gpio:
        mock_gpio.BCM = 11
        mock_gpio.OUT = 0
        mock_gpio.HIGH = 1
        mock_gpio.LOW = 0
        from hardware.actuators import ActuatorController
        ctrl = ActuatorController()
        ctrl.pump_on()
        mock_gpio.output.assert_called_with(ctrl.PIN_PUMP, mock_gpio.LOW)
        ctrl.pump_off()
        mock_gpio.output.assert_called_with(ctrl.PIN_PUMP, mock_gpio.HIGH)


def test_watering_duration_limits():
    with patch('hardware.actuators.GPIO') as mock_gpio, \
         patch('hardware.actuators.time') as mock_time:
        mock_gpio.BCM = 11
        mock_gpio.OUT = 0
        mock_gpio.HIGH = 1
        mock_gpio.LOW = 0
        from hardware.actuators import ActuatorController
        ctrl = ActuatorController()
        ctrl.water_for_seconds(30)  # 超出 MAX_WATER_SECONDS(10)
        # time.sleep 应被调用，且时长不超过 MAX_WATER_SECONDS
        mock_time.sleep.assert_called_once_with(10)


def test_led_on_off():
    with patch('hardware.actuators.GPIO') as mock_gpio:
        mock_gpio.BCM = 11
        mock_gpio.OUT = 0
        mock_gpio.HIGH = 1
        mock_gpio.LOW = 0
        from hardware.actuators import ActuatorController
        ctrl = ActuatorController()
        ctrl.led_on()
        mock_gpio.output.assert_called_with(ctrl.PIN_LED, mock_gpio.LOW)
        ctrl.led_off()
        mock_gpio.output.assert_called_with(ctrl.PIN_LED, mock_gpio.HIGH)


def test_fan_on_off():
    with patch('hardware.actuators.GPIO') as mock_gpio:
        mock_gpio.BCM = 11
        mock_gpio.OUT = 0
        mock_gpio.HIGH = 1
        mock_gpio.LOW = 0
        from hardware.actuators import ActuatorController
        ctrl = ActuatorController()
        ctrl.fan_on()
        mock_gpio.output.assert_called_with(ctrl.PIN_FAN, mock_gpio.LOW)
        ctrl.fan_off()
        mock_gpio.output.assert_called_with(ctrl.PIN_FAN, mock_gpio.HIGH)
