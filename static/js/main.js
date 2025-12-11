/**
 * Etherscan Code Fetcher - Frontend JavaScript
 */

// Toast notification system
const toast = {
    container: null,

    init() {
        this.container = document.getElementById('toastContainer');
    },

    show(message, type = 'info', duration = 4000) {
        const icons = {
            success: '✅',
            error: '❌',
            info: 'ℹ️',
            warning: '⚠️'
        };

        const toastEl = document.createElement('div');
        toastEl.className = `toast ${type}`;
        toastEl.innerHTML = `
            <span class="toast-icon">${icons[type]}</span>
            <span class="toast-message">${message}</span>
        `;

        this.container.appendChild(toastEl);

        setTimeout(() => {
            toastEl.style.animation = 'toastIn 0.3s ease reverse';
            setTimeout(() => toastEl.remove(), 300);
        }, duration);
    }
};

// API helper
const api = {
    async fetch(url, options = {}) {
        try {
            const response = await fetch(url, options);
            return await response.json();
        } catch (error) {
            console.error('API Error:', error);
            throw error;
        }
    },

    async getConfig() {
        return this.fetch('/api/config');
    },

    async saveSettings(settings) {
        return this.fetch('/api/config', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(settings)
        });
    },

    async fetchContract(data) {
        return this.fetch('/api/fetch', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
    },

    async fetchBatch(formData) {
        return this.fetch('/api/fetch-batch', {
            method: 'POST',
            body: formData
        });
    },

    async getProjects() {
        return this.fetch('/api/projects');
    },

    async validateAddress(address) {
        return this.fetch(`/api/validate-address?address=${encodeURIComponent(address)}`);
    }
};

// Settings modal
const settingsModal = {
    modal: null,
    apiKeyInput: null,
    downloadPathInput: null,
    apiStatus: null,
    pathStatus: null,

    init() {
        this.modal = document.getElementById('settingsModal');
        this.apiKeyInput = document.getElementById('apiKey');
        this.downloadPathInput = document.getElementById('downloadPath');
        this.apiStatus = document.getElementById('apiStatus');
        this.pathStatus = document.getElementById('pathStatus');

        document.getElementById('settingsBtn').addEventListener('click', () => this.open());
        document.getElementById('closeSettings').addEventListener('click', () => this.close());
        document.getElementById('saveSettings').addEventListener('click', () => this.saveSettings());

        // Close on backdrop click
        this.modal.querySelector('.modal-backdrop').addEventListener('click', () => this.close());

        // Load initial status
        this.checkStatus();
    },

    async checkStatus() {
        try {
            const config = await api.getConfig();

            // API Key status
            if (config.has_api_key) {
                this.apiStatus.className = 'api-status configured';
                this.apiStatus.textContent = '✅ API Key is configured';
            } else {
                this.apiStatus.className = 'api-status not-configured';
                this.apiStatus.textContent = '❌ API Key not set - Please add your key';
            }

            // Download path status
            if (config.download_dir) {
                this.pathStatus.className = 'api-status configured';
                this.pathStatus.textContent = `📂 Current: ${config.download_dir}`;
                this.downloadPathInput.placeholder = config.download_dir;
            }
        } catch (error) {
            this.apiStatus.className = 'api-status not-configured';
            this.apiStatus.textContent = '❌ Could not check API status';
        }
    },

    open() {
        this.modal.classList.remove('hidden');
        this.checkStatus();
    },

    close() {
        this.modal.classList.add('hidden');
    },

    async saveSettings() {
        const apiKey = this.apiKeyInput.value.trim();
        const downloadPath = this.downloadPathInput.value.trim();

        if (!apiKey && !downloadPath) {
            toast.show('Please enter at least one setting to update', 'warning');
            return;
        }

        const settings = {};
        if (apiKey) settings.api_key = apiKey;
        if (downloadPath) settings.download_dir = downloadPath;

        try {
            const result = await api.saveSettings(settings);
            if (result.success) {
                toast.show(result.message, 'success');
                this.apiKeyInput.value = '';
                this.downloadPathInput.value = '';
                this.checkStatus();
                this.close();
            } else {
                toast.show(result.error || 'Failed to save settings', 'error');
            }
        } catch (error) {
            toast.show('Failed to save settings', 'error');
        }
    }
};

