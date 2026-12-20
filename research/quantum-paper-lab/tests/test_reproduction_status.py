"""Regression cases for the distinction between execution and reproduction."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from catalog_io import check_paper_claim, check_run_claim, load_catalog


class ReproductionStatus(unittest.TestCase):
    def test_successful_process_cannot_override_failed_metrics(self):
        run = dict(id="murao", paper_reproduced=True)
        record = dict(status="passed", exit_code=0, paper_reproduced=True)
        for metrics in (None, {}, dict(paper_reproduced=False), dict(passed=False),
                        dict(paper_reproduced=True, incomplete_targets=["Fig. 2"]),
                        dict(paper_reproduced=True, checks={"figure": False}),
                        dict(paper_reproduced=True, coverage={"time": False}),
                        dict(paper_reproduced=True, unchecked_paper_targets=["Table I"])):
            with self.subTest(metrics=metrics), self.assertRaises(ValueError):
                check_run_claim(run, metrics, record)
        with self.assertRaises(ValueError):
            check_run_claim(run, run, dict(paper_reproduced=False))
        partial = dict(id="local", paper_reproduced=False)
        check_run_claim(partial, partial, dict(status="passed", paper_reproduced=False))

    def test_execution_needs_a_comparison(self):
        run = dict(id="example", paper_reproduced=True)
        with self.assertRaises(ValueError):
            check_run_claim(run, dict(count=100), dict(status="passed"))
        with self.assertRaises(ValueError):
            check_run_claim(run, dict(paper_reproduced=True), dict(status="passed"))
        with self.assertRaises(ValueError):
            check_run_claim(run, dict(run, points=3), dict(status="evaluation_pending"))
        check_run_claim(run, dict(run, points=3), dict(status="passed"))

    def test_full_claim_requires_matching_or_complementary_results(self):
        fields = dict.fromkeys(("paper_version", "data_split", "protocol", "reported_metrics",
                                "observed_metrics", "remaining_differences"), "data")
        paper = dict(id="paper", paper_reproduced=True, implementation_status="reproduced",
                     experiments=["a", "b"], reproduction_validation=fields)
        check_paper_claim(paper, {"a"})
        for mapping in ({}, {"a": "Fig. 1"}, {"a": "Fig. 1", "other": "Fig. 2"}):
            fields["combined_runs"] = mapping
            with self.assertRaises(ValueError):
                check_paper_claim(paper, set())
        fields["combined_runs"] = {"a": "Fig. 1", "b": "Fig. 2"}
        check_paper_claim(paper, set())
        with self.assertRaises(ValueError):
            check_paper_claim(paper, set(), {"a"})
        fields["protocol"] = " "
        with self.assertRaises(ValueError):
            check_paper_claim(paper, {"a"})

    def test_core_agreement_with_secondary_mismatch(self):
        fields = dict.fromkeys(("paper_version", "data_split", "protocol", "reported_metrics",
                                "observed_metrics", "remaining_differences"), "recorded")
        paper = dict(id="study", paper_reproduced=True, implementation_status="reproduced",
                     experiments=["a", "pending"], reproduction_validation=fields)
        run = dict(id="a", paper_reproduced=False)
        check_run_claim(run, dict(passed=False, wins=33, total=40, missed_markers=2), None)
        claim = dict(claim="Fig. 5, lower error at most settings", runs=["a"], consistent=True)
        fields["core_conclusions"] = [claim]
        check_paper_claim(paper, set(), {"a"})
        self.assertFalse(run["paper_reproduced"])
        for bad in [[], [dict(claim, runs=[])], [dict(claim, claim=" ")],
                    [dict(claim, runs=["other"])], [dict(claim, runs=["pending"])],
                    [claim, dict(claim, consistent=False)], [dict(claim, consistent="true")]]:
            fields["core_conclusions"] = bad
            with self.assertRaises(ValueError):
                check_paper_claim(paper, {"a"}, {"a", "other"})

    def test_project_catalog(self):
        load_catalog()
