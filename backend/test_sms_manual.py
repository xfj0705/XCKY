#!/usr/bin/env python3
"""
手动测试腾讯云短信发送
用于快速测试配置是否正确
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

def test_manual_send():
    """手动测试短信发送"""
    print("="*60)
    print("📱 腾讯云短信手动测试")
    print("="*60)
    
    # 检查环境变量
    from dotenv import load_dotenv
    env_path = Path(__file__).parent.parent / '.env'
    
    if not env_path.exists():
        print("❌ 未找到 .env 文件")
        print(f"请创建 {env_path} 并填写配置")
        print("参考 .env.example 文件")
        return False
    
    load_dotenv(env_path)
    
    # 检查配置
    required_vars = [
        'SMS_PROVIDER',
        'TENCENT_SECRET_ID',
        'TENCENT_SECRET_KEY',
        'TENCENT_SMS_SDK_APP_ID',
        'TENCENT_TEMPLATE_ID',
        'TENCENT_SIGN_NAME'
    ]
    
    print("\n🔍 检查环境变量:")
    missing = []
    for var in required_vars:
        value = os.environ.get(var)
        if value:
            if 'SECRET' in var or 'KEY' in var:
                masked = value[:4] + '***' + value[-4:] if len(value) > 8 else '***'
                print(f"  ✅ {var}: {masked}")
            else:
                print(f"  ✅ {var}: {value}")
        else:
            print(f"  ❌ {var}: 未设置")
            missing.append(var)
    
    if missing:
        print(f"\n⚠️  缺少配置: {', '.join(missing)}")
        print("请检查 .env 文件")
        return False
    
    # 测试短信发送
    print("\n🚀 测试短信发送...")
    
    try:
        # 导入配置和发送函数
        from sms_config import SMSConfig
        from app import send_sms_code
        
        # 打印配置状态
        SMSConfig.print_status()
        
        # 测试手机号（请使用真实的测试手机号）
        test_phone = input("\n请输入测试手机号（11位，不带+86）: ").strip()
        
        if not test_phone.isdigit() or len(test_phone) != 11:
            print("❌ 手机号格式错误，应为11位数字")
            return False
        
        # 生成测试验证码
        import random
        test_code = ''.join(random.choices('0123456789', k=6))
        
        print(f"\n📱 测试手机号: {test_phone}")
        print(f"🔢 验证码: {test_code}")
        
        # 确认发送
        confirm = input("\n确认发送测试短信？(y/N): ").strip().lower()
        if confirm != 'y':
            print("❌ 取消发送")
            return False
        
        print("\n📤 正在发送...")
        
        # 调用发送函数
        success = send_sms_code(test_phone, test_code)
        
        if success:
            print("\n✅ 发送请求已提交！")
            print("💡 请检查手机是否收到短信")
            print("📊 可以在腾讯云控制台查看发送记录")
        else:
            print("\n❌ 发送失败")
            print("💡 请检查配置和余额")
        
        return success
        
    except ImportError as e:
        print(f"❌ 导入失败: {e}")
        print("请确保已安装依赖: pip install tencentcloud-sdk-python")
        return False
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def quick_check():
    """快速检查配置"""
    print("🔍 快速配置检查...")
    
    try:
        from sms_config import SMSConfig
        
        info = SMSConfig.get_config_summary()
        
        print(f"\n服务商: {info['provider'].upper()}")
        print(f"控制台模式: {'是' if info['console_mode'] else '否'}")
        print(f"配置完整: {'是' if info['configured'] else '否'}")
        
        if info['provider'] == 'tencent':
            print("\n腾讯云配置:")
            for key, value in info['details'].items():
                print(f"  {key}: {value or '未设置'}")
        
        if info['console_mode']:
            print("\n💡 当前为控制台模式")
            print("   验证码显示在服务器日志，不会真实发送")
            print("   如需真实发送，请设置 SMS_PROVIDER=tencent")
        elif not info['configured']:
            print("\n⚠️  配置不完整")
            print("   请检查 .env 文件中的配置")
        else:
            print("\n✅ 配置完整，可以发送真实短信")
        
        return info['configured']
        
    except Exception as e:
        print(f"❌ 检查失败: {e}")
        return False

def main():
    """主函数"""
    print("腾讯云短信测试工具")
    print("="*60)
    
    print("\n请选择操作:")
    print("1. 快速配置检查")
    print("2. 手动发送测试短信")
    print("3. 查看详细配置")
    print("4. 退出")
    
    choice = input("\n请输入选项 (1-4): ").strip()
    
    if choice == '1':
        quick_check()
    elif choice == '2':
        test_manual_send()
    elif choice == '3':
        try:
            from sms_config import SMSConfig
            SMSConfig.print_status()
        except Exception as e:
            print(f"❌ 查看失败: {e}")
    elif choice == '4':
        print("退出")
        return
    else:
        print("❌ 无效选项")
    
    input("\n按 Enter 键继续...")

if __name__ == '__main__':
    # 检查依赖
    try:
        from dotenv import load_dotenv
    except ImportError:
        print("❌ 未安装 python-dotenv")
        print("请运行: pip install python-dotenv")
        sys.exit(1)
    
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n退出")
    except Exception as e:
        print(f"\n❌ 程序错误: {e}")
        import traceback
        traceback.print_exc()