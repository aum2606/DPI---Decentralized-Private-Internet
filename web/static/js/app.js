/**
 * DPI Web Dashboard - Frontend Application
 * 
 * Handles all UI interactions and API communication for the
 * Decentralized Private Internet dashboard.
 */

// ==================== API Client ====================

const api = {
    baseUrl: '/api',

    async request(endpoint, options = {}) {
        const url = `${this.baseUrl}${endpoint}`;
        const config = {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            },
            ...options
        };

        try {
            const response = await fetch(url, config);
            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || 'Request failed');
            }

            return data;
        } catch (error) {
            console.error('API Error:', error);
            throw error;
        }
    },

    get(endpoint, params = {}) {
        const query = new URLSearchParams(params).toString();
        const url = query ? `${endpoint}?${query}` : endpoint;
        return this.request(url, { method: 'GET' });
    },

    post(endpoint, data) {
        return this.request(endpoint, {
            method: 'POST',
            body: JSON.stringify(data)
        });
    },

    delete(endpoint) {
        return this.request(endpoint, {
            method: 'DELETE'
        });
    },

    // Form data for file uploads
    async postForm(endpoint, formData) {
        const url = `${this.baseUrl}${endpoint}`;
        try {
            const response = await fetch(url, {
                method: 'POST',
                body: formData
            });
            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || 'Request failed');
            }

            return data;
        } catch (error) {
            console.error('API Error:', error);
            throw error;
        }
    }
};


// ==================== Main Application ====================

