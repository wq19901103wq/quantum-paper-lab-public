"""从 AI × 量子书目按问题、题名或稳定 ID 查找原文、笔记与关联运行。"""
import argparse
from collections import Counter, defaultdict
import json
import math
import re
import unicodedata

from catalog_io import BIBLIOGRAPHY_TOPICS, ROOT, THREAD_TOPICS


def anchor(heading):
    return re.sub(r"[^\w\s-]", "", heading.lower()).replace(" ", "-")


def normalize(value):
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


# 保留 PPO 等英文方法名，中文按相邻两个字匹配。
FILLER = re.compile(r"想了解|想找|请问|为什么|有没有|是不是|怎么|哪个|哪些|怎样|如何|可以|是否|哪里|哪篇|在哪|什么|多少|一个|一种|一篇|文章|论文|代码|脚本|的是|的|吗")
SKIP = set("a an and are as at by can do does for from how in is it of on or paper the to using what which with".split())
# 旧式 arXiv 编号中的学科名属于编号。限定档案名，以免把 records/数字 当成论文号。
LEGACY_ARCHIVE = (r"astro-ph|cond-mat|cs|gr-qc|hep-[a-z]+|math(?:-ph)?|nlin|nucl-[a-z]+|"
                  r"physics|q-bio|quant-ph|alg-geom|ao-sci|atom-ph|chao-dyn|chem-ph|cmp-lg|"
                  r"comp-gas|dg-ga|funct-an|mtrl-th|patt-sol|plasm-ph|q-alg|solv-int|supr-con")
PAPER_ID = re.compile(
    r"10\.\d{4,9}/[a-z0-9._()/:-]+|"
    r"(?<![a-z0-9])(?P<arxiv>\d{4}\.\d{4,5}|"
    f"(?:{LEGACY_ARCHIVE})" r"/\d{7})(?:v\d+)?(?![a-z0-9])"
)

# 每组只放一个概念，原文与问句使用同一份词表。
TERM_VARIANTS = (
    ("3d cnn", "三维卷积", "三维 cnn", "3d 卷积", "3d convolution"),
    ("maximum likelihood", "最大似然", "极大似然", "mle"),
    ("qubit loss", "比特丢失", "比特丢了", "丢失的比特"),
    ("decoder", "decoders", "decode", "decoding", "译码", "解码"),
    ("syndrome", "syndromes", "综合征", "伴随式"),
    ("gpu", "gpus", "显卡", "图形处理器"),
    ("soft xor", "软异或"),
    ("qubit reset", "比特复位", "比特重置", "实时复位"),
    ("quantum reservoir", "quantum reservoirs", "量子储备池", "量子蓄水池", "量子水库", "qrc"),
    ("shared input", "same input", "共享输入", "共用输入", "同一输入", "相同输入"),
    ("gaussian process", "gaussian processes", "高斯过程", "gp"),
    ("slm", "spatial light modulator", "空间光调制器"),
    ("assignment", "assignments", "指派", "分配目标", "分配问题"),
    ("travel distance", "moving distance", "移动距离", "搬运距离"),
    ("hologram", "holograms", "holography", "全息"),
    ("calibration", "calibrate", "recalibration", "校准", "重校"),
    ("autonomous", "autonomously", "agent-based", "智能体", "自主"),
    ("condensate", "condensates", "condensation", "凝聚体", "玻色凝聚", "玻色–爱因斯坦凝聚"),
    ("parallel moves", "parallel assembly", "parallelisms", "并行搬运", "并行移动", "并行原子"),
    ("low light", "low photon", "low-light imaging", "低光子", "弱光", "光子少", "光子很少"),
)


def variant_pattern(form):
    """生成可紧贴中文、能区分完整英文词的术语匹配式。"""
    # 缩写可以紧贴中文，但 GP 不能匹配 GPX。
    left = r"(?<![a-z0-9])" if form[0].isascii() else ""
    right = r"(?![a-z0-9])" if form[-1].isascii() else ""
    return left + re.escape(form).replace(r"\ ", r"[\s‐‑–-]*") + right


