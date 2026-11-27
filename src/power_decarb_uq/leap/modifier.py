"""Write sampled parameter values into LEAP by rewriting branch expressions."""

import logging
import re
from typing import Dict, List, Tuple

from ..parameters import ParameterSpace

logger = logging.getLogger(__name__)


class LEAPModelModifier:
    """Apply uncertain parameters to LEAP using strategy-driven expression rewrites."""

    def __init__(self, leap_connection, params=None):
        self.leap = leap_connection
        self.params = params if params is not None else ParameterSpace()
        self.param_mappings = self._get_parameter_mappings()
        self._original_expressions = {}
        self._originals_saved = False

    def _get_parameter_mappings(self) -> Dict:
        """Build branch/variable mappings from the parameter definitions."""
        if self.params is not None:
            mappings = {}
            for name, param in self.params.parameters.items():
                mappings[name] = {
                    'branch': param.leap_branch,
                    'variable': param.leap_variable,
                    'application_mode': param.application_mode,
                    'endpoint_year': param.endpoint_year,
                    'original_expression': param.original_expression,
                    'display_unit': param.display_unit,
                }
            return mappings

    def _save_original_expressions(self):
        """Save original expressions for all mapped parameters."""
        if self._originals_saved:
            return

        for param_name, mapping in self.param_mappings.items():
            try:
                branch_path = mapping['branch']
                variable = mapping['variable']
                branch = self.leap.get_branch(branch_path)
                if branch:
                    var = branch.Variable(variable)
                    expr = var.Expression
                    if not expr:
                        expr = mapping.get('original_expression', '')
                    self._original_expressions[(branch_path, variable)] = expr
            except Exception as e:
                logger.debug(f"Could not save original for {param_name}: {e}")

        self._originals_saved = True
        logger.debug(f"Saved {len(self._original_expressions)} original expressions")

    def _get_original_expression(self, branch_path: str, variable: str, mapping: Dict) -> str:
        expr = self._original_expressions.get((branch_path, variable))
        if not expr:
            expr = mapping.get('original_expression', '')
        return str(expr)

    def _parse_interp_expression(self, expr: str) -> List[Tuple[int, str]]:
        match = re.search(r'Interp\s*\((.*)\)', expr, flags=re.IGNORECASE)
        if not match:
            raise ValueError(f"Expression is not Interp(...): {expr}")

        parts = [part.strip() for part in match.group(1).split(',')]
        if len(parts) % 2 != 0:
            raise ValueError(f"Interp expression has uneven arguments: {expr}")

        pairs = []
        for i in range(0, len(parts), 2):
            year = int(float(parts[i]))
            value_token = parts[i + 1]
            pairs.append((year, value_token))
        return pairs

    def _format_scalar_number(self, value: float) -> str:
        rounded = round(float(value), 6)
        if abs(rounded - round(rounded)) < 1e-9:
            return str(int(round(rounded)))
        return f"{rounded:.6f}".rstrip('0').rstrip('.')

    def _rebuild_interp_expression(self, pairs: List[Tuple[int, str]]) -> str:
        tokens = []
        for year, value_token in pairs:
            tokens.extend([str(year), value_token])
        return f"Interp({', '.join(tokens)})"

    def _build_endpoint_expression(self, param_name: str, sampled_value: float, mapping: Dict, original_expr: str) -> str:
        endpoint_year = mapping.get('endpoint_year')
        if endpoint_year is None:
            raise ValueError(f"Endpoint year missing for {param_name}")

        pairs = self._parse_interp_expression(original_expr)
        updated = False
        new_pairs: List[Tuple[int, str]] = []

        for year, token in pairs:
            if year == endpoint_year:
                if param_name == 'population_mult':
                    base_val = float(str(token).replace('%', '').strip())
                    new_val = base_val * sampled_value
                    new_token = self._format_scalar_number(new_val)
                elif token.endswith('%'):
                    new_token = f"{self._format_scalar_number(sampled_value * 100)}%"
                else:
                    new_token = self._format_scalar_number(sampled_value * 100)
                new_pairs.append((year, new_token))
                updated = True
            else:
                new_pairs.append((year, token))

        if not updated:
            raise ValueError(f"Could not find endpoint year {endpoint_year} in expression: {original_expr}")

        return self._rebuild_interp_expression(new_pairs)

    def _build_path_multiplier_expression(self, original_expr: str, multiplier: float) -> str:
        try:
            base_val = float(original_expr)
            return self._format_scalar_number(base_val * multiplier)
        except ValueError:
            return f"({original_expr}) * {self._format_scalar_number(multiplier)}"

    def _parse_growth_expression(self, expr: str) -> List[Tuple[int, float]]:
        match = re.search(r'GrowthFromYear\s*\((.*)\)', expr, flags=re.IGNORECASE)
        if not match:
            raise ValueError(f"Expression is not GrowthFromYear(...): {expr}")

        parts = [part.strip() for part in match.group(1).split(',')]
        if len(parts) % 2 != 0:
            raise ValueError(f"GrowthFromYear expression has uneven arguments: {expr}")

        pairs = []
        for i in range(0, len(parts), 2):
            year = int(float(parts[i]))
            rate = float(parts[i + 1].replace('%', '').strip())
            pairs.append((year, rate))
        return pairs

    def _build_growth_expression(self, original_expr: str, multiplier: float) -> str:
        pairs = self._parse_growth_expression(original_expr)
        scaled = []
        for year, rate in pairs:
            new_rate = max(0.0, min(rate * multiplier, 10.0))
            scaled.append(f"{year}, {self._format_scalar_number(new_rate)}%")
        return f"GrowthFromYear({', '.join(scaled)})"

    def _build_scalar_expression(self, sampled_value: float, mapping: Dict) -> str:
        if mapping.get('display_unit') == '%':
            return self._format_scalar_number(sampled_value * 100)
        return self._format_scalar_number(sampled_value)

    def reset_to_original(self):
        """Reset all parameters to their original expressions."""
        reset_count = 0
        for (branch_path, variable), original_expr in self._original_expressions.items():
            try:
                branch = self.leap.get_branch(branch_path)
                if branch:
                    var = branch.Variable(variable)
                    var.Expression = original_expr
                    reset_count += 1
            except Exception as e:
                logger.debug(f"Could not reset {branch_path}\\{variable}: {e}")

        logger.debug(f"Reset {reset_count} parameters to original values")

    def apply_parameters(self, parameters: Dict[str, float]) -> bool:
        """Apply a set of parameter values to the LEAP model."""
        if not self._originals_saved:
            self._save_original_expressions()

        self.reset_to_original()

        success = True
        applied_count = 0

        for param_name, value in parameters.items():
            mapping = self.param_mappings.get(param_name)
            if mapping is None:
                logger.warning(f"No mapping found for parameter: {param_name}")
                continue

            branch_path = mapping['branch']
            variable = mapping['variable']

            try:
                branch = self.leap.get_branch(branch_path)
                if not branch:
                    logger.warning(f"Branch not found: {branch_path}")
                    success = False
                    continue

                var = branch.Variable(variable)
                original_expr = self._get_original_expression(branch_path, variable, mapping)
                mode = mapping.get('application_mode', 'scalar')

                if mode == 'endpoint_interp':
                    new_expr = self._build_endpoint_expression(param_name, value, mapping, original_expr)
                elif mode == 'path_multiplier':
                    new_expr = self._build_path_multiplier_expression(original_expr, value)
                elif mode == 'growth_multiplier':
                    new_expr = self._build_growth_expression(original_expr, value)
                elif mode == 'scalar':
                    new_expr = self._build_scalar_expression(value, mapping)
                else:
                    raise ValueError(f"Unknown application mode '{mode}' for {param_name}")

                var.Expression = new_expr
                applied_count += 1
                logger.debug(f"Applied {param_name}: {new_expr}")
            except Exception as e:
                logger.warning(f"Failed to apply {param_name}: {e}")
                success = False

        logger.debug(f"Applied {applied_count}/{len(parameters)} parameters")
        return success
