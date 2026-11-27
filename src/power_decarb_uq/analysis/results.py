"""Result containers for the three UQ analyses."""

from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd


@dataclass
class ConfidenceIntervalResult:
    """Results from confidence interval analysis"""
    qoi_name: str
    year: int
    scenario: str
    mean: float
    std: float
    ci_lower: float  # 2.5 percentile
    ci_upper: float  # 97.5 percentile
    p5: float
    p25: float
    p50: float  # median
    p75: float
    p95: float
    n_samples: int
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            'qoi_name': self.qoi_name,
            'year': self.year,
            'scenario': self.scenario,
            'mean': self.mean,
            'std': self.std,
            'ci_lower': self.ci_lower,
            'ci_upper': self.ci_upper,
            'p5': self.p5,
            'p25': self.p25,
            'p50': self.p50,
            'p75': self.p75,
            'p95': self.p95,
            'n_samples': self.n_samples
        }


@dataclass
class SobolResult:
    """Results from Sobol sensitivity analysis"""
    qoi_name: str
    year: int
    scenario: str
    first_order: Dict[str, float]  # Normalized S_i for display
    first_order_raw: Dict[str, float]
    first_order_normalized: Dict[str, float]
    total_order: Dict[str, float]  # S_Ti for each parameter
    first_order_sum_raw: float
    normalization_applied: bool
    n_samples: int
    
    def get_sorted_first_order(self, normalized: bool = True) -> List[Tuple[str, float]]:
        """Get first-order indices sorted by importance."""
        values = self.first_order_normalized if normalized else self.first_order_raw
        return sorted(values.items(), key=lambda x: x[1], reverse=True)
    
    def to_dataframe(self) -> pd.DataFrame:
        """Convert to DataFrame."""
        data = []
        for param in self.first_order.keys():
            data.append({
                'Parameter': param,
                'QoI': self.qoi_name,
                'Year': self.year,
                'Scenario': self.scenario,
                'Sobol_S1': self.first_order_normalized[param],
                'Sobol_S1_Raw': self.first_order_raw[param],
                'Sobol_S1_Normalized': self.first_order_normalized[param],
                'Sobol_S1_Sum_Raw': self.first_order_sum_raw,
                'Sobol_S1_Normalization_Applied': self.normalization_applied,
                'Sobol_ST': self.total_order.get(param, np.nan)
            })
        return pd.DataFrame(data)


@dataclass 
class UnivariateEffectResult:
    """Results from univariate effect analysis"""
    qoi_name: str
    year: int
    scenario: str
    param_name: str
    param_values: np.ndarray  # x_i values
    effect_values: np.ndarray  # E[Y | X_i = x_i]
    effect_std: np.ndarray  # Standard deviation of effect
    axis_label: str = ''
    interpretation: str = ''
