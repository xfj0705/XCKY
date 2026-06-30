# Windows Server 部署说明

## 1. 安装 Python

- 下载 Python 3.11+： https://www.python.org/downloads/
- 安装时勾选 **Add Python to PATH**

## 2. 创建虚拟环境

在 PowerShell 中执行：

```powershell
cd "C:\Users\31081\Desktop\新传考研"
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## 3. 测试启动

```powershell
python backend\app.py
```

浏览器访问 `http://服务器IP:8766/login.html`。

## 4. 后台服务化（NSSM）

### 下载 NSSM

- 官网： https://nssm.cc/download
- 解压后把 `nssm.exe` 放到 `C:\nssm\nssm.exe`

### 安装服务

右键以管理员身份运行 `install_service.bat`。

### 管理服务

```powershell
# 启动
net start XinchuanKaoyan

# 停止
net stop XinchuanKaoyan

# 删除服务
nssm remove XinchuanKaoyan confirm
```

## 5. 使用 IIS 反向代理（可选）

如果需要使用域名和 80/443 端口，可以在 IIS 中配置 **Application Request Routing (ARR)** 反向代理到 `http://127.0.0.1:8766`。

## 6. 防火墙放行

确保 Windows 防火墙放行 8766 端口：

```powershell
New-NetFirewallRule -DisplayName "XinchuanKaoyan" -Direction Inbound -LocalPort 8766 -Protocol TCP -Action Allow
```
