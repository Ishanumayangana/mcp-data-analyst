@echo off
title MCP Server
cd /d "%~dp0"
echo ==========================================
echo    MCP Server - Starting on port 8000
echo ==========================================
echo.
python -m server
pause