const app = {
    currentSection: 'overview',
    identities: [],
    selectedIdentityForView: null,

    // Initialize application
    init() {
        this.setupNavigation();
        this.setupEventListeners();
        this.loadStatus();
        this.loadIdentities();

        // Refresh data periodically
        setInterval(() => this.loadStatus(), 30000);

        console.log('DPI Dashboard initialized');
    },

    // Setup navigation click handlers
    setupNavigation() {
        document.querySelectorAll('.nav-item').forEach(item => {
            item.addEventListener('click', (e) => {
                e.preventDefault();
                const section = item.dataset.section;
                this.showSection(section);
            });
        });
    },

    // Setup other event listeners
    setupEventListeners() {
        // Refresh button
        document.getElementById('refresh-btn').addEventListener('click', () => {
            this.loadStatus();
            this.loadCurrentSectionData();
            this.showToast('Data refreshed', 'success');
        });

        // Close modal on overlay click
        document.getElementById('modal-overlay').addEventListener('click', (e) => {
            if (e.target.id === 'modal-overlay') {
                this.closeModal();
            }
        });

        // Escape key to close modal
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                this.closeModal();
            }
        });
    },

    // Show a section
    showSection(sectionId) {
        // Update navigation
        document.querySelectorAll('.nav-item').forEach(item => {
            item.classList.toggle('active', item.dataset.section === sectionId);
        });

        // Update sections
        document.querySelectorAll('.section').forEach(section => {
            section.classList.toggle('active', section.id === `section-${sectionId}`);
        });

        // Update page title
        const titles = {
            overview: 'Overview',
            identity: 'Identity Management',
            content: 'Content Store',
            chain: 'Blockchain',
            network: 'Network',
            messages: 'Messages'
        };
        document.getElementById('page-title').textContent = titles[sectionId] || 'Dashboard';

        this.currentSection = sectionId;
        this.loadCurrentSectionData();
    },

    // Load data for current section
    loadCurrentSectionData() {
        switch (this.currentSection) {
            case 'overview':
                this.loadStatus();
                break;
            case 'identity':
                this.loadIdentities();
                break;
            case 'content':
                this.loadContent();
                break;
            case 'chain':
                this.loadChainStatus();
                this.loadBlocks();
                break;
            case 'network':
                this.loadStatus();
                break;
            case 'messages':
                this.populateIdentityDropdowns();
                break;
        }
    },


    // ==================== Status ====================

    async loadStatus() {
        try {
            const data = await api.get('/status');

            // Update stats
            document.getElementById('stat-identities').textContent = data.identities;
            document.getElementById('stat-content').textContent = data.content;
            document.getElementById('stat-blocks').textContent = data.chain.height;
            document.getElementById('stat-peers').textContent = data.node.peers;

            // Update info panel
            document.getElementById('info-version').textContent = data.version;
            document.getElementById('info-chain-status').textContent =
                data.chain.initialized ? `Height: ${data.chain.height}` : 'Not Initialized';
            document.getElementById('info-node-status').textContent =
                data.node.running ? 'Running' : 'Stopped';

            // Update network section
            document.getElementById('node-running').textContent =
                data.node.running ? 'Running' : 'Stopped';
            document.getElementById('connected-peers').textContent = data.node.peers;

        } catch (error) {
            console.error('Failed to load status:', error);
        }
    },


    // ==================== Identity ====================

    async loadIdentities() {
        try {
            const data = await api.get('/identity');
            this.identities = data.identities;

            const tbody = document.getElementById('identity-table-body');

            if (data.identities.length === 0) {
                tbody.innerHTML = `
                    <tr class="empty-row">
                        <td colspan="4">No identities found. Create one to get started.</td>
                    </tr>
                `;
            } else {
                tbody.innerHTML = data.identities.map(identity => `
                    <tr>
                        <td><strong>${this.escapeHtml(identity.name)}</strong></td>
                        <td class="hash-cell">${identity.address.substring(0, 16)}...</td>
                        <td class="hash-cell">${identity.public_key}</td>
                        <td>
                            <button class="btn btn-sm btn-secondary" 
                                    onclick="app.showViewIdentityModal('${this.escapeHtml(identity.name)}')">
                                View
                            </button>
                            <button class="btn btn-sm btn-danger" 
                                    onclick="app.showDeleteIdentityModal('${this.escapeHtml(identity.name)}')">
                                Delete
                            </button>
                        </td>
                    </tr>
                `).join('');
            }

            // Update dropdowns
            this.populateIdentityDropdowns();

        } catch (error) {
            console.error('Failed to load identities:', error);
            this.showToast('Failed to load identities', 'error');
        }
    },

    populateIdentityDropdowns() {
        const selects = [
            'publish-identity',
            'send-identity',
            'init-identity',
            'msg-identity'
        ];

        selects.forEach(id => {
            const select = document.getElementById(id);
            if (select) {
                const current = select.value;
                select.innerHTML = '<option value="">Select identity...</option>' +
                    this.identities.map(i =>
                        `<option value="${i.name}">${i.name}</option>`
                    ).join('');
                if (current) select.value = current;
            }
        });
    },

    async createIdentity(e) {
        e.preventDefault();
        const form = e.target;
        const data = {
            name: form.name.value,
            password: form.password.value
        };

        try {
            const result = await api.post('/identity', data);
            this.showToast(`Identity "${data.name}" created successfully!`, 'success');
            this.closeModal();
            form.reset();
            this.loadIdentities();
            this.loadStatus();
        } catch (error) {
            this.showToast(error.message, 'error');
        }
    },

    // Show view identity modal
    showViewIdentityModal(name) {
        this.selectedIdentityForView = name;
        document.getElementById('view-identity-name').textContent = name;
        document.getElementById('view-identity-password').value = '';
        document.getElementById('identity-details-content').innerHTML = '<p class="text-muted">Enter password to view details</p>';
        this.showModal('view-identity');
    },

    // Verify and show identity details
    async verifyAndShowIdentity(e) {
        e.preventDefault();
        const password = document.getElementById('view-identity-password').value;
        const name = this.selectedIdentityForView;

        if (!password) {
            this.showToast('Password is required', 'error');
            return;
        }

        try {
            const data = await api.get(`/identity/${name}`, { password });
            document.getElementById('identity-details-content').innerHTML = `
                <div class="info-grid">
                    <div class="info-item">
                        <span class="info-label">Name</span>
                        <span class="info-value">${this.escapeHtml(name)}</span>
                    </div>
                    <div class="info-item">
                        <span class="info-label">Address</span>
                        <span class="info-value hash-cell">${data.address}</span>
                    </div>
                </div>
                <div class="form-group" style="margin-top: 1rem;">
                    <label>Public Key</label>
                    <textarea class="form-input" rows="3" readonly>${data.public_key}</textarea>
                </div>
                <div class="form-group">
                    <label>Encryption Public Key</label>
                    <textarea class="form-input" rows="3" readonly>${data.encryption_public_key}</textarea>
                </div>
                ${data.verified ? '<p class="text-success">✓ Password verified</p>' : ''}
            `;
        } catch (error) {
            this.showToast(error.message, 'error');
        }
    },

    // Show delete confirmation modal
    showDeleteIdentityModal(name) {
        this.selectedIdentityForView = name;
        document.getElementById('delete-identity-name').textContent = name;
        this.showModal('delete-identity');
    },

    // Confirm and delete identity
    async confirmDeleteIdentity() {
        const name = this.selectedIdentityForView;

        try {
            await api.delete(`/identity/${name}`);
            this.showToast(`Identity "${name}" deleted`, 'success');
            this.closeModal();
            this.loadIdentities();
            this.loadStatus();
        } catch (error) {
            this.showToast(error.message, 'error');
        }
    },


    // ==================== Content ====================

    async loadContent() {
        try {
            const data = await api.get('/content');
            const tbody = document.getElementById('content-table-body');

            if (data.content.length === 0) {
                tbody.innerHTML = `
                    <tr class="empty-row">
                        <td colspan="5">No content stored yet.</td>
                    </tr>
                `;
            } else {
                tbody.innerHTML = data.content.map(item => `
                    <tr>
                        <td class="hash-cell">${item.hash.substring(0, 16)}...</td>
                        <td>${this.formatBytes(item.size)}</td>
                        <td class="hash-cell">${item.owner.substring(0, 12)}...</td>
                        <td>${this.formatDate(item.timestamp)}</td>
                        <td>
                            <button class="btn btn-sm btn-secondary" 
                                    onclick="app.viewContent('${item.hash}')">
                                View
                            </button>
                        </td>
                    </tr>
                `).join('');
            }
        } catch (error) {
            console.error('Failed to load content:', error);
            this.showToast('Failed to load content', 'error');
        }
    },

    async viewContent(hash) {
        try {
            const data = await api.get(`/content/${hash}`);
            const details = document.getElementById('content-details');

            let contentDisplay = '';
            if (data.is_text) {
                contentDisplay = `<pre>${this.escapeHtml(data.content)}</pre>`;
            } else {
                contentDisplay = `<p><em>Binary content (${data.metadata?.size || 'unknown'} bytes)</em></p>`;
            }

            details.innerHTML = `
                <p><strong>Hash:</strong> ${hash}</p>
                <p><strong>Owner:</strong> ${data.metadata?.owner || 'Unknown'}</p>
                <p><strong>Size:</strong> ${this.formatBytes(data.metadata?.size || 0)}</p>
                <hr style="margin: 1rem 0; border-color: var(--border-color);">
                <p><strong>Content:</strong></p>
                ${contentDisplay}
            `;

            this.showModal('view-content');
        } catch (error) {
            this.showToast(error.message, 'error');
        }
    },

    async publishContent(e) {
        e.preventDefault();
        const form = e.target;
        const formData = new FormData();

        const contentType = form.querySelector('input[name="content-type"]:checked').value;

        formData.append('identity', form.identity.value);
        formData.append('password', form.password.value);

        if (contentType === 'text') {
            formData.append('content', form.content.value);
        } else {
            if (!form.file.files[0]) {
                this.showToast('Please select a file', 'error');
                return;
            }
            formData.append('file', form.file.files[0]);
        }

        try {
            const result = await api.postForm('/content', formData);
            this.showToast(`Content published! Hash: ${result.hash.substring(0, 16)}...`, 'success');
            this.closeModal();
            form.reset();
            this.loadContent();
            this.loadStatus();
        } catch (error) {
            this.showToast(error.message, 'error');
        }
    },

    toggleContentType(radio) {
        const textGroup = document.getElementById('text-content-group');
        const fileGroup = document.getElementById('file-content-group');

        if (radio.value === 'text') {
            textGroup.classList.remove('hidden');
            fileGroup.classList.add('hidden');
        } else {
            textGroup.classList.add('hidden');
            fileGroup.classList.remove('hidden');
        }
    },


    // ==================== Blockchain ====================

    async loadChainStatus() {
        try {
            const data = await api.get('/chain');

            document.getElementById('chain-height').textContent = data.height;
            document.getElementById('pending-tx').textContent = data.pending_transactions;

        } catch (error) {
            console.error('Failed to load chain status:', error);
        }
    },

    async loadBlocks() {
        await this.refreshBlocks();
    },

    async refreshBlocks() {
        try {
            const data = await api.get('/chain/blocks', { limit: 10 });
            const tbody = document.getElementById('blocks-table-body');

            if (data.blocks.length === 0) {
                tbody.innerHTML = `
                    <tr class="empty-row">
                        <td colspan="4">Blockchain not initialized. Click "Init Blockchain" to create genesis block.</td>
                    </tr>
                `;
            } else {
                tbody.innerHTML = data.blocks.map(block => `
                    <tr>
                        <td><strong>#${block.index}</strong></td>
                        <td class="hash-cell">${block.hash.substring(0, 16)}...</td>
                        <td>${block.transaction_count || 0}</td>
                        <td>${this.formatDate(block.timestamp)}</td>
                    </tr>
                `).join('');
            }
        } catch (error) {
            console.error('Failed to load blocks:', error);
        }
    },

    initChain() {
        if (this.identities.length === 0) {
            this.showToast('Create an identity first', 'error');
            return;
        }
        this.showModal('init-chain');
    },

    async initChainSubmit(e) {
        e.preventDefault();
        const form = e.target;
        const data = {
            identity: form.identity.value,
            password: form.password.value
        };

        try {
            const result = await api.post('/chain', data);
            this.showToast('Blockchain initialized with genesis block!', 'success');
            this.closeModal();
            form.reset();
            this.loadChainStatus();
            this.loadBlocks();
            this.loadStatus();
        } catch (error) {
            this.showToast(error.message, 'error');
        }
    },


    // ==================== Messages ====================

    async loadMessages() {
        const identity = document.getElementById('msg-identity').value;
        const password = document.getElementById('msg-password').value;

        if (!identity || !password) {
            this.showToast('Select identity and enter password', 'error');
            return;
        }

        try {
            const data = await api.get('/messages', {
                identity,
                password,
                box: 'inbox',
                limit: 20
            });

            const container = document.getElementById('messages-list');

            if (data.messages.length === 0) {
                container.innerHTML = `
                    <div class="empty-state">
                        <span>📭</span>
                        <p>No messages yet</p>
                    </div>
                `;
            } else {
                container.innerHTML = data.messages.map(msg => `
                    <div class="message-item">
                        <div class="message-header">
                            <span>From: ${msg.sender_pubkey?.substring(0, 16) || 'Unknown'}...</span>
                            <span>${this.formatDate(msg.timestamp)}</span>
                        </div>
                        <div class="message-content">
                            ${msg.preview || '[Encrypted]'}
                        </div>
                    </div>
                `).join('');
            }

            this.showToast('Messages loaded', 'success');
        } catch (error) {
            this.showToast(error.message, 'error');
        }
    },

    async sendMessage(e) {
        e.preventDefault();
        const form = e.target;
        const data = {
            identity: form.identity.value,
            password: form.password.value,
            recipient: form.recipient.value,
            content: form.content.value
        };

        try {
            const result = await api.post('/messages', data);
            this.showToast('Message sent!', 'success');
            this.closeModal();
            form.reset();
        } catch (error) {
            this.showToast(error.message, 'error');
        }
    },


    // ==================== Modals ====================

    showModal(modalId) {
        const overlay = document.getElementById('modal-overlay');
        const modal = document.getElementById(`modal-${modalId}`);

        if (!modal) {
            console.error('Modal not found:', modalId);
            return;
        }

        // Hide all modals first
        document.querySelectorAll('.modal').forEach(m => m.classList.remove('active'));

        overlay.classList.add('active');
        modal.classList.add('active');

        // Update identity dropdowns
        this.populateIdentityDropdowns();
    },

    closeModal() {
        document.getElementById('modal-overlay').classList.remove('active');
        document.querySelectorAll('.modal').forEach(m => m.classList.remove('active'));
    },


    // ==================== Toast Notifications ====================

    showToast(message, type = 'info') {
        const container = document.getElementById('toast-container');
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;

        const icons = {
            success: '✓',
            error: '✕',
            info: 'ℹ',
            warning: '⚠'
        };

        toast.innerHTML = `
            <span>${icons[type] || icons.info}</span>
            <span>${this.escapeHtml(message)}</span>
        `;

        container.appendChild(toast);

        // Remove after 4 seconds
        setTimeout(() => {
            toast.classList.add('removing');
            setTimeout(() => toast.remove(), 300);
        }, 4000);
    },


    // ==================== Utilities ====================

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    },

    formatBytes(bytes) {
        if (bytes === 0) return '0 B';
        const k = 1024;
        const sizes = ['B', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
    },

    formatDate(timestamp) {
        if (!timestamp) return 'N/A';
        const date = new Date(timestamp * 1000);
        return date.toLocaleString();
    }
};


// ==================== Initialize on DOM Ready ====================

document.addEventListener('DOMContentLoaded', () => {
    app.init();
});
