"""Check the Saltelli estimator against an additive model with known indices."""

import numpy as np

from power_decarb_uq.analysis import DirectMonteCarlo


def test_sobol_recovers_additive_model_indices():
    names = ["x1", "x2", "x3"]
    coeffs = np.array([3.0, 2.0, 1.0])
    bounds = {n: (0.0, 1.0) for n in names}

    def f(theta):
        return float(sum(c * theta[n] for c, n in zip(coeffs, names)))

    mc = DirectMonteCarlo(names, bounds, f)
    res = mc.compute_sobol_indices("y", 2050, "test", n_samples=4000, seed=1, verbose=False)

    expected = coeffs ** 2 / np.sum(coeffs ** 2)  # S_i = S_Ti for additive models
    for n, e in zip(names, expected):
        assert abs(res.first_order_raw[n] - e) < 0.08
        assert abs(res.total_order[n] - e) < 0.08
