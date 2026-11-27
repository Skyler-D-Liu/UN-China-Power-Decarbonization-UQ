from power_decarb_uq import ParameterSpace

VALID_MODES = {"endpoint_interp", "path_multiplier", "growth_multiplier", "scalar"}


def test_parameter_space_has_twenty_parameters():
    assert len(ParameterSpace()) == 20


def test_bounds_and_modes_are_well_formed():
    for name, p in ParameterSpace().parameters.items():
        low, high = p.bounds
        assert low < high, name
        assert p.application_mode in VALID_MODES, name
        assert p.leap_branch and p.leap_variable, name
        if p.application_mode == "endpoint_interp":
            assert p.endpoint_year is not None, name


def test_lhs_sample_respects_bounds():
    space = ParameterSpace()
    X = space.sample_lhs(64, seed=0)
    assert X.shape == (64, 20)
    for i, (low, high) in enumerate(space.get_parameter_bounds().values()):
        assert X[:, i].min() >= low and X[:, i].max() <= high
