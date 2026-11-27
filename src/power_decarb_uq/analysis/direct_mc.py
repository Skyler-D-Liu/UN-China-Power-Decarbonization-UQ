"""
Direct (surrogate-free) Monte Carlo estimators evaluated on the LEAP model.

1. Output uncertainty: mean, std and percentile intervals of the QoI.
2. Global sensitivity: first-order S_i = Var[E[Y|X_i]] / Var[Y] and total-order
   S_Ti via the Saltelli (2010) pick-freeze scheme, N(2d+2) evaluations.
3. Univariate main effects: f_i(x) = E[Y | X_i = x] on a grid.
"""

import logging
import pickle
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np

from .results import ConfidenceIntervalResult, SobolResult, UnivariateEffectResult

logger = logging.getLogger(__name__)


class DirectMonteCarlo:
    """
    Direct Monte Carlo Analysis for LEAP Model
    
    This class performs Monte Carlo
    sampling directly using LEAP model evaluations.
    """
    
    def __init__(self,
                 param_names: List[str],
                 param_bounds: Dict[str, Tuple[float, float]],
                 model_func: Callable[[Dict[str, float]], float],
                 param_metadata: Optional[Dict[str, Dict[str, Any]]] = None):
        """
        Initialize Direct Monte Carlo analyzer
        
        Args:
            param_names: List of parameter names
            param_bounds: Dict mapping param names to (lower, upper) bounds
            model_func: Function that evaluates the model (e.g., LEAP)
        """
        self.param_names = param_names
        self.param_bounds = param_bounds
        self.model_func = model_func
        self.n_params = len(param_names)
        self.param_metadata = param_metadata or {}
        
        # Store all evaluations for reuse
        self.X_evaluated = None
        self.Y_evaluated = None
        self.n_evaluations = 0

    def _normalize_first_order_indices(self, first_order_raw: Dict[str, float]) -> Tuple[Dict[str, float], float, bool]:
        """Normalize first-order indices for display so they sum to one."""
        total = float(sum(max(0.0, value) for value in first_order_raw.values()))
        if total <= 0:
            normalized = {name: 0.0 for name in first_order_raw}
            return normalized, total, False
        normalized = {name: max(0.0, value) / total for name, value in first_order_raw.items()}
        normalization_applied = not np.isclose(total, 1.0, atol=1e-6)
        return normalized, total, normalization_applied

    def _build_sobol_result(self,
                            qoi_name: str,
                            year: int,
                            scenario: str,
                            first_order_raw: Dict[str, float],
                            total_order: Dict[str, float],
                            n_samples: int) -> SobolResult:
        """Create a SobolResult with raw and normalized first-order indices."""
        normalized, raw_sum, normalization_applied = self._normalize_first_order_indices(first_order_raw)
        if normalization_applied:
            logger.warning(
                "Raw first-order Sobol indices sum to %.4f; using normalized values for display.",
                raw_sum
            )

        return SobolResult(
            qoi_name=qoi_name,
            year=year,
            scenario=scenario,
            first_order=normalized,
            first_order_raw=first_order_raw,
            first_order_normalized=normalized,
            total_order=total_order,
            first_order_sum_raw=raw_sum,
            normalization_applied=normalization_applied,
            n_samples=n_samples
        )
    
    def _sample_lhs(self, n_samples: int, seed: int = None) -> np.ndarray:
        """Generate Latin Hypercube samples"""
        if seed is not None:
            np.random.seed(seed)
        
        samples_unit = np.zeros((n_samples, self.n_params))
        for i in range(self.n_params):
            cut_points = np.linspace(0, 1, n_samples + 1)
            for j in range(n_samples):
                samples_unit[j, i] = np.random.uniform(cut_points[j], cut_points[j + 1])
            np.random.shuffle(samples_unit[:, i])
        
        # Transform to parameter bounds
        X = np.zeros_like(samples_unit)
        for i, name in enumerate(self.param_names):
            low, high = self.param_bounds[name]
            X[:, i] = samples_unit[:, i] * (high - low) + low
        
        return X
    
    def _sample_uniform(self, n_samples: int, seed: int = None) -> np.ndarray:
        """Generate uniform random samples"""
        if seed is not None:
            np.random.seed(seed)
        
        X = np.random.random((n_samples, self.n_params))
        for i, name in enumerate(self.param_names):
            low, high = self.param_bounds[name]
            X[:, i] = X[:, i] * (high - low) + low
        
        return X
    
    def _evaluate_batch(self, X: np.ndarray, verbose: bool = True) -> np.ndarray:
        """
        Evaluate model at multiple points
        
        Args:
            X: Input points [n_points, n_params]
            verbose: Whether to print progress
            
        Returns:
            Y: Model outputs [n_points]
        """
        n_points = X.shape[0]
        Y = np.zeros(n_points)
        
        for i in range(n_points):
            # Convert to dict format
            params = {name: X[i, j] for j, name in enumerate(self.param_names)}
            Y[i] = self.model_func(params)
            self.n_evaluations += 1
            
            if verbose and (i + 1) % 10 == 0:
                logger.info(f"  Evaluated {i + 1}/{n_points} points (total: {self.n_evaluations})")
        
        return Y
    
    def run_monte_carlo(self,
                        n_samples: int,
                        sampling_method: str = 'lhs',
                        seed: int = 42,
                        verbose: bool = True) -> Tuple[np.ndarray, np.ndarray]:
        """
        Run Monte Carlo sampling and evaluation
        
        Args:
            n_samples: Number of samples
            sampling_method: 'lhs' for Latin Hypercube, 'uniform' for random
            seed: Random seed
            verbose: Whether to print progress
            
        Returns:
            X: Sample points [n_samples, n_params]
            Y: Model outputs [n_samples]
        """
        logger.info(f"Running Monte Carlo with {n_samples} samples ({sampling_method} sampling)...")
        
        # Generate samples
        if sampling_method == 'lhs':
            X = self._sample_lhs(n_samples, seed)
        else:
            X = self._sample_uniform(n_samples, seed)
        
        # Evaluate model
        Y = self._evaluate_batch(X, verbose)
        
        # Store for reuse
        if self.X_evaluated is None:
            self.X_evaluated = X
            self.Y_evaluated = Y
        else:
            self.X_evaluated = np.vstack([self.X_evaluated, X])
            self.Y_evaluated = np.concatenate([self.Y_evaluated, Y])
        
        logger.info(f"Monte Carlo complete. Total evaluations: {self.n_evaluations}")
        
        return X, Y
    

    def compute_confidence_intervals(self,
                                    Y: np.ndarray,
                                    qoi_name: str,
                                    year: int,
                                    scenario: str) -> ConfidenceIntervalResult:
        """
        Compute confidence intervals from Monte Carlo samples
        """
        # Filter out NaN values
        Y_valid = Y[~np.isnan(Y)]
        
        if len(Y_valid) == 0:
            logger.warning("No valid samples for confidence interval calculation")
            return None
        
        if len(Y_valid) < len(Y):
            logger.warning(f"Removed {len(Y) - len(Y_valid)} NaN samples, {len(Y_valid)} valid samples remaining")
        
        result = ConfidenceIntervalResult(
            qoi_name=qoi_name,
            year=year,
            scenario=scenario,
            mean=np.mean(Y_valid),
            std=np.std(Y_valid),
            ci_lower=np.percentile(Y_valid, 2.5),
            ci_upper=np.percentile(Y_valid, 97.5),
            p5=np.percentile(Y_valid, 5),
            p25=np.percentile(Y_valid, 25),
            p50=np.percentile(Y_valid, 50),
            p75=np.percentile(Y_valid, 75),
            p95=np.percentile(Y_valid, 95), 
            n_samples=len(Y_valid)
        )
        
        logger.info(f"Confidence Intervals for {qoi_name} ({year}):")
        logger.info(f"  Mean: {result.mean:.4e}")
        logger.info(f"  Std:  {result.std:.4e}")
        logger.info(f"  95% CI: [{result.ci_lower:.4e}, {result.ci_upper:.4e}]")
        
        return result    
    

    def compute_sobol_indices(self,
                              qoi_name: str,
                              year: int,
                              scenario: str,
                              n_samples: int = 500,
                              seed: int = 42,
                              verbose: bool = True) -> SobolResult:
        """
        Compute Sobol sensitivity indices using Saltelli sampling
        
        Uses the Saltelli method which requires N(2d+2) model evaluations
        where d is the number of parameters.
        
        For 20 parameters with N=500 base samples: 500 * (2*20 + 2) = 21,000 evaluations
        
        Args:
            qoi_name: Name of quantity of interest
            year: Target year
            scenario: Scenario name
            n_samples: Base number of samples (N)
            seed: Random seed
            verbose: Whether to print progress
            
        Returns:
            SobolResult with first-order and total-order indices
        """
        logger.info(f"Computing Sobol indices for {qoi_name} ({scenario}, {year})")
        logger.info(f"Base samples: {n_samples}, Parameters: {self.n_params}")
        logger.info(f"Total evaluations needed: {n_samples * (2 * self.n_params + 2)}")
        
        np.random.seed(seed)
        
        # Generate two independent sample matrices A and B in [0,1]^d
        A_unit = np.random.random((n_samples, self.n_params))
        B_unit = np.random.random((n_samples, self.n_params))
        
        # Transform to parameter bounds
        A = np.zeros_like(A_unit)
        B = np.zeros_like(B_unit)
        for i, name in enumerate(self.param_names):
            low, high = self.param_bounds[name]
            A[:, i] = A_unit[:, i] * (high - low) + low
            B[:, i] = B_unit[:, i] * (high - low) + low
        
        # Evaluate model at A and B
        logger.info("Evaluating matrix A...")
        f_A = self._evaluate_batch(A, verbose)
        
        logger.info("Evaluating matrix B...")
        f_B = self._evaluate_batch(B, verbose)
        
        # Total variance
        f_all = np.concatenate([f_A, f_B])
        f_all_valid = f_all[~np.isnan(f_all)]
        V_total = np.var(f_all_valid) if len(f_all_valid) > 0 else 1.0
        
        if V_total == 0:
            logger.warning("Total variance is zero, cannot compute Sobol indices")
            V_total = 1.0  # Avoid division by zero
        
        first_order_raw = {}
        total_order = {}
        
        # Compute indices for each parameter
        for i, name in enumerate(self.param_names):
            logger.info(f"  Computing indices for parameter {i+1}/{self.n_params}: {name}")
            
            # AB_i: A with i-th column replaced by B's i-th column
            AB_i = A.copy()
            AB_i[:, i] = B[:, i]
            f_AB_i = self._evaluate_batch(AB_i, verbose=False)
            
            # First-order index using Saltelli estimator
            # V_i = mean(f_B * (f_AB_i - f_A))
            valid_mask = ~(np.isnan(f_A) | np.isnan(f_B) | np.isnan(f_AB_i))
            if np.sum(valid_mask) > 0:
                V_i = np.mean(f_B[valid_mask] * (f_AB_i[valid_mask] - f_A[valid_mask]))
                S_i = V_i / V_total
                first_order_raw[name] = max(0, S_i)
                
                # Total-order index
                V_Ti = 0.5 * np.mean((f_A[valid_mask] - f_AB_i[valid_mask]) ** 2)
                S_Ti = V_Ti / V_total
                total_order[name] = max(0, min(1, S_Ti))
            else:
                first_order_raw[name] = 0.0
                total_order[name] = 0.0

        result = self._build_sobol_result(
            qoi_name=qoi_name,
            year=year,
            scenario=scenario,
            first_order_raw=first_order_raw,
            total_order=total_order,
            n_samples=n_samples
        )
        
        # Log top parameters
        sorted_params = result.get_sorted_first_order()
        logger.info("\nTop 5 parameters by normalized first-order importance:")
        for name, val in sorted_params[:5]:
            logger.info(f"  {name}: S1 = {val:.4f} ({val*100:.1f}%)")
        
        return result
    
    def compute_univariate_effect(self,
                                  param_name: str,
                                  qoi_name: str,
                                  year: int,
                                  scenario: str,
                                  n_grid_points: int = 20,
                                  n_samples_per_point: int = 50,
                                  seed: int = 42,
                                  verbose: bool = True) -> UnivariateEffectResult:
        """
        Compute univariate effect for a single parameter
        
        For each grid point of the target parameter, we average over
        random samples of all other parameters.
        
        Args:
            param_name: Name of parameter to analyze
            qoi_name: Name of quantity of interest
            year: Target year
            scenario: Scenario name
            n_grid_points: Number of points along parameter range
            n_samples_per_point: Number of samples per grid point
            seed: Random seed
            verbose: Whether to print progress
            
        Returns:
            UnivariateEffectResult with effect values
        """
        if param_name not in self.param_names:
            raise ValueError(f"Unknown parameter: {param_name}")
        
        if verbose:
            logger.info(f"Computing univariate effect for {param_name}")
        
        np.random.seed(seed)
        
        param_idx = self.param_names.index(param_name)
        low, high = self.param_bounds[param_name]
        
        # Grid of values for target parameter
        param_values = np.linspace(low, high, n_grid_points)
        effect_values = np.zeros(n_grid_points)
        effect_std = np.zeros(n_grid_points)
        
        for i, val in enumerate(param_values):
            # Generate random samples for other parameters
            X = self._sample_uniform(n_samples_per_point)
            
            # Fix target parameter
            X[:, param_idx] = val
            
            # Evaluate
            Y = self._evaluate_batch(X, verbose=False)
            
            # Store mean and std (excluding NaN)
            Y_valid = Y[~np.isnan(Y)]
            if len(Y_valid) > 0:
                effect_values[i] = np.mean(Y_valid)
                effect_std[i] = np.std(Y_valid)
            else:
                effect_values[i] = np.nan
                effect_std[i] = np.nan
            
            if verbose and (i + 1) % 5 == 0:
                logger.info(f"  {param_name}: {i+1}/{n_grid_points} grid points")
        
        return UnivariateEffectResult(
            qoi_name=qoi_name,
            year=year,
            scenario=scenario,
            param_name=param_name,
            param_values=param_values,
            effect_values=effect_values,
            effect_std=effect_std,
            axis_label=self.param_metadata.get(param_name, {}).get('axis_label', param_name),
            interpretation=self.param_metadata.get(param_name, {}).get('interpretation', '')
        )
    
    def compute_all_univariate_effects(self,
                                       qoi_name: str,
                                       year: int,
                                       scenario: str,
                                       n_grid_points: int = 20,
                                       n_samples_per_point: int = 50) -> Dict[str, UnivariateEffectResult]:
        """
        Compute univariate effects for all parameters
        
        Args:
            qoi_name: Name of quantity of interest
            year: Target year
            scenario: Scenario name
            n_grid_points: Number of grid points per parameter
            n_samples_per_point: Monte Carlo samples per grid point
            
        Returns:
            Dict mapping parameter names to UnivariateEffectResult
        """
        logger.info(f"Computing univariate effects for all {self.n_params} parameters...")
        logger.info(f"Grid points: {n_grid_points}, Samples/point: {n_samples_per_point}")
        logger.info(f"Total evaluations: {self.n_params * n_grid_points * n_samples_per_point}")
        
        results = {}
        for idx, param_name in enumerate(self.param_names):
            logger.info(f"\nParameter {idx+1}/{self.n_params}: {param_name}")
            results[param_name] = self.compute_univariate_effect(
                param_name=param_name,
                qoi_name=qoi_name,
                year=year,
                scenario=scenario,
                n_grid_points=n_grid_points,
                n_samples_per_point=n_samples_per_point,
                verbose=False
            )
        
        return results
    

    def run_monte_carlo_with_checkpoint(self,
                                        n_samples: int,
                                        sampling_method: str = 'lhs',
                                        seed: int = 42,
                                        verbose: bool = True,
                                        checkpoint_callback: Callable = None,
                                        checkpoint_interval: int = 10,
                                        X_existing: np.ndarray = None,
                                        Y_existing: np.ndarray = None,
                                        start_idx: int = 0) -> Tuple[np.ndarray, np.ndarray]:
        """
        Run Monte Carlo sampling with checkpoint support for resume capability
        """
        logger.info(f"Running Monte Carlo with {n_samples} samples ({sampling_method} sampling)...")
        
        # Generate samples (or use existing)
        if X_existing is not None and start_idx > 0:
            X = X_existing
            Y = Y_existing
            logger.info(f"Resuming from sample {start_idx}")
        else:
            if sampling_method == 'lhs':
                X = self._sample_lhs(n_samples, seed)
            else:
                X = self._sample_uniform(n_samples, seed)
            Y = np.full(n_samples, np.nan)
        
        # Evaluate model from start_idx
        for i in range(start_idx, n_samples):
            params = {name: X[i, j] for j, name in enumerate(self.param_names)}
            Y[i] = self.model_func(params)
            self.n_evaluations += 1
            
            if verbose and (i + 1) % 10 == 0:
                logger.info(f"  Evaluated {i + 1}/{n_samples} points (total: {self.n_evaluations})")
            
            # Save checkpoint periodically
            if checkpoint_callback and (i + 1) % checkpoint_interval == 0:
                checkpoint_callback(X, Y, i + 1)
        
        # Store for reuse
        self.X_evaluated = X
        self.Y_evaluated = Y
        
        logger.info(f"Monte Carlo complete. Total evaluations: {self.n_evaluations}")
        
        return X, Y
    
    def compute_sobol_indices_with_checkpoint(self,
                                              qoi_name: str,
                                              year: int,
                                              scenario: str,
                                              n_samples: int = 500,
                                              seed: int = 42,
                                              verbose: bool = True,
                                              checkpoint_callback: Callable = None,
                                              checkpoint_data: Dict = None) -> SobolResult:
        """
        Compute Sobol indices with checkpoint support
        """
        logger.info(f"Computing Sobol indices for {qoi_name} ({scenario}, {year})")
        logger.info(f"Base samples: {n_samples}, Parameters: {self.n_params}")
        logger.info(f"Total evaluations needed: {n_samples * (2 * self.n_params + 2)}")
        
        np.random.seed(seed)
        
        # Check for checkpoint data
        if checkpoint_data and checkpoint_data.get('phase') == 'phase2_progress':
            A = checkpoint_data['A']
            B = checkpoint_data['B']
            f_A = checkpoint_data['f_A']
            f_B = checkpoint_data['f_B']
            first_order_raw = checkpoint_data.get('first_order_raw', checkpoint_data.get('first_order', {}))
            total_order = checkpoint_data.get('total_order', {})
            start_param_idx = checkpoint_data.get('param_idx', 0)
            f_AB_cache = checkpoint_data.get('f_AB_cache', {})
            logger.info(f"Resuming Sobol from parameter {start_param_idx}/{self.n_params}")
        else:
            # Generate matrices A and B
            A_unit = np.random.random((n_samples, self.n_params))
            B_unit = np.random.random((n_samples, self.n_params))
            
            A = np.zeros_like(A_unit)
            B = np.zeros_like(B_unit)
            for i, name in enumerate(self.param_names):
                low, high = self.param_bounds[name]
                A[:, i] = A_unit[:, i] * (high - low) + low
                B[:, i] = B_unit[:, i] * (high - low) + low
            
            # Evaluate f(A) and f(B)
            logger.info("Evaluating matrix A...")
            f_A = self._evaluate_batch(A, verbose)
            
            logger.info("Evaluating matrix B...")
            f_B = self._evaluate_batch(B, verbose)
            
            first_order_raw = {}
            total_order = {}
            start_param_idx = 0
            f_AB_cache = {}
        
        # Total variance
        f_all = np.concatenate([f_A, f_B])
        f_all_valid = f_all[~np.isnan(f_all)]
        V_total = np.var(f_all_valid) if len(f_all_valid) > 0 else 1.0
        
        if V_total == 0:
            logger.warning("Total variance is zero")
            V_total = 1.0
        
        # Compute indices for each parameter
        for i in range(start_param_idx, self.n_params):
            name = self.param_names[i]
            logger.info(f"  Computing indices for parameter {i+1}/{self.n_params}: {name}")
            
            # AB_i matrix
            AB_i = A.copy()
            AB_i[:, i] = B[:, i]
            f_AB_i = self._evaluate_batch(AB_i, verbose=False)
            f_AB_cache[name] = f_AB_i
            
            # Calculate indices
            valid_mask = ~(np.isnan(f_A) | np.isnan(f_B) | np.isnan(f_AB_i))
            if np.sum(valid_mask) > 0:
                V_i = np.mean(f_B[valid_mask] * (f_AB_i[valid_mask] - f_A[valid_mask]))
                S_i = V_i / V_total
                first_order_raw[name] = max(0, S_i)
                
                V_Ti = 0.5 * np.mean((f_A[valid_mask] - f_AB_i[valid_mask]) ** 2)
                S_Ti = V_Ti / V_total
                total_order[name] = max(0, min(1, S_Ti))
            else:
                first_order_raw[name] = 0.0
                total_order[name] = 0.0
            
            # Save checkpoint after each parameter
            if checkpoint_callback:
                checkpoint_callback({
                    'A': A, 'B': B, 'f_A': f_A, 'f_B': f_B,
                    'first_order_raw': first_order_raw, 'total_order': total_order,
                    'param_idx': i + 1, 'f_AB_cache': f_AB_cache
                })

        result = self._build_sobol_result(
            qoi_name=qoi_name,
            year=year,
            scenario=scenario,
            first_order_raw=first_order_raw,
            total_order=total_order,
            n_samples=n_samples
        )
        
        sorted_params = result.get_sorted_first_order()
        logger.info("\nTop 5 parameters by normalized first-order importance:")
        for name, val in sorted_params[:5]:
            logger.info(f"  {name}: S1 = {val:.4f} ({val*100:.1f}%)")
        
        return result
    
    def compute_all_univariate_effects_with_checkpoint(self,
                                                       qoi_name: str,
                                                       year: int,
                                                       scenario: str,
                                                       n_grid_points: int = 20,
                                                       n_samples_per_point: int = 50,
                                                       checkpoint_callback: Callable = None,
                                                       checkpoint_data: Dict = None) -> Dict[str, UnivariateEffectResult]:
        """
        Compute univariate effects with checkpoint support
        """
        logger.info(f"Computing univariate effects for all {self.n_params} parameters...")
        
        # Check for checkpoint
        if checkpoint_data and checkpoint_data.get('phase') == 'phase3_progress':
            results = checkpoint_data.get('univariate_results', {})
            start_param_idx = checkpoint_data.get('param_idx', 0)
            logger.info(f"Resuming univariate from parameter {start_param_idx}/{self.n_params}")
        else:
            results = {}
            start_param_idx = 0
        
        for idx in range(start_param_idx, self.n_params):
            param_name = self.param_names[idx]
            logger.info(f"\nParameter {idx+1}/{self.n_params}: {param_name}")
            
            results[param_name] = self.compute_univariate_effect(
                param_name=param_name,
                qoi_name=qoi_name,
                year=year,
                scenario=scenario,
                n_grid_points=n_grid_points,
                n_samples_per_point=n_samples_per_point,
                verbose=False
            )
            
            # Save checkpoint after each parameter
            if checkpoint_callback:
                checkpoint_callback({
                    'univariate_results': results,
                    'param_idx': idx + 1
                })
        
        return results

    def save_results(self, filepath: str):
        """Save all evaluated data to file"""
        data = {
            'X': self.X_evaluated,
            'Y': self.Y_evaluated,
            'param_names': self.param_names,
            'param_bounds': self.param_bounds,
            'n_evaluations': self.n_evaluations
        }
        with open(filepath, 'wb') as f:
            pickle.dump(data, f)
        logger.info(f"Saved results to {filepath}")
    
    def load_results(self, filepath: str):
        """Load previously evaluated data"""
        with open(filepath, 'rb') as f:
            data = pickle.load(f)
        self.X_evaluated = data['X']
        self.Y_evaluated = data['Y']
        self.n_evaluations = data['n_evaluations']
        logger.info(f"Loaded {self.n_evaluations} evaluations from {filepath}")

