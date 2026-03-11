import json
from collections import deque
from config import SHORT_TERM_CAPACITY, LONG_TERM_SUMMARY_INTERVAL
from logger import logger


class MemoryManager:
    """
    双层记忆：
    - short_term：最近 N 条完整传感器记录（deque，自动淘汰旧数据）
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
