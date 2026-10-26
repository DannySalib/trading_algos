from __future__ import annotations

import logging
import sys

from tradingsys import system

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

    tradingsys = system.System()
    print(tradingsys.forecast.combined_df)

if __name__ == "__main__":
    main()
