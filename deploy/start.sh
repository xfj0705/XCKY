#!/bin/bash
# 新传考研网站启动脚本（Linux / Ubuntu / CentOS）
cd /opt/xinchuan-kaoyan
source venv/bin/activate
python backend/app.py
