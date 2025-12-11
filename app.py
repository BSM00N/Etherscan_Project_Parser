"""
Flask Web Application for Etherscan Code Fetcher
"""
import os
import json
from pathlib import Path
from flask import Flask, render_template, request, jsonify

import config
from etherscan_fetcher import EtherscanFetcher

app = Flask(__name__)

# In-memory storage for API key and settings (can be set via UI)
runtime_config = {
    'api_key': config.ETHERSCAN_API_KEY,
    'download_dir': str(config.DOWNLOAD_DIR)
}


@app.route('/')
def index():
    """Main page"""
    return render_template('index.html', networks=config.NETWORKS)


@app.route('/api/config', methods=['GET', 'POST'])
def api_config():
    """Get or set configuration"""
    if request.method == 'POST':
        data = request.get_json()
        updated = []
        
        if 'api_key' in data and data['api_key']:
            runtime_config['api_key'] = data['api_key']
            updated.append('API key')
        
        if 'download_dir' in data:
            new_path = data['download_dir'].strip()
            if new_path:
                # Validate and create directory
                try:
                    path = Path(new_path)
                    path.mkdir(parents=True, exist_ok=True)
                    runtime_config['download_dir'] = str(path.absolute())
                    updated.append('Download directory')
                except Exception as e:
                    return jsonify({'success': False, 'error': f'Invalid path: {str(e)}'})
            else:
                # Reset to default
                runtime_config['download_dir'] = str(config.DOWNLOAD_DIR)
                updated.append('Download directory (reset to default)')
        
        if updated:
            return jsonify({'success': True, 'message': f'Updated: {", ".join(updated)}'})
        return jsonify({'success': False, 'error': 'No settings provided'})
    
    return jsonify({
        'has_api_key': bool(runtime_config['api_key']),
        'download_dir': runtime_config['download_dir'],
        'networks': list(config.NETWORKS.keys()),
        'default_network': config.DEFAULT_NETWORK
    })


@app.route('/api/fetch', methods=['POST'])
def fetch_contract():
    """Fetch a single contract"""
    data = request.get_json()
    
    address = data.get('address', '').strip()
    project_name = data.get('project_name', 'default').strip()
    network = data.get('network', 'ethereum')
    check_proxy = data.get('check_proxy', True)
    
    if not address:
        return jsonify({'success': False, 'error': 'Address is required'})
    
    if not project_name:
        project_name = 'default'
    
    # Sanitize project name
    project_name = "".join(c for c in project_name if c.isalnum() or c in '._- ')
    
    fetcher = EtherscanFetcher(
        api_key=runtime_config['api_key'],
        network=network,
        download_dir=runtime_config['download_dir']
    )
    
    result = fetcher.fetch_and_save(project_name, address, check_proxy=check_proxy)
    return jsonify(result)


@app.route('/api/fetch-batch', methods=['POST'])
def fetch_batch():
    """Fetch multiple contracts from uploaded file or text"""
    project_name = request.form.get('project_name', 'default').strip()
    network = request.form.get('network', 'ethereum')
    check_proxy = request.form.get('check_proxy', 'true').lower() == 'true'
    
    # Sanitize project name
    project_name = "".join(c for c in project_name if c.isalnum() or c in '._- ')
    if not project_name:
        project_name = 'default'
    
    addresses = []
    
    # Check for file upload
    if 'file' in request.files:
        file = request.files['file']
        if file.filename:
            content = file.read().decode('utf-8')
            addresses = [line.strip() for line in content.splitlines() if line.strip()]
    
    # Check for text input
    if not addresses and 'addresses' in request.form:
        text = request.form.get('addresses', '')
        addresses = [line.strip() for line in text.splitlines() if line.strip()]
    
    if not addresses:
        return jsonify({'success': False, 'error': 'No addresses provided'})
    
    fetcher = EtherscanFetcher(
        api_key=runtime_config['api_key'],
        network=network,
        download_dir=runtime_config['download_dir']
    )
    
    results = []
    for address in addresses:
        if fetcher.is_valid_address(address):
            result = fetcher.fetch_and_save(project_name, address, check_proxy=check_proxy)
            results.append(result)
        else:
            results.append({
                'success': False,
                'address': address,
                'error': 'Invalid address format'
            })
    
    success_count = sum(1 for r in results if r['success'])
    return jsonify({
        'success': True,
        'total': len(results),
        'successful': success_count,
        'failed': len(results) - success_count,
        'results': results
    })


