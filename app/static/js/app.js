// --- QuantumTrade App Controller ---

// State Management
const state = {
    portfolio: [],
    activeTicker: null,
    charts: {
        price: null,
        rsi: null
    },
    refreshInterval: null,
    isRefreshing: false,
    activeView: 'dashboard',
    reports: [],
    activeReportId: null,
    reportsPollingTimer: null
};

// DOM References
const elements = {
    stocksGrid: document.getElementById('stocks-grid'),
    gridLoading: document.getElementById('grid-loading'),
    gridEmpty: document.getElementById('grid-empty'),
    lblStocksCount: document.getElementById('lbl-stocks-count'),
    btnRefreshAll: document.getElementById('btn-refresh-all'),
    formAddTicker: document.getElementById('form-add-ticker'),
    inputTicker: document.getElementById('input-ticker'),
    lastUpdatedTime: document.getElementById('last-updated-time'),
    
    // Summary Metrics
    valTotalTickers: document.getElementById('val-total-tickers'),
    valBuySignals: document.getElementById('val-buy-signals'),
    valSellSignals: document.getElementById('val-sell-signals'),
    valHoldSignals: document.getElementById('val-hold-signals'),
    
    // Drawer
    detailDrawer: document.getElementById('detail-drawer'),
    drawerOverlay: document.getElementById('drawer-overlay'),
    btnCloseDrawer: document.getElementById('btn-close-drawer'),
    drawerTicker: document.getElementById('drawer-ticker'),
    drawerSignalBadge: document.getElementById('drawer-signal-badge'),
    drawerCompanyName: document.getElementById('drawer-company-name'),
    drawerPrice: document.getElementById('drawer-price'),
    drawerChange: document.getElementById('drawer-change'),
    drawerVolume: document.getElementById('drawer-volume'),
    drawer52high: document.getElementById('drawer-52high'),
    drawer52low: document.getElementById('drawer-52low'),
    
    // AI Insights
    drawerAiSummary: document.getElementById('drawer-ai-summary'),
    drawerAiBullContent: document.getElementById('drawer-ai-bull'),
    drawerAiBearContent: document.getElementById('drawer-ai-bear'),
    
    // Fundamentals Drawer
    drawerProfitMargin: document.getElementById('drawer-profit-margin'),
    drawerRevenueGrowth: document.getElementById('drawer-revenue-growth'),
    drawerEarningsGrowth: document.getElementById('drawer-earnings-growth'),
    cardProfitMargin: document.getElementById('card-profit-margin'),
    cardRevenueGrowth: document.getElementById('card-revenue-growth'),
    cardEarningsGrowth: document.getElementById('card-earnings-growth'),
    
    // Diagnostics
    diagSma20: document.getElementById('diag-sma20'),
    diagSma50: document.getElementById('diag-sma50'),
    diagSmaBadge: document.getElementById('diag-sma-badge'),
    diagSmaText: document.getElementById('diag-sma-text'),
    
    diagRsi: document.getElementById('diag-rsi'),
    diagRsiCond: document.getElementById('diag-rsi-cond'),
    diagRsiBadge: document.getElementById('diag-rsi-badge'),
    diagRsiText: document.getElementById('diag-rsi-text'),
    
    diagMacd: document.getElementById('diag-macd'),
    diagMacdSig: document.getElementById('diag-macd-sig'),
    diagMacdBadge: document.getElementById('diag-macd-badge'),
    diagMacdText: document.getElementById('diag-macd-text'),

    // Navigation Views
    navDashboard: document.getElementById('nav-dashboard'),
    navReports: document.getElementById('nav-reports'),
    viewDashboard: document.getElementById('view-dashboard'),
    viewReports: document.getElementById('view-reports'),
    
    // Research Reports Page
    formCreateReport: document.getElementById('form-create-report'),
    inputReportPrompt: document.getElementById('input-report-prompt'),
    btnSubmitReport: document.getElementById('btn-submit-report'),
    lblReportsCount: document.getElementById('lbl-reports-count'),
    reportsLoading: document.getElementById('reports-loading'),
    reportsEmpty: document.getElementById('reports-empty'),
    reportsList: document.getElementById('reports-list'),
    
    reportViewerEmpty: document.getElementById('report-viewer-empty'),
    reportViewerContent: document.getElementById('report-viewer-content'),
    viewerStatusBadge: document.getElementById('viewer-status-badge'),
    viewerTimestamp: document.getElementById('viewer-timestamp'),
    viewerTitle: document.getElementById('viewer-title'),
    viewerBody: document.getElementById('viewer-body'),
    btnDeleteReport: document.getElementById('btn-delete-report'),

    notificationContainer: document.getElementById('notification-container')
};

// Formatting Utilities
const formatCurrency = (val) => {
    if (val === null || val === undefined) return '-';
    return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(val);
};

const formatPercent = (val) => {
    if (val === null || val === undefined) return '-';
    const sign = val >= 0 ? '+' : '';
    return `${sign}${val.toFixed(2)}%`;
};

const formatRatioAsPercent = (val) => {
    if (val === null || val === undefined) return '-';
    return formatPercent(val * 100);
};

const formatVolume = (val) => {
    if (val === null || val === undefined) return '-';
    if (val >= 1.0e9) return `${(val / 1.0e9).toFixed(2)}B`;
    if (val >= 1.0e6) return `${(val / 1.0e6).toFixed(2)}M`;
    if (val >= 1.0e3) return `${(val / 1.0e3).toFixed(2)}K`;
    return val.toString();
};

