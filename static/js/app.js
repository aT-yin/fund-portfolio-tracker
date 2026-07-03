/**
 * 通用工具函数
 */

// 格式化涨跌颜色（A股：红涨绿跌）
function changeColor(value) {
    if (value > 0) return 'text-danger';
    if (value < 0) return 'text-success';
    return 'text-muted';
}

// 格式化涨跌幅文本
function formatChange(value) {
    if (value === null || value === undefined) return '--';
    const prefix = value > 0 ? '+' : '';
    return `${prefix}${value.toFixed(2)}%`;
}

// 显示 Toast 通知
function showToast(title, message, type = 'info') {
    const toastEl = document.getElementById('toast');
    document.getElementById('toastTitle').textContent = title;
    document.getElementById('toastBody').textContent = message;

    toastEl.className = `toast align-items-center border-0 text-bg-${
        type === 'success' ? 'success' : type === 'error' ? 'danger' : 'primary'
    }`;

    const toast = new bootstrap.Toast(toastEl, { delay: 3000 });
    toast.show();
}

// 全部刷新
async function refreshAll() {
    showToast('刷新中', '正在更新所有基金净值，请稍候...');
    try {
        const resp = await fetch('/api/refresh-all', { method: 'POST' });
        const data = await resp.json();
        if (data.success) {
            showToast('刷新启动', data.message, 'success');
            // 35秒后自动刷新页面
            setTimeout(() => location.reload(), 35000);
        } else {
            showToast('刷新失败', data.message, 'error');
        }
    } catch (e) {
        showToast('错误', '网络请求失败', 'error');
    }
}

// API GET 封装
async function apiGet(url) {
    const resp = await fetch(url);
    const data = await resp.json();
    return data.data;
}
