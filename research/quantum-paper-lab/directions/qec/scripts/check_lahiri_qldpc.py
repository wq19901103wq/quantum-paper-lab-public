"""Optional comparison with the published qLDPC 0.5.0 library."""
import json
from pathlib import Path

import numpy as np
from qldpc.codes import CSSCode
from qldpc.objects import Pauli
import lahiri_gross_basis as gross

if __name__ == '__main__':
    source = Path(__file__).resolve().parents[1]/'results/lahiri-standard-20261216/metrics.json'
    ref = json.loads(source.read_text())['standard_form']
    hx,hz = (np.array([[(r>>q)&1 for q in range(144)] for r in rows])
             for rows in gross.checks())
    code = CSSCode(hx,hz)
    for name,p in [('x',Pauli.X), ('z',Pauli.Z)]:
        rows = np.asarray(code.get_logical_ops(p),dtype=int)
        expected = [[(r>>q)&1 for q in range(144)] for r in ref['logical_'+name+'_int']]
        np.testing.assert_array_equal(rows,expected)
        print(name,rows.shape,'matched')
    word = ''.join(map(str,rows[:,gross.read_flip_literal()].sum(axis=1)%2))
    if word != ref['readout']:
        raise ValueError(word)
    print(word)