VARIANT_PATTERNS = {
    "@" + forms[0]: re.compile("|".join(variant_pattern(form) for form in forms))
    for forms in TERM_VARIANTS
}

# 口语动作需要实验对象限定。例如“少走路”在原子重排里指搬运距离。
ATOM_ARRAY = re.compile(r"原子|光镊|格点|晶格|tweezer|atom\b|atoms\b")
CONTEXTUAL_TERMS = (
    (ATOM_ARRAY, "@assignment", re.compile(r"目标格子|目标格点")),
    (ATOM_ARRAY, "@travel distance", re.compile(r"少走路|走多远|路程")),
    (ATOM_ARRAY, "@parallel moves", re.compile(r"同时搬|一起搬|一起走|同时移动")),
    (re.compile(r"光点|光斑|光阱|调制器|光镊|slm\b"), "@hologram", re.compile(r"相位图案|相位图|phase patterns?\b")),
    (re.compile(r"量子|比特|冷原子|光阱|qubits?\b"), "@autonomous", re.compile(r"电脑自己|机器自己")),
)


def tokens(value, *, query=False):
    """书目保留原词以便部分匹配。问句里同一术语只计一次。"""
    value = normalize(value)
    context_text = value
    result = set()
    for context, term, pattern in CONTEXTUAL_TERMS:
        if context.search(context_text) and pattern.search(value):
            result.add(term)
            if query:
                value = pattern.sub(" ", value)
    for term, pattern in VARIANT_PATTERNS.items():
        if pattern.search(value):
            result.add(term)
            if query:
                value = pattern.sub(" ", value)
    for word in re.findall(r"[a-z0-9]+|[\u3400-\u9fff]+", FILLER.sub(" ", value)):
        if word.isascii():
            result.add(word)
        elif len(word) > 1:
            result.update(word[i:i + 2] for i in range(len(word) - 1))
    return result - SKIP


def catalog(name):
    return json.loads((ROOT / f"catalog/{name}.json").read_text())


def by_id(rows):
    return {row["id"]: row for row in rows}


def run_material(run, experiments):
    """从指定运行取出指标文件、运行记录及已登记的脚本入口。"""
    result = {k: run[k] for k in ("id", "title", "metrics_path", "run_path")}
    experiment = experiments.get(run["id"])
    if experiment:
        result["script"] = f"directions/{experiment['direction']}/{experiment['script']}"
    elif run.get("script_path"):
        result["script"] = run["script_path"]
    return result