@app.route('/api/projects')
def list_projects():
    """List all downloaded projects"""
    projects = []
    
    if config.DOWNLOAD_DIR.exists():
        for project_dir in config.DOWNLOAD_DIR.iterdir():
            if project_dir.is_dir():
                contracts = []
                for contract_dir in project_dir.iterdir():
                    if contract_dir.is_dir():
                        metadata_file = contract_dir / 'metadata.json'
                        if not metadata_file.exists():
                            # Check subfolders for proxy contracts
                            for subfolder in ['proxy', 'implementation']:
                                sub_meta = contract_dir / subfolder / 'metadata.json'
                                if sub_meta.exists():
                                    metadata_file = sub_meta
                                    break
                        
                        if metadata_file.exists():
                            try:
                                metadata = json.loads(metadata_file.read_text())
                                contracts.append({
                                    'name': contract_dir.name,
                                    'path': str(contract_dir),
                                    'metadata': metadata
                                })
                            except:
                                contracts.append({
                                    'name': contract_dir.name,
                                    'path': str(contract_dir),
                                    'metadata': None
                                })
                
                projects.append({
                    'name': project_dir.name,
                    'path': str(project_dir),
                    'contract_count': len(contracts),
                    'contracts': contracts
                })
    
    return jsonify({
        'success': True,
        'projects': projects
    })


@app.route('/api/validate-address')
def validate_address():
    """Validate an Ethereum address"""
    address = request.args.get('address', '')
    fetcher = EtherscanFetcher()
    is_valid = fetcher.is_valid_address(address)
    return jsonify({'valid': is_valid, 'address': address})


@app.route('/api/parse-bounty', methods=['POST'])
def parse_bounty():
    """Parse a bug bounty page to extract contract addresses"""
    from bounty_parser import BountyParser
    
    data = request.get_json()
    url = data.get('url', '').strip()
    
    if not url:
        return jsonify({'success': False, 'error': 'URL is required'})
    
    parser = BountyParser()
    result = parser.fetch_code4rena_bounty(url)
    
    if result['success']:
        # Add network support info
        for contract in result['contracts']:
            contract['supported'] = contract['network'] in config.NETWORKS
            if contract['network'] in config.NETWORKS:
                contract['network_name'] = config.NETWORKS[contract['network']]['name']
            else:
                contract['network_name'] = f"Unknown ({contract['network']})"
    
    return jsonify(result)


@app.route('/api/fetch-bounty', methods=['POST'])
def fetch_bounty():
    """Fetch all contracts from a parsed bounty"""
    data = request.get_json()
    
    project_name = data.get('project_name', 'default').strip()
    contracts = data.get('contracts', [])
    check_proxy = data.get('check_proxy', True)
    
    if not contracts:
        return jsonify({'success': False, 'error': 'No contracts provided'})
    
    # Sanitize project name
    project_name = "".join(c for c in project_name if c.isalnum() or c in '._- ')
    if not project_name:
        project_name = 'default'
    
    results = []
    
    for contract in contracts:
        address = contract.get('address', '')
        network = contract.get('network', 'ethereum')
        
        # Skip unsupported networks
        if network not in config.NETWORKS:
            results.append({
                'success': False,
                'address': address,
                'network': network,
                'error': f'Unsupported network: {network}'
            })
            continue
        
        fetcher = EtherscanFetcher(
            api_key=runtime_config['api_key'],
            network=network,
            download_dir=runtime_config['download_dir']
        )
        
        result = fetcher.fetch_and_save(project_name, address, check_proxy=check_proxy)
        result['network'] = network
        result['contract_name'] = contract.get('name', '')
        results.append(result)
    
    success_count = sum(1 for r in results if r.get('success'))
    return jsonify({
        'success': True,
        'total': len(results),
        'successful': success_count,
        'failed': len(results) - success_count,
        'results': results
    })


if __name__ == '__main__':
    print(f"""
╔═══════════════════════════════════════════════════════════╗
║         Etherscan Code Fetcher for Web3 Bug Bounty        ║
╠═══════════════════════════════════════════════════════════╣
║  Server: http://{config.FLASK_HOST}:{config.FLASK_PORT}                            ║
║  API Key: {'Configured ✓' if runtime_config['api_key'] else 'Not set (set via UI)'}                           ║
╚═══════════════════════════════════════════════════════════╝
    """)
    app.run(
        host=config.FLASK_HOST,
        port=config.FLASK_PORT,
        debug=config.FLASK_DEBUG
    )