// Address validation with debounce
const addressValidator = {
    input: null,
    icon: null,
    timeout: null,

    init() {
        this.input = document.getElementById('contractAddress');
        this.icon = document.getElementById('validationIcon');

        this.input.addEventListener('input', () => this.validate());
    },

    validate() {
        clearTimeout(this.timeout);
        const address = this.input.value.trim();

        if (!address) {
            this.icon.textContent = '';
            return;
        }

        // Quick client-side check
        if (!/^0x[a-fA-F0-9]{40}$/.test(address)) {
            this.icon.textContent = '❌';
            return;
        }

        this.icon.textContent = '⏳';

        this.timeout = setTimeout(async () => {
            try {
                const result = await api.validateAddress(address);
                this.icon.textContent = result.valid ? '✅' : '❌';
            } catch {
                this.icon.textContent = '⚠️';
            }
        }, 300);
    }
};

// Single contract fetch form
const fetchForm = {
    form: null,
    btn: null,

    init() {
        this.form = document.getElementById('fetchForm');
        this.btn = document.getElementById('fetchBtn');

        this.form.addEventListener('submit', (e) => this.submit(e));
    },

    setLoading(loading) {
        this.btn.disabled = loading;
        this.btn.querySelector('.btn-text').classList.toggle('hidden', loading);
        this.btn.querySelector('.btn-loading').classList.toggle('hidden', !loading);
    },

    async submit(e) {
        e.preventDefault();

        const projectName = document.getElementById('projectName').value.trim() || 'default';
        const network = document.getElementById('network').value;
        const address = document.getElementById('contractAddress').value.trim();
        const checkProxy = document.getElementById('checkProxy').checked;

        if (!address) {
            toast.show('Please enter a contract address', 'warning');
            return;
        }

        this.setLoading(true);

        try {
            const result = await api.fetchContract({
                project_name: projectName,
                network: network,
                address: address,
                check_proxy: checkProxy
            });

            if (result.success) {
                toast.show(`Successfully fetched ${result.contracts.length} contract(s)!`, 'success');
                resultsPanel.show([result]);
                projectsList.refresh();
                document.getElementById('contractAddress').value = '';
            } else {
                toast.show(result.error || 'Failed to fetch contract', 'error');
                resultsPanel.show([result]);
            }
        } catch (error) {
            toast.show('Network error. Please try again.', 'error');
        } finally {
            this.setLoading(false);
        }
    }
};

// Batch fetch form
const batchForm = {
    form: null,
    btn: null,
    uploadZone: null,
    fileInput: null,

    init() {
        this.form = document.getElementById('batchForm');
        this.btn = document.getElementById('batchBtn');
        this.uploadZone = document.getElementById('uploadZone');
        this.fileInput = document.getElementById('fileInput');

        this.form.addEventListener('submit', (e) => this.submit(e));

        // File upload
        this.uploadZone.addEventListener('click', () => this.fileInput.click());
        this.fileInput.addEventListener('change', (e) => this.handleFile(e.target.files[0]));

        // Drag and drop
        this.uploadZone.addEventListener('dragover', (e) => {
            e.preventDefault();
            this.uploadZone.classList.add('drag-over');
        });

        this.uploadZone.addEventListener('dragleave', () => {
            this.uploadZone.classList.remove('drag-over');
        });

        this.uploadZone.addEventListener('drop', (e) => {
            e.preventDefault();
            this.uploadZone.classList.remove('drag-over');
            if (e.dataTransfer.files.length) {
                this.handleFile(e.dataTransfer.files[0]);
            }
        });
    },

    handleFile(file) {
        if (!file) return;

        const reader = new FileReader();
        reader.onload = (e) => {
            document.getElementById('batchAddresses').value = e.target.result;
            toast.show(`Loaded ${file.name}`, 'info');
        };
        reader.readAsText(file);
    },

    setLoading(loading) {
        this.btn.disabled = loading;
        this.btn.querySelector('.btn-text').classList.toggle('hidden', loading);
        this.btn.querySelector('.btn-loading').classList.toggle('hidden', !loading);
    },

    async submit(e) {
        e.preventDefault();

        const projectName = document.getElementById('batchProjectName').value.trim() || 'default';
        const network = document.getElementById('batchNetwork').value;
        const addresses = document.getElementById('batchAddresses').value.trim();

        if (!addresses) {
            toast.show('Please enter addresses or upload a file', 'warning');
            return;
        }

        this.setLoading(true);

        const formData = new FormData();
        formData.append('project_name', projectName);
        formData.append('network', network);
        formData.append('addresses', addresses);
        formData.append('check_proxy', 'true');

        try {
            const result = await api.fetchBatch(formData);

            if (result.success) {
                toast.show(`Processed ${result.total} contracts: ${result.successful} successful, ${result.failed} failed`,
                    result.failed > 0 ? 'warning' : 'success');
                resultsPanel.show(result.results);
                projectsList.refresh();
            } else {
                toast.show(result.error || 'Batch processing failed', 'error');
            }
        } catch (error) {
            toast.show('Network error. Please try again.', 'error');
        } finally {
            this.setLoading(false);
        }
    }
};

