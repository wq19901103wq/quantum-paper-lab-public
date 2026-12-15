import copy
import csv as _csv
import json
from itertools import combinations
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import graphqec_multichunk as mc
import graphqec_band as band

LOCKED = Path(__file__).resolve().parents[1] / "results/graphqec-locked-20261215/metrics.json"


def make_hist(seed):
    failed = 1 + (seed * 5) % 9               # 1..9 bad shots
    kinds = 1 + (seed * 3) % 4                # 1..4 wrong bits per bad shot
    hist = [0] * 13
    hist[0] = mc.CHUNK - failed
    hist[kinds] = failed
    return hist


def blocks_per_stream(p):
    q, r = mc.allocation(p)
    return q + (1 if r else 0)


def fixture_chunks():
    out = []
    for p in sorted(mc.LOW):
        for rank in range(mc.RANKS):
            for index in range(blocks_per_stream(p)):
                out.append(dict(p=p, rank=rank, index=index,
                                seed=mc.FIRST_SEED + rank,
                                wrong_bits_histogram=make_hist(rank * 31 + index * 17)))
    return {"chunks": out}


def write_fixture(folder):
    path = folder / "chunks.json"
    path.write_text(json.dumps(fixture_chunks()), encoding="utf-8")
    return path


class MultichunkTests(unittest.TestCase):
    def authored_rate(self, p):
        a = mc.LOW[p]
        return (1 - (1 - a["author_failed_qubits"] / (6 * a["shots"])) ** (1 / 6)) / 2

    def test_author_counts_and_rates(self):
        expected = {
            0.001: 1.1178039576231757e-05,
            0.0015: 5.025049986950858e-05,
            0.002: 0.00014157453789626073,
            0.0025: 0.0003354186562990469,
            0.003: 0.000779770003024427,
        }
        for p, rate in expected.items():
            self.assertAlmostEqual(self.authored_rate(p), rate, places=18)
        self.assertEqual([mc.LOW[p]["line"] for p in sorted(mc.LOW)], [2, 3, 4, 5, 6])

    def test_allocation_consistency(self):
        for p in mc.LOW:
            q, r = mc.allocation(p)
            self.assertEqual(mc.LOW[p]["shots"], (8 * q + r) * mc.CHUNK)
            self.assertTrue(0 <= r < 8)
            self.assertEqual(blocks_per_stream(p), q + (1 if r else 0))

    def test_chunk_validation_and_rejection(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as d:
            folder = Path(d)
            path = write_fixture(folder)
            chunks = mc.load_chunks(path)
            self.assertEqual(len(chunks), 5)
            for p in chunks:
                for rank in range(mc.RANKS):
                    self.assertEqual(sorted(i for (r0, i) in chunks[p] if r0 == rank),
                                     list(range(blocks_per_stream(p))))
                    for i in range(blocks_per_stream(p)):
                        self.assertEqual(sum(chunks[p][(rank, i)]), mc.CHUNK)
            base = json.loads(path.read_text(encoding="utf-8"))
            mutators = [
                lambda c: c["chunks"][0].__setitem__("index", c["chunks"][0]["index"] + 1),
                lambda c: c["chunks"][0].__setitem__("seed", mc.FIRST_SEED + 3),
                lambda c: c["chunks"].append(copy.deepcopy(c["chunks"][0])),
                lambda c: c["chunks"].pop(),
                lambda c: c["chunks"][0]["wrong_bits_histogram"].__setitem__(0, 0),
                lambda c: c["chunks"][0].pop("wrong_bits_histogram"),
                lambda c: c["chunks"][0].__setitem__("rank", 8),
                lambda c: c["chunks"].append(dict(p=0.004, rank=0, index=0, seed=424242,
                                                  wrong_bits_histogram=[mc.CHUNK] + [0] * 12)),
            ]
            for mutate in mutators:
                data = copy.deepcopy(base)
                mutate(data)
                bad = folder / "bad.json"
                bad.write_text(json.dumps(data), encoding="utf-8")
                with self.assertRaises(ValueError):
                    mc.load_chunks(bad)

    def test_compare_point_manual(self):
        p = 0.003
        q, r = mc.allocation(p)
        self.assertEqual((q, r), (2, 0))
        index = {(c["rank"], c["index"]): c["wrong_bits_histogram"]
                 for c in fixture_chunks()["chunks"]}
        keys = [(rank, i) for rank in range(mc.RANKS) for i in range(q)]
        hist = [0] * 13
        for key in keys:
            for i in range(13):
                hist[i] += index[key][i]
        n = mc.RANKS * q * mc.CHUNK
        self.assertEqual(sum(hist), n)
        total = sum(i * c for i, c in enumerate(hist))
        ss = sum(i * i * c for i, c in enumerate(hist))
        local, se = band.rate_and_se(n, total, ss)
        res = mc.compare_point(p, {0.003: index}, ())
        self.assertEqual(res["shots"], mc.LOW[p]["shots"])
        self.assertEqual(res["failed_shots"], n - hist[0])
        self.assertEqual(res["failed_qubits"], total)
        self.assertAlmostEqual(res["local_per_round"], local)
        self.assertAlmostEqual(res["local_se"], se)
        self.assertAlmostEqual(res["author_per_round"], self.authored_rate(p))
        af, at = mc.LOW[p]["author_failed_shots"], mc.LOW[p]["author_failed_qubits"]
        low, high = band.squares(af, at)
        _, se_min = band.rate_and_se(n, at, low)
        _, se_max = band.rate_and_se(n, at, high)
        self.assertAlmostEqual(res["author_se_min"], se_min)
        self.assertAlmostEqual(res["author_se_max"], se_max)
        self.assertEqual(res["verdict"],
                         "within" if abs(res["difference"]) < res["narrow_3se"] else
                         "outside" if abs(res["difference"]) > res["wide_3se"] else "undetermined")

    def test_sensitivity_reports(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as d:
            chunks = mc.load_chunks(write_fixture(Path(d)))
            for p in mc.LOW:
                q, r = mc.allocation(p)
                sens = mc.sensitivity(p, chunks)
                self.assertEqual(sens["allocations"], len(list(combinations(range(8), r))))
                self.assertEqual(sens["combinations"], "C(8,%d)" % r)
                self.assertEqual(sens["blocks_per_stream"], q + (1 if r else 0))
                main = mc.compare_point(p, chunks, tuple(range(r)))
                self.assertLessEqual(sens["min_difference"], main["difference"])
                self.assertLessEqual(main["difference"], sens["max_difference"])
                self.assertLessEqual(sens["min_local_per_round"], main["local_per_round"])
                self.assertLessEqual(main["local_per_round"], sens["max_local_per_round"])
                self.assertEqual(sum(sens["verdict_counts"].values()), sens["allocations"])
                if r == 0:
                    self.assertEqual(sens["min_difference"], sens["max_difference"])
                    self.assertEqual(sens["allocations"], 1)
                elif p == 0.002:  # fixture differs across ranks, so C(8,1) spreads
                    self.assertLess(sens["min_difference"], sens["max_difference"])

    def test_read_locked_and_merge(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as d:
            folder = Path(d)
            result = mc.calculate(write_fixture(folder), LOCKED)
            self.assertFalse(result["paper_reproduced"])
            self.assertEqual(len(result["records"]), 14)
            kinds = [r["kind"] for r in result["records"]]
            self.assertEqual(kinds.count("multichunk"), 5)
            self.assertEqual(kinds.count("locked"), 9)
            ps = [r["p"] for r in result["records"]]
            self.assertEqual(ps, sorted(ps))
            self.assertEqual(set(ps), set(mc.LOW) | set(mc.LOCKED_POINTS))
            for r in result["records"]:
                self.assertEqual(set(r), set(mc.CSV_FIELDNAMES))
                self.assertFalse(r["paper_reproduced"])
                for key in ("difference", "narrow_3se", "wide_3se"):
                    self.assertIsNotNone(r[key])
            self.assertEqual(len(result["streams"]), 40 + 72)
            self.assertEqual(len(result["sensitivity"]), 5)
            for p in result["sensitivity"]:
                self.assertIn("verdict_counts", result["sensitivity"][p])
            self.assertEqual(result["summary"]["points"], 14)
            self.assertEqual(result["source_csv_sha256"],
                             "b1cab7acaafb7eb2b128b566cd14d606c5185910c4380b2f17e97974e40028b5")

    def test_reject_bad_locked(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as d:
            bad = Path(d) / "locked.json"
            bad.write_text(json.dumps(dict(records=[])), encoding="utf-8")
            with self.assertRaises(ValueError):
                mc.read_locked(bad)
            bad.write_text(json.dumps(dict(records=[dict(kind="locked", p=0.0035)])), encoding="utf-8")
            with self.assertRaises(ValueError):
                mc.read_locked(bad)

    def test_cli_outputs(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as d:
            folder = Path(d)
            chunks_path = write_fixture(folder)
            output = folder / "out" / "metrics.json"
            subprocess.run([sys.executable, "-B", mc.__file__,
                            "--raw", str(chunks_path),
                            "--locked", str(LOCKED),
                            "--output", str(output)], check=True)
            result = json.loads(output.read_text(encoding="utf-8"))
            self.assertFalse(result["paper_reproduced"])
            self.assertEqual(len(result["records"]), 14)
            for path in (output, output.with_name("comparison.csv")):
                payload = path.read_bytes()
                self.assertNotIn(b"\r", payload)
                self.assertTrue(payload.endswith(b"\n"))
                self.assertNotIn(b"NaN", payload)
                self.assertNotIn(str(folder).encode(), payload)
                payload.decode("utf-8")
            with output.with_name("comparison.csv").open(encoding="utf-8", newline="") as f:
                rows = list(_csv.DictReader(f))
            self.assertEqual(len(rows), 14)
            self.assertEqual([r["kind"] for r in rows].count("multichunk"), 5)
            self.assertEqual([r["kind"] for r in rows].count("locked"), 9)
            headers = list(_csv.reader([output.with_name("comparison.csv").read_text(encoding="utf-8").splitlines()[0]]))[0]
            self.assertEqual(headers, mc.CSV_FIELDNAMES)


if __name__ == "__main__":
    unittest.main()
