"""
Module CryptoShield - Implémentation CoinJoin pour Bitcoin Testnet
"""

__version__ = "1.0.0"
__author__ = "CryptoShield Team"

from .coinjoin import CoinJoinManager
from .wallet import BitcoinWallet
from .testnet import TestnetConnection
from .faucet_helper import FaucetHelper

__all__ = ['CoinJoinManager', 'BitcoinWallet', 'TestnetConnection', 'FaucetHelper']
