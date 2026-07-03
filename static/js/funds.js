/**
 * 基金列表页面逻辑
 */
let fundsData = [];
let sortField = '';
let sortAsc = true;

document.addEventListener('DOMContentLoaded', () => {
    loadFunds();
    loadCategories();
});

async function loadFunds() {
    try {
        fundsData = await apiGet('/api/funds');
        renderFunds(fundsData);
        updateSummary(fundsData);
    } catch (e) {
        console.error('加载基金列表失败:', e);
    }
}

async function loadCategories() {
    try {
        const funds = await apiGet('/api/funds');
        const categories = [...new Set(funds.map(f => f.category))];
        const select = document.getElementById('categoryFilter');
        categories.forEach(cat => {
            const opt = document.createElement('option');
            opt.value = cat;
            opt.textContent = cat;
            select.appendChild(opt);
        });

        select.addEventListener('change', () => {
            const val = select.value;
            const filtered = val ? fundsData.filter(f => f.category === val) : fundsData;
            renderFunds(filtered);
            updateSummary(filtered);
        });
    } catch (e) {
        console.error('加载分类失败:', e);
    }
}

function renderFunds(data) {
    // 排序
    if (sortField) {
        data.sort((a, b) => {
            const va = a[sortField];
            const vb = b[sortField];
            if (typeof va === 'string') {
                return sortAsc ? va.localeCompare(vb) : vb.localeCompare(va);
            }
            return sortAsc ? va - vb : vb - va;
        });
    }

    const tbody = document.getElementById('fundsBody');
    if (data.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center text-muted py-4">暂无数据</td></tr>';
        return;
    }

    tbody.innerHTML = data.map(f => {
        const changeClass = f.change_pct > 0 ? 'text-danger' : f.change_pct < 0 ? 'text-success' : 'text-muted';
        const changeText = f.nav ? formatChange(f.change_pct) : '--';
        const navText = f.nav ? f.nav.toFixed(4) : '--';

        return `
            <tr>
                <td><code>${f.code}</code></td>
                <td>${f.name}</td>
                <td><span class="badge bg-light text-dark">${f.category}</span></td>
                <td class="text-end fw-bold">${navText}</td>
                <td class="text-end fw-bold ${changeClass}">${changeText}</td>
                <td class="text-end text-muted small">${f.date || '--'}</td>
            </tr>
        `;
    }).join('');
}

function updateSummary(data) {
    const withData = data.filter(f => f.nav > 0);
    const up = withData.filter(f => f.change_pct > 0).length;
    const down = withData.filter(f => f.change_pct < 0).length;
    const flat = withData.filter(f => f.change_pct === 0).length;

    document.getElementById('upBadge').textContent = up;
    document.getElementById('downBadge').textContent = down;
    document.getElementById('flatBadge').textContent = flat;

    if (withData.length > 0) {
        const avg = withData.reduce((s, f) => s + f.change_pct, 0) / withData.length;
        const avgEl = document.getElementById('avgBadge');
        avgEl.textContent = formatChange(avg);
        avgEl.className = changeColor(avg);
    }
}

function sortTable(field) {
    if (sortField === field) {
        sortAsc = !sortAsc;
    } else {
        sortField = field;
        sortAsc = true;
    }
    renderFunds(fundsData);
}
