@echo off
chcp 65001 >nul
start "KGQA-Fuseki" cmd /k "%~dp0start_fuseki.bat"
timeout /t 3 /nobreak >nul
start "KGQA-Web" cmd /k "%~dp0start_web.bat"
