# CMDB 定时任务配置

## 主机状态定时检测

### 方案一：使用系统 cron（推荐）

编辑 crontab：
```bash
crontab -e
```

添加以下任务（每 5 分钟检测一次）：
```cron
*/5 * * * * /usr/local/bin/python3.9 /data/cmdb/app/scheduled_status_check.py >> /data/cmdb/logs/status_check.log 2>&1
```

### 可选的检测频率

```cron
# 每 1 分钟检测一次（适合关键业务环境）
* * * * * /usr/local/bin/python3.9 /data/cmdb/app/scheduled_status_check.py >> /data/cmdb/logs/status_check.log 2>&1

# 每 5 分钟检测一次（推荐）
*/5 * * * * /usr/local/bin/python3.9 /data/cmdb/app/scheduled_status_check.py >> /data/cmdb/logs/status_check.log 2>&1

# 每 10 分钟检测一次
*/10 * * * * /usr/local/bin/python3.9 /data/cmdb/app/scheduled_status_check.py >> /data/cmdb/logs/status_check.log 2>&1

# 每 30 分钟检测一次
*/30 * * * * /usr/local/bin/python3.9 /data/cmdb/app/scheduled_status_check.py >> /data/cmdb/logs/status_check.log 2>&1

# 每小时检测一次
0 * * * * /usr/local/bin/python3.9 /data/cmdb/app/scheduled_status_check.py >> /data/cmdb/logs/status_check.log 2>&1
```

### 查看 cron 任务
```bash
crontab -l
```

### 查看执行日志
```bash
# 实时查看日志
tail -f /data/cmdb/logs/status_check.log

# 查看最近的错误
grep ERROR /data/cmdb/logs/status_check.log | tail -20

# 查看离线告警
grep "OFFLINE\|离线" /data/cmdb/logs/status_check.log | tail -20
```

### 删除 cron 任务
```bash
crontab -e
# 删除对应的行，保存退出
```

---

## 方案二：使用 OpenClaw cron（如果可用）

如果 OpenClaw 配置了 cron 支持，可以通过 API 或配置添加定时任务。

---

## 日志轮转（可选）

防止日志文件过大，建议配置日志轮转：

创建 `/etc/logrotate.d/cmdb-status-check`:
```
/data/cmdb/logs/status_check.log {
    daily
    rotate 7
    compress
    delaycompress
    missingok
    notifempty
    create 0644 root root
}
```

---

## 告警通知（扩展）

可以在 `scheduled_status_check.py` 中添加告警逻辑：

### 邮件告警
```python
import smtplib
from email.mime.text import MIMEText

def send_email_alert(offline_hosts):
    msg = MIMEText(f"发现 {len(offline_hosts)} 台主机离线:\n" + 
                   "\n".join([f"- {h['hostname']}" for h in offline_hosts]))
    msg['Subject'] = 'CMDB 主机离线告警'
    msg['From'] = 'cmdb@example.com'
    msg['To'] = 'admin@example.com'
    
    s = smtplib.SMTP('smtp.example.com')
    s.send_message(msg)
    s.quit()
```

### 钉钉/企业微信 webhook
```python
import requests

def send_webhook_alert(offline_hosts):
    webhook = 'https://oapi.dingtalk.com/robot/send?access_token=YOUR_TOKEN'
    data = {
        "msgtype": "text",
        "text": {
            "content": f"⚠️ CMDB 告警：发现 {len(offline_hosts)} 台主机离线\n" +
                       "\n".join([f"- {h['hostname']} ({h['ip']})" for h in offline_hosts])
        }
    }
    requests.post(webhook, json=data)
```

---

## 最佳实践

1. **检测频率**：
   - 生产环境：5-10 分钟
   - 测试环境：30 分钟 -1 小时
   - 关键业务：1-5 分钟

2. **监控日志**：
   - 配置日志告警（如连续检测失败）
   - 定期检查日志文件大小

3. **资源考虑**：
   - 大量主机时，考虑分批次检测
   - 避免在业务高峰期检测

4. **SSH 凭证管理**：
   - 确保加密密钥文件权限正确（600）
   - 定期轮换密码
