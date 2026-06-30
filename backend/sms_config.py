#!/usr/bin/env python3
"""
短信服务配置
"""

import os

class SMSConfig:
    """短信服务配置类"""
    
    # 短信服务提供商
    PROVIDER = os.environ.get('SMS_PROVIDER', 'console').lower()
    
    # 控制台模式（开发环境）
    CONSOLE_MODE = PROVIDER == 'console'
    
    # 腾讯云短信配置
    TENCENT_SECRET_ID = os.environ.get('TENCENT_SECRET_ID', '')
    TENCENT_SECRET_KEY = os.environ.get('TENCENT_SECRET_KEY', '')
    TENCENT_SMS_SDK_APP_ID = os.environ.get('TENCENT_SMS_SDK_APP_ID', '')
    TENCENT_SIGN_NAME = os.environ.get('TENCENT_SIGN_NAME', '新传考研')
    TENCENT_TEMPLATE_ID = os.environ.get('TENCENT_TEMPLATE_ID', '')
    
    # 阿里云短信配置
    ALIYUN_ACCESS_KEY_ID = os.environ.get('ALIYUN_ACCESS_KEY_ID', '')
    ALIYUN_ACCESS_KEY_SECRET = os.environ.get('ALIYUN_ACCESS_KEY_SECRET', '')
    ALIYUN_SIGN_NAME = os.environ.get('ALIYUN_SIGN_NAME', '新传考研')
    ALIYUN_TEMPLATE_CODE = os.environ.get('ALIYUN_TEMPLATE_CODE', '')
    
    # 云片短信配置
    YUNPIAN_API_KEY = os.environ.get('YUNPIAN_API_KEY', '')
    YUNPIAN_SIGNATURE = os.environ.get('YUNPIAN_SIGNATURE', '新传考研')
    
    @classmethod
    def is_configured(cls):
        """检查是否配置了真实的短信服务"""
        if cls.PROVIDER == 'console':
            return True  # 控制台模式总是可用
        
        elif cls.PROVIDER == 'tencent':
            return all([
                cls.TENCENT_SECRET_ID,
                cls.TENCENT_SECRET_KEY,
                cls.TENCENT_SMS_SDK_APP_ID,
                cls.TENCENT_TEMPLATE_ID
            ])
        
        elif cls.PROVIDER == 'aliyun':
            return all([
                cls.ALIYUN_ACCESS_KEY_ID,
                cls.ALIYUN_ACCESS_KEY_SECRET,
                cls.ALIYUN_TEMPLATE_CODE
            ])
        
        elif cls.PROVIDER == 'yunpian':
            return bool(cls.YUNPIAN_API_KEY)
        
        return False
    
    @classmethod
    def get_config_summary(cls):
        """获取配置摘要"""
        summary = {
            'provider': cls.PROVIDER,
            'configured': cls.is_configured(),
            'console_mode': cls.CONSOLE_MODE,
            'details': {}
        }
        
        if cls.PROVIDER == 'tencent':
            summary['details'] = {
                'app_id': cls.TENCENT_SMS_SDK_APP_ID,
                'template_id': cls.TENCENT_TEMPLATE_ID,
                'sign_name': cls.TENCENT_SIGN_NAME,
                'secret_id_masked': cls._mask_secret(cls.TENCENT_SECRET_ID)
            }
        elif cls.PROVIDER == 'aliyun':
            summary['details'] = {
                'template_code': cls.ALIYUN_TEMPLATE_CODE,
                'sign_name': cls.ALIYUN_SIGN_NAME,
                'access_key_id_masked': cls._mask_secret(cls.ALIYUN_ACCESS_KEY_ID)
            }
        elif cls.PROVIDER == 'yunpian':
            summary['details'] = {
                'signature': cls.YUNPIAN_SIGNATURE,
                'api_key_masked': cls._mask_secret(cls.YUNPIAN_API_KEY)
            }
        
        return summary
    
    @classmethod
    def _mask_secret(cls, secret):
        """隐藏密钥的中间部分"""
        if not secret or len(secret) <= 8:
            return '***'
        return secret[:4] + '***' + secret[-4:]
    
    @classmethod
    def print_status(cls):
        """打印当前配置状态"""
        summary = cls.get_config_summary()
        
        print("\n" + "="*60)
        print("📱 短信服务配置状态")
        print("="*60)
        
        print(f"服务商: {summary['provider'].upper()}")
        print(f"控制台模式: {'✅ 是' if summary['console_mode'] else '❌ 否'}")
        print(f"配置完整: {'✅ 是' if summary['configured'] else '❌ 否'}")
        
        if summary['provider'] == 'tencent':
            print("\n腾讯云配置详情:")
            print(f"  SecretId: {summary['details']['secret_id_masked']}")
            print(f"  AppId: {summary['details']['app_id'] or '未设置'}")
            print(f"  模板ID: {summary['details']['template_id'] or '未设置'}")
            print(f"  签名: {summary['details']['sign_name']}")
        
        print("\n" + "="*60)
        
        if summary['console_mode']:
            print("💡 当前为控制台模式，验证码显示在控制台")
            print("   如需真实发送，请设置 SMS_PROVIDER=tencent 并配置密钥")
        elif not summary['configured']:
            print("⚠️  配置不完整，无法发送真实短信")
            print("   请检查 .env 文件中的配置")
        else:
            print("✅ 配置完整，可以发送真实短信")
        
        return summary
    
    @classmethod
    def check_requirements(cls):
        """检查配置要求，返回缺失的配置项"""
        missing = []
        
        if cls.PROVIDER == 'tencent':
            if not cls.TENCENT_SECRET_ID:
                missing.append('TENCENT_SECRET_ID')
            if not cls.TENCENT_SECRET_KEY:
                missing.append('TENCENT_SECRET_KEY')
            if not cls.TENCENT_SMS_SDK_APP_ID:
                missing.append('TENCENT_SMS_SDK_APP_ID')
            if not cls.TENCENT_TEMPLATE_ID:
                missing.append('TENCENT_TEMPLATE_ID')
            if not cls.TENCENT_SIGN_NAME:
                missing.append('TENCENT_SIGN_NAME')
        
        return missing