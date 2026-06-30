"""RustChain Wallet CLI — Command-line RTC management."""

from .cli import main
from .crypto import Wallet, generate_wallet
from .client import RustChainClient

__version__ = "0.1.0"
__all__ = ["main", "Wallet", "generate_wallet", "RustChainClient"]
