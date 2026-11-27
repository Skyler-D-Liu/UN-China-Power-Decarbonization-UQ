# LEAP Direct Monte Carlo Uncertainty Quantification Report

Generated: 2026-03-24 15:26:42

## Executive Summary

This analysis quantifies uncertainty in **Total CO2 Emissions** for year **2050** under the **Business as Usual** scenario.

**Method:** Direct Monte Carlo simulation

**Key Result:** Total CO2 Emissions = 1.6861e+01 (95% CI: [0.0000e+00, 9.7951e+01])

**Total LEAP Evaluations:** 900

## Parameter Definitions

Total uncertain parameters: **20**

| Parameter | Range | Mode | Endpoint | Interpretation |
|-----------|-------|------|----------|----------------|
| Centralized Solar Capacity Factor | [0.32, 0.4] | endpoint_interp | 2060 | Endpoint interpolation: this sampled value replaces the 2060 endpoint of the original LEAP solar capacity factor path. |
| Distributed Solar Capacity Factor | [0.28, 0.4] | endpoint_interp | 2060 | Endpoint interpolation: this sampled value replaces the 2060 endpoint of the original LEAP distributed solar capacity factor path. |
| Onshore Wind (Centralized) Capacity Factor | [0.32, 0.58] | endpoint_interp | 2060 | Endpoint interpolation: this sampled value replaces the 2060 endpoint of the original LEAP centralized onshore wind capacity factor path. |
| Onshore Wind (Distributed) Capacity Factor | [0.28, 0.55] | endpoint_interp | 2060 | Endpoint interpolation: this sampled value replaces the 2060 endpoint of the original LEAP distributed onshore wind capacity factor path. |
| Offshore Wind Capacity Factor | [0.43, 0.6] | endpoint_interp | 2060 | Endpoint interpolation: this sampled value replaces the 2060 endpoint of the original LEAP offshore wind capacity factor path. |
| Hydropower Capacity Factor | [0.55, 0.8] | endpoint_interp | 2060 | Endpoint interpolation: this sampled value replaces the 2060 endpoint of the original LEAP hydropower capacity factor path. |
| Nuclear Capacity Factor | [0.872, 0.927] | endpoint_interp | 2060 | Endpoint interpolation: this sampled value replaces the 2060 endpoint of the original LEAP nuclear capacity factor path. |
| Coal Capacity Path Multiplier | [0.6, 1.1] | path_multiplier | - | Path multiplier: 1.0 keeps the original LEAP coal capacity path, values below or above 1.0 scale the whole path down or up. |
| BESS Capacity Path Multiplier | [0.7, 1.5] | path_multiplier | - | Path multiplier: 1.0 keeps the original LEAP BESS capacity path, values below or above 1.0 scale the whole path down or up. |
| Centralized Solar Capacity Path Multiplier | [0.7, 1.3] | path_multiplier | - | Path multiplier: 1.0 keeps the original LEAP centralized solar capacity path, values below or above 1.0 scale the whole path down or up. |
| Solar CAPEX Path Multiplier | [0.5, 1.3] | path_multiplier | - | Path multiplier: 1.0 keeps the original LEAP solar capital cost path, values below or above 1.0 scale the whole path down or up. |
| Onshore Wind CAPEX Path Multiplier | [0.6, 1.3] | path_multiplier | - | Path multiplier: 1.0 keeps the original LEAP onshore wind capital cost path, values below or above 1.0 scale the whole path down or up. |
| BESS CAPEX Path Multiplier | [0.4, 1.5] | path_multiplier | - | Path multiplier: 1.0 keeps the original LEAP BESS capital cost path, values below or above 1.0 scale the whole path down or up. |
| Nuclear CAPEX Path Multiplier | [0.8, 2.0] | path_multiplier | - | Path multiplier: 1.0 keeps the original LEAP nuclear capital cost path, values below or above 1.0 scale the whole path down or up. |
| Offshore Wind CAPEX Multiplier | [0.5, 1.4] | path_multiplier | - | Path multiplier: 1.0 keeps the original LEAP offshore wind capital cost value, values below or above 1.0 scale it down or up. |
| Discount Rate | [0.025, 0.06] | scalar | - | Scalar parameter: this sampled value directly replaces the LEAP interest or discount rate. |
| GDP Growth Path Multiplier | [0.8, 1.2] | growth_multiplier | - | Growth-rate multiplier: 1.2 means each baseline GDP growth-rate node is increased by 20%, not that GDP level itself rises by 20%. |
| Population 2050 Node Multiplier | [0.95, 1.02] | endpoint_interp | 2050 | Endpoint interpolation on a multi-knot path: this sampled value rescales only the 2050 population node while preserving the other original LEAP population nodes. |
| Urbanization Rate in 2050 | [0.75, 0.85] | endpoint_interp | 2050 | Endpoint interpolation: this sampled value replaces the 2050 endpoint of the original LEAP urbanization path. |
| Natural Gas Capacity Path Multiplier | [0.6, 1.2] | path_multiplier | - | Path multiplier: 1.0 keeps the original LEAP natural gas capacity path, values below or above 1.0 scale the whole path down or up. |

