"""
Bounty Page Parser for Code4rena and other bug bounty platforms
Extracts contract addresses from bounty scope pages
"""
import re
import requests
from urllib.parse import urlparse
from typing import List, Dict, Tuple
from bs4 import BeautifulSoup

import config


class BountyParser:
    """Parses bug bounty pages to extract contract addresses"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        })
    
    def detect_network_from_url(self, url: str) -> str:
        """
        Detect network from explorer URL
        
        Args:
            url: Explorer URL like https://basescan.org/address/0x...
        
        Returns:
            Network key (e.g., 'base', 'ethereum', 'moonbeam')
        """
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        
        # Check URL_TO_NETWORK mapping
        for pattern, network in config.URL_TO_NETWORK.items():
            if pattern in domain:
                return network
        
        return 'unknown'
    
    def extract_address_from_url(self, url: str) -> str:
        """
        Extract contract address from explorer URL
        
        Args:
            url: Explorer URL like https://basescan.org/address/0x...
        
        Returns:
            Contract address or empty string
        """
        # Match /address/0x... or /token/0x... patterns
        match = re.search(r'/(?:address|token)/(0x[a-fA-F0-9]{40})', url)
        if match:
            return match.group(1)
        return ''
    
    def parse_contracts_from_text(self, text: str) -> List[Dict]:
        """
        Parse contract information from text content
        
        Args:
            text: Text containing contract URLs
        
        Returns:
            List of dicts with 'name', 'address', 'network', 'url'
        """
        contracts = []
        
        # Pattern to match markdown links: [Name](URL)
        markdown_pattern = r'\[([^\]]+)\]\((https?://[^\)]+)\)'
        
        for match in re.finditer(markdown_pattern, text):
            name = match.group(1)
            url = match.group(2)
            
            # Skip non-contract URLs
            if '/address/' not in url and '/token/' not in url:
                continue
            
            address = self.extract_address_from_url(url)
            network = self.detect_network_from_url(url)
            
            if address:
                contracts.append({
                    'name': name,
                    'address': address,
                    'network': network,
                    'url': url
                })
        
        # Also match plain URLs
        url_pattern = r'https?://[^\s\)\]]+/(?:address|token)/0x[a-fA-F0-9]{40}'
        
        found_addresses = set(c['address'].lower() for c in contracts)
        
        for match in re.finditer(url_pattern, text):
            url = match.group(0)
            address = self.extract_address_from_url(url)
            
            if address and address.lower() not in found_addresses:
                network = self.detect_network_from_url(url)
                contracts.append({
                    'name': f'Contract_{address[:8]}',
                    'address': address,
                    'network': network,
                    'url': url
                })
                found_addresses.add(address.lower())
        
        return contracts
    
    def fetch_code4rena_bounty(self, url: str) -> Dict:
        """
        Fetch and parse a Code4rena bounty page
        
        Args:
            url: Code4rena bounty URL
        
        Returns:
            Dict with 'success', 'project_name', 'contracts', 'by_network', 'error'
        """
        result = {
            'success': False,
            'project_name': '',
            'contracts': [],
            'by_network': {},
            'error': None
        }
        
        try:
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            
            # Extract project name from URL
            # e.g., https://code4rena.com/bounties/moonwell -> moonwell
            url_parts = url.rstrip('/').split('/')
            project_name = url_parts[-1] if url_parts else 'unknown'
            result['project_name'] = project_name.replace('-', '_').title()
            
            # Parse HTML
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Get all text content
            text_content = soup.get_text()
            
            # Also get all links
            links = soup.find_all('a', href=True)
            link_text = ' '.join([
                f"[{link.get_text()}]({link['href']})" 
                for link in links 
                if 'address' in link['href'] or 'token' in link['href']
            ])
            
            # Combine and parse
            combined_text = text_content + ' ' + link_text
            contracts = self.parse_contracts_from_text(combined_text)
            
            # Remove duplicates by address
            seen = set()
            unique_contracts = []
            for c in contracts:
                key = c['address'].lower()
                if key not in seen:
                    seen.add(key)
                    unique_contracts.append(c)
            
            result['contracts'] = unique_contracts
            
            # Group by network
            by_network = {}
            for c in unique_contracts:
                network = c['network']
                if network not in by_network:
                    by_network[network] = []
                by_network[network].append(c)
            
            result['by_network'] = by_network
            result['success'] = True
            
        except requests.exceptions.RequestException as e:
            result['error'] = f'Network error: {str(e)}'
        except Exception as e:
            result['error'] = f'Error: {str(e)}'
        
        return result
    
    def get_supported_contracts(self, contracts: List[Dict]) -> Tuple[List[Dict], List[Dict]]:
        """
        Separate contracts into supported and unsupported networks
        
        Args:
            contracts: List of contract dicts
        
        Returns:
            Tuple of (supported, unsupported) contract lists
        """
        supported = []
        unsupported = []
        
        for c in contracts:
            if c['network'] in config.NETWORKS:
                supported.append(c)
            else:
                unsupported.append(c)
        
        return supported, unsupported


def parse_bounty_url(url: str) -> Dict:
    """
    Convenience function to parse a bounty URL
    """
    parser = BountyParser()
    return parser.fetch_code4rena_bounty(url)
