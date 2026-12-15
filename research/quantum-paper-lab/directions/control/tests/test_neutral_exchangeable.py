"""Checks for the K=6 exchangeable five-atom phase hull."""
from fractions import Fraction
import itertools,json,math,os,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import neutral_exchangeable as ex

class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR"))
        cls.out=Path(cls.tmp.name)/"a/metrics.json"; cls.res=ex.run(cls.out)
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()
    def test_vertices(self):
        loss={(m,r):m+sum((i+1)*c for i,c in enumerate(r))/10 for m in range(1,6) for r,_ in ex.multisets(6,m)}
        rows=ex.build_vertices(loss); self.assertEqual((len(rows),sum(m for _,m,_ in rows)),(252,6**5))
        r=(3,2,0,0,0,0); nodes=[i for i,c in enumerate(r) for _ in range(c)]
        perms=set(itertools.permutations(nodes)); got=ex.vertex(r,loss)
        for j,n in enumerate((2,3,4,5)):
            tot=cnt=0
            for tup in perms:
                for pos in itertools.combinations(range(5),n):
                    for mask in range(1<<n):
                        a=[tup[pos[k]] for k in range(n) if mask>>k&1]; mm=len(a)
                        if mm: tot+=loss[(mm,tuple(a.count(i) for i in range(6)))]
                        cnt+=1
            self.assertAlmostEqual(got[j],tot/cnt,places=13)
    def test_geometry(self):
        f=ex.find_certificate([[0.]*4,[1.]*4],[.4]*4,[.6]*4); self.assertEqual(f["status"],"feasible")
        m=f["mixture"]; self.assertAlmostEqual(sum(w for _,w in m["weights"]),1,places=12)
        self.assertTrue(all(.4<=v<=.6 for v in m["value"]))
        z=ex.find_certificate([[0.,1.,0.,0.],[1.,0.,0.,0.]],[.15,.15,-.1,-.1],[.25,.25,.1,.1])
        self.assertEqual(z["status"],"infeasible"); self.assertTrue(z["separation"]["verified"])
        self.assertEqual(z["separation"]["vertices_above"],2)
    def test_result(self):
        self.assertEqual(self.res["tolerance"],0.00022184300341296929)
        for mn,data in self.res["models"].items():
            for dt in ("0.05","0.1"):
                e=data["steps"][dt]; c=e["certificate"]; s=c["separation"]; u=e["uniform_crosscheck"]
                self.assertEqual((c["status"],s["verified"],s["vertices_checked"],s["vertices_above"]),("infeasible",True,252,252))
                self.assertTrue(s["gap"]>0 and u["matches_source"] and u["max_abs_error_vs_source"]<=1e-12)
                self.assertFalse(any(u["passed"].values()))
            h=data["step_halving"]; self.assertTrue(h["both_verified"] and h["same_separator_normal"])
            self.assertLess(h["max_vertex_coordinate_change"],1e-6)
    def test_exact_rational(self):
        src=json.loads(ex.SOURCE.read_text()); ref={int(k):Fraction(str(v)) for k,v in src["reference"].items()}
        tol=Fraction(str(src["tolerance"]))
        for mn in ("printed","half"):
            q=src["models"][mn]["grids"]["6"]["fine"]; tab={}
            for z in q["records"]:
                r=[0]*6
                for i,c in z["counts"]: r[i]=c
                tab[(z["m"],tuple(r))]=Fraction(str(z["loss"]))
            d=[Fraction(x) for x in self.res["models"][mn]["steps"]["0.05"]["certificate"]["separation"]["normal"]]
            box=sum(d[j]*(ref[n]+tol if d[j]>=0 else ref[n]-tol) for j,n in enumerate((2,3,4,5))); worst=None
            for r,_ in ex.multisets(6,5):
                me=[Fraction(0)]
                for m in range(1,6):
                    tot=Fraction(0)
                    for s in itertools.product(*(range(c+1) for c in r)):
                        if sum(s)==m: tot+=math.prod(math.comb(a,b) for a,b in zip(r,s))*tab[(m,s)]
                    me.append(tot/math.comb(5,m))
                v=[sum(Fraction(math.comb(n,m),2**n)*me[m] for m in range(1,n+1)) for n in (2,3,4,5)]
                dot=sum(d[j]*v[j] for j in range(4)); worst=dot if worst is None else min(worst,dot)
            self.assertGreater(worst,box)
    def test_cli(self):
        p=Path(self.tmp.name)/"b/metrics.json"; self.assertEqual(ex.run(p),self.res)
        for name in ("metrics.json","comparison.csv"):
            a=(self.out.parent/name).read_bytes(); b=(p.parent/name).read_bytes()
            self.assertEqual(a,b); self.assertNotIn(b"\r",a); self.assertTrue(a.endswith(b"\n"))
        self.assertEqual(len((p.parent/"comparison.csv").read_text().splitlines()),17)

if __name__=="__main__": unittest.main()
