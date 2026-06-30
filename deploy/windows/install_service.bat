@echo off
chcp 65001 >nul
echo 安装新传考研网站为 Windows 服务（需要以管理员身份运行）

set "APP_DIR=C:\Users\31081\Desktop\新传考研"
set "NSSM=C:\nssm\nssm.exe"

if not exist "%NSSM%" (
    echo 错误：未找到 nssm.exe，请先下载并放到 C:\nssm\nssm.exe
    pause
    exit /b 1
)

"%NSSM%" install XinchuanKaoyan "%APP_DIR%\venv\Scripts\python.exe"
"%NSSM%" set XinchuanKaoyan Application "%APP_DIR%\venv\Scripts\python.exe"
"%NSSM%" set XinchuanKaoyan AppDirectory "%APP_DIR%"
"%NSSM%" set XinchuanKaoyan AppParameters "backend\app.py"
"%NSSM%" set XinchuanKaoyan DisplayName "新传考研网站"
"%NSSM%" set XinchuanKaoyan Start SERVICE_AUTO_START
"%NSSM%" start XinchuanKaoyan

echo 服务已安装并启动。
pause
