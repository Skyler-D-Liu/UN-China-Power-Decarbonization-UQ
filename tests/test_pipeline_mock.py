"""End-to-end smoke test on the mock LEAP backend."""

import os

from power_decarb_uq.pipeline import run_uq_pipeline


def test_pipeline_runs_end_to_end(tmp_path):
    out = tmp_path / "run"
    results = run_uq_pipeline(
        n_mc_samples=20,
        n_sobol_samples=4,
        n_univariate_grid=2,
        n_univariate_samples=2,
        scenario="BAU",
        use_mock=True,
        output_dir=str(out),
    )
    assert results["confidence_intervals"] is not None
    assert set(results["sobol"].total_order) == set(results["sobol"].first_order)
    for name in ("analysis_report.md", "monte_carlo_data.csv", "sobol_indices.csv",
                 "parameter_definitions.csv", "plots/sobol_indices.png"):
        assert os.path.exists(out / name), name
    assert not os.path.exists(out / "checkpoint.pkl")
