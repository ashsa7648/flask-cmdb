# CMDB 快速开始指南

## 🚀 5 分钟快速部署

### 方式一：一键部署脚本（推荐）

```bash
# 进入项目目录
cd /data/cmdb

# 运行部署脚本
./deploy.sh

# 启动 Flask
cd app && ./start_flask.sh
```

### 方式二：手动部署

#### 1. 安装后端依赖

```bash
cd /data/cmdb/app
pip3 install -r requirements.txt
```

#### 2. 安装前端依赖并构建

```bash
cd /data/cmdb/vue-src
npm install
npm run build
```

#### 3. 启动 Flask

```bash
cd /data/cmdb/app
./start_flask.sh
```

#### 4. 访问系统

打开浏览器访问：http://your-server-ip/

默认账号：`admin / admin123`

---

## 📦 Docker 部署（可选）

```bash
cd /data/cmdb
docker-compose up -d
```

访问：http://localhost/

---

## ✅ 验证部署

### 1. 检查服务状态

```bash
# 查看 Flask 进程
ps aux | grep "python.*app.py"

# 查看端口监听
netstat -tlnp | grep -E ":(80|5000)"

# 查看日志
tail -f /data/cmdb/flask.log
```

### 2. 测试 API

```bash
# 健康检查
curl http://localhost:5000/api/health

# 获取统计信息（需要登录）
curl -H "Cookie: cmdb_session=YOUR_TOKEN" http://localhost:5000/api/stats
```

### 3. 检查定时任务

```bash
# 查看 cron 任务
crontab -l

# 查看状态检测日志
tail -f /data/cmdb/logs/status_check.log
```

---

## 🔧 常见问题

### 问题 1：端口被占用

```bash
# 查找占用端口的进程
lsof -i :5000

# 杀掉进程
kill -9 <PID>
```

### 问题 2：数据库连接失败

```bash
# 检查 MySQL 状态
systemctl status mysqld

# 测试连接
mysql -u root -p -e "SHOW DATABASES;"
```

### 问题 3：前端页面空白

- 检查浏览器控制台错误
- 确认前端已构建：`ls /data/cmdb/static/`
- 清除浏览器缓存

---

## 📝 下一步

1. **修改默认密码** - 登录后立即修改 admin 密码
2. **添加主机** - 开始录入你的主机资产
3. **配置 SSH** - 为每台主机配置 SSH 连接信息
4. **测试采集** - 点击"采集"按钮测试自动采集功能
5. **配置告警** - 查看 CRON_SETUP.md 配置定时检测

---

## 📚 更多文档

- [README.md](README.md) - 完整项目说明
- [API.md](API.md) - API 接口文档
- [STATUS_CHECK.md](STATUS_CHECK.md) - 状态检测功能
- [SECURITY.md](SECURITY.md) - 安全配置指南

---

**祝你使用愉快！** 🎉
