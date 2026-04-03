# CMDB 凭证安全说明

## 🔒 加密方案

SSH 密码现在使用 **Fernet 对称加密**（cryptography 库）进行加密存储。

### 特性

- ✅ 加密密钥与代码分离
- ✅ 密码在数据库中加密存储
- ✅ 只在内存中临时解密
- ✅ 兼容旧数据（base64/明文）
- ✅ 支持密钥轮换

## 📁 密钥管理

### 密钥位置

加密密钥保存在：`/data/cmdb/app/.encryption_key`

权限：`600`（仅所有者可读写）

### 生成新密钥

```bash
cd /data/cmdb/app
python3.9 crypto_utils.py --generate-key
```

### 设置密钥（环境变量方式）

```bash
export CMDB_ENCRYPTION_KEY='your-key-here'
```

或使用密钥文件（推荐）：

```bash
echo 'your-key-here' > /data/cmdb/app/.encryption_key
chmod 600 /data/cmdb/app/.encryption_key
```

## 🚀 启动服务

### 使用启动脚本（推荐）

```bash
/data/cmdb/app/start_flask.sh
```

脚本会自动：
1. 检查密钥文件是否存在
2. 设置正确的文件权限
3. 加载密钥到环境变量
4. 启动 Flask 应用

### 手动启动

```bash
cd /data/cmdb/app
export CMDB_ENCRYPTION_KEY=$(cat .encryption_key)
nohup python3.9 app.py > /data/cmdb/flask.log 2>&1 &
```

## 🔄 迁移旧密码

如果数据库中有旧的明文/base64 密码，运行迁移脚本：

```bash
# 预演模式（不实际更新）
python3.9 migrate_passwords.py --dry-run

# 实际迁移
python3.9 migrate_passwords.py
```

## 🛡️ 安全最佳实践

### 1. 密钥安全

- ✅ 密钥文件权限设置为 `600`
- ✅ 不要将密钥提交到版本控制
- ✅ 定期轮换密钥（见下文）
- ✅ 备份密钥到安全位置（如密码管理器）

### 2. 数据库安全

- ✅ 限制数据库访问权限
- ✅ 使用专用数据库用户
- ✅ 启用数据库审计日志
- ✅ 定期备份数据库

### 3. 网络安全

- ✅ 使用防火墙限制 API 访问
- ✅ 生产环境启用 HTTPS
- ✅ 使用内网访问数据库

## 🔄 密钥轮换流程

当需要更换加密密钥时：

### 步骤 1: 生成新密钥

```bash
python3.9 crypto_utils.py --generate-key
# 保存新密钥到安全位置
```

### 步骤 2: 解密所有密码（使用旧密钥）

```python
# 临时脚本：导出所有密码
import pymysql
from crypto_utils import decrypt_credential

conn = pymysql.connect(host='localhost', user='root', password='', database='cmdb')
cursor = conn.cursor()
cursor.execute("SELECT id, hostname, ssh_password FROM hosts WHERE ssh_password IS NOT NULL")

passwords = {}
for row in cursor.fetchall():
    try:
        passwords[row['id']] = decrypt_credential(row['ssh_password'])
        print(f"{row['hostname']}: {passwords[row['id']]}")
    except:
        print(f"{row['hostname']}: 解密失败")

cursor.close()
conn.close()
```

### 步骤 3: 更换密钥文件

```bash
mv .encryption_key .encryption_key.old
echo 'new-key-here' > .encryption_key
chmod 600 .encryption_key
```

### 步骤 4: 重新加密所有密码

```python
# 临时脚本：使用新密钥重新加密
import pymysql
from crypto_utils import encrypt_credential

# 上面导出的密码字典
PASSWORDS = {1: 'password1', 2: 'password2', ...}

conn = pymysql.connect(host='localhost', user='root', password='', database='cmdb')
cursor = conn.cursor()

for host_id, password in PASSWORDS.items():
    encrypted = encrypt_credential(password)
    cursor.execute("UPDATE hosts SET ssh_password = %s WHERE id = %s", (encrypted, host_id))

conn.commit()
cursor.close()
conn.close()
```

### 步骤 5: 重启服务

```bash
/data/cmdb/app/start_flask.sh
```

## 📊 加密流程示意

```
用户输入密码 → Flask API → encrypt_credential() → Fernet 加密 → 数据库存储
                                                          ↓
                                                    密文存储
                                                          ↓
SSH 连接时 ← HostCollector ← decrypt_credential() ← 读取密文 ← Flask API
     ↓
  内存中解密（临时）
     ↓
  使用后立即释放
```

## ⚠️ 注意事项

1. **密钥丢失 = 数据丢失**：如果加密密钥丢失，所有保存的密码将无法恢复
2. **密钥备份**：务必将密钥备份到安全位置（密码管理器、加密存储等）
3. **密钥轮换**：建议每 6-12 个月轮换一次密钥
4. **访问控制**：限制能够访问密钥文件的人员

## 📝 故障排查

### 问题：启动时提示"未找到加密密钥"

**解决：**
```bash
# 检查密钥文件是否存在
ls -la /data/cmdb/app/.encryption_key

# 如果不存在，重新生成
cd /data/cmdb/app
python3.9 crypto_utils.py --generate-key
```

### 问题：解密失败 "Incorrect padding"

**原因：** 数据库中是旧的 base64 编码密码

**解决：** 运行迁移脚本
```bash
python3.9 migrate_passwords.py
```

### 问题：密码无法解密

**可能原因：**
1. 密钥文件被修改或损坏
2. 使用了错误的密钥

**解决：**
```bash
# 检查密钥是否正确
cat /data/cmdb/app/.encryption_key

# 测试加密解密
python3.9 crypto_utils.py --test
```

---

**最后更新**: 2026-03-26
