# 新传考研网站 - 云服务器部署指南

> 适用方案：云服务器（腾讯云 / 阿里云 / 华为云）+ Linux 系统 + Nginx 反向代理
> 当前项目：`新传考研` Flask 网站，端口 8766

---

## 一、购买与准备

### 1. 选购云服务器

| 配置 | 推荐 |
|------|------|
| 类型 | 轻量应用服务器 / 云服务器 ECS |
| 系统 | Ubuntu 22.04 LTS / CentOS 7+ |
| 配置 | 1核 2G 起步 |
| 带宽 | 3Mbps 起步 |
| 价格 | 约 ¥30-100/月 |

### 2. 备案说明
- 如果使用**国内服务器 + 域名**，必须完成 ICP 备案。
- 如果只用 IP 地址访问，**不需要备案**（适合短期测试）。
- 学生通常有优惠套餐，记得用学生身份购买。

### 3. 安全组/防火墙放行
确保服务器安全组放行以下端口：
- `22`：SSH 远程连接
- `80`：HTTP
- `443`：HTTPS
- `8766`：Flask 应用端口（可选，Nginx 反向后可不对外暴露）

---

## 二、服务器环境配置

### 1. 连接服务器

Windows 用户推荐使用 **Xshell** 或 **PowerShell**：

```bash
ssh root@你的服务器IP
```

### 2. 安装 Python 与 pip

**Ubuntu：**
```bash
sudo apt update
sudo apt install -y python3 python3-pip python3-venv nginx
```

**CentOS：**
```bash
sudo yum update -y
sudo yum install -y python3 python3-pip nginx
```

### 3. 设置 pip 清华镜像（网络受限时使用）

```bash
mkdir -p ~/.pip
cat > ~/.pip/pip.conf << 'EOF'
[global]
index-url = https://pypi.tuna.tsinghua.edu.cn/simple
EOF
```

---

## 三、上传项目到服务器

### 方式 1：使用 WinSCP / Xftp（推荐新手）

1. 下载安装 [WinSCP](https://winscp.net/)
2. 用 `root` + 密码连接服务器
3. 将本机 `C:\Users\31081\Desktop\新传考研` 文件夹上传到服务器 `/opt/xinchuan-kaoyan`

### 方式 2：使用 scp 命令

在本地 PowerShell 执行：

```powershell
scp -r "C:\Users\31081\Desktop\新传考研" root@你的服务器IP:/opt/xinchuan-kaoyan
```

> 注意：路径中有空格时需要用双引号包裹。

---

## 四、安装依赖并启动

### 1. 进入项目目录

```bash
cd /opt/xinchuan-kaoyan
```

### 2. 创建虚拟环境（推荐）

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. 安装依赖

```bash
pip install -r requirements.txt
```

> 如果网络慢，使用清华镜像：`pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt`

### 4. 测试启动

```bash
python backend/app.py
```

看到如下输出即启动成功：

```
网站根目录: /opt/xinchuan-kaoyan
数据库路径: /opt/xinchuan-kaoyan/backend/xinchuan.db
启动地址: http://localhost:8766
API 文档: http://localhost:8766/api/stats
```

按 `Ctrl+C` 停止测试。

### 5. 使用 Waitress 后台运行

```bash
venv/bin/waitress-serve --host=0.0.0.0 --port=8766 --call backend.app:create_app
```

> 注意：当前 `backend/app.py` 没有 `create_app()` 工厂函数，需直接运行 `python backend/app.py` 或使用下面提供的 `start.sh` 脚本。

---

## 五、使用 systemd 后台常驻运行（推荐）

### 1. 创建启动脚本

```bash
sudo nano /opt/xinchuan-kaoyan/start.sh
```

内容如下：

```bash
#!/bin/bash
cd /opt/xinchuan-kaoyan
source venv/bin/activate
python backend/app.py
```

保存后赋予执行权限：

```bash
chmod +x /opt/xinchuan-kaoyan/start.sh
```

### 2. 创建 systemd 服务

```bash
sudo nano /etc/systemd/system/xinchuan.service
```

内容如下：

```ini
[Unit]
Description=新传考研网站 Flask 服务
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/xinchuan-kaoyan
ExecStart=/opt/xinchuan-kaoyan/start.sh
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

### 3. 启动并设置开机自启

```bash
sudo systemctl daemon-reload
sudo systemctl start xinchuan
sudo systemctl enable xinchuan
sudo systemctl status xinchuan
```

---

## 六、Nginx 反向代理

### 1. 创建 Nginx 配置文件

```bash
sudo nano /etc/nginx/sites-available/xinchuan
```

**Ubuntu 路径；CentOS 用户请改为 `/etc/nginx/conf.d/xinchuan.conf`**

内容如下：

```nginx
server {
    listen 80;
    server_name 你的域名或IP;

    location / {
        proxy_pass http://127.0.0.1:8766;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /static {
        alias /opt/xinchuan-kaoyan;
    }
}
```

### 2. 启用配置（Ubuntu）

```bash
sudo ln -s /etc/nginx/sites-available/xinchuan /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### 3. 启用配置（CentOS）

```bash
sudo nginx -t
sudo systemctl restart nginx
```

---

## 七、配置 HTTPS（可选但推荐）

### 1. 安装 certbot

```bash
sudo apt install -y certbot python3-certbot-nginx
```

### 2. 申请证书

```bash
sudo certbot --nginx -d 你的域名.com
```

### 3. 自动续期

certbot 会自动配置续期任务，无需手动干预。

---

## 八、访问网站

| 场景 | 访问地址 |
|------|----------|
| 使用 IP | `http://你的服务器IP` |
| 使用域名 | `http://你的域名.com` 或 `https://你的域名.com` |
| 登录页 | `http://你的服务器IP/login.html` |

---

## 九、常见问题

### 1. 启动后无法访问

检查：
```bash
sudo systemctl status xinchuan
sudo systemctl status nginx
sudo netstat -tlnp | grep 8766
```

### 2. 数据库文件丢失或损坏

数据库文件位于 `backend/xinchuan.db`。上传时请一并上传，并定期备份：
```bash
cp /opt/xinchuan-kaoyan/backend/xinchuan.db /opt/xinchuan-kaoyan/backup/xinchuan_$(date +%F).db
```

### 3. 静态文件不加载

检查 Nginx 配置中的 `location /static` 是否正确指向项目根目录。

### 4. 登录后跳转还是登录页

检查 Cookie 的 `SameSite` 和 `Secure` 设置。如果使用 HTTPS，需要把 `samesite='Lax'` 保持即可；如果 HTTPS 下仍有问题，可改为：

```python
resp.set_cookie('xc_session', token, httponly=True, samesite='Lax', secure=True, max_age=7*24*3600)
```

---

## 十、部署文件清单

| 文件 | 作用 |
|------|------|
| `requirements.txt` | Python 依赖清单 |
| `start.sh` | Linux 启动脚本 |
| `xinchuan.service` | systemd 服务配置 |
| `xinchuan.conf` | Nginx 反向代理配置 |

以上文件均已生成，详见 `deploy/` 目录。

---

## 十一、如果你选择 Windows Server

如果选择 Windows 云服务器，部署步骤：
1. 安装 Python 3.11+
2. 安装依赖：`pip install -r requirements.txt`
3. 双击 `start_server.bat` 启动测试
4. 使用 `nssm` 将 Flask 注册为 Windows 服务（脚本已提供）

具体见 `deploy/windows/` 目录。

---

**部署完成后，你将获得一个稳定的公网访问地址，所有人都可以登录使用。**
