@echo off
chcp 65001 >nul
title AI 背景词管理器 - 打包工具
cd /d "%~dp0"

echo ========================================
echo   AI 背景词管理器 - PyInstaller 打包
echo ========================================
echo.

echo [1/3] 检查依赖...
python -c "import customtkinter; import pyperclip" 2>nul
if errorlevel 1 (
    echo 依赖缺失，正在安装...
    pip install -r requirements.txt
)

echo [2/3] 开始打包...
pyinstaller --onefile --noconsole --name "AI背景词管理器" --clean main.py

if errorlevel 1 (
    echo.
    echo 打包失败！请检查错误信息。
    pause
    exit /b 1
)

echo [3/3] 打包完成！
echo.
echo ========================================
echo   可执行文件位置: dist\AI背景词管理器.exe
echo ========================================
echo.
echo 提示: 将 data.json 与 .exe 放在同一目录即可使用。
echo.
pause