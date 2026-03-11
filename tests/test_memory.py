from agent.memory import MemoryManager


def test_short_term_capacity():
    mem = MemoryManager(short_term_capacity=3)
    for i in range(5):
        mem.add_record({"reading": i, "action": "none"})
    assert len(mem.short_term) == 3  # 只保留最近 3 条


def test_short_term_keeps_latest():
    mem = MemoryManager(short_term_capacity=3)
    for i in range(5):
        mem.add_record({"reading": i})
    records = list(mem.short_term)
    assert records[0]['reading'] == 2  # 最早保留的是第3条(index=2)
    assert records[-1]['reading'] == 4  # 最新的是第5条


def test_record_count_increments():
    mem = MemoryManager(short_term_capacity=10, summary_interval=3)
    for i in range(3):
        mem.add_record({"reading": i})
    assert mem.record_count == 3


def test_should_compress_triggers():
    mem = MemoryManager(short_term_capacity=10, summary_interval=3)
    mem.add_record({"r": 0})
    assert not mem.should_compress()
    mem.add_record({"r": 1})
    assert not mem.should_compress()
    mem.add_record({"r": 2})
    assert mem.should_compress()


def test_apply_compression_clears_pending():
    mem = MemoryManager(summary_interval=2)
    mem.add_record({"r": 0})
    mem.add_record({"r": 1})
    assert mem.should_compress()
    mem.apply_compression("植物总体健康，已浇水一次。")
    assert not mem.should_compress()
    assert mem.long_term_summary == "植物总体健康，已浇水一次。"


def test_build_context_includes_both_layers():
    mem = MemoryManager()
    mem.add_record({"temperature": 25, "action": "watered"})
    ctx = mem.build_context()
    assert "temperature" in ctx


def test_build_context_with_long_term():
    mem = MemoryManager()
    mem.long_term_summary = "历史摘要内容"
    mem.add_record({"temperature": 22})
    ctx = mem.build_context()
    assert "历史摘要内容" in ctx
    assert "temperature" in ctx


def test_build_context_empty():
    mem = MemoryManager()
    ctx = mem.build_context()
    assert "暂无历史数据" in ctx
