"""
基金组合追踪器 - 配置文件
"""
import os

# ==================== 基金列表 ====================
FUNDS = [
    # AI / 科技
    {"code": "025500", "name": "东方阿尔法科技智选混合发起C", "category": "AI/科技"},
    {"code": "017811", "name": "东方人工智能主题混合C", "category": "AI/科技"},
    {"code": "021528", "name": "财通成长优选混合C", "category": "AI/科技"},
    {"code": "022365", "name": "永赢科技智选混合发起C", "category": "AI/科技"},
    {"code": "008888", "name": "华夏国证半导体芯片ETF联接C", "category": "AI/科技"},
    {"code": "024663", "name": "富国创业板人工智能ETF发起式联接C", "category": "AI/科技"},
    # 新材料 / 电网
    {"code": "024738", "name": "永赢新材料智选混合发起C", "category": "新材料"},
    {"code": "025857", "name": "华夏中证电网设备主题ETF发起式联接C", "category": "新材料"},
    # 稳健 / 宽基
    {"code": "018463", "name": "德邦稳盈增长灵活配置C", "category": "稳健配置"},
    {"code": "017526", "name": "华夏北证50成份指数C", "category": "稳健配置"},
    # 医疗
    {"code": "019127", "name": "华泰柏瑞港股通医疗精选混合发起C", "category": "医疗"},
    # 游戏
    {"code": "012729", "name": "国泰中证动漫游戏ETF联接C", "category": "游戏"},
    # 有色金属
    {"code": "159157", "name": "天弘中证工业有色金属主题ETF", "category": "有色金属"},
    # 军工 / 卫星
    {"code": "159206", "name": "永赢国证商用卫星通信产业ETF", "category": "军工/卫星"},
    {"code": "025491", "name": "平安中证卫星产业指数C", "category": "军工/卫星"},
    {"code": "160643", "name": "鹏华空天军工指数LOF A", "category": "军工/卫星"},
]

# 分类颜色映射
CATEGORY_COLORS = {
    "AI/科技": "#3b82f6",
    "新材料": "#8b5cf6",
    "稳健配置": "#6b7280",
    "医疗": "#10b981",
    "游戏": "#f59e0b",
    "有色金属": "#ef4444",
    "军工/卫星": "#06b6d4",
}

# ==================== 数据库 ====================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "instance", "funds.db")

# 确保 instance 目录存在
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

# ==================== 数据抓取 ====================
EASTMONEY_API = "https://api.fund.eastmoney.com/f10/lsjz"
EASTMONEY_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Referer": "http://fundf10.eastmoney.com/",
    "Accept": "application/json",
}
REALTIME_API = "https://fundgz.1234567.com.cn/js/{code}.js"
REALTIME_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Referer": "https://fund.eastmoney.com/",
}
REQUEST_TIMEOUT = 15  # 秒
REQUEST_DELAY = 2     # 每次请求间隔秒数
MAX_RETRIES = 3       # 最大重试次数

# ==================== 调度器 ====================
SCHEDULER_ENABLED = os.environ.get("SCHEDULER_ENABLED", "true").lower() == "true"
SCHEDULER_HOUR = 20
SCHEDULER_MINUTE = 30

# ==================== Flask ====================
FLASK_HOST = "0.0.0.0"
FLASK_PORT = 5000
FLASK_DEBUG = True
