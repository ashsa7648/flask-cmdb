# CMDB 采集功能说明

## 采集内容

点击「采集」按钮后，系统会通过 SSH 连接主机，自动采集以下信息：

### 1. 主机基本信息
- ✅ **主机名** (hostname) - 通过 `hostname` 命令获取
- ✅ **IP 地址** - 通过 `hostname -I` 或 `ip addr` 获取
- ✅ **操作系统** (os) - 通过 `uname -a` 获取
- ✅ **CPU 核心数** - 通过 `nproc` 命令获取
- ✅ **内存大小 (GB)** - 通过 `free -g` 命令获取
- ✅ **磁盘总容量 (GB)** - 通过 `df -G /` 命令获取

### 2. 网卡信息
- ✅ **设备名** (eth0, eth1, etc.)
- ✅ **MAC 地址**
- ✅ **IP 地址**
- ✅ **子网掩码**
- ✅ **网关**
- ✅ **状态** (up/down)
- ✅ **速度** (1000Mbps, etc.)
- ✅ **MTU**

### 3. 磁盘挂载信息
- ✅ **设备名** (/dev/sda1, etc.)
- ✅ **挂载点** (/data, /home, etc.)
- ✅ **磁盘类型** (HDD/SSD/NVMe)
- ✅ **文件系统类型** (ext4, xfs, etc.)
- ✅ **总容量**
- ✅ **已用容量**
- ✅ **使用率**
- ✅ **状态** (normal/warning/full)

## 采集流程

```
用户点击采集
    ↓
前端发送 POST /api/hosts/{id}/collect
    ↓
后端从数据库获取 SSH 配置
    ↓
通过 paramiko 建立 SSH 连接
    ↓
执行远程命令采集信息
    ↓
解析命令输出
    ↓
更新数据库（hosts、host_networks、host_disks 表）
    ↓
返回采集结果
    ↓
前端显示提示并刷新数据
```

## 采集的命令

```bash
# 主机名
hostname

# IP 地址
hostname -I | awk '{print $1}'
# 或
ip -4 addr show | grep -oP '(?<=inet\s)\d+(\.\d+){3}' | grep -v '127.0.0.1' | head -1

# 操作系统
uname -a

# CPU 核心数
nproc

# 内存 (GB)
free -g | awk '/^Mem:/ {print $2}'

# 磁盘总容量 (GB)
df -BG / | awk 'NR==2 {gsub(/G/,"",$2); print $2}'

# 网卡列表
ip -o link show | awk -F': ' '{print $2}' | grep -v lo

# 每个网卡的详细信息
ip addr show {device}
ip -o route show default dev {device}

# 磁盘分区
lsblk -nd -o NAME,TYPE,SIZE | grep disk
df -BG
```

## 数据库更新

采集成功后，会更新以下表：

### hosts 表
- `hostname` - 主机名
- `ip_address` - IP 地址
- `os` - 操作系统
- `cpu_cores` - CPU 核心数
- `memory_gb` - 内存 (GB)
- `disk_gb` - 磁盘总容量 (GB)
- `last_collected_at` - 最后采集时间

### host_networks 表
- 清空旧的网卡记录
- 插入新的网卡记录

### host_disks 表
- 清空旧的磁盘记录
- 插入新的磁盘记录

## 错误处理

### 常见错误及解决方案

| 错误信息 | 原因 | 解决方案 |
|---------|------|---------|
| `连接失败：Unable to connect to port 22` | SSH 服务未启动或防火墙阻止 | 检查 sshd 服务状态，开放 22 端口 |
| `SSH 认证失败` | 用户名/密码/密钥错误 | 检查 SSH 配置信息 |
| `未配置 SSH 密码或密钥` | 主机未配置 SSH 凭证 | 点击「配置 SSH」按钮添加凭证 |
| `密码解密失败` | 加密密钥丢失或损坏 | 检查 `/data/cmdb/app/.encryption_key` 文件 |

### 查看日志

```bash
# 后端日志
tail -50 /data/cmdb/flask.log

# 前端调试
# 按 F12 打开浏览器开发者工具 → Console 标签
```

## 安全说明

- SSH 密码使用 Fernet 对称加密存储
- 加密密钥保存在 `/data/cmdb/app/.encryption_key`（权限 600）
- API 返回数据中不包含密码字段
- 所有采集操作需要登录认证

## 测试采集

```bash
# 1. 测试 SSH 连接
curl -X POST http://192.168.101.132:5000/api/hosts/2/test-connection \
  -H "Content-Type: application/json" \
  -H "Cookie: session=YOUR_SESSION_TOKEN" \
  -d '{"ssh_port":22,"ssh_user":"root","ssh_password":"your_password"}'

# 2. 执行采集
curl -X POST http://192.168.101.132:5000/api/hosts/2/collect \
  -H "Content-Type: application/json" \
  -H "Cookie: session=YOUR_SESSION_TOKEN"

# 3. 查看采集结果
curl http://192.168.101.132:5000/api/hosts/2 \
  -H "Cookie: session=YOUR_SESSION_TOKEN"
```

## 更新历史

### 2026-03-30
- ✅ 添加主机名采集
- ✅ 添加 IP 地址采集
- ✅ 修复前端错误提示显示问题
- ✅ 添加 toast 提示样式
- ✅ 添加采集失败 alert 备用方案

### 2026-03-25
- ✅ 创建 SSH 自动采集功能
- ✅ 支持密码和密钥两种认证方式
