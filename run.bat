@echo off
title 基金组合追踪器
echo ==========================================
echo   基金组合追踪器 v1.0
echo   http://127.0.0.1:5000
echo ==========================================
echo.

cd /d "%~dp0"

if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
) else (
    echo [INFO] 创建虚拟环境...
    python -m venv venv
    call venv\Scripts\activate.bat
    pip install -r requirements.txt
)

echo.
echo [INFO] 启动服务...
python app.py

pause
