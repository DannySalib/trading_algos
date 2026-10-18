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
    runner.ohlcv.close_data.to_csv("close.csv")
    runner.ohlcv.data.to_csv("ohlcv.csv")


if __name__ == "__main__":
    main()