// Toast Notifications System
const showToast = (title, message, type = 'info') => {
    const toast = document.createElement('div');
    toast.className = `toast`;
    
    let iconName = 'info';
    if (type === 'success') iconName = 'check-circle';
    if (type === 'error') iconName = 'alert-triangle';
    
    toast.innerHTML = `
        <i data-lucide="${iconName}" class="toast-icon ${type}"></i>
        <div class="toast-content">
            <span class="toast-title">${title}</span>
            <span class="toast-msg">${message}</span>
        </div>
    `;
    
    elements.notificationContainer.appendChild(toast);
    lucide.createIcons({ attrs: { class: 'toast-icon ' + type } });
    
    // Trigger slide-in animation
    setTimeout(() => toast.classList.add('show'), 50);
    
    // Auto remove toast
    setTimeout(() => {
        toast.classList.remove('show');
        setTimeout(() => toast.remove(), 300);
    }, 4000);
};

// API Client Calls
async function apiGetPortfolio() {
    const res = await fetch('/api/portfolio');
    if (!res.ok) throw new Error('Failed to retrieve portfolio data.');
    return await res.json();
}

async function apiAddTicker(ticker) {
    const res = await fetch('/api/portfolio', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ticker })
    });
    if (!res.ok) throw new Error('Failed to add ticker.');
    return await res.json();
}

async function apiDeleteTicker(ticker) {
    const res = await fetch(`/api/portfolio/${ticker}`, {
        method: 'DELETE'
    });
    if (!res.ok) throw new Error('Failed to delete ticker.');
    return await res.json();
}

async function apiTriggerRefresh() {
    const res = await fetch('/api/portfolio/refresh', {
        method: 'POST'
    });
    if (!res.ok) throw new Error('Failed to trigger database update.');
    return await res.json();
}

async function apiGetTickerHistory(ticker) {
    const res = await fetch(`/api/portfolio/${ticker}/history`);
    if (!res.ok) throw new Error(`Failed to load historical data for ${ticker}.`);
    return await res.json();
}

async function apiGetReports() {
    const res = await fetch('/api/reports');
    if (!res.ok) throw new Error('Failed to load research reports.');
    return await res.json();
}

async function apiCreateReport(prompt) {
    const res = await fetch('/api/reports', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt })
    });
    if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || 'Failed to submit research report prompt.');
    }
    return await res.json();
}

async function apiGetReport(id) {
    const res = await fetch(`/api/reports/${id}`);
    if (!res.ok) throw new Error(`Failed to load research report #${id}.`);
    return await res.json();
}

async function apiDeleteReport(id) {
    const res = await fetch(`/api/reports/${id}`, {
        method: 'DELETE'
    });
    if (!res.ok) throw new Error(`Failed to delete research report #${id}.`);
    return await res.json();
}

// --- Navigation & Research Reports Controller ---

function switchView(viewName) {
    state.activeView = viewName;
    if (viewName === 'dashboard') {
        elements.navDashboard.classList.add('active');
        elements.navReports.classList.remove('active');
        elements.viewDashboard.classList.add('active');
        elements.viewDashboard.style.display = 'block';
        elements.viewReports.classList.remove('active');
        elements.viewReports.style.display = 'none';
        stopReportsPolling();
    } else if (viewName === 'reports') {
        elements.navReports.classList.add('active');
        elements.navDashboard.classList.remove('active');
        elements.viewReports.classList.add('active');
        elements.viewReports.style.display = 'block';
        elements.viewDashboard.classList.remove('active');
        elements.viewDashboard.style.display = 'none';
        loadReportsData();
    }
}

async function loadReportsData() {
    try {
        const reports = await apiGetReports();
        state.reports = reports;
        renderReportsList();

        const hasProcessing = reports.some(r => r.status === 'PROCESSING');
        if (hasProcessing) {
            startReportsPolling();
        } else {
            stopReportsPolling();
        }

        if (state.activeReportId) {
            const activeRep = reports.find(r => r.id === state.activeReportId);
            if (activeRep) {
                renderReportDetails(activeRep);
            }
        }
    } catch (err) {
        console.error('Error loading research reports:', err);
    }
}

function startReportsPolling() {
    if (state.reportsPollingTimer) return;
    state.reportsPollingTimer = setInterval(() => {
        if (state.activeView === 'reports') {
            loadReportsData();
        }
    }, 3000);
}

function stopReportsPolling() {
    if (state.reportsPollingTimer) {
        clearInterval(state.reportsPollingTimer);
        state.reportsPollingTimer = null;
    }
}

