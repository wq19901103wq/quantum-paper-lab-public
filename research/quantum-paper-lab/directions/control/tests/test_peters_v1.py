import csv
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import peters_v1 as p
import prepare_peters_v1 as prep
import sample_peters_v1 as sampler


class PetersV1(unittest.TestCase):
    def test_paired_calls_and_budget(self):
        cases = json.loads((p.ROOT/"paired.json").read_text())
        rows = sum(cases.values(), [])
        self.assertEqual(len(rows), 18)
        self.assertTrue(all(r["matched"] for r in rows))
        self.assertEqual(sum(r["changed_without_reset"] for r in rows), 9)
        jobs = list(sampler.tasks())
        self.assertEqual(len(set(jobs)), 3840)
        self.assertEqual(sum(k[0] == "force" for k in jobs)*sampler.BLOCK, 80000)
        self.assertEqual(len(jobs)*sampler.BLOCK, 768000)

    def test_invalid_batch_and_missing_samples(self):
        with TemporaryDirectory() as tmp:
            k = next(sampler.tasks())
            path = Path(tmp)/sampler.name(k)
            d = np.ones((sampler.BLOCK, 100))
            d[0, 4] = np.nan
            for key in (k, (*k[:3], 200)):
                np.savez(path, done=np.zeros(sampler.BLOCK, bool), data=d,
                         failed="[]", key=json.dumps(key))
                with self.assertRaises(ValueError):
                    prep.read_batch(path.parent, k)
        trace = prep.aggregate(np.array([[1., 2., 4.], [5., 0., np.nan]]))
        np.testing.assert_allclose(trace, [[3, np.sqrt(2), 2], [2, 0, 1], [4, 0, 1]])

    def test_width_and_third_crossing(self):
        v, a = prep.force_pairs(np.array([[[1, 2], [2, -3], [3, 4], [5, -6], [np.nan, np.nan]]]))
        np.testing.assert_allclose(v, [3, -4.5])
        np.testing.assert_allclose(a, [1, -1])
        x = np.arange(3)
        self.assertEqual(p.peak_width(x, np.array([.6, 1., .7]), True)[-1], 2)
        self.assertAlmostEqual(p.peak_width(x, np.array([2., 1., 2.]), False)[-1], 1, delta=.003)

    def test_paper_points_and_scores(self):
        with np.load(p.ROOT/"paper.npz") as pdf, np.load(p.ROOT/"reference.npz") as ref:
            a = p.points(ref)
            match = p.crosscheck(pdf, ref, a)
            self.assertEqual(match["fig3_vertices"], 86)
            self.assertEqual(match["fig4_vertices"], [129, 100, 123])
            self.assertEqual(match["formula_counts"], [129, 104, 129])
            scores = p.score(a)[0]
            np.testing.assert_allclose(scores, ref["table"], rtol=0, atol=1e-6)
            np.testing.assert_allclose(scores, p.TABLE, rtol=0, atol=.0005)
            self.assertGreater(np.max(abs(p.score(p.displayed(a))[0]-scores)), .0005)

    def test_omit_entire_blocks(self):
        from peters_v1_uncertainty import refits, jackknife
        rng = np.random.default_rng(26)
        means = 110+260*np.exp(-np.arange(100)*27.3/300.)
        blocks = means+rng.normal(0, 10, size=(4, 200, 100))
        blocks[0, :25, 55:] = np.nan
        direct = [p.cooling(prep.aggregate(np.concatenate(np.delete(blocks, j, axis=0))))[0]
                  for j in range(4)]
        np.testing.assert_allclose(refits(blocks), direct, atol=.0001)
        self.assertAlmostEqual(jackknife(np.array([1., 3.])), 1.)
        self.assertTrue(np.isnan(jackknife(np.array([1., np.nan]))))

    def test_training_windows(self):
        with TemporaryDirectory() as tmp:
            result = p.training(Path(tmp))
        self.assertEqual((result["windows"], result["both_pass"]), (102, []))
        self.assertEqual(result["author_ten"]["first"], 2250)
        self.assertEqual(result["trained"]["first"], 2750)

    def test_sampling_recovery(self):
        import hashlib
        start = json.loads((p.ROOT/"resume.json").read_text())
        script = Path(sampler.__file__).read_text()
        self.assertEqual(script.count(start["inserted"]), 1)
        initial = script.replace(start["inserted"], "")
        self.assertEqual(hashlib.sha256(initial.encode()).hexdigest(), start["previous"]["script"])
        self.assertEqual(start["previous_valid_blocks"], start["jobs_zero_based_through"]+1
                         -len(start["missing_job_indices"]))
        self.assertEqual(list(sampler.tasks())[2074], ("photon_number", 13, "noisy", 2800))
        seed = np.random.SeedSequence([sampler.SEED, 3, 1, 118, 2868]).spawn(3)[0]
        self.assertLess(13*(1+.25*np.random.RandomState(seed.generate_state(1)[0]).randn()), 0)

    def test_source_labels(self):
        from peters_transmission_calibration import matching_source
        old = json.loads((p.ROOT.parent/"peters-calibration-20261211/run.json").read_text())
        inputs = old["input_sha256"].copy()
        self.assertEqual(matching_source(inputs), old["author_source"])
        inputs["scripts/params.yaml"] = "41a7500f38554d8daf4ebb5e070d52b95a9341b89b25117d3b5e1387f177d0b7"
        self.assertTrue(matching_source(inputs).endswith(sampler.COMMIT))
        inputs["scripts/reproduce_fig6.py"] = "altered"
        self.assertIsNone(matching_source(inputs))

    def test_local_scores_with_original_script(self):
        with (p.ROOT/"author_local.csv").open() as f:
            original = {(r["Metric Group"], r["Model"]): r for r in csv.DictReader(f)}
        with np.load(p.ROOT/"local.npz") as new:
            scores = p.score(p.points(new))[0]
        for i, axis in enumerate(("Detuning", "Photon Count", "Combined")):
            for j, label in enumerate(("MLP (Sim.)", "MLP (Expt.)", "Differentiator")):
                expected = [float(original[axis, label][k]) for k in ("Survival", "Cooling", "Energy", "Overall")]
                np.testing.assert_allclose(scores[i, j], expected, rtol=0, atol=1e-6)

    def test_new_population(self):
        with TemporaryDirectory() as tmp:
            result = p.compare(p.ROOT, Path(tmp)/"metrics.json")
        saved = json.loads((p.ROOT/"metrics.json").read_text())
        for key in ("panels", "failed_draws", "episodes", "training"):
            self.assertEqual(result[key], saved[key])
        for key in ("local_matched", "local_order", "archive_matched"):
            self.assertEqual(result["table1"][key], saved["table1"][key])
        np.testing.assert_allclose(result["table1"]["overall"], saved["table1"]["overall"], atol=1e-6)
        for m in p.FORCE:
            self.assertGreater(result["friction"][m]["pairs"], 0)
            self.assertLessEqual(result["friction"][m]["pairs"], 40000*18)
