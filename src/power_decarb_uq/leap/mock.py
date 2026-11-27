"""
Synthetic stand-in for LEAP used in tests and the ``--demo`` mode.

The mock responds to the same expression writes as the real model, so the
full UQ pipeline can be exercised on any OS without a LEAP installation.
Its outputs are illustrative only and carry no physical meaning.
"""

import logging
import re
import time
from typing import Dict, List, Optional, Tuple

import numpy as np

logger = logging.getLogger(__name__)


class MockLEAPConnection:
    """
    Mock LEAP Connection for Testing
    
    Simulates LEAP model behavior for testing the UQ framework without
    requiring actual LEAP installation. Generates synthetic but realistic
    outputs based on input parameters.
    """
    
    def __init__(self, visible: bool = False, timeout: int = 300):
        self.visible = visible
        self.timeout = timeout
        self.connected = False
        self.current_area = None
        self.active_scenario = "BAU"
        self._data = {}
        self._rng = np.random.default_rng(42)  # Reproducible randomness
        
    def __enter__(self):
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()
        return False
    
    def connect(self, existing_only: bool = False):
        self.connected = True
        logger.info("[MOCK] Connected to mock LEAP")
        return True
    
    def disconnect(self):
        self.connected = False
        logger.info("[MOCK] Disconnected from mock LEAP")
    
    def open_area(self, area_name: str):
        self.current_area = area_name
        logger.info(f"[MOCK] Opened area: {area_name}")
        return True
    
    def get_scenarios(self):
        return ["BAS", "BAU", "AMB", "OPT"]
    
    def set_active_scenario(self, scenario: str):
        self.active_scenario = scenario
        return True
    

    def calculate(self, wait: bool = True):
        """
        Simulate LEAP calculation
        
        In mock mode, this triggers the synthetic model to compute
        outputs based on stored parameters.
        """
        logger.debug("[MOCK] Running calculation...")
        time.sleep(0.05)  # Simulate some computation time
        return True
    

    def get_branch(self, branch_path: str):
        """
        Get a mock branch object
        
        Returns a MockBranch that can provide simulated results.
        """
        return MockBranch(branch_path, self._data, self._rng)
    
    def get_results(self, branch_path: str, variable: str,
                   years: List[int], scenario: str = None) -> Dict[int, float]:
        """
        Get simulated results from a branch for specified years
        
        This mock implementation generates realistic synthetic data
        based on the parameters that have been set.
        """
        results = {}
        
        try:
            branch = self.get_branch(branch_path)
            if not branch:
                return results
            
            var = branch.Variable(variable)
            
            for year in years:
                try:
                    results[year] = float(var.Value(year))
                except Exception as e:
                    logger.debug(f"Failed to get value for year {year}: {e}")
                    results[year] = np.nan
            
            return results
            
        except Exception as e:
            logger.error(f"Failed to get results from {branch_path}: {e}")
            return results

    def set_branch_value(self, branch_path: str, variable: str,
                        value: float, year: int = None,
                        scenario: str = None) -> bool:
        """
        Store parameter value for later use in mock calculations
        
        Stores values in multiple formats to ensure they can be retrieved
        by the mock model regardless of how they're referenced.
        """
        # Extract parameter name from branch path
        param_name = branch_path.split('\\')[-1].lower().replace(' ', '_')
        
        # Store with multiple keys for flexibility
        self._data[param_name] = value
        self._data[f"{param_name}_{variable.lower().replace(' ', '_')}"] = value
        self._data[f"{branch_path}_{variable}"] = value
        
        # Special handling: map to standardized parameter names
        # This ensures consistency with the names in parameters.py
        if 'Solar' in branch_path or 'solar' in branch_path.lower():
            if 'Capital Cost' in variable:
                self._data['solar_capital_cost'] = value
            elif 'Maximum Availability' in variable:
                self._data['solar_max_availability'] = value / 100 if value > 1 else value
            elif 'Exogenous Capacity' in variable:
                self._data['solar_exogenous_capacity'] = value
            elif 'Lifetime' in variable:
                self._data['solar_lifetime'] = value
                
        elif 'Wind' in branch_path and 'Landbased' in branch_path:
            if 'Capital Cost' in variable:
                self._data['wind_capital_cost'] = value
            elif 'Maximum Availability' in variable:
                self._data['wind_max_availability'] = value / 100 if value > 1 else value
            elif 'Exogenous Capacity' in variable:
                self._data['wind_exogenous_capacity'] = value
                
        elif 'Nuclear' in branch_path:
            if 'Capital Cost' in variable:
                self._data['nuclear_capital_cost'] = value
            elif 'Maximum Availability' in variable:
                self._data['nuclear_max_availability'] = value / 100 if value > 1 else value
                
        elif 'Coal' in branch_path:
            if 'Capital Cost' in variable:
                self._data['coal_capital_cost'] = value
            elif 'Exogenous Capacity' in variable:
                self._data['coal_exogenous_capacity'] = value
                
        elif 'NG Steam' in branch_path or 'Natural Gas' in branch_path:
            if 'Capital Cost' in variable:
                self._data['ng_capital_cost'] = value
                
        elif 'BESS' in branch_path or 'Battery' in branch_path:
            if 'Capital Cost' in variable:
                self._data['bess_capital_cost'] = value
        
        # Handle GDP growth rate
        if 'GDP' in branch_path:
            # Extract growth rate from "Growth(4.5%)" format if needed
            if isinstance(value, str) and 'Growth' in value:
                try:
                    growth_val = float(value.replace('Growth(', '').replace('%)', '')) / 100
                    self._data['gdp_growth_rate'] = growth_val
                except:
                    pass
            else:
                self._data['gdp_growth_rate'] = value if value < 1 else value / 100
        
        # Handle interest rate
        if 'Interest Rate' in variable:
            self._data['interest_rate'] = value / 100 if value > 1 else value
        
        logger.debug(f"[MOCK] Stored {param_name} = {value}")
        return True
    
    @property
    def base_year(self):
        return 2023
    
    @property
    def end_year(self):
        return 2060

