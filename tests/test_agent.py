from unittest.mock import MagicMock
from agent.tools import ToolExecutor


def test_tool_executor_read_sensors():
    mock_sensor = MagicMock()
    mock_sensor.read_all.return_value = {
        'temperature': 25.0, 'humidity': 60.0,
        'soil_moisture_raw': 1, 'light_lux': 800.0
    }
    mock_actuator = MagicMock()
    executor = ToolExecutor(mock_sensor, mock_actuator)
    result = executor.execute('read_sensors', {})
    assert result['temperature'] == 25.0


def test_tool_executor_water_plant():
    mock_sensor = MagicMock()
    mock_actuator = MagicMock()
    executor = ToolExecutor(mock_sensor, mock_actuator)
    result = executor.execute('water_plant', {'seconds': 5})
    mock_actuator.water_for_seconds.assert_called_with(5)
    assert result['status'] == 'ok'


def test_tool_executor_led_on():
    executor = ToolExecutor(MagicMock(), MagicMock())
    result = executor.execute('turn_on_led', {})
    assert result == {"status": "ok", "led": "on"}


def test_tool_executor_fan_on():
    executor = ToolExecutor(MagicMock(), MagicMock())
    result = executor.execute('turn_on_fan', {})
    assert result == {"status": "ok", "fan": "on"}


def test_tool_executor_unknown_tool():
    executor = ToolExecutor(MagicMock(), MagicMock())
    result = executor.execute('fly_drone', {})
    assert 'error' in result


def test_tool_executor_log_observation():
    executor = ToolExecutor(MagicMock(), MagicMock())
    result = executor.execute('log_observation', {'message': '植物看起来很健康'})
    assert result['status'] == 'logged'
