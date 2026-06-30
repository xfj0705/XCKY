@echo off
chcp 65001 >nul
echo ========================================
echo       腾讯云短信服务一键配置工具
echo ========================================
echo.

REM 检查Python环境
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ 未检测到Python，请先安装Python 3.7+
    pause
    exit /b 1
)

echo ✅ 检测到Python环境
echo.

REM 安装依赖
echo 📦 正在安装依赖包...
pip install tencentcloud-sdk-python python-dotenv >nul 2>&1
if errorlevel 1 (
    echo ❌ 依赖安装失败，请手动运行：pip install tencentcloud-sdk-python python-dotenv
    pause
    exit /b 1
)

echo ✅ 依赖安装完成
echo.

REM 检查.env文件
if exist .env (
    echo 📁 检测到 .env 文件
    echo.
    echo 当前配置摘要：
    echo ----------------------------------------
    python -c "
import os
from dotenv import load_dotenv
load_dotenv()

provider = os.environ.get('SMS_PROVIDER', '未设置')
print(f'服务商: {provider}')

if provider == 'tencent':
    secret_id = os.environ.get('TENCENT_SECRET_ID', '')
    app_id = os.environ.get('TENCENT_SMS_SDK_APP_ID', '')
    template_id = os.environ.get('TENCENT_TEMPLATE_ID', '')
    sign_name = os.environ.get('TENCENT_SIGN_NAME', '')
    
    if secret_id:
        masked = secret_id[:4] + '***' + secret_id[-4:] if len(secret_id) > 8 else '***'
        print(f'SecretId: {masked}')
    else:
        print('SecretId: ❌ 未设置')
    
    print(f'AppId: {app_id or \"❌ 未设置\"}')
    print(f'模板ID: {template_id or \"❌ 未设置\"}')
    print(f'签名: {sign_name or \"❌ 未设置\"}')
    
    # 检查配置是否完整
    required = ['TENCENT_SECRET_ID', 'TENCENT_SECRET_KEY', 'TENCENT_SMS_SDK_APP_ID', 'TENCENT_TEMPLATE_ID']
    missing = [var for var in required if not os.environ.get(var)]
    
    if missing:
        print(f'\\n⚠️  缺少配置: {", ".join(missing)}')
    else:
        print('\\n✅ 配置完整')
"
    echo ----------------------------------------
    echo.
    set /p choice=是否重新创建 .env 文件？(y/N): 
    if /i "%choice%"=="y" goto :create_env
) else (
    echo 📁 未找到 .env 文件
    goto :create_env
)

echo.
echo 🚀 正在测试配置...
cd backend
python test_sms.py
if errorlevel 1 (
    echo.
    echo ❌ 配置测试失败，请检查上述错误信息
    pause
    exit /b 1
)

echo.
echo ========================================
echo ✅ 配置完成！
echo.
echo 下一步：
echo 1. 确保腾讯云短信服务已开通
echo 2. 签名和模板已审核通过
echo 3. 账户已充值
echo 4. 运行测试：python backend/test_sms.py
echo 5. 重新部署项目
echo ========================================
pause
exit /b 0

:create_env
echo.
echo 📝 创建 .env 配置文件...
echo.
echo 请填写以下腾讯云配置信息：
echo.

set /p secret_id=请输入 TENCENT_SECRET_ID: 
set /p secret_key=请输入 TENCENT_SECRET_KEY: 
set /p app_id=请输入 TENCENT_SMS_SDK_APP_ID: 
set /p template_id=请输入 TENCENT_TEMPLATE_ID: 
set /p sign_name=请输入 TENCENT_SIGN_NAME（默认：新传考研）: 

if "%sign_name%"=="" set sign_name=新传考研

(
echo # 腾讯云短信配置
echo SMS_PROVIDER=tencent
echo.
echo # 腾讯云API密钥
echo TENCENT_SECRET_ID=%secret_id%
echo TENCENT_SECRET_KEY=%secret_key%
echo.
echo # 腾讯云短信应用配置
echo TENCENT_SMS_SDK_APP_ID=%app_id%
echo TENCENT_TEMPLATE_ID=%template_id%
echo TENCENT_SIGN_NAME=%sign_name%
echo.
echo # 其他配置
echo FLASK_DEBUG=0
echo SECRET_KEY=your-secret-key-change-in-production
echo SMS_CODE_EXPIRE_MINUTES=15
) > .env

echo.
echo ✅ .env 文件创建成功！
echo.
echo ⚠️  重要提醒：
echo 1. .env 文件包含敏感信息，不要提交到Git
echo 2. 请将 .env 添加到 .gitignore
echo 3. 确保腾讯云短信签名和模板已审核通过
echo 4. 确保账户有足够余额
echo.

goto :check_gitignore

:check_gitignore
if exist .gitignore (
    findstr /c:".env" .gitignore >nul
    if errorlevel 1 (
        echo. >> .gitignore
        echo "# 环境配置文件" >> .gitignore
        echo ".env" >> .gitignore
        echo "*.env" >> .gitignore
        echo ✅ 已将 .env 添加到 .gitignore
    )
) else (
    (
    echo # 环境配置文件
    echo .env
    echo *.env
    ) > .gitignore
    echo ✅ 已创建 .gitignore 文件
)

echo.
goto :test_config

:test_config
echo 🔍 正在验证配置...
python -c "
import os
from dotenv import load_dotenv
load_dotenv()

print('配置验证结果：')
print('-' * 30)

required = [
    ('SMS_PROVIDER', os.environ.get('SMS_PROVIDER')),
    ('TENCENT_SECRET_ID', os.environ.get('TENCENT_SECRET_ID')),
    ('TENCENT_SECRET_KEY', os.environ.get('TENCENT_SECRET_KEY')),
    ('TENCENT_SMS_SDK_APP_ID', os.environ.get('TENCENT_SMS_SDK_APP_ID')),
    ('TENCENT_TEMPLATE_ID', os.environ.get('TENCENT_TEMPLATE_ID')),
    ('TENCENT_SIGN_NAME', os.environ.get('TENCENT_SIGN_NAME'))
]

all_ok = True
for name, value in required:
    if value:
        if 'SECRET' in name or 'KEY' in name:
            if len(value) > 8:
                masked = value[:4] + '***' + value[-4:]
                print(f'✅ {name}: {masked}')
            else:
                print(f'⚠️  {name}: 长度过短')
                all_ok = False
        else:
            print(f'✅ {name}: {value}')
    else:
        print(f'❌ {name}: 未设置')
        all_ok = False

if all_ok:
    print('\\n✅ 所有配置项已设置')
else:
    print('\\n⚠️  部分配置项缺失，请检查 .env 文件')
"
echo.

if errorlevel 1 (
    echo ❌ 配置验证失败
    pause
    exit /b 1
)

echo ✅ 配置验证通过！
echo.
goto :run_test