"""
APScheduler 定时任务服务
"""
import logging
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from config import SCHEDULER_ENABLED, SCHEDULER_HOUR, SCHEDULER_MINUTE, FUNDS
from services.fund_fetcher import fetch_all_funds

logger = logging.getLogger(__name__)

_scheduler = None
_last_run = None
_last_result = None


def _scheduled_fetch():
    """定时抓取任务"""
    global _last_run, _last_result
    logger.info("⏰ 定时任务开始执行...")
    fund_codes = [f["code"] for f in FUNDS]
    try:
        _last_result = fetch_all_funds(fund_codes)
        _last_run = "刚刚"
        logger.info(f"✅ 定时任务完成，共更新 {len(_last_result)} 只基金")
    except Exception as e:
        logger.error(f"❌ 定时任务失败: {e}")
        _last_result = {"error": str(e)}


def init_scheduler():
    """初始化调度器"""
    global _scheduler

    if not SCHEDULER_ENABLED:
        logger.info("调度器已禁用")
        return None

    _scheduler = BackgroundScheduler()

    # 每个工作日 20:30 执行
    trigger = CronTrigger(
        day_of_week="mon-fri",
        hour=SCHEDULER_HOUR,
        minute=SCHEDULER_MINUTE,
        timezone="Asia/Shanghai",
    )

    _scheduler.add_job(
        _scheduled_fetch,
        trigger=trigger,
        id="daily_nav_fetch",
        name="每日基金净值抓取",
        misfire_grace_time=300,  # 5分钟容错
        replace_existing=True,
    )

    _scheduler.start()
    logger.info(
        f"✅ 调度器已启动 — 每个工作日 {SCHEDULER_HOUR:02d}:{SCHEDULER_MINUTE:02d} 自动抓取"
    )
    return _scheduler


def get_scheduler_status():
    """获取调度器状态"""
    jobs = _scheduler.get_jobs() if _scheduler else []
    return {
        "enabled": SCHEDULER_ENABLED,
        "running": _scheduler is not None and _scheduler.running,
        "last_run": _last_run,
        "last_result": _last_result,
        "jobs": [
            {
                "id": j.id,
                "name": j.name,
                "next_run": str(j.next_run_time) if j.next_run_time else None,
            }
            for j in jobs
        ],
    }


def shutdown_scheduler():
    """关闭调度器"""
    global _scheduler
    if _scheduler:
        _scheduler.shutdown(wait=False)
        _scheduler = None
        logger.info("调度器已关闭")
