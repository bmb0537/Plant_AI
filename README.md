# Plant AI — Claude 驱动的番茄守护者

> 仿 Martin DeVido (@d33v33d0) 实验，用树莓派 + Claude API 实现 7×24 小时全自动植物监控与控制系统。

---

## 目录

- [项目简介](#项目简介)
- [系统架构](#系统架构)
- [硬件要求](#硬件要求)
- [快速开始](#快速开始)
- [目录结构](#目录结构)
- [配置说明](#配置说明)
- [运行与部署](#运行与部署)
- [测试](#测试)
- [扩展方向](#扩展方向)

---

## 项目简介

Plant AI 是一套运行在树莓派上的智能植物养护系统：

- **传感器采集**：每 15 分钟自动读取温度、湿度、土壤湿度、光照强度
- **AI 决策**：调用 Claude API（工具调用模式），AI 自主判断是否需要浇水、补光、通风
- **双层记忆**：短期保留最近 20 条原始数据 + 长期压缩摘要，支持无限期运行
- **自动执行**：通过继电器控制水泵、LED 补光灯、风扇
- **开机自启**：systemd 服务管理，断电重启后自动恢复

---

## 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                        树莓派 4B                             │
│                                                             │
│  APScheduler (每15分钟)                                      │
│       │                                                     │
│       ▼                                                     │
│  PlantAgent.run_once()                                      │
│       │                                                     │
│       ▼                                                     │
│  MemoryManager.build_context()  ←─ 短期记录 + 长期摘要        │
│       │                                                     │
│       ▼                                                     │
│  Claude API (claude-sonnet-4-6)                             │
│  ┌─────────────────────────────┐                           │
│  │  ReAct Loop (最多10轮)       │                           │
│  │  AI → 工具调用 → 结果反馈    │                           │
│  └─────────────────────────────┘                           │
│       │                                                     │
│       ▼                                                     │
│  ToolExecutor                                               │
│  ├── read_sensors   → SensorHub    → DHT22/BH1750/土壤      │
│  ├── water_plant    → ActuatorCtrl → 继电器 → 水泵           │
│  ├── turn_on/off_led              → 继电器 → LED灯           │
│  ├── turn_on/off_fan              → 继电器 → 风扇            │
│  └── log_observation              → 日志文件                 │
└─────────────────────────────────────────────────────────────┘
```

### 双层记忆设计

```
每次循环产生一条记录
      │
      ├──▶ short_term (deque, maxlen=20)
      │     最近20条完整数据，每次都传给 Claude
      │
      └──▶ _pending_for_summary
            积累10条后，触发 Claude 压缩为长期摘要
            └──▶ long_term_summary (文本，固定大小)
```

---

## 硬件要求

详见 [docs/hardware-procurement.md](docs/hardware-procurement.md)

### GPIO 接线速查

```
树莓派 GPIO（BCM 编号）分配：
┌────────────────────────────────────────┐
│ GPIO 4  → DHT22 DATA（4.7kΩ 上拉至3.3V）│
│ GPIO 2  → BH1750 SDA（I2C，板载上拉）   │
│ GPIO 3  → BH1750 SCL（I2C，板载上拉）   │
│ GPIO 17 → 土壤传感器 DO                 │
│ GPIO 21 → 继电器1（水泵）LOW=触发        │
│ GPIO 20 → 继电器2（LED补光灯）LOW=触发   │
│ GPIO 16 → 继电器3（风扇）LOW=触发        │
│ 3.3V   → 传感器 VCC                    │
│ GND    → 传感器/继电器 GND              │
└────────────────────────────────────────┘
```

---

## 快速开始

### 1. 克隆代码（在树莓派上）

```bash
git clone <your-repo-url> ~/plant-ai
cd ~/plant-ai
```

### 2. 安装依赖

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. 配置 API Key

```bash
cp .env.example .env
# 编辑 .env，填入你的 Claude API Key
nano .env
```

`.env` 内容：
```
ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxxxxxx
```

### 4. 启用 I2C（BH1750 需要）

```bash
sudo raspi-config
# Interface Options → I2C → Enable
sudo reboot
```

### 5. 手动运行测试

```bash
source venv/bin/activate
python3 main.py
# 观察日志输出，Ctrl+C 停止
```

### 6. 部署为系统服务（开机自启）

```bash
sudo cp plant-ai.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable plant-ai
sudo systemctl start plant-ai
sudo systemctl status plant-ai
```

---

## 目录结构

```
plant-ai/
├── config.py              # 全局配置（GPIO PIN、AI模型、调度间隔等）
├── logger.py              # 统一日志初始化
├── main.py                # 程序入口，APScheduler 调度
├── requirements.txt       # Python 依赖
├── plant-ai.service       # systemd 服务描述文件
├── .env                   # API Key（不提交到 git）
├── .gitignore
│
├── hardware/
│   ├── sensors.py         # SensorHub：DHT22 + BH1750 + 土壤传感器
│   └── actuators.py       # ActuatorController：水泵 + LED + 风扇
│
├── agent/
│   ├── tools.py           # Claude 工具 schema 定义 + ToolExecutor
│   ├── memory.py          # MemoryManager：双层记忆管理
│   └── react_loop.py      # PlantAgent：ReAct 循环 + 记忆压缩
│
├── tests/
│   ├── test_sensors.py    # 传感器驱动单元测试（mock GPIO）
│   ├── test_actuators.py  # 执行器驱动单元测试
│   ├── test_memory.py     # 记忆管理单元测试
│   └── test_agent.py      # 工具执行器单元测试
│
├── logs/                  # 运行日志（自动创建）
└── docs/
    ├── hardware-procurement.md   # 完整采购清单
    └── implementation-plan.md   # 实施计划（TDD步骤）
```

---

## 配置说明

编辑 `config.py`：

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `CLAUDE_MODEL` | `claude-sonnet-4-6` | 使用的 Claude 模型，可换 `claude-opus-4-6` |
| `CHECK_INTERVAL_MINUTES` | `15` | 采集+决策间隔（分钟） |
| `MAX_WATER_SECONDS` | `10` | 单次浇水上限（秒），防溢水 |
| `SHORT_TERM_CAPACITY` | `20` | 短期记忆保留条数 |
| `LONG_TERM_SUMMARY_INTERVAL` | `10` | 每N条触发一次长期摘要压缩 |
| `SENSOR_PINS['soil_do']` | `17` | 土壤传感器 DO 的 GPIO BCM 编号 |
| `ACTUATOR_PINS['pump']` | `21` | 水泵继电器的 GPIO BCM 编号 |

---

## 运行与部署

### 查看实时日志

```bash
tail -f logs/plant-ai.log
```

### 服务管理

```bash
sudo systemctl status plant-ai     # 查看状态
sudo systemctl restart plant-ai    # 重启
sudo systemctl stop plant-ai       # 停止
sudo journalctl -u plant-ai -f     # 查看 systemd 日志
```

### API 费用估算

- 模型：`claude-sonnet-4-6`
- 每次循环约消耗：~800 input tokens + ~300 output tokens
- 每天循环次数：96次（每15分钟一次）
- **每天约消耗：76,800 input + 28,800 output tokens**
- 按 Sonnet 定价（$3/MTok in，$15/MTok out）：约 **$0.66/天**

> 如需节省费用，可将 `CHECK_INTERVAL_MINUTES` 调大为 30，费用减半。

---

## 测试

```bash
# 运行不依赖硬件的测试（记忆、工具）
python3 -m pytest tests/test_memory.py tests/test_agent.py -v

# 在树莓派上运行全部测试
python3 -m pytest tests/ -v
```

---

## 扩展方向

| 功能 | 难度 | 说明 |
|------|------|------|
| 摄像头视觉 | 中 | Pi Camera + Claude Vision，AI 能"看到"植物 |
| Web 仪表板 | 低 | Flask/FastAPI 实时展示传感器数据 |
| Telegram 通知 | 低 | AI 检测到异常时推送消息 |
| 数据可视化 | 中 | SQLite + Grafana 展示历史趋势 |
| 多植物支持 | 中 | 多组传感器+继电器，AI 统一管理 |
| CO₂ 传感器 | 低 | MH-Z19B，补充环境数据提升决策质量 |
