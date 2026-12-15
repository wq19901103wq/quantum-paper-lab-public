import copy
from collections import Counter
import json
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import graphqec_locked as locked
import graphqec_band as band


class LockedTests(unittest.TestCase):
    def test_archived_five_locked(self):
        # Real archives present before the host's four locked reruns arrive.
        panels = [(band.BAND / "locked", [0.005], ("1.15.0", "2.3.6")),
                  (band.ROOT / "graphqec-neighbor-20261215/raw", [0.0055], ("1.15.0", "2.3.6")),
                  (band.ROOT / "graphqec-tail-20261215/raw", [0.006, 0.0065, 0.007], ("1.15.0", "2.3.6"))]
        rows = []
        for folder, points, version in panels:
            for result, streams, record in locked.validate(folder, points, version):
                self.assertEqual(sum(s["shots"] for s in streams), 80000)
                d = dict(result=result, versions=version, source=locked.lock_source(result["p"]))
                rows.append(locked.locked_row(result["p"], d))
        self.assertEqual(len(rows), 5)
        self.assertEqual(dict(Counter(r["verdict"] for r in rows)), {"within": 1, "outside": 4})
        self.assertEqual(sorted(r["p"] for r in rows), [0.005, 0.0055, 0.006, 0.0065, 0.007])
        for r in rows:
            self.assertEqual(set(r), set(locked.CSV_FIELDNAMES))
            self.assertIsNone(r["version_a_rate"])
            self.assertEqual(r["version_b"], locked.LOCKED)
            self.assertFalse(r["paper_reproduced"])

    def test_archived_p005_pair(self):
        # Real cross-version pair for the only point with both versions archived now.
        ra, _, reca = locked.validate(band.BAND / "table1", [0.005], ("1.16.0", "2.4.1"))[0]
        rb, _, recb = locked.validate(band.BAND / "locked", [0.005], ("1.15.0", "2.3.6"))[0]
        pa = dict(result=ra, versions=("1.16.0", "2.4.1"), source="graphqec-band-20261215/table1",
                  record=reca)
        pb = dict(result=rb, versions=("1.15.0", "2.3.6"), source="graphqec-band-20261215/locked",
                  record=recb)
        row = locked.pair_row(0.005, pa, pb)
        self.assertAlmostEqual(row["cross_difference"], 0.007096570966315385 - 0.007082959302379899)
        self.assertEqual(row["verdict_a"], "undetermined")
        self.assertEqual(row["verdict_b"], "outside")
        self.assertEqual(len(locked.pair_streams(0.005, pa, pb)), 8)
        for s in locked.pair_streams(0.005, pa, pb):
            self.assertEqual(s["version_a"], "stim=1.16.0,ldpc=2.4.1")
            self.assertEqual(s["version_b"], "stim=1.15.0,ldpc=2.3.6")
        total = sum(s["failed_qubits_difference"] for s in locked.pair_streams(0.005, pa, pb))
        self.assertEqual(total, row["failed_qubits"] - reca["failed_qubits"])

    def fixture(self, folder, points, version):
        src = band.BAND / "locked"
        run = band.read(src / "run.json")
        base = band.read(src / "metrics.json")["records"][0]
        records = []
        for p in points:
            row = copy.deepcopy(base)
            f, t, rate, _ = locked.REF[p]
            row.update(p=p, author_failed_shots=f, author_failed_qubits=t,
                       author_per_round=rate, difference=row["per_round"] - rate)
            records.append(row)
        run.update(stim=version[0], ldpc=version[1])
        (folder / "run.json").write_text(json.dumps(run), encoding="utf-8")
        (folder / "metrics.json").write_text(json.dumps(dict(records=records)), encoding="utf-8")
        return run, dict(records=records)

    def test_synthetic_nine_cli(self):
        # Constructed temporary inputs exercise orchestration, not archived results.
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as d:
            root = Path(d)
            args = []
            for name, points, version in [
                    ("raw", [0.0035, 0.004, 0.0045, 0.0075], ("1.15.0", "2.3.6")),
                    ("locked", [0.005], ("1.15.0", "2.3.6")),
                    ("neighbor", [0.0055], ("1.15.0", "2.3.6")),
                    ("tail", [0.006, 0.0065, 0.007], ("1.15.0", "2.3.6")),
                    ("low", [0.0035, 0.004, 0.0045], ("1.16.0", "2.4.1")),
                    ("table1", [0.005], ("1.16.0", "2.4.1")),
                    ("high", [0.0075], ("1.16.0", "2.4.1"))]:
                folder = root / name
                folder.mkdir()
                self.fixture(folder, points, version)
                args.extend(["--" + name, str(folder)])
            output = root / "out" / "metrics.json"
            subprocess.run([sys.executable, "-B", locked.__file__, *args, "--output", str(output)],
                           check=True)
            result = json.loads(output.read_text())
            self.assertEqual(len(result["records"]), 9)
            self.assertEqual(len(result["streams"]), 72)
            self.assertEqual(len(result["pairs"]), 5)
            self.assertEqual(len(result["pair_streams"]), 40)
            self.assertEqual(result["summary"]["shots"], 720000)
            self.assertEqual(sum(r["cross_difference"] for r in result["pairs"]),
                             sum(r["version_b_rate"] - r["version_a_rate"] for r in result["pairs"]))
            self.assertFalse(result["paper_reproduced"])
            for path in [output, output.with_name("comparison.csv")]:
                payload = path.read_bytes()
                self.assertNotIn(b"\r", payload)
                self.assertTrue(payload.endswith(b"\n"))
                self.assertNotIn(b"NaN", payload)
                self.assertNotIn(str(root).encode(), payload)
            rows = list(result["records"]) + list(result["pairs"])
            self.assertEqual(len(rows), 14)
            for r in rows:
                self.assertEqual(set(r), set(locked.CSV_FIELDNAMES))

    def test_missing_four_points(self):
        with self.assertRaises(FileNotFoundError):
            locked.calculate(raw=Path("/nonexistent-graphqec-locked-raw"))

    def test_reject_corruption(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as d:
            folder = Path(d)
            run, data = self.fixture(folder, [0.005], ("1.15.0", "2.3.6"))
            mutations = [
                lambda r, x: r.update(status="running"),
                lambda r, x: r.update(commit="deadbeef"),
                lambda r, x: r.update(source_csv_sha256="deadbeef"),
                lambda r, x: r.update(stim="1.16.0"),
                lambda r, x: r["config"]["dataset"].update(error_range=[.001, .008, 15]),
                lambda r, x: x["records"][0].update(author_failed_qubits=37035),
                lambda r, x: x["records"][0]["ranks"][0].update(seed=424243),
                lambda r, x: x["records"][0]["ranks"][0]["wrong_bits_histogram"].__setitem__(0, 0),
                lambda r, x: x["records"][0].update(per_round=float("nan")),
                lambda r, x: x["records"].append(copy.deepcopy(x["records"][0])),
                lambda r, x: x["records"].pop(),
            ]
            for mutate in mutations:
                r, x = copy.deepcopy(run), copy.deepcopy(data)
                mutate(r, x)
                (folder / "run.json").write_text(json.dumps(r), encoding="utf-8")
                (folder / "metrics.json").write_text(json.dumps(x), encoding="utf-8")
                with self.assertRaises(ValueError):
                    locked.validate(folder, [0.005], ("1.15.0", "2.3.6"))

    def test_formula_and_pair_boundaries(self):
        self.assertEqual(band.rate_and_se(80000, 0, 0), (0, 0))
        with self.assertRaises(ValueError):
            band.rate_and_se(80000, 480000, 2880000)
        for p, (_, t, rate, _) in locked.REF.items():
            calculated = (1 - (1 - t / 480000) ** (1 / 6)) / 2
            self.assertAlmostEqual(calculated, rate, places=15, msg=str(p))
        self.assertEqual(locked.lock_source(0.0035), "graphqec-locked-20261215/raw")
        self.assertEqual(locked.lock_source(0.006), "graphqec-tail-20261215/raw")
        with self.assertRaises(ValueError):
            locked.lock_source(0.008)

    def test_cli_format_only_mock_not_simulation(self):
        fixture = dict(paper_reproduced=False,
                       records=[locked.schema_row()],
                       pairs=[locked.schema_row()])
        fixture["records"][0].update(kind="locked", p=0.0035, paper_reproduced=False)
        fixture["pairs"][0].update(kind="pair", p=0.0035, paper_reproduced=False)
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
            output = Path(tmp) / "metrics.json"
            with patch.object(locked, "calculate", return_value=fixture), patch.object(
                    sys, "argv", ["locked", "--output", str(output)]):
                locked.main()
            for name in ("metrics.json", "comparison.csv"):
                payload = (Path(tmp) / name).read_bytes()
                self.assertNotIn(b"\r", payload)
                self.assertTrue(payload.endswith(b"\n"))
                payload.decode("utf-8")
            self.assertFalse(json.loads(output.read_text())["paper_reproduced"])


if __name__ == "__main__":
    unittest.main()