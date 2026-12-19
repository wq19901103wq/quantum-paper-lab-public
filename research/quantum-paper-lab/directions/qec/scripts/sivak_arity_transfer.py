"""Transfer the Fig. 5b pilot protocol to Fig. 5c at smaller control counts."""
import numpy as np

import sivak_static as sim
from sivak_floor import mechanisms
from sivak_joint import pattern
from sivak_paired import tagged
from sivak_scaling import DATA, read
from sivak_sensitivity import SAMPLES, run

PRIOR = DATA.parent/"rl-qec-paired-20261213"


class Pilot(sim.Memory):
    def __init__(self, d, p):
        super().__init__(d, p)
        raw = read(PRIOR, "joint")
        rows = raw[(raw.mode == "arity") & (raw.P == 30)]
        if not (len(rows) == 10 and np.all(rows.b == 2*rows.a)
                and np.all(rows.a == rows[0].a) and np.all(rows.extra_factor == rows[0].extra_factor)):
            raise ValueError("Inconsistent P=30 calibration")
        self.model.irreducible_error[:] = rows[0].a*(pattern(self, 2)/.001)
        self.model.omega *= rows[0].extra_factor
        self.labelled = tagged(self, "arity")

    def initial_baseline(self, agent):
        rng = np.random.default_rng(80_000_000+10_000*self.d)
        z = rng.standard_normal((sim.BATCH, len(agent.mu)))
        return self.batch_rewards(agent.mu + agent.std*z, 81_000_000+10_000*self.d).mean(0)

    def measure(self, rates, epoch, seed, *, shots=None):
        if shots is None:
            shots = 2**20 if epoch == sim.EPOCHS else SAMPLES[self.d]
        point = super().measure(rates, epoch, seed, shots=shots)
        return dict(point, plain_x=point["physical"], physical=mechanisms(self.labelled, rates))


if __name__ == "__main__":
    run(Pilot, __doc__)
