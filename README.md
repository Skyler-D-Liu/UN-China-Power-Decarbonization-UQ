# UN-China-Power-Decarbonization-UQ

**Uncertainty Quantification and Global Sensitivity Analysis of China's Power-Sector Decarbonization with LEAP-NEMO**

This repository contains the code and archived results for a direct Monte Carlo study of how
uncertain techno-economic and macro-economic assumptions propagate to China's power-sector
CO2-equivalent emissions in 2050. We perturb **20 uncertain inputs** of a LEAP-NEMO energy-system
model and evaluate the model directly, without a surrogate, to obtain

1. **Output uncertainty**: the distribution and 95% interval of 2050 emissions;
2. **Global sensitivity**: first-order ($S_i$) and total-order ($S_{T_i}$) Sobol indices (Saltelli estimator);
3. **Main effects**: univariate response curves $f_i(x) = \mathbb{E}[Y \mid X_i = x]$.

<p align="center">
  <img src="results/bau_2050/plots/sobol_indices.png" width="88%" alt="First- and total-order Sobol indices for 2050 power-sector CO2e">
</p>

## Key Findings (BAU scenario, 2050)

| Quantity | Value |
|---|---|
| Mean power-sector emissions | 16.9 Mt CO2e (std 29.6) |
| 95% interval | [0.0, 98.0] Mt CO2e |
| Share of samples at net zero (< 1e-6 Mt) | 53% |
| Dominant driver | GDP growth path: $S_1 = 0.95$, $S_T = 0.99$ |
| Next drivers | Centralized onshore wind capacity factor ($S_T = 0.24$), centralized solar capacity ($S_T = 0.12$) |

In the remaining 47% of samples the power sector still emits up to about 170 Mt CO2e in 2050.
Almost all of that variance traces back to the demand side (GDP growth), not to technology
costs or capacity factors. Cost multipliers and the discount rate have $S_T \approx 0$ in this
configuration. Raw first-order indices sum to 1.27 because of finite-sample noise at $N = 100$;
the CSV reports both raw and normalized values. See [`results/bau_2050/analysis_report.md`](results/bau_2050/analysis_report.md).

## Repository Structure

```
UN-China-Power-Decarbonization-UQ/
├── src/power_decarb_uq/          # Python package
│   ├── config.py                 #   ExperimentConfig: LEAP area, scenarios, horizon
│   ├── parameters.py             #   ParameterSpace: the 20 uncertain inputs and their LEAP anchors
│   ├── leap/                     #   Model backend
│   │   ├── connection.py         #     COM client for LEAP (Windows), recovery and restart logic
│   │   ├── modifier.py           #     Writes samples into LEAP by rewriting branch expressions
│   │   ├── evaluator.py          #     f(theta) -> QoI with a persistent, self-healing session
│   │   └── mock.py               #     Synthetic backend for tests and demo (any OS)
│   ├── analysis/                 #   UQ estimators
│   │   ├── direct_mc.py          #     LHS Monte Carlo, Saltelli-Sobol, univariate effects
│   │   └── results.py            #     Result dataclasses
│   ├── pipeline.py               #   Four-phase workflow with checkpoint/resume
│   ├── reporting.py              #   Markdown report
│   ├── visualization.py          #   Figures
│   └── cli.py                    #   Command-line interface
├── configs/leap_area.json        # LEAP area / scenario configuration
├── scripts/
│   ├── reproduce_bau_2050.py     # Reproduces the main experiment
│   └── run_demo.py               # End-to-end demo on the mock backend
├── results/bau_2050/             # Archived results of the main experiment
├── docs/
│   ├── parameters.md             # Full parameter table with bounds and sources
│   └── leap_nemo_setup.md        # Windows / LEAP / Julia / NEMO runtime setup
├── models/                       # Place the LEAP area file here (not distributed)
└── tests/                        # Unit and end-to-end tests
```

## Installation

```bash
git clone https://github.com/Skyler-D-Liu/UN-China-Power-Decarbonization-UQ.git
cd UN-China-Power-Decarbonization-UQ
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
```

Runs against the real model need Windows, LEAP, Julia 1.9 and NEMO; see
[`docs/leap_nemo_setup.md`](docs/leap_nemo_setup.md) and [`models/README.md`](models/README.md).
The mock backend needs none of these.

## Quick Start

**Demo (any OS, about 5 minutes, illustrative numbers only):**

```bash
python scripts/run_demo.py
```

**Reproduce the main experiment (Windows + LEAP, about 11 h):**

```bash
python scripts/reproduce_bau_2050.py
```

**Custom runs:**

```bash
python -m power_decarb_uq --year 2050 --mc-samples 500 --sobol-samples 100 -o outputs/bau_2050
python -m power_decarb_uq --mc-samples 300 --sobol-samples 50 --univariate-grid 3 -o outputs/fast
python -m power_decarb_uq --skip-mc --skip-univariate -o outputs/bau_2050   # Sobol phase only
python -m power_decarb_uq --help
```

Interrupted runs resume from `<output>/checkpoint.pkl` when the same command is rerun.

**Tests:**

```bash
pytest
```

## Method

**Model and quantity of interest.** The quantity of interest $Y$ is the sum, over all 14 electricity-generation
processes, of the 100-year-GWP direct emissions at the point of emission in the target year (Mt CO2e), read from
LEAP after each full calculation.

**Uncertain inputs.** $\theta \in \mathbb{R}^{20}$ with independent uniform priors whose bounds come from the China
report, IRENA ranges and the original LEAP pathways ([`docs/parameters.md`](docs/parameters.md)):

| Group | # | Examples | Applied as |
|---|---|---|---|
| Capacity factors | 7 | solar, onshore/offshore wind, hydro, nuclear | 2060 endpoint of `Interp(...)` path |
| Installed capacity | 4 | coal, centralized solar, BESS, natural gas | multiplier on whole capacity path |
| Capital cost | 5 | solar, onshore/offshore wind, nuclear, BESS | multiplier on CAPEX path |
| Macro-economic | 4 | GDP growth, population, urbanization, discount rate | growth-rate multiplier / node value / scalar |

Each sample rewrites the anchored LEAP expressions from their saved originals, so the baseline is restored
exactly before every evaluation.

**Estimators.**

| Phase | Design | Model evaluations |
|---|---|---|
| 1. Output uncertainty | Latin hypercube, $N_{MC} = 500$ | 500 |
| 2. Sobol indices | Saltelli pick-freeze, $N = 100$ | $N(2d+2) = 4{,}200$ |
| 3. Main effects | 5-point grid × 20 conditional samples per input | $d \times 5 \times 20 = 2{,}000$ |

First-order: $\hat V_i = \frac{1}{N}\sum f(B)\,[f(A_B^{(i)}) - f(A)]$. Total-order (Jansen):
$\hat V_{T_i} = \frac{1}{2N}\sum [f(A) - f(A_B^{(i)})]^2$. Both are normalized by $\widehat{\mathrm{Var}}[Y]$.

## Configuration

`configs/leap_area.json`:

```json
{
    "leap_model_path": "TEST 24",
    "base_scenario": "Business as Usual",
    "target_scenarios": ["Business as Usual"],
    "base_year": 2023,
    "first_sim_year": 2024,
    "end_year": 2060
}
```

Parameter bounds and LEAP anchors are defined in `src/power_decarb_uq/parameters.py`.

## License

MIT. See [LICENSE](LICENSE).
