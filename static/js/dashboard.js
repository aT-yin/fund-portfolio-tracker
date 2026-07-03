/**
 * 仪表盘页面逻辑
 */
let navChart = null;
let allFunds = [];

// 初始化
document.addEventListener('DOMContentLoaded', () => {
    loadDashboard();
    loadFundsForChart();
    loadRealtime();

    // 交易时间内每30秒自动刷新实时估值
    const hour = new Date().getHours();
    if (hour >= 9 && hour < 15) {
        setInterval(loadRealtime, 30000);
    }

    // 天数切换按钮
    document.querySelectorAll('.btn-group .btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            document.querySelectorAll('.btn-group .btn').forEach(b => b.classList.remove('active'));
            e.target.classList.add('active');
            updateChart(parseInt(e.target.dataset.days));
        });
    });

    // 基金多选变化
    document.getElementById('chartFundSelect').addEventListener('change', () => {
        updateChart(parseInt(document.querySelector('.btn-group .btn.active')?.dataset.days || 30));
    });
});

async function loadDashboard() {
    try {
        const stats = await apiGet('/api/stats');
        document.getElementById('totalFunds').textContent = stats.total_funds || '--';
        document.getElementById('avgChange').textContent =
            stats.avg_change !== undefined ? formatChange(stats.avg_change) : '--';
        document.getElementById('avgChange').className = `stat-value ${changeColor(stats.avg_change)}`;

        if (stats.best) {
            document.getElementById('bestFund').innerHTML =
                `<span class="${changeColor(stats.best.change_pct)}">${stats.best.name}<br>${formatChange(stats.best.change_pct)}</span>`;
        }
        if (stats.worst) {
            document.getElementById('worstFund').innerHTML =
                `<span class="${changeColor(stats.worst.change_pct)}">${stats.worst.name}<br>${formatChange(stats.worst.change_pct)}</span>`;
        }

        // 概览表
        const tbody = document.getElementById('overviewBody');
        if (stats.day_records && stats.day_records.length > 0) {
            tbody.innerHTML = stats.day_records.map(r => `
                <tr>
                    <td><code>${r.fund_code}</code></td>
                    <td>${r.name}</td>
                    <td><span class="badge bg-light text-dark">${r.category}</span></td>
                    <td class="text-end fw-bold">${r.nav.toFixed(4)}</td>
                    <td class="text-end fw-bold ${changeColor(r.change_pct)}">${formatChange(r.change_pct)}</td>
                    <td class="text-end text-muted small">${r.date}</td>
                </tr>
            `).join('');
        } else {
            tbody.innerHTML = '<tr><td colspan="6" class="text-center text-muted py-4">暂无数据，请先刷新基金净值</td></tr>';
        }

        // 显示更新日期
        if (stats.latest_date) {
            document.getElementById('lastUpdate').textContent = `数据日期：${stats.latest_date}`;
        }
    } catch (e) {
        console.error('加载仪表盘失败:', e);
    }
}

async function loadFundsForChart() {
    try {
        const funds = await apiGet('/api/funds');
        allFunds = funds;

        const select = document.getElementById('chartFundSelect');
        select.innerHTML = funds.map(f =>
            `<option value="${f.code}" selected>${f.name} (${f.code})</option>`
        ).join('');

        updateChart(30);
    } catch (e) {
        console.error('加载基金列表失败:', e);
    }
}

async function updateChart(days) {
    const selectedCodes = Array.from(
        document.getElementById('chartFundSelect').selectedOptions
    ).map(o => o.value);

    if (selectedCodes.length === 0) return;

    // 限制最多显示6只基金，避免图表过乱
    const codesToLoad = selectedCodes.slice(0, 6);

    const colors = ['#3b82f6', '#ef4444', '#10b981', '#f59e0b', '#8b5cf6', '#06b6d4'];

    const datasets = [];
    for (let i = 0; i < codesToLoad.length; i++) {
        const code = codesToLoad[i];
        try {
            const data = await apiGet(`/api/nav/${code}?days=${days}`);
            const records = data.records || [];
            datasets.push({
                label: code,
                data: records.map(r => ({ x: r.date, y: r.nav })),
                borderColor: colors[i % colors.length],
                backgroundColor: 'transparent',
                borderWidth: 2,
                pointRadius: 0,
                pointHoverRadius: 4,
                tension: 0.1,
            });
        } catch (e) {
            console.warn(`加载 ${code} 失败`);
        }
    }

    if (navChart) navChart.destroy();

    const ctx = document.getElementById('navChart').getContext('2d');
    navChart = new Chart(ctx, {
        type: 'line',
        data: { datasets },
        options: {
            responsive: true,
            interaction: { mode: 'index', intersect: false },
            plugins: {
                legend: {
                    position: 'top',
                    labels: { usePointStyle: true, padding: 15 },
                },
                tooltip: {
                    callbacks: {
                        label: (ctx) => `${ctx.dataset.label}: ${ctx.parsed.y.toFixed(4)}`,
                    },
                },
            },
            scales: {
                x: {
                    type: 'category',
                    title: { display: true, text: '日期' },
                    ticks: { maxTicksLimit: 10 },
                },
                y: {
                    title: { display: true, text: '净值' },
                },
            },
        },
    });
}

async function loadRealtime() {
    try {
        const data = await apiGet('/api/realtime');
        if (!data || data.length === 0) return;

        // 显示卡片
        document.getElementById('realtimeCard').style.display = 'block';

        // 判断是否交易中
        const now = new Date();
        const hour = now.getHours();
        const isTrading = hour >= 9 && hour < 15;
        const statusEl = document.getElementById('marketStatus');
        statusEl.textContent = isTrading ? '交易中' : '已收盘';
        statusEl.className = `badge ${isTrading ? 'bg-success' : 'bg-secondary'}`;

        // 更新时间
        const lastItem = data[data.length - 1];
        document.getElementById('realtimeTime').textContent = lastItem.update_time || '';

        // 渲染表格（按涨跌幅排序）
        const sorted = [...data].sort((a, b) => b.change_pct - a.change_pct);
        const tbody = document.getElementById('realtimeBody');
        tbody.innerHTML = sorted.map(f => {
            const cls = f.change_pct > 0 ? 'text-danger' : f.change_pct < 0 ? 'text-success' : 'text-muted';
            const shortName = f.name.replace(/混合发起C|混合C|ETF联接C|ETF|指数C|LOF A|联接C/g, '');
            return `<tr>
                <td><code>${f.code}</code></td>
                <td>${shortName}</td>
                <td class="text-end">${f.nav.toFixed(4)}</td>
                <td class="text-end fw-bold">${f.estimated_nav.toFixed(4)}</td>
                <td class="text-end fw-bold ${cls}">${formatChange(f.change_pct)}</td>
            </tr>`;
        }).join('');
    } catch (e) {
        console.error('加载实时估值失败:', e);
    }
}