def bibliography_records(knowledge, papers):
    """按书目 ID 连接来源、解读和运行，给有明确出处的问题附上具体章节。"""
    topics = by_id(knowledge["topics"])
    docs = by_id(knowledge["documents"])
    sources = by_id(knowledge["sources"])
    entities = {"papers": by_id(papers), "sources": sources}
    runs = by_id(catalog("runs")["runs"])
    experiments = by_id(catalog("experiments")["experiments"])
    references = defaultdict(list)
    cited_by = defaultdict(list)
    for group in BIBLIOGRAPHY_TOPICS + THREAD_TOPICS:
        for relation in topics[group]["relations"]:
            seed = relation["catalog"], relation["id"]
            for citation in relation.get("citations", []):
                target = sources[citation["source_id"]]
                location = dict(locator=citation["locator"], citation_url=citation["url"])
                if "reason" in citation:
                    location.update({k: citation[k] for k in ("reason", "evidence_locator", "evidence_url")})
                reference = dict(source_id=target["id"], title=target["title"], url=target["url"], **location)
                references[seed].append(reference)
                origin = dict(catalog=seed[0], id=seed[1], title=entities[seed[0]][seed[1]]["title"], **location)
                cited_by["sources", target["id"]].append(origin)
                if paper_id := target.get("paper_id"):
                    reference["paper_id"] = paper_id
                    cited_by["papers", paper_id].append(origin)
    results = {}
    for group in BIBLIOGRAPHY_TOPICS + THREAD_TOPICS:
        for relation in topics[group]["relations"]:
            namespace, key = relation["catalog"], relation["id"]
            if (namespace, key) in results:
                # 脉络锚点与书目条目重叠时沿用书目登记，避免重复记录。
                continue
            row = entities[namespace][key]
            doc_ids = dict.fromkeys(relation.get("document_ids", []) + row.get("document_ids", []))
            url = row.get("paper_url") or row["url"]
            record = dict(id=key, catalog=namespace, group=group, title=row["title"], url=url,
                          reading_scope=row.get("reading_scope") or row["read_scope"],
                          reason=relation["reason"], tasks=relation["task_ids"],
                          notes=[docs[d]["path"] for d in doc_ids])
            if row.get("doi"):
                record["doi"] = row["doi"]
            if row.get("reading_url"):
                record["reading_url"] = row["reading_url"]
                if version := row.get("reading_version") or row.get("version"):
                    record["reading_version"] = version
            if row.get("alternate_titles"):
                record["alternate_titles"] = row["alternate_titles"]
            if row.get("authors"):
                record["authors"] = row["authors"]
            if relation.get("preprint"):
                record["preprint"] = relation["preprint"]
            if (namespace, key) in references:
                record["citations"] = references[namespace, key]
            if (namespace, key) in cited_by:
                record["cited_by"] = cited_by[namespace, key]
            if namespace == "papers":
                record["implementation"] = f"directions/{row['direction']}/PAPERS.md#{anchor(row['title'])}"
                record["code"] = [{k: code[k] for k in ("relationship", "code_url", "reason")}
                                  for code in row["code"]]
            if row.get("related_source_ids"):
                record["related_sources"] = [{k: sources[i][k] for k in ("id", "title", "url")}
                                             for i in row["related_source_ids"]]
            route = relation.get("answer")
            if route:
                answer = {"question": route["question"]}
                if "page" in route:
                    answer["reading_url"] = f"{record['reading_url']}#page={route['page']}"
                if "document_id" in route:
                    doc_id = route["document_id"]
                    if doc_id not in doc_ids:
                        raise ValueError(f"{key}: unlinked question document {doc_id}")
                    answer.update(section=route["section"], path=docs[doc_id]["path"] + "#" + anchor(route["section"]))
                if "run_id" in route:
                    if namespace == "papers" and route["run_id"] not in row["experiments"]:
                        raise ValueError(f"{key}: unlinked question run {route['run_id']}")
                    answer["run"] = run_material(runs[route["run_id"]], experiments)
                record["question_route"] = answer
            if namespace == "papers":
                record["related_runs"] = [run_material(runs[i], experiments) for i in row["experiments"]]
            results[namespace, key] = record
    yield from results.values()


def publication_ids(text):
    """取文中的 DOI 和 arXiv 编号，同一预印本的不同版本共享书目 ID。"""
    for match in PAPER_ID.finditer(text):
        key = (match["arxiv"] or match[0]).rstrip(".,")
        if key.endswith(")") and key.count(")") > key.count("("):
            key = key[:-1]
        yield key


def identifiers(record):
    """索引题名、稳定 ID、来源网址及对应的 DOI 和 arXiv 编号。"""
    values = {normalize(record[k]) for k in ("id", "title", "url", "doi") if k in record}
    values.update(normalize(title) for title in record.get("alternate_titles", []))
    if preprint := record.get("preprint"):
        values.update((normalize(preprint["title"]), normalize(preprint["url"])))
    for value in tuple(values):
        values.update(publication_ids(value))
        nature_article = re.fullmatch(r"https?://(?:www\.)?nature\.com/articles/(s\d{5}-[a-z0-9-]+)", value)
        if nature_article:
            values.add("10.1038/" + nature_article[1])
    return values


