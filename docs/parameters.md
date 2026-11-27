# Uncertain Parameter Space

All 20 parameters are sampled independently from uniform distributions over the bounds below.
Each one is anchored to an expression in the original LEAP area and applied through one of four modes
(see `src/power_decarb_uq/leap/modifier.py`):

| Mode | Effect on the LEAP expression |
|---|---|
| `endpoint_interp` | Replace the value at the endpoint year of `Interp(...)`; other knots are kept |
| `path_multiplier` | Scale the whole baseline path; `1.0` = original path |
| `growth_multiplier` | Scale every growth-rate node of `GrowthFromYear(...)`; `1.2` = each rate +20% |
| `scalar` | Write the value directly |

## Capacity factors (2060 endpoint)

| Symbol | Description | Bounds | Mode | LEAP branch / variable | Source of range |
|---|---|---|---|---|---|
| `centralized_solar_cf` | Centralized Solar Capacity Factor | [0.32, 0.4] | `endpoint_interp` | `Transformation\Electricity Generation\Processes\Centralized Solar` / Maximum Availability | China report gives 2060 solar capacity factor values from 32% (BAU) to 40% (AMB). |
| `distributed_solar_cf` | Distributed Solar Capacity Factor | [0.28, 0.4] | `endpoint_interp` | `Transformation\Electricity Generation\Processes\Distributed Solar` / Maximum Availability | Derived from the report solar range, with a slightly more conservative lower bound for distributed solar. |
| `onshore_wind_centralized_cf` | Onshore Wind (Centralized) Capacity Factor | [0.32, 0.58] | `endpoint_interp` | `Transformation\Electricity Generation\Processes\Landbased Centralized Wind` / Maximum Availability | China report cites an IRENA range of 32% to 58% for onshore wind capacity factor. |
| `onshore_wind_distributed_cf` | Onshore Wind (Distributed) Capacity Factor | [0.28, 0.55] | `endpoint_interp` | `Transformation\Electricity Generation\Processes\Landbased Distributed Wind` / Maximum Availability | Derived from the report onshore wind range, with a slightly more conservative lower bound for distributed wind. |
| `offshore_wind_cf` | Offshore Wind Capacity Factor | [0.43, 0.6] | `endpoint_interp` | `Transformation\Electricity Generation\Processes\Offshore Wind` / Maximum Availability | China report cites an IRENA range of 43% to 60% for offshore wind capacity factor. |
| `hydro_cf` | Hydropower Capacity Factor | [0.55, 0.8] | `endpoint_interp` | `Transformation\Electricity Generation\Processes\Hydro` / Maximum Availability | China report uses 55% in BAU and 80% in AMB, reflecting climate and hydrology uncertainty. |
| `nuclear_cf` | Nuclear Capacity Factor | [0.872, 0.927] | `endpoint_interp` | `Transformation\Electricity Generation\Processes\Nuclear` / Maximum Availability | The original model uses 87.2% in 2023 and the report uses 92.7% as the higher future value. |

## Installed-capacity path multipliers

| Symbol | Description | Bounds | Mode | LEAP branch / variable | Source of range |
|---|---|---|---|---|---|
| `coal_capacity_mult` | Coal Capacity Path Multiplier | [0.6, 1.1] | `path_multiplier` | `Transformation\Electricity Generation\Processes\Coal Steam` / Exogenous Capacity | Derived from the report coal pathway contrast between 420 GW and 252 GW by 2060. |
| `bess_capacity_mult` | BESS Capacity Path Multiplier | [0.7, 1.5] | `path_multiplier` | `Transformation\Electricity Generation\Processes\BESS` / Exogenous Capacity | Derived from the report storage expansion uncertainty and the original LEAP storage pathway. |
| `solar_capacity_mult` | Centralized Solar Capacity Path Multiplier | [0.7, 1.3] | `path_multiplier` | `Transformation\Electricity Generation\Processes\Centralized Solar` / Exogenous Capacity | Derived from the report solar build-out uncertainty and the original LEAP solar deployment path. |
| `ng_capacity_mult` | Natural Gas Capacity Path Multiplier | [0.6, 1.2] | `path_multiplier` | `Transformation\Electricity Generation\Processes\NG Steam` / Exogenous Capacity | Derived from the report natural gas pathway contrast between 196 GW and 117.6 GW by 2060. |

## Capital-cost (CAPEX) path multipliers

| Symbol | Description | Bounds | Mode | LEAP branch / variable | Source of range |
|---|---|---|---|---|---|
| `solar_capex_mult` | Solar CAPEX Path Multiplier | [0.5, 1.3] | `path_multiplier` | `Transformation\Electricity Generation\Processes\Centralized Solar` / Capital Cost | Derived from the report and literature on solar learning-curve uncertainty. |
| `wind_capex_mult` | Onshore Wind CAPEX Path Multiplier | [0.6, 1.3] | `path_multiplier` | `Transformation\Electricity Generation\Processes\Landbased Centralized Wind` / Capital Cost | Derived from the report and literature on wind capital cost uncertainty. |
| `bess_capex_mult` | BESS CAPEX Path Multiplier | [0.4, 1.5] | `path_multiplier` | `Transformation\Electricity Generation\Processes\BESS` / Capital Cost | Derived from high uncertainty in storage cost trajectories and the original LEAP BESS cost path. |
| `nuclear_capex_mult` | Nuclear CAPEX Path Multiplier | [0.8, 2] | `path_multiplier` | `Transformation\Electricity Generation\Processes\Nuclear` / Capital Cost | Derived from the report and common nuclear cost overrun risk. |
| `offshore_wind_capex_mult` | Offshore Wind CAPEX Multiplier | [0.5, 1.4] | `path_multiplier` | `Transformation\Electricity Generation\Processes\Offshore Wind` / Capital Cost | Derived from the report and the policy-sensitive economics of offshore wind. |

## Macro-economic drivers

| Symbol | Description | Bounds | Mode | LEAP branch / variable | Source of range |
|---|---|---|---|---|---|
| `interest_rate` | Discount Rate | [0.025, 0.06] | `scalar` | `Transformation\Electricity Generation\Processes\Centralized Solar` / Interest Rate | The report uses 3.5% as the base value; this range reflects financing uncertainty. |
| `gdp_mult` | GDP Growth Path Multiplier | [0.8, 1.2] | `growth_multiplier` | `Key Assumptions\GDP` / Activity Level | The report provides a baseline growth path; this range reflects macroeconomic uncertainty around that path. |
| `population_mult` | Population 2050 Node Multiplier | [0.95, 1.02] | `endpoint_interp` | `Key Assumptions\Population` / Activity Level | The report gives a 2050 baseline population but not a full uncertainty range; this multiplier follows the previously agreed conservative range. |
| `urbanization_rate` | Urbanization Rate in 2050 | [0.75, 0.85] | `endpoint_interp` | `Key Assumptions\Urbanization` / Activity Level | The report and original LEAP model both use 80% as the baseline 2050 urbanization target; this range reflects policy uncertainty. |
