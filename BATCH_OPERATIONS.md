# CMDB 批量操作功能使用说明

## 功能概述

批量操作功能支持批量导入主机后，设置统一的 SSH 配置并进行批量采集，适用于大批量主机初始化和信息采集场景。

## 使用场景

### 场景 1：批量导入 + 配置 SSH + 批量采集（推荐）

适用于新机房上线、大批量主机初始化。

**操作步骤：**

1. 准备 CSV 文件，包含必需列：
   ```csv
   Hostname,IP Address,OS,CPU Cores,Memory GB,Disk GB,Status,Environment,Location,Owner
   server01,192.168.1.10,CentOS 7,4,8,100,online,production,北京 DC1,张三
   server02,192.168.1.11,CentOS 7,4,8,100,online,production,北京 DC1,张三
   server03,192.168.1.12,CentOS 7,8,16,200,online,production,北京 DC1,张三
   ```

2. 点击「📥 导入」按钮

3. 选择 CSV 文件

4. **（可选但推荐）** 展开 SSH 配置区域，填写：
   - SSH 端口：`22`
   - SSH 用户：`root`
   - SSH 密码：`统一密码`
   - ✅ 勾选「保存 SSH 凭证到数据库」

5. 点击「导入」

6. 导入成功后，系统已自动为所有主机配置 SSH

7. 勾选所有导入的主机（或按需选择）

8. 点击「📊 批量采集」

9. 等待采集完成，查看结果

### 场景 2：已导入主机，批量配置 SSH 后采集

适用于之前导入但未配置 SSH 的主机。

**操作步骤：**

1. 勾选需要配置的主机

2. 点击「⚙️ 批量设置 SSH」

3. 填写统一的 SSH 配置：
   - SSH 端口
   - SSH 用户
   - SSH 密码（或密钥路径）

4. 点击「💾 保存配置」

5. 点击「📊 批量采集」

### 场景 3：直接批量采集（已配置 SSH 的主机）

适用于 SSH 配置已存在的主机。

**操作步骤：**

1. 勾选需要采集的主机

2. 点击「📊 批量采集」

3. 确认操作

4. 等待采集完成

## 批量操作工具栏

选择主机后，会显示批量操作工具栏：

```
已选择 3 项  [⚙️ 批量设置 SSH] [📊 批量采集] [批量修改] [批量删除]
```

### 按钮说明

| 按钮 | 功能 | 说明 |
|------|------|------|
| ⚙️ 批量设置 SSH | 为选中的主机设置统一的 SSH 配置 | 需要密码或密钥 |
| 📊 批量采集 | 对选中的主机进行批量采集 | 需要已配置 SSH |
| 批量修改 | 批量修改状态/环境 | 已有功能 |
| 批量删除 | 批量删除选中的主机 | 已有功能 |

## API 接口

### 1. 批量设置 SSH 配置

**请求：**
```http
POST /api/hosts/batch-set-ssh
Content-Type: application/json

{
  "ids": [1, 2, 3],
  "ssh_port": 22,
  "ssh_user": "root",
  "ssh_password": "password123",
  "ssh_key_path": "/root/.ssh/id_rsa"
}
```

**响应：**
```json
{
  "success": true,
  "message": "已为 3 台主机设置 SSH 配置",
  "updated": 3
}
```

### 2. 批量采集

**请求：**
```http
POST /api/hosts/batch-collect
Content-Type: application/json

{
  "ids": [1, 2, 3]
}
```

**响应：**
```json
{
  "success": true,
  "message": "批量采集完成：成功 2 台，失败 1 台",
  "results": {
    "success": 2,
    "failed": 1,
    "details": [
      {
        "id": 1,
        "hostname": "server01",
        "success": true,
        "message": "采集成功：2 个网卡，3 个磁盘"
      },
      {
        "id": 2,
        "hostname": "server02",
        "success": true,
        "message": "采集成功：2 个网卡，3 个磁盘"
      },
      {
        "id": 3,
        "hostname": "server03",
        "success": false,
        "message": "连接失败：Unable to connect to port 22"
      }
    ]
  }
}
```

### 3. 导入（带 SSH 配置）

**请求：**
```http
POST /api/hosts/import
Content-Type: multipart/form-data

file: (CSV file)
ssh_port: 22
ssh_user: root
ssh_password: password123
ssh_key_path: 
save_credentials: true
```

**响应：**
```json
{
  "success": true,
  "imported": 10,
  "message": "Imported 10 hosts",
  "host_ids": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
}
```

## 批量采集进度

批量采集是**同步执行**的，采集时间取决于：
- 主机数量
- 网络延迟
- 每台主机的响应速度

**估算时间：**
- 每台主机约 3-10 秒
- 10 台主机约 30-100 秒
- 100 台主机约 5-15 分钟

**建议：**
- 大批量采集（>50 台）建议在业务低峰期进行
- 可以分批次采集（每次 20-50 台）

## 错误处理

### 常见错误及解决方案

| 错误信息 | 原因 | 解决方案 |
|---------|------|---------|
| `未选择主机` | 没有勾选任何主机 | 勾选需要操作的主机 |
| `请提供 SSH 密码或密钥路径` | 未填写 SSH 凭证 | 填写密码或密钥路径 |
| `未配置 SSH 密码或密钥` | 主机未配置 SSH | 先批量设置 SSH |
| `连接失败：Unable to connect to port 22` | SSH 服务未启动或防火墙 | 检查目标主机 SSH 服务 |
| `SSH 认证失败` | 密码/密钥错误 | 检查 SSH 配置信息 |

### 查看批量采集结果

批量采集完成后，会显示：
- ✅ 成功数量
- ❌ 失败数量
- 📋 失败详情（最多显示 5 条）

**失败详情示例：**
```
✅ 批量采集完成：成功 8 台，失败 2 台

失败详情：
• server05: 连接失败：Unable to connect to port 22
• server08: SSH 认证失败，请检查用户名和密码/密钥
```

## 安全说明

- SSH 密码使用 Fernet 对称加密存储
- 加密密钥保存在 `/data/cmdb/app/.encryption_key`（权限 600）
- API 返回数据中不包含密码字段
- 批量操作需要登录认证

## 最佳实践

### 1. 标准化命名
```csv
Hostname,IP Address,Environment,Location
web-prod-bj-01,192.168.1.10,production,北京 DC1
web-prod-bj-02,192.168.1.11,production,北京 DC1
db-prod-bj-01,192.168.1.20,production,北京 DC1
```

### 2. 分组采集
按环境或位置分组采集：
- 先采集开发环境（风险低）
- 再采集预发布环境
- 最后采集生产环境

### 3. 定期采集
设置定时任务，定期更新主机信息：
```bash
# 使用 curl 调用批量采集 API
curl -X POST http://localhost:5000/api/hosts/batch-collect \
  -H "Content-Type: application/json" \
  -H "Cookie: session=YOUR_SESSION" \
  -d '{"ids": [1,2,3,4,5]}'
```

### 4. 验证采集结果
采集完成后，检查：
- 主机名是否正确
- IP 地址是否更新
- 网卡信息是否完整
- 磁盘信息是否准确

## 更新历史

### 2026-03-30
- ✅ 新增批量设置 SSH 配置功能
- ✅ 新增批量采集功能
- ✅ 导入支持同时配置 SSH
- ✅ 批量操作工具栏优化
- ✅ 采集结果详细反馈
