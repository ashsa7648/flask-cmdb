# 主机状态检测功能说明

## 功能概述

重新设计了主机状态显示逻辑，从原来的静态数据库字段改为**实时检测**机制。

## 实现方案

### 后端新增模块

#### 1. `host_status_checker.py` - 状态检测器
- 支持 **SSH 连接检测**（优先）和 **Ping 检测**（备选）
- 自动检测策略：
  - 如果配置了 SSH 凭证，优先尝试 SSH 连接
  - SSH 失败或无凭证时，使用 ping 检测
  - 返回详细的检测结果和使用的检测方法

#### 2. 新增 API 接口

##### 单台主机状态检测
```
POST /api/hosts/<id>/check-status
Body: {
  "method": "auto",      // auto | ping | ssh
  "update_db": true      // 是否更新数据库
}
```

##### 批量主机状态检测
```
POST /api/hosts/batch-check-status
Body: {
  "ids": [1, 2, 3],
  "method": "auto",
  "update_db": true
}
```

返回示例：
```json
{
  "success": true,
  "message": "检测完成：在线 2 台，离线 1 台",
  "results": {
    "online": 2,
    "offline": 1,
    "details": [
      {
        "id": 1,
        "hostname": "server-01",
        "ip_address": "192.168.1.10",
        "status": "online",
        "message": "主机在线 (SSH 连接成功)",
        "method": "ssh"
      }
    ]
  }
}
```

### 前端新增功能

#### 1. 主机卡片/表格视图
- 每台主机增加 **"🔄 刷新状态"** 按钮
- 点击后实时检测该主机状态
- 显示检测结果（在线/离线 + 检测方法）
- 自动更新列表中的状态显示

#### 2. 批量操作
- 批量操作栏增加 **"🔄 批量刷新状态"** 按钮
- 选中多台主机后批量检测
- 显示统计结果（在线 X 台，离线 Y 台）

#### 3. 主机详情页
- 详情页面增加 **"🔄 刷新状态"** 按钮
- 与数据采集按钮并列
- 实时更新详情页状态显示

## 使用方法

### 场景 1：单台主机状态确认
1. 在主机列表中找到目标主机
2. 点击 **"🔄 刷新状态"** 按钮
3. 等待检测结果（约 3-5 秒）
4. 系统自动更新该主机的状态字段

### 场景 2：批量状态刷新
1. 勾选需要检测的多台主机
2. 点击批量操作栏的 **"🔄 批量刷新状态"**
3. 等待批量检测完成
4. 查看所有主机的最新状态

### 场景 3：查看主机详情时
1. 点击主机卡片或表格中的主机名，打开详情页
2. 在详情页顶部点击 **"🔄 刷新状态"**
3. 状态立即更新

## 检测逻辑

### 自动模式（推荐）
```
1. 检查是否配置了 SSH 凭证（密码或密钥）
2. 如果有 → 尝试 SSH 连接
   - 成功 → 返回 "在线 (SSH)"
   - 失败 → 继续 ping 检测
3. 执行 ping 检测
   - 通 → 返回 "在线 (ping)"
   - 不通 → 返回 "离线"
```

### 强制模式
- **SSH 模式**：仅使用 SSH 检测，不 fallback 到 ping
- **Ping 模式**：仅使用 ping 检测

## 状态说明

| 状态值 | 显示文本 | 说明 |
|--------|----------|------|
| `online` | 🟢 运行中 | 主机可连接（SSH 或 ping 通） |
| `offline` | 🔴 已离线 | 主机不可连接 |
| `maintenance` | 🟡 维护中 | 手动设置的维护状态（不会被自动检测覆盖） |

## 注意事项

1. **检测超时**：单次检测超时时间为 5 秒，避免长时间等待
2. **并发检测**：批量检测时串行执行，避免网络拥塞
3. **状态更新**：检测成功后自动更新数据库中的 `status` 和 `last_collected_at` 字段
4. **SSH 凭证**：建议为重要主机配置 SSH 凭证，可获得更准确的状态信息

## API 测试示例

```bash
# 测试单台主机状态
curl -X POST http://192.168.101.132:5000/api/hosts/1/check-status \
  -H "Content-Type: application/json" \
  -H "Cookie: cmdb_session=YOUR_SESSION_TOKEN" \
  -d '{"method": "auto", "update_db": true}'

# 批量检测
curl -X POST http://192.168.101.132:5000/api/hosts/batch-check-status \
  -H "Content-Type: application/json" \
  -H "Cookie: cmdb_session=YOUR_SESSION_TOKEN" \
  -d '{"ids": [1, 2, 3], "method": "auto"}'
```

## 自动检测功能

### 前端自动刷新（页面打开时）

1. 在工具栏右侧勾选 **"🔄 自动刷新"**
2. 选择检测间隔（30 秒 / 1 分钟 / 2 分钟 / 5 分钟）
3. 页面会自动定时检测所有主机状态
4. 设置会保存到浏览器本地存储，下次打开自动恢复

**适用场景**：
- 实时监控大屏
- 运维值班时打开页面
- 临时需要频繁查看状态

### 后端定时任务（24 小时运行）✅

已配置系统 cron 任务，每 5 分钟自动检测一次：

```cron
*/5 * * * * /usr/local/bin/python3.9 /data/cmdb/app/scheduled_status_check.py >> /data/cmdb/logs/status_check.log 2>&1
```

**查看日志**：
```bash
tail -f /data/cmdb/logs/status_check.log
```

**修改检测频率**：
```bash
crontab -e
# 修改 */5 为其他值
```

**适用场景**：
- 保持数据库状态始终最新
- 无需打开页面即可自动更新
- 推荐配置

## 后续优化建议

1. **状态历史**：记录主机状态变化历史，生成可用性报告
2. **告警通知**：主机离线时发送告警（邮件/钉钉/企业微信）- 可在 `scheduled_status_check.py` 中扩展
3. **并发优化**：批量检测时使用线程池并发检测，提高速度
