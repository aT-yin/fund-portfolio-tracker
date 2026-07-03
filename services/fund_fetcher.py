"""
天天基金 API 数据抓取服务
"""
import time
import re
import logging
import requests
from datetime import datetime

from config import (
    EASTMONEY_API, EASTMONEY_HEADERS,
    REALTIME_API, REALTIME_HEADERS,
    REQUEST_TIMEOUT, REQUEST_DELAY, MAX_RETRIES
)
from database.db import save_nav_records

logger = logging.getLogger(__name__)


def fetch_fund_nav(fund_code, page_size=20, total_records=40):
    """
    从东方财富 API 抓取基金历史净值（支持多页拉取）

    参数:
        fund_code: 基金代码
        page_size: 每页条数（API上限20）
        total_records: 总共需要多少条记录

    返回: list of dict, 每条包含 date, nav, change_pct, cumulative_nav
    """
    all_records = []
    page = 1
    api_page_size = min(page_size, 20)  # API 每页最多20条

    while len(all_records) < total_records:
        params = {
            "fundCode": fund_code,
            "pageIndex": page,
            "pageSize": api_page_size,
        }

        fetched = False
        for attempt in range(MAX_RETRIES):
            try:
                resp = requests.get(
                    EASTMONEY_API,
                    params=params,
                    headers=EASTMONEY_HEADERS,
                    timeout=REQUEST_TIMEOUT,
                )
                resp.raise_for_status()
                data = resp.json()

                items = data.get("Data", {}).get("LSJZList", [])
                if not items:
                    return all_records  # 没有更多数据了

                for item in items:
                    date_str = item.get("FSRQ", "")
                    nav_str = item.get("DWJZ", "")
                    change_str = item.get("JZZZL", "0")
                    cum_nav_str = item.get("LJJZ", "")

                    if not date_str or not nav_str:
                        continue

                    try:
                        nav = float(nav_str)
                        change_pct = float(change_str) if change_str else 0.0
                        cum_nav = float(cum_nav_str) if cum_nav_str else nav
                    except (ValueError, TypeError):
                        continue

                    all_records.append({
                        "date": date_str,
                        "nav": nav,
                        "change_pct": change_pct,
                        "cumulative_nav": cum_nav,
                    })

                fetched = True
                break

            except requests.RequestException as e:
                logger.warning(f"抓取 {fund_code} 第{page}页 第{attempt+1}次失败: {e}")
                if attempt < MAX_RETRIES - 1:
                    time.sleep(2 ** (attempt + 1))

        if not fetched:
            logger.error(f"抓取 {fund_code} 第{page}页失败")
            break

        # 如果返回不足一页，说明没有更多数据
        if len(items) < api_page_size:
            break

        page += 1
        if len(all_records) >= total_records:
            break

        # 频率控制：翻页也延迟
        time.sleep(0.5)

    return all_records[:total_records]


def fetch_and_save(fund_code, total_records=40):
    """抓取并保存基金净值"""
    records = fetch_fund_nav(fund_code, total_records=total_records)
    if records:
        save_nav_records(fund_code, records)
        logger.info(f"✅ {fund_code} 抓取成功，保存 {len(records)} 条记录")
        return len(records)
    else:
        logger.warning(f"⚠️ {fund_code} 未获取到数据")
        return 0


def fetch_all_funds(fund_codes, callback=None):
    """
    批量抓取所有基金净值
    callback: 可选回调函数 callback(fund_code, success, count) 用于进度通知
    """
    results = {}
    total = len(fund_codes)

    for i, code in enumerate(fund_codes):
        count = fetch_and_save(code)
        results[code] = {"success": count > 0, "count": count}

        if callback:
            callback(code, count > 0, count, i + 1, total)

        # 频率控制
        if i < total - 1:
            time.sleep(REQUEST_DELAY)

    return results


def refresh_single_fund(fund_code):
    """刷新单只基金（用于API手动触发）"""
    return fetch_and_save(fund_code, total_records=20)


def refresh_all_funds(fund_codes, callback=None):
    """刷新所有基金（用于API手动触发）"""
    return fetch_all_funds(fund_codes, callback)


# ==================== 实时估值 ====================

_realtime_cache = {}
_realtime_cache_time = None


def fetch_realtime_valuation(fund_code):
    """获取单只基金的实时估值"""
    try:
        url = REALTIME_API.format(code=fund_code)
        resp = requests.get(url, headers=REALTIME_HEADERS, timeout=5)
        resp.raise_for_status()

        # 解析 jsonpgz({...}) 格式
        text = resp.text.strip()
        match = re.search(r'\{(.+?)\}', text)
        if not match:
            return None

        json_str = '{' + match.group(1) + '}'
        import json
        data = json.loads(json_str)

        return {
            "code": data.get("fundcode", ""),
            "name": data.get("name", ""),
            "nav_date": data.get("jzrq", ""),       # 最新净值日期
            "nav": float(data.get("dwjz", 0)),       # 最新净值
            "estimated_nav": float(data.get("gsz", 0)),  # 估算净值
            "change_pct": float(data.get("gszzl", 0)),   # 估算涨跌幅%
            "update_time": data.get("gztime", ""),    # 估值时间
        }
    except Exception as e:
        logger.warning(f"实时估值 {fund_code} 失败: {e}")
        return None


def fetch_all_realtime(fund_codes):
    """批量获取所有基金实时估值（带缓存，5分钟内不重复请求）"""
    import time as _time
    global _realtime_cache, _realtime_cache_time

    now = _time.time()
    if _realtime_cache_time and (now - _realtime_cache_time) < 300:
        return _realtime_cache

    results = []
    for code in fund_codes:
        data = fetch_realtime_valuation(code)
        if data:
            results.append(data)
        _time.sleep(0.3)

    _realtime_cache = results
    _realtime_cache_time = now
    return results
