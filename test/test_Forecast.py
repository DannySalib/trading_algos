"""Forecast: trading signals scaled by volatility to an average size of 10, capped at +-20."""


def test_forecast_data_has_no_nans_in_period(env):
    df = env.period.during(env.forecast.dump_data())
    assert df.notna().all().all(), "Forecast data has missing values"


def test_forecast_data_is_point_in_time(env, cut_env, assert_point_in_time):
    assert_point_in_time(full=env.forecast.dump_data(), cut=cut_env.forecast.dump_data())
