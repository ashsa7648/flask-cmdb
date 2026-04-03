# Git 提交前检查清单

## ✅ 提交前检查

### 1. 敏感文件检查

确保以下文件**不**被提交：

- [ ] `.encryption_key` - 加密密钥（权限 600）
- [ ] `*.log` - 日志文件
- [ ] `__pycache__/` - Python 缓存
- [ ] `node_modules/` - 前端依赖
- [ ] `.env` 或包含密码的配置文件

### 2. 必需文件检查

确保以下文件**已**提交：

- [ ] `README.md` - 项目说明
- [ ] `requirements.txt` - Python 依赖
- [ ] `package.json` - 前端依赖
- [ ] `.gitignore` - Git 忽略配置
- [ ] `app.py` - Flask 主应用
- [ ] 所有 `.py` 源代码文件
- [ ] 所有 `.vue` 和 `.js` 前端源码

### 3. 文档检查

- [ ] `README.md` 内容完整准确
- [ ] `QUICKSTART.md` 快速开始指南
- [ ] `API.md` API 文档
- [ ] `SECURITY.md` 安全说明
- [ ] `CHANGELOG.md` 更新日志

### 4. 代码质量

- [ ] 无明显的语法错误
- [ ] 关键函数有注释
- [ ] 敏感信息已移除（密码、密钥等）
- [ ] 日志路径使用绝对路径

### 5. 测试验证

- [ ] Flask 服务能正常启动
- [ ] 前端页面能正常访问
- [ ] 基本功能测试通过（登录、添加主机、采集）
- [ ] API 健康检查通过

## 📝 Git 提交步骤

```bash
# 1. 进入项目目录
cd /data/cmdb

# 2. 查看变更
git status
git diff

# 3. 添加文件
git add .

# 4. 再次检查
git status

# 5. 提交
git commit -m "feat: 初始化 CMDB 项目

- 添加主机管理功能（CRUD）
- 实现 SSH 自动采集
- 添加实时状态检测
- 用户认证系统
- 批量操作支持
- 定时任务检测

技术栈：Vue 3 + Flask + MySQL"

# 6. 查看提交历史
git log --oneline
```

## 🎯 推荐的首次提交结构

```
/data/cmdb/
├── .gitignore              ✅ 提交
├── README.md               ✅ 提交
├── QUICKSTART.md           ✅ 提交
├── API.md                  ✅ 提交
├── CHANGELOG.md            ✅ 提交
├── SECURITY.md             ✅ 提交
├── STATUS_CHECK.md         ✅ 提交
├── CRON_SETUP.md           ✅ 提交
├── deploy.sh               ✅ 提交
├── Dockerfile              ✅ 提交
├── docker-compose.yml      ✅ 提交
├── nginx.conf              ✅ 提交
├── app/
│   ├── .gitignore          ✅ 提交
│   ├── requirements.txt    ✅ 提交
│   ├── app.py              ✅ 提交
│   ├── auth.py             ✅ 提交
│   ├── crypto_utils.py     ✅ 提交
│   ├── host_collector.py   ✅ 提交
│   ├── host_status_checker.py  ✅ 提交
│   ├── scheduled_status_check.py  ✅ 提交
│   └── start_flask.sh      ✅ 提交
│   ├── .encryption_key     ❌ 不提交
│   └── *.log               ❌ 不提交
├── vue-src/
│   ├── package.json        ✅ 提交
│   ├── vite.config.js      ✅ 提交
│   ├── src/                ✅ 提交
│   └── node_modules/       ❌ 不提交
├── static/                 ⚠️ 可选（构建产物）
└── logs/                   ❌ 不提交
```

## ⚠️ 注意事项

1. **加密密钥**：`.encryption_key` 文件包含敏感加密密钥，绝对不要提交到 Git
2. **日志文件**：日志可能包含敏感信息，不要提交
3. **node_modules**：前端依赖通过 `package.json` 恢复，不要提交
4. **构建产物**：`static/` 目录可以选择提交或不提交（推荐不提交，通过 CI/CD 构建）

## 🔐 密钥管理建议

如果多人协作，建议使用以下方式共享密钥：

1. **密码管理器**：通过 1Password、LastPass 等共享
2. **加密传输**：通过加密邮件或安全渠道传输
3. **环境部署**：在新环境重新生成密钥

```bash
# 生成新密钥（首次启动时会自动生成）
python3.9 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())" > .encryption_key
chmod 600 .encryption_key
```

---

**检查完成后，确认无误再提交！** ✅
