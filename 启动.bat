@echo off
chcp 65001 >nul
title AI智慧医疗平台 - 后端服务
cd /d "%~dp0backend"
echo ========================================
echo   AI智慧医疗平台启动中...
echo   启动后请用浏览器打开： http://localhost:8000
echo   关闭服务请按 Ctrl+C 或直接关闭本窗口
echo ========================================
echo.
".venv\Scripts\python.exe" app\main.py
pause
