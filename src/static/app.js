/**
 * Hermes-Mimo Integration Agent Dashboard JavaScript
 * Handles real-time updates, command submission, and activity logging
 */

// Configuration
const API_BASE_URL = window.location.origin;
const REFRESH_INTERVAL = 5000; // 5 seconds

// State management
let metricsData = {
    hermesMessages: 0,
    mimoActions: 0,
    successRate: 100.0,
    avgResponseTime: 0,
    errorCount: 0
};

let activityLog = [];

// Initialize dashboard on page load
document.addEventListener('DOMContentLoaded', () => {
    initializeDashboard();
    setupEventListeners();
    startMetricsPolling();
});

/**
 * Initialize the dashboard
 */
function initializeDashboard() {
    logActivity('info', 'Dashboard initialized');
    updateMetricsDisplay();
}

/**
 * Setup event listeners for form and buttons
 */
function setupEventListeners() {
    const commandForm = document.getElementById('commandForm');
    if (commandForm) {
        commandForm.addEventListener('submit', handleCommandSubmit);
    }

    // Auto-resize input based on content
    const commandInput = document.getElementById('commandInput');
    if (commandInput) {
        commandInput.addEventListener('input', function() {
            this.style.height = 'auto';
            this.style.height = (this.scrollHeight) + 'px';
        });
    }
}

/**
 * Handle command form submission
 */
async function handleCommandSubmit(e) {
    e.preventDefault();
    
    const commandInput = document.getElementById('commandInput');
    const sendBtn = document.getElementById('sendBtn');
    const command = commandInput.value.trim();
    
    if (!command) return;
    
    // Show loading state
    sendBtn.disabled = true;
    sendBtn.innerHTML = '<span class="loading"></span> Sending...';
    
    logActivity('info', `Sending command: "${command}"`);
    
    try {
        const response = await fetch(`${API_BASE_URL}/api/v1/execute-command`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ command })
        });
        
        const result = await response.json();
        
        if (response.ok) {
            logActivity('success', `Command executed successfully: ${result.action}`);
            showToast('Command executed successfully!', 'success');
            
            // Update metrics
            metricsData.mimoActions++;
            updateMetricsDisplay();
        } else {
            logActivity('error', `Command failed: ${result.detail || 'Unknown error'}`);
            showToast(`Error: ${result.detail}`, 'error');
        }
    } catch (error) {
        logActivity('error', `Network error: ${error.message}`);
        showToast('Network error occurred', 'error');
    } finally {
        // Reset button state
        sendBtn.disabled = false;
        sendBtn.innerHTML = `
            <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                <path d="M22 2L11 13" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                <path d="M22 2L15 22L11 13L2 9L22 2Z" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
            Send
        `;
        
        // Clear input
        commandInput.value = '';
        commandInput.style.height = 'auto';
    }
}

/**
 * Fill command input with preset command
 */
function fillCommand(command) {
    const commandInput = document.getElementById('commandInput');
    if (commandInput) {
        commandInput.value = command;
        commandInput.focus();
    }
}

/**
 * Clear activity log
 */
function clearLog() {
    const logContainer = document.getElementById('activityLog');
    if (logContainer) {
        logContainer.innerHTML = `
            <div class="log-entry info">
                <span class="log-time">${getCurrentTime()}</span>
                <span class="log-message">Log cleared</span>
            </div>
        `;
        activityLog = [];
    }
}

/**
 * Add entry to activity log
 */
function logActivity(type, message) {
    const timestamp = getCurrentTime();
    activityLog.unshift({ type, message, timestamp });
    
    // Keep only last 100 entries
    if (activityLog.length > 100) {
        activityLog.pop();
    }
    
    renderLogEntry(type, message, timestamp);
}

/**
 * Render a single log entry
 */
function renderLogEntry(type, message, timestamp) {
    const logContainer = document.getElementById('activityLog');
    if (!logContainer) return;
    
    const entry = document.createElement('div');
    entry.className = `log-entry ${type}`;
    entry.innerHTML = `
        <span class="log-time">${timestamp}</span>
        <span class="log-message">${escapeHtml(message)}</span>
    `;
    
    // Insert after the first child (or prepend if empty)
    if (logContainer.firstChild) {
        logContainer.insertBefore(entry, logContainer.firstChild);
    } else {
        logContainer.appendChild(entry);
    }
}

/**
 * Fetch and update metrics from server
 */
async function fetchMetrics() {
    try {
        const response = await fetch(`${API_BASE_URL}/api/v1/metrics`);
        if (!response.ok) throw new Error('Failed to fetch metrics');
        
        const data = await response.json();
        
        metricsData = {
            hermesMessages: data.hermes_messages_received || 0,
            mimoActions: data.mimo_actions_executed || 0,
            successRate: data.success_rate || 100.0,
            avgResponseTime: data.average_processing_time_ms || 0,
            errorCount: data.error_count || 0
        };
        
        updateMetricsDisplay();
        checkSystemHealth();
    } catch (error) {
        console.error('Error fetching metrics:', error);
    }
}

/**
 * Update metrics display in the UI
 */