def alternatives(terms):
    """把同一概念的不同写法合成一个匹配式。"""
    return "|".join(variant_pattern(normalize(term)) for term in terms)


JOIN_GOALS = re.compile(r"和|与|或|以及|还能|也能|同时|能否再|能不能再|[？?；;]|\b(?:and|or|also)\b")
RESTRICT_GOAL = re.compile(r"不问|不关心|不考虑|不用考虑|不讨论|只问|只想|只关心|哪个更|哪种更|\b(?:not|only|rather than|instead of|which is)\b")


THREAD_HEADING = re.compile(r"^##\s+([①-⑨])\s+([^：:]+)(?:[：:]\s*(.+))?$", re.MULTILINE)


def thread_index(knowledge, records):
    """从阅读脉络专题解析九条线：reason 前缀按编号分组，问题取自脉络文档标题。

    锚点与书目条目重叠时沿用书目登记（bibliography_records 已去重）；
    每条线的检索命中只返回该线锚点，不改变普通查询的排序。"""
    topics = by_id(knowledge["topics"])
    thread_topic = topics.get("reading-threads")
    if not thread_topic:
        return []
    groups = defaultdict(list)
    for relation in thread_topic["relations"]:
        match = re.match(r"^([①-⑨])\s*([^：:]+)[：:]\s*", relation["reason"])
        if not match:
            raise ValueError(f"reading-threads 的 reason 缺少编号线名：{relation['id']}")
        if (relation["catalog"], relation["id"]) in records:
            groups[match.group(1)].append(relation)
    document = ROOT / "docs/DEEP_READING_THREADS.md"
    questions = {}
    if document.is_file():
        for match in THREAD_HEADING.finditer(document.read_text()):
            questions[match.group(1)] = match.group(3) or ""
    threads = []
    for number in "①②③④⑤⑥⑦⑧⑨":
        relations = groups.get(number)
        if not relations:
            continue
        name = re.match(r"^([①-⑨])\s*([^：:]+)[：:]", relations[0]["reason"]).group(2)
        threads.append(dict(number=number, name=name, question=questions.get(number, ""),
                            anchors=[records[r["catalog"], r["id"]] for r in relations]))
    return threads


def question_index(knowledge):
    """命中每一列概念才归入一组。论文按阅读顺序排列，点名的作者或平台优先。"""
    docs = by_id(knowledge["documents"])
    for question in knowledge["paper_questions"]:
        group = dict(id=question["id"], question=question["question"],
                     patterns=[alternatives(terms) for terms in question["concepts"]],
                     members=[dict(member, focus=alternatives(member.get("names", [])))
                              for member in question["members"]])
        group["aliases"] = [normalize(a).strip(" ?!。？！") for a in question.get("aliases", [])]
        if doc_id := question.get("document_id"):
            group["path"] = docs[doc_id]["path"]
        yield group


