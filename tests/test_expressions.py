"""Expression rewriting is what actually perturbs LEAP, so test it directly."""

import pytest

from power_decarb_uq.leap import LEAPModelModifier, MockLEAPConnection


@pytest.fixture
def modifier():
    return LEAPModelModifier(MockLEAPConnection())


def test_endpoint_interp_replaces_only_the_endpoint(modifier):
    mapping = {"endpoint_year": 2060}
    out = modifier._build_endpoint_expression("hydro_cf", 0.7, mapping, "Interp(2023, 40, 2060, 55)")
    assert out == "Interp(2023, 40, 2060, 70)"


def test_endpoint_interp_keeps_percent_suffix(modifier):
    mapping = {"endpoint_year": 2050}
    out = modifier._build_endpoint_expression("urbanization_rate", 0.8, mapping, "Interp(2023, 66%, 2050, 78%)")
    assert out == "Interp(2023, 66%, 2050, 80%)"


def test_population_multiplier_rescales_node(modifier):
    mapping = {"endpoint_year": 2050}
    out = modifier._build_endpoint_expression("population_mult", 0.5, mapping, "Interp(2030, 1400, 2050, 1300)")
    assert out == "Interp(2030, 1400, 2050, 650)"


def test_path_multiplier(modifier):
    assert modifier._build_path_multiplier_expression("100", 1.2) == "120"
    assert modifier._build_path_multiplier_expression("Interp(2025,1,2060,2)", 0.5) == "(Interp(2025,1,2060,2)) * 0.5"


def test_growth_multiplier_scales_every_node(modifier):
    out = modifier._build_growth_expression("GrowthFromYear(2024, 5%, 2030, 4%)", 1.1)
    assert out == "GrowthFromYear(2024, 5.5%, 2030, 4.4%)"


def test_scalar_percent(modifier):
    assert modifier._build_scalar_expression(0.035, {"display_unit": "%"}) == "3.5"
