"""
Reproduce the main experiment: 2050 power-sector CO2 under Business as Usual.

Budget: 500 LHS samples (Phase 1), N=100 Saltelli base samples (Phase 2),
5 grid points x 20 samples per parameter (Phase 3). Outputs are written to
outputs/bau_2050/; the published run is archived under results/bau_2050/.

Usage (from the repository root, on Windows with LEAP installed):
    python scripts/reproduce_bau_2050.py
"""

import os
import sys
import logging
from datetime import datetime

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO_ROOT, 'src'))
os.chdir(REPO_ROOT)

# Configure logging
os.makedirs('logs', exist_ok=True)
log_filename = os.path.join('logs', f'bau_2050_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log')
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(name)s - %(message)s',
    handlers=[
        logging.FileHandler(log_filename, encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

from power_decarb_uq.pipeline import run_uq_pipeline  # noqa: E402


def main():
    """Run direct Monte Carlo UQ analysis for 2050 CO2 emissions"""
    
    print("="*70)
    print("LEAP Direct Monte Carlo Uncertainty Quantification Analysis")
    print("Target: 2050 Total CO2 Emissions")
    print("Method: Direct Monte Carlo Simulation")
    print("="*70)
    
    # Configuration parameters
    config = {
        'qoi_name': 'Total CO2 Emissions',
        'year': 2050,    
        'scenario': 'Business as Usual',
        
        # Monte Carlo sampling settings
        'n_mc_samples': 500,           # Samples for confidence intervals
        'n_sobol_samples': 100,        # Base samples for Sobol (total = N*(2d+2))
        'n_univariate_grid': 5,       # Grid points per parameter
        'n_univariate_samples': 20,    # Samples per grid point
        'output_dir': os.path.join('outputs', 'bau_2050'),
    }
    
    # Calculate expected number of LEAP evaluations
    n_params = 20
    total_sobol = config['n_sobol_samples'] * (2 * n_params + 2)
    total_univariate = n_params * config['n_univariate_grid'] * config['n_univariate_samples']
    total_expected = config['n_mc_samples'] + total_sobol + total_univariate
    
    print("\nConfiguration:")
    print(f"  Quantity of Interest (QoI): {config['qoi_name']}")
    print(f"  Target Year: {config['year']}")
    print(f"  Scenario: {config['scenario']}")
    print(f"  Output Directory: {config['output_dir']}")
    print("\nSampling Settings:")
    print(f"  Monte Carlo samples (CI): {config['n_mc_samples']}")
    print(f"  Sobol base samples: {config['n_sobol_samples']} (total: {total_sobol})")
    print(f"  Univariate grid points: {config['n_univariate_grid']}")
    print(f"  Univariate samples/point: {config['n_univariate_samples']} (total: {total_univariate})")
    print(f"\n  Expected total LEAP evaluations: ~{total_expected}")
    
    # ~6 s per real LEAP evaluation on the reference machine
    est_hours_real = total_expected * 6.0 / 3600

    print("\nEstimated time:")
    print(f"  Real LEAP: ~{est_hours_real:.1f} hours (at ~6 s per evaluation)")
    
    # Confirmation prompt
    print("\n" + "="*70)
    response = input("Press Enter to start analysis (or 'q' to quit)... ")
    if response.lower() == 'q':
        print("Analysis cancelled.")
        return 0
    print("="*70 + "\n")
    
    # Run analysis
    try:
        results = run_uq_pipeline(
            config_path=os.path.join('configs', 'leap_area.json'),
            n_mc_samples=config['n_mc_samples'],
            n_sobol_samples=config['n_sobol_samples'],
            n_univariate_grid=config['n_univariate_grid'],
            n_univariate_samples=config['n_univariate_samples'],
            qoi_name=config['qoi_name'],
            year=config['year'],
            scenario=config['scenario'],
            use_mock=False,  # Set to True for testing
            output_dir=config['output_dir']
        )
        
        print("\n" + "="*70)
        print("Analysis Complete!")
        print("="*70)
        print(f"\nResults saved to: {config['output_dir']}")
        print("\nGenerated files:")
        print("  - analysis_report.md         : Analysis report")
        print("  - parameter_definitions.csv  : Parameter definitions")
        print("  - monte_carlo_data.csv       : Monte Carlo samples and outputs")
        print("  - sobol_indices.csv          : Sobol sensitivity indices")
        print("  - univariate_*.csv           : Univariate effect data")
        print("  - plots/output_distribution.png  : Output distribution")
        print("  - plots/sobol_indices.png    : Sobol indices plot")
        print("  - plots/univariate_effects.png: Univariate effects plot")
        
        # Print key results summary
        if 'confidence_intervals' in results and results['confidence_intervals']:
            ci = results['confidence_intervals']
            
            print("\n" + "="*70)
            print("Key Results Summary")
            print("="*70)
            
            print(f"\n[Output Uncertainty] {config['qoi_name']} ({config['year']}):")
            print(f"   Mean: {ci.mean:.4e}")
            print(f"   Std Dev: {ci.std:.4e}")
            print(f"   95% Confidence Interval: [{ci.ci_lower:.4e}, {ci.ci_upper:.4e}]")
        
        if 'sobol' in results and results['sobol']:
            sobol = results['sobol']
            print("\n[Sensitivity Analysis] Top 5 Most Important Parameters (First-Order Sobol Index):")
            sorted_params = sobol.get_sorted_first_order()
            for i, (param, s1) in enumerate(sorted_params[:5], 1):
                print(f"   {i}. {param}: {s1*100:.1f}%")
        
    except Exception as e:
        logger.error(f"Analysis failed: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == '__main__':
    sys.exit(main())
