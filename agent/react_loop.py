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
