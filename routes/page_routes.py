"""
页面路由
"""
from flask import Blueprint, render_template

page_bp = Blueprint("page", __name__)


@page_bp.route("/")
def dashboard():
    """仪表盘首页"""
    return render_template("dashboard.html")


@page_bp.route("/funds")
def funds():
    """基金列表页"""
    return render_template("funds.html")


@page_bp.route("/history")
def history():
    """历史净值页"""
    return render_template("history.html")


@page_bp.route("/overview")
def overview():
    """全景涨跌表页"""
    return render_template("overview.html")
