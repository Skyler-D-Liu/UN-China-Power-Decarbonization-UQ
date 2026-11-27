"""Markdown report summarising an analysis run."""

import logging
import os
from datetime import datetime
from typing import Dict

from .parameters import ParameterSpace

logger = logging.getLogger(__name__)


def generate_report(output_dir: str,
                    params: ParameterSpace,
                    qoi_name: str,
                    year: int,
                    scenario: str,
                    results: Dict,
                    n_evaluations: int):
    """
    Generate Markdown analysis report
    """
    report_path = os.path.join(output_dir, 'analysis_report.md')
    
    ci = results.get('confidence_intervals')
    sobol = results.get('sobol')
    
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("# LEAP Direct Monte Carlo Uncertainty Quantification Report\n\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        
        f.write("## Executive Summary\n\n")
        f.write(f"This analysis quantifies uncertainty in **{qoi_name}** ")
        f.write(f"for year **{year}** under the **{scenario}** scenario.\n\n")
        f.write("**Method:** Direct Monte Carlo simulation\n\n")
        
        if ci:
            f.write(f"**Key Result:** {qoi_name} = {ci.mean:.4e} ")
            f.write(f"(95% CI: [{ci.ci_lower:.4e}, {ci.ci_upper:.4e}])\n\n")
        
        f.write(f"**Total LEAP Evaluations:** {n_evaluations}\n\n")
        
        # Parameter Definitions Table
        f.write("## Parameter Definitions\n\n")
        f.write(f"Total uncertain parameters: **{len(params)}**\n\n")
        f.write("| Parameter | Range | Mode | Endpoint | Interpretation |\n")
        f.write("|-----------|-------|------|----------|----------------|\n")
        for name, pdef in params.parameters.items():
            f.write(f"| {pdef.display_name} | ")
            f.write(f"[{pdef.bounds[0]}, {pdef.bounds[1]}] | ")
            f.write(f"{pdef.application_mode} | ")
            f.write(f"{pdef.endpoint_year if pdef.endpoint_year is not None else '-'} | ")
            f.write(f"{pdef.interpretation} |\n")
        f.write("\n")
        
        # Confidence Intervals
        if ci:
            f.write("## Output Uncertainty (Confidence Intervals)\n\n")
            f.write("| Statistic | Value |\n")
            f.write("|-----------|-------|\n")
            f.write(f"| Mean | {ci.mean:.4e} |\n")
            f.write(f"| Std Dev | {ci.std:.4e} |\n")
            f.write(f"| 2.5% | {ci.ci_lower:.4e} |\n")
            f.write(f"| 25% | {ci.p25:.4e} |\n")
            f.write(f"| 50% (Median) | {ci.p50:.4e} |\n")
            f.write(f"| 75% | {ci.p75:.4e} |\n")
            f.write(f"| 97.5% | {ci.ci_upper:.4e} |\n")
            f.write(f"| N Samples | {ci.n_samples} |\n\n")
        
        # Sobol Indices
        if sobol:
            f.write("## Parameter Sensitivity (Sobol Indices)\n\n")
            f.write(f"Raw first-order Sobol sum: **{sobol.first_order_sum_raw:.4f}**  \n")
            if sobol.normalization_applied:
                f.write(
                    "Tables and plots below use **raw** Sobol indices. "
                    "A normalized first-order reference column is included because the raw S1 values do not sum to 1.\n\n"
                )
            else:
                f.write(
                    "Tables and plots below use **raw** Sobol indices. "
                    "The normalized reference column matches the raw S1 values because the raw first-order column already sums to 1.\n\n"
                )

            f.write("| Parameter | First-Order (S1, raw) | Total-Order (ST, raw) | First-Order (S1, normalized reference) |\n")
            f.write("|-----------|------------------------|-----------------------|-----------------------------------------|\n")
            
            sorted_params = sobol.get_sorted_first_order(normalized=False)
            for param, s1_raw in sorted_params:
                st = sobol.total_order[param]
                s1_norm = sobol.first_order_normalized[param]
                f.write(f"| {param} | {s1_raw:.4f} | {st:.4f} | {s1_norm:.4f} ({s1_norm*100:.1f}%) |\n")
            
            f.write("\n## Key Findings\n\n")
            top_5 = sorted_params[:5]
            f.write("### Top 5 Most Influential Parameters\n\n")
            for i, (param, val) in enumerate(top_5, 1):
                f.write(f"{i}. **{param}**: raw first-order S1 = {val:.4f}\n")
        
        f.write("\n### Interpretation\n\n")
        f.write("- **First-order index (S1)**: Measures the main effect of each parameter\n")
        f.write("- **Total-order index (ST)**: Includes interaction effects with other parameters\n")
        f.write("- **Displayed S1 values** in the Sobol plot and the main report columns are raw first-order indices\n")
        f.write("- **Normalized S1 values** are provided only as a reference column in the table when raw S1 does not sum to 1\n")
        f.write("- Large difference between ST and S1 indicates strong parameter interactions\n")
        f.write("- **Univariate effects**: Show direction and shape of parameter influence\n")
        f.write("- **Multiplier parameters** use 1.0 as the original LEAP baseline path; for example 1.2 means 20% above the baseline path or baseline growth rates\n")
        f.write("- **Top parameter rankings** in this report are based on raw first-order S1 values, matching the Sobol plot\n")
        
        f.write("\n## Output Files\n\n")
        f.write("- `analysis_report.md`: This report\n")
        f.write("- `parameter_definitions.csv`: Parameter definitions\n")
        f.write("- `monte_carlo_data.csv`: Monte Carlo samples and outputs\n")
        f.write("- `sobol_indices.csv`: Sobol sensitivity indices\n")
        f.write("- `univariate_*.csv`: Univariate effect data for each parameter\n")
        f.write("- `plots/output_distribution.png`: Output distribution histogram\n")
        f.write("- `plots/sobol_indices.png`: Sobol indices visualization\n")
        f.write("- `plots/univariate_effects.png`: Univariate effect curves\n")
        f.write("- `mc_cache.pkl`: Cached evaluation data (for reuse)\n")
    
    logger.info(f"Report saved to {report_path}")
