"""Black-box model f(theta) -> QoI backed by a persistent LEAP session."""

import logging
import os
import traceback
from typing import Dict

import numpy as np

from ..config import ExperimentConfig
from ..parameters import ParameterSpace
from . import get_leap_connection
from .modifier import LEAPModelModifier

logger = logging.getLogger(__name__)


class LEAPEvaluator:
    """
    Wrapper for LEAP model evaluation
    
    Keeps LEAP connection alive across multiple evaluations to avoid
    frequent startup/shutdown cycles that cause errors.
    """
    
    def __init__(self,
                 config: ExperimentConfig,
                 params: ParameterSpace,
                 qoi_name: str,
                 year: int,
                 scenario: str,
                 use_mock: bool = False,
                 use_current_leap_state: bool = False):
        self.config = config
        self.params = params
        self.qoi_name = qoi_name
        self.year = year
        self.scenario = scenario
        self.use_mock = use_mock
        self.use_current_leap_state = use_current_leap_state
        
        # All electricity generation processes for summing emissions
        # All electricity generation processes for summing emissions
        self.elec_gen_processes = [
            r'Transformation\Electricity Generation\Processes\Coal Steam',
            r'Transformation\Electricity Generation\Processes\NG Steam',
            r'Transformation\Electricity Generation\Processes\Hydro',
            r'Transformation\Electricity Generation\Processes\Pumped Storage',
            r'Transformation\Electricity Generation\Processes\Centralized Solar',
            r'Transformation\Electricity Generation\Processes\Distributed Solar',
            r'Transformation\Electricity Generation\Processes\Nuclear',
            r'Transformation\Electricity Generation\Processes\Landbased Centralized Wind',
            r'Transformation\Electricity Generation\Processes\Landbased Distributed Wind',
            r'Transformation\Electricity Generation\Processes\Offshore Wind',
            r'Transformation\Electricity Generation\Processes\BESS',
            r'Transformation\Electricity Generation\Processes\Biomass',
            r'Transformation\Electricity Generation\Processes\Efficient Coal Steam CCUS',
            r'Transformation\Electricity Generation\Processes\Efficient NG Steam CCUS',
        ]
        
        # Map QoI names to retrieval methods
        self.qoi_config = {
            'Total CO2 Emissions': {
                'type': 'sum_processes',
                'variable': 'One_Hundred Year GWP Direct At Point of Emissions',
            },
            'Coal CO2 Emissions': {
                'type': 'single_branch',
                'branch': r'Transformation\Electricity Generation\Processes\Coal Steam',
                'variable': 'One_Hundred Year GWP Direct At Point of Emissions',
                'scale': 1e9,  # kg -> Mt
            },
            'Coal Generation': {
                'type': 'single_branch',
                'branch': r'Transformation\Electricity Generation\Processes\Coal Steam',
                'variable': 'Outputs by Output Fuel',
                'scale': 1.0,
            },
            'Solar Generation': {
                'type': 'single_branch',
                'branch': r'Transformation\Electricity Generation\Processes\Centralized Solar',
                'variable': 'Outputs by Output Fuel',
                'scale': 1.0,
            },
            'Wind Generation': {
                'type': 'single_branch',
                'branch': r'Transformation\Electricity Generation\Processes\Landbased Centralized Wind',
                'variable': 'Outputs by Output Fuel',
                'scale': 1.0,
            },
            'Total Generation': {
                'type': 'single_branch',
                'branch': r'Transformation\Electricity Generation',
                'variable': 'Outputs by Output Fuel',
                'scale': 1.0,
            },
        }
        
        self.n_evaluations = 0
        recycle_env = os.environ.get('LEAP_UQ_RECONNECT_EVERY', '250').strip()
        try:
            self.recycle_interval = max(0, int(recycle_env))
        except ValueError:
            logger.warning(
                "Invalid LEAP_UQ_RECONNECT_EVERY value '%s'; defaulting to 250.",
                recycle_env
            )
            self.recycle_interval = 250
        
        # Keep connection alive
        self.leap = None
        self.modifier = None
        self._connect()
    
    def _connect(self):
        """Establish and maintain LEAP connection"""
        if self.leap is None:
            self.leap = get_leap_connection(use_mock=self.use_mock)
            max_retries = 50
            
            connected = False
            for attempt in range(1, max_retries + 1):
                if self.leap.connect(existing_only=(self.use_current_leap_state and not self.use_mock)):
                    connected = True
                    if attempt > 1:
                        logger.info(f"Connected to LEAP on retry {attempt}/{max_retries}")
                    break
                logger.warning(f"Failed to connect to LEAP (attempt {attempt}/{max_retries})")
            if not connected:
                if self.use_current_leap_state and not self.use_mock:
                    raise RuntimeError(
                        "Failed to attach to an already-open LEAP instance after "
                        f"{max_retries} attempts. Open LEAP manually first, then rerun."
                    )
                raise RuntimeError(f"Failed to connect to LEAP after {max_retries} attempts")
            
            area_name = self.config['leap_model_path']
            if self.use_current_leap_state and not self.use_mock:
                active_area = getattr(self.leap.leap.ActiveArea, "Name", "") if getattr(self.leap, "leap", None) else ""
                active_scenario = getattr(self.leap.leap.ActiveScenario, "Name", "") if getattr(self.leap, "leap", None) else ""

                if active_area != area_name:
                    raise RuntimeError(
                        f"LEAP is not currently on the required area. "
                        f"Expected '{area_name}', got '{active_area or 'None'}'."
                    )
                if active_scenario != self.scenario:
                    raise RuntimeError(
                        f"LEAP is not currently on the required scenario. "
                        f"Expected '{self.scenario}', got '{active_scenario or 'None'}'."
                    )

                logger.info(
                    "Using current LEAP state without reopening area or switching scenario: "
                    "area='%s', scenario='%s'",
                    active_area,
                    active_scenario
                )
            else:
                area_opened = False
                for attempt in range(1, max_retries + 1):
                    if self.leap.open_area(area_name):
                        area_opened = True
                        if attempt > 1:
                            logger.info(f"Opened LEAP area on retry {attempt}/{max_retries}: {area_name}")
                        break
                    logger.warning(
                        f"Failed to open LEAP area '{area_name}' (attempt {attempt}/{max_retries})"
                    )
                if not area_opened:
                    raise RuntimeError(f"Failed to open LEAP area after {max_retries} attempts: {area_name}")

                scenario_activated = False
                for attempt in range(1, max_retries + 1):
                    if self.leap.set_active_scenario(self.scenario):
                        scenario_activated = True
                        if attempt > 1:
                            logger.info(
                                f"Activated LEAP scenario on retry {attempt}/{max_retries}: "
                                f"{self.scenario}"
                            )
                        break
                    logger.warning(
                        f"Failed to activate LEAP scenario '{self.scenario}' "
                        f"(attempt {attempt}/{max_retries})"
                    )
                if not scenario_activated:
                    raise RuntimeError(
                        f"Failed to activate LEAP scenario after {max_retries} attempts: "
                        f"{self.scenario}"
                    )
            
            self.modifier = LEAPModelModifier(self.leap, params=self.params)
            self._scenario_set = True

    def _recover_connection(self, reason: str, force_restart: bool = False) -> bool:
        """
        Recover the LEAP session after a fatal error or proactive recycle point.
        """
        logger.warning(
            "Evaluation %s: %s",
            self.n_evaluations,
            reason
        )

        preserve_state = not self.use_current_leap_state
        recovered = False

        if self.leap is not None and not self.use_mock:
            if force_restart and not getattr(self.leap, 'attached_to_existing', False):
                restart_fn = getattr(self.leap, '_restart_leap_and_reconnect', None)
                if callable(restart_fn):
                    recovered = restart_fn()

            if not recovered:
                reconnect_fn = getattr(self.leap, 'reconnect', None)
                if callable(reconnect_fn):
                    recovered = reconnect_fn(preserve_state=preserve_state)

        if not recovered:
            try:
                if self.leap is not None:
                    self.leap.disconnect()
            except Exception as e:
                logger.debug(f"LEAP disconnect during recovery raised: {e}")

            self.leap = None
            self.modifier = None

            try:
                self._connect()
                recovered = True
            except Exception as e:
                logger.error(f"Failed to rebuild LEAP connection after recovery attempt: {e}")
                recovered = False

        if recovered:
            self.modifier = LEAPModelModifier(self.leap, params=self.params)
            logger.info("LEAP session recovered and ready for retry")

        return recovered

    def _maybe_recycle_connection(self):
        """Recycle the LEAP session periodically during long analyses."""
        if self.use_mock or self.use_current_leap_state:
            return
        if self.recycle_interval <= 0 or self.n_evaluations <= 1:
            return

        completed_evaluations = self.n_evaluations - 1
        if completed_evaluations % self.recycle_interval != 0:
            return

        self._recover_connection(
            f"Completed {completed_evaluations} evaluations; recycling LEAP to avoid "
            "long-session instability."
        )

    def _apply_parameters_with_retries(self, parameters: Dict[str, float], max_apply_retries: int = 50) -> bool:
        """Apply parameter writes with transient retry handling."""
        for attempt in range(1, max_apply_retries + 1):
            apply_success = self.modifier.apply_parameters(parameters)
            if apply_success:
                if attempt > 1:
                    logger.info(
                        f"Evaluation {self.n_evaluations}: parameters applied successfully "
                        f"on retry {attempt}/{max_apply_retries}"
                    )
                return True

            logger.warning(
                f"Evaluation {self.n_evaluations}: failed to apply parameters "
                f"(attempt {attempt}/{max_apply_retries})"
            )

        logger.error(
            f"Evaluation {self.n_evaluations} aborted because parameters could not be "
            f"applied after {max_apply_retries} attempts"
        )
        return False

    def _get_qoi_value(self) -> float:
        """Read the configured quantity of interest from LEAP."""
        qoi_cfg = self.qoi_config.get(self.qoi_name)

        if qoi_cfg is None:
            results = self.leap.get_results(self.qoi_name, 'Value', [self.year])
            if results and self.year in results and not np.isnan(results[self.year]):
                # Unknown QoIs are returned as-is because their units are not known here.
                return results[self.year]
            return np.nan

        if qoi_cfg['type'] == 'sum_processes':
            return self._get_total_emissions(qoi_cfg['variable'], self.year)

        if qoi_cfg['type'] == 'single_branch':
            branch = qoi_cfg['branch']
            variable = qoi_cfg['variable']
            results = self.leap.get_results(branch, variable, [self.year])

            if results and self.year in results and not np.isnan(results[self.year]):
                scale = qoi_cfg.get('scale', 1.0)
                return results[self.year] / scale if scale != 1.0 else results[self.year]

            logger.warning(f"No valid result for {self.qoi_name} at year {self.year}")
            return np.nan

        logger.error(f"Unknown QoI type: {qoi_cfg['type']}")
        return np.nan

    def _get_total_emissions(self, variable: str, year: int) -> float:
        """
        Get total emissions by summing across all electricity generation processes.
        Returns value in Million Tonnes (Mt) CO2e.
        """
        total = 0.0
        valid_count = 0
        
        for process_path in self.elec_gen_processes:
            try:
                results = self.leap.get_results(process_path, variable, [year])
                if results and year in results:
                    value = results[year]
                    if not np.isnan(value):
                        total += value
                        valid_count += 1
            except Exception as e:
                logger.debug(f"Could not get {variable} from {process_path}: {e}")
                continue
        
        if valid_count > 0:
            # Convert from kg to Million Tonnes (Mt): divide by 1e9
            total_mt = total / 1e9
            logger.debug(f"Summed {variable} from {valid_count} processes: {total} kg = {total_mt} Mt")
            return total_mt
        else:
            logger.warning(f"No valid emissions data found for year {year}")
            return np.nan

    def __call__(self, parameters: Dict[str, float]) -> float:
        """
        Evaluate LEAP model with given parameters
        """
        self.n_evaluations += 1
        max_evaluation_attempts = 2 if not self.use_mock else 1
        
        for eval_attempt in range(1, max_evaluation_attempts + 1):
            try:
                # Ensure connection is alive
                if self.leap is None or not self.leap.connected:
                    self._connect()

                self._maybe_recycle_connection()

                # Apply parameters (includes reset to original values).
                if not self._apply_parameters_with_retries(parameters):
                    if eval_attempt < max_evaluation_attempts and self._recover_connection(
                        "parameter application failed; rebuilding LEAP session before retrying the sample."
                    ):
                        continue
                    return np.nan

                # Run calculation
                calc_success = self.leap.calculate(wait=True)
                if not calc_success:
                    if eval_attempt < max_evaluation_attempts and self._recover_connection(
                        "calculation failed; rebuilding LEAP session before retrying the sample.",
                        force_restart=True
                    ):
                        continue

                    logger.warning(f"Calculation {self.n_evaluations} may have failed")
                    return np.nan

                return self._get_qoi_value()

            except Exception as e:
                logger.error(f"Evaluation {self.n_evaluations} failed: {e}")

                logger.debug(traceback.format_exc())

                if eval_attempt < max_evaluation_attempts and self._recover_connection(
                    "unexpected evaluation error; rebuilding LEAP session before retrying the sample.",
                    force_restart=True
                ):
                    continue
                return np.nan

        return np.nan

    def close(self):
        """Close LEAP connection"""
        if self.leap:
            try:
                self.leap.disconnect()
            except Exception as e:
                logger.error(f"Error closing LEAP connection: {e}")

