from .TradingSystemEnvironment import TradingSystemEnvironment
# from ._Monitor import TradingSystemEnvironmentMonitor
from rich.logging import RichHandler
from rich.console import Console
import logging

logging.basicConfig(
    level=logging.WARNING,  # third-party libraries (yfinance, urllib3, ...): problems only
    format="%(message)s",
    datefmt="[%X]",
    handlers=[RichHandler(
        console=Console(),
        show_time=True,
        show_level=True,
        show_path=False,
        rich_tracebacks=True,
    )],
    force=True,
)
logging.getLogger(__name__).setLevel(logging.INFO)  # our code; use DEBUG for more