function updateMetricsDisplay() {
    const elements = {
        hermesMessages: document.getElementById('hermesMessages'),
        mimoActions: document.getElementById('mimoActions'),
        successRate: document.getElementById('successRate'),
        avgResponseTime: document.getElementById('avgResponseTime')
    };
    
    if (elements.hermesMessages) {
        animateValue(elements.hermesMessages, parseInt(elements.hermesMessages.textContent), metricsData.hermesMessages, 500);
    }
    
    if (elements.mimoActions) {
        animateValue(elements.mimoActions, parseInt(elements.mimoActions.textContent), metricsData.mimoActions, 500);
    }
    
    if (elements.successRate) {
        elements.successRate.textContent = `${metricsData.successRate.toFixed(1)}%`;
    }
    
    if (elements.avgResponseTime) {
        elements.avgResponseTime.textContent = `${Math.round(metricsData.avgResponseTime)}ms`;
    }
}

/**
 * Animate numeric value changes
 */
function animateValue(element, start, end, duration) {
    if (start === end) return;
    
    const range = end - start;
    let current = start;
    const increment = end > start ? Math.ceil(range / (duration / 16)) : Math.floor(range / (duration / 16));
    const stepTime = Math.abs(Math.floor(duration / (range / increment)));
    
    const timer = setInterval(() => {
        current += increment;
        if ((increment > 0 && current >= end) || (increment < 0 && current <= end)) {
            current = end;
            clearInterval(timer);
        }
        element.textContent = current;
    }, stepTime);
}

/**
 * Check system health status
 */
async function checkSystemHealth() {
    try {
        const response = await fetch(`${API_BASE_URL}/health`);
        const data = await response.json();
        
        const statusIndicator = document.getElementById('systemStatus');
        const hermesStatus = document.getElementById('hermesStatus');
        const mimoStatus = document.getElementById('mimoStatus');
        
        if (data.status === 'healthy') {
            if (statusIndicator) {
                statusIndicator.querySelector('.status-text').textContent = 'System Healthy';
                statusIndicator.querySelector('.status-dot').style.background = 'var(--success-color)';
            }
        } else {
            if (statusIndicator) {
                statusIndicator.querySelector('.status-text').textContent = 'System Degraded';
                statusIndicator.querySelector('.status-dot').style.background = 'var(--warning-color)';
            }
        }
        
        // Update individual component statuses
        if (hermesStatus && data.components) {
            const hermesHealthy = data.components.hermes_api === 'healthy';
            hermesStatus.className = `status-value ${hermesHealthy ? 'connected' : 'disconnected'}`;
            hermesStatus.innerHTML = `
                <span class="status-dot" style="background: ${hermesHealthy ? 'var(--success-color)' : 'var(--danger-color)'}"></span>
                ${hermesHealthy ? 'Connected' : 'Disconnected'}
            `;
        }
        
        if (mimoStatus && data.components) {
            const mimoHealthy = data.components.mimo_api === 'healthy';
            mimoStatus.className = `status-value ${mimoHealthy ? 'connected' : 'disconnected'}`;
            mimoStatus.innerHTML = `
                <span class="status-dot" style="background: ${mimoHealthy ? 'var(--success-color)' : 'var(--danger-color)'}"></span>
                ${mimoHealthy ? 'Connected' : 'Disconnected'}
            `;
        }
    } catch (error) {
        console.error('Error checking health:', error);
    }
}

/**
 * Start polling for metrics updates
 */
function startMetricsPolling() {
    // Initial fetch
    fetchMetrics();
    
    // Poll every REFRESH_INTERVAL
    setInterval(fetchMetrics, REFRESH_INTERVAL);
}

/**
 * Show toast notification
 */
function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;
    
    document.body.appendChild(toast);
    
    // Remove after 3 seconds
    setTimeout(() => {
        toast.style.animation = 'slideIn 0.3s ease-out reverse';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

/**
 * Get current time formatted as HH:MM:SS
 */
function getCurrentTime() {
    const now = new Date();
    return now.toLocaleTimeString('en-US', { 
        hour12: false, 
        hour: '2-digit', 
        minute: '2-digit', 
        second: '2-digit' 
    });
}

/**
 * Escape HTML to prevent XSS
 */
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

/**
 * WebSocket connection for real-time updates (optional enhancement)
 */
function setupWebSocket() {
    const wsUrl = `ws://${window.location.host}/ws`;
    const ws = new WebSocket(wsUrl);
    
    ws.onopen = () => {
        logActivity('success', 'WebSocket connection established');
    };
    
    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        logActivity(data.type || 'info', data.message);
        
        if (data.update_metrics) {
            fetchMetrics();
        }
    };
    
    ws.onerror = (error) => {
        logActivity('error', 'WebSocket error occurred');
        console.error('WebSocket error:', error);
    };
    
    ws.onclose = () => {
        logActivity('warning', 'WebSocket connection closed. Reconnecting...');
        setTimeout(setupWebSocket, 5000);
    };
}

// Uncomment to enable WebSocket support
// setupWebSocket();
