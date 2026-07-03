"""
数据库初始化和管理
"""
import sqlite3
import logging
from config import DB_PATH, FUNDS

logger = logging.getLogger(__name__)


def get_connection():
    """获取数据库连接"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    """初始化数据库：创建表 + 插入基金数据"""
    conn = get_connection()
    cursor = conn.cursor()

    # 创建基金表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS funds (
            code       VARCHAR(10) PRIMARY KEY,
            name       VARCHAR(100) NOT NULL,
            category   VARCHAR(50)  DEFAULT ''
        )
    """)

    # 创建净值记录表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS nav_records (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            fund_code      VARCHAR(10) NOT NULL,
            date           DATE NOT NULL,
            nav            REAL NOT NULL,
            change_pct     REAL DEFAULT 0,
            cumulative_nav REAL DEFAULT 0,
            fetched_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(fund_code, date),
            FOREIGN KEY (fund_code) REFERENCES funds(code)
        )
    """)

    # 创建索引
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_nav_fund_date
        ON nav_records(fund_code, date DESC)
    """)
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_nav_date
        ON nav_records(date DESC)
    """)

    # 插入基金数据（如果不存在）
    for fund in FUNDS:
        cursor.execute("""
            INSERT OR IGNORE INTO funds (code, name, category)
            VALUES (?, ?, ?)
        """, (fund["code"], fund["name"], fund["category"]))

    conn.commit()
    conn.close()
    logger.info("数据库初始化完成")


def get_all_funds():
    """获取所有基金"""
    conn = get_connection()
    funds = conn.execute("SELECT * FROM funds ORDER BY category, code").fetchall()
    conn.close()
    return [dict(f) for f in funds]


def get_fund_by_code(code):
    """根据代码获取基金"""
    conn = get_connection()
    fund = conn.execute("SELECT * FROM funds WHERE code = ?", (code,)).fetchone()
    conn.close()
    return dict(fund) if fund else None


def get_latest_nav(fund_code):
    """获取基金最新净值记录"""
    conn = get_connection()
    record = conn.execute("""
        SELECT * FROM nav_records
        WHERE fund_code = ?
        ORDER BY date DESC
        LIMIT 1
    """, (fund_code,)).fetchone()
    conn.close()
    return dict(record) if record else None


def get_all_latest_nav():
    """获取所有基金的最新净值"""
    conn = get_connection()
    records = conn.execute("""
        SELECT nr.fund_code, f.name, f.category,
               nr.date, nr.nav, nr.change_pct, nr.cumulative_nav
        FROM nav_records nr
        INNER JOIN funds f ON nr.fund_code = f.code
        WHERE nr.date = (
            SELECT MAX(nr2.date) FROM nav_records nr2
            WHERE nr2.fund_code = nr.fund_code
        )
        ORDER BY f.category, f.code
    """).fetchall()
    conn.close()
    return [dict(r) for r in records]


def get_nav_history(fund_code, days=90):
    """获取基金历史净值"""
    conn = get_connection()
    records = conn.execute("""
        SELECT * FROM nav_records
        WHERE fund_code = ?
        ORDER BY date DESC
        LIMIT ?
    """, (fund_code, days)).fetchall()
    conn.close()
    return [dict(r) for r in records]


def save_nav_record(fund_code, date, nav, change_pct, cumulative_nav=0):
    """保存单条净值记录"""
    conn = get_connection()
    conn.execute("""
        INSERT OR REPLACE INTO nav_records
        (fund_code, date, nav, change_pct, cumulative_nav)
        VALUES (?, ?, ?, ?, ?)
    """, (fund_code, date, nav, change_pct, cumulative_nav))
    conn.commit()
    conn.close()


def save_nav_records(fund_code, records):
    """批量保存净值记录"""
    conn = get_connection()
    for r in records:
        conn.execute("""
            INSERT OR REPLACE INTO nav_records
            (fund_code, date, nav, change_pct, cumulative_nav)
            VALUES (?, ?, ?, ?, ?)
        """, (
            fund_code,
            r["date"],
            r["nav"],
            r.get("change_pct", 0),
            r.get("cumulative_nav", 0),
        ))
    conn.commit()
    conn.close()
    logger.info(f"保存 {fund_code} 的 {len(records)} 条净值记录")


def get_rankings(period="daily", limit=16):
    """获取基金排行"""
    conn = get_connection()

    if period == "daily":
        # 日排行：用最新一天的涨跌幅
        records = conn.execute("""
            SELECT nr.fund_code, f.name, f.category,
                   nr.date, nr.nav, nr.change_pct
            FROM nav_records nr
            INNER JOIN funds f ON nr.fund_code = f.code
            WHERE nr.date = (
                SELECT MAX(nr2.date) FROM nav_records nr2
                WHERE nr2.fund_code = nr.fund_code
            )
            ORDER BY nr.change_pct DESC
            LIMIT ?
        """, (limit,)).fetchall()
    elif period in ("weekly", "monthly"):
        # 周/月排行：计算区间涨跌幅
        day_count = 5 if period == "weekly" else 22
        records = conn.execute("""
            SELECT latest.fund_code, f.name, f.category,
                   latest.date, latest.nav,
                   ROUND((latest.nav - old.nav) / old.nav * 100, 2) as change_pct
            FROM (
                SELECT fund_code, nav, date FROM nav_records
                WHERE date = (SELECT MAX(date) FROM nav_records WHERE fund_code = nav_records.fund_code)
            ) latest
            INNER JOIN funds f ON latest.fund_code = f.code
            LEFT JOIN (
                SELECT fund_code, nav, date FROM nav_records nr2
                WHERE (SELECT COUNT(*) FROM nav_records nr3
                       WHERE nr3.fund_code = nr2.fund_code
                       AND nr3.date > nr2.date
                       AND nr3.date <= (SELECT MAX(date) FROM nav_records WHERE fund_code = nr2.fund_code)
                ) = ? - 1
            ) old ON latest.fund_code = old.fund_code
            ORDER BY change_pct DESC
            LIMIT ?
        """, (day_count, limit)).fetchall()
    else:
        records = []

    conn.close()
    return [dict(r) for r in records]


def get_dashboard_stats():
    """获取仪表盘统计数据"""
    conn = get_connection()

    # 基金总数
    total = conn.execute("SELECT COUNT(*) as cnt FROM funds").fetchone()["cnt"]

    # 最新净值日期
    latest_date_row = conn.execute("SELECT MAX(date) as d FROM nav_records").fetchone()
    latest_date = latest_date_row["d"] if latest_date_row else None

    stats = {"total_funds": total, "latest_date": latest_date}

    if latest_date:
        # 当日数据
        day_records = conn.execute("""
            SELECT nr.fund_code, f.name, f.category, nr.nav, nr.change_pct
            FROM nav_records nr
            INNER JOIN funds f ON nr.fund_code = f.code
            WHERE nr.date = ?
            ORDER BY nr.change_pct DESC
        """, (latest_date,)).fetchall()

        changes = [r["change_pct"] for r in day_records]
        stats["avg_change"] = round(sum(changes) / len(changes), 2) if changes else 0
        stats["up_count"] = sum(1 for c in changes if c > 0)
        stats["down_count"] = sum(1 for c in changes if c < 0)
        stats["flat_count"] = sum(1 for c in changes if c == 0)

        if day_records:
            best = day_records[0]
            worst = day_records[-1]
            stats["best"] = {"code": best["fund_code"], "name": best["name"], "change_pct": best["change_pct"]}
            stats["worst"] = {"code": worst["fund_code"], "name": worst["name"], "change_pct": worst["change_pct"]}

        stats["day_records"] = [dict(r) for r in day_records]

    conn.close()
    return stats
