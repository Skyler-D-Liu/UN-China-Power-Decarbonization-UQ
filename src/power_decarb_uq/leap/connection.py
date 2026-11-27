"""COM automation client for the LEAP application (Windows only)."""

import logging
import os
import time
from typing import Dict, List

import numpy as np

logger = logging.getLogger(__name__)

try:
    import win32com.client
    HAS_WIN32COM = True
except ImportError:
    HAS_WIN32COM = False
    logger.debug("pywin32 not installed; only the mock LEAP backend is available.")


class LEAPConnection:
    """LEAP COM Interface Connection"""
    
    def __init__(self, visible: bool = True, timeout: int = 300):
        self.visible = visible
        self.timeout = timeout
        self.leap = None
        self.connected = False
        self.attached_to_existing = False
        self._last_existing_only = False
        
    def __enter__(self):
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()
        return False

    @staticmethod
    def _prepend_existing_paths(paths: List[str]):
        """Prepend existing directories to PATH for the current process."""
        existing = []
        current_parts = os.environ.get("PATH", "").split(os.pathsep)
        normalized_current = {os.path.normcase(os.path.normpath(p)) for p in current_parts if p}

        for path in paths:
            if not path:
                continue
            if os.path.isdir(path):
                norm = os.path.normcase(os.path.normpath(path))
                if norm not in normalized_current:
                    existing.append(path)
                    normalized_current.add(norm)

        if existing:
            os.environ["PATH"] = os.pathsep.join(existing + current_parts)

    def _configure_runtime_environment(self):
        """
        Ensure Julia/NEMO runtime paths are available to the current process.

        LEAP launches Julia and external solver executables from its own process.
        On this machine those paths are not always visible in fresh terminal
        sessions, so we inject them here before starting or attaching to LEAP.
        """
        nemo_depot = r"C:\ProgramData\NEMO\depot"
        settings_dir = os.path.join(os.path.expanduser("~"), "Documents", "LEAP Areas", "_Settings")
        candidate_paths = [
            r"C:\ProgramData\Julia\Julia-1.9.3\bin",
            r"C:\ProgramData\Julia\Julia-1.9.3\libexec\julia",
            os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "julia-1.9.4", "bin"),
            os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "julia-1.9.4", "libexec", "julia"),
            settings_dir,
            os.path.join(nemo_depot, "artifacts", "3fb1f0562f4bfbe9d22f7f2e506095c800807a9d", "bin"),  # HiGHS
            os.path.join(nemo_depot, "artifacts", "ede8b8ffb967bcc0a608305548128d1ff5605277", "bin"),  # Cbc
            os.path.join(nemo_depot, "artifacts", "045139e18384db7ad3054f8620be0848a26e813d", "bin"),  # GLPK
        ]

        self._prepend_existing_paths(candidate_paths)

        if os.path.isdir(nemo_depot):
            os.environ.setdefault("JULIA_DEPOT_PATH", nemo_depot)

    def connect(self, existing_only: bool = False) -> bool:
        """Connect to LEAP via COM"""
        if not HAS_WIN32COM:
            raise RuntimeError("pywin32 not installed. Cannot connect to LEAP.")

        try:
            self._last_existing_only = existing_only
            self._configure_runtime_environment()
            # Try to connect to existing LEAP instance first
            try:
                self.leap = win32com.client.GetActiveObject("LEAP.LEAPApplication")
                self.attached_to_existing = True
                logger.info("Connected to existing LEAP instance")
            except Exception:
                if existing_only:
                    logger.error("No existing LEAP instance found.")
                    self.connected = False
                    self.attached_to_existing = False
                    return False
                # Create new LEAP instance
                logger.info("Creating new LEAP instance...")
                self.leap = win32com.client.Dispatch("LEAP.LEAPApplication")
                self.attached_to_existing = False
            
            self.leap.Visible = self.visible
            self.connected = True
            
            # Wait for LEAP to be ready
            start_time = time.time()
            while not self.leap.ProgramStarted:
                if time.time() - start_time > self.timeout:
                    raise TimeoutError("LEAP startup timeout")
                time.sleep(0.5)
            
            logger.info("LEAP connection established")
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to LEAP: {e}")
            self.connected = False
            self.attached_to_existing = False
            return False
    
    def disconnect(self):
        """Disconnect from LEAP (but don't close it)"""
        if self.leap:
            try:
                self.leap = None
                self.connected = False
                logger.info("Disconnected from LEAP")
            except Exception as e:
                logger.error(f"Error disconnecting: {e}")

    @staticmethod
    def _error_text(error: Exception) -> str:
        """Normalize COM/database errors to lowercase text for matching."""
        return str(error).lower()

    def _is_fatal_calculation_error(self, error: Exception) -> bool:
        """
        Detect LEAP failures that usually leave the current session unusable.

        In practice the NexusDB/Vintage error keeps repeating for every later
        evaluation unless the area or application is reloaded.
        """
        error_text = self._error_text(error)
        fatal_markers = (
            "nexusdb",
            "root table",
            "table does not exist",
            "vintage",
        )
        return any(marker in error_text for marker in fatal_markers)

    def reconnect(self, preserve_state: bool = True) -> bool:
        """
        Reconnect to LEAP and restore the last area/scenario when appropriate.

        For runs that explicitly attach to the user's currently-open LEAP state,
        we avoid changing the active area/scenario on reconnect.
        """
        area_name = getattr(self, "_last_area", None)
        scenario_name = getattr(self, "_last_scenario", None)
        existing_only = self._last_existing_only

        try:
            self.disconnect()
        except Exception as e:
            logger.warning(f"Error during LEAP disconnect before reconnect: {e}")

        if not self.connect(existing_only=existing_only):
            return False

        if preserve_state and not existing_only:
            if area_name and not self.open_area(area_name):
                logger.error(f"Failed to reopen LEAP area during reconnect: {area_name}")
                return False
            if scenario_name and not self.set_active_scenario(scenario_name):
                logger.error(f"Failed to reactivate LEAP scenario during reconnect: {scenario_name}")
                return False

        logger.info("LEAP reconnect completed")
        return True
    
    def get_scenarios(self) -> List[str]:
        """Get list of all scenario names"""
        if not self.connected:
            return []
        try:
            scenarios = []
            for i in range(1, self.leap.Scenarios.Count + 1):
                scenarios.append(self.leap.Scenarios(i).Name)
            return scenarios
        except Exception as e:
            logger.error(f"Failed to get scenarios: {e}")
            return []
    
    def get_branch(self, branch_path: str):
        """Get a branch object by path"""
        try:
            return self.leap.Branch(branch_path)
        except Exception as e:
            logger.debug(f"Failed to get branch '{branch_path}': {e}")
            return None
    
    def get_results(self, branch_path: str, variable: str,
                   years: List[int], scenario: str = None) -> Dict[int, float]:
        """Get results from a branch for specified years"""
        results = {}
        
        try:
            branch = self.get_branch(branch_path)
            if not branch:
                return results
            
            var = branch.Variable(variable)
            
            if scenario:
                original_scenario = self.leap.ActiveScenario
                self.leap.ActiveScenario = scenario
            
            for year in years:
                try:
                    results[year] = float(var.Value(year))
                except:
                    results[year] = np.nan
            
            if scenario:
                self.leap.ActiveScenario = original_scenario
            
            return results
            
        except Exception as e:
            logger.error(f"Failed to get results from {branch_path}: {e}")
            return results
    
    def set_branch_value(self, branch_path: str, variable: str,
                        value: float, year: int = None,
                        scenario: str = None) -> bool:
        """Set a value on a branch"""
        try:
            branch = self.get_branch(branch_path)
            if not branch:
                return False
            
            var = branch.Variable(variable)
            
            if scenario:
                original_scenario = self.leap.ActiveScenario
                self.leap.ActiveScenario = scenario
            
            if year is not None:
                var.SetValue(year, value)
            else:
                var.Expression = str(value)
            
            if scenario:
                self.leap.ActiveScenario = original_scenario
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to set value on {branch_path}: {e}")
            return False
    
    def set_expression(self, branch_path: str, expression: str,
                      scenario: str = None) -> bool:
        """Set an expression on a branch"""
        try:
            branch = self.get_branch(branch_path)
            if not branch:
                return False
            
            var = branch.Variable("Expression")
            var.Expression = expression
            return True
        except Exception as e:
            logger.error(f"Failed to set expression on {branch_path}: {e}")
            return False

    def calculate(self, wait: bool = True, max_retries: int = 3) -> bool:
        """
        Run LEAP calculation
        
        IMPORTANT: Must call self.leap.Calculate() with capital C
        """
        last_error = None
        for attempt in range(max_retries):
            try:
                logger.debug(f"Starting LEAP calculation (attempt {attempt + 1}/{max_retries})...")
                
                # CRITICAL: Use self.leap.Calculate() with capital C
                # self.leap is the COM object (LEAP.LEAPApplication)
                self.leap.Calculate()
                
                if wait:
                    timeout = 600  # 10 minutes timeout
                    start = time.time()
                    check_count = 0
                    while self.leap.IsCalculating:
                        if time.time() - start > timeout:
                            logger.error("LEAP calculation timeout")
                            return False
                        time.sleep(1)
                        check_count += 1
                        if check_count % 10 == 0:
                            logger.debug(f"Still calculating... ({check_count}s)")
                    
                    # Wait a bit more for results to be ready
                    time.sleep(2)
                
                logger.debug("Calculation completed successfully")
                return True
                
            except Exception as e:
                last_error = e
                logger.error(f"Calculation failed (attempt {attempt + 1}/{max_retries}): {e}")
                if attempt >= max_retries - 1:
                    return False

                if self._is_fatal_calculation_error(e):
                    logger.warning(
                        "Detected a fatal LEAP/NexusDB calculation error; reconnecting "
                        "before retrying the calculation."
                    )
                    recovered = self.reconnect(preserve_state=not self._last_existing_only)

                    if not recovered and not self.attached_to_existing:
                        logger.warning(
                            "Soft reconnect failed after fatal calculation error; "
                            "attempting a full LEAP restart."
                        )
                        recovered = self._restart_leap_and_reconnect()

                    if recovered:
                        continue

                    logger.error(
                        "LEAP recovery failed after fatal calculation error: %s",
                        last_error
                    )

                time.sleep(2)
        
        return False

    def _restart_leap_and_reconnect(self) -> bool:
        """
        Completely restart LEAP application and reconnect.

        Returns True when LEAP is ready for another evaluation.
        """
        import subprocess
        
        try:
            # Step 1: Kill existing LEAP processes
            logger.info("Step 1: Killing existing LEAP processes...")
            try:
                subprocess.run(['taskkill', '/F', '/IM', 'leap.exe'], 
                             capture_output=True, timeout=30)
                time.sleep(5)
            except Exception as e:
                logger.warning(f"Could not kill LEAP process: {e}")
            
            # Step 2: Clear COM reference
            logger.info("Step 2: Clearing COM references...")
            self.leap = None
            self.connected = False
            time.sleep(5)
            
            # Step 3: Wait briefly for the database files and COM server to settle.
            logger.info("Step 3: Waiting 15 seconds for system to stabilize...")
            time.sleep(15)
            
            # Step 4: Create new LEAP instance
            logger.info("Step 4: Starting new LEAP instance...")
            self.leap = win32com.client.Dispatch("LEAP.LEAPApplication")
            self.leap.Visible = self.visible
            
            # Step 5: Wait for LEAP to start
            logger.info("Step 5: Waiting for LEAP to initialize...")
            start_time = time.time()
            while not self.leap.ProgramStarted:
                if time.time() - start_time > self.timeout:
                    raise TimeoutError("LEAP restart timeout")
                time.sleep(1)
            
            time.sleep(10)  # Extra wait for stability
            
            # Step 6: Reopen the area
            logger.info("Step 6: Reopening LEAP area...")
            if hasattr(self, '_last_area') and self._last_area:
                self.open_area(self._last_area)
            
            # Step 7: Reset scenario
            if hasattr(self, '_last_scenario') and self._last_scenario:
                self.set_active_scenario(self._last_scenario)
            
            self.connected = True
            logger.info("LEAP restarted successfully!")
            return True
            
        except Exception as e:
            logger.error(f"LEAP restart failed: {e}")
            return False
    
    def open_area(self, area_name: str) -> bool:
        """Open a LEAP area and remember it for reconnect/restart flows."""
        if not self.connected:
            return False
        
        try:
            logger.info(f"Opening area: {area_name}...")
            self._last_area = area_name
            self.leap.ActiveArea = area_name
            
            # Wait for area to fully load.
            time.sleep(5)
            
            current_area = self.leap.ActiveArea
            logger.info(f"Current active area: {current_area}")

            if area_name not in str(current_area):
                logger.warning(
                    f"Area may not have switched correctly. Requested: {area_name}, "
                    f"Current: {current_area}"
                )
            
            logger.info(f"Opened area: {area_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to open area '{area_name}': {e}")
            return False
    
    def set_active_scenario(self, scenario_name: str) -> bool:
        """Set the active scenario and remember it for reconnect/restart flows."""
        try:
            self._last_scenario = scenario_name
            self.leap.ActiveScenario = scenario_name
            logger.info(f"Switched to scenario: {scenario_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to switch scenario '{scenario_name}': {e}")
            
            # Fallback: try to resolve the scenario by iterating available scenarios.
            try:
                for i in range(1, self.leap.Scenarios.Count + 1):
                    scenario = self.leap.Scenarios.Item(i)
                    if scenario.Name == scenario_name or scenario.Abbreviation == scenario_name:
                        self._last_scenario = scenario.Name
                        self.leap.ActiveScenario = scenario.Name
                        logger.info(f"Switched to scenario: {scenario.Name}")
                        return True
            except Exception as e2:
                logger.error(f"Failed to find scenario '{scenario_name}' by iteration: {e2}")
            
            return False

    def reload_scenario(self, scenario_name: str) -> bool:
        """
        Reload scenario to reset all parameters to their original values
        
        This is important for Monte Carlo simulation where each evaluation
        should start from the same base state.
        """
        try:
            # Get list of available scenarios
            scenarios = self.get_scenarios()
            
            # Scenarios that cannot be set as active (LEAP special scenarios)
            invalid_scenarios = ['Current Accounts', 'Current Account']
            
            # Find a valid different scenario to switch to temporarily
            temp_scenario = None
            for s in scenarios:
                if s != scenario_name and s not in invalid_scenarios:
                    temp_scenario = s
                    break
            
            if temp_scenario:
                logger.debug(f"Reloading scenario by switching: {scenario_name} -> {temp_scenario} -> {scenario_name}")
                self.leap.ActiveScenario = temp_scenario
                time.sleep(0.5)
                self.leap.ActiveScenario = scenario_name
                time.sleep(0.5)
                logger.debug(f"Scenario reloaded: {scenario_name}")
                return True
            else:
                # No valid alternative scenario found, try reopening the area
                logger.debug("No valid alternative scenario, reopening area to reset")
                try:
                    # Just re-set the active scenario without switching
                    self.leap.ActiveScenario = scenario_name
                    time.sleep(0.5)
                    return True
                except Exception as e:
                    logger.warning(f"Could not reload scenario: {e}")
                    return False
                
        except Exception as e:
            logger.error(f"Failed to reload scenario: {e}")
            return False

    @property
    def base_year(self) -> int:
        try:
            return self.leap.BaseYear
        except:
            return None
    
    @property
    def end_year(self) -> int:
        try:
            return self.leap.EndYear
        except:
            return None
