/**
 * 全景涨跌表页面逻辑
 */
let overviewData = null;

document.addEventListener('DOMContentLoaded', () => {
    loadOverview();
    document.getElementById('daysSelect').addEventListener('change', loadOverview);
});

async function loadOverview() {
    const days = document.getElementById('daysSelect').value;
    try {
        const data = await apiGet(`/api/overview?days=${days}`);
        overviewData = data;
        renderOverview(data);
    } catch (e) {
        console.error('加载全景表失败:', e);
    }
}

function renderOverview(data) {
    if (!data || !data.dates.length) {
        document.getElementById('overviewBody').innerHTML =
            '<tr><td class="text-center text-muted py-4">暂无数据</td></tr>';
        return;
    }

    const dates = data.dates;
    const funds = data.funds;
    const isRealtime = data.is_realtime;
    const realtimeIdx = isRealtime ? dates.length - 1 : -1;

    // 构建表头：分类 | 基金名称 | 最新净值 | 破位 | 日期1 | 日期2 | ...
    const header = document.getElementById('overviewHeader');
    const dateHeaders = dates.map((d, i) => {
        const badge = (i === realtimeIdx) ? ' <span class="badge bg-warning text-dark" style="font-size:0.6rem">实时</span>' : '';
        const rtStyle = (i === realtimeIdx) ? 'border-left:3px solid #f59e0b;background:#fffbeb' : '';
        return `<th style="min-width:68px;text-align:center;font-size:0.78rem;white-space:nowrap;${rtStyle}">${formatDate(d)}${badge}</th>`;
    }).join('');

    header.innerHTML = `
        <th style="min-width:50px;text-align:center;vertical-align:middle;position:sticky;left:0;z-index:2;background:#f8f9fa"></th>
        <th style="min-width:180px;text-align:center;vertical-align:middle;position:sticky;left:50px;z-index:2;background:#f8f9fa">基金名称</th>
        <th style="min-width:80px;text-align:center;vertical-align:middle;position:sticky;left:230px;z-index:2;background:#f8f9fa">最新净值</th>
        <th style="min-width:55px;text-align:center;vertical-align:middle;position:sticky;left:310px;z-index:2;background:#f8f9fa;font-size:0.75rem">状态</th>
        ${dateHeaders}
    `;

    // 按分类分组
    const groups = {};
    funds.forEach(f => {
        if (!groups[f.category]) groups[f.category] = [];
        groups[f.category].push(f);
    });

    // 构建表体
    let html = '';
    let firstInGroup = true;

    Object.entries(groups).forEach(([category, items]) => {
        items.forEach(fund => {
            const values = fund.values;
            const navVal = parseFloat(fund.nav);
            const navText = (navVal > 0) ? navVal.toFixed(4) : '--';

            // 分类标签列（仅每组第一行显示）
            const catCell = firstInGroup
                ? `<td rowspan="${items.length}" class="category-cell text-center align-middle" style="position:sticky;left:0;z-index:1;background:#fff;min-width:0;width:50px;font-size:0.75rem">${category}</td>`
                : '';

            const bd = fund.breakdown || {};
            let bdIcon = '', bdTip = '', bdRowClass = '';
            if (bd.status === 'breakdown') {
                bdIcon = '<span class="badge bg-danger" style="font-size:0.65rem">破位</span>';
                bdTip = bd.reason;
                bdRowClass = 'background:#fff5f5';
            } else if (bd.status === 'warning') {
                bdIcon = '<span class="badge bg-warning text-dark" style="font-size:0.65rem">警告</span>';
                bdTip = bd.reason;
            } else if (bd.status === 'caution') {
                bdIcon = '<span class="badge" style="font-size:0.65rem;background:#fed7aa;color:#9a3412">注意</span>';
                bdTip = bd.reason;
            }

            html += `<tr class="fund-row" data-category="${category}" style="${bdRowClass}">
                ${catCell}
                <td style="position:sticky;left:50px;z-index:1;background:inherit;font-size:0.82rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:180px" title="${fund.name}">
                    <span class="text-muted small me-1">${fund.code}</span>${fund.name.replace(/混合发起C|混合C|ETF联接C|ETF|指数C|LOF A|指数LOF A|联接C/g, '')}
                </td>
                <td class="text-end fw-bold" style="position:sticky;left:230px;z-index:1;background:inherit;font-size:0.82rem">${navText}</td>
                <td style="position:sticky;left:310px;z-index:1;background:inherit;text-align:center" title="${bdTip}">${bdIcon}</td>
                ${values.map((v, vi) => {
                    if (v === null || v === undefined) {
                        const rtBg = (vi === realtimeIdx) ? 'background:#fffbeb;border-left:3px solid #f59e0b' : '';
                        return `<td class="text-center text-muted" style="font-size:0.8rem;${rtBg}">--</td>`;
                    }
                    const cls = v >= 3 ? 'bg-danger-strong' :
                                v > 0 ? 'bg-danger-weak' :
                                v >= -3 ? 'bg-success-weak' : 'bg-success-strong';
                    const color = v > 0 ? '#dc2626' : v < 0 ? '#16a34a' : '#6b7280';
                    const rtStyle = (vi === realtimeIdx) ? 'border-left:3px solid #f59e0b;' : '';
                    return `<td class="text-center fw-bold ${cls}" style="font-size:0.82rem;color:${color};${rtStyle}">${v > 0 ? '+' : ''}${v.toFixed(2)}</td>`;
                }).join('')}
            </tr>`;
            firstInGroup = false;
        });
        firstInGroup = true;
    });

    document.getElementById('overviewBody').innerHTML = html;

    // 底部汇总行：每列的平均涨跌幅
    renderSummary(dates, funds);
}

function renderSummary(dates, funds) {
    let html = '<tr><th colspan="3" class="text-end" style="font-size:0.8rem">当日平均</th><th style="font-size:0.75rem"></th>';

    dates.forEach((d, i) => {
        const values = funds.map(f => f.values[i]).filter(v => v !== null && v !== undefined);
        const rtStyle = (i === realtimeIdx) ? 'border-left:3px solid #f59e0b;background:#fffbeb' : '';
        if (values.length === 0) {
            html += `<td class="text-center text-muted" style="font-size:0.78rem;${rtStyle}">--</td>`;
        } else {
            const avg = values.reduce((a, b) => a + b, 0) / values.length;
            const color = avg > 0 ? '#dc2626' : avg < 0 ? '#16a34a' : '#6b7280';
            html += `<td class="text-center fw-bold" style="font-size:0.78rem;color:${color};${rtStyle}">${avg > 0 ? '+' : ''}${avg.toFixed(2)}</td>`;
        }
    });

    html += '</tr>';
    document.getElementById('summaryBody').innerHTML = html;
    document.getElementById('summaryCard').style.display = 'block';
}

function formatDate(dateStr) {
    // "2026-05-14" -> "5/14"
    const parts = dateStr.split('-');
    return `${parseInt(parts[1])}/${parseInt(parts[2])}`;
}
