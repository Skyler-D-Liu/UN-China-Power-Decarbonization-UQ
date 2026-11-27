"""Figures: QoI distribution, Sobol indices, univariate effect curves."""

import logging
from typing import Dict, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from .analysis.results import ConfidenceIntervalResult, SobolResult, UnivariateEffectResult  # noqa: E402

logger = logging.getLogger(__name__)


class SensitivityVisualizer:
    """Visualization tools for sensitivity analysis results"""

    @staticmethod
    def _infer_qoi_axis_label(ci_result: ConfidenceIntervalResult) -> str:
        """Infer a human-readable x-axis label with units when possible."""
        if 'CO2 Emissions' in ci_result.qoi_name:
            return 'Power-Sector CO₂ Equivalent Emissions (Mt CO2e)'
        return ci_result.qoi_name
    
    @staticmethod
    def plot_sobol_indices(sobol_result: SobolResult,
                          figsize: Tuple[int, int] = (14, 8),
                          save_path: str = None) -> plt.Figure:
        """
        Plot Sobol sensitivity indices
        
        Creates side-by-side bar charts for first-order and total-order indices.
        Higher bars indicate parameters that contribute more to output variance.
        """
        fig, axes = plt.subplots(1, 2, figsize=figsize)
        
        # Sort by raw first-order index for display.
        sorted_params = sobol_result.get_sorted_first_order(normalized=False)
        params = [p[0] for p in sorted_params]
        s1_values = [p[1] for p in sorted_params]
        st_values = [sobol_result.total_order[p] for p in params]
        
        x = np.arange(len(params))
        
        # First-order indices
        ax1 = axes[0]
        colors = plt.cm.Blues(np.linspace(0.4, 0.9, len(params)))[::-1]
        bars1 = ax1.barh(x, s1_values, color=colors)
        ax1.set_yticks(x)
        ax1.set_yticklabels(params, fontsize=9)
        ax1.set_xlabel('First-Order Sobol Index (S1, raw)')
        ax1.set_title(
            f'First-Order Indices (raw)\n{sobol_result.qoi_name} ({sobol_result.year})'
        )
        ax1.set_xlim(0, max(1.0, max(s1_values) * 1.1) if s1_values else 1.0)
        ax1.invert_yaxis()
        
        # Add value labels
        for bar, val in zip(bars1, s1_values):
            ax1.text(val + 0.01, bar.get_y() + bar.get_height()/2,
                    f'{val:.3f}', va='center', fontsize=8)
        
        # Total-order indices
        ax2 = axes[1]
        colors = plt.cm.Oranges(np.linspace(0.4, 0.9, len(params)))[::-1]
        bars2 = ax2.barh(x, st_values, color=colors)
        ax2.set_yticks(x)
        ax2.set_yticklabels(params, fontsize=9)
        ax2.set_xlabel('Total-Order Sobol Index (ST)')
        ax2.set_title(f'Total-Order Indices (raw)\n{sobol_result.qoi_name} ({sobol_result.year})')
        ax2.set_xlim(0, max(1.0, max(st_values) * 1.1) if st_values else 1.0)
        ax2.invert_yaxis()
        
        for bar, val in zip(bars2, st_values):
            ax2.text(val + 0.01, bar.get_y() + bar.get_height()/2,
                    f'{val:.3f}', va='center', fontsize=8)

        fig.text(
            0.5,
            0.01,
            (
                f"Raw S1 can sum above 1 because finite-sample Monte Carlo estimation introduces noise "
                f"(raw S1 sum = {sobol_result.first_order_sum_raw:.3f})."
            ),
            ha='center',
            fontsize=9
        )
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            logger.info(f"Saved Sobol plot to {save_path}")
        
        return fig
    
    @staticmethod
    def plot_univariate_effects(effects: Dict[str, UnivariateEffectResult],
                                n_cols: int = 4,
                                figsize: Tuple[int, int] = None,
                                save_path: str = None) -> plt.Figure:
        """
        Plot univariate effect curves for all parameters
        
        Shows how output changes as each parameter varies while averaging
        over other parameters. Useful for identifying:
        - Direction of influence (positive/negative)
        - Shape of relationship (linear, nonlinear)
        - Critical thresholds or inflection points
        """
        params = list(effects.keys())
        n_params = len(params)
        n_rows = int(np.ceil(n_params / n_cols))
        
        if figsize is None:
            figsize = (4 * n_cols, 3 * n_rows)
        
        fig, axes = plt.subplots(n_rows, n_cols, figsize=figsize)
        axes = axes.flatten() if n_params > 1 else [axes]
        
        for i, param_name in enumerate(params):
            ax = axes[i]
            effect = effects[param_name]
            
            # Plot main effect curve
            ax.plot(effect.param_values, effect.effect_values, 
                   'b-', linewidth=2, label='E[Y|Xi=x]')
            
            # Add uncertainty band (+/- 1 std)
            ax.fill_between(effect.param_values,
                           effect.effect_values - effect.effect_std,
                           effect.effect_values + effect.effect_std,
                           alpha=0.3, color='blue')
            
            ax.set_xlabel(effect.axis_label or param_name, fontsize=8)
            ax.set_ylabel('E[Y]', fontsize=8)
            ax.tick_params(labelsize=7)
            ax.grid(True, alpha=0.3)
            
            # Add trend indicator
            valid_mask = ~np.isnan(effect.effect_values)
            if np.sum(valid_mask) >= 2:
                vals = effect.effect_values[valid_mask]
                slope = vals[-1] - vals[0]
                trend = "↑" if slope > 0 else "↓" if slope < 0 else "→"
                color = 'red' if slope > 0 else 'green' if slope < 0 else 'gray'
                ax.text(0.95, 0.95, trend, transform=ax.transAxes,
                       fontsize=14, ha='right', va='top', color=color)
        
        # Hide unused subplots
        for i in range(n_params, len(axes)):
            axes[i].set_visible(False)
        
        # Get QoI info from first effect
        first_effect = effects[params[0]]
        plt.suptitle(f'Univariate Effects - {first_effect.qoi_name} ({first_effect.year})',
                    fontsize=12, y=1.02)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            logger.info(f"Saved univariate effects plot to {save_path}")
        
        return fig
    
    @staticmethod
    def plot_output_distribution(Y: np.ndarray,
                                ci_result: ConfidenceIntervalResult,
                                figsize: Tuple[int, int] = (10, 5),
                                save_path: str = None) -> plt.Figure:
        """
        Plot output distribution with confidence intervals
        
        Shows the probability distribution of outputs from Monte Carlo
        simulation, highlighting mean and 95% confidence interval.
        """
        fig, ax = plt.subplots(figsize=figsize)
        
        # Remove NaN values
        Y_valid = Y[~np.isnan(Y)]
        
        if len(Y_valid) > 0:
            # Plot histogram
            ax.hist(Y_valid, bins=50, density=True, alpha=0.7, 
                   color='steelblue', edgecolor='white')
        
        ax.set_ylabel('Density')
        
        # Mark mean
        ax.axvline(ci_result.mean, color='red', linewidth=2, 
                  label=f'Mean: {ci_result.mean:.2e}')
        
        # Mark 95% CI
        ax.axvline(ci_result.ci_lower, color='orange', linewidth=2, 
                  linestyle='--', label=f'2.5%: {ci_result.ci_lower:.2e}')
        ax.axvline(ci_result.ci_upper, color='orange', linewidth=2, 
                  linestyle='--', label=f'97.5%: {ci_result.ci_upper:.2e}')

        # Shade CI region
        ax.axvspan(ci_result.ci_lower, ci_result.ci_upper, 
                  alpha=0.2, color='orange', label='95% CI')
        
        axis_label = SensitivityVisualizer._infer_qoi_axis_label(ci_result)
        ax.set_xlabel(axis_label)
        ax.set_title(
            f'{ci_result.qoi_name} Distribution ({ci_result.scenario}, {ci_result.year})\n'
            f'Mean: {ci_result.mean:.2e}, 95% CI: [{ci_result.ci_lower:.2e}, {ci_result.ci_upper:.2e}]'
        )
        ax.legend(loc='upper right')
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
            logger.info(f"Saved distribution plot to {save_path}")
        
        return fig
