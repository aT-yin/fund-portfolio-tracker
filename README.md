# 🎯 基金组合追踪器

个人基金组合管理工具，自动抓取基金净值，提供实时估值、历史涨跌全景表、可视化图表。

## 功能

-  **仪表盘**：概览卡片 + 净值趋势图 + 基金列表
-  **全景涨跌表**：基金 × 日期矩阵，红涨绿跌，一目了然
- 📈 **历史净值**：查看单只基金历史走势，支持导出 CSV
- ⚡ **实时估值**：交易时间内实时显示盘中估算涨跌幅
-  **自动更新**：每个工作日 20:30 自动拉取最新净值
- 🌐 **局域网访问**：支持手机/其他电脑访问

## 技术栈

| 组件 | 选型 |
|------|------|
| 后端 | Python Flask |
| 数据库 | SQLite |
| 定时任务 | APScheduler |
| 前端 | Bootstrap 5 + Chart.js |
| 数据源 | 天天基金(eastmoney) API |

## 快速开始

```bash
# 克隆项目
git clone https://github.com/<你的用户名>/fund-portfolio-tracker.git
cd fund-portfolio-tracker

# 创建虚拟环境
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Mac/Linux

# 安装依赖
pip install -r requirements.txt

# 启动应用
python app.py
```

访问 http://127.0.0.1:5000

## 项目结构

```
fund-portfolio-tracker/
── app.py                    # 主入口
├── config.py                 # 配置（基金列表、API等）
├── requirements.txt          # Python 依赖
├── run.bat                   # Windows 双击启动
├── database/
│   └── db.py                 # 数据库层
├── services/
│   ├── fund_fetcher.py       # 数据抓取（历史净值 + 实时估值）
│   ── scheduler_service.py  # 定时任务
├── routes/
│   ├── api_routes.py         # REST API
│   └── page_routes.py        # 页面路由
├── templates/                # HTML 模板
│   ├── base.html
│   ├── dashboard.html
│   ├── funds.html
│   ├── history.html
│   └── overview.html
└── static/                   # 前端资源
    ├── css/style.css
    └── js/
        ├── app.js
        ├── dashboard.js
        ├── funds.js
        ├── history.js
        └── overview.js
```

## 自定义基金

编辑 `config.py` 中的 `FUNDS` 列表：

```python
FUNDS = [
    {"code": "025500", "name": "你的基金名称", "category": "分类"},
    # 添加更多...
]
```

## License

MIT
