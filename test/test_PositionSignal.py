"""PositionSignal: forecasts turned into volatility-targeted positions."""


def test_position_data_has_no_nans_in_period(env):
    df = env.period.during(env.position_signal.dump_data())
    assert df.notna().all().all(), "Position data has missing values"


def test_position_data_is_point_in_time(env, cut_env, assert_point_in_time):
    assert_point_in_time(full=env.position_signal.dump_data(), cut=cut_env.position_signal.dump_data())