## Output Uncertainty (Confidence Intervals)

| Statistic | Value |
|-----------|-------|
| Mean | 1.6861e+01 |
| Std Dev | 2.9568e+01 |
| 2.5% | 0.0000e+00 |
| 25% | 3.9935e-14 |
| 50% (Median) | 2.1826e-13 |
| 75% | 2.2050e+01 |
| 97.5% | 9.7951e+01 |
| N Samples | 500 |

## Parameter Sensitivity (Sobol Indices)

Raw first-order Sobol sum: **1.2661**  
Tables and plots below use **raw** Sobol indices. A normalized first-order reference column is included because the raw S1 values do not sum to 1.

| Parameter | First-Order (S1, raw) | Total-Order (ST, raw) | First-Order (S1, normalized reference) |
|-----------|------------------------|-----------------------|-----------------------------------------|
| gdp_mult | 0.9455 | 0.9909 | 0.7468 (74.7%) |
| onshore_wind_centralized_cf | 0.1559 | 0.2379 | 0.1231 (12.3%) |
| solar_capacity_mult | 0.0771 | 0.1183 | 0.0609 (6.1%) |
| onshore_wind_distributed_cf | 0.0461 | 0.0303 | 0.0364 (3.6%) |
| centralized_solar_cf | 0.0289 | 0.0109 | 0.0228 (2.3%) |
| hydro_cf | 0.0120 | 0.0183 | 0.0095 (0.9%) |
| offshore_wind_cf | 0.0007 | 0.0011 | 0.0006 (0.1%) |
| nuclear_cf | 0.0000 | 0.0001 | 0.0000 (0.0%) |
| distributed_solar_cf | 0.0000 | 0.0382 | 0.0000 (0.0%) |
| coal_capacity_mult | 0.0000 | 0.0046 | 0.0000 (0.0%) |
| bess_capacity_mult | 0.0000 | 0.0000 | 0.0000 (0.0%) |
| solar_capex_mult | 0.0000 | 0.0000 | 0.0000 (0.0%) |
| wind_capex_mult | 0.0000 | 0.0000 | 0.0000 (0.0%) |
| bess_capex_mult | 0.0000 | 0.0000 | 0.0000 (0.0%) |
| nuclear_capex_mult | 0.0000 | 0.0000 | 0.0000 (0.0%) |
| offshore_wind_capex_mult | 0.0000 | 0.0000 | 0.0000 (0.0%) |
| interest_rate | 0.0000 | 0.0000 | 0.0000 (0.0%) |
| population_mult | 0.0000 | 0.0026 | 0.0000 (0.0%) |
| urbanization_rate | 0.0000 | 0.0019 | 0.0000 (0.0%) |
| ng_capacity_mult | 0.0000 | 0.0000 | 0.0000 (0.0%) |

## Key Findings

### Top 5 Most Influential Parameters

1. **gdp_mult**: raw first-order S1 = 0.9455
2. **onshore_wind_centralized_cf**: raw first-order S1 = 0.1559
3. **solar_capacity_mult**: raw first-order S1 = 0.0771
4. **onshore_wind_distributed_cf**: raw first-order S1 = 0.0461
5. **centralized_solar_cf**: raw first-order S1 = 0.0289

### Interpretation

- **First-order index (S1)**: Measures the main effect of each parameter
- **Total-order index (ST)**: Includes interaction effects with other parameters
- **Displayed S1 values** in the Sobol plot and the main report columns are raw first-order indices
- **Normalized S1 values** are provided only as a reference column in the table when raw S1 does not sum to 1
- Large difference between ST and S1 indicates strong parameter interactions
- **Univariate effects**: Show direction and shape of parameter influence
- **Multiplier parameters** use 1.0 as the original LEAP baseline path; for example 1.2 means 20% above the baseline path or baseline growth rates
- **Top parameter rankings** in this report are based on raw first-order S1 values, matching the Sobol plot

## Output Files

- `analysis_report.md`: This report
- `parameter_definitions.csv`: Parameter definitions
- `monte_carlo_data.csv`: Monte Carlo samples and outputs
- `sobol_indices.csv`: Sobol sensitivity indices
- `univariate_*.csv`: Univariate effect data for each parameter
- `plots/output_distribution.png`: Output distribution histogram
- `plots/sobol_indices.png`: Sobol indices visualization
- `plots/univariate_effects.png`: Univariate effect curves
- `mc_cache.pkl`: Cached evaluation data (for reuse)
