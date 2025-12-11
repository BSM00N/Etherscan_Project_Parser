"""
Etherscan API Client for fetching verified smart contract source code
"""
import json
import re
import requests
from pathlib import Path
from typing import Optional
from web3 import Web3

import config


class EtherscanFetcher:
    """Fetches and saves smart contract source code from Etherscan"""
    
    def __init__(self, api_key: str = None, network: str = 'ethereum', download_dir: str = None):
        self.api_key = api_key or config.ETHERSCAN_API_KEY
        self.network = network
        self.network_config = config.NETWORKS.get(network, config.NETWORKS['ethereum'])
        
        # Some networks (Moonbeam, Moonriver) have their own API endpoints
        if 'api_url' in self.network_config:
            self.api_url = self.network_config['api_url']
            self.use_v2_api = False
        else:
            self.api_url = config.ETHERSCAN_API_V2_URL
            self.use_v2_api = True
        
        self.chainid = self.network_config['chainid']
        self.rpc_url = self.network_config['rpc_url']
        
        # Set download directory
        self.download_dir = Path(download_dir) if download_dir else config.DOWNLOAD_DIR
        
        # Initialize Web3 for proxy detection
        self.w3 = Web3(Web3.HTTPProvider(self.rpc_url))
    
    def is_valid_address(self, address: str) -> bool:
        """Check if address is a valid Ethereum address"""
        return bool(re.match(r'^0x[a-fA-F0-9]{40}$', address))
    
    def fetch_source_code(self, address: str) -> dict:
        """
        Fetch verified source code from Etherscan API V2
        
        Returns:
            dict with keys: success, contract_name, source_files, metadata, error
        """
        if not self.is_valid_address(address):
            return {'success': False, 'error': 'Invalid address format'}
        
        if not self.api_key:
            return {'success': False, 'error': 'API key not configured'}
        
        # Build API params
        params = {
            'module': 'contract',
            'action': 'getsourcecode',
            'address': address,
            'apikey': self.api_key
        }
        
        # V2 API uses chainid parameter, legacy APIs don't
        if self.use_v2_api:
            params['chainid'] = self.chainid
        
        try:
            response = requests.get(self.api_url, params=params, timeout=30)
            data = response.json()
            
            if data['status'] != '1' or not data['result']:
                return {'success': False, 'error': data.get('message', 'Unknown error')}
            
            result = data['result'][0]
            
            # Check if contract is verified
            if not result.get('SourceCode'):
                return {'success': False, 'error': 'Contract source code not verified'}
            
            contract_name = result.get('ContractName', 'Unknown')
            source_code = result['SourceCode']
            
            # Parse source files
            source_files = self._parse_source_code(source_code, contract_name)
            
            # Extract metadata
            metadata = {
                'address': address,
                'contract_name': contract_name,
                'compiler_version': result.get('CompilerVersion', ''),
                'optimization_used': result.get('OptimizationUsed', '0') == '1',
                'optimization_runs': int(result.get('Runs', 0)),
                'evm_version': result.get('EVMVersion', 'default'),
                'license_type': result.get('LicenseType', ''),
                'proxy': result.get('Proxy', '0') == '1',
                'implementation': result.get('Implementation', ''),
                'network': self.network,
            }
            
            return {
                'success': True,
                'contract_name': contract_name,
                'source_files': source_files,
                'metadata': metadata,
                'is_proxy': metadata['proxy'],
            }
            
        except requests.exceptions.RequestException as e:
            return {'success': False, 'error': f'Network error: {str(e)}'}
        except Exception as e:
            return {'success': False, 'error': f'Error: {str(e)}'}
    
    def _parse_source_code(self, source_code: str, contract_name: str) -> dict:
        """
        Parse source code which can be:
        1. Single file (plain Solidity)
        2. Multiple files (JSON format with {{ }})
        3. Standard JSON input format
        """
        source_files = {}
        
        # Try to parse as JSON (multi-file format)
        if source_code.startswith('{'):
            try:
                parsed = json.loads(source_code)
                if 'sources' in parsed:
                    # Standard JSON input format
                    for path, content in parsed['sources'].items():
                        source_files[path] = content.get('content', '')
                else:
                    # Simple JSON format
                    for path, content in parsed.items():
                        source_files[path] = content.get('content', content) if isinstance(content, dict) else content
                return source_files
            except json.JSONDecodeError:
                pass
        
        # Handle double-braced JSON format {{...}}
        if source_code.startswith('{{'):
            try:
                # Remove outer braces
                inner = source_code[1:-1]
                parsed = json.loads(inner)
                if 'sources' in parsed:
                    for path, content in parsed['sources'].items():
                        source_files[path] = content.get('content', '')
                else:
                    for path, content in parsed.items():
                        source_files[path] = content.get('content', content) if isinstance(content, dict) else content
                return source_files
            except json.JSONDecodeError:
                pass
        
        # Single file - use contract name as filename
        source_files[f'{contract_name}.sol'] = source_code
        return source_files
    
    def detect_proxy_implementation(self, address: str) -> Optional[str]:
        """
        Detect if contract is a proxy and return implementation address
        Uses EIP-1967 standard storage slot
        """
        try:
            # Read implementation slot
            impl_slot = self.w3.eth.get_storage_at(
                Web3.to_checksum_address(address),
                config.IMPLEMENTATION_SLOT
            )
            
            # Convert to address (last 20 bytes)
            impl_address = '0x' + impl_slot.hex()[-40:]
            
            # Check if it's a valid non-zero address
            if impl_address != '0x' + '0' * 40:
                return Web3.to_checksum_address(impl_address)
            
            return None
        except Exception:
            return None
    
    def save_contract(self, project_name: str, address: str, 
                     source_files: dict, metadata: dict,
                     subfolder: str = None) -> Path:
        """
        Save contract source files to disk
        
        Args:
            project_name: Name of the project folder
            address: Contract address
            source_files: Dict of {filename: content}
            metadata: Contract metadata
            subfolder: Optional subfolder (e.g., 'proxy', 'implementation')
        
        Returns:
            Path to saved contract directory
        """
        contract_name = metadata.get('contract_name', 'Unknown')
        short_address = address[:10]
        
        # Create directory name: ContractName_0xABC123...
        dir_name = f"{contract_name}_{short_address}"
        
        # Build path
        contract_dir = self.download_dir / project_name / dir_name
        if subfolder:
            contract_dir = contract_dir / subfolder
        
        contract_dir.mkdir(parents=True, exist_ok=True)
        
        # Save source files
        for filepath, content in source_files.items():
            # Preserve directory structure
            file_path = contract_dir / filepath
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(content, encoding='utf-8')
        
        # Save metadata
        metadata_path = contract_dir / 'metadata.json'
        metadata_path.write_text(json.dumps(metadata, indent=2), encoding='utf-8')
        
        return contract_dir
    
    def fetch_and_save(self, project_name: str, address: str, 
                       check_proxy: bool = True) -> dict:
        """
        Fetch contract source code and save to disk
        Automatically handles proxy contracts
        
        Returns:
            dict with result information
        """
        result = {
            'success': False,
            'address': address,
            'project': project_name,
            'contracts': [],
            'error': None
        }
        
        # Fetch main contract
        fetch_result = self.fetch_source_code(address)
        
        if not fetch_result['success']:
            result['error'] = fetch_result['error']
            return result
        
        # Determine if we need proxy handling
        is_proxy = fetch_result.get('is_proxy', False)
        impl_address = None
        
        if check_proxy:
            # Try to detect implementation even if Etherscan doesn't report it
            impl_address = self.detect_proxy_implementation(address)
            if impl_address:
                is_proxy = True
        
        # Save main contract
        if is_proxy and impl_address:
            # Save as proxy
            saved_path = self.save_contract(
                project_name, address,
                fetch_result['source_files'],
                fetch_result['metadata'],
                subfolder='proxy'
            )
            result['contracts'].append({
                'type': 'proxy',
                'address': address,
                'name': fetch_result['contract_name'],
                'path': str(saved_path)
            })
            
            # Fetch and save implementation
            impl_result = self.fetch_source_code(impl_address)
            if impl_result['success']:
                impl_saved_path = self.save_contract(
                    project_name, address,  # Use proxy address for folder
                    impl_result['source_files'],
                    impl_result['metadata'],
                    subfolder='implementation'
                )
                result['contracts'].append({
                    'type': 'implementation',
                    'address': impl_address,
                    'name': impl_result['contract_name'],
                    'path': str(impl_saved_path)
                })
        else:
            # Save as regular contract
            saved_path = self.save_contract(
                project_name, address,
                fetch_result['source_files'],
                fetch_result['metadata']
            )
            result['contracts'].append({
                'type': 'contract',
                'address': address,
                'name': fetch_result['contract_name'],
                'path': str(saved_path)
            })
        
        result['success'] = True
        result['metadata'] = fetch_result['metadata']
        return result


def fetch_contracts_from_file(filepath: str, project_name: str, 
                              api_key: str = None, network: str = 'ethereum') -> list:
    """
    Batch fetch contracts from a file containing addresses (one per line)
    """
    fetcher = EtherscanFetcher(api_key=api_key, network=network)
    results = []
    
    with open(filepath, 'r') as f:
        addresses = [line.strip() for line in f if line.strip()]
    
    for address in addresses:
        if fetcher.is_valid_address(address):
            result = fetcher.fetch_and_save(project_name, address)
            results.append(result)
    
    return results
