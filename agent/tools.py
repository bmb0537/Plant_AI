from logger import logger

# Claude API 的工具 schema 定义（传给 API 的 JSON 格式）
TOOL_SCHEMAS = [
    {
        "name": "read_sensors",
        "description": "读取所有传感器当前数据：温度、湿度、土壤湿度、光照。在做任何决策前必须先调用此工具。",
        "input_schema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "water_plant",
        "description": "给植物浇水，持续指定秒数（最长10秒）。仅在土壤传感器显示干燥时调用。",
        "input_schema": {
            "type": "object",
            "properties": {
                "seconds": {"type": "integer", "description": "浇水秒数，建议3-8秒"}
            },
            "required": ["seconds"],
        },
    },
    {
        "name": "turn_on_led",
        "description": "开启 LED 补光灯。当光照不足（<500 lux）或夜间需要补光时调用。",
        "input_schema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "turn_off_led",
        "description": "关闭 LED 补光灯。",
        "input_schema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "turn_on_fan",
        "description": "开启风扇通风。当温度过高（>30°C）或需要换气时调用。",
        "input_schema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "turn_off_fan",
        "description": "关闭风扇。",
        "input_schema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "log_observation",
        "description": "记录 AI 的观察或备注到日志文件，方便人类回顾。",
        "input_schema": {
            "type": "object",
            "properties": {
                "message": {"type": "string", "description": "观察内容"}
            },
            "required": ["message"],
        },
    },
]


class ToolExecutor:
    """接收 Claude 的工具调用请求，实际执行硬件操作"""

    def __init__(self, sensor_hub, actuator_ctrl):
        self._sensors = sensor_hub
        self._actuators = actuator_ctrl

    def execute(self, tool_name: str, tool_input: dict) -> dict:
        logger.info(f"[TOOL] {tool_name}({tool_input})")
        handler = getattr(self, f'_handle_{tool_name}', None)
        if handler is None:
            return {"error": f"Unknown tool: {tool_name}"}
        return handler(**tool_input)

    def _handle_read_sensors(self):
        return self._sensors.read_all()

    def _handle_water_plant(self, seconds: int):
        self._actuators.water_for_seconds(seconds)
        return {"status": "ok", "watered_seconds": seconds}

    def _handle_turn_on_led(self):
        self._actuators.led_on()
        return {"status": "ok", "led": "on"}

    def _handle_turn_off_led(self):
        self._actuators.led_off()
        return {"status": "ok", "led": "off"}

    def _handle_turn_on_fan(self):
        self._actuators.fan_on()
        return {"status": "ok", "fan": "on"}

    def _handle_turn_off_fan(self):
        self._actuators.fan_off()
        return {"status": "ok", "fan": "off"}

    def _handle_log_observation(self, message: str):
        logger.info(f"[AI-OBS] {message}")
        return {"status": "logged"}
