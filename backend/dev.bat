@echo off
chcp 65001 > nul
title 后端 - 文档内容提取器

echo ============================================================
echo   后端服务启动中...
echo   地址: http://localhost:8000
echo   开发模式: 代码改动自动重载
echo ============================================================
echo.

set RELOAD=1
.venv\Scripts\python.exe main.py