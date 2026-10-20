from __future__ import annotations

import logging
import sys

from tradingsys.forecasting import ForecastGenerator


def _configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.FileHandler("app.log"),
            logging.StreamHandler(sys.stdout),
        ],
    )


def main() -> None:
    _configure_logging()

    runner = ForecastGenerator()
    forecasts = runner.forecasts
    print(forecasts)
    forecasts.to_csv("forecasts.csv")
    runner.market_data.close_data.to_csv("close.csv")
    runner.market_data.data.to_csv("ohlcv.csv")
    runner.market_data.log_returns_close_data.to_csv("log_returns.csv")


if __name__ == "__main__":
    main()