class PaperSearch:
    """为两份交叉书目建立本地查询索引。"""
    def __init__(self):
        knowledge = catalog("knowledge")
        papers = by_id(catalog("papers")["papers"])
        self.records = list(bibliography_records(knowledge, papers.values()))
        topics = by_id(knowledge["topics"])
        self.exact = {}
        self.by_task = {}
        self.single_questions = set()
        records = {(r["catalog"], r["id"]): r for r in self.records}
        self.threads = thread_index(knowledge, records)
        self.question_sets = []
        self.goal_groups = []
        for group in knowledge.get("search_goal_groups", []):
            context = re.compile(alternatives(group["aliases"]))
            goals = {goal: re.compile(alternatives(terms)) for goal, terms in group["goals"].items()}
            self.goal_groups.append((group["context"], context, goals))
        self.passages = defaultdict(list)
        for question in question_index(knowledge):
            hits = []
            for member in question["members"]:
                record = records[member["catalog"], member["id"]]
                match = {k: member[k] for k in ("contribution", "locator", "url")}
                if "also_read" in member:
                    match["also_read"] = member["also_read"]
                match.update(id=question["id"], question=question["question"])
                if "path" in question:
                    match["path"] = question["path"]
                self.passages[record["id"]].append(match)
                hits.append((re.compile(member["focus"]) if member["focus"] else None,
                             dict(record, matched_question=match)))
            names = {question["id"], *question["aliases"]}
            self.question_sets.append((names, [re.compile(p) for p in question["patterns"]], hits))
        self.terms = []
        self.texts = []
        frequency = Counter()
        for record in self.records:
            for key in identifiers(record):
                self.exact.setdefault(key, []).append(record)
            route = record.get("question_route", {})
            if route:
                self.single_questions.add(normalize(route["question"]).strip(" ?!。？！"))
            names = [topics[task]["aliases"][0] for task in record["tasks"]]
            for task in record["tasks"]:
                acronym = "".join(word[0] for word in task.split("-"))
                task_names = {task, task.replace("-", " "), topics[task]["aliases"][0]}
                if any(normalize(alias) == acronym for alias in topics[task]["aliases"]):
                    task_names.add(acronym)
                for name in task_names:
                    self.by_task.setdefault(normalize(name), []).append(record)
            other_titles = list(record.get("alternate_titles", []))
            if preprint := record.get("preprint"):
                other_titles.append(preprint["title"])
            fields = [(1, " ".join(record["tasks"] + names)),
                      (1, " ".join(other_titles)),
                      (2, record["title"] + " " + record["reason"]),
                      (2, route.get("question", "") + " " + route.get("section", ""))]
            fields.extend((1, p["contribution"]) for p in self.passages[record["id"]])
            if record["catalog"] == "papers":
                paper = papers[record["id"]]
                fields.append((1, paper["platform"]))
                fields.extend((1, source["location"]) for source in paper["sources"] if source.get("location"))
                fields.append((1, paper["comparison_notes"]))
            if record["catalog"] == "sources" and (record.get("reading_url") or record["notes"]):
                fields.append((1, record["reading_scope"]))
            if authors := record.get("authors"):
                # 缩写名的单字母也常见于图号和公式，只索引较完整的名字。
                fields.append((1, re.sub(r"\b[^\W\d_]\b", " ", " ".join(authors))))
            self.texts.append(normalize(" ".join(field for _, field in fields)))
            weights = {}
            for weight, field in fields:
                for term in tokens(field):
                    weights[term] = max(weight, weights.get(term, 0))
            frequency.update(weights.keys())
            self.terms.append(weights)
        self.idf = {t: math.log1p(len(self.records) / count) for t, count in frequency.items()}

    def matching_threads(self, query):
        """按书目或转述命中某条脉络线，返回对应线索锚点。

        编号或完整线名总是可信；线名核心词只有在查询接近该线
        （或本身就是核心词）时才命中，避免长提问顺带说到主题
        就被拽进某条线。"""
        raw_query = query
        query = normalize(query)
        hits = []
        for thread in self.threads:
            if thread["number"] in raw_query:
                hits.append(thread)
                continue
            name = normalize(thread["name"])
            core = name.rstrip("线链")
            if name in query or core in query:
                if len(query) <= len(name) + 6 or len(core) + 6 >= len(query):
                    hits.append(thread)
            elif 1 < len(query) <= len(core) + 6 and query in core:
                hits.append(thread)
        return hits

    def find(self, query, limit=None, *, for_answer=False):
        """先查题名、任务、编号和已知专题。普通提问按需拆分研究目标，再返回相关论文。"""
        raw_query = query
        query = normalize(query)
        search_limit = 3 if limit is None else limit
        if query in self.exact:
            return self.exact[query][:search_limit]
        if query in self.by_task:
            return self.by_task[query][:search_limit]
        ids = list(publication_ids(query))
        if ids:
            matches = {r["id"]: r for key in ids for r in self.exact.get(key, [])}
            return list(matches.values())[:search_limit]
        question_text = query.strip(" ?!。？！")
        if question_text not in self.single_questions:
            for names, patterns, hits in self.question_sets:
                if question_text in names or all(pattern.search(query) for pattern in patterns):
                    ordered = sorted(hits, key=lambda hit: not (hit[0] and hit[0].search(query)))
                    return [record for _, record in ordered[:limit]]
            anchors = [row for thread in self.matching_threads(raw_query) for row in thread["anchors"]]
            if anchors:
                return anchors[:limit]
            combined = self.find_goals(query, search_limit, for_answer=for_answer)
            if combined:
                return combined
        return self.rank(query)[:search_limit]

    def find_goals(self, query, limit, *, for_answer=False):
        """分别检索同一对象的多个目标。作答时保留各目标前几篇的并集。"""
        scenes = [group for group in self.goal_groups if group[1].search(query)]
        if len(scenes) != 1 or RESTRICT_GOAL.search(query):
            return []
        scene, context, goal_patterns = scenes[0]
        goals = sorted((match.start(), match.end(), goal) for goal, pattern in goal_patterns.items()
                       if (match := pattern.search(query)))
        if len(goals) < 2 or not all(JOIN_GOALS.search(query[left[1]:right[0]])
                                     for left, right in zip(goals, goals[1:])):
            return []
        # 书目有时也写了它引用谁。用研究本身的描述限定对象，避免把参考文献当命中。
        scope = {r["id"] for r in self.records if context.search(normalize(
            " ".join([r["title"], r["reason"], r.get("question_route", {}).get("question", "")])))}
        hits = {}
        queues = []
        for _, _, goal in goals:
            subquery = f"{scene} {goal}"
            ranked = []
            for row in self.rank(subquery, scope):
                key = row["id"]
                passages = self.passages.get(key, ())
                relevant = next((p for p in passages if goal_patterns[goal].search(normalize(p["contribution"]))), None)
                content = " ".join([row["title"], row["reason"], row["reading_scope"],
                                    row.get("question_route", {}).get("question", "")])
                if not relevant and not goal_patterns[goal].search(normalize(content)):
                    continue
                detail = {"query": subquery}
                if relevant:
                    detail.update({k: relevant[k] for k in ("contribution", "locator", "url")})
                    if "also_read" in relevant:
                        detail["also_read"] = relevant["also_read"]
                ranked.append((relevant is None, row, detail))
            if not ranked:
                return []
            ranked.sort(key=lambda item: item[0])
            if for_answer:
                ranked = ranked[:limit]
            for _, row, detail in ranked:
                result = hits.setdefault(row["id"], dict(row, retrieval_goals=[]))
                result["retrieval_goals"].append(detail)
            # 明确写有本目标的贡献和出处时优先，同等条件沿用词法顺序。
            queues.append([row["id"] for _, row, _ in ranked])
        # 各目标的首篇先占一位，再优先保留原问也找得到的相关论文。
        order = [queue[0] for queue in queues]
        order.extend(row["id"] for row in self.rank(query) if row["id"] in hits)
        order.extend(key for queue in queues for key in queue)
        results = [hits[key] for key in dict.fromkeys(order)]
        return results if for_answer else results[:limit]

    def answer_materials(self, query, followups=(), limit=None):
        """保留原问和各次补查的候选，逐篇带上研究目标和原图出处。"""
        papers = {}
        queries = list(dict.fromkeys([query, *followups]))
        for term in queries:
            for row in self.find(term, limit, for_answer=True):
                key = row["id"]
                if key not in papers:
                    entry = {k: row[k] for k in ("id", "title", "url", "reading_url", "reading_version",
                                                   "reading_scope", "question_route") if k in row}
                    entry.update(found_by=[], passages=[])
                    papers[key] = entry
                entry = papers[key]
                goals = row.get("retrieval_goals", [])
                for origin in [term, *(g["query"] for g in goals)]:
                    if origin not in entry["found_by"]:
                        entry["found_by"].append(origin)
                passages = [g for g in goals if "locator" in g]
                if match := row.get("matched_question"):
                    passages.append(match)
                for passage in passages:
                    if passage not in entry["passages"]:
                        entry["passages"].append(passage)
        for key, entry in papers.items():
            if not entry["passages"] and self.passages.get(key):
                entry["other_indexed_questions"] = self.passages[key]
        return dict(question=query, queries=queries, papers=list(papers.values()), instructions=[
            "按研究问题逐篇判断相关性。每篇确能回答问题的论文，都把它独有的结果或参照写进最终答案，紧跟原图表链接。略过无关项。",
            "passages 给出原问或补查命中的段落，先看是否回答了用户所问的目标。other_indexed_questions 和 question_route 是该论文已整理的其他入口，须回原文确认是否支持本题。没有图表定位时先补查原文。",
            "核对所引版本、页码和图表。读图时核对坐标轴、单位、色标和插图。比较曲线还要查看端点、交叉点，以及结论在哪些条件下成立。读表时核对行、列、分母与对照组。区分作者的新结果、引自前人的结果、训练与测试范围。",
            "概括比较结果前，打开原图逐面板找一次趋势反转：认清指标往哪边更好、基准线两侧或曲线交叉前后各是谁占优。看到反例，就在最终回答给出图号、图例标记、两项读数和共同的比较条件，解释哪种方法在这里占优。读数来自图上时写约数，未标出的参数留作未知。若只能读到正文或图注，先尝试查看原 PDF 图页；若仍看不清，写明能确认的范围，勿补造反例或把贴线、误差条重叠当作确定反转。",
            "原文两处说法冲突时分别链接并说明。读不到或无法判定的地方保留疑问。交稿前逐篇对照实际引用和所链接的图表。"])

    def rank(self, query, scope=None):
        """按问句与书目描述的匹配程度排序，可用论文 ID 集合限定检索范围。"""
        terms = tokens(query, query=True)
        phrases = re.findall(r"[a-z0-9]+(?: [a-z0-9]+)+", query)
        ranked = []
        for record, weights, body in zip(self.records, self.terms, self.texts):
            if scope is not None and record["id"] not in scope:
                continue
            common = terms.intersection(weights)
            if not common:
                continue
            # 长问句只碰巧匹配一个双字或显卡这样的通用设备时，略过该结果。
            # 单个完整方法名仍可找到材料，例如“想找专门讲 soft-XOR 的文章”。
            if len(common) == 1 and len(terms) > 3:
                only = next(iter(common))
                if not only.isascii() or only == "@gpu":
                    continue
            # 中英文对齐的实验概念优先；普通英文词与中文双字使用同一权重。
            score = sum(self.idf[t] * weights[t] * (2 if t.startswith("@") else 1) for t in sorted(common))
            for phrase in phrases:
                if phrase in body:
                    score += sum(self.idf.get(t, 0) for t in tokens(phrase, query=True))
            ranked.append((score, record))
        if not ranked:
            return []
        ranked.sort(key=lambda pair: -pair[0])
        return [record for score, record in ranked if score >= ranked[0][0] * 0.35]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", help="中文问题、英文关键词、完整题名、DOI 或书目 ID")
    parser.add_argument("--limit", type=int, help="返回条数。作答时分别限制每个目标或补查；默认返回整组专题，其他查询各取三篇")
    parser.add_argument("--for-answer", action="store_true", help="合并各研究目标的候选、原文位置与作答说明。需要查看 PDF 原图时，可用同目录的 render_figure_page.py")
    parser.add_argument("--followup", action="append", default=[], help="额外的补查词，可随 --for-answer 多次使用")
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit 必须大于零")
    if args.followup and not args.for_answer:
        parser.error("--followup 需要和 --for-answer 一起使用")
    search = PaperSearch()
    result = (search.answer_materials(args.query, args.followup, args.limit)
              if args.for_answer else search.find(args.query, args.limit))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
