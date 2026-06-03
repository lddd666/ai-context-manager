@echo off
chcp 65001 >nul
title AI 背景词管理器
cd /d "%~dp0"
python main.py
if errorlevel 1 (
    echo.
    echo 启动失败，请确认已安装 Python 并配置了环境变量。
    echo 可执行 pip install -r requirements.txt 安装依赖。
    pause
)