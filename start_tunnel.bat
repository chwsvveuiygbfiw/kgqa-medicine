@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist "tools\cloudflared.exe" (
  echo 缺少 tools\cloudflared.exe，请先下载 Cloudflare 隧道工具。
  pause
  exit /b 1
)
echo 正在创建公网隧道，请稍候...
tools\cloudflared.exe tunnel --url http://127.0.0.1:8000 --no-autoupdate
pause
