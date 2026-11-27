"""
Command-line interface.

Examples:
    python -m power_decarb_uq --demo
    python -m power_decarb_uq -c configs/leap_area.json --year 2050 -o outputs/bau_2050
"""

import argparse
import logging
import os
import time
from typing import List, Optional
from datetime import datetime

from .config import ExperimentConfig
from .leap import LEAPConnection
from .pipeline import run_uq_pipeline

logger = logging.getLogger(__name__)


def run_demo():
    """Run demonstration with mock LEAP"""
    logger.info("Running DEMO mode with mock LEAP...")
    
    run_uq_pipeline(
        n_mc_samples=100,          # Small for demo
        n_sobol_samples=30,        # Small for demo
        n_univariate_grid=10,
        n_univariate_samples=20,
        qoi_name='Total CO2 Emissions',
        year=2050,
        scenario='BAU',
        use_mock=True,
        output_dir='outputs/demo'
    )


def wait_for_manual_scenario_selection(config_path: str,
                                       scenario: str,
                                       timeout_seconds: int = 1800,
                                       poll_seconds: int = 2) -> bool:
    """
    Open LEAP visibly, open the configured area, then wait until the user
    manually switches LEAP to the requested scenario.
    """
    config = ExperimentConfig(config_path)
    area_name = config.config.get('leap_model_path')

    leap = LEAPConnection(visible=True, timeout=300)
    if not leap.connect():
        logger.error("Could not start or connect to LEAP.")
        return False

    if area_name and not leap.open_area(area_name):
        logger.error(f"Could not open LEAP area '{area_name}'.")
        return False

    print("\n" + "=" * 72)
    print("LEAP has been opened for manual scenario selection.")
    print(f"Please switch LEAP to scenario: {scenario}")
    if area_name:
        print(f"Required area: {area_name}")
    print("After you switch it in the GUI, this script will detect it and continue.")
    print(f"Polling LEAP state every {max(1, poll_seconds)} second(s)...")
    print("=" * 72 + "\n")

    deadline = time.time() + max(1, timeout_seconds)
    while time.time() < deadline:
        try:
            active_area = getattr(leap.leap.ActiveArea, "Name", "") if leap.leap.ActiveArea else ""
            active_scenario = getattr(leap.leap.ActiveScenario, "Name", "") if leap.leap.ActiveScenario else ""
            remaining_seconds = max(0, int(deadline - time.time()))
            print(
                f"[Waiting] area='{active_area or 'None'}', "
                f"scenario='{active_scenario or 'None'}', "
                f"time_left={remaining_seconds}s"
            )
            if active_area == area_name and active_scenario == scenario:
                logger.info(
                    "Detected manual LEAP selection: area='%s', scenario='%s'",
                    active_area,
                    active_scenario
                )
                print(f"Detected active scenario '{active_scenario}'. Starting analysis...\n")
                return True
        except Exception as e:
            logger.debug(f"Waiting for manual scenario selection: {e}")
            print(f"[Waiting] Could not read LEAP state yet: {e}")

        time.sleep(max(1, poll_seconds))

    logger.error(
        "Timed out after %s seconds waiting for scenario '%s'.",
        timeout_seconds,
        scenario
    )
    return False


DEFAULT_CONFIG = os.path.join('configs', 'leap_area.json')


def main(argv: Optional[List[str]] = None):
    parser = argparse.ArgumentParser(
        description='LEAP Direct Monte Carlo Uncertainty Quantification Analysis',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m power_decarb_uq --demo                                   # mock LEAP, small budget
  python -m power_decarb_uq --mock --mc-samples 200                  # quick mock test
  python -m power_decarb_uq --year 2050 --mc-samples 500             # real LEAP run
  python -m power_decarb_uq --skip-sobol --skip-univariate           # Phase 1 only
  python -m power_decarb_uq --skip-mc --skip-univariate -o outputs/bau_2050  # Phase 2 only
  python -m power_decarb_uq --skip-mc --skip-sobol -o outputs/bau_2050       # Phase 3 only
        """
    )
    
    parser.add_argument('--demo', action='store_true', 
                        help='Run demo with mock LEAP')
    parser.add_argument('--config', '-c', type=str, default=DEFAULT_CONFIG,
                        help=f'LEAP area configuration file (default: {DEFAULT_CONFIG})')
    parser.add_argument('--mc-samples', type=int, default=500, 
                        help='Monte Carlo samples for confidence intervals (default: 500)')
    parser.add_argument('--sobol-samples', type=int, default=100, 
                        help='Base samples for Sobol indices (default: 100)')
    parser.add_argument('--univariate-grid', type=int, default=5, 
                        help='Grid points for univariate effects (default: 5)')
    parser.add_argument('--univariate-samples', type=int, default=20, 
                        help='Samples per grid point (default: 20)')
    parser.add_argument('--qoi', type=str, default='Total CO2 Emissions', 
                        help='Quantity of interest')
    parser.add_argument('--year', type=int, default=2050, 
                        help='Target year')
    parser.add_argument('--scenario', type=str, default='Business as Usual', 
                        help='Scenario name')
    parser.add_argument('--mock', action='store_true', 
                        help='Use mock LEAP connection')
    parser.add_argument('--output', '-o', type=str, default='outputs/run',
                        help='Output directory (default: outputs/run)')
    parser.add_argument('--skip-mc', action='store_true',
                        help='Skip Monte Carlo sampling (Phase 1)')
    parser.add_argument('--skip-sobol', action='store_true',
                        help='Skip Sobol index calculation (Phase 2)')
    parser.add_argument('--skip-univariate', action='store_true',
                        help='Skip univariate effects calculation (Phase 3)')
    parser.add_argument('--wait-for-manual-scenario', action='store_true',
                        help='Open LEAP and wait until you manually switch to the requested scenario')
    parser.add_argument('--manual-timeout', type=int, default=1800,
                        help='Seconds to wait for manual scenario selection (default: 1800)')
    parser.add_argument('--use-current-leap-state', action='store_true',
                        help='Use the currently open LEAP area and active scenario exactly as they are')

    args = parser.parse_args(argv)
    
    # Setup logging
    os.makedirs('logs', exist_ok=True)
    log_filename = os.path.join('logs', f'uq_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log')
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(name)s - %(message)s',
        handlers=[
            logging.FileHandler(log_filename, encoding='utf-8'),
            logging.StreamHandler()
        ]
    )
    
    if args.demo:
        run_demo()
    else:
        if args.wait_for_manual_scenario and not args.mock:
            config_path = args.config
            if not wait_for_manual_scenario_selection(
                config_path=config_path,
                scenario=args.scenario,
                timeout_seconds=args.manual_timeout
            ):
                raise SystemExit(1)

        run_uq_pipeline(
            config_path=args.config,
            n_mc_samples=args.mc_samples,
            n_sobol_samples=args.sobol_samples,
            n_univariate_grid=args.univariate_grid,
            n_univariate_samples=args.univariate_samples,
            qoi_name=args.qoi,
            year=args.year,
            scenario=args.scenario,
            use_mock=args.mock,
            output_dir=args.output,
            skip_mc=args.skip_mc,
            skip_sobol=args.skip_sobol,
            skip_univariate=args.skip_univariate,
            use_current_leap_state=args.use_current_leap_state
        )


if __name__ == '__main__':
    main()
