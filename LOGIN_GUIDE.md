# CMDB 登录系统使用说明

## 🔐 登录系统

CMDB 系统现已启用用户认证功能，所有 API 操作需要登录后才能访问。

## 📋 默认账户

**管理员账户：**
- 用户名：`admin`
- 密码：`admin123`

⚠️ **首次登录后请立即修改密码！**

## 🚀 快速开始

### 1. 访问登录页面

打开浏览器访问：http://192.168.101.132/login.html

或直接访问：http://192.168.101.132/
（未登录会自动跳转到登录页）

### 2. 登录

输入用户名和密码，点击"登录"按钮。

### 3. Session 保活

- Session 有效期：**1 小时**
- 每次 API 调用会自动续期
- 1 小时无操作后需要重新登录

### 4. 登出

点击右上角的"退出"按钮即可登出。

## 👤 用户管理

### 查看当前用户信息

```bash
curl -s http://localhost:5000/api/auth/me \
  -H "Cookie: cmdb_session=YOUR_SESSION_TOKEN"
```

### 修改密码

```bash
curl -s -X POST http://localhost:5000/api/auth/change-password \
  -H "Content-Type: application/json" \
  -H "Cookie: cmdb_session=YOUR_SESSION_TOKEN" \
  -d '{"old_password":"admin123","new_password":"newpassword123"}'
```

### 查看活跃 Session

```bash
curl -s http://localhost:5000/api/auth/sessions \
  -H "Cookie: cmdb_session=YOUR_SESSION_TOKEN"
```

### 撤销指定 Session

```bash
curl -s -X DELETE http://localhost:5000/api/auth/sessions/SESSION_ID \
  -H "Cookie: cmdb_session=YOUR_SESSION_TOKEN"
```

## 🔧 API 使用

### 登录 API

```bash
curl -s -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'
```

响应：
```json
{
  "success": true,
  "message": "登录成功",
  "user": {
    "id": 1,
    "username": "admin",
    "role": "admin"
  }
}
```

Cookie 中会包含 `cmdb_session` token。

### 登出 API

```bash
curl -s -X POST http://localhost:5000/api/auth/logout \
  -H "Cookie: cmdb_session=YOUR_SESSION_TOKEN"
```

### 受保护的 API

所有业务 API 现在都需要登录：

- `GET /api/hosts` - 获取主机列表
- `POST /api/hosts` - 创建主机
- `PUT /api/hosts/:id` - 更新主机
- `DELETE /api/hosts/:id` - 删除主机
- `GET /api/stats` - 获取统计信息
- `POST /api/hosts/:id/collect` - 采集主机信息
- 等等...

未登录访问会返回：
```json
{
  "success": false,
  "message": "未登录",
  "require_login": true
}
```

## 🛡️ 安全特性

### 密码存储

- 密码使用 SHA-256 加盐哈希存储
- 盐值随机生成，每个用户独立
- 数据库中不存储明文密码

### Session 管理

- Session token 使用加密安全的随机数生成
- Cookie 设置 `HttpOnly`，防止 XSS 攻击
- Cookie 设置 `SameSite=Lax`，防止 CSRF 攻击
- Session 1 小时过期，无活动自动失效

### 数据库表

**users 表：**
```sql
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(64) UNIQUE NOT NULL,
    password_hash VARCHAR(128) NOT NULL,  -- 加盐哈希
    email VARCHAR(128),
    role VARCHAR(20) DEFAULT 'user',
    is_active TINYINT(1) DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login_at DATETIME
);
```

**sessions 表：**
```sql
CREATE TABLE sessions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    token VARCHAR(128) UNIQUE NOT NULL,
    ip_address VARCHAR(45),
    user_agent VARCHAR(255),
    created_at DATETIME,
    expires_at DATETIME NOT NULL,
    last_activity TIMESTAMP,
    is_valid TINYINT(1) DEFAULT 1,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
```

## 📝 创建新用户

### 方法 1：通过 API

```bash
curl -s -X POST http://localhost:5000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"newuser","password":"password123","email":"user@example.com"}'
```

### 方法 2：直接插入数据库

```sql
-- 首先生成密码哈希（Python）
python3.9 -c "from auth import hash_password; print(hash_password('password123'))"

-- 然后插入数据库
INSERT INTO users (username, password_hash, email, role)
VALUES ('newuser', '哈希值', 'user@example.com', 'user');
```

## 🔍 故障排查

### 问题：无法登录，提示"用户名或密码错误"

**检查：**
1. 确认用户名和密码正确（区分大小写）
2. 检查用户是否被禁用：`SELECT is_active FROM users WHERE username='admin'`
3. 查看 Flask 日志：`tail -f /data/cmdb/flask.log`

### 问题：登录后很快被踢出

**原因：** Session 过期

**解决：**
- Session 有效期为 1 小时
- 每次 API 调用会自动续期
- 保持页面活动状态即可

### 问题：忘记管理员密码

**重置密码：**
```sql
-- 1. 生成新密码哈希
python3.9 -c "from auth import hash_password; print(hash_password('newpassword123'))"

-- 2. 更新数据库
UPDATE users SET password_hash = '新生成的哈希值' WHERE username = 'admin';
```

### 问题：所有用户都无法登录

**检查：**
1. 数据库连接是否正常
2. users 表和 sessions 表是否存在
3. Flask 日志是否有错误

**重新初始化认证表：**
```sql
-- 备份现有用户（如果需要）
mysqldump -u root -p cmdb users > users_backup.sql

-- 删除并重建表
DROP TABLE IF EXISTS cmdb.sessions;
DROP TABLE IF EXISTS cmdb.users;

-- 重启 Flask 会自动重建
systemctl restart cmdb-flask
```

## 📊 监控和维护

### 清理过期 Session

管理员可以调用 API 清理：
```bash
curl -s -X POST http://localhost:5000/api/auth/cleanup \
  -H "Cookie: cmdb_session=ADMIN_SESSION_TOKEN"
```

### 查看活跃用户

```sql
SELECT u.username, u.last_login_at, COUNT(s.id) as active_sessions
FROM users u
LEFT JOIN sessions s ON u.id = s.user_id AND s.is_valid = 1
GROUP BY u.id;
```

### 禁用用户

```sql
UPDATE users SET is_active = 0 WHERE username = 'problem_user';
```

### 删除用户

```sql
DELETE FROM users WHERE username = 'user_to_delete';
-- sessions 会级联删除
```

---

**最后更新**: 2026-03-26
