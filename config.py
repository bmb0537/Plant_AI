import os
from dotenv import load_dotenv
load_dotenv()

# ---- Claude API ----
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
CLAUDE_MODEL = "claude-sonnet-4-6"   # 或 claude-opus-4-6（更强但贵）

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
