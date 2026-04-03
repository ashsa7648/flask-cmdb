# CMDB - 主机资产管理系统
<img width="2059" height="1272" alt="image" src="https://github.com/user-attachments/assets/b02efc05-6a16-4ed5-954f-327905a8b1da" />
<img width="2104" height="1009" alt="image" src="https://github.com/user-attachments/assets/b6ec6cc2-b070-4dbf-8f51-f619a56833b2" />
<img width="1941" height="1287" alt="image" src="https://github.com/user-attachments/assets/40bb3190-b16d-4b00-8c2b-6b4857b851e3" />
<img width="1678" height="1219" alt="image" src="https://github.com/user-attachments/assets/90998473-eb1d-4a21-81bd-03e3759b7989" />


一个基于 Vue 3 + Flask + MySQL 的主机资产管理系统，支持主机信息管理、SSH 自动采集、实时状态检测等功能。

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.9+-green.svg)
![Vue](https://img.shields.io/badge/vue-3.5+-green.svg)
![Flask](https://img.shields.io/badge/flask-3.0+-green.svg)

## 📋 目录

- [功能特性](#-功能特性)
- [技术栈](#-技术栈)
- [系统架构](#-系统架构)
- [快速开始](#-快速开始)
- [部署指南](#-部署指南)
- [API 文档](#-api-文档)
- [功能说明](#-功能说明)
- [项目结构](#-项目结构)
- [配置说明](#-配置说明)
- [常见问题](#-常见问题)
- [开发计划](#-开发计划)
- [许可证](#-许可证)

## ✨ 功能特性

### 主机管理
- ✅ 主机信息的增删改查
- ✅ 卡片/表格两种视图模式
- ✅ 搜索、筛选、分页功能
- ✅ 批量操作（删除、修改、设置 SSH）
- ✅ CSV 导入/导出

### 自动采集
- ✅ SSH 自动采集主机信息（CPU、内存、磁盘、网卡）
- ✅ 支持密码和 SSH 密钥两种认证方式
- ✅ 密码加密存储（Fernet 对称加密）
- ✅ 采集历史记录的

### 状态检测
- ✅ 实时主机状态检测（SSH + Ping）
- ✅ 前端自动刷新（30 秒/1 分钟/2 分钟/5 分钟）
- ✅ 后端定时任务（cron，每 5 分钟自动检测）
- ✅ 离线主机日志告警

### 用户认证
- ✅ 用户登录/登出
- ✅ Session 管理（1 小时有效期，自动续期）
- ✅ 密码哈希存储（bcrypt）
- ✅ 多设备登录管理
- ✅ 管理员权限控制

### UI 特性
- ✅ 响应式设计
- ✅ 深色/浅色主题切换
- ✅ 现代化卡片界面
- ✅ 实时统计面板

## 🛠️ 技术栈

### 后端
- **Python 3.9+**
- **Flask 3.0+** - Web 框架
- **Flask-CORS** - 跨域支持
- **PyMySQL** - MySQL 数据库连接
- **Paramiko** - SSH 连接和命令执行
- **Cryptography** - 密码加密

### 前端
- **Vue 3.5+** - 渐进式 JavaScript 框架
- **Vite 8.0+** - 下一代前端构建工具

### 数据库
- **MySQL 5.7+** - 关系型数据库

### 部署
- **OpenResty/Nginx** - 反向代理和静态文件服务
- **Systemd/Cron** - 服务管理和定时任务

## 🏗️ 系统架构

```
用户 → OpenResty (80 端口) → Flask (5000 端口)
                           ├── 静态文件服务
                           ├── REST API
                           └── MySQL 数据库

定时任务 → scheduled_status_check.py (每 5 分钟)
           └── 自动检测所有主机状态
```

## 🚀 快速开始

### 环境要求

- Python 3.9+
- Node.js 18+
- MySQL 5.7+
- (可选) OpenResty/Nginx

### 1. 安装依赖

```bash
# 后端依赖
cd /data/cmdb/app
pip3 install -r requirements.txt

# 前端依赖
cd /data/cmdb/vue-src
npm install
```

### 2. 配置数据库

```sql
-- 创建数据库
CREATE DATABASE cmdb CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- 创建用户（可选）
CREATE USER 'cmdb'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL PRIVILEGES ON cmdb.* TO 'cmdb'@'localhost';
FLUSH PRIVILEGES;
```

### 3. 初始化数据库表

首次启动 Flask 应用时会自动创建必要的表（users, sessions 等）。

### 4. 构建前端

```bash
cd /data/cmdb/vue-src
npm run build
```

### 5. 启动服务

```bash
# 启动 Flask
cd /data/cmdb/app
./start_flask.sh

# 或使用 nohup
nohup /usr/local/bin/python3.9 app.py > /data/cmdb/flask.log 2>&1 &
```

### 6. 配置定时任务（可选）

```bash
# 添加 cron 任务（每 5 分钟检测主机状态）
crontab -e

# 添加以下行
*/5 * * * * /usr/local/bin/python3.9 /data/cmdb/app/scheduled_status_check.py >> /data/cmdb/logs/status_check.log 2>&1
```

### 7. 访问系统

打开浏览器访问：http://your-server-ip/

默认管理员账号：`admin / admin123`

**⚠️ 首次登录后请立即修改密码！**

## 📦 部署指南

### 生产环境部署

#### 1. 使用 Gunicorn（推荐）

```bash
# 安装 gunicorn
pip install gunicorn

# 启动
cd /data/cmdb/app
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

#### 2. 配置 Systemd 服务

创建 `/etc/systemd/system/cmdb.service`:

```ini
[Unit]
Description=CMDB Flask Application
After=network.target mysql.service

[Service]
Type=notify
User=root
WorkingDirectory=/data/cmdb/app
ExecStart=/usr/local/bin/python3.9 -m gunicorn -w 4 -b 127.0.0.1:5000 app:app
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
# 启用并启动服务
systemctl daemon-reload
systemctl enable cmdb
systemctl start cmdb
systemctl status cmdb
```

#### 3. OpenResty/Nginx 配置

示例配置 `/etc/nginx/conf.d/cmdb.conf`:

```nginx
server {
    listen 80;
    server_name your-domain.com;

    # 静态文件
    location / {
        root /data/cmdb/static;
        try_files $uri $uri/ /index.html;
    }

    # API 代理
    location /api/ {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_connect_timeout 300s;
        proxy_read_timeout 300s;
    }
}
```

### 安全建议

1. **修改默认密码**：首次登录后立即修改 admin 密码
2. **使用 HTTPS**：生产环境配置 SSL 证书
3. **限制访问 IP**：在防火墙中限制访问来源
4. **定期备份**：定期备份 MySQL 数据库
5. **加密密钥保护**：确保 `.encryption_key` 文件权限为 600
6. **日志监控**：定期检查日志文件

## 📖 API 文档

详细 API 文档请查看：[API.md](API.md)

### 主要接口

#### 认证
- `POST /api/auth/login` - 用户登录
- `POST /api/auth/logout` - 用户登出
- `GET /api/auth/me` - 获取当前用户信息
- `POST /api/auth/change-password` - 修改密码

#### 主机管理
- `GET /api/hosts` - 获取主机列表
- `POST /api/hosts` - 创建主机
- `PUT /api/hosts/:id` - 更新主机
- `DELETE /api/hosts/:id` - 删除主机
- `POST /api/hosts/batch-delete` - 批量删除
- `POST /api/hosts/batch-update` - 批量更新

#### 状态检测
- `POST /api/hosts/:id/check-status` - 检测单台主机状态
- `POST /api/hosts/batch-check-status` - 批量检测状态

#### 数据采集
- `POST /api/hosts/:id/collect` - 采集主机信息
- `POST /api/hosts/:id/test-connection` - 测试 SSH 连接

#### 统计
- `GET /api/stats` - 获取统计数据

## 📚 功能说明

### 详细文档

- [API 文档](API.md) - 完整的 API 接口说明
- [状态检测功能](STATUS_CHECK.md) - 主机状态检测功能说明
- [定时任务配置](CRON_SETUP.md) - Cron 定时任务配置指南
- [安全说明](SECURITY.md) - 安全配置和密钥管理
- [登录指南](LOGIN_GUIDE.md) - 用户认证系统说明

### 主要功能

#### 1. SSH 自动采集
通过 SSH 连接自动采集主机的：
- CPU 核心数
- 内存大小
- 磁盘挂载信息
- 网卡信息（MAC、IP、网关等）

详见：[自动采集功能说明.md](自动采集功能说明.md)

#### 2. 批量操作
支持对多台主机进行：
- 批量删除
- 批量修改（状态、环境、位置等）
- 批量设置 SSH 配置
- 批量采集信息
- 批量检测状态

详见：[批量操作功能说明.md](批量操作功能说明.md)

#### 3. 状态检测
- 实时检测主机在线/离线状态
- 支持 SSH 和 Ping 两种检测方式
- 前端自动刷新和后端定时任务

详见：[STATUS_CHECK.md](STATUS_CHECK.md)

## 📁 项目结构

```
/data/cmdb/
├── app/                          # Flask 后端应用
│   ├── app.py                    # 主应用文件
│   ├── auth.py                   # 认证模块
│   ├── crypto_utils.py           # 加密工具
│   ├── host_collector.py         # SSH 采集器
│   ├── host_status_checker.py    # 状态检测器
│   ├── scheduled_status_check.py # 定时检测脚本
│   ├── requirements.txt          # Python 依赖
│   └── start_flask.sh            # 启动脚本
│
├── vue-src/                      # Vue 前端源码
│   ├── src/
│   │   ├── App.vue               # 主组件
│   │   ├── main.js               # 入口文件
│   │   └── auth.js               # 认证模块
│   ├── package.json
│   └── vite.config.js
│
├── static/                       # 前端构建产物（生产环境）
│   ├── index.html
│   └── assets/
│
├── logs/                         # 日志目录
│   └── status_check.log          # 状态检测日志
│
├── .gitignore                    # Git 忽略文件
├── README.md                     # 项目说明（本文件）
├── API.md                        # API 文档
├── CHANGELOG.md                  # 更新日志
├── SECURITY.md                   # 安全说明
├── STATUS_CHECK.md               # 状态检测功能说明
└── CRON_SETUP.md                 # Cron 配置说明
```

## ⚙️ 配置说明

### 数据库配置

在 `app.py` 中修改：

```python
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',  # 修改为你的 MySQL 密码
    'database': 'cmdb',
    'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor
}
```

### 加密密钥

加密密钥存储在 `/data/cmdb/app/.encryption_key`，权限必须为 600：

```bash
chmod 600 /data/cmdb/app/.encryption_key
```

### Session 配置

在 `auth.py` 中可修改 Session 参数：

```python
SESSION_DURATION = 3600  # Session 有效期（秒），默认 1 小时
```

### 定时任务频率

编辑 crontab 修改检测频率：

```bash
crontab -e
# 修改 */5 为其他值（单位：分钟）
*/5 * * * * /usr/local/bin/python3.9 /data/cmdb/app/scheduled_status_check.py
```

## ❓ 常见问题

### 1. 无法连接数据库

确保 MySQL 服务正在运行：
```bash
systemctl status mysqld
```

检查数据库配置和密码是否正确。

### 2. SSH 连接失败

- 确认目标主机 SSH 服务正常（端口 22）
- 检查防火墙设置
- 验证 SSH 用户名和密码/密钥
- 查看日志：`tail -f /data/cmdb/flask.log`

### 3. 前端页面空白

- 检查 Flask 服务是否正常启动
- 确认前端已构建：`npm run build`
- 查看浏览器控制台错误信息

### 4. 密码加密失败

确保已安装 cryptography 库：
```bash
pip install cryptography
```

检查 `.encryption_key` 文件是否存在且权限正确。

### 5. 定时任务不执行

查看 cron 服务状态：
```bash
systemctl status crond
```

查看 cron 日志：
```bash
tail -f /var/log/cron
```

## 🎯 开发计划

- [ ] 主机状态历史记录和趋势图
- [ ] 离线主机告警通知（邮件/钉钉/企业微信）
- [ ] 主机配置变更审计日志
- [ ] 资产管理（IP 地址、域名、证书等）
- [ ] 自动化运维集成（Ansible Playbook）
- [ ] 多租户支持
- [ ] API 速率限制
- [ ] 操作日志审计

## 📄 许可证

MIT License

## 👥 贡献

欢迎提交 Issue 和 Pull Request！

## 📞 支持

如有问题，请查看：
- [API 文档](API.md)
- [安全说明](SECURITY.md)
- [状态检测功能](STATUS_CHECK.md)

或提交 Issue。

---

**最后更新**: 2026-04-03
**版本**: v1.0.0
