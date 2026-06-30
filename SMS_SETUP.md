# 短信验证码配置指南

## 问题：为什么验证码没有发送到手机上？

**当前状态**：项目处于开发环境，短信验证码功能为**模拟发送**模式。验证码仅在服务器控制台显示，不会真实发送到手机。

## 解决方案：配置真实短信服务

您可以选择以下任一短信服务商：

### 方案1：腾讯云短信（推荐）
1. **注册腾讯云账号**：访问 https://cloud.tencent.com/
2. **开通短信服务**：在控制台搜索"短信"
3. **获取以下信息**：
   - `SecretId` 和 `SecretKey`
   - `SdkAppId`（应用ID）
   - `SignName`（签名名称，如"新传考研"）
   - `TemplateId`（模板ID）

4. **配置环境变量**：
```bash
export SMS_PROVIDER=tencent
export TENCENT_SECRET_ID=your_secret_id
export TENCENT_SECRET_KEY=your_secret_key
export TENCENT_SMS_SDK_APP_ID=your_sdk_app_id
export TENCENT_SIGN_NAME=新传考研
export TENCENT_TEMPLATE_ID=your_template_id
```

### 方案2：阿里云短信
1. **注册阿里云账号**：访问 https://www.aliyun.com/
2. **开通短信服务**：在控制台搜索"短信服务"
3. **获取以下信息**：
   - `AccessKeyId` 和 `AccessKeySecret`
   - `SignName`（签名名称）
   - `TemplateCode`（模板CODE）

4. **配置环境变量**：
```bash
export SMS_PROVIDER=aliyun
export ALIYUN_ACCESS_KEY_ID=your_access_key_id
export ALIYUN_ACCESS_KEY_SECRET=your_access_key_secret
export ALIYUN_SIGN_NAME=新传考研
export ALIYUN_TEMPLATE_CODE=SMS_123456789
```

### 方案3：云片短信
1. **注册云片账号**：访问 https://www.yunpian.com/
2. **获取API Key**
3. **配置环境变量**：
```bash
export SMS_PROVIDER=yunpian
export YUNPIAN_API_KEY=your_api_key
export YUNPIAN_SIGNATURE=新传考研
```

## 当前测试方法

### 1. 查看验证码（开发环境）
在服务器控制台查看打印的验证码：
```
[SMS] 📱 发送验证码到 13800138000: 123456
[SMS] ⏰ 请在15分钟内使用此验证码完成注册
```

### 2. 测试API接口
使用以下命令测试短信发送：
```bash
curl -X POST -H "Content-Type: application/json" \
  -d '{"phone": "13800138000"}' \
  http://localhost:8766/api/auth/send-sms
```

### 3. 验证短信功能
1. 访问登录页面
2. 输入手机号
3. 点击"获取验证码"
4. 在服务器控制台查看验证码
5. 使用该验证码完成注册/登录

## 部署到CloudStudio的配置

在CloudStudio部署时，需要在部署命令中设置环境变量：

```json
{
  "install": [
    "pip install -r requirements.txt",
    "python backend/init_db.py"
  ],
  "start": [
    "export SMS_PROVIDER=console && python backend/app.py"
  ]
}
```

如需真实短信服务，将`console`改为对应的服务商名称并配置相关密钥。

## 费用说明

- **腾讯云/阿里云**：按发送条数计费，约0.045元/条
- **云片**：按发送条数计费，价格类似
- **新用户**：各平台通常提供免费试用额度（如100条）

## 紧急解决方案

如果暂时不需要真实短信，可以使用以下方法：

1. **使用体验账号**：admin / admin123
2. **固定验证码模式**：修改代码为固定验证码（如123456）
3. **邮件验证码**：改用邮件发送验证码

## 技术支持

如需帮助配置短信服务，请提供：
1. 选择的短信服务商
2. 获取到的API密钥信息
3. 遇到的错误信息