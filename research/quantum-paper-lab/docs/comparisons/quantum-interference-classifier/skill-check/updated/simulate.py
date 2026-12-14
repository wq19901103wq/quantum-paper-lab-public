"""Simulate the authors' 2016 QASM with an exact, noiseless statevector."""
from pathlib import Path
import hashlib
import json
import math
import re
import sys

import numpy as np

OUT = Path(__file__).resolve().parent
SRC = Path(sys.argv[1])
TABLE = [[.729, .629, .371], [.913, .547, .453]]
PRINTED = [[-.549,.836],[.053,.999]]
METRICS = ["P(a=0)", "P(c=0|a=0)", "P(c=1|a=0)"]
FIXED = {
    "x": np.array([[0, 1], [1, 0]]),
    "h": np.array([[1, 1], [1, -1]]) / math.sqrt(2),
    "s": np.diag([1, 1j]),
    "t": np.diag([1, np.exp(1j*math.pi/4)]),
    "tdg": np.diag([1, np.exp(-1j*math.pi/4)]),
}

def gate(psi, matrix, target, control=None):
    bit = 1 << target
    for i in range(len(psi)):
        if i & bit or (control is not None and not (i & (1 << control))):
            continue
        psi[[i,i|bit]] = matrix @ psi[[i,i|bit]]

def run(path):
    text = path.read_text()
    n = int(re.search(r'qreg q\[(\d+)\];', text)[1])
    psi = np.zeros(1 << n, dtype=complex)
    psi[0] = 1
    measurements = {}
    ops = 0
    before_final_h = None
    for line in text.splitlines():
        code = line.partition("//")[0].strip().rstrip(";")
        if not code or code.startswith(("qreg", "creg", "include", "barrier")):
            continue
        if code.startswith("measure"):
            q,c = map(int,re.fullmatch(r"measure q\[(\d+)\] -> c\[(\d+)\]",code).groups())
            measurements[q] = c
            continue
        assert not measurements
        op, rest = code.split(" ",1)
        qubits = list(map(int, re.findall(r'q\[(\d+)\]', rest)))
        if op == "cx":
            gate(psi,FIXED["x"],qubits[1],qubits[0])
        elif op.startswith("u3"):
            num, den = re.fullmatch(r'u3\((-?[0-9.]+)/([0-9.]+),0,0\)', op).groups()
            th = float(num) / float(den)
            s,c = math.sin(th/2),math.cos(th/2)
            gate(psi,[[c,-s],[s,c]],qubits[0])
        elif op in FIXED:
            if code == "h q[0]":
                before_final_h = psi.copy()
            gate(psi,FIXED[op],qubits[0])
        else:
            raise ValueError(code)
        ops += 1
    assert measurements == {0:0,1:1,2:2,3:3}
    assert np.isclose(np.vdot(psi,psi),1)
    # After SWAP the data bit is q3. Decode each vector by fixing a,m,c.
    prepped = {}
    for anc in (0,1):
        for m in (0,1):
            pair = 2*before_final_h[[anc+2*m+4*m+d*8 for d in (0,1)]]
            assert max(abs(pair.imag)) < 1e-12
            prepped[f"a{anc}m{m}"] = pair.real.tolist()
    probs = abs(psi)**2
    states = np.arange(len(psi))
    accepted = (states&1) == 0
    pacc = sum(probs[accepted])
    values = [pacc]+[sum(probs[accepted & (((states>>2)&1)==c)])/pacc for c in (0,1)]
    return values, prepped, ops

def analytic(x, training):
    joints = [np.dot(x+t, x+t)/8 for t in training]
    total = sum(joints)
    return np.array([total,*[p/total for p in joints]])

def unit(x):
    return np.array(x)/np.linalg.norm(x)

results = []
for j,target in enumerate(TABLE):
    path = SRC/f"x{j}_class0_classification.qasm"
    values,prep,ops = run(path)
    assert np.allclose(prep["a0m0"],prep["a0m1"],rtol=0,atol=1e-12)
    exact_test = np.array(prep["a0m0"])
    exact_train = [np.array(prep[k]) for k in ("a1m0","a1m1")]
    formula = analytic(exact_test, exact_train)
    assert np.allclose(values,formula,rtol=0,atol=2e-14)
    printed_recipe = analytic(unit(PRINTED[j]),[unit([0,1]),unit([.789,.615])])
    name = ["x′", "x″"][j]
    rows = [{"metric":m, "paper":t, "circuit":float(v), "difference":float(v-t),
             "rounded":format(v,".3f"), "matches_3dp":format(v,".3f")==format(t,".3f")}
             for m,t,v in zip(METRICS,target,values)]
    results.append({"input":name,"qasm":path.name,"qasm_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
                    "unitary_gates":ops,"state_preparation":prep,"rows":rows,
                    "analytic_from_prepared_vectors":formula.tolist(),
                    "analytic_using_eq3_rounded_inputs_renormalized":printed_recipe.tolist()})
    for row in rows:
        print(f"{name}  {row['metric']:13s} paper {row['paper']:.3f}  circuit {row['circuit']:.9f}  delta {row['difference']:+.9f}  match {row['matches_3dp']}")
(OUT/"results.json").write_text(json.dumps(results,indent=2,ensure_ascii=False)+"\n")