class MockBranch:
    """
    Mock LEAP Branch for testing
    
    Simulates a LEAP branch that can return Variable objects
    with synthetic but realistic values.
    """
    
    def __init__(self, branch_path: str, data: Dict, rng: np.random.Generator):
        self.branch_path = branch_path
        self._data = data
        self._rng = rng
    
    def Variable(self, variable_name: str):
        """Return a mock variable object"""
        return MockVariable(self.branch_path, variable_name, self._data, self._rng)

class MockVariable:
    """
    Mock LEAP Variable for testing
    
    Generates synthetic values based on the branch type and stored parameters.
    The mock model simulates a simplified energy system where:
    - CO2 emissions depend on coal capacity and renewable penetration
    - Generation depends on capacity and availability factors
    """
    
    def __init__(self, branch_path: str, variable_name: str, 
                 data: Dict, rng: np.random.Generator):
        self.branch_path = branch_path
        self.variable_name = variable_name
        self._data = data
        self._rng = rng
    
    @property
    def Expression(self) -> str:
        """Return the stored mock expression when available."""
        return self._data.get(f"{self.branch_path}_{self.variable_name}_expression", "")

    @Expression.setter
    def Expression(self, value: str):
        """Store expression writes so mock mode exercises the same code path."""
        self._data[f"{self.branch_path}_{self.variable_name}_expression"] = value
        self._apply_expression_to_mock_state(value)

    def _parse_interp_last_value(self, expression: str) -> Optional[float]:
        match = re.search(r'Interp\s*\((.*)\)', expression, flags=re.IGNORECASE)
        if not match:
            return None
        parts = [part.strip() for part in match.group(1).split(',')]
        if len(parts) < 2:
            return None
        token = parts[-1].replace('%', '').strip()
        try:
            return float(token)
        except ValueError:
            return None

    def _parse_growth_first_rate(self, expression: str) -> Optional[float]:
        match = re.search(r'GrowthFromYear\s*\((.*)\)', expression, flags=re.IGNORECASE)
        if not match:
            return None
        parts = [part.strip() for part in match.group(1).split(',')]
        if len(parts) < 2:
            return None
        token = parts[1].replace('%', '').strip()
        try:
            return float(token) / 100.0
        except ValueError:
            return None

    def _parse_scaled_expression(self, expression: str) -> Optional[Tuple[str, float]]:
        match = re.match(r'^\((.*)\)\s*\*\s*([0-9.]+)\s*$', expression.strip())
        if not match:
            return None
        base_expr = match.group(1).strip()
        try:
            multiplier = float(match.group(2))
        except ValueError:
            return None
        return base_expr, multiplier

    def _extract_mock_numeric_value(self, expression: str) -> Optional[float]:
        expression = expression.strip()

        try:
            return float(expression.replace('%', '').strip())
        except ValueError:
            pass

        interp_last = self._parse_interp_last_value(expression)
        if interp_last is not None:
            return interp_last

        growth_rate = self._parse_growth_first_rate(expression)
        if growth_rate is not None:
            return growth_rate

        scaled = self._parse_scaled_expression(expression)
        if scaled is not None:
            base_expr, multiplier = scaled
            base_val = self._extract_mock_numeric_value(base_expr)
            if base_val is not None:
                return base_val * multiplier

        return None

    def _apply_expression_to_mock_state(self, expression: str):
        """Update mock state so Expression writes influence mock outputs."""
        value = self._extract_mock_numeric_value(expression)
        if value is None:
            return

        branch_path = self.branch_path
        variable = self.variable_name
        param_name = branch_path.split('\\')[-1].lower().replace(' ', '_')

        self._data[param_name] = value
        self._data[f"{param_name}_{variable.lower().replace(' ', '_')}"] = value
        self._data[f"{branch_path}_{variable}"] = value

        if 'Solar' in branch_path or 'solar' in branch_path.lower():
            if 'Capital Cost' in variable:
                self._data['solar_capital_cost'] = value
            elif 'Maximum Availability' in variable:
                self._data['solar_max_availability'] = value / 100 if value > 1 else value
            elif 'Exogenous Capacity' in variable:
                self._data['solar_exogenous_capacity'] = value

        elif 'Wind' in branch_path and 'Landbased' in branch_path:
            if 'Capital Cost' in variable:
                self._data['wind_capital_cost'] = value
            elif 'Maximum Availability' in variable:
                self._data['wind_max_availability'] = value / 100 if value > 1 else value
            elif 'Exogenous Capacity' in variable:
                self._data['wind_exogenous_capacity'] = value

        elif 'Offshore Wind' in branch_path:
            if 'Capital Cost' in variable:
                self._data['offshore_wind_capital_cost'] = value
            elif 'Maximum Availability' in variable:
                self._data['wind_max_availability'] = value / 100 if value > 1 else value

        elif 'Nuclear' in branch_path:
            if 'Capital Cost' in variable:
                self._data['nuclear_capital_cost'] = value
            elif 'Maximum Availability' in variable:
                self._data['nuclear_max_availability'] = value / 100 if value > 1 else value

        elif 'Coal' in branch_path:
            if 'Capital Cost' in variable:
                self._data['coal_capital_cost'] = value
            elif 'Exogenous Capacity' in variable:
                self._data['coal_exogenous_capacity'] = value

        elif 'NG Steam' in branch_path or 'Natural Gas' in branch_path:
            if 'Capital Cost' in variable:
                self._data['ng_capital_cost'] = value
            elif 'Exogenous Capacity' in variable:
                self._data['ng_exogenous_capacity'] = value

        elif 'BESS' in branch_path or 'Battery' in branch_path:
            if 'Capital Cost' in variable:
                self._data['bess_capital_cost'] = value
            elif 'Exogenous Capacity' in variable:
                self._data['bess_exogenous_capacity'] = value

        if 'GDP' in branch_path:
            growth_rate = self._parse_growth_first_rate(expression)
            if growth_rate is not None:
                self._data['gdp_growth_rate'] = growth_rate

        if 'Interest Rate' in variable:
            self._data['interest_rate'] = value / 100 if value > 1 else value
    
    def Value(self, year: int) -> float:
        """
        Generate a synthetic value for the given year
        
        The mock model creates plausible outputs that respond to
        input parameters in expected ways:
        - More coal capacity → more CO2
        - More solar/wind capacity → less CO2
        - Higher availability → more generation
        """
        # Base year factor (emissions grow over time without intervention)
        year_factor = 1.0 + 0.02 * (year - 2023)
        
        # Get stored parameters with defaults (all 20 parameters)
        coal_cap = self._data.get('coal_exogenous_capacity', 
                   self._data.get('coal_capital_cost', 1000))
        solar_cap = self._data.get('solar_exogenous_capacity', 
                    self._data.get('solar_capital_cost', 1000))
        wind_cap = self._data.get('wind_exogenous_capacity',
                   self._data.get('wind_capital_cost', 500))
        
        solar_avail = self._data.get('solar_max_availability', 0.20)
        wind_avail = self._data.get('wind_max_availability', 0.28)
        nuclear_avail = self._data.get('nuclear_max_availability', 0.90)
        
        gdp_growth = self._data.get('gdp_growth_rate', 0.045)
        
        # Normalize capacities (these might be stored as raw values)
        if coal_cap > 100:
            coal_cap = coal_cap  # Already in GW
        if solar_cap > 100:
            solar_cap = solar_cap
        if wind_cap > 100:
            wind_cap = wind_cap
            
        # Convert availability if stored as percentage
        if solar_avail > 1:
            solar_avail = solar_avail / 100
        if wind_avail > 1:
            wind_avail = wind_avail / 100
        if nuclear_avail > 1:
            nuclear_avail = nuclear_avail / 100
        
        # Determine output based on branch type
        branch_lower = self.branch_path.lower()
        
        if 'carbon dioxide' in branch_lower or 'co2' in branch_lower:
            # CO2 Emissions Model (Million Tonnes)
            # Base emissions from coal
            base_emissions = 5000  # Mt CO2 baseline for China-scale model
            
            # Coal contribution (main source)
            coal_emissions = coal_cap * 0.8 * 8760 * 0.001  # Simplified emission factor
            
            # Renewable displacement effect
            renewable_generation = (solar_cap * solar_avail + wind_cap * wind_avail) * 8760
            displacement_factor = renewable_generation * 0.0005
            
            # GDP growth effect (more growth = more demand = more emissions)
            if isinstance(gdp_growth, str) and 'Growth' in gdp_growth:
                # Parse "Growth(4.5%)" format
                try:
                    gdp_growth = float(gdp_growth.replace('Growth(', '').replace('%)', '')) / 100
                except:
                    gdp_growth = 0.045
            
            gdp_effect = 1.0 + (gdp_growth - 0.04) * 5  # Sensitivity to GDP
            
            # Calculate final emissions
            emissions = (base_emissions + coal_emissions - displacement_factor) * year_factor * gdp_effect
            
            # Add some noise for realism
            noise = self._rng.normal(0, emissions * 0.02)
            emissions = max(0, emissions + noise)
            
            return emissions
            
        elif 'solar' in branch_lower:
            # Solar generation (TWh)
            generation = solar_cap * solar_avail * 8760 / 1000  # Convert to TWh
            noise = self._rng.normal(0, generation * 0.05)
            return max(0, generation + noise)
            
        elif 'wind' in branch_lower:
            # Wind generation (TWh)
            generation = wind_cap * wind_avail * 8760 / 1000
            noise = self._rng.normal(0, generation * 0.05)
            return max(0, generation + noise)
            
        elif 'coal' in branch_lower:
            # Coal generation (TWh)
            coal_avail = 0.65  # Typical coal availability
            generation = coal_cap * coal_avail * 8760 / 1000
            noise = self._rng.normal(0, generation * 0.03)
            return max(0, generation + noise)
            
        elif 'nuclear' in branch_lower:
            # Nuclear generation (TWh)
            nuclear_cap = self._data.get('nuclear_exogenous_capacity', 50)  # Default 50 GW
            generation = nuclear_cap * nuclear_avail * 8760 / 1000
            noise = self._rng.normal(0, generation * 0.02)
            return max(0, generation + noise)
            
        else:
            # Generic output with some parameter sensitivity
            base_value = 1000 * year_factor
            noise = self._rng.normal(0, base_value * 0.1)
            return base_value + noise
