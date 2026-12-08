"""Validate recorded integrations and render the paper and direction indexes."""
import argparse
import hashlib
import json
import os
from collections import defaultdict
from pathlib import Path

from catalog_io import ROOT, NAMES, KINDS, STATUSES, BIBLIOGRAPHY_TOPICS, load_catalog
from find_papers import anchor, bibliography_records

READING_SCOPES = {
    "abstract-only": "仅摘要",
    "fulltext-excerpts": "正文摘录",
    "fulltext": "全文",
    "fulltext-preprint": "预印本全文",
    "fulltext-and-supplement": "全文与补充材料",
}


def bibliography(papers):
    knowledge = json.loads((ROOT / "catalog/knowledge.json").read_text())
    topics = {t["id"]: t for t in knowledge["topics"]}
    docs = {d["id"]: d for d in knowledge["documents"]}
    entities = {"papers": {p["id"]: p for p in papers},
                "sources": {s["id"]: s for s in knowledge["sources"]}}
    direct, context = [topics[key]["relations"] for key in BIBLIOGRAPHY_TOPICS]
    qml_count = sum(row["task_ids"][0] == "quantum-machine-learning" for row in direct)
    tracked_count = sum(row["catalog"] == "papers" for row in direct + context)
    records = {(r["catalog"], r["id"]): r for r in bibliography_records(knowledge, papers)}
    lines = ["# AI × 量子计算逐篇书目", "",
             f"本专题共 {len(direct) + len(context)} 篇。其中 {len(direct)} 篇直接研究 AI 与量子计算的交叉问题，"
             f"包括 {len(direct) - qml_count} 篇用 AI 研究量子问题、{qml_count} 篇研究量子机器学习。其余 {len(context)} 篇提供传统算法、实验平台或相邻研究的参照。"
             f"本专题中有 {tracked_count} 篇进入[实现登记表](../PAPERS.md)，可查代码和运行进展。", "",
             "按研究任务浏览，每篇列出方法、原文和阅读范围。有本地解读或实现对照时，可从条目直接打开。", "",
             "## 按问题找材料", "",
             "用自己的问法查整份书目。从研究目录运行下面的命令，会返回包含出处和阅读范围的 JSON。", "",
             "```sh", "python3 scripts/find_papers.py '中性原子图 2d 的错误率用哪个脚本重算？'", "```", "",
             "![从中文问题定位论文，再沿图表、实现或运行记录查找回答材料。](assets/knowledge-retrieval-path.svg)", "",
             "### 一次提问读多篇论文", "",
             "同一个问题可能需要几种实验来回答。每组按阅读顺序列出论文，末栏链接到原图表及解释结果所需的方法段。AI 作答时可用 [`--for-answer` 合并原问与补查材料](AGENT_GUIDE.md#从检索到作答)。", ""]
    for question in knowledge["paper_questions"]:
        lines += [f"#### {question['question']}", ""]
        if doc_id := question.get("document_id"):
            doc = docs[doc_id]
            lines += [f"[阅读完整对照](../{doc['path']})", ""]
        if diagram := question.get("diagram"):
            lines += [f"![{diagram['alt']}]({diagram['path']})", ""]
        if question.get("show_citations"):
            nodes = {(m["catalog"], m["id"]): f"p{i}" for i, m in enumerate(question["members"])}
            lines += ["箭头从引用方指向被引用的论文。", "", "```mermaid", "flowchart TD"]
            for m in question["members"]:
                n = nodes[m["catalog"], m["id"]]
                lines.append(f'    {n}["{m["label"]}"]')
            for key, n in nodes.items():
                for ref in records[key].get("citations", []):
                    dest = nodes.get(("sources", ref["source_id"])) or nodes.get(("papers", ref.get("paper_id")))
                    if dest and ref.get("reason"):
                        lines.append(f'    {n} -->|"{ref["reason"]}"| {dest}')
            lines += ["```", ""]
        lines += ["| 先读哪篇 | 这篇能回答什么 | 原文位置 |", "| --- | --- | --- |"]
        for member in question["members"]:
            record = records[member["catalog"], member["id"]]
            locations = [member, *member.get("also_read", [])]
            links = " · ".join(f"[{item['locator']}]({item['url']})" for item in locations)
            lines.append(f"| [{member['label']}]({record['url']}) | {member['contribution']} | {links} |")
        lines.append("")
    lines += ["### 按单篇论文找图表和运行", "",
             "点章节看比较条件，点脚本或指标看对应运行。末列留空的问题可直接从阅读材料回答。",
             "更多任务与题名见下方分组。[Agent 查询说明](AGENT_GUIDE.md#找-ai-与量子计算论文)", "",
             "| 想回答的问题 | 先读哪里 | 对应的本地运行 |", "| --- | --- | --- |"]
    for record in records.values():
        answer = record.get("question_route")
        if not answer:
            continue
        if "path" in answer:
            source = f"[原文图表]({answer['reading_url']})" if "reading_url" in answer else f"[原文]({record['url']})"
            reading = f"[{answer['section']}](../{answer['path']}) · {source}"
        else:
            scope = READING_SCOPES.get(record["reading_scope"], record["reading_scope"]).rstrip("。")
            if "reading_url" in answer:
                reading = f"[打开原文图表]({answer['reading_url']}) · {scope}"
            else:
                reading = f"[原文]({record['url']}) · {scope}"
        run_links = []
        if run := answer.get("run"):
            run_links.append(f"[{run['title']}](../{run['metrics_path']})")
            if run.get("script"):
                run_links.append(f"[脚本](../{run['script']})")
            if run.get("run_path"):
                run_links.append(f"[运行记录](../{run['run_path']})")
        lines.append(f"| {answer['question']} | {reading} | {' · '.join(run_links)} |")
    lines.append("")
    seeds = [r for r in records.values() if r.get("citations")]
    if seeds:
        lines += ["## 沿参考文献找论文", "",
                  "左栏是查找的起点。点击右栏的参考文献编号可查看引用所在页，点击作者或题名可打开被引论文。", "",
                  "| 从哪篇论文出发 | 它引用了哪些已收录论文 |", "| --- | --- |"]
        for seed in seeds:
            links = []
            for citation in seed["citations"]:
                source = entities["sources"][citation["source_id"]]
                number = citation["locator"].split("参考文献 ")[-1].strip("[]")
                author = next(iter(source.get("authors", [])), source["title"])
                link = f"[〔{number}〕]({citation['citation_url']}) [{author}]({source.get('reading_url') or source['url']})"
                if "reason" in citation:
                    link += f"（{citation['reason']}，见[{citation['evidence_locator']}]({citation['evidence_url']})）"
                links.append(link)
            lines.append(f"| [{seed['title']}]({seed['url']}) | {' · '.join(links)} |")
        lines.append("")
    seen = set()
    for group in BIBLIOGRAPHY_TOPICS:
        topic = topics[group]
        lines += [f"## {topic['aliases'][0]}（{len(topic['relations'])} 篇）", ""]
        by_task = defaultdict(list)
        for rel in topic["relations"]:
            key = (rel["catalog"], rel["id"])
            if key in seen or not rel["reason"].strip() or not rel["task_ids"]:
                raise ValueError(f"Duplicate or incomplete bibliography entry: {key}")
            seen.add(key)
            row = entities[rel["catalog"]][rel["id"]]
            task_names = [topics[t]["aliases"][0] for t in rel["task_ids"]]
            links = []
            if rel["catalog"] == "papers":
                url, scope = row["paper_url"], READING_SCOPES[row["reading_scope"]]
                links.append(f"[实现登记](../directions/{row['direction']}/PAPERS.md#{anchor(row['title'])})")
            else:
                url, scope = row["url"], row["read_scope"].rstrip("。")
            if not url.startswith(("https://", "http://")):
                raise ValueError(f"Missing publication URL: {key}")
            if preprint := rel.get("preprint"):
                links.append(f"早期预印本 · [{preprint['title']}]({preprint['url']})")
            for doc_id in dict.fromkeys(row.get("document_ids", [])[:1] + rel.get("document_ids", [])):
                doc = docs[doc_id]
                dest = ROOT / doc["path"]
                if not dest.is_file():
                    raise ValueError(f"Missing bibliography document: {dest}")
                links.append(f"[{doc['title']}]({os.path.relpath(dest, ROOT / 'docs')})")
            for source_id in row.get("related_source_ids", []):
                source = entities["sources"][source_id]
                if source["kind"] == "author-code":
                    links.append(f"[作者代码 · {source['title']}]({source['url']})")
            for seed in records[key].get("cited_by", []):
                locator = seed["locator"].replace("[", "〔").replace("]", "〕")
                links.append(f"引用出处：[《{seed['title']}》{locator}]({seed['citation_url']})")
                if "reason" in seed:
                    links[-1] += f"（{seed['reason']}，见[{seed['evidence_locator']}]({seed['evidence_url']})）"
            info = [f"材料范围：{scope}", f"`{rel['id']}`", *links]
            if len(task_names) > 1:
                info.append("相关任务：" + "、".join(task_names[1:]))
            by_task[task_names[0]].extend([f"- [{row['title']}]({url})。{rel['reason']}", "  " + " · ".join(info), ""])
        for task, rows in by_task.items():
            section = task if group == BIBLIOGRAPHY_TOPICS[0] else f"{task}的参照文献"
            lines += [f"### {section}", ""]
            if group == BIBLIOGRAPHY_TOPICS[0] and task == topics["quantum-machine-learning"]["aliases"][0]:
                lines += ["![单量子比特分类示意。输入和可调角度控制测得 1 的概率，按阈值给出预测。](assets/quantum-classification.svg)", "",
                          "图中是一个教学算例。训练时可以用带标签的样本调整 θ，预测时固定 θ。"
                          "下列论文还涉及生成、校准、时序与分割，各篇的任务和材料范围见条目。", ""]
            lines.extend(rows)
    return "\n".join(lines)


