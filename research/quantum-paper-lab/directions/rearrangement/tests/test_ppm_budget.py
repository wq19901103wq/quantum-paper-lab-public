"""Standard-library budget accounting, scheduler examples and replay tests."""
import gzip
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import ppm_budget as P


def record(d='paper-square', L=4, t=0, status='assembled', value=2):
    r = dict(dataset=d,L=L,trial=t,status=status,input_sha256='0'*64)
    if status=='assembled':
        r.update({f:value for f in P.FIELDS})
    return r


class BudgetTests(unittest.TestCase):
    def test_population_and_failures(self):
        rows = [record(t=0,value=2),record(t=1,value=4),record(t=2,status='failed')]
        r = P.summarize(rows)[0]
        self.assertEqual((r['inputs'],r['assembled']), (3,2))
        self.assertEqual((r['steps_mean'],r['steps_sd']), (3,1))
        self.assertAlmostEqual(r['steps_difference'],3-1.98*4)
        self.assertEqual(P.mean_sd([]),(None,None))
        self.assertIsNone(P.summarize([record(status='failed')])[0]['steps_mean'])
        r = P.summarize([record('paper-rect',32,value=37)])[0]
        self.assertEqual(r['steps_minus_text_35'],2)

    def test_validation(self):
        good = [record(t=t) for t in range(2)]
        P.validate(good,2,datasets=('paper-square',),sizes=(4,))
        for bad in (good[:1], [good[0],good[0]], [record(t=0,value=float('nan')),good[1]],
                    [record(t=0,value=-1),good[1]]):
            with self.assertRaises(ValueError):
                P.validate(bad,2,datasets=('paper-square',),sizes=(4,))

    def test_reuse_input_correspondence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            old = [record(d,L,t) for d in P.DATASETS for L in P.SIZES for t in range(100)]
            cases = {P.key(r):dict(dataset=r['dataset'],L=r['L'],trial=r['trial'],
                                  source_sites=[[0,0]],target_sites=[[0,0]],side=1)
                     for r in old}
            folder = root/'results/ppm-20261028'
            folder.mkdir(parents=True)
            (folder/'metrics.json').write_text(P.packed({'records':old}),encoding='utf-8')
            with gzip.open(folder/'cases.jsonl.gz','wt',encoding='utf-8') as f:
                for r in old:
                    f.write(P.packed(dict(case=cases[P.key(r)],record=r))+'\n')
            for d,name,saved in (('paper-square','ppm-square-20261215','paper-square'),
                                 ('paper-rect','ppm-rectangular-20261215','paper-rect-archived')):
                path = root/'results'/name
                path.mkdir()
                rows = [dict(r,dataset=saved) for r in old if r['dataset']==d]
                # Extra rectangular experiments must not enter the reused budget.
                rows.append(dict(record(),dataset='paper-rect-budget'))
                (path/'metrics.json').write_text(P.packed({'records':rows}),encoding='utf-8')
            gen = lambda *k: cases[k]
            reused,_ = P.load_reused(root,gen)
            self.assertEqual(len(reused),1000)
            self.assertEqual(reused[0]['input_sha256'],P.digest(cases[P.key(reused[0])]))
            with self.assertRaises(ValueError):
                P.load_reused(root,lambda *k: dict(cases[k],side=99))

    def test_scheduler_small_cases(self):
        for d in P.DATASETS:
            # L=4 full target is a valid no-deficit board for both implementations.
            side = 7 if d=='paper-square' else 10
            r0 = 1 if d=='paper-square' else 0
            c0 = 1 if d=='paper-square' else 3
            target = [[r,c] for r in range(r0,r0+4) for c in range(c0,c0+4)]
            case = dict(dataset=d,L=4,trial=100,side=side,geometry='compact',
                        source_sites=target,target_sites=target)
            with patch.object(P,'generated_case',return_value=case):
                result = P.evaluate((d,4,100))
            self.assertEqual(result['status'],'assembled')
            self.assertEqual(result['parallel_displacement'],0)
            case['source_sites'] = []
            with patch.object(P,'generated_case',return_value=case):
                result = P.evaluate((d,4,100))
            self.assertIn('insufficient',result['status'])

    def test_full_accounting_replay(self):
        records = [record(d,L,t,status='failed' if t==999 else 'assembled',value=t%7)
                   for d in P.DATASETS for L in P.SIZES for t in range(1000)]
        with tempfile.TemporaryDirectory() as tmp:
            a,b = Path(tmp)/'a/metrics.json',Path(tmp)/'b/metrics.json'
            result = P.write_outputs(a,records,{'test':'synthetic, not simulation'})
            self.assertFalse(result['paper_reproduced'])
            P.main(['--replay',str(a.with_name('counts.jsonl.gz')),'--output',str(b)])
            for name in ('metrics.json','comparison.csv','counts.jsonl.gz'):
                self.assertEqual((a.parent/name).read_bytes(),(b.parent/name).read_bytes())
            self.assertNotIn(b'\r',a.with_name('comparison.csv').read_bytes())
            with gzip.open(a.with_name('counts.jsonl.gz'),'rt') as f:
                self.assertEqual(len([json.loads(line) for line in f]),10000)
            with self.assertRaises(ValueError):
                P.write_outputs(a,records,{})
            a.with_name('counts.jsonl.gz').write_bytes(b'corrupt')
            with self.assertRaises(ValueError):
                P.main(['--replay',str(a.with_name('counts.jsonl.gz')),
                        '--output',str(Path(tmp)/'c/metrics.json')])


if __name__=='__main__':
    unittest.main()