// Results panel
const resultsPanel = {
    card: null,
    content: null,

    init() {
        this.card = document.getElementById('resultsCard');
        this.content = document.getElementById('resultsContent');
    },

    show(results) {
        this.content.innerHTML = '';

        results.forEach(result => {
            if (result.success) {
                result.contracts.forEach(contract => {
                    this.content.innerHTML += `
                        <div class="result-item success">
                            <span class="result-icon">✅</span>
                            <div class="result-details">
                                <div class="result-name">${contract.name} <span style="color: var(--text-muted); font-weight: normal;">(${contract.type})</span></div>
                                <div class="result-address">${contract.address}</div>
                                <div class="result-path">📁 ${contract.path}</div>
                            </div>
                        </div>
                    `;
                });
            } else {
                this.content.innerHTML += `
                    <div class="result-item error">
                        <span class="result-icon">❌</span>
                        <div class="result-details">
                            <div class="result-address">${result.address}</div>
                            <div class="result-error">${result.error}</div>
                        </div>
                    </div>
                `;
            }
        });

        this.card.classList.remove('hidden');
    }
};

// Projects list
const projectsList = {
    container: null,

    init() {
        this.container = document.getElementById('projectsList');
        document.getElementById('refreshProjects').addEventListener('click', () => this.refresh());
        this.refresh();
    },

    async refresh() {
        try {
            const result = await api.getProjects();
            this.render(result.projects);
        } catch (error) {
            console.error('Failed to load projects:', error);
        }
    },

    render(projects) {
        if (!projects || projects.length === 0) {
            this.container.innerHTML = `
                <div class="empty-state">
                    <span>📭</span>
                    <p>No projects yet. Fetch some contracts to get started!</p>
                </div>
            `;
            return;
        }

        this.container.innerHTML = projects.map(project => `
            <div class="project-item">
                <div class="project-header" onclick="projectsList.toggle(this)">
                    <div class="project-name">
                        <span>📁</span>
                        ${project.name}
                    </div>
                    <span class="project-count">${project.contract_count} contract(s)</span>
                </div>
                <div class="project-contracts">
                    ${project.contracts.map(contract => `
                        <div class="contract-item">
                            <span class="icon">📄</span>
                            <span>${contract.name}</span>
                        </div>
                    `).join('')}
                </div>
            </div>
        `).join('');
    },

    toggle(header) {
        const contracts = header.nextElementSibling;
        contracts.classList.toggle('expanded');
    }
};

