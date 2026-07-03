"""
基金组合追踪器 - 主应用入口

运行方式:
    python app.py
    访问 http://127.0.0.1:5000
"""
import logging
import os
import sys

from flask import Flask, make_response

from config import FLASK_HOST, FLASK_PORT, FLASK_DEBUG, FUNDS
from database.db import init_db
from routes.api_routes import api_bp
from routes.page_routes import page_bp

# 日志配置
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


def create_app():
    """创建 Flask 应用"""
    app = Flask(
        __name__,
        static_folder="static",
        template_folder="templates",
    )

    # 注册蓝图
    app.register_blueprint(api_bp)
    app.register_blueprint(page_bp)

    # 禁止缓存：确保每次访问都是最新数据
    @app.after_request
    def no_cache(response):
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response

    # 初始化数据库
    init_db()
    logger.info(f"已注册 {len(FUNDS)} 只基金")

    return app


def main():
    app = create_app()

    # 启动定时调度器
    from services.scheduler_service import init_scheduler
    scheduler = init_scheduler()

    logger.info(f"🚀 基金追踪器启动 — http://{FLASK_HOST}:{FLASK_PORT}")
    logger.info("按 Ctrl+C 停止服务")

    try:
        app.run(host=FLASK_HOST, port=FLASK_PORT, debug=FLASK_DEBUG, use_reloader=False)
    except KeyboardInterrupt:
        logger.info("\n👋 服务已停止")
        from services.scheduler_service import shutdown_scheduler
        shutdown_scheduler()
        sys.exit(0)


if __name__ == "__main__":
    main()
