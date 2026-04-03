# CMDB API 接口文档

## 基础信息

- **Base URL**: `http://192.168.101.132:5000/api`
- **Content-Type**: `application/json`

---

## 主机管理

### GET /hosts
获取主机列表（支持分页、筛选、搜索）

**参数**:
- `page` (int): 页码，默认 1
- `per_page` (int): 每页数量，默认 20，最大 100
- `status` (string): 状态筛选 (online/offline/maintenance)
- `environment` (string): 环境筛选 (production/staging/development/test)
- `search` (string): 搜索关键词（主机名/IP/负责人）

**响应**:
```json
{
  "success": true,
  "data": [...],
  "total": 100,
  "page": 1,
  "per_page": 20,
  "total_pages": 5
}
```

### GET /hosts/:id
获取单个主机详情

### POST /hosts
创建新主机

**请求体**:
```json
{
  "hostname": "web-server-01",
  "ip_address": "192.168.1.100",
  "os": "CentOS 7",
  "cpu_cores": 4,
  "memory_gb": 8,
  "disk_gb": 100,
  "status": "online",
  "environment": "production",
  "location": "北京机房",
  "owner": "张三"
}
```

### PUT /hosts/:id
更新主机信息

### DELETE /hosts/:id
删除主机

### POST /hosts/batch-delete
批量删除主机

**请求体**:
```json
{
  "ids": [1, 2, 3]
}
```

### POST /hosts/batch-update
批量更新主机

**请求体**:
```json
{
  "ids": [1, 2, 3],
  "status": "maintenance",
  "environment": "production"
}
```

### GET /hosts/export
导出主机列表为 CSV

### POST /hosts/import
导入 CSV 文件

---

## 🔥 主机信息采集（新增）

### POST /hosts/:id/test-connection
测试 SSH 连接

**请求体**:
```json
{
  "ssh_port": 22,
  "ssh_user": "root",
  "ssh_password": "password123",
  "ssh_key_path": "/root/.ssh/id_rsa"
}
```

**响应**:
```json
{
  "success": true,
  "message": "连接成功"
}
```

### POST /hosts/:id/collect
采集主机信息（自动获取硬件、网卡、磁盘信息）

**请求体**:
```json
{
  "ssh_port": 22,
  "ssh_user": "root",
  "ssh_password": "password123",
  "ssh_key_path": "/root/.ssh/id_rsa",
  "save_credentials": false
}
```

**参数说明**:
- `ssh_port`: SSH 端口，默认 22
- `ssh_user`: SSH 用户名，默认 root
- `ssh_password`: SSH 密码（可选，与 ssh_key_path 二选一）
- `ssh_key_path`: SSH 私钥文件路径（可选）
- `save_credentials`: 是否保存 SSH 凭证到数据库，默认 false

**响应**:
```json
{
  "success": true,
  "message": "采集成功：2 个网卡，3 个磁盘",
  "data": {
    "basic": {
      "os": "Linux web-server-01 3.10.0...",
      "cpu_cores": 4,
      "memory_gb": 7.8,
      "disk_gb": 100.0
    },
    "networks_count": 2,
    "disks_count": 3
  }
}
```

**采集内容**:

1. **基本信息**:
   - 操作系统（uname -a）
   - CPU 核心数（nproc）
   - 内存大小（free -g）
   - 总磁盘空间（df -h）

2. **网卡信息**:
   - 设备名称（eth0, eth1...）
   - MAC 地址
   - IP 地址
   - 子网掩码
   - 默认网关
   - 状态（up/down）
   - 速度（1Gbps, 10Gbps...）
   - MTU

3. **磁盘挂载信息**:
   - 设备名称（/dev/sda1...）
   - 挂载点
   - 磁盘类型（hdd/ssd/nvme）
   - 总容量
   - 已用空间
   - 剩余空间
   - 使用率
   - 文件系统类型
   - 状态（normal/warning/full）

---

## 网卡管理

### GET /hosts/:id/networks
获取主机网卡列表

### POST /hosts/:id/networks
添加网卡

**请求体**:
```json
{
  "device_name": "eth0",
  "mac_address": "00:1a:2b:3c:4d:5e",
  "ip_address": "192.168.1.100",
  "netmask": "255.255.255.0",
  "gateway": "192.168.1.1",
  "status": "up",
  "speed": "1000Mbps",
  "mtu": 1500
}
```

### PUT /networks/:id
更新网卡信息

### DELETE /networks/:id
删除网卡

---

## 磁盘管理

### GET /hosts/:id/disks
获取主机磁盘挂载列表

### POST /hosts/:id/disks
添加磁盘挂载

**请求体**:
```json
{
  "device_name": "/dev/sda1",
  "mount_point": "/data",
  "disk_type": "ssd",
  "total_gb": 500,
  "used_gb": 250,
  "free_gb": 250,
  "usage_percent": 50.0,
  "fs_type": "ext4",
  "status": "normal"
}
```

### PUT /disks/:id
更新磁盘信息

### DELETE /disks/:id
删除磁盘

---

## 统计

### GET /stats
获取统计信息

**响应**:
```json
{
  "success": true,
  "data": {
    "total": 100,
    "by_status": {
      "online": 80,
      "offline": 15,
      "maintenance": 5
    },
    "by_environment": {
      "production": 60,
      "staging": 20,
      "development": 15,
      "test": 5
    }
  }
}
```

---

## 健康检查

### GET /health
健康检查

**响应**:
```json
{
  "status": "healthy",
  "service": "CMDB API"
}
```

---

## 错误响应

所有接口错误时返回统一格式：

```json
{
  "success": false,
  "message": "错误描述信息"
}
```

**常见错误码**:
- 400: 请求参数错误
- 404: 资源不存在
- 500: 服务器内部错误

---

## 使用示例

### 1. 新增主机并自动采集

```bash
# 1. 创建主机（填写基本信息和 SSH 信息）
curl -X POST http://192.168.101.132:5000/api/hosts \
  -H "Content-Type: application/json" \
  -d '{
    "hostname": "new-server-01",
    "ip_address": "192.168.101.150",
    "ssh_port": 22,
    "ssh_user": "root",
    "ssh_password": "password123"
  }'

# 2. 自动采集（使用返回的 host_id）
curl -X POST http://192.168.101.132:5000/api/hosts/10/collect \
  -H "Content-Type: application/json" \
  -d '{
    "ssh_port": 22,
    "ssh_user": "root",
    "ssh_password": "password123",
    "save_credentials": false
  }'
```

### 2. 使用 SSH 密钥采集

```bash
curl -X POST http://192.168.101.132:5000/api/hosts/10/collect \
  -H "Content-Type: application/json" \
  -d '{
    "ssh_user": "root",
    "ssh_key_path": "/root/.ssh/id_rsa"
  }'
```
