#!/usr/bin/env python3
"""
腾讯云短信配置测试脚本
用于验证短信服务配置是否正确
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

def test_tencent_sms_config():
    """测试腾讯云短信配置"""
    print("🔍 开始测试腾讯云短信配置...")
    
    # 1. 检查环境变量
    print("\n1. 检查环境变量配置:")
    
    required_vars = [
        'SMS_PROVIDER',
        'TENCENT_SECRET_ID',
        'TENCENT_SECRET_KEY',
        'TENCENT_SMS_SDK_APP_ID',
        'TENCENT_TEMPLATE_ID',
        'TENCENT_SIGN_NAME'
    ]
    
    missing_vars = []
    for var in required_vars:
        value = os.environ.get(var)
        if value:
            masked = value[:4] + '***' + value[-4:] if len(value) > 8 else '***'
            print(f"   ✅ {var}: {masked}")
        else:
            print(f"   ❌ {var}: 未设置")
            missing_vars.append(var)
    
    if missing_vars:
        print(f"\n⚠️  缺少以下环境变量: {', '.join(missing_vars)}")
        print("   请在 .env 文件中设置这些变量")
        return False
    
    # 2. 检查短信配置模块
    print("\n2. 检查短信配置模块:")
    try:
        from sms_config import SMSConfig
        print(f"   ✅ SMSConfig 导入成功")
        print(f"   ✅ 服务商: {SMSConfig.PROVIDER}")
        print(f"   ✅ 控制台模式: {SMSConfig.CONSOLE_MODE}")
        print(f"   ✅ 是否已配置: {SMSConfig.is_configured()}")
    except ImportError as e:
        print(f"   ❌ 导入 SMSConfig 失败: {e}")
        return False
    
    # 3. 测试腾讯云SDK
    print("\n3. 测试腾讯云SDK:")
    try:
        from tencentcloud.common import credential
        from tencentcloud.common.exception.tencent_cloud_sdk_exception import TencentCloudSDKException
        from tencentcloud.sms.v20210111 import sms_client, models
        
        print("   ✅ tencentcloud-sdk-python 已安装")
        
        # 创建凭证
        cred = credential.Credential(
            os.environ.get('TENCENT_SECRET_ID'),
            os.environ.get('TENCENT_SECRET_KEY')
        )
        print("   ✅ 凭证创建成功")
        
        # 创建客户端
        client = sms_client.SmsClient(cred, "ap-guangzhou")
        print("   ✅ 短信客户端创建成功")
        
    except ImportError as e:
        print(f"   ❌ 未安装 tencentcloud-sdk-python: {e}")
        print("   请运行: pip install tencentcloud-sdk-python")
        return False
    except Exception as e:
        print(f"   ❌ SDK测试失败: {e}")
        return False
    
    # 4. 测试发送函数
    print("\n4. 测试短信发送函数:")
    try:
        # 导入项目中的发送函数
        from app import send_sms_code
        
        # 测试手机号（不会真实发送）
        test_phone = "13800138000"
        test_code = "123456"
        
        print(f"   📱 测试手机号: {test_phone}")
        print(f"   🔢 测试验证码: {test_code}")
        
        # 调用发送函数
        result = send_sms_code(test_phone, test_code)
        
        if SMSConfig.CONSOLE_MODE:
            print("   ℹ️  当前为控制台模式，验证码显示在控制台")
            print("   如需真实发送，请设置 SMS_PROVIDER=tencent 并配置所有密钥")
        else:
            print(f"   ✅ 短信发送结果: {result}")
            
    except Exception as e:
        print(f"   ❌ 发送函数测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    print("\n" + "="*50)
    print("✅ 配置测试完成!")
    print("\n下一步:")
    
    if SMSConfig.CONSOLE_MODE:
        print("1. 确保所有环境变量已正确设置")
        print("2. 将 SMS_PROVIDER 设置为 'tencent'")
        print("3. 确保腾讯云短信签名和模板已审核通过")
        print("4. 重新运行此测试脚本")
    else:
        print("1. 配置测试通过!")
        print("2. 可以部署到服务器进行真实测试")
        print("3. 建议先使用测试手机号发送验证码")
    
    return True

def check_env_file():
    """检查 .env 文件是否存在"""
    print("\n🔍 检查环境配置文件:")
    
    env_path = Path(__file__).parent.parent / '.env'
    
    if env_path.exists():
        print(f"   ✅ .env 文件存在: {env_path}")
        
        # 读取并显示部分内容（不显示完整密钥）
        try:
            with open(env_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                print("   文件内容预览:")
                for line in lines[:10]:  # 只显示前10行
                    line = line.strip()
                    if line and not line.startswith('#'):
                        if 'SECRET' in line or 'KEY' in line:
                            parts = line.split('=', 1)
                            if len(parts) == 2:
                                key, value = parts
                                if len(value) > 8:
                                    masked = value[:4] + '***' + value[-4:]
                                    print(f"     {key}={masked}")
                                else:
                                    print(f"     {key}=***")
                            else:
                                print(f"     {line}")
                        else:
                            print(f"     {line}")
        except Exception as e:
            print(f"   ❌ 读取 .env 文件失败: {e}")
    else:
        print(f"   ❌ .env 文件不存在: {env_path}")
        print("\n   请创建 .env 文件，内容参考:")
        print("   " + "="*40)
        print("   # 腾讯云短信配置")
        print("   SMS_PROVIDER=tencent")
        print("   TENCENT_SECRET_ID=你的SecretId")
        print("   TENCENT_SECRET_KEY=你的SecretKey")
        print("   TENCENT_SMS_SDK_APP_ID=你的AppId")
        print("   TENCENT_TEMPLATE_ID=你的模板ID")
        print("   TENCENT_SIGN_NAME=新传考研")
        print("   " + "="*40)
        return False
    
    return True

def main():
    """主函数"""
    print("="*60)
    print("腾讯云短信配置测试工具")
    print("="*60)
    
    # 从 .env 文件加载环境变量
    env_path = Path(__file__).parent.parent / '.env'
    if env_path.exists():
        print(f"📁 从 {env_path} 加载环境变量...")
        from dotenv import load_dotenv
        load_dotenv(env_path)
    
    # 执行测试
    env_ok = check_env_file()
    if not env_ok:
        print("\n⚠️ 请先创建 .env 文件")
        return
    
    test_ok = test_tencent_sms_config()
    
    if test_ok:
        print("\n🎉 所有测试通过！")
        print("💡 提示: 在真实发送前，建议先使用测试手机号验证")
    else:
        print("\n❌ 测试失败，请根据提示修复问题")
        sys.exit(1)

if __name__ == '__main__':
    # 检查 dotenv 是否安装
    try:
        from dotenv import load_dotenv
    except ImportError:
        print("❌ 未安装 python-dotenv")
        print("请运行: pip install python-dotenv")
        sys.exit(1)
    
    main()