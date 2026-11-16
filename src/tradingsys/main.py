from __future__ import annotations

import logging
import sys

from .tradingsys import TradingSys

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

    tradingsys = TradingSys()

    tradingsys.position.df.to_csv('position.csv')
    tradingsys.market_data.log_returns_close_data.to_csv('log_ret.csv')
    tradingsys.market_data.close_data.to_csv('close.csv')


if __name__ == "__main__":
    main()
