"""Reuse tket passes and check exact circuit semantics up to a global phase."""
import argparse
import json
from pathlib import Path
import numpy as np
from pytket import Circuit
from pytket.passes import FullPeepholeOptimise, RemoveRedundancies, CliffordSimp
from circuit_tasks import unitary_error


def main():
    """在 8 个小电路上复用三种 tket pass，去掉全局相位后核对幺正矩阵。

    保存输入输出电路、门数、深度与最大误差；不包含训练后的 PPO/GNN 选择器。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    circuits = [Circuit(2).H(0).CX(0,1).CX(0,1).H(0),
                Circuit(3).H(0).CX(0,1).Rz(.2,1).CX(1,2).Rx(.3,2).Rz(.4,0)]
    rng = np.random.default_rng(731)
    for _ in range(6):
        c = Circuit(3)
        for _ in range(12):
            a,b = rng.choice(3, 2, replace=False)
            c.Rz(float(rng.random()), int(a)).Rx(float(rng.random()), int(b)).CX(int(a),int(b))
        circuits.append(c)
    rows = []
    for index, circuit in enumerate(circuits):
        initial = circuit.get_unitary()
        for name, pass_type in [("RemoveRedundancies",RemoveRedundancies), ("CliffordSimp",CliffordSimp),
                                ("FullPeepholeOptimise",FullPeepholeOptimise)]:
            output = circuit.copy()
            pass_type().apply(output)
            unitary = output.get_unitary()
            error = unitary_error(initial, unitary)
            assert error < 1e-8, (index,name,error)
            rows.append(dict(circuit=index, method=name, gates_before=circuit.n_gates,
                gates_after=output.n_gates, depth_before=circuit.depth(), depth_after=output.depth(),
                max_unitary_error=error, input_circuit=circuit.to_dict(), output_circuit=output.to_dict()))
    with args.output.open("x") as stream:
        json.dump(dict(scope="tket pass baseline; no trained PPO/GNN pass selector", seed=731, records=rows), stream, indent=2)
    print(f"{len(rows)} pass/circuit combinations preserve unitary semantics.")


if __name__ == "__main__":
    main()
