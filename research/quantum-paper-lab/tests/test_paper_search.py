import json
import re
import sys
import unittest
from unittest.mock import patch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from find_papers import ROOT, PaperSearch, anchor, publication_ids


class PaperSearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.search = PaperSearch()

    def test_all_entries_can_be_found_by_id(self):
        for row in self.search.records:
            with self.subTest(paper=row["id"]):
                self.assertEqual(self.search.find(row["id"]), [row])
                self.assertIn(row, self.search.find(row["title"]))
                self.assertTrue(row["url"] and row["reading_scope"])

    def test_questions_in_readers_words(self):
        cases = {
            "AlphaQubit 最大码距来自 Sycamore 还是仿真？": "alphaqubit",
            "中性原子图 2d 的错误率用哪个脚本重算？": "doi:10.1038/s41586-025-09848-5",
            "为什么 GHZ 训练只到一半？": "doi:10.1088/0256-307x/43/11/110602",
            "Snowflake 的通信步数等于多少微秒？": "snowflake-paper",
            "超导芯片能做重味粒子分类吗": "arxiv:2611.16607",
            "光镊阵列的相位全息图怎么计算": "arxiv:2401.06014",
            "quantum circuit optimisation pass ordering": "doi:10.1088/2632-2153/aeb2a2",
            "可不可以用量子储备池处理时间序列": "arxiv:2611.24013",
            "把几个量子储备池的观测合起来能增加记忆容量吗？": "arxiv:1803.04574",
            "超导比特复位的平均循环次数和初始化错误率在哪张图？": "arxiv:2210.16715",
        }
        for question, expected in cases.items():
            with self.subTest(question=question):
                self.assertEqual([row["id"] for row in self.search.find(question, 1)], [expected])

    def test_precise_identifiers_and_irrelevant_input(self):
        for query in ("这篇10.1038/s41586-024-08148-8测了什么？", "doi:10.1038/s41586-024-08148-8"):
            self.assertEqual(self.search.find(query)[0]["id"], "alphaqubit")
        self.assertEqual(self.search.find("想读2406.01701v3的解码方法")[0]["id"], "snowflake-paper")
        for query in ("", "怎么查代码", "语文老师怎样批改读后感", "请帮忙看看显卡风扇怎么清灰？",
                      "GPX", "GPX 路线如何导入地图", "家庭蓄水池怎么清洗", "手机重置后怎么恢复照片",
                      "导航怎么少走路", "放学一起走", "让电脑自己换桌面",
                      "请找 arXiv:9999.99999 的解码方法",
                      "对于 DOI 10.99999/unknown，如何用 PPO 搬原子？"):
            self.assertEqual(self.search.find(query), [], query)

    def test_legacy_arxiv_id_and_figure_link(self):
        for query in ("quant-ph/0403025", "arXiv:quant-ph/0403025v2",
                      "https://arxiv.org/pdf/quant-ph/0403025v2#page=9",
                      "10.1103/PhysRevA.71.022316", "魔态蒸馏能容忍多大的输入错误？"):
            with self.subTest(query=query):
                row, = self.search.find(query, 1)
                self.assertEqual(row["id"], "arxiv:quant-ph/0403025")
                self.assertIn("qec-bravyi-kitaev", [run["id"] for run in row["related_runs"]])
        self.assertEqual(self.search.find("魔态蒸馏 quant-ph/0403999v2"), [])
        self.assertEqual(list(publication_ids("records/0403025 10.1234/datav2")), ["10.1234/datav2"])

    def test_paraphrases_find_same_paper(self):
        cases = json.loads(Path(__file__).with_name("paper_search_paraphrases.json").read_text())
        for case in cases:
            for query in [*case["development"], case["held_out"]]:
                with self.subTest(query=query):
                    self.assertEqual([r["id"] for r in self.search.find(query, 1)], [case["paper_id"]])

    def test_low_clue_paper_discovery(self):
        cases = json.loads(Path(__file__).with_name("paper_search_discovery.json").read_text())
        for case in cases:
            with self.subTest(query=case["query"]):
                rows = self.search.find(case["query"])
                self.assertTrue(all(r.get("matched_question", {}).get("id") == case.get("matched_question")
                                    for r in rows))
                found = {r["id"] for r in rows[:3]}
                self.assertLessEqual(set(case.get("first_pass_papers", case["papers"])), found)
                for query in case.get("retry_queries", []):
                    found.update(r["id"] for r in self.search.find(query)[:3])
                self.assertLessEqual(set(case["papers"]), found)

    def test_independent_goals_share_the_result_list(self):
        queries = [
            ("一个振子反复被测量，能从每次读数决定接下来打什么脉冲，把量子态做出来或留得更久吗？",
             ["arxiv:2104.14539", "arxiv:2211.09116"], ["#page=9", "#page=4"]),
            ("超导腔里能制备指定的光子数态，也能延长编码的寿命吗？",
             ["arxiv:2104.14539", "arxiv:2211.09116"], ["#page=9", "#page=4"]),
            ("超导腔除了比较寿命，还能制备目标量子态吗？",
             ["arxiv:2211.09116", "arxiv:2104.14539"], ["#page=4", "#page=9"]),
            ("Can a quantum dot reach an operating region and show Rabi oscillations?",
             ["arxiv:2001.02589", "autonomous-spin-tuning-paper"], ["#Fig5", "#Tab1"]),
        ]
        for query, expected, anchors in queries:
            with self.subTest(query=query):
                rows = self.search.find(query)
                self.assertEqual([r["id"] for r in rows[:2]], expected)
                self.assertEqual(len(rows), len({r["id"] for r in rows}))
                self.assertEqual(self.search.find(query, 1), rows[:1])
                for row, suffix in zip(rows, anchors):
                    self.assertTrue(any(g.get("url", "").endswith(suffix) and g["locator"]
                                        for g in row["retrieval_goals"]))
                    self.assertNotIn("retrieval_goals", self.search.find(row["id"])[0])

    def test_answer_keeps_late_followup_hits_from_frozen_search(self):
        trace = json.loads((ROOT / "docs/comparisons/steane-preparation/trace.json").read_text())
        query = trace["original_query"]
        hits = {query: trace["original_hits"], **{r["query"]: r["hits"] for r in trace["followups"]}}
        followups = [r["query"] for r in trace["followups"]]
        frozen = {q: [self.search.find(key, 1)[0] for key in keys] for q, keys in hits.items()}
        with patch.object(self.search, "find", side_effect=lambda q, limit, **kw: frozen[q][:limit]):
            result = self.search.answer_materials(query, followups, 3)
        papers = {p["id"]: p for p in result["papers"]}
        self.assertEqual(len(result["papers"]), len(set().union(*hits.values())))
        self.assertEqual(papers["arxiv:2402.17761"]["found_by"], [query, *followups])
        self.assertEqual(papers["arxiv:2611.18504"]["found_by"], [followups[1]])
        self.assertEqual(papers["arxiv:2611.18504"]["passages"], [])
        self.assertNotIn("arxiv:2611.18504", [r["id"] for r in trace["candidates"]])

    def test_answer_tracks_each_automatic_goal_and_its_cap(self):
        query = "超导腔里能制备指定的光子数态，也能延长编码的寿命吗？"
        rows = self.search.answer_materials(query, limit=1)["papers"]
        self.assertEqual([r["id"] for r in rows], ["arxiv:2104.14539", "arxiv:2211.09116"])
        for row, suffix in zip(rows, ["#page=9", "#page=4"]):
            self.assertIn(query, row["found_by"])
            passage, = row["passages"]
            self.assertIn(passage["query"], row["found_by"])
            self.assertTrue(passage["url"].endswith(suffix))
        rows = self.search.answer_materials(query, limit=2)["papers"]
        self.assertGreater(len(rows), 2)
        self.assertTrue(any(not row["passages"] for row in rows))

    def test_answer_separates_a_papers_other_topics_from_matching_passages(self):
        doi = "10.1038/s43588-025-00897-4"
        exact, = self.search.answer_materials(doi)["papers"]
        self.assertFalse(exact["passages"])
        self.assertTrue(exact["other_indexed_questions"])
        topic = "logical-circuit-scaling"
        result = self.search.answer_materials(topic, [doi, doi], 3)
        self.assertEqual(result["queries"], [topic, doi])
        self.assertEqual(len(result["papers"]), 3)
        zhou, = [row for row in result["papers"] if row["id"] == exact["id"]]
        self.assertEqual(zhou["found_by"], [topic, doi])
        passage, = zhou["passages"]
        self.assertEqual(passage["id"], topic)
        self.assertTrue(passage["url"].endswith("#page=5"))
        self.assertEqual([p["url"].split("#")[-1] for p in passage["also_read"]], ["page=6", "page=8"])
        self.assertFalse(self.search.answer_materials("9999.99999")["papers"])

    def test_only_split_separate_goals_in_one_context(self):
        for query in ("如何制备寿命更长的振子态？", "振子存储寿命有多长？",
                      "量子点制备与存储寿命", "量子点和超导腔的制备和寿命",
                      "我只关心振子态制备，不问寿命", "准备和寿命要一起比较吗？",
                      "Can an oscillator prepare a state and not change its lifetime?"):
            with self.subTest(query=query):
                self.assertFalse(any("retrieval_goals" in r for r in self.search.find(query)))

    def test_plain_queries_with_one_method_or_an_author(self):
        for query, expected in (
            ("我在找一篇讲三维卷积的文章", "arxiv:2611.34891"),
            ("想找专门讲 soft-XOR 的文章", "arxiv:2611.31607"),
            ("Wigley 的 Nelder–Mead 用在哪一步", "arxiv:1507.04964"),
        ):
            with self.subTest(query=query):
                self.assertEqual([r["id"] for r in self.search.find(query, 1)], [expected])

    def test_task_and_reading_scope(self):
        qml = [r for r in self.search.records if "quantum-machine-learning" in r["tasks"]]
        self.assertEqual(self.search.find("QML", len(self.search.records)), qml)
        jet = self.search.find("arxiv:2611.16607")[0]
        self.assertIn("摘要", jet["reading_scope"])
        self.assertFalse(jet["notes"])
        self.assertNotIn("run", jet["question_route"])
        snowflake = self.search.find("snowflake-paper")[0]
        self.assertEqual(snowflake["group"], "ai-quantum-context")
        self.assertEqual(snowflake["question_route"]["run"]["id"], "qec-snowflake-stream")

    def test_question_materials_exist(self):
        for row in self.search.records:
            route = row.get("question_route")
            if not route:
                continue
            with self.subTest(paper=row["id"]):
                self.assertEqual(self.search.find(route["question"], 1), [row])
                if "reading_url" in route:
                    base, page = route["reading_url"].rsplit("#page=", 1)
                    self.assertEqual(base, row["reading_url"])
                    self.assertGreater(int(page), 0)
                if "section" in route:
                    path, fragment = route["path"].split("#")
                    headings = re.findall(r"^#{1,6} +(.+)$", (ROOT / path).read_text(), re.M)
                    self.assertIn(route["section"], headings)
                    self.assertEqual(fragment, anchor(route["section"]))
                if "run" in route:
                    run = route["run"]
                    for key in ("metrics_path", "script", "run_path"):
                        if run.get(key):
                            self.assertTrue((ROOT / run[key]).is_file(), run[key])

    def test_citation_to_source_reaches_implementation_record(self):
        architecture, = self.search.find("10.1038/s41586-025-09848-5")
        for query in ("2506.20661", "arXiv:2506.20661v1", "Architectural mechanisms of a universal fault-tolerant quantum computer"):
            self.assertEqual(self.search.find(query), [architecture])
        citing = {ref["id"]: ref for ref in architecture["cited_by"]}
        for key in ("arxiv:2611.34891", "arxiv:2611.15104", "arxiv:2509.11370"):
            paper, = self.search.find(key)
            ref, = [c for c in paper["citations"] if c["source_id"] == "neutral-atom-architecture"]
            self.assertEqual(ref["paper_id"], architecture["id"])
            self.assertEqual(ref["locator"], citing[key]["locator"])
            self.assertEqual(ref["citation_url"], citing[key]["citation_url"])

    def test_questions_find_complementary_papers(self):
        groups = [
            (["制备七比特编码的逻辑零态时，让机器自己设计线路，能只用一个辅助比特吗？如果一次故障没触发警报，留下的错误还能纠正吗？",
              "Steane 码的逻辑零态只加一个旗标就够了吗？",
              "Can one ancilla prepare a seven-qubit logical zero despite a single fault?"],
             ["arxiv:2402.17761", "arxiv:2611.18504", "doi:10.1038/srep19578"]),
            (["解码能否在下一次纠错反馈前完成？", "综合征译码来得及触发条件门吗",
              "Can decoding finish before the next feedback gate?"],
             ["low-latency-feedback-caune", "surface-code-realtime-google", "arxiv:2611.15104"]),
            (["强化学习怎样用测量反馈控制量子振子？", "How is measurement used for RL in a bosonic mode?"],
             ["arxiv:2104.14539", "arxiv:2211.09116"]),
            (["换一台量子点器件，自动调参能做到哪一步？", "Does quantum dot tuning work across devices?"],
             ["arxiv:2001.02589", "autonomous-spin-tuning-paper"]),
            (["不同纠错论文的逻辑错误率可以直接比吗？", "这几篇表面码的错误率能横比吗？",
              "量子纠错的错误率能一起比较吗？", "Are logical error rates across papers comparable?"],
             ["surface-code-scaling-google-2023", "alphaqubit", "doi:10.1038/s41586-025-09848-5", "saq-decoder-v2"]),
            (["补读解码器换芯片后的表现", "解码器换一颗芯片还能用吗？", "量子纠错换了颗芯片还准吗",
              "How well do quantum decoders work on an unseen device?"],
             ["arxiv:2601.16123", "arxiv:2607.28422", "surface-code-realtime-google", "doi:10.5281/zenodo.22673884"]),
            (["补读纠错模型在新数据上的表现", "神经解码换一批测量，逻辑错误率还能降吗？",
              "How well do quantum decoders generalize to held-out shots?"],
             ["arxiv:2611.06605", "alphaqubit", "arxiv:2605.12046"]),
            (["神经解码在什么条件下能降低错误率？", "量子纠错用学习型译码器，什么时候比传统方法更准？",
              "When do neural decoders reduce logical errors?", "Do learned decoders have a lower failure rate?"],
             ["alphaqubit", "arxiv:1811.07835", "saq-decoder-v2"]),
        ]
        for queries, ids in groups:
            for query in queries:
                with self.subTest(query=query):
                    rows = self.search.find(query, 10)
                    self.assertEqual([r["id"] for r in rows], ids)
                    self.assertEqual(self.search.find(query), rows)
                    self.assertEqual(self.search.find(query, 1), rows[:1])
                    self.assertEqual(self.search.find(query, 3), rows[:3])
                    routes = [r["matched_question"] for r in rows]
                    self.assertEqual(self.search.find(routes[0]["id"]), rows)
                    for route in routes:
                        self.assertTrue(route["contribution"] and route["locator"])
                        self.assertRegex(route["url"], r"^https://.+#.+")
        comparison = self.search.find("qec-error-rate-comparability")
        for row in comparison:
            path = row["matched_question"]["path"]
            self.assertIn(path, row["notes"])
            self.assertTrue((ROOT / path).is_file())
        rows = self.search.find("Willow 的解码赶得上下一轮纠错吗？")
        self.assertEqual(rows[0]["id"], "surface-code-realtime-google")
        for query, first in [("Liu 的神经解码能减少逻辑错误吗？", "arxiv:1811.07835"),
                             ("SAQ 和其他神经解码器比，错误率如何？", "saq-decoder-v2")]:
            self.assertEqual(self.search.find(query)[0]["id"], first)

    def test_specific_and_unrelated_queries_skip_paper_sets(self):
        for query in ("解码积压与 10.1038/s41586-024-08449-y 有什么关系？",
                      "视频解码能赶上游戏反馈吗？", "另一台电脑的显卡来得及处理反馈吗？",
                      "视频解码器换芯片后的表现", "音频解码器换一颗芯片还能用吗？",
                      "视频解码器在新数据上表现如何？", "Does the image classifier generalize to new data?",
                      "神经网络能降低图像分类的错误率吗？", "量子解码的失败率怎么计算？",
                      "AlphaQubit 在哪些码距上用了芯片实测数据？更大码距的数据从哪里来？",
                      "用强化学习给推荐系统加反馈", "how do you tune an oscillator?"):
            self.assertFalse(any("matched_question" in row for row in self.search.find(query)), query)
        self.assertNotIn("matched_question", self.search.find("low-latency-feedback-caune")[0])

    def test_two_references_to_one_paper(self):
        reuer, = self.search.find("10.1038/s41467-023-42901-3")
        self.assertEqual(self.search.find(reuer["alternate_titles"][0]), [reuer])
        self.assertEqual({s["id"] for s in reuer["cited_by"]}, {"transformer-feedback-v2", "arxiv:2605.04628"})
        for source in reuer["cited_by"]:
            seed, = self.search.find(source["id"])
            citation, = [c for c in seed["citations"] if c["source_id"] == reuer["id"]]
            self.assertEqual(citation["locator"], source["locator"])
            self.assertEqual(citation["citation_url"], source["citation_url"])

    def test_steane_circuits_can_be_traced_in_both_directions(self):
        zen, lahiri, goto = self.search.find("steane-zero-preparation")
        for row, suffix in [(zen, "#page=12"), (lahiri, "#S2.T1"), (goto, "/figures/1#Fig1")]:
            self.assertTrue(row["matched_question"]["url"].endswith(suffix))
        for citing, cited, ref, figure, detail in [
            (zen, goto, "#page=16", "#page=10", "编码段"),
            (lahiri, zen, "#bib.bib13", "#S2.T1", "7_3"),
            (lahiri, goto, "#bib.bib45", "#S2.T1", "1(c)"),
        ]:
            start, = self.search.find(citing["id"])
            end, = self.search.find(cited["id"])
            forward, = [c for c in start["citations"] if c["source_id"] == end["id"]]
            reverse, = [c for c in end["cited_by"] if c["id"] == start["id"]]
            for key in ("locator", "citation_url", "reason", "evidence_locator", "evidence_url"):
                self.assertEqual(forward[key], reverse[key])
            self.assertIn(detail, forward["reason"])
            self.assertTrue(forward["citation_url"].endswith(ref))
            self.assertTrue(forward["evidence_url"].endswith(figure))

    def test_reading_threads_indexed_from_document_and_topic(self):
        threads = self.search.threads
        self.assertEqual([t["number"] for t in threads], list("①②③④⑤⑥⑦⑧⑨"))
        self.assertEqual([t["name"] for t in threads],
                         ["中性原子实验链", "神经解码线", "码结构线", "自动实验线", "测量反馈与振子线",
                          "量子储备池线", "低光成像线", "Kimble 光子路线", "联网对照方法论线"])
        by_number = {t["number"]: t for t in threads}
        self.assertTrue(all(t["question"] and len(t["anchors"]) >= 1 for t in threads))
        for thread in threads:
            self.assertTrue(all(anchor in self.search.records for anchor in thread["anchors"]))
        self.assertEqual([a["id"] for a in by_number["②"]["anchors"]], ["alphaqubit", "arxiv:1811.07835"])
        self.assertEqual([a["id"] for a in by_number["⑥"]["anchors"]],
                         ["arxiv:2611.24013", "arxiv:1803.04574", "arxiv:2111.10956"])

    def test_reading_thread_queries_return_their_anchors(self):
        cases = [
            ("②", ["alphaqubit", "arxiv:1811.07835"]),
            ("② 神经解码线", ["alphaqubit", "arxiv:1811.07835"]),
            ("储备池", ["arxiv:2611.24013", "arxiv:1803.04574", "arxiv:2111.10956"]),
            ("量子储备池有哪些论文", ["arxiv:2611.24013", "arxiv:1803.04574", "arxiv:2111.10956"]),
            ("光子", ["neutral-atom-cavity-feedforward"]),
            ("低光成像", ["arxiv:2409.16856", "https://journals.aps.org/prl/abstract/10.1103/y222-kfxl"]),
            ("自动实验", ["autonomous-spin-tuning-paper", "arxiv:2001.02589", "k-agents-paper"]),
            ("方法论", ["arxiv:2402.17761", "arxiv:2611.18504"]),
            ("KIMBLE", ["neutral-atom-cavity-feedforward"]),
        ]
        for query, expected in cases:
            with self.subTest(query=query):
                self.assertEqual([r["id"] for r in self.search.find(query, 3)], expected)

    def test_long_questions_are_not_hijacked_by_thread_core_words(self):
        self.assertEqual(
            [r["id"] for r in self.search.find("把几个量子储备池的观测合起来能增加记忆容量吗？", 1)],
            ["arxiv:1803.04574"])
        self.assertEqual(
            [r["id"] for r in self.search.find("可不可以用量子储备池处理时间序列", 1)],
            ["arxiv:2611.24013"])


if __name__ == "__main__":
    unittest.main()
