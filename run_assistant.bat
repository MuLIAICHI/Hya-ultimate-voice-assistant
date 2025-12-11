@echo off
title LiveKit System Assistant
echo Starting LiveKit System Assistant...
cd /d "%~dp0"
call uv run python livekit_mcp_agent.py console
pause
