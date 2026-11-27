"""
End-to-end UQ pipeline with checkpoint/resume.

Phase 1  Monte Carlo (LHS) -> output distribution and confidence intervals
Phase 2  Saltelli sampling  -> first- and total-order Sobol indices
Phase 3  Grid sampling      -> univariate main effects
Phase 4  Markdown report
"""

import logging
import os
import pickle
from datetime import datetime
from typing import Any, Dict

import pandas as pd

from .analysis import DirectMonteCarlo, SobolResult
from .config import ExperimentConfig
from .leap import LEAPEvaluator
from .parameters import ParameterSpace
from .reporting import generate_report
from .visualization import SensitivityVisualizer

logger = logging.getLogger(__name__)


def run_uq_pipeline(
    config_path: str = None,
    n_mc_samples: int = 1000,
    n_sobol_samples: int = 500,
    n_univariate_grid: int = 20,
    n_univariate_samples: int = 50,
    qoi_name: str = 'Total CO2 Emissions',
    year: int = 2050,
    scenario: str = 'Business as Usual',
    use_mock: bool = False,
    output_dir: str = './results',
    skip_mc: bool = False,
    skip_sobol: bool = False,
    skip_univariate: bool = False,
    use_current_leap_state: bool = False
) -> Dict[str, Any]:
    """
    Run complete direct Monte Carlo UQ analysis workflow
    With checkpoint/resume support for interruption recovery
    """

    
    # Create output directory
    os.makedirs(output_dir, exist_ok=True)
    plots_dir = os.path.join(output_dir, 'plots')
    os.makedirs(plots_dir, exist_ok=True)
    
    # Checkpoint file path
    checkpoint_file = os.path.join(output_dir, 'checkpoint.pkl')
    
    # Load configuration
    config = ExperimentConfig(config_path)
    
    # Load uncertain parameters
    params = ParameterSpace()
    
    # Save parameter definitions
    param_df = params.to_dataframe()
    param_df.to_csv(os.path.join(output_dir, 'parameter_definitions.csv'), index=False)
    
    param_names = params.get_parameter_names()
    param_bounds = params.get_parameter_bounds()
    
    logger.info(f"Loaded {len(params)} uncertain parameters")
    
    # Create LEAP model evaluator
    evaluator = LEAPEvaluator(
        config=config,
        params=params,
        qoi_name=qoi_name,
        year=year,
        scenario=scenario,
        use_mock=use_mock,
        use_current_leap_state=use_current_leap_state
    )
    
    # Create Monte Carlo analyzer
    mc_analyzer = DirectMonteCarlo(
        param_names=param_names,
        param_bounds=param_bounds,
        model_func=evaluator,
        param_metadata=params.get_parameter_metadata()
    )
    
    results = {}
    
    # Try to load checkpoint
    checkpoint = None
    if os.path.exists(checkpoint_file):
        try:
            with open(checkpoint_file, 'rb') as f:
                checkpoint = pickle.load(f)
            logger.info(f"Loaded checkpoint: Phase {checkpoint['phase']}, Progress: {checkpoint.get('progress', 'N/A')}")
        except Exception as e:
            logger.warning(f"Failed to load checkpoint: {e}, starting fresh")
            checkpoint = None
    
    def save_checkpoint(phase: str, data: Dict):
        """Save checkpoint for resume capability"""
        checkpoint_data = {
            'phase': phase,
            'timestamp': datetime.now().isoformat(),
            **data
        }
        with open(checkpoint_file, 'wb') as f:
            pickle.dump(checkpoint_data, f)
        logger.info(f"Checkpoint saved: Phase {phase}")

    def load_sobol_result_from_csv() -> SobolResult:
        """Rebuild a SobolResult from the persisted CSV export when needed."""
        sobol_csv_path = os.path.join(output_dir, 'sobol_indices.csv')
        if not os.path.exists(sobol_csv_path):
            raise FileNotFoundError(f"Sobol indices file not found: {sobol_csv_path}")

        sobol_df = pd.read_csv(sobol_csv_path)
        if sobol_df.empty:
            raise ValueError(f"Sobol indices file is empty: {sobol_csv_path}")

        first_order_raw = {
            row['Parameter']: float(row['Sobol_S1_Raw'])
            for _, row in sobol_df.iterrows()
        }
        first_order_normalized = {
            row['Parameter']: float(row['Sobol_S1_Normalized'])
            for _, row in sobol_df.iterrows()
        }
        total_order = {
            row['Parameter']: float(row['Sobol_ST'])
            for _, row in sobol_df.iterrows()
        }

        first_row = sobol_df.iloc[0]
        return SobolResult(
            qoi_name=str(first_row['QoI']),
            year=int(first_row['Year']),
            scenario=str(first_row['Scenario']),
            first_order=first_order_normalized,
            first_order_raw=first_order_raw,
            first_order_normalized=first_order_normalized,
            total_order=total_order,
            first_order_sum_raw=float(first_row['Sobol_S1_Sum_Raw']),
            normalization_applied=bool(first_row['Sobol_S1_Normalization_Applied']),
            n_samples=n_sobol_samples
        )
    
    try:
        # =========================================================================
        # Phase 1: Monte Carlo Sampling for Confidence Intervals
        # =========================================================================
        phase1_complete = checkpoint and checkpoint.get('phase') in ['phase1_complete', 'phase2_complete', 'phase3_complete']
        
        X_mc = None
        Y_mc = None
        ci_result = None
        
        if skip_mc:
            # Skip Phase 1，load from checkpoint
            logger.info("Phase 1 skipped by user request")
            
            if checkpoint and 'X_mc' in checkpoint:
                logger.info("Loading Monte Carlo data from checkpoint...")
                X_mc = checkpoint['X_mc']
                Y_mc = checkpoint['Y_mc']
                ci_result = checkpoint.get('ci_result')
            else:
                # Try to load from existing CSV
                mc_csv_path = os.path.join(output_dir, 'monte_carlo_data.csv')
                if os.path.exists(mc_csv_path):
                    logger.info(f"Loading Monte Carlo data from {mc_csv_path}...")
                    mc_data = pd.read_csv(mc_csv_path)
                    X_mc = mc_data[param_names].values
                    Y_mc = mc_data['Y'].values
                else:
                    logger.warning("No existing Monte Carlo data found, Phase 1 results will be empty")
            
            if X_mc is not None:
                mc_analyzer.X_evaluated = X_mc
                mc_analyzer.Y_evaluated = Y_mc
                mc_analyzer.n_evaluations = len(Y_mc) if Y_mc is not None else 0
                
                if ci_result is None and Y_mc is not None:
                    ci_result = mc_analyzer.compute_confidence_intervals(
                        Y=Y_mc, qoi_name=qoi_name, year=year, scenario=scenario
                    )
            
            results['confidence_intervals'] = ci_result
            
        elif phase1_complete:
            logger.info("Phase 1 already complete, loading from checkpoint...")
            X_mc = checkpoint['X_mc']
            Y_mc = checkpoint['Y_mc']
            ci_result = checkpoint['ci_result']
            results['confidence_intervals'] = ci_result
            mc_analyzer.X_evaluated = X_mc
            mc_analyzer.Y_evaluated = Y_mc
            mc_analyzer.n_evaluations = len(Y_mc)
        else:
            # Original Phase 1 logic
            logger.info("\n" + "="*70)
            logger.info("Phase 1: Monte Carlo Sampling for Confidence Intervals")
            logger.info("="*70)
            
            # Check if partial progress exists
            start_idx = 0
            X_mc = None
            Y_mc = None
            
            if checkpoint and checkpoint.get('phase') == 'phase1_progress':
                X_mc = checkpoint['X_mc']
                Y_mc = checkpoint['Y_mc']
                start_idx = checkpoint['progress']
                mc_analyzer.n_evaluations = start_idx
                logger.info(f"Resuming Phase 1 from sample {start_idx}/{n_mc_samples}")
            
            X_mc, Y_mc = mc_analyzer.run_monte_carlo_with_checkpoint(
                n_samples=n_mc_samples,
                sampling_method='lhs',
                seed=42,
                verbose=True,
                checkpoint_callback=lambda x, y, i: save_checkpoint('phase1_progress', {
                    'X_mc': x, 'Y_mc': y, 'progress': i
                }),
                checkpoint_interval=10,
                X_existing=X_mc,
                Y_existing=Y_mc,
                start_idx=start_idx
            )
            
            # Save Monte Carlo data
            mc_data = pd.DataFrame(X_mc, columns=param_names)
            mc_data['Y'] = Y_mc
            mc_data.to_csv(os.path.join(output_dir, 'monte_carlo_data.csv'), index=False)
            
            # Compute confidence intervals
            ci_result = mc_analyzer.compute_confidence_intervals(
                Y=Y_mc,
                qoi_name=qoi_name,
                year=year,
                scenario=scenario
            )
            results['confidence_intervals'] = ci_result

            # Plot output distribution
            if ci_result is not None:
                SensitivityVisualizer.plot_output_distribution(
                    Y=Y_mc,
                    ci_result=ci_result,
                    save_path=os.path.join(plots_dir, 'output_distribution.png')
                )
            else:
                logger.error("Cannot plot distribution: no valid confidence interval results")
                logger.error("Please check LEAP connection and parameter settings")

                

                
                            
            # Save Phase 1 complete checkpoint
            save_checkpoint('phase1_complete', {
                'X_mc': X_mc,
                'Y_mc': Y_mc,
                'ci_result': ci_result
            })
        
        # =========================================================================
        # Phase 2: Sobol Sensitivity Indices
        # =========================================================================
        if not skip_sobol:
            phase2_complete = checkpoint and checkpoint.get('phase') in [
                'phase2_complete',
                'phase3_progress',
                'phase3_complete'
            ]
            
            if phase2_complete:
                logger.info("Phase 2 already complete, loading saved Sobol results...")
                sobol_result = checkpoint.get('sobol_result') if checkpoint else None
                if sobol_result is None:
                    sobol_result = load_sobol_result_from_csv()
                results['sobol'] = sobol_result
            else:
                logger.info("\n" + "="*70)
                logger.info("Phase 2: Sobol Sensitivity Indices")
                logger.info("="*70)
                
                sobol_result = mc_analyzer.compute_sobol_indices_with_checkpoint(
                    qoi_name=qoi_name,
                    year=year,
                    scenario=scenario,
                    n_samples=n_sobol_samples,
                    seed=42,
                    verbose=True,
                    checkpoint_callback=lambda data: save_checkpoint('phase2_progress', data),
                    checkpoint_data=checkpoint if checkpoint and checkpoint.get('phase') == 'phase2_progress' else None
                )
                results['sobol'] = sobol_result
                
                # Save Sobol indices
                sobol_df = sobol_result.to_dataframe()
                sobol_df.to_csv(os.path.join(output_dir, 'sobol_indices.csv'), index=False)
                
                # Plot Sobol indices
                SensitivityVisualizer.plot_sobol_indices(
                    sobol_result,
                    save_path=os.path.join(plots_dir, 'sobol_indices.png')
                )
                
                # Save Phase 2 complete checkpoint
                save_checkpoint('phase2_complete', {
                    'X_mc': X_mc,
                    'Y_mc': Y_mc,
                    'ci_result': ci_result,
                    'sobol_result': sobol_result
                })
        
        # =========================================================================
        # Phase 3: Univariate Effects
        # =========================================================================
        if not skip_univariate:
            phase3_complete = checkpoint and checkpoint.get('phase') == 'phase3_complete'
            
            if phase3_complete:
                logger.info("Phase 3 already complete, loading from checkpoint...")
                univariate_effects = checkpoint['univariate_effects']
                results['univariate_effects'] = univariate_effects
            else:
                logger.info("\n" + "="*70)
                logger.info("Phase 3: Univariate Effects")
                logger.info("="*70)
                
                univariate_effects = mc_analyzer.compute_all_univariate_effects_with_checkpoint(
                    qoi_name=qoi_name,
                    year=year,
                    scenario=scenario,
                    n_grid_points=n_univariate_grid,
                    n_samples_per_point=n_univariate_samples,
                    checkpoint_callback=lambda data: save_checkpoint('phase3_progress', data),
                    checkpoint_data=checkpoint if checkpoint and checkpoint.get('phase') == 'phase3_progress' else None
                )
                results['univariate_effects'] = univariate_effects
                
                # Save univariate effects
                for param_name, effect in univariate_effects.items():
                    effect_df = pd.DataFrame({
                        'param_value': effect.param_values,
                        'effect_mean': effect.effect_values,
                        'effect_std': effect.effect_std
                    })
                    effect_df.to_csv(
                        os.path.join(output_dir, f'univariate_{param_name}.csv'),
                        index=False
                    )
                
                # Plot univariate effects
                SensitivityVisualizer.plot_univariate_effects(
                    univariate_effects,
                    save_path=os.path.join(plots_dir, 'univariate_effects.png')
                )
                
                # Save Phase 3 complete checkpoint
                save_checkpoint('phase3_complete', {
                    'X_mc': X_mc,
                    'Y_mc': Y_mc,
                    'ci_result': ci_result,
                    'sobol_result': results.get('sobol'),
                    'univariate_effects': univariate_effects
                })
        
        # =========================================================================
        # Phase 4: Generate Report
        # =========================================================================
        logger.info("\n" + "="*70)
        logger.info("Phase 4: Generating Report")
        logger.info("="*70)
        
        generate_report(
            output_dir=output_dir,
            params=params,
            qoi_name=qoi_name,
            year=year,
            scenario=scenario,
            results=results,
            n_evaluations=mc_analyzer.n_evaluations
        )
        
        # Save evaluation cache
        mc_analyzer.save_results(os.path.join(output_dir, 'mc_cache.pkl'))
        
        # Remove checkpoint file on successful completion
        if os.path.exists(checkpoint_file):
            os.remove(checkpoint_file)
            logger.info("Checkpoint file removed (analysis complete)")
        
        logger.info("\n" + "="*70)
        logger.info("Analysis Complete!")
        logger.info("="*70)
        logger.info(f"Total LEAP evaluations: {mc_analyzer.n_evaluations}")
        logger.info(f"Results saved to: {output_dir}")
        
        return results
        
    finally:
        # Clean up
        evaluator.close()

