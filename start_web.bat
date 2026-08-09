@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 正在启动医药问答 Web 服务：http://127.0.0.1:8000
python manage.py runserver 127.0.0.1:8000
pause