function renderReportsList() {
    if (!elements.reportsList) return;
    
    elements.lblReportsCount.textContent = state.reports.length;
    
    if (state.reports.length === 0) {
        elements.reportsEmpty.style.display = 'flex';
        elements.reportsList.style.display = 'none';
        return;
    }
    
    elements.reportsEmpty.style.display = 'none';
    elements.reportsList.style.display = 'flex';
    elements.reportsList.innerHTML = '';
    
    state.reports.forEach(report => {
        const item = document.createElement('div');
        item.className = `report-item ${state.activeReportId === report.id ? 'active' : ''}`;
        
        let statusBadgeClass = 'badge-processing';
        let statusText = 'PROCESSING';
        if (report.status === 'COMPLETED') {
            statusBadgeClass = 'badge-completed';
            statusText = 'COMPLETED';
        } else if (report.status === 'FAILED') {
            statusBadgeClass = 'badge-failed';
            statusText = 'FAILED';
        }

        const dateStr = report.created_at ? new Date(report.created_at).toLocaleString([], { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' }) : '';
        
        item.innerHTML = `
            <div class="report-item-header">
                <span class="badge ${statusBadgeClass}">${statusText}</span>
                <span class="report-item-date">${dateStr}</span>
            </div>
            <div class="report-item-prompt">${report.prompt}</div>
        `;
        
        item.addEventListener('click', () => selectReport(report.id));
        elements.reportsList.appendChild(item);
    });
}

async function selectReport(reportId) {
    state.activeReportId = reportId;
    renderReportsList();
    
    try {
        const report = await apiGetReport(reportId);
        renderReportDetails(report);
    } catch (err) {
        showToast('Error Loading Report', err.message, 'error');
    }
}

function renderReportDetails(report) {
    if (!report) return;
    
    elements.reportViewerEmpty.style.display = 'none';
    elements.reportViewerContent.style.display = 'flex';
    
    elements.viewerTitle.textContent = report.prompt;
    
    let statusClass = 'badge-processing';
    if (report.status === 'COMPLETED') statusClass = 'badge-completed';
    if (report.status === 'FAILED') statusClass = 'badge-failed';
    
    elements.viewerStatusBadge.className = `badge ${statusClass}`;
    elements.viewerStatusBadge.textContent = report.status;
    
    const dateStr = report.completed_at || report.created_at || '';
    elements.viewerTimestamp.textContent = dateStr ? `Run at: ${new Date(dateStr).toLocaleString()}` : '';
    
    if (report.status === 'PROCESSING') {
        elements.viewerBody.innerHTML = `
            <div class="spinner-container" style="padding: 40px 0; text-align: center;">
                <div class="spinner" style="margin: 0 auto 16px;"></div>
                <p style="color: var(--text-primary); font-weight: 500;">SequentialWorkflow is currently executing trends analysis & market analysis...</p>
                <small class="text-muted">This page will automatically update when processing finishes.</small>
            </div>
        `;
    } else if (report.status === 'FAILED') {
        elements.viewerBody.innerHTML = `
            <div class="error-box" style="padding: 20px; background: var(--red-trans); border-radius: var(--radius-md); color: var(--red);">
                <h4 style="margin-bottom: 8px;">Workflow Processing Failed</h4>
                <p>${report.error || 'An unexpected error occurred during execution.'}</p>
            </div>
        `;
    } else if (report.content) {
        if (typeof marked !== 'undefined' && marked.parse) {
            elements.viewerBody.innerHTML = marked.parse(report.content);
        } else {
            elements.viewerBody.textContent = report.content;
        }
    }
}

async function handleCreateReportSubmit(e) {
    e.preventDefault();
    const prompt = elements.inputReportPrompt.value.trim();
    if (!prompt) return;
    
    elements.btnSubmitReport.disabled = true;
    const btnSpan = elements.btnSubmitReport.querySelector('span');
    const originalText = btnSpan ? btnSpan.textContent : 'Run Research Workflow';
    if (btnSpan) btnSpan.textContent = 'Launching...';
    
    try {
        const res = await apiCreateReport(prompt);
        elements.inputReportPrompt.value = '';
        showToast('Workflow Started', 'Background SequentialWorkflow initiated for research report.', 'success');
        
        await loadReportsData();
        if (res.report && res.report.id) {
            selectReport(res.report.id);
        }
    } catch (err) {
        showToast('Failed to Start', err.message, 'error');
    } finally {
        elements.btnSubmitReport.disabled = false;
        if (btnSpan) btnSpan.textContent = originalText;
    }
}

async function handleDeleteReportClick() {
    if (!state.activeReportId) return;
    const reportId = state.activeReportId;
    
    if (!confirm('Are you sure you want to delete this research report?')) return;
    
    try {
        await apiDeleteReport(reportId);
        showToast('Report Deleted', `Research report #${reportId} removed.`, 'info');
        state.activeReportId = null;
        elements.reportViewerContent.style.display = 'none';
        elements.reportViewerEmpty.style.display = 'flex';
        await loadReportsData();
    } catch (err) {
        showToast('Delete Failed', err.message, 'error');
    }
}

// UI Rendering Engine
function renderDashboardMetrics() {
    const total = state.portfolio.length;
    let buys = 0;
    let sells = 0;
    let holds = 0;
    
    state.portfolio.forEach(stock => {
        if (!stock.summary_signal) return;
        const sig = stock.summary_signal.toUpperCase();
        if (sig.includes('BUY')) buys++;
        else if (sig.includes('SELL')) sells++;
        else holds++;
    });
    
    elements.valTotalTickers.innerText = total;
    elements.valBuySignals.innerText = buys;
    elements.valSellSignals.innerText = sells;
    elements.valHoldSignals.innerText = holds;
    
    elements.lblStocksCount.innerText = `${total} stock${total !== 1 ? 's' : ''}`;
}

function renderStockGrid() {
    elements.gridLoading.classList.add('hidden');
    
    if (state.portfolio.length === 0) {
        elements.gridEmpty.classList.remove('hidden');
        elements.stocksGrid.classList.add('hidden');
        return;
    }
    
    elements.gridEmpty.classList.add('hidden');
    elements.stocksGrid.classList.remove('hidden');
    
    // Save scroll position
    const scrollPos = window.scrollY;
    
    elements.stocksGrid.innerHTML = '';
    
    state.portfolio.forEach(stock => {
        const card = document.createElement('div');
        const sigClass = stock.summary_signal ? stock.summary_signal.toLowerCase().replace(' ', '-') : 'none';
        card.className = `stock-card sc-${sigClass}`;
        card.dataset.ticker = stock.ticker;
        
        // Header
        const isUp = (stock.daily_change || 0) >= 0;
        const changeClass = isUp ? 'text-green' : 'text-red';
        const changeIcon = isUp ? 'trending-up' : 'trending-down';
        
        const priceFormatted = formatCurrency(stock.current_price);
        const changeFormatted = formatPercent(stock.daily_change_percent);
        
        // Signal Badge
        const badgeClass = stock.summary_signal ? `badge-${stock.summary_signal.toLowerCase().replace(' ', '-')}` : 'badge-hold';
        const signalLabel = stock.summary_signal || 'PENDING';
        
        // Indicators
        const rsiFormatted = stock.rsi_14 !== null ? stock.rsi_14.toFixed(1) : '-';
        const rsiClass = stock.rsi_signal === 'BUY' ? 'text-green' : (stock.rsi_signal === 'SELL' ? 'text-red' : '');
        
        const smaSignalClass = stock.sma_signal === 'BUY' ? 'text-green' : (stock.sma_signal === 'SELL' ? 'text-red' : '');
        
        const macdSignalClass = stock.macd_signal_type === 'BUY' ? 'text-green' : (stock.macd_signal_type === 'SELL' ? 'text-red' : '');
        
        const pmFormatted = stock.profit_margin !== null && stock.profit_margin !== undefined ? formatRatioAsPercent(stock.profit_margin) : '-';
        const rgFormatted = stock.revenue_growth !== null && stock.revenue_growth !== undefined ? formatRatioAsPercent(stock.revenue_growth) : '-';
        const pmClass = (stock.profit_margin || 0) >= 0 ? 'text-green' : 'text-red';
        const rgClass = (stock.revenue_growth || 0) >= 0 ? 'text-green' : 'text-red';

        card.innerHTML = `
            <button class="btn-delete-ticker" data-ticker="${stock.ticker}" title="Remove ${stock.ticker}">
                <i data-lucide="trash-2"></i>
            </button>
            <div class="card-header-row">
                <div class="card-meta">
                    <div class="card-ticker">${stock.ticker}</div>
                    <div class="card-company" title="${stock.company_name || stock.ticker}">${stock.company_name || 'Loading data...'}</div>
                </div>
                <div class="card-price-block">
                    <div class="card-price">${priceFormatted}</div>
                    <div class="card-change ${changeClass}">
                        <i data-lucide="${changeIcon}" style="width: 12px; height: 12px; display: inline-block; vertical-align: text-bottom; margin-right: 2px;"></i>
                        <span>${changeFormatted}</span>
                    </div>
                </div>
            </div>
            
            <div style="margin-top: 12px; display: flex; justify-content: space-between; align-items: center;">
                <span class="badge ${badgeClass}">${signalLabel}</span>
                <span class="text-muted" style="font-size: 0.72rem; font-weight: 500;">
                    ${stock.updated_at ? 'Updated' : 'Processing...'}
                </span>
            </div>
            
            <div class="card-indicators-row">
                <div class="card-ind-pill">
                    <span class="ind-lbl">SMA Trend</span>
                    <span class="ind-val ${smaSignalClass}">${stock.sma_signal || '-'}</span>
                </div>
                <div class="card-ind-pill">
                    <span class="ind-lbl">RSI (14)</span>
                    <span class="ind-val ${rsiClass}">${rsiFormatted}</span>
                </div>
                <div class="card-ind-pill">
                    <span class="ind-lbl">MACD Cross</span>
                    <span class="ind-val ${macdSignalClass}">${stock.macd_signal_type || '-'}</span>
                </div>
            </div>

            <div class="card-fundamentals-row">
                <div class="card-ind-pill">
                    <span class="ind-lbl">Profit Margin</span>
                    <span class="ind-val ${pmClass}">${pmFormatted}</span>
                </div>
                <div class="card-ind-pill">
                    <span class="ind-lbl">Revenue Growth</span>
                    <span class="ind-val ${rgClass}">${rgFormatted}</span>
                </div>
            </div>
        `;
        
        // Add card interaction
        card.addEventListener('click', (e) => {
            // Prevent drawer trigger on delete click
            if (e.target.closest('.btn-delete-ticker')) return;
            openDetailDrawer(stock.ticker);
        });
        
        // Add delete interaction
        const btnDelete = card.querySelector('.btn-delete-ticker');
        btnDelete.addEventListener('click', async (e) => {
            e.stopPropagation();
            const ticker = btnDelete.dataset.ticker;
            if (confirm(`Remove ${ticker} from your portfolio?`)) {
                try {
                    await apiDeleteTicker(ticker);
                    showToast('Ticker Removed', `${ticker} was deleted successfully.`, 'success');
                    await loadPortfolioData();
                } catch (err) {
                    showToast('Delete Failed', err.message, 'error');
                }
            }
        });
        
        elements.stocksGrid.appendChild(card);
    });
    
    // Restore scroll and compile vector icons
    window.scrollTo(0, scrollPos);
    lucide.createIcons();
}

async function loadPortfolioData(silent = false) {
    if (!silent) {
        elements.gridLoading.classList.remove('hidden');
        elements.stocksGrid.classList.add('hidden');
        elements.gridEmpty.classList.add('hidden');
    }
    
    try {
        state.portfolio = await apiGetPortfolio();
        renderDashboardMetrics();
        renderStockGrid();
        
        // Check if there is any pending ticker with null updated_at to trigger auto refresh
        const pendingCount = state.portfolio.filter(s => !s.updated_at).length;
        if (pendingCount > 0 && !state.refreshInterval) {
            // If data is still building in background, check again in 3 seconds
            state.refreshInterval = setTimeout(() => {
                state.refreshInterval = null;
                loadPortfolioData(true);
            }, 3000);
        }
        
        // Record timestamp
        const timeNow = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
        elements.lastUpdatedTime.innerText = `Synced at ${timeNow}`;
    } catch (err) {
        showToast('Sync Error', err.message, 'error');
        elements.gridLoading.classList.add('hidden');
    }
}

// Drawer Details Display
async function openDetailDrawer(ticker) {
    state.activeTicker = ticker;
    const stock = state.portfolio.find(s => s.ticker === ticker);
    if (!stock) return;
    
    // Clear drawer content first to avoid flicker
    elements.drawerTicker.innerText = ticker;
    elements.drawerCompanyName.innerText = stock.company_name || 'Loading data...';
    elements.drawerPrice.innerText = formatCurrency(stock.current_price);
    
    const isUp = (stock.daily_change || 0) >= 0;
    elements.drawerChange.className = `widget-change ${isUp ? 'text-green' : 'text-red'}`;
    elements.drawerChange.innerHTML = `
        <i data-lucide="${isUp ? 'trending-up' : 'trending-down'}" style="width: 14px; height: 14px; display: inline-block; vertical-align: middle; margin-right: 2px;"></i>
        <span>${formatPercent(stock.daily_change_percent)}</span>
    `;
    
    elements.drawerVolume.innerText = formatVolume(stock.volume);
    elements.drawer52high.innerText = formatCurrency(stock.fifty_two_week_high);
    elements.drawer52low.innerText = formatCurrency(stock.fifty_two_week_low);
    
    // Populate Corporate Fundamentals
    elements.drawerProfitMargin.innerText = formatRatioAsPercent(stock.profit_margin);
    elements.drawerRevenueGrowth.innerText = formatRatioAsPercent(stock.revenue_growth);
    elements.drawerEarningsGrowth.innerText = formatRatioAsPercent(stock.earnings_growth);
    
    // Color code drawer cards based on positive/negative metrics
    toggleCardColor(elements.cardProfitMargin, stock.profit_margin);
    toggleCardColor(elements.cardRevenueGrowth, stock.revenue_growth);
    toggleCardColor(elements.cardEarningsGrowth, stock.earnings_growth);
    
    const badgeClass = stock.summary_signal ? `badge-${stock.summary_signal.toLowerCase().replace(' ', '-')}` : 'badge-hold';
    elements.drawerSignalBadge.className = `badge badge-large ${badgeClass}`;
    elements.drawerSignalBadge.innerText = stock.summary_signal || 'PENDING';
    
    // Setup AI Agent insights
    populateAiInsights(stock);
    
    // Setup detailed diagnostics text
    renderDiagnostics(stock);
    
    // Activate slide-in
    elements.detailDrawer.classList.add('active');
    lucide.createIcons();
    
    // Load historical charts
    try {
        const history = await apiGetTickerHistory(ticker);
        renderCharts(history);
    } catch (err) {
        showToast('Chart Error', err.message, 'error');
    }
}

function closeDetailDrawer() {
    elements.detailDrawer.classList.remove('active');
    state.activeTicker = null;
    
    // Destroy charts to free memory
    if (state.charts.price) {
        state.charts.price.destroy();
        state.charts.price = null;
    }
    if (state.charts.rsi) {
        state.charts.rsi.destroy();
        state.charts.rsi = null;
    }
}

function renderMarkdownBullets(text) {
    if (!text) return '<p class="text-muted" style="margin:0;">No details compiled.</p>';
    const lines = text.split('\n');
    let html = '<ul style="margin:0;">';
    let hasBullets = false;
    for (let line of lines) {
        line = line.trim();
        if (line.startsWith('*') || line.startsWith('-')) {
            const content = line.substring(1).trim();
            let formattedContent = content.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
            html += `<li>${formattedContent}</li>`;
            hasBullets = true;
        }
    }
    html += '</ul>';
    if (!hasBullets) {
        return text.split('\n').filter(l => l.trim()).map(l => `<p style="margin-bottom:8px;">${l.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')}</p>`).join('');
    }
    return html;
}

function populateAiInsights(stock) {
    const summary = stock.agent_summary || 'No AI indicators summary compiled yet. Trigger a refresh to generate insights.';
    elements.drawerAiSummary.innerHTML = typeof marked !== 'undefined' ? marked.parse(summary) : summary;
    
    const bullBearText = stock.agent_bull_bear;
    if (!bullBearText) {
        elements.drawerAiBullContent.innerHTML = '<p class="text-muted" style="margin:0;">No bullish insights available.</p>';
        elements.drawerAiBearContent.innerHTML = '<p class="text-muted" style="margin:0;">No bearish insights available.</p>';
        return;
    }
    
    let bullText = '';
    let bearText = '';
    const lowerText = bullBearText.toLowerCase();
    const bullIdx = lowerText.indexOf('bull case');
    const bearIdx = lowerText.indexOf('bear case');
    
    if (bullIdx !== -1 && bearIdx !== -1) {
        if (bullIdx < bearIdx) {
            bullText = bullBearText.substring(bullIdx + 9, bearIdx);
            bearText = bullBearText.substring(bearIdx + 9);
        } else {
            bearText = bullBearText.substring(bearIdx + 9, bullIdx);
            bullText = bullBearText.substring(bullIdx + 9);
        }
    } else {
        bullText = bullBearText;
        bearText = '';
    }
    
    bullText = bullText.replace(/^[#\s\-*:]+/g, '').trim();
    bearText = bearText.replace(/^[#\s\-*:]+/g, '').trim();
    
    if (typeof marked !== 'undefined') {
        elements.drawerAiBullContent.innerHTML = marked.parse(bullText);
        elements.drawerAiBearContent.innerHTML = marked.parse(bearText || 'No bearish points compiled.');
    } else {
        elements.drawerAiBullContent.innerHTML = renderMarkdownBullets(bullText);
        elements.drawerAiBearContent.innerHTML = renderMarkdownBullets(bearText || 'No bearish points compiled.');
    }
}

function renderDiagnostics(stock) {
    // 1. SMA Trend
    const sma20 = stock.sma_20 ? formatCurrency(stock.sma_20) : '-';
    const sma50 = stock.sma_50 ? formatCurrency(stock.sma_50) : '-';
    elements.diagSma20.innerText = sma20;
    elements.diagSma50.innerText = sma50;
    
    const smaBadge = elements.diagSmaBadge;
    const smaText = elements.diagSmaText;
    
    if (stock.sma_signal === 'BUY') {
        smaBadge.className = 'badge badge-buy';
        smaBadge.innerText = 'BULLISH';
        smaText.innerText = `SMA 20 (${sma20}) is crossing/trending above SMA 50 (${sma50}), validating a strong upward expansion phase.`;
    } else if (stock.sma_signal === 'SELL') {
        smaBadge.className = 'badge badge-sell';
        smaBadge.innerText = 'BEARISH';
        smaText.innerText = `SMA 20 (${sma20}) is trending below SMA 50 (${sma50}), suggesting structural distribution and downward trend continuation.`;
    } else {
        smaBadge.className = 'badge badge-hold';
        smaBadge.innerText = 'NEUTRAL';
        smaText.innerText = 'Moving average lines are overlapping or insufficient historical data is present to determine structural crossover metrics.';
    }
    
    // 2. RSI Momentum
    const rsi = stock.rsi_14 !== null ? stock.rsi_14.toFixed(2) : '-';
    elements.diagRsi.innerText = rsi;
    
    const rsiBadge = elements.diagRsiBadge;
    const rsiCond = elements.diagRsiCond;
    const rsiText = elements.diagRsiText;
    
    if (stock.rsi_14 === null) {
        rsiBadge.className = 'badge badge-hold';
        rsiBadge.innerText = 'NEUTRAL';
        rsiCond.innerText = 'Insufficient Data';
        rsiText.innerText = 'Relative Strength Index requires a minimum of 14 pricing periods of data to compute Wilder momentum metrics.';
    } else if (stock.rsi_14 < 30) {
        rsiBadge.className = 'badge badge-buy';
        rsiBadge.innerText = 'OVERSOLD';
        rsiCond.className = 'text-green';
        rsiCond.innerText = 'Oversold (<30)';
        rsiText.innerText = `RSI reads at ${rsi}, crossing below the critical 30 thresholds. This flags severe downward exhaustion and strong technical reversal probability.`;
    } else if (stock.rsi_14 > 70) {
        rsiBadge.className = 'badge badge-sell';
        rsiBadge.innerText = 'OVERBOUGHT';
        rsiCond.className = 'text-red';
        rsiCond.innerText = 'Overbought (>70)';
        rsiText.innerText = `RSI reads at ${rsi}, expanding above the critical 70 line. This flags extreme momentum exhaustion, and structural overextension risks.`;
    } else {
        rsiBadge.className = 'badge badge-hold';
        rsiBadge.innerText = 'NEUTRAL';
        rsiCond.className = 'text-muted';
        rsiCond.innerText = 'Standard Range (30-70)';
        rsiText.innerText = `RSI sits at ${rsi}, consolidating inside the standard bounds, reflecting standard trading ranges and balance between buying and selling pressure.`;
    }
    
    // 3. MACD
    const macd = stock.macd !== null ? stock.macd.toFixed(4) : '-';
    const macdSig = stock.macd_signal !== null ? stock.macd_signal.toFixed(4) : '-';
    elements.diagMacd.innerText = macd;
    elements.diagMacdSig.innerText = macdSig;
    
    const macdBadge = elements.diagMacdBadge;
    const macdText = elements.diagMacdText;
    
    if (stock.macd_signal_type === 'BUY') {
        macdBadge.className = 'badge badge-buy';
        macdBadge.innerText = 'BULLISH';
        macdText.innerText = `The fast MACD line (${macd}) has crossed above the slow signal line (${macdSig}). This triggers a trend expansion crossover buy alert.`;
    } else if (stock.macd_signal_type === 'SELL') {
        macdBadge.className = 'badge badge-sell';
        macdBadge.innerText = 'BEARISH';
        macdText.innerText = `The fast MACD line (${macd}) is trending below the slow signal line (${macdSig}). This triggers a trend contraction crossover sell alert.`;
    } else {
        macdBadge.className = 'badge badge-hold';
        macdBadge.innerText = 'NEUTRAL';
        macdText.innerText = 'MACD metrics are converging or insufficient pricing intervals are available to formulate crossover lines.';
    }
}

// Chart.js Visual Renders
function renderCharts(history) {
    if (history.length === 0) return;
    
    const labels = history.map(item => item.date);
    const prices = history.map(item => item.close);
    const sma20s = history.map(item => item.sma_20);
    const sma50s = history.map(item => item.sma_50);
    const rsis = history.map(item => item.rsi);
    
    // Destroy existing to avoid memory overlays
    if (state.charts.price) state.charts.price.destroy();
    if (state.charts.rsi) state.charts.rsi.destroy();
    
    // 1. Price + SMA Chart
    const ctxPrice = document.getElementById('chart-price').getContext('2d');
    state.charts.price = new Chart(ctxPrice, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Close Price',
                    data: prices,
                    borderColor: '#ffffff',
                    borderWidth: 2,
                    pointRadius: 0,
                    pointHoverRadius: 5,
                    fill: false,
                    tension: 0.1
                },
                {
                    label: 'SMA 20',
                    data: sma20s,
                    borderColor: '#f59e0b', // Yellow
                    borderWidth: 1.5,
                    pointRadius: 0,
                    fill: false,
                    tension: 0.1
                },
                {
                    label: 'SMA 50',
                    data: sma50s,
                    borderColor: '#a855f7', // Purple
                    borderWidth: 1.5,
                    pointRadius: 0,
                    fill: false,
                    tension: 0.1
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                intersect: false,
                mode: 'index',
            },
            plugins: {
                legend: {
                    display: true,
                    labels: { color: '#9ca3af', font: { family: 'Outfit', size: 11 } }
                },
                tooltip: {
                    backgroundColor: 'hsl(224, 25%, 10%)',
                    titleColor: '#ffffff',
                    bodyColor: '#e5e7eb',
                    borderColor: 'hsla(224, 20%, 25%, 0.5)',
                    borderWidth: 1,
                    titleFont: { family: 'Outfit', weight: 'bold' },
                    bodyFont: { family: 'JetBrains Mono' },
                    callbacks: {
                        label: function(context) {
                            let label = context.dataset.label || '';
                            if (label) label += ': ';
                            if (context.parsed.y !== null) {
                                label += formatCurrency(context.parsed.y);
                            }
                            return label;
                        }
                    }
                }
            },
            scales: {
                x: {
                    grid: { color: 'hsla(224, 20%, 25%, 0.1)', drawBorder: false },
                    ticks: {
                        color: '#9ca3af',
                        font: { family: 'Outfit', size: 9 },
                        maxTicksLimit: 8
                    }
                },
                y: {
                    grid: { color: 'hsla(224, 20%, 25%, 0.15)', drawBorder: false },
                    ticks: {
                        color: '#9ca3af',
                        font: { family: 'JetBrains Mono', size: 9 },
                        callback: function(value) { return '$' + value; }
                    }
                }
            }
        }
    });
    
    // 2. RSI Chart
    const ctxRsi = document.getElementById('chart-rsi').getContext('2d');
    
    // Custom plugins to draw oversold/overbought zone guidelines in Chart.js
    const boundaryPlugin = {
        id: 'boundaryLines',
        beforeDraw: (chart) => {
            const { ctx, chartArea: { left, right, top, bottom }, scales: { y } } = chart;
            ctx.save();
            
            // Draw Oversold Zone Shading (Below 30)
            const y30 = y.getPixelForValue(30);
            ctx.fillStyle = 'rgba(34, 197, 94, 0.04)'; // Subtle green wash
            ctx.fillRect(left, y30, right - left, bottom - y30);
            
            // Draw Overbought Zone Shading (Above 70)
            const y70 = y.getPixelForValue(70);
            ctx.fillStyle = 'rgba(239, 68, 68, 0.04)'; // Subtle red wash
            ctx.fillRect(left, top, right - left, y70 - top);
            
            // Draw 30 line
            ctx.strokeStyle = 'rgba(34, 197, 94, 0.2)';
            ctx.lineWidth = 1;
            ctx.setLineDash([5, 5]);
            ctx.beginPath();
            ctx.moveTo(left, y30);
            ctx.lineTo(right, y30);
            ctx.stroke();
            
            // Draw 70 line
            ctx.strokeStyle = 'rgba(239, 68, 68, 0.2)';
            ctx.beginPath();
            ctx.moveTo(left, y70);
            ctx.lineTo(right, y70);
            ctx.stroke();
            
            ctx.restore();
        }
    };
    
    state.charts.rsi = new Chart(ctxRsi, {
        type: 'line',
        plugins: [boundaryPlugin],
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'RSI (14)',
                    data: rsis,
                    borderColor: '#a855f7', // Purple
                    borderWidth: 2,
                    pointRadius: 0,
                    pointHoverRadius: 5,
                    fill: false,
                    tension: 0.1
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: 'hsl(224, 25%, 10%)',
                    titleColor: '#ffffff',
                    bodyColor: '#e5e7eb',
                    borderColor: 'hsla(224, 20%, 25%, 0.5)',
                    borderWidth: 1,
                    titleFont: { family: 'Outfit', weight: 'bold' },
                    bodyFont: { family: 'JetBrains Mono' },
                    callbacks: {
                        label: function(context) {
                            return `RSI: ${context.parsed.y.toFixed(2)}`;
                        }
                    }
                }
            },
            scales: {
                x: {
                    grid: { color: 'hsla(224, 20%, 25%, 0.1)', drawBorder: false },
                    ticks: {
                        color: '#9ca3af',
                        font: { family: 'Outfit', size: 9 },
                        maxTicksLimit: 8
                    }
                },
                y: {
                    min: 10,
                    max: 90,
                    grid: { color: 'hsla(224, 20%, 25%, 0.15)', drawBorder: false },
                    ticks: {
                        color: '#9ca3af',
                        font: { family: 'JetBrains Mono', size: 9 },
                        stepSize: 10
                    }
                }
            }
        }
    });
}

