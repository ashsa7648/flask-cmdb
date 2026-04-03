# Ansible CMDB 动态 Inventory 使用指南

## 📋 概述

该脚本从 CMDB 数据库实时获取主机信息，生成 Ansible 动态 inventory，实现：
- 自动发现在线主机
- 按环境分组（production/development等）
- 按状态分组（online/offline）
- 按位置分组
- 自动注入主机变量

## 📁 文件结构

```
/data/cmdb/ansible/
├── cmdb_inventory.py    # 动态 inventory 脚本
├── ansible.cfg          # Ansible 配置
├── playbooks/           # 示例 Playbook
│   └── deploy.yml
└── README.md            # 本文档
```

## 🔧 前置要求

### 1. Python 依赖
```bash
pip3 install pymysql
```

### 2. 数据库配置
编辑 `cmdb_inventory.py` 中的 `DB_CONFIG`:
```python
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'YOUR_PASSWORD',  # 修改密码
    'database': 'cmdb',
    'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor
}
```

### 3. SSH 免密
确保 Ansible 控制节点可以 SSH 免密登录所有目标主机：
```bash
ssh-copy-id root@<target-host>
```

## 🚀 使用方法

### 测试 Inventory
```bash
# 列出所有主机
python3 /data/cmdb/ansible/cmdb_inventory.py --list

# 查看特定主机变量
python3 /data/cmdb/ansible/cmdb_inventory.py --host web-server-01
```

### 在 Ansible 中使用

#### 方式 1: 命令行指定
```bash
ansible -i /data/cmdb/ansible/cmdb_inventory.py all -m ping
```

#### 方式 2: 配置文件指定
编辑 `ansible.cfg`:
```ini
[defaults]
inventory = /data/cmdb/ansible/cmdb_inventory.py
```

然后直接使用:
```bash
ansible all -m ping
```

#### 方式 3: Playbook 中指定
```yaml
# deploy.yml
- hosts: production
  become: yes
  tasks:
    - name: Ping all production hosts
      ping:
```

```bash
ansible-playbook -i /data/cmdb/ansible/cmdb_inventory.py playbooks/deploy.yml
```

## 📊 主机组说明

脚本自动生成以下主机组：

| 主机组 | 说明 |
|--------|------|
| `all` | 所有主机 |
| `production` | 生产环境主机 |
| `development` | 开发环境主机 |
| `online` | 在线主机 |
| `offline` | 离线主机 |
| `location_机房_A` | 按位置分组（自动根据 location 字段生成） |

## 🔑 主机变量

每个主机自动注入以下变量：

| 变量名 | 说明 |
|--------|------|
| `ansible_host` | 主机 IP 地址 |
| `ansible_user` | SSH 用户（默认 root） |
| `ansible_ssh_private_key_file` | SSH 私钥路径 |
| `cmdb_id` | CMDB 主机 ID |
| `cmdb_hostname` | 主机名 |
| `cmdb_os` | 操作系统 |
| `cmdb_cpu_cores` | CPU 核心数 |
| `cmdb_memory_gb` | 内存 (GB) |
| `cmdb_disk_gb` | 磁盘 (GB) |
| `cmdb_status` | 状态 |
| `cmdb_environment` | 环境 |
| `cmdb_location` | 位置 |
| `cmdb_owner` | 负责人 |
| `cmdb_networks` | 网卡信息（字典：`{device: ip}`） |
| `cmdb_disks` | 磁盘列表（数组，包含 device_name/mount_point/total_gb/used_gb/free_gb/usage_percent） |

## 📝 示例 Playbook

### 示例 1: 基础部署
```yaml
# playbooks/deploy.yml
- name: Deploy to Production
  hosts: production
  become: yes
  gather_facts: yes
  
  tasks:
    - name: Print host info from CMDB
      debug:
        msg: |
          Host: {{ cmdb_hostname }}
          OS: {{ cmdb_os }}
          CPU: {{ cmdb_cpu_cores }} cores
          Memory: {{ cmdb_memory_gb }} GB
          Owner: {{ cmdb_owner }}
    
    - name: Install Nginx
      yum:
        name: nginx
        state: present
```

### 示例 2: 根据配置差异化部署
```yaml
# playbooks/smart_deploy.yml
- name: Smart Deploy based on CMDB data
  hosts: online
  become: yes
  
  tasks:
    - name: Deploy to high-memory hosts
      when: cmdb_memory_gb >= 32
      debug:
        msg: "Deploying heavy workload to {{ cmdb_hostname }}"
    
    - name: Deploy to low-memory hosts
      when: cmdb_memory_gb < 32
      debug:
        msg: "Deploying light workload to {{ cmdb_hostname }}"
```

### 示例 3: 按环境配置
```yaml
# playbooks/env_config.yml
- name: Configure by environment
  hosts: all
  become: yes
  
  vars:
    production:
      nginx_worker_processes: 8
      log_level: warn
    development:
      nginx_worker_processes: 2
      log_level: debug
  
  tasks:
    - name: Set environment-specific config
      set_fact:
        env_config: "{{ lookup('vars', cmdb_environment) }}"
    
    - name: Apply config
      debug:
        msg: "Config for {{ cmdb_environment }}: {{ env_config }}"
```

## 🔄 自动化工作流

### 结合 CMDB 变更
1. 在 CMDB 中添加/修改主机
2. 运行 Ansible 时自动获取最新配置
3. 配置下发到对应主机

### 示例：新主机自动配置
```bash
# 1. 在 CMDB 中添加新主机（通过 API 或前端）
curl -X POST http://192.168.101.132:5000/api/hosts \
  -H "Content-Type: application/json" \
  -d '{"hostname":"new-server-01","ip_address":"192.168.1.100",...}'

# 2. 立即对新主机运行配置
ansible -i /data/cmdb/ansible/cmdb_inventory.py new-server-01 -m ping
ansible-playbook -i /data/cmdb/ansible/cmdb_inventory.py playbooks/bootstrap.yml
```

## ⚠️ 注意事项

1. **数据库密码安全**: 建议将密码移至环境变量或 Ansible Vault
2. **缓存**: 频繁调用时可添加缓存机制减少数据库查询
3. **错误处理**: 数据库不可用时脚本会返回错误 JSON
4. **SSH 密钥**: 确保私钥路径正确且有权限

## 🔐 安全建议

### 使用环境变量
```python
import os
DB_CONFIG = {
    'host': os.getenv('CMDB_DB_HOST', 'localhost'),
    'user': os.getenv('CMDB_DB_USER', 'root'),
    'password': os.getenv('CMDB_DB_PASSWORD', ''),
    'database': os.getenv('CMDB_DB_NAME', 'cmdb'),
    ...
}
```

### 使用 Ansible Vault
```bash
# 加密敏感信息
ansible-vault encrypt secrets.yml
```

---

_最后更新：2026-03-20_
