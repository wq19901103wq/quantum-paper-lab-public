import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from collections import deque

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
from ppo_astar import astar, replay, successors
from ppo_exact import plan_cost


class SearchTests(unittest.TestCase):
    def test_independent_reverse_bfs_all_ten_site_states(self):
        # Integer bit states; no production successor function or cost formula.
        n = 10
        target = sum(1 << i for i in range(3, 7))
        dist = {s: 0 for s in range(1 << n) if s & target == target}
        queue = deque(dist)
        while queue:
            state = queue.popleft()
            for source in range(n):
                dest = source+1 if source<5 else source-1
                if not state>>source & 1 and state>>dest & 1:
                    before = state ^ (1<<source) ^ (1<<dest)
                    if before not in dist:
                        dist[before] = dist[state]+1
                        queue.append(before)
        for state in range(1 << n):
            initial = "".join(str(state>>i & 1) for i in range(n))
            result = astar(initial)
            self.assertEqual(result["status"]=="success", state in dist)
            self.assertEqual(plan_cost(initial), dist.get(state))
            if state in dist:
                self.assertEqual(len(result["actions"]), dist[state])
                final = replay(initial,result["actions"])
                self.assertEqual(final.count("1"),initial.count("1"))
                for child, _ in successors(initial):
                    hc = plan_cost(child)
                    if hc is not None:
                        self.assertLessEqual(dist[state],1+hc)

    def test_budget_and_illegal_path(self):
        self.assertEqual(astar("1110000111",1)["status"],"budget_exhausted")
        with self.assertRaises(ValueError):
            replay("1110000111",[0])
        with self.assertRaises(ValueError):
            astar("101")
        self.assertEqual(astar("0000000000")["status"],"unreachable")

    def test_paper_table(self):
        from ppo_exact import PAPER_TABLE_3
        path = Path(__file__).resolve().parents[1]/"configs"/"ppo-paper-v1.json"
        self.assertEqual([list(row) for row in PAPER_TABLE_3],
                         [[r[k] for k in ("sites", "ppo_mean", "ppo_std", "astar_mean", "astar_std")]
                          for r in json.loads(path.read_text())["table_3"]])

    def test_cli_determinism_and_csv(self):
        script = Path(__file__).resolve().parents[1]/"scripts"/"ppo_astar.py"
        with tempfile.TemporaryDirectory() as tmp:
            blobs = []
            for name in ("a","b"):
                output = Path(tmp)/name/"metrics.json"
                subprocess.run([sys.executable,"-B",str(script),"--sizes","50",
                                "--episodes","4","--output",str(output)],check=True,
                               stdout=subprocess.PIPE)
                raw = output.read_bytes()
                csv_raw = output.with_name("comparison.csv").read_bytes()
                self.assertNotIn(b"\r",csv_raw)
                data = json.loads(raw)
                self.assertFalse(data["paper_reproduced"])
                self.assertEqual(data["sizes"][0]["episodes"],4)
                for r in data["sizes"][0]["records"]:
                    self.assertNotIn("actions", r)
                    self.assertIn("moves", r)
                self.assertEqual(len(list(csv.reader(io.StringIO(csv_raw.decode())))),2)
                blobs.append((raw,csv_raw))
            self.assertEqual(*blobs)


if __name__=="__main__":
    unittest.main()
