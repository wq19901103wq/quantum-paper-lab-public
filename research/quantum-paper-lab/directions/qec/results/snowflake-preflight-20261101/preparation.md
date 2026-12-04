# Snowflake 运行准备

2026-11-01，复用 arXiv:2406.01701v3 与 localuf daf81a10ed5d201c0bcaf6a1d5cdc6563a06b96c。公开 GitHub/arXiv 获取成功；搜索服务调用失败后直接读取一手来源。论文缓存位于外层 tmp/deep-reading/streaming-decoding/；作者 checkout 在 .upstream/localuf。

依赖环境 .venv-snowflake 单独建立，Python 3.11.15。首次安装于本地 10:17 左右启动，构建 localuf 成功后继续等待依赖下载；这部分不算解码时间。精确前置检索人工时间未记录，不补算。预备过程未训练、未修改作者算法或既有环境。

安装命令：uv pip install --python .venv-snowflake/bin/python .upstream/localuf pytest pytest-mock

作者集成测试范围：Frugal、Forward、Snowflake 三个 test_*_integration.py 文件。后续实际输出保存在本目录 author-tests.log。正式预算须在 pilot 后写入 SNOWFLAKE_PROTOCOL.md。

安装已完成：uv 输出 Prepared 45 packages in 11m 59s，Installed 58 packages in 261ms；完整前置墙钟未精确计时，不能把准备阶段记成解码耗时。慢下载期间另用离线 compile 生成 cached-requirements.txt，但未据此另装或切换版本；实际环境仍由原安装命令完成。compile 首次受缓存目录访问限制，获准后成功。

## 完成记录

2026-11-01 追加：上述三个作者集成测试文件共 **22 passed、1 warning**（未知 `asyncio_mode` 配置），pytest 报告 8.84 秒，外层命令 37.0475 秒；输出见 author-tests.log（公开版未附）。先导运行每流 100 组，仅估计成本，未并入正式统计，见[先导运行](../snowflake-pilot-20261101/run.json)。

正式预算在运行前写入 [SNOWFLAKE_PROTOCOL.md](../../SNOWFLAKE_PROTOCOL.md)，随后完成 12 条流和独立短轨迹，未按结果挑种子。正式模拟 202.195 秒，完整命令 226.947 秒；[指标](../snowflake-stream-20261101/metrics.json)、[实际环境和命令](../snowflake-stream-20261101/run.json)、[结果与限制](../../SNOWFLAKE_COMPARISON.md)均已保存。已跟踪作者源码保持原固定提交，原 `.venv` 未替换。
