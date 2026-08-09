@echo off
chcp 65001 >nul
setlocal

set "ROOT=%~dp0"
set "FUSEKI_BASE=%ROOT%fuseki_run\run"
if not exist "%FUSEKI_BASE%\configuration" mkdir "%FUSEKI_BASE%\configuration"
copy /y "%ROOT%apache_configuration\fuseki_conf.ttl" "%FUSEKI_BASE%\configuration\fuseki_conf.ttl" >nul

set "FUSEKI_DIR=E:\BaiduNetdiskDownload\apache jena\apache jena\apache-jena-fuseki-3.6.0"
if not exist "%FUSEKI_DIR%\fuseki-server.jar" set "FUSEKI_DIR=E:\BaiduNetdiskDownload\apache jena\apache jena\apache-jena-fuseki-3.6.0"

set "JAVA_EXE="
if defined JAVA_HOME if exist "%JAVA_HOME%\bin\java.exe" set "JAVA_EXE=%JAVA_HOME%\bin\java.exe"
if not defined JAVA_EXE if exist "D:\Android studio\jbr\bin\java.exe" set "JAVA_EXE=D:\Android studio\jbr\bin\java.exe"
if not defined JAVA_EXE if exist "D:\py\PyCharm 2025.2.4\jbr\bin\java.exe" set "JAVA_EXE=D:\py\PyCharm 2025.2.4\jbr\bin\java.exe"
if not defined JAVA_EXE where java >nul 2>nul && set "JAVA_EXE=java"
if not defined JAVA_EXE (
  echo 未找到 Java。请安装 Java 8/11，或修改 start_fuseki.bat 中的 JAVA_EXE。
  pause
  exit /b 1
)

echo 正在启动 Apache Jena Fuseki：http://localhost:3030/kgdrug
"%JAVA_EXE%" -Xmx1536m -jar "%FUSEKI_DIR%\fuseki-server.jar" --port=3030
pause
