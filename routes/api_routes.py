"""
REST API 路由
"""
import json
import csv
import io
import threading
from flask import Blueprint, jsonify, request

from config import FUNDS
from database import db
from services import fund_fetcher
from services.scheduler_service import get_scheduler_status

api_bp = Blueprint("api", __name__, url_prefix="/api")

# 防止并发刷新的锁
_refresh_lock = threading.Lock()


def _get_fund_codes():
    return [f["code"] for f in FUNDS]


@api_bp.route("/funds", methods=["GET"])
def list_funds():
    """获取所有基金及最新净值"""
    funds = db.get_all_funds()
    latest = db.get_all_latest_nav()
    latest_map = {r["fund_code"]: r for r in latest}

    result = []
    for f in funds:
        code = f["code"]
        nav_data = latest_map.get(code, {})
        result.append({
            "code": code,
            "name": f["name"],
            "category": f["category"],
            "date": nav_data.get("date", ""),
            "nav": nav_data.get("nav", 0),
            "change_pct": nav_data.get("change_pct", 0),
            "cumulative_nav": nav_data.get("cumulative_nav", 0),
        })

    return jsonify({"success": True, "data": result})


@api_bp.route("/nav/<code>", methods=["GET"])
def get_nav_history(code):
    """获取基金历史净值"""
    days = request.args.get("days", 90, type=int)
    records = db.get_nav_history(code, days)
    records.reverse()  # 按时间正序

    return jsonify({
        "success": True,
        "data": {
            "fund_code": code,
            "records": records,
        },
    })


@api_bp.route("/nav/<code>/latest", methods=["GET"])
def get_latest_nav(code):
    """获取基金最新净值"""
    record = db.get_latest_nav(code)
    return jsonify({
        "success": True,
        "data": record,
    })


@api_bp.route("/refresh/<code>", methods=["PUT"])
def refresh_single(code):
    """手动刷新单只基金"""
    if not _refresh_lock.acquire(blocking=False):
        return jsonify({"success": False, "message": "正在刷新中，请稍后"}), 429

    try:
        count = fund_fetcher.refresh_single_fund(code)
        return jsonify({
            "success": True,
            "data": {"fund_code": code, "records": count},
            "message": f"更新 {count} 条记录" if count else "无新数据",
        })
    finally:
        _refresh_lock.release()


@api_bp.route("/refresh-all", methods=["POST"])
def refresh_all():
    """手动刷新所有基金"""
    if not _refresh_lock.acquire(blocking=False):
        return jsonify({"success": False, "message": "正在刷新中，请稍后"}), 429

    def _do_refresh():
        try:
            fund_codes = _get_fund_codes()
            fund_fetcher.refresh_all_funds(fund_codes)
        finally:
            _refresh_lock.release()

    # 后台线程执行
    thread = threading.Thread(target=_do_refresh, daemon=True)
    thread.start()

    return jsonify({
        "success": True,
        "message": "已启动后台刷新，正在更新中...",
    })


@api_bp.route("/rankings", methods=["GET"])
def get_rankings():
    """获取基金排行"""
    period = request.args.get("period", "daily")
    limit = request.args.get("limit", 16, type=int)
    records = db.get_rankings(period, limit)

    return jsonify({
        "success": True,
        "data": {"period": period, "records": records},
    })


@api_bp.route("/stats", methods=["GET"])
def get_stats():
    """获取仪表盘统计数据"""
    stats = db.get_dashboard_stats()
    return jsonify({"success": True, "data": stats})


@api_bp.route("/scheduler/status", methods=["GET"])
def scheduler_status():
    """查看调度器状态"""
    status = get_scheduler_status()
    return jsonify({"success": True, "data": status})


@api_bp.route("/overview", methods=["GET"])
def overview_matrix():
    """获取全景涨跌表数据（基金×日期矩阵）"""
    from datetime import date
    from services.fund_fetcher import fetch_all_realtime

    days = request.args.get("days", 20, type=int)
    today = date.today().isoformat()  # e.g. "2026-07-03"

    funds = db.get_all_funds()
    conn = db.get_connection()

    # 获取所有日期（取最近 N 个交易日）
    all_dates = conn.execute("""
        SELECT DISTINCT date FROM nav_records
        ORDER BY date DESC
        LIMIT ?
    """, (days,)).fetchall()
    dates = sorted([r["date"] for r in all_dates])

    # 如果今天不在历史数据中，尝试加入实时估值
    is_realtime_today = today not in dates
    realtime_data = {}
    if is_realtime_today:
        fund_codes = [f["code"] for f in funds]
        rt_list = fetch_all_realtime(fund_codes)
        for rt in rt_list:
            realtime_data[rt["code"]] = rt
        if realtime_data:
            dates.append(today)

    # 获取所有净值记录
    rows = conn.execute("""
        SELECT fund_code, date, change_pct, nav
        FROM nav_records
        WHERE date IN ({})
        ORDER BY fund_code, date
    """.format(",".join("?" * len([d for d in dates if d != today]))), [d for d in dates if d != today]).fetchall()

    conn.close()

    # 构建矩阵
    matrix = {}
    fund_nav = {}
    for r in rows:
        fc = r["fund_code"]
        if fc not in matrix:
            matrix[fc] = {}
            fund_nav[fc] = 0
        matrix[fc][r["date"]] = r["change_pct"]
        if r["nav"] > fund_nav.get(fc, 0):
            fund_nav[fc] = r["nav"]

    # 组装结果
    result = {
        "dates": dates,
        "is_realtime": is_realtime_today and bool(realtime_data),
        "funds": [],
    }
    for f in funds:
        code = f["code"]
        row_data = matrix.get(code, {})
        values = [row_data.get(d, None) for d in dates]

        # 今天用实时估值替换
        if is_realtime_today and code in realtime_data:
            values[-1] = realtime_data[code]["change_pct"]
            fund_nav[code] = realtime_data[code]["estimated_nav"]

        result["funds"].append({
            "code": code,
            "name": f["name"],
            "category": f["category"],
            "nav": fund_nav.get(code, 0),
            "values": values,
        })

    return jsonify({"success": True, "data": result})


@api_bp.route("/realtime", methods=["GET"])
def realtime_valuation():
    """获取所有基金实时估值"""
    from services.fund_fetcher import fetch_all_realtime
    fund_codes = _get_fund_codes()
    data = fetch_all_realtime(fund_codes)
    return jsonify({"success": True, "data": data})


@api_bp.route("/export/<code>", methods=["GET"])
def export_csv(code):
    """导出基金历史净值为CSV"""
    days = request.args.get("days", 365, type=int)
    records = db.get_nav_history(code, days)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["日期", "单位净值", "涨跌幅%", "累计净值"])
    for r in reversed(records):
        writer.writerow([r["date"], r["nav"], r["change_pct"], r["cumulative_nav"]])

    fund = db.get_fund_by_code(code)
    name = fund["name"] if fund else code

    return app_response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename={code}_{name}.csv"
        },
    )


def app_response(body, mimetype="text/plain", headers=None):
    """构造带 headers 的响应"""
    from flask import make_response
    resp = make_response(body)
    resp.mimetype = mimetype
    if headers:
        for k, v in headers.items():
            resp.headers[k] = v
    return resp
