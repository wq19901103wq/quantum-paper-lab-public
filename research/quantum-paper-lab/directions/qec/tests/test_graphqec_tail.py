import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import graphqec_tail as tail

class TailTests(unittest.TestCase):
    def test_archived_six(self):
        panels=[(tail.band.BAND/"raw",[.0035,.004,.0045],("1.16.0","2.4.1")),(tail.band.BAND/"locked",[.005],("1.15.0","2.3.6")),(tail.band.ROOT/"graphqec-neighbor-20261215/raw",[.0055],("1.15.0","2.3.6")),(tail.band.HIGH,[.0075],("1.16.0","2.4.1"))]
        rows=[]
        for folder,points,version in panels:
            for row,streams in tail.validate(folder,points,version):
                self.assertEqual(sum(s["shots"] for s in streams),80000)
                self.assertEqual(sum(s["failed_qubits"] for s in streams),row["failed_qubits"])
                self.assertFalse(row["paper_reproduced"])
                rows.append(row)
        self.assertEqual(tail.summary(rows)["points"],6)

    def fixture(self,folder):
        src=tail.band.BAND/"locked"
        run=tail.band.read(src/"run.json")
        data=tail.band.read(src/"metrics.json")
        (folder/"run.json").write_text(json.dumps(run))
        (folder/"metrics.json").write_text(json.dumps(data))
        return run,data

    def test_reject_corruption(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)
            run,data=self.fixture(folder)
            mutations=[lambda r,x:r.update(status="running"),lambda r,x:r.update(stim="1.16.0"),lambda r,x:r["config"]["dataset"].update(error_range=[.001,.008,15]),lambda r,x:x["records"][0].update(author_failed_qubits=37035),lambda r,x:x["records"][0]["ranks"][0].update(seed=424243),lambda r,x:x["records"][0]["ranks"][0]["wrong_bits_histogram"].__setitem__(0,0),lambda r,x:x["records"][0].update(per_round=float("nan")),lambda r,x:x["records"].append(copy.deepcopy(x["records"][0]))]
            for mutate in mutations:
                r,x=copy.deepcopy(run),copy.deepcopy(data)
                mutate(r,x)
                (folder/"run.json").write_text(json.dumps(r))
                (folder/"metrics.json").write_text(json.dumps(x))
                with self.assertRaises(ValueError): tail.validate(folder,[.005],("1.15.0","2.3.6"))

    def test_formula_boundaries(self):
        self.assertEqual(tail.band.rate_and_se(80000,0,0),(0,0))
        with self.assertRaises(ValueError): tail.band.rate_and_se(80000,480000,2880000)
        for p,(_,t,rate,_) in tail.REF.items():
            calculated=(1-(1-t/480000)**(1/6))/2
            self.assertAlmostEqual(calculated,rate,places=15,msg=str(p))

    def test_synthetic_nine_cli(self):
        # Constructed temporary inputs exercise orchestration, not archived results.
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            args=[]
            for name,points,version in [("low",[.0035,.004,.0045],("1.16.0","2.4.1")),("locked",[.005],("1.15.0","2.3.6")),("neighbor",[.0055],("1.15.0","2.3.6")),("raw",[.006,.0065,.007],("1.15.0","2.3.6")),("high",[.0075],("1.16.0","2.4.1"))]:
                folder=root/name
                folder.mkdir()
                run,data=self.fixture(folder)
                template=data["records"][0]
                records=[]
                for p in points:
                    row=copy.deepcopy(template)
                    f,t,rate,_=tail.REF[p]
                    row.update(p=p,author_failed_shots=f,author_failed_qubits=t,author_per_round=rate,difference=row["per_round"]-rate)
                    records.append(row)
                run.update(stim=version[0],ldpc=version[1])
                (folder/"run.json").write_text(json.dumps(run))
                (folder/"metrics.json").write_text(json.dumps(dict(records=records)))
                args.extend(["--"+name,str(folder)])
            output=root/"out"/"metrics.json"
            subprocess.run([sys.executable,"-B",tail.__file__,*args,"--output",str(output)],check=True)
            result=json.loads(output.read_text())
            self.assertEqual(len(result["records"]),9)
            self.assertEqual(len(result["streams"]),72)
            self.assertEqual(result["summary"]["shots"],720000)
            self.assertEqual(sorted(x["points"] for x in result["by_version"].values()),[4,5])
            self.assertFalse(result["paper_reproduced"])
            for path in [output,output.with_name("comparison.csv")]:
                payload=path.read_bytes()
                self.assertNotIn(b"\r",payload)
                self.assertTrue(payload.endswith(b"\n"))
                self.assertNotIn(b"NaN",payload)
                self.assertNotIn(str(root).encode(),payload)

if __name__=="__main__": unittest.main()
