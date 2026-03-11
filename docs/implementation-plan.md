# AI 植物守护者（仿 Martin DeVido 番茄实验）实施计划

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 用树莓派 + Claude API 构建一套 7×24 小时全自动植物监控与控制系统，AI 自主决策浇水、补光、通风。

**Architecture:** 树莓派运行 Python Agent 服务，每 15 分钟采集传感器数据，调用 Claude API（工具调用模式）让 AI 分析数据并决策是否控制水泵/LED/风扇，同时维护双层记忆（短期原始数据 + 长期压缩摘要）以支持长期运行。

**Tech Stack:** Python 3.11+、anthropic SDK、RPi.GPIO / gpiozero、Adafruit DHT 库、APScheduler、systemd

---

## 硬件清单

### 必购清单（约 ¥300-500）

| 器件 | 型号推荐 | 用途 | 参考价 |
|------|----------|------|--------|
| 主控 | 树莓派 4B（2GB 或 4GB） | 运行 Python Agent | ¥250 |
| TF 卡 | 32GB Class10 | 系统盘 | ¥30 |
| 温湿度传感器 | DHT22（AM2302） | 采集空气温湿度 | ¥15 |
| 土壤湿度传感器 | 电容式（不生锈）| 采集土壤含水量 | ¥10 |
| 光照传感器 | BH1750（I2C） | 采集光照强度 lux | ¥8 |
| 继电器模块 | 4路 5V 继电器 | 控制水泵/LED/风扇 | ¥15 |
| 小水泵 | 5V USB 迷你潜水泵 | 自动浇水 | ¥12 |
| 储水桶 | 矿泉水桶或小桶 | 储水 | 自备 |
| 硅胶水管 | 内径 4mm | 导水 | ¥5 |
| LED 补光灯 | 12W 全光谱植物灯（E27） | 补光 | ¥30 |
| 风扇 | 5V USB 小风扇 | 通风 | ¥15 |
| 面包板 + 杜邦线 | 各色 | 接线 | ¥15 |
| 电阻 | 4.7kΩ × 2 | DHT22 上拉 | ¥2 |

> ⚠️ 注意：继电器控制 220V LED 灯泡需小心操作，初学者建议使用 12V DC 植物灯条（更安全），用继电器控制 12V DC 即可。

---

## 接线图（GPIO 分配）

```
树莓派 GPIO 分配：
┌─────────────────────────────────────┐
│ GPIO 4  → DHT22 DATA（需 4.7kΩ上拉） │
│ GPIO 2  → BH1750 SDA（I2C）         │
│ GPIO 3  → BH1750 SCL（I2C）         │
│ GPIO 17 → 土壤湿度传感器 DO          │
│ GPIO 21 → 继电器1（水泵）            │
│ GPIO 20 → 继电器2（LED补光灯）       │
│ GPIO 16 → 继电器3（风扇）            │
│ 3.3V   → 传感器 VCC                 │
│ GND    → 传感器 / 继电器 GND         │
└─────────────────────────────────────┘
```

---

## 文件结构

```
plant-ai/
├── config.py              # 所有可配置参数（PIN号、阈值、API密钥）
├── hardware/
│   ├── __init__.py
│   ├── sensors.py         # 所有传感器读取类
│   └── actuators.py       # 所有执行器控制类（水泵、灯、风扇）
├── agent/
│   ├── __init__.py
│   ├── tools.py           # Claude 工具定义（read_sensor, control_device）
│   ├── memory.py          # 双层记忆管理（短期原始 + 长期摘要）
│   └── react_loop.py      # 主 Agent 循环（ReAct 模式）
├── logger.py              # 统一日志，记录到文件
├── main.py                # 入口：APScheduler 定时调用 Agent
├── requirements.txt
├── tests/
│   ├── test_sensors.py    # 传感器单元测试（mock GPIO）
│   ├── test_actuators.py  # 执行器单元测试
│   ├── test_memory.py     # 记忆管理测试
│   └── test_agent.py      # Agent 工具调用测试（mock Claude）
└── plant-ai.service       # systemd 服务文件（开机自启）
```

---

## Chunk 1：环境搭建

### Task 1：树莓派系统准备