// Bounty parser
const bountyParser = {
    form: null,
    parseBtn: null,
    fetchBtn: null,
    parsedContracts: null,
    projectNameEl: null,
    countEl: null,
    networkGroups: null,
    parsedData: null,

    init() {
        this.form = document.getElementById('bountyForm');
        this.parseBtn = document.getElementById('parseBtn');
        this.fetchBtn = document.getElementById('fetchAllBountyBtn');
        this.parsedContracts = document.getElementById('parsedContracts');
        this.projectNameEl = document.getElementById('parsedProjectName');
        this.countEl = document.getElementById('parsedCount');
        this.networkGroups = document.getElementById('networkGroups');

        if (this.form) {
            this.form.addEventListener('submit', (e) => this.parse(e));
        }
        if (this.fetchBtn) {
            this.fetchBtn.addEventListener('click', () => this.fetchAll());
        }
    },

    setLoading(btn, loading) {
        if (!btn) return;
        btn.disabled = loading;
        btn.querySelector('.btn-text')?.classList.toggle('hidden', loading);
        btn.querySelector('.btn-loading')?.classList.toggle('hidden', !loading);
    },

    async parse(e) {
        e.preventDefault();

        const url = document.getElementById('bountyUrl').value.trim();
        if (!url) {
            toast.show('Please enter a bounty URL', 'warning');
            return;
        }

        this.setLoading(this.parseBtn, true);

        try {
            const response = await fetch('/api/parse-bounty', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ url })
            });
            const result = await response.json();

            if (result.success) {
                this.parsedData = result;
                this.renderParsed(result);
                toast.show(`Found ${result.contracts.length} contracts!`, 'success');
            } else {
                toast.show(result.error || 'Failed to parse bounty page', 'error');
            }
        } catch (error) {
            toast.show('Network error. Please try again.', 'error');
        } finally {
            this.setLoading(this.parseBtn, false);
        }
    },

    renderParsed(data) {
        this.projectNameEl.textContent = data.project_name || 'Project Contracts';

        const supportedCount = data.contracts.filter(c => c.supported).length;
        this.countEl.textContent = `${supportedCount}/${data.contracts.length} supported`;

        // Group by network
        let html = '';
        for (const [network, contracts] of Object.entries(data.by_network)) {
            const supported = contracts[0]?.supported;
            const networkName = contracts[0]?.network_name || network;

            html += `
                <div class="network-group">
                    <div class="network-group-header ${supported ? 'supported' : 'unsupported'}">
                        <span>${supported ? '✅' : '❌'}</span>
                        <span>${networkName}</span>
                        <span class="network-badge ${supported ? '' : 'unsupported'}">${contracts.length}</span>
                    </div>
                    <div class="network-contracts">
                        ${contracts.map(c => `
                            <div class="bounty-contract-item">
                                <span class="contract-name">${c.name}</span>
                                <span class="contract-address">${c.address.slice(0, 10)}...${c.address.slice(-8)}</span>
                            </div>
                        `).join('')}
                    </div>
                </div>
            `;
        }

        this.networkGroups.innerHTML = html;
        this.parsedContracts.classList.remove('hidden');
    },

    async fetchAll() {
        if (!this.parsedData) {
            toast.show('Please parse a bounty page first', 'warning');
            return;
        }

        const supportedContracts = this.parsedData.contracts.filter(c => c.supported);
        if (supportedContracts.length === 0) {
            toast.show('No supported contracts to fetch', 'warning');
            return;
        }

        this.setLoading(this.fetchBtn, true);

        try {
            const response = await fetch('/api/fetch-bounty', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    project_name: this.parsedData.project_name,
                    contracts: supportedContracts,
                    check_proxy: true
                })
            });
            const result = await response.json();

            if (result.success) {
                toast.show(
                    `Fetched ${result.successful}/${result.total} contracts!`,
                    result.failed > 0 ? 'warning' : 'success'
                );
                resultsPanel.show(result.results);
                projectsList.refresh();
            } else {
                toast.show(result.error || 'Failed to fetch contracts', 'error');
            }
        } catch (error) {
            toast.show('Network error. Please try again.', 'error');
        } finally {
            this.setLoading(this.fetchBtn, false);
        }
    }
};

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', () => {
    toast.init();
    settingsModal.init();
    addressValidator.init();
    fetchForm.init();
    batchForm.init();
    resultsPanel.init();
    projectsList.init();
    bountyParser.init();

    // Check API key on load
    settingsModal.checkStatus();
});
