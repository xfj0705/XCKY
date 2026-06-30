@echo off
chcp 65001 >nul
cd /d "C:\Users\31081\Desktop\新传考研"
call venv\Scripts\activate.bat
python backend\app.py
pause
