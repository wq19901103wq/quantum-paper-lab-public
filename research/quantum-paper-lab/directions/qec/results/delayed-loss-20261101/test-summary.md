# 晚到丢失模拟测试摘要

2026-11-01，从本会话已完成的工具输出整理；这是摘要，不是原始 pytest 日志。本次整理没有再次运行测试。

工作目录为纠错方向，命令为：

```sh
.deps/loss-env/bin/python -X faulthandler -m pytest tests/test_delayed_loss.py -q -o faulthandler_timeout=30
```

已完成的两次相同测试分别返回 `6 passed in 162.57s`（执行会话 91781）和 `6 passed in 115.14s`（执行会话 54112）。覆盖三种隐藏历史的 Clifft 与条件 Stim 联合分布、丢失时间/未来 detector 的边缘化、未来信息不可提前使用、提交截止与已提交值保持。

两项环境警告保留：外层 pytest 配置的 `asyncio_mode` 未识别；外层 `.pytest_cache` 无写权限。它们没有导致这六项测试失败。测试文件见 [test_delayed_loss.py](../../tests/test_delayed_loss.py)。