- [ ] **Step 1: 烧录系统**
  - 下载 [Raspberry Pi Imager](https://www.raspberrypi.com/software/)
  - 选择 **Raspberry Pi OS Lite（64-bit）**（无桌面，省资源）
  - 在 Imager 高级设置中启用 SSH、设置用户名/密码和 WiFi
  - 烧录到 TF 卡

- [ ] **Step 2: 启用 I2C 接口（BH1750 需要）**
  ```bash
  sudo raspi-config
  # 进入 Interface Options → I2C → Enable
  sudo reboot
  ```

- [ ] **Step 3: 验证 I2C 设备被识别**
  ```bash
  sudo i2cdetect -y 1
  # BH1750 应显示在地址 0x23 或 0x5C
  ```

- [ ] **Step 4: 安装 Python 依赖**
  ```bash
  sudo apt update && sudo apt install -y python3-pip python3-venv git
  mkdir ~/plant-ai && cd ~/plant-ai
  python3 -m venv venv
  source venv/bin/activate
  pip install anthropic RPi.GPIO adafruit-circuitpython-dht \
              smbus2 APScheduler python-dotenv
  pip freeze > requirements.txt
  ```

- [ ] **Step 5: 创建 .env 文件存放 API Key**
  ```bash
  echo "ANTHROPIC_API_KEY=sk-ant-你的密钥" > .env
  echo ".env" >> .gitignore
  ```

---

## Chunk 2：硬件驱动层

### Task 2：传感器驱动

**Files:**
- Create: `hardware/sensors.py`
- Test: `tests/test_sensors.py`

- [ ] **Step 1: 写传感器单元测试（先写测试）**

  创建 `tests/test_sensors.py`：
  ```python
  from unittest.mock import patch, MagicMock
  import pytest
  from hardware.sensors import SensorHub

  def test_sensor_hub_returns_dict():
      with patch('hardware.sensors.adafruit_dht') as mock_dht, \
           patch('hardware.sensors.smbus2') as mock_bus, \
           patch('hardware.sensors.GPIO') as mock_gpio:
          mock_dht.DHT22.return_value.temperature = 25.0
          mock_dht.DHT22.return_value.humidity = 60.0
          mock_gpio.input.return_value = 1  # 土壤干燥
          mock_bus.SMBus.return_value.read_i2c_block_data.return_value = [0x20, 0x00]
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
           patch('hardware.sensors.GPIO') as mock_gpio:
          mock_gpio.input.return_value = 1  # HIGH = 干燥
          from hardware.sensors import SensorHub
          hub = SensorHub()
          assert hub.is_soil_dry() == True
  ```

- [ ] **Step 2: 运行测试，确认失败**
  ```bash
  pytest tests/test_sensors.py -v
  # 预期：ImportError 或 ModuleNotFoundError
  ```

- [ ] **Step 3: 实现传感器驱动**

  创建 `hardware/__init__.py`（空文件）：
  ```bash
  touch hardware/__init__.py
  ```

  创建 `hardware/sensors.py`：
  ```python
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
  ```

- [ ] **Step 4: 运行测试，确认通过**
  ```bash
  pytest tests/test_sensors.py -v
  # 预期：全部 PASS
  ```

- [ ] **Step 5: 提交**
  ```bash
  git add hardware/ tests/test_sensors.py
  git commit -m "feat: add sensor hub with DHT22, BH1750, soil sensor"
  ```

---

### Task 3：执行器驱动

**Files:**
- Create: `hardware/actuators.py`
- Test: `tests/test_actuators.py`

- [ ] **Step 1: 写执行器测试**

  创建 `tests/test_actuators.py`：
  ```python
  from unittest.mock import patch, call
  import pytest

  def test_pump_on_off():
      with patch('hardware.actuators.GPIO') as mock_gpio:
          from hardware.actuators import ActuatorController
          ctrl = ActuatorController()
          ctrl.pump_on()
          mock_gpio.output.assert_called_with(ctrl.PIN_PUMP, mock_gpio.LOW)
          ctrl.pump_off()
          mock_gpio.output.assert_called_with(ctrl.PIN_PUMP, mock_gpio.HIGH)

  def test_watering_duration_limits():
      with patch('hardware.actuators.GPIO'), patch('hardware.actuators.time') as mock_time:
          from hardware.actuators import ActuatorController
          ctrl = ActuatorController()
          ctrl.water_for_seconds(30)  # 不应超过 MAX_WATER_SECONDS
          # 验证 pump_off 在 pump_on 后被调用
          assert mock_time.sleep.called
  ```

- [ ] **Step 2: 运行测试，确认失败**
  ```bash
  pytest tests/test_actuators.py -v
  ```

- [ ] **Step 3: 实现执行器驱动**

  创建 `hardware/actuators.py`：
  ```python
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
  ```

- [ ] **Step 4: 运行测试，确认通过**
  ```bash
  pytest tests/test_actuators.py -v
  ```

- [ ] **Step 5: 提交**
  ```bash
  git add hardware/actuators.py tests/test_actuators.py
  git commit -m "feat: add actuator controller for pump, LED, fan"
  ```

---

## Chunk 3：配置与日志

### Task 4：统一配置文件

**Files:**
- Create: `config.py`
- Create: `logger.py`

- [ ] **Step 1: 创建 config.py**
  ```python
  import os
  from dotenv import load_dotenv
  load_dotenv()

  # ---- Claude API ----
  ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
  CLAUDE_MODEL = "claude-opus-4-6"   # 或 claude-sonnet-4-6（省钱）

  # ---- 调度间隔 ----
  CHECK_INTERVAL_MINUTES = 15        # 每 15 分钟采集 + 让 AI 决策一次

  # ---- GPIO PIN 分配（BCM 编号）----
  SENSOR_PINS = {
      'dht22_data': 4,               # DHT22
      'soil_do':    17,              # 土壤湿度 DO 引脚
  }
  ACTUATOR_PINS = {
      'pump': 21,
      'led':  20,
      'fan':  16,
  }

  # ---- 安全限制 ----
  MAX_WATER_SECONDS = 10             # 单次浇水不超过 10 秒（防溢出）
  MAX_LED_HOURS = 16                 # 每天补光不超过 16 小时
  MAX_FAN_MINUTES_PER_CYCLE = 30     # 每次通风不超过 30 分钟

  # ---- 记忆管理 ----
  SHORT_TERM_CAPACITY = 20           # 短期保留最近 20 条记录
  LONG_TERM_SUMMARY_INTERVAL = 10    # 每 10 条压缩一次长期摘要

  # ---- 日志 ----
  LOG_FILE = "logs/plant-ai.log"
  ```

- [ ] **Step 2: 创建 logger.py**
  ```python
  import logging
  import os

  os.makedirs("logs", exist_ok=True)

  logging.basicConfig(
      level=logging.INFO,
      format='%(asctime)s [%(levelname)s] %(message)s',
      handlers=[
          logging.FileHandler("logs/plant-ai.log"),
          logging.StreamHandler(),           # 同时输出到终端
      ]
  )

  logger = logging.getLogger("plant-ai")
  ```

- [ ] **Step 3: 提交**
  ```bash
  git add config.py logger.py
  git commit -m "feat: add config and logger"
  ```

---

## Chunk 4：Claude Agent 核心

### Task 5：工具定义（Claude Tool Use）

**Files:**
- Create: `agent/tools.py`
- Test: `tests/test_agent.py`（第一部分）

Claude 使用"工具调用（Function Calling）"模式，我们定义以下工具供 AI 调用：

| 工具名 | 作用 |
|--------|------|
| `read_sensors` | 读取所有传感器数据 |
| `water_plant` | 浇水 N 秒 |
| `turn_on_led` | 开启补光灯 |
| `turn_off_led` | 关闭补光灯 |
| `turn_on_fan` | 开启风扇 |
| `turn_off_fan` | 关闭风扇 |
| `log_observation` | AI 记录观察文字到日志 |

- [ ] **Step 1: 写工具测试**

  创建 `tests/test_agent.py`：
  ```python
  from unittest.mock import MagicMock, patch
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
  ```

- [ ] **Step 2: 运行测试，确认失败**
  ```bash
  pytest tests/test_agent.py -v
  ```

- [ ] **Step 3: 实现 tools.py**

  创建 `agent/__init__.py`（空）和 `agent/tools.py`：
  ```python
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
  ```

- [ ] **Step 4: 运行测试，确认通过**
  ```bash
  pytest tests/test_agent.py -v
  ```

- [ ] **Step 5: 提交**
  ```bash
  git add agent/ tests/test_agent.py
  git commit -m "feat: add Claude tool definitions and executor"
  ```

---

### Task 6：双层记忆管理

**Files:**
- Create: `agent/memory.py`
- Test: `tests/test_memory.py`

- [ ] **Step 1: 写记忆管理测试**

  创建 `tests/test_memory.py`：
  ```python
  from agent.memory import MemoryManager

  def test_short_term_capacity():
      mem = MemoryManager(short_term_capacity=3)
      for i in range(5):
          mem.add_record({"reading": i, "action": "none"})
      assert len(mem.short_term) == 3  # 只保留最近 3 条

  def test_long_term_summary_triggered():
      mem = MemoryManager(short_term_capacity=10, summary_interval=3)
      for i in range(3):
          mem.add_record({"reading": i})
      # 达到间隔后应生成摘要
      assert mem.record_count == 3

  def test_build_context_includes_both_layers():
      mem = MemoryManager()
      mem.add_record({"temperature": 25, "action": "watered"})
      ctx = mem.build_context()
      assert "temperature" in ctx or "recent" in ctx.lower()
  ```

- [ ] **Step 2: 运行测试，确认失败**
  ```bash
  pytest tests/test_memory.py -v
  ```

- [ ] **Step 3: 实现 memory.py**

  创建 `agent/memory.py`：
  ```python
  import json
  from collections import deque
  from config import SHORT_TERM_CAPACITY, LONG_TERM_SUMMARY_INTERVAL
  from logger import logger

  class MemoryManager:
      """
      双层记忆：
      - short_term：最近 N 条完整传感器记录（deque）
      - long_term_summary：文本摘要，每隔 K 条由 Claude 压缩一次
      """

      def __init__(self,
                   short_term_capacity: int = SHORT_TERM_CAPACITY,
                   summary_interval: int = LONG_TERM_SUMMARY_INTERVAL):
          self.short_term = deque(maxlen=short_term_capacity)
          self.long_term_summary = ""        # 压缩后的文字摘要
          self.record_count = 0
          self.summary_interval = summary_interval
          self._pending_for_summary = []

      def add_record(self, record: dict):
          """添加一条传感器+行动记录"""
          self.short_term.append(record)
          self._pending_for_summary.append(record)
          self.record_count += 1

      def should_compress(self) -> bool:
          """判断是否到了压缩长期记忆的时机"""
          return len(self._pending_for_summary) >= self.summary_interval

      def apply_compression(self, summary_text: str):
          """将 Claude 生成的摘要存入长期记忆，清空待压缩队列"""
          self.long_term_summary = summary_text
          self._pending_for_summary.clear()
          logger.info("[MEMORY] Long-term summary updated.")

      def get_pending_for_summary(self) -> list:
          return list(self._pending_for_summary)

      def build_context(self) -> str:
          """构建传给 Claude 的上下文字符串"""
          parts = []
          if self.long_term_summary:
              parts.append(f"=== 长期记忆摘要 ===\n{self.long_term_summary}")
          if self.short_term:
              recent = list(self.short_term)
              parts.append("=== 最近观测记录 ===\n" +
                           json.dumps(recent, ensure_ascii=False, indent=2))
          return "\n\n".join(parts) if parts else "（暂无历史数据）"
  ```

- [ ] **Step 4: 运行测试，确认通过**
  ```bash
  pytest tests/test_memory.py -v
  ```

- [ ] **Step 5: 提交**
  ```bash
  git add agent/memory.py tests/test_memory.py
  git commit -m "feat: add dual-layer memory manager"
  ```

---

### Task 7：主 Agent ReAct 循环

**Files:**
- Create: `agent/react_loop.py`

- [ ] **Step 1: 实现 react_loop.py**

  创建 `agent/react_loop.py`：
  ```python
  import anthropic
  import json
  from config import ANTHROPIC_API_KEY, CLAUDE_MODEL
  from agent.tools import TOOL_SCHEMAS, ToolExecutor
  from agent.memory import MemoryManager
  from logger import logger

  SYSTEM_PROMPT = """你是一个专业的植物养护 AI，负责 7×24 小时监控和照料一株番茄植物。

  你有以下工具：读取传感器、浇水、控制补光灯、控制风扇、记录观察。

  每次被唤醒时，你必须：
  1. 首先调用 read_sensors 获取当前数据
  2. 分析数据，与历史记忆对比
  3. 根据分析决定是否需要采取行动（浇水/补光/通风）
  4. 用 log_observation 记录你的判断和原因
  5. 执行必要的动作

  安全限制（必须遵守）：
  - 浇水单次不超过 10 秒
  - 土壤湿润时（传感器值为 0）绝不浇水
  - 在你的判断中始终解释原因，不要盲目行动

  番茄适宜环境参考：温度 20-28°C，湿度 50-70%，光照 2000-8000 lux（生长期）。
  """

  COMPRESSION_PROMPT = """以下是植物在过去一段时间的传感器记录和行动历史，请用 200 字以内的中文摘要描述：
  1. 总体健康趋势
  2. 执行过哪些关键操作
  3. 值得关注的异常情况

  数据：
  {data}
  """


  class PlantAgent:
      def __init__(self, sensor_hub, actuator_ctrl):
          self._client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
          self._executor = ToolExecutor(sensor_hub, actuator_ctrl)
          self._memory = MemoryManager()
          self._current_record = {}

      def run_once(self):
          """单次 Agent 循环：采集→AI决策→执行→记忆"""
          logger.info("=== Agent cycle start ===")
          messages = self._build_initial_messages()

          # ReAct 循环：最多 10 轮工具调用，防止无限循环
          for turn in range(10):
              response = self._client.messages.create(
                  model=CLAUDE_MODEL,
                  max_tokens=1024,
                  system=SYSTEM_PROMPT,
                  tools=TOOL_SCHEMAS,
                  messages=messages,
              )

              # 收集所有文本输出
              for block in response.content:
                  if hasattr(block, 'text'):
                      logger.info(f"[AI] {block.text}")

              # 如果 AI 不再调用工具，说明本轮决策结束
              if response.stop_reason != 'tool_use':
                  break

              # 处理工具调用
              tool_results = []
              for block in response.content:
                  if block.type == 'tool_use':
                      result = self._executor.execute(block.name, block.input)
                      tool_results.append({
                          "type": "tool_result",
                          "tool_use_id": block.id,
                          "content": json.dumps(result, ensure_ascii=False),
                      })
                      if block.name == 'read_sensors':
                          self._current_record.update(result)

              # 把工具结果追加到对话历史
              messages.append({"role": "assistant", "content": response.content})
              messages.append({"role": "user", "content": tool_results})

          # 保存本次记录到记忆
          self._memory.add_record(self._current_record)
          self._current_record = {}

          # 到了压缩时机，让 Claude 生成长期摘要
          if self._memory.should_compress():
              self._compress_memory()

          logger.info("=== Agent cycle end ===")

      def _build_initial_messages(self) -> list:
          context = self._memory.build_context()
          return [{
              "role": "user",
              "content": f"请开始本次植物检查。\n\n{context}"
          }]

      def _compress_memory(self):
          """调用 Claude 压缩历史记录为摘要"""
          pending = self._memory.get_pending_for_summary()
          prompt = COMPRESSION_PROMPT.format(
              data=json.dumps(pending, ensure_ascii=False, indent=2))
          response = self._client.messages.create(
              model=CLAUDE_MODEL,
              max_tokens=400,
              messages=[{"role": "user", "content": prompt}],
          )
          summary = response.content[0].text
          self._memory.apply_compression(summary)
  ```

- [ ] **Step 2: 提交**
  ```bash
  git add agent/react_loop.py
  git commit -m "feat: add ReAct agent loop with Claude tool use"
  ```

---

## Chunk 5：主程序与部署

### Task 8：主入口与调度器

**Files:**
- Create: `main.py`

- [ ] **Step 1: 创建 main.py**
  ```python
  import signal
  import sys
  from apscheduler.schedulers.blocking import BlockingScheduler
  from hardware.sensors import SensorHub
  from hardware.actuators import ActuatorController
  from agent.react_loop import PlantAgent
  from config import CHECK_INTERVAL_MINUTES
  from logger import logger

  sensor_hub = None
  actuator_ctrl = None
  agent = None

  def run_agent_cycle():
      try:
          agent.run_once()
      except Exception as e:
          logger.error(f"Agent cycle error: {e}", exc_info=True)

  def shutdown(sig, frame):
      logger.info("Shutting down...")
      if sensor_hub:
          sensor_hub.cleanup()
      if actuator_ctrl:
          actuator_ctrl.cleanup()
      sys.exit(0)

  if __name__ == '__main__':
      signal.signal(signal.SIGTERM, shutdown)
      signal.signal(signal.SIGINT, shutdown)

      logger.info("Plant AI starting up...")
      sensor_hub = SensorHub()
      actuator_ctrl = ActuatorController()
      agent = PlantAgent(sensor_hub, actuator_ctrl)

      # 启动时立即执行一次
      run_agent_cycle()

      # 之后每 CHECK_INTERVAL_MINUTES 执行一次
      scheduler = BlockingScheduler()
      scheduler.add_job(run_agent_cycle, 'interval',
                        minutes=CHECK_INTERVAL_MINUTES)
      logger.info(f"Scheduler started, interval={CHECK_INTERVAL_MINUTES}min")
      scheduler.start()
  ```

- [ ] **Step 2: 首次手动运行测试**
  ```bash
  source venv/bin/activate
  python main.py
  # 观察日志，确认 AI 能成功调用工具、读取传感器、做出决策
  # Ctrl+C 停止
  ```

- [ ] **Step 3: 提交**
  ```bash
  git add main.py
  git commit -m "feat: add main entry with APScheduler"
  ```

---

### Task 9：systemd 服务（开机自启）

**Files:**
- Create: `plant-ai.service`

- [ ] **Step 1: 创建 systemd 服务文件**

  创建 `plant-ai.service`（注意修改路径和用户名）：
  ```ini
  [Unit]
  Description=Plant AI - Claude Tomato Guardian
  After=network.target

  [Service]
  Type=simple
  User=pi
  WorkingDirectory=/home/pi/plant-ai
  ExecStart=/home/pi/plant-ai/venv/bin/python main.py
  Restart=always
  RestartSec=30
  StandardOutput=append:/home/pi/plant-ai/logs/plant-ai.log
  StandardError=append:/home/pi/plant-ai/logs/plant-ai.log

  [Install]
  WantedBy=multi-user.target
  ```

- [ ] **Step 2: 安装并启用服务**
  ```bash
  sudo cp plant-ai.service /etc/systemd/system/
  sudo systemctl daemon-reload
  sudo systemctl enable plant-ai
  sudo systemctl start plant-ai
  ```

- [ ] **Step 3: 验证服务正常运行**
  ```bash
  sudo systemctl status plant-ai
  # 应显示 Active: active (running)

  tail -f logs/plant-ai.log
  # 观察日志，确认每 15 分钟有一条 "Agent cycle start"
  ```

- [ ] **Step 4: 最终提交**
  ```bash
  git add plant-ai.service
  git commit -m "deploy: add systemd service for auto-start"
  ```

---

## 验证清单（端到端测试）

在硬件全部接好后，按如下顺序验证：

- [ ] `python -c "from hardware.sensors import SensorHub; print(SensorHub().read_all())"` — 打印传感器数据无报错
- [ ] `python -c "from hardware.actuators import ActuatorController; c=ActuatorController(); c.pump_on(); import time; time.sleep(2); c.pump_off()"` — 水泵响应 2 秒
- [ ] `python main.py` 首次运行，日志中能看到 AI 的 `[AI-OBS]` 观察记录
- [ ] 等 30 分钟，查看日志确认调度器正常触发第 2 次循环
- [ ] 模拟土壤干燥（断开传感器或设置高阻），确认 AI 调用了 `water_plant`
- [ ] `sudo systemctl restart plant-ai` 后，用 `status` 确认服务自动重启

---

## 常见问题 FAQ

| 问题 | 解决方案 |
|------|----------|
| DHT22 读取报 `RuntimeError` | DHT22 偶尔失败属正常，代码已处理返回 None，可增加重试 |
| I2C `No such device` | 检查 `sudo raspi-config` 是否启用 I2C，检查接线 |
| 继电器动作但设备不响应 | 检查继电器 COM/NO/NC 接线，确认是否用了正确触点 |
| API 调用报错 `AuthenticationError` | 检查 `.env` 文件中的 Key 是否正确 |
| 内存占用增长 | 短期记忆已用 deque 限容，长期摘要固定长度，不会无限增长 |

---

## 扩展方向（可选）

- **摄像头视觉**：树莓派 Camera Module + Claude Vision，让 AI 能"看到"植物状态
- **Web 仪表板**：用 Flask 或 FastAPI 提供简单的 HTTP 接口查看实时数据
- **Telegram 通知**：AI 发现异常时主动推送消息
- **数据可视化**：将传感器数据写入 SQLite，用 Grafana 展示趋势图