// User Action Event Handlers
async function handleAddTickerSubmit(e) {
    if (e) e.preventDefault();
    
    const ticker = elements.inputTicker.value.trim().toUpperCase();
    if (!ticker) return;
    
    // Disable submit
    const btnSubmit = document.getElementById('btn-add-ticker');
    btnSubmit.disabled = true;
    
    try {
        const result = await apiAddTicker(ticker);
        elements.inputTicker.value = '';
        
        if (result.status === 'exists') {
            showToast('Already Tracked', result.message, 'info');
        } else {
            showToast('Stock Added', result.message, 'success');
            await loadPortfolioData();
        }
    } catch (err) {
        showToast('Failed to Add', err.message, 'error');
    } finally {
        btnSubmit.disabled = false;
    }
}

async function handleRefreshAllClick() {
    if (state.isRefreshing) return;
    
    state.isRefreshing = true;
    const btnIcon = elements.btnRefreshAll.querySelector('.btn-icon');
    btnIcon.classList.add('spinning');
    
    try {
        const result = await apiTriggerRefresh();
        showToast('Refresh Process Launched', result.message, 'success');
        
        // Wait a small moment to let yfinance work before fetching
        setTimeout(async () => {
            await loadPortfolioData();
            btnIcon.classList.remove('spinning');
            state.isRefreshing = false;
        }, 3000);
        
    } catch (err) {
        showToast('Refresh Failed', err.message, 'error');
        btnIcon.classList.remove('spinning');
        state.isRefreshing = false;
    }
}

