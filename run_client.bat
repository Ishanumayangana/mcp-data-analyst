@echo off
title MCP Client
cd /d "%~dp0"
echo ==========================================
echo    MCP Client - Interactive Mode
echo ==========================================
echo.
echo Available commands:
echo   health                          - Check server status
echo   list-tools                      - List available tools
echo   read-excel FILE                 - Read Excel file
echo   summarize FILE                  - Get AI summary
echo   query FILE "QUESTION"           - Ask AI about data
echo   insights FILE                   - Get AI insights
echo.
python -m client interactive
pause
