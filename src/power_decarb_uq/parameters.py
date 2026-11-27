"""
Uncertain input space: the 20 parameters perturbed in the 2050 CO2 study.

Each parameter is anchored to an expression in the original LEAP area and is
applied through one of four modes:

- ``endpoint_interp``   : replace the endpoint of an ``Interp(...)`` path
- ``path_multiplier``   : scale an entire baseline path by a scalar
- ``growth_multiplier`` : scale the growth-rate nodes of ``GrowthFromYear(...)``
- ``scalar``            : write a single value directly
"""

import logging
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class ParameterDef:
    """Definition of an uncertain parameter."""

    name: str
    display_name: str
    display_name_cn: str = ''
    distribution: str = 'uniform'
    bounds: Tuple[float, float] = (0.0, 1.0)
    default: float = 0.0
    unit: str = ''
    leap_branch: str = ''
    leap_variable: str = ''
    leap_index: int = 0
    priority: int = 0
    description: str = ''
    uncertainty_source: str = ''
    application_mode: str = 'scalar'
    original_expression: str = ''
    endpoint_year: Optional[int] = None
    display_unit: str = ''
    axis_label: str = ''
    interpretation: str = ''


class ParameterSpace:
    """
    20 uncertain parameters for the 2050 CO2 analysis.

    Application modes:
    - endpoint_interp: edit the endpoint value of an Interp(...) expression
    - path_multiplier: multiply the original LEAP path by a scalar
    - growth_multiplier: scale the growth-rate nodes of GrowthFromYear(...)
    - scalar: write a single value directly
    """

    def __init__(self):
        self.parameters: Dict[str, ParameterDef] = {}
        self._define_parameters()

    def _define_parameters(self):
        """Define the complete 20-parameter set."""

        self.parameters = {
            'centralized_solar_cf': ParameterDef(
                name='centralized_solar_cf',
                display_name='Centralized Solar Capacity Factor',
                display_name_cn='集中式光伏容量因子',
                bounds=(0.32, 0.40),
                default=0.32,
                unit='ratio',
                leap_branch=r'Transformation\Electricity Generation\Processes\Centralized Solar',
                leap_variable='Maximum Availability',
                leap_index=5,
                priority=1,
                description='2060 endpoint for the centralized solar maximum availability path.',
                uncertainty_source='China report gives 2060 solar capacity factor values from 32% (BAU) to 40% (AMB).',
                application_mode='endpoint_interp',
                original_expression='Interp(2060,32)',
                endpoint_year=2060,
                display_unit='%',
                axis_label='Centralized solar capacity factor in 2060 (%)',
                interpretation='Endpoint interpolation: this sampled value replaces the 2060 endpoint of the original LEAP solar capacity factor path.'
            ),
            'distributed_solar_cf': ParameterDef(
                name='distributed_solar_cf',
                display_name='Distributed Solar Capacity Factor',
                display_name_cn='分布式光伏容量因子',
                bounds=(0.28, 0.40),
                default=0.32,
                unit='ratio',
                leap_branch=r'Transformation\Electricity Generation\Processes\Distributed Solar',
                leap_variable='Maximum Availability',
                leap_index=5,
                priority=1,
                description='2060 endpoint for the distributed solar maximum availability path.',
                uncertainty_source='Derived from the report solar range, with a slightly more conservative lower bound for distributed solar.',
                application_mode='endpoint_interp',
                original_expression='Interp(2060,32)',
                endpoint_year=2060,
                display_unit='%',
                axis_label='Distributed solar capacity factor in 2060 (%)',
                interpretation='Endpoint interpolation: this sampled value replaces the 2060 endpoint of the original LEAP distributed solar capacity factor path.'
            ),
            'onshore_wind_centralized_cf': ParameterDef(
                name='onshore_wind_centralized_cf',
                display_name='Onshore Wind (Centralized) Capacity Factor',
                display_name_cn='集中式陆上风电容量因子',
                bounds=(0.32, 0.58),
                default=0.45,
                unit='ratio',
                leap_branch=r'Transformation\Electricity Generation\Processes\Landbased Centralized Wind',
                leap_variable='Maximum Availability',
                leap_index=5,
                priority=1,
                description='2060 endpoint for the centralized onshore wind maximum availability path.',
                uncertainty_source='China report cites an IRENA range of 32% to 58% for onshore wind capacity factor.',
                application_mode='endpoint_interp',
                original_expression='Interp(2060,45)',
                endpoint_year=2060,
                display_unit='%',
                axis_label='Centralized onshore wind capacity factor in 2060 (%)',
                interpretation='Endpoint interpolation: this sampled value replaces the 2060 endpoint of the original LEAP centralized onshore wind capacity factor path.'
            ),
            'onshore_wind_distributed_cf': ParameterDef(
                name='onshore_wind_distributed_cf',
                display_name='Onshore Wind (Distributed) Capacity Factor',
                display_name_cn='分布式陆上风电容量因子',
                bounds=(0.28, 0.55),
                default=0.45,
                unit='ratio',
                leap_branch=r'Transformation\Electricity Generation\Processes\Landbased Distributed Wind',
                leap_variable='Maximum Availability',
                leap_index=5,
                priority=1,
                description='2060 endpoint for the distributed onshore wind maximum availability path.',
                uncertainty_source='Derived from the report onshore wind range, with a slightly more conservative lower bound for distributed wind.',
                application_mode='endpoint_interp',
                original_expression='Interp(2060,45)',
                endpoint_year=2060,
                display_unit='%',
                axis_label='Distributed onshore wind capacity factor in 2060 (%)',
                interpretation='Endpoint interpolation: this sampled value replaces the 2060 endpoint of the original LEAP distributed onshore wind capacity factor path.'
            ),
            'offshore_wind_cf': ParameterDef(
                name='offshore_wind_cf',
                display_name='Offshore Wind Capacity Factor',
                display_name_cn='海上风电容量因子',
                bounds=(0.43, 0.60),
                default=0.50,
                unit='ratio',
                leap_branch=r'Transformation\Electricity Generation\Processes\Offshore Wind',
                leap_variable='Maximum Availability',
                leap_index=5,
                priority=1,
                description='2060 endpoint for the offshore wind maximum availability path.',
                uncertainty_source='China report cites an IRENA range of 43% to 60% for offshore wind capacity factor.',
                application_mode='endpoint_interp',
                original_expression='Interp(2060,60)',
                endpoint_year=2060,
                display_unit='%',
                axis_label='Offshore wind capacity factor in 2060 (%)',
                interpretation='Endpoint interpolation: this sampled value replaces the 2060 endpoint of the original LEAP offshore wind capacity factor path.'
            ),
            'hydro_cf': ParameterDef(
                name='hydro_cf',
                display_name='Hydropower Capacity Factor',
                display_name_cn='水电容量因子',
                bounds=(0.55, 0.80),
                default=0.55,
                unit='ratio',
                leap_branch=r'Transformation\Electricity Generation\Processes\Hydro',
                leap_variable='Maximum Availability',
                leap_index=5,
                priority=1,
                description='2060 endpoint for the hydropower maximum availability path.',
                uncertainty_source='China report uses 55% in BAU and 80% in AMB, reflecting climate and hydrology uncertainty.',
                application_mode='endpoint_interp',
                original_expression='Interp(2060,55)',
                endpoint_year=2060,
                display_unit='%',
                axis_label='Hydropower capacity factor in 2060 (%)',
                interpretation='Endpoint interpolation: this sampled value replaces the 2060 endpoint of the original LEAP hydropower capacity factor path.'
            ),
            'nuclear_cf': ParameterDef(
                name='nuclear_cf',
                display_name='Nuclear Capacity Factor',
                display_name_cn='核电容量因子',
                bounds=(0.872, 0.927),
                default=0.927,
                unit='ratio',
                leap_branch=r'Transformation\Electricity Generation\Processes\Nuclear',
                leap_variable='Maximum Availability',
                leap_index=5,
                priority=1,
                description='2060 endpoint for the nuclear maximum availability path.',
                uncertainty_source='The original model uses 87.2% in 2023 and the report uses 92.7% as the higher future value.',
                application_mode='endpoint_interp',
                original_expression='Interp(2060,92.7)',
                endpoint_year=2060,
                display_unit='%',
                axis_label='Nuclear capacity factor in 2060 (%)',
                interpretation='Endpoint interpolation: this sampled value replaces the 2060 endpoint of the original LEAP nuclear capacity factor path.'
            ),
            'coal_capacity_mult': ParameterDef(
                name='coal_capacity_mult',
                display_name='Coal Capacity Path Multiplier',
                display_name_cn='煤电装机路径乘数',
                bounds=(0.6, 1.1),
                default=1.0,
                unit='multiplier',
                leap_branch=r'Transformation\Electricity Generation\Processes\Coal Steam',
                leap_variable='Exogenous Capacity',
                leap_index=4,
                priority=1,
                description='Multiplier applied to the entire original coal capacity path.',
                uncertainty_source='Derived from the report coal pathway contrast between 420 GW and 252 GW by 2060.',
                application_mode='path_multiplier',
                original_expression='Interp(2025,1270,2030,1350,2035,1161.5,2040,973.4,2050,632,2060,420)',
                display_unit='x',
                axis_label='Coal capacity path multiplier (1.0 = baseline path)',
                interpretation='Path multiplier: 1.0 keeps the original LEAP coal capacity path, values below or above 1.0 scale the whole path down or up.'
            ),
            'bess_capacity_mult': ParameterDef(
                name='bess_capacity_mult',
                display_name='BESS Capacity Path Multiplier',
                display_name_cn='储能装机路径乘数',
                bounds=(0.7, 1.5),
                default=1.0,
                unit='multiplier',
                leap_branch=r'Transformation\Electricity Generation\Processes\BESS',
                leap_variable='Exogenous Capacity',
                leap_index=4,
                priority=1,
                description='Multiplier applied to the entire original BESS capacity path.',
                uncertainty_source='Derived from the report storage expansion uncertainty and the original LEAP storage pathway.',
                application_mode='path_multiplier',
                original_expression='Interp(2025,44.4,2030,100,2035,200,2040,459.8,2050,1067.4,2060,2260)',
                display_unit='x',
                axis_label='BESS capacity path multiplier (1.0 = baseline path)',
                interpretation='Path multiplier: 1.0 keeps the original LEAP BESS capacity path, values below or above 1.0 scale the whole path down or up.'
            ),
            'solar_capacity_mult': ParameterDef(
                name='solar_capacity_mult',
                display_name='Centralized Solar Capacity Path Multiplier',
                display_name_cn='集中式光伏装机路径乘数',
                bounds=(0.7, 1.3),
                default=1.0,
                unit='multiplier',
                leap_branch=r'Transformation\Electricity Generation\Processes\Centralized Solar',
                leap_variable='Exogenous Capacity',
                leap_index=4,
                priority=1,
                description='Multiplier applied to the entire original centralized solar capacity path.',
                uncertainty_source='Derived from the report solar build-out uncertainty and the original LEAP solar deployment path.',
                application_mode='path_multiplier',
                original_expression='Interp(2024,511,2025,537.9,2030,760,2060,1500)',
                display_unit='x',
                axis_label='Centralized solar capacity path multiplier (1.0 = baseline path)',
                interpretation='Path multiplier: 1.0 keeps the original LEAP centralized solar capacity path, values below or above 1.0 scale the whole path down or up.'
            ),
            'solar_capex_mult': ParameterDef(
                name='solar_capex_mult',
                display_name='Solar CAPEX Path Multiplier',
                display_name_cn='光伏资本成本路径乘数',
                bounds=(0.5, 1.3),
                default=1.0,
                unit='multiplier',
                leap_branch=r'Transformation\Electricity Generation\Processes\Centralized Solar',
                leap_variable='Capital Cost',
                leap_index=16,
                priority=2,
                description='Multiplier applied to the entire original solar CAPEX path.',
                uncertainty_source='Derived from the report and literature on solar learning-curve uncertainty.',
                application_mode='path_multiplier',
                original_expression='Interp(2025,556,2030,426,2035,407,2040,388,2045,369,2050,350)',
                display_unit='x',
                axis_label='Solar CAPEX path multiplier (1.0 = baseline path)',
                interpretation='Path multiplier: 1.0 keeps the original LEAP solar capital cost path, values below or above 1.0 scale the whole path down or up.'
            ),
            'wind_capex_mult': ParameterDef(
                name='wind_capex_mult',
                display_name='Onshore Wind CAPEX Path Multiplier',
                display_name_cn='陆上风电资本成本路径乘数',
                bounds=(0.6, 1.3),
                default=1.0,
                unit='multiplier',
                leap_branch=r'Transformation\Electricity Generation\Processes\Landbased Centralized Wind',
                leap_variable='Capital Cost',
                leap_index=16,
                priority=2,
                description='Multiplier applied to the entire original onshore wind CAPEX path.',
                uncertainty_source='Derived from the report and literature on wind capital cost uncertainty.',
                application_mode='path_multiplier',
                original_expression='Interp(2025,985,2030,776,2035,737,2040,698,2045,660,2050,621)',
                display_unit='x',
                axis_label='Onshore wind CAPEX path multiplier (1.0 = baseline path)',
                interpretation='Path multiplier: 1.0 keeps the original LEAP onshore wind capital cost path, values below or above 1.0 scale the whole path down or up.'
            ),
            'bess_capex_mult': ParameterDef(
                name='bess_capex_mult',
                display_name='BESS CAPEX Path Multiplier',
                display_name_cn='储能资本成本路径乘数',
                bounds=(0.4, 1.5),
                default=1.0,
                unit='multiplier',
                leap_branch=r'Transformation\Electricity Generation\Processes\BESS',
                leap_variable='Capital Cost',
                leap_index=16,
                priority=2,
                description='Multiplier applied to the entire original BESS CAPEX path.',
                uncertainty_source='Derived from high uncertainty in storage cost trajectories and the original LEAP BESS cost path.',
                application_mode='path_multiplier',
                original_expression='Interp(2025,998,2030,786,2035,738,2040,688,2045,639,2050,590)',
                display_unit='x',
                axis_label='BESS CAPEX path multiplier (1.0 = baseline path)',
                interpretation='Path multiplier: 1.0 keeps the original LEAP BESS capital cost path, values below or above 1.0 scale the whole path down or up.'
            ),
            'nuclear_capex_mult': ParameterDef(
                name='nuclear_capex_mult',
                display_name='Nuclear CAPEX Path Multiplier',
                display_name_cn='核电资本成本路径乘数',
                bounds=(0.8, 2.0),
                default=1.0,
                unit='multiplier',
                leap_branch=r'Transformation\Electricity Generation\Processes\Nuclear',
                leap_variable='Capital Cost',
                leap_index=16,
                priority=2,
                description='Multiplier applied to the entire original nuclear CAPEX path.',
                uncertainty_source='Derived from the report and common nuclear cost overrun risk.',
                application_mode='path_multiplier',
                original_expression='Interp(2025,2112,2030,2090,2035,2019,2040,1949,2045,1878,2050,1808)',
                display_unit='x',
                axis_label='Nuclear CAPEX path multiplier (1.0 = baseline path)',
                interpretation='Path multiplier: 1.0 keeps the original LEAP nuclear capital cost path, values below or above 1.0 scale the whole path down or up.'
            ),
            'offshore_wind_capex_mult': ParameterDef(
                name='offshore_wind_capex_mult',
                display_name='Offshore Wind CAPEX Multiplier',
                display_name_cn='海上风电资本成本乘数',
                bounds=(0.5, 1.4),
                default=1.0,
                unit='multiplier',
                leap_branch=r'Transformation\Electricity Generation\Processes\Offshore Wind',
                leap_variable='Capital Cost',
                leap_index=16,
                priority=2,
                description='Multiplier applied to the original offshore wind capital cost value.',
                uncertainty_source='Derived from the report and the policy-sensitive economics of offshore wind.',
                application_mode='path_multiplier',
                original_expression='1691',
                display_unit='x',
                axis_label='Offshore wind CAPEX multiplier (1.0 = baseline value)',
                interpretation='Path multiplier: 1.0 keeps the original LEAP offshore wind capital cost value, values below or above 1.0 scale it down or up.'
            ),
            'interest_rate': ParameterDef(
                name='interest_rate',
                display_name='Discount Rate',
                display_name_cn='折现率',
                bounds=(0.025, 0.06),
                default=0.035,
                unit='ratio',
                leap_branch=r'Transformation\Electricity Generation\Processes\Centralized Solar',
                leap_variable='Interest Rate',
                leap_index=3,
                priority=2,
                description='Discount rate used in LEAP cost calculations.',
                uncertainty_source='The report uses 3.5% as the base value; this range reflects financing uncertainty.',
                application_mode='scalar',
                original_expression='DiscountRate',
                display_unit='%',
                axis_label='Discount rate (%)',
                interpretation='Scalar parameter: this sampled value directly replaces the LEAP interest or discount rate.'
            ),
            'gdp_mult': ParameterDef(
                name='gdp_mult',
                display_name='GDP Growth Path Multiplier',
                display_name_cn='GDP 增长路径乘数',
                bounds=(0.8, 1.2),
                default=1.0,
                unit='multiplier',
                leap_branch=r'Key Assumptions\GDP',
                leap_variable='Activity Level',
                leap_index=1,
                priority=3,
                description='Multiplier applied to all nodes of the original GDP growth-rate path.',
                uncertainty_source='The report provides a baseline growth path; this range reflects macroeconomic uncertainty around that path.',
                application_mode='growth_multiplier',
                original_expression='GrowthFromYear(2023,4.548%,2036,3.067%,2051,2.850%)',
                display_unit='x',
                axis_label='GDP growth path multiplier (1.0 = baseline growth rates)',
                interpretation='Growth-rate multiplier: 1.2 means each baseline GDP growth-rate node is increased by 20%, not that GDP level itself rises by 20%.'
            ),
            'population_mult': ParameterDef(
                name='population_mult',
                display_name='Population 2050 Node Multiplier',
                display_name_cn='2050 年人口节点乘数',
                bounds=(0.95, 1.02),
                default=1.0,
                unit='multiplier',
                leap_branch=r'Key Assumptions\Population',
                leap_variable='Activity Level',
                leap_index=1,
                priority=3,
                description='Multiplier applied only to the 2050 population node of the original population path.',
                uncertainty_source='The report gives a 2050 baseline population but not a full uncertainty range; this multiplier follows the previously agreed conservative range.',
                application_mode='endpoint_interp',
                original_expression='Interp(2027,1400,2035,1350,2041,1300,2050,1188,2060,1026)',
                endpoint_year=2050,
                display_unit='x',
                axis_label='Population 2050 node multiplier (1.0 = baseline 2050 population)',
                interpretation='Endpoint interpolation on a multi-knot path: this sampled value rescales only the 2050 population node while preserving the other original LEAP population nodes.'
            ),
            'urbanization_rate': ParameterDef(
                name='urbanization_rate',
                display_name='Urbanization Rate in 2050',
                display_name_cn='2050 年城镇化率',
                bounds=(0.75, 0.85),
                default=0.80,
                unit='ratio',
                leap_branch=r'Key Assumptions\Urbanization',
                leap_variable='Activity Level',
                leap_index=1,
                priority=3,
                description='2050 endpoint for the original urbanization path.',
                uncertainty_source='The report and original LEAP model both use 80% as the baseline 2050 urbanization target; this range reflects policy uncertainty.',
                application_mode='endpoint_interp',
                original_expression='Interp(2050,80%)',
                endpoint_year=2050,
                display_unit='%',
                axis_label='Urbanization rate in 2050 (%)',
                interpretation='Endpoint interpolation: this sampled value replaces the 2050 endpoint of the original LEAP urbanization path.'
            ),
            'ng_capacity_mult': ParameterDef(
                name='ng_capacity_mult',
                display_name='Natural Gas Capacity Path Multiplier',
                display_name_cn='天然气装机路径乘数',
                bounds=(0.6, 1.2),
                default=1.0,
                unit='multiplier',
                leap_branch=r'Transformation\Electricity Generation\Processes\NG Steam',
                leap_variable='Exogenous Capacity',
                leap_index=4,
                priority=3,
                description='Multiplier applied to the entire original natural gas capacity path.',
                uncertainty_source='Derived from the report natural gas pathway contrast between 196 GW and 117.6 GW by 2060.',
                application_mode='path_multiplier',
                original_expression='Interp(2024,114.6,2025,160,2030,220,2035,272,2040,330,2050,282.6,2060,196)',
                display_unit='x',
                axis_label='Natural gas capacity path multiplier (1.0 = baseline path)',
                interpretation='Path multiplier: 1.0 keeps the original LEAP natural gas capacity path, values below or above 1.0 scale the whole path down or up.'
            ),
        }

    def get_parameter_names(self) -> List[str]:
        """Get the list of all parameter names."""
        return list(self.parameters.keys())

    def get_parameters_by_priority(self, priority: int) -> Dict[str, ParameterDef]:
        """Get parameters filtered by priority level."""
        return {name: p for name, p in self.parameters.items() if p.priority == priority}

    def get_parameter_bounds(self) -> Dict[str, Tuple[float, float]]:
        """Get parameter bounds."""
        return {name: param.bounds for name, param in self.parameters.items()}

    def get_parameter_defaults(self) -> Dict[str, float]:
        """Get parameter defaults."""
        return {name: param.default for name, param in self.parameters.items()}

    def get_parameter_metadata(self) -> Dict[str, Dict[str, object]]:
        """Get metadata used for visualization and result annotation."""
        metadata = {}
        for name, param in self.parameters.items():
            metadata[name] = {
                'display_name': param.display_name,
                'display_name_cn': param.display_name_cn,
                'axis_label': param.axis_label or param.display_name,
                'interpretation': param.interpretation,
                'display_unit': param.display_unit or param.unit,
                'application_mode': param.application_mode,
                'endpoint_year': param.endpoint_year,
                'original_expression': param.original_expression,
            }
        return metadata

    def sample_parameters(self, n_samples: int, seed: int = None) -> pd.DataFrame:
        """Sample parameter values from uniform distributions."""
        if seed is not None:
            np.random.seed(seed)

        samples = {}
        for name, param in self.parameters.items():
            low, high = param.bounds
            samples[name] = np.random.uniform(low, high, n_samples)

        return pd.DataFrame(samples)

    def sample_lhs(self, n_samples: int, seed: int = None) -> np.ndarray:
        """Sample using Latin Hypercube Sampling."""
        if seed is not None:
            np.random.seed(seed)

        n_params = len(self.parameters)
        param_names = list(self.parameters.keys())

        samples_unit = np.zeros((n_samples, n_params))
        for i in range(n_params):
            cut_points = np.linspace(0, 1, n_samples + 1)
            for j in range(n_samples):
                samples_unit[j, i] = np.random.uniform(cut_points[j], cut_points[j + 1])
            np.random.shuffle(samples_unit[:, i])

        X = np.zeros_like(samples_unit)
        for i, name in enumerate(param_names):
            low, high = self.parameters[name].bounds
            X[:, i] = samples_unit[:, i] * (high - low) + low

        return X

    def to_dataframe(self) -> pd.DataFrame:
        """Convert parameter definitions to a DataFrame."""
        data = []
        for name, param in self.parameters.items():
            data.append({
                'Parameter': name,
                'Display Name': param.display_name,
                'Chinese Name': param.display_name_cn,
                'Distribution': param.distribution,
                'Lower Bound': param.bounds[0],
                'Upper Bound': param.bounds[1],
                'Default': param.default,
                'Unit': param.unit,
                'Display Unit': param.display_unit,
                'Priority': param.priority,
                'LEAP Branch': param.leap_branch,
                'LEAP Variable': param.leap_variable,
                'LEAP Index': param.leap_index,
                'Description': param.description,
                'Uncertainty Source': param.uncertainty_source,
                'Application Mode': param.application_mode,
                'Original Expression': param.original_expression,
                'Endpoint Year': param.endpoint_year,
                'Axis Label': param.axis_label,
                'Interpretation': param.interpretation,
            })
        return pd.DataFrame(data)

    def __len__(self):
        return len(self.parameters)

    def __getitem__(self, name):
        return self.parameters[name]


def _print_summary():
    params = ParameterSpace()
    print(f"Total parameters: {len(params)}")
    print("\n" + "=" * 70)
    print("Parameter Summary by Priority")
    print("=" * 70)

    for priority in [1, 2, 3]:
        priority_params = params.get_parameters_by_priority(priority)
        print(f"\n[Priority {priority}] ({len(priority_params)} parameters)")
        print("-" * 50)
        for name, p in priority_params.items():
            print(f"  {p.display_name_cn or p.display_name}")
            print(f"    Name: {name}")
            print(f"    Range: [{p.bounds[0]}, {p.bounds[1]}] {p.display_unit or p.unit}")
            print(f"    Default: {p.default}")
            print(f"    Mode: {p.application_mode}")
            print()


if __name__ == '__main__':
    _print_summary()