function initEventBindings() {
    // Navigation Views tab switching
    if (elements.navDashboard) {
        elements.navDashboard.addEventListener('click', (e) => {
            e.preventDefault();
            switchView('dashboard');
        });
    }
    if (elements.navReports) {
        elements.navReports.addEventListener('click', (e) => {
            e.preventDefault();
            switchView('reports');
        });
    }

    // Submit handler for adding ticker
    if (elements.formAddTicker) {
        elements.formAddTicker.addEventListener('submit', handleAddTickerSubmit);
    }
    
    // Refresh button
    if (elements.btnRefreshAll) {
        elements.btnRefreshAll.addEventListener('click', handleRefreshAllClick);
    }
    
    // Close Drawer bindings
    if (elements.btnCloseDrawer) elements.btnCloseDrawer.addEventListener('click', closeDetailDrawer);
    if (elements.drawerOverlay) elements.drawerOverlay.addEventListener('click', closeDetailDrawer);
    
    // Quick Add Ticker Suggester Pills
    const sugerPills = document.querySelectorAll('.pill-btn');
    sugerPills.forEach(pill => {
        pill.addEventListener('click', async () => {
            const ticker = pill.dataset.ticker;
            elements.inputTicker.value = ticker;
            await handleAddTickerSubmit();
        });
    });

    // Research Report Form Submit
    if (elements.formCreateReport) {
        elements.formCreateReport.addEventListener('submit', handleCreateReportSubmit);
    }

    // Delete Report Button
    if (elements.btnDeleteReport) {
        elements.btnDeleteReport.addEventListener('click', handleDeleteReportClick);
    }

    // Prompt Suggestions Buttons
    const suggestionBtns = document.querySelectorAll('.btn-suggestion');
    suggestionBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            if (elements.inputReportPrompt) {
                elements.inputReportPrompt.value = btn.dataset.prompt;
                elements.inputReportPrompt.focus();
            }
        });
    });
}

// Helper to style fundamental cards dynamically based on values
function toggleCardColor(card, value) {
    if (!card) return;
    card.classList.remove('positive', 'negative');
    if (value === null || value === undefined) return;
    if (value >= 0) {
        card.classList.add('positive');
    } else {
        card.classList.add('negative');
    }
}

// Global App Boot
window.addEventListener('DOMContentLoaded', async () => {
    initEventBindings();
    
    // Trigger initial API load
    await loadPortfolioData();
});
