"""
Configuration management for Etherscan Code Fetcher
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Base paths
BASE_DIR = Path(__file__).parent
DOWNLOAD_DIR = Path(os.getenv('DOWNLOAD_DIR', BASE_DIR / 'downloads'))

# Ensure download directory exists
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Etherscan API Configuration
ETHERSCAN_API_KEY = os.getenv('ETHERSCAN_API_KEY', '')

# Etherscan API V2 Configuration
# V2 uses a single endpoint with chainid parameter
ETHERSCAN_API_V2_URL = 'https://api.etherscan.io/v2/api'

# Network configurations - easily extensible for future chains
NETWORKS = {
    'ethereum': {
        'name': 'Ethereum Mainnet',
        'chainid': 1,
        'rpc_url': 'https://eth.llamarpc.com',
        'explorer_url': 'https://etherscan.io',
    },
    'goerli': {
        'name': 'Goerli Testnet',
        'chainid': 5,
        'rpc_url': 'https://rpc.ankr.com/eth_goerli',
        'explorer_url': 'https://goerli.etherscan.io',
    },
    'sepolia': {
        'name': 'Sepolia Testnet',
        'chainid': 11155111,
        'rpc_url': 'https://rpc.ankr.com/eth_sepolia',
        'explorer_url': 'https://sepolia.etherscan.io',
    },
    'polygon': {
        'name': 'Polygon Mainnet',
        'chainid': 137,
        'rpc_url': 'https://polygon-rpc.com',
        'explorer_url': 'https://polygonscan.com',
    },
    'arbitrum': {
        'name': 'Arbitrum One',
        'chainid': 42161,
        'rpc_url': 'https://arb1.arbitrum.io/rpc',
        'explorer_url': 'https://arbiscan.io',
    },
    'base': {
        'name': 'Base',
        'chainid': 8453,
        'rpc_url': 'https://mainnet.base.org',
        'explorer_url': 'https://basescan.org',
    },
    'optimism': {
        'name': 'Optimism',
        'chainid': 10,
        'rpc_url': 'https://mainnet.optimism.io',
        'explorer_url': 'https://optimistic.etherscan.io',
    },
    'bsc': {
        'name': 'BNB Smart Chain',
        'chainid': 56,
        'rpc_url': 'https://bsc-dataseed.binance.org',
        'explorer_url': 'https://bscscan.com',
    },
    'moonbeam': {
        'name': 'Moonbeam',
        'chainid': 1284,
        'rpc_url': 'https://rpc.api.moonbeam.network',
        'explorer_url': 'https://moonscan.io',
        'api_url': 'https://api-moonbeam.moonscan.io/api',  # Moonscan has separate API
    },
    'moonriver': {
        'name': 'Moonriver',
        'chainid': 1285,
        'rpc_url': 'https://rpc.api.moonriver.moonbeam.network',
        'explorer_url': 'https://moonriver.moonscan.io',
        'api_url': 'https://api-moonriver.moonscan.io/api',  # Moonscan has separate API
    },
}

# URL patterns to network mapping (for auto-detection from explorer URLs)
URL_TO_NETWORK = {
    'etherscan.io': 'ethereum',
    'basescan.org': 'base',
    'arbiscan.io': 'arbitrum',
    'polygonscan.com': 'polygon',
    'optimistic.etherscan.io': 'optimism',
    'bscscan.com': 'bsc',
    'moonscan.io': 'moonbeam',
    'moonbeam.moonscan.io': 'moonbeam',
    'moonriver.moonscan.io': 'moonriver',
    'sepolia.etherscan.io': 'sepolia',
    'goerli.etherscan.io': 'goerli',
}

# Default network
DEFAULT_NETWORK = 'ethereum'

# Flask settings
FLASK_HOST = os.getenv('FLASK_HOST', '127.0.0.1')
FLASK_PORT = int(os.getenv('FLASK_PORT', 5000))
FLASK_DEBUG = os.getenv('FLASK_DEBUG', 'true').lower() == 'true'

# EIP-1967 Implementation Slot (for proxy detection)
IMPLEMENTATION_SLOT = '0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc'