def documents():
    """读取并校验清单，返回 {Markdown路径: 内容}；总表与五方向文档共用一份状态。"""
    source = ROOT / "catalog/papers.json"
    papers, project_list, run_list = load_catalog()
    projects = {p['id']: p for p in project_list}
    runs = {r['id']: r for r in run_list}
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    index = ["# 逐篇实现清单", "", f"共 {len(papers)} 篇，{len(runs)} 项运行记录（含本地模拟与分析）；完整复现 {sum(p['paper_reproduced'] for p in papers)} 篇。", "",
             "查跨方向的论文、方法和原文，可打开 [AI × 量子计算逐篇书目](docs/AI_QUANTUM_PAPERS.md)。本表按实现登记统计。", "",
             "![从论文任务、作者方法和基线追到方向脚本与实际运行](docs/assets/guide-papers.svg)", "",
             "来源：catalog/papers.json。正文摘录优先于旧筛选备注；候选论文仍为候选。", "",
             "| 方向 | 篇数 | 当前状态 |", "| --- | ---: | --- |"]
    output = {ROOT / "docs/AI_QUANTUM_PAPERS.md": bibliography(papers)}
    for direction, label in NAMES.items():
        selected = [p for p in papers if p["direction"] == direction]
        selected_runs = [r for r in run_list if r['direction'] == direction]
        status = f"{len(selected_runs)} 项运行记录；完整复现 {sum(p['paper_reproduced'] for p in selected)} 篇"
        index.append(f"| [{label}](directions/{direction}/PAPERS.md) | {len(selected)} | {status} |")
        lines = [f"# {label}：逐篇实现状态", "", status + "。共享基线运行不代表论文方法已实现。", "",
                 f"![{label}的论文任务与评测路径](figures/papers.svg)", "",
                 "由总仓库 scripts/render_catalog.py 生成；修改 catalog/papers.json 后重新生成。",
                 f"清单 SHA256：`{digest}`", ""]
        for p in selected:
            lines += [f"## {p['title']}", "", f"[论文]({p['paper_url']}) · `{p['id']}`", "",
                      f"平台：{p['platform']}。材料：{READING_SCOPES[p['reading_scope']]}。"
                      f"收录：{'候选，未升级' if p['collection_status'] != 'reference' else '参考库'}。角色：{p['role']}。", "",
                      f"当前状态：**{STATUSES[p['implementation_status']]}**。{p['implementation_summary']}", "",
                      "运行记录：", ""]
            for eid in p['experiments']:
                run = runs[eid]
                path = Path(run['metrics_path'])
                relative = str(path.relative_to(f'directions/{direction}')) if run['direction'] == direction else '../'+str(path.relative_to('directions'))
                lines.append(f"- [{run['title']}]({relative})：{run['summary']} 限制：{run['limitations']}")
            if not p['experiments']:
                lines.append("- 本条目尚无可报告的算法运行。" if p['implementation_status'] != 'background' else "- 背景条目，不作为单一算法复现任务。")
            lines += ["", "可复用源码：", ""]
            for c in p["code"]:
                project = projects[c["project_id"]]
                lines.append(f"- [{project['name']}]({c['code_url']})（{KINDS[c['relationship']]}；许可：{project['license']}）：{c['reason']}")
            if not p["code"]:
                lines.append("- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。")
            lines += ["", f"可实现部分：{p['reusable_part']}", "", f"缺少的条件：{p['missing_conditions']}", "",
                      f"比较方式与限制：{p['comparison_notes']}", "", "来源与版本：", ""]
            for s in p["sources"]:
                lines.append(f"- [{s['version'] or s['type']}]({s['url']})：{s['location']}")
            lines.append("")
        output[ROOT / f"directions/{direction}/PAPERS.md"] = "\n".join(lines)
    if sum(sum(p["direction"] == d for p in papers) for d in NAMES) != len(papers):
        raise ValueError("Unassigned direction")
    index += ["", "状态分布：", ""]
    for status, label in STATUSES.items():
        index.append(f"- {label}：{sum(p['implementation_status'] == status for p in papers)} 篇。")
    index += ["", "## 运行与分析记录", ""]
    for run in run_list:
        index.append(f"- [{run['title']}]({run['metrics_path']})：{run['summary']} 限制：{run['limitations']}")
    output[ROOT / "PAPERS.md"] = "\n".join(index) + "\n"
    return output


def main():
    """生成逐篇文档；--check 仅比较内容并在过期时退出，不运行任何算法。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for path, content in documents().items():
        if args.check:
            if not path.exists() or path.read_text() != content:
                raise SystemExit(f"Outdated generated file: {path.relative_to(ROOT)}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
    print("Paper catalog and all five direction documents agree.")


if __name__ == "__main__":
    main()
