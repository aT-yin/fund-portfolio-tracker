/**
 * 历史净值页面逻辑
 */
let historyChart = null;
let currentFund = '';

document.addEventListener('DOMContentLoaded', () => {
    loadFundSelector();

    // 默认日期范围：近30天
    const today = new Date();
    const monthAgo = new Date();
    monthAgo.setDate(today.getDate() - 30);

    document.getElementById('endDate').value = today.toISOString().split('T')[0];
    document.getElementById('startDate').value = monthAgo.toISOString().split('T')[0];
});

async function loadFundSelector() {
    try {
        const funds = await apiGet('/api/funds');
        const select = document.getElementById('historyFund');
        select.innerHTML = '<option value="">-- 请选择 --</option>' +
            funds.map(f => `<option value="${f.code}">${f.name} (${f.code})</option>`).join('');
    } catch (e) {
        console.error('加载基金选择器失败:', e);
    }
}

async function loadHistory() {
    const code = document.getElementById('historyFund').value;
    if (!code) {
        showToast('提示', '请先选择基金', 'info');
        return;
    }

    currentFund = code;
    const startDate = document.getElementById('startDate').value;
    const endDate = document.getElementById('endDate').value;

    try {
        // 获取尽量多的数据，前端再按日期过滤
        const data = await apiGet(`/api/nav/${code}?days=365`);
        let records = data.records || [];

        // 日期过滤
        if (startDate) records = records.filter(r => r.date >= startDate);
        if (endDate) records = records.filter(r => r.date <= endDate);

        records.sort((a, b) => a.date.localeCompare(b.date));

        // 更新标题
        const fundName = document.getElementById('historyFund').selectedOptions[0]?.text || code;
        document.getElementById('historyTitle').textContent = `${fundName} 净值走势`;

        // 渲染表格
        const tbody = document.getElementById('historyBody');
        if (records.length === 0) {
            tbody.innerHTML = '<tr><td colspan="4" class="text-center text-muted py-4">该日期范围内无数据</td></tr>';
        } else {
            tbody.innerHTML = [...records].reverse().map(r => {
                const cls = r.change_pct > 0 ? 'text-danger' : r.change_pct < 0 ? 'text-success' : 'text-muted';
                return `
                    <tr>
                        <td>${r.date}</td>
                        <td class="text-end fw-bold">${r.nav.toFixed(4)}</td>
                        <td class="text-end fw-bold ${cls}">${formatChange(r.change_pct)}</td>
                        <td class="text-end">${r.cumulative_nav ? r.cumulative_nav.toFixed(4) : '--'}</td>
                    </tr>
                `;
            }).join('');
        }

        // 渲染图表
        updateHistoryChart(records);

    } catch (e) {
        console.error('加载历史净值失败:', e);
        showToast('错误', '加载失败', 'error');
    }
}

function updateHistoryChart(records) {
    if (historyChart) historyChart.destroy();

    const ctx = document.getElementById('historyChart').getContext('2d');

    const colors = records.map(r =>
        r.change_pct > 0 ? '#ef4444' : r.change_pct < 0 ? '#10b981' : '#6b7280'
    );

    historyChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: records.map(r => r.date),
            datasets: [{
                label: '单位净值',
                data: records.map(r => r.nav),
                borderColor: '#3b82f6',
                backgroundColor: 'rgba(59,130,246,0.1)',
                fill: true,
                borderWidth: 2,
                pointRadius: 2,
                pointBackgroundColor: colors,
                pointBorderColor: colors,
                tension: 0.1,
            }],
        },
        options: {
            responsive: true,
            plugins: {
                legend: { display: false },
                tooltip: {
                    callbacks: {
                        afterBody: (items) => {
                            const idx = items[0].dataIndex;
                            return `涨跌幅: ${formatChange(records[idx].change_pct)}`;
                        },
                    },
                },
            },
            scales: {
                x: {
                    ticks: { maxTicksLimit: 10 },
                },
            },
        },
    });
}

function exportCSV() {
    const code = document.getElementById('historyFund').value;
    if (!code) {
        showToast('提示', '请先选择基金', 'info');
        return;
    }
    window.open(`/api/export/${code}?days=365`, '_blank');
}
