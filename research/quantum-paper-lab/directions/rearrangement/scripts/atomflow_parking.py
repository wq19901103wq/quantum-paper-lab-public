"""Run the Fig. 7 sorter with reversed parking priority in a temporary source copy."""
import hashlib
import json
from pathlib import Path
import tempfile

import atomflow_grid as grid

# At the destination assignment only, reverse priority within each four-column
# margin. Keep each selected list monotone so that simultaneous tones do not cross.
INSERT = """
                    if (vertical || compZoneACStart != 4 || compZoneACEnd != 20 ||
                        arraySizeAC != 24 || targetGapAC != 1) return false;
                    for (int j=0; j<usedIndices; ++j) {
                        int c = end.colSelection[j];
                        if (c >= 4 && c < 20) return false;
                        end.colSelection[j] = c < 4 ? 3-c : 43-c;
                    }
                    for (int j=1; j<usedIndices; ++j) {
                        int c = end.colSelection[j], k = j;
                        while (k && end.colSelection[k-1] > c) {
                            end.colSelection[k] = end.colSelection[k-1];
                            --k;
                        }
                        end.colSelection[k] = c;
                    }
"""


def simulate(src, ap, images):
    version = '88131be'
    cpp = src/'sortLatticeByRow.cpp'
    hpp = cpp.with_suffix('.hpp')
    for path, digest in zip((cpp, hpp), grid.SORTERS[version]):
        grid.check(path, digest)
    original = json.loads(grid.REFERENCE.read_text())
    source = cpp.read_text()
    marker = '// Preflight the complete move and every capacity constraint'
    if source.count(marker)!=1:
        raise ValueError('ambiguous parking branch')
    with tempfile.TemporaryDirectory() as td:
        temp = Path(td)
        patched = temp/cpp.name
        patched.write_text(source.replace(marker, INSERT+'                    '+marker))
        (temp/hpp.name).write_bytes(hpp.read_bytes())
        grid.SORTERS['inner'] = (hashlib.sha256(patched.read_bytes()).hexdigest(), grid.SORTERS[version][1])
        try:
            actual = grid.simulate(temp, ap, images, 'inner')
        finally:
            del grid.SORTERS['inner']
    if any(actual[key]!=original[key] for key in ('start','goal','paper')):
        raise ValueError('different Figure 7 inputs')
    grid.compare(actual)
    return {k: actual[k] for k in ('moves','executed')}
