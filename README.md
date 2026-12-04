# Quantum Paper Lab · AI × 量子计算知识库

按研究问题查论文，沿同一条目找到原文、阅读笔记、仿真源码和指标。

| 我想找什么 | 从哪里开始 |
| --- | --- |
| 某一方向有哪些论文，用了哪些方法？ | [AI × 量子计算逐篇书目](research/quantum-paper-lab/docs/AI_QUANTUM_PAPERS.md)收录 101 篇，其中 73 篇直接研究交叉问题，28 篇提供基线、平台或相邻研究背景。 |
| 哪些工作有代码、做到哪一步？ | [36 篇论文的实现登记](research/quantum-paper-lab/PAPERS.md)区分作者实现、仿真复现、基线和局部对照。[五个方向的源码](research/quantum-paper-lab/directions)与[实验入口](research/quantum-paper-lab/catalog/experiments.json)可直接浏览。 |
| 某个结果用的是什么指标和预算？ | [运行索引](research/quantum-paper-lab/catalog/runs.json)中的路径相对于研究目录。每条记录可追到指标文件和对应研究报告。 |
| AI 怎么按主题检索？ | [Agent 指南](research/quantum-paper-lab/docs/AGENT_GUIDE.md)解释主题别名、稳定 ID、文档与实验之间的关联。[机器可读索引](research/quantum-paper-lab/catalog/knowledge.json)支持按任务查询。 |
| 腔量子电动力学与量子网络从哪里读起？ | [Kimble 书目](research/quantum-paper-lab/docs/KIMBLE_BIBLIOGRAPHY.md)与[阅读索引](research/quantum-paper-lab/docs/KIMBLE_READING_INDEX.md)分别列出版记录和已有笔记。[Kimble 全文清单](research/quantum-paper-lab/references/kimble/FULLTEXT_STATUS.md)可按中文主题词找到馆藏主文。 |

## 查找和运行

从仓库根目录运行以下命令，可列出登记的实验入口。

```sh
cd research/quantum-paper-lab
python3 scripts/run_experiment.py --list
```

例如，查找直接研究神经解码的论文及其收录理由：

```sh
jq -r '.topics[] | select(.id=="ai-quantum-papers") | .relations[] | select(.task_ids | index("neural-decoding")) | [.id,.reason] | @tsv' catalog/knowledge.json
```

## 公开范围

此版本收录整理后的书目、阅读笔记、原创分析、仿真适配代码、测试、已登记运行的指标和第三方许可说明。历史报告中提及的本地模型、原始日志、论文全文和实验数据，可用性见各条目的原始出处。需要外部依赖的实验请按对应方向的 README 和 THIRD_PARTY.md 取得指定版本。运行记录里的机器路径已改为相对位置或通用占位符。
