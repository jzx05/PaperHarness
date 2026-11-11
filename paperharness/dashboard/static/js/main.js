// PaperHarness Dashboard - Client-side JavaScript

class Dashboard {
    constructor() {
        this.eventSource = null;
        this.currentView = 'new-task';
        this.currentTaskId = null;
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
        document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
        document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));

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
        if (stopBtn) {
            stopBtn.addEventListener('click', () => this.stopTask());
        }
    }

    async startTask() {
        const form = document.getElementById('new-task-form');
        const formData = new FormData();

        // Get form values
        const inputFile = document.getElementById('input-file').files[0];
        const inputType = document.getElementById('input-type').value;
        const sketch = document.getElementById('sketch').files[0];
        const stopAfterSpec = document.getElementById('stop-after-spec').checked;

        if (!inputFile) {
            alert('Please select a file');
            return;
        }

        formData.append('input_file', inputFile);
        formData.append('input_type', inputType);
        formData.append('stop_after_spec', stopAfterSpec);
        if (sketch) {
            formData.append('sketch', sketch);
        }

        try {
            const response = await fetch('/api/task/new', {
                method: 'POST',
                body: formData,
            });

            const data = await response.json();

            if (response.ok) {
                this.currentTaskId = data.task_id;
                this.switchView('live-run');
                this.updateStatus('Task created');
                this.appendLog(`Task ${data.task_id} started`);
            } else {
                alert(`Error: ${data.error || 'Failed to create task'}`);
            }
        } catch (error) {
            console.error('Failed to create task:', error);
            alert('Failed to create task. Check console for details.');
        }
    }

    async stopTask() {
        if (!this.currentTaskId) return;

        if (!confirm('Stop the current task?')) return;

        try {
            const response = await fetch(`/api/task/${this.currentTaskId}/stop`, {
                method: 'POST',
            });

            const data = await response.json();

            if (response.ok) {
                this.updateStatus('Stopped');
                this.appendLog('Task stopped by user');
            } else {
                alert(`Error: ${data.error || 'Failed to stop task'}`);
            }
        } catch (error) {
            console.error('Failed to stop task:', error);
        }
    }

    connectSSE() {
        if (this.eventSource) {
            this.eventSource.close();
        }

        this.eventSource = new EventSource('/api/events');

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
            // Auto-reconnect after 5 seconds
            setTimeout(() => this.connectSSE(), 5000);
        };
    }

    updateStatus(status) {
        const statusEl = document.getElementById('task-status');
        if (statusEl) {
            statusEl.textContent = status;
        }
    }

    appendLog(message) {
        const logEl = document.getElementById('agent-log');
        if (!logEl) return;

        const entry = document.createElement('div');
        const timestamp = new Date().toLocaleTimeString();
        entry.textContent = `[${timestamp}] ${message}`;
        entry.style.marginBottom = '4px';
        logEl.appendChild(entry);
        logEl.scrollTop = logEl.scrollHeight;
    }

    updateRender(imageUrl) {
        const preview = document.getElementById('render-preview');
        if (!preview) return;

        preview.innerHTML = `<img src="${imageUrl}" alt="Current render" style="max-width: 100%; height: auto;">`;
    }

    updateChecks(checks) {
        const checksEl = document.getElementById('checks-list');
        if (!checksEl) return;

        if (!checks || checks.length === 0) {
            checksEl.innerHTML = '<p class="empty-state">No checks yet</p>';
            return;
        }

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

        this.appendLog(`Task complete: ${data.pack_name}`);
    }

    async loadHistory() {
        try {
            const response = await fetch('/api/packs');
            const data = await response.json();

            const listEl = document.getElementById('pack-list');
            if (!listEl) return;

            if (!data.packs || data.packs.length === 0) {
                listEl.innerHTML = '<p class="empty-state">No tasks yet</p>';
                return;
            }

            listEl.innerHTML = data.packs.map(pack => {
                const date = new Date(pack.date * 1000).toLocaleString();
                return `
                    <div class="pack-item" style="padding: 1rem; border-bottom: 1px solid var(--divider);">
                        <h3 style="margin-bottom: 0.5rem;">${pack.name}</h3>
                        <p style="color: var(--ink-light); margin-bottom: 0.5rem;">
                            Status: ${pack.status} • ${date}
                        </p>
                        <button class="btn-secondary" onclick="dashboard.openPack('${pack.id}')">
                            View Pack
                        </button>
                    </div>
                `;
            }).join('');
        } catch (error) {
            console.error('Failed to load history:', error);
        }
    }

    openPack(packId) {
        // For now, just show an alert
        alert(`Opening pack: ${packId}\nPath: Check terminal for pack location`);
        // TODO: Implement pack viewer
    }
}

// Initialize dashboard when DOM is ready
let dashboard;
document.addEventListener('DOMContentLoaded', () => {
    dashboard = new Dashboard();
});
