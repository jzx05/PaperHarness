// PaperHarness Dashboard - Client-side JavaScript

class Dashboard {
    constructor() {
        this.eventSource = null;
        this.currentView = 'new-task';
        this.init();
    }

    init() {
        this.setupTabs();
        this.setupForms();
        this.connectSSE();
        this.loadHistory();
    }

    setupTabs() {
        const tabs = document.querySelectorAll('.tab');
        tabs.forEach(tab => {
            tab.addEventListener('click', () => {
                const viewName = tab.dataset.view;
                this.switchView(viewName);
            });
        });
    }

    switchView(viewName) {
        // Hide all views
        document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
        document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));

        // Show target view
        const view = document.getElementById(viewName);
        const tab = document.querySelector(`[data-view="${viewName}"]`);
        if (view) view.classList.add('active');
        if (tab) tab.classList.add('active');

        this.currentView = viewName;
    }

    setupForms() {
        const form = document.getElementById('new-task-form');
        form.addEventListener('submit', async (e) => {
            e.preventDefault();
            await this.startTask();
        });

        const stopBtn = document.getElementById('stop-btn');
        stopBtn?.addEventListener('click', () => this.stopTask());
    }

    async startTask() {
        const formData = new FormData(document.getElementById('new-task-form'));

        // TODO: Upload files and start task via API
        console.log('Starting task...');

        // Switch to live run view
        this.switchView('live-run');
        this.updateStatus('Running');
    }

    async stopTask() {
        if (confirm('Stop the current task?')) {
            // TODO: Call stop API
            console.log('Stopping task...');
            this.updateStatus('Stopped');
        }
    }

    connectSSE() {
        if (this.eventSource) {
            this.eventSource.close();
        }

        this.eventSource = new EventSource('/api/events');

        this.eventSource.addEventListener('ping', () => {
            console.log('Server alive');
        });

        this.eventSource.addEventListener('status', (e) => {
            const data = JSON.parse(e.data);
            this.updateStatus(data.status);
        });

        this.eventSource.addEventListener('log', (e) => {
            const data = JSON.parse(e.data);
            this.appendLog(data.message);
        });

        this.eventSource.addEventListener('render', (e) => {
            const data = JSON.parse(e.data);
            this.updateRender(data.url);
        });

        this.eventSource.addEventListener('checks', (e) => {
            const data = JSON.parse(e.data);
            this.updateChecks(data.checks);
        });

        this.eventSource.addEventListener('complete', (e) => {
            const data = JSON.parse(e.data);
            this.showResults(data);
        });

        this.eventSource.onerror = (error) => {
            console.error('SSE error:', error);
            // Reconnect after 5 seconds
            setTimeout(() => this.connectSSE(), 5000);
        };
    }

    updateStatus(status) {
        const statusEl = document.getElementById('task-status');
        if (statusEl) statusEl.textContent = status;
    }

    appendLog(message) {
        const logEl = document.getElementById('agent-log');
        if (!logEl) return;

        const entry = document.createElement('div');
        entry.textContent = `[${new Date().toLocaleTimeString()}] ${message}`;
        logEl.appendChild(entry);
        logEl.scrollTop = logEl.scrollHeight;
    }

    updateRender(imageUrl) {
        const preview = document.getElementById('render-preview');
        if (!preview) return;

        preview.innerHTML = `<img src="${imageUrl}" alt="Current render">`;
    }

    updateChecks(checks) {
        const checksEl = document.getElementById('checks-list');
        if (!checksEl) return;

        checksEl.innerHTML = checks.map(check => `
            <div class="check-item ${check.passed ? 'passed' : 'failed'}">
                <span class="check-icon">${check.passed ? '✓' : '✗'}</span>
                <span class="check-name">${check.name}</span>
                ${check.message ? `<span class="check-message">${check.message}</span>` : ''}
            </div>
        `).join('');
    }

    showResults(data) {
        this.switchView('results');

        const img = document.getElementById('final-figure');
        if (img && data.figure_url) {
            img.src = data.figure_url;
        }
    }

    async loadHistory() {
        try {
            const response = await fetch('/api/packs');
            const data = await response.json();

            const listEl = document.getElementById('pack-list');
            if (!listEl) return;

            if (data.packs.length === 0) {
                listEl.innerHTML = '<p class="empty-state">No tasks yet. Create your first figure!</p>';
                return;
            }

            listEl.innerHTML = data.packs.map(pack => `
                <div class="pack-item">
                    <h3>${pack.name}</h3>
                    <p>${pack.status} - ${pack.date}</p>
                    <button class="btn-secondary" onclick="dashboard.openPack('${pack.id}')">View</button>
                </div>
            `).join('');
        } catch (error) {
            console.error('Failed to load history:', error);
        }
    }

    openPack(packId) {
        console.log('Opening pack:', packId);
        // TODO: Load pack details
    }
}

// Initialize dashboard when DOM is ready
let dashboard;
document.addEventListener('DOMContentLoaded', () => {
    dashboard = new Dashboard();
});
