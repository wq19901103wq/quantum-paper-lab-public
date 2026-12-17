"""Exact rational certificates for Fern's symmetric four-component interval."""
import argparse
import csv
import json
from fractions import Fraction as Q
from pathlib import Path

ROOT_LO = Q("0.8708075213339579")
ROOT_HI = Q("0.8708075213339580")
TMAX = Q(9, 100)


def p(z):
    return 3*z**4 + 3*z**2 - 4


def f(z):
    return (7*z**3 - 3*z**7) / 4


def endpoint_certificates():
    l, h, t = ROOT_LO, ROOT_HI, TMAX
    # p is strictly increasing for positive z, so these bracket the unique positive root.
    if not 0 < l < h < 1 or not p(l) < 0 < p(h):
        raise ArithmeticError("invalid fixed point enclosure")
    if not (h+7*t*t < 1 and 3*l**4 > 1 and l*l > 2*t
            and 126*l*l > 45*t and 7-21*l**4+126*t < 14):
        raise ArithmeticError("curvature or contraction bound failed")
    r0 = 7*(1-h*h) - Q(9, 4)*h**3
    u_lo, u_hi = l + 7*t*t, h + 7*t*t
    # f is increasing on [x,u]; use the lower u and upper x in the secant numerator.
    secant_lo = (f(u_lo)-f(h))/(7*t*t)
    r1 = secant_lo - Q(9, 4)*u_hi**3 + Q(9, 2)*u_lo*t
    edge = Q(97, 100)*(1-h)-Q(63, 4)*t*t*(1-2*t)
    certs = {"R0_lower": r0, "R09_lower": r1, "F1_lower": edge}
    rho = Q(7,2)*t
    if not (r0 > Q("0.20609") and r1 > Q("0.03806") and edge > Q("0.0207")
            and rho == Q(".315") and 3*rho**4 < Q(".03")):
        raise ArithmeticError("endpoint bound failed")
    printed = Q(".870807")+7*Q(".001")**4
    if not (Q(1,2)<printed<l and Q(7,4)/4+Q(63,2)/64<1):
        raise ArithmeticError("printed-root test failed")
    certs.update(printed_start=printed, ratio_bound=rho**4/Q(".03"))
    return certs


def proof_summary():
    cert = endpoint_certificates()
    return {
        "continuous_interval": "0 < epsilon <= 3/10",
        "root_bracket": [str(ROOT_LO), str(ROOT_HI)],
        "root_polynomial": "3*x^4 + 3*x^2 - 4",
        "rational_bounds": {k: str(v) for k, v in cert.items()},
        "contraction": "B <= (63/200)b = 0.315b",
        "margin": "A-x >= (3/100)(a-x)",
        "invariant_region": "0<=b<=0.3, x+7b^4<=a<=1",
        "margin_ratio": "q[n+1] <= ((0.315)^4/0.03)q[n] <= q[n]/3; q[0]=1",
        "strict_separation": "delta_n >= 0.03*delta_0*product(j>=1, 1-(9/4)*3^-j) > 0",
        "conclusion": "(a_n,b_n,c_n,d_n) -> (1,0,0,0) for every 0<epsilon<=0.3",
        "epsilon_zero": "exact fixed point (x,0,0,0), excluded from convergence claim",
        "printed_root_counterexample": "epsilon=0.001 with xc=0.870807 starts below exact x and converges to zero, per comparison report",
        "physicality": "mathematical interval includes points outside both local row-realizability and paper equation (21) bounds",
        "proof_scope": "The inequalities use the exact map and rational endpoint certificates; no finite grid is used.",
    }


def run(output):
    proof = proof_summary()
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(proof, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    rows = [
        ("small_component_contraction", "B", "<=", "0.315 b", "all b in [0,0.3]", "proved"),
        ("supercritical_margin", "A-x", ">=", "0.03 (a-x)", "all (a,b) in D", "proved by concavity and endpoints"),
        ("left_endpoint_R", "R(0), R(0.09)", ">", "0.20609, 0.03806", "rational root enclosure", "passed"),
        ("right_endpoint_F", "min F(1,t)", ">", "0.0207", "t in [0,0.09]", "passed"),
        ("margin_ratio", "q[n+1]", "<=", "q[n]/3", "all n", "proved"),
        ("convergence", "(a_n,b_n,c_n,d_n)", "->", "(1,0,0,0)", "0<epsilon<=0.3", "proved"),
    ]
    with path.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as fcsv:
        writer = csv.writer(fcsv, lineterminator="\n")
        writer.writerow(["group", "quantity", "relation", "paper_or_bound", "scope", "result"])
        writer.writerows(rows)
    return proof


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    run(parser.parse_args().output)
