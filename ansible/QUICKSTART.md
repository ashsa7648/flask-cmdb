# Ansible 快速入门指南

## ✅ 安装完成

**版本**: Ansible 2.15.13  
**安装路径**: `/usr/local/python3.9/bin/ansible`  
**软链接**: `/usr/local/bin/ansible`

## 🚀 快速测试

### 1. 测试 CMDB 动态 Inventory
```bash
# 列出所有主机
ansible-inventory -i /data/cmdb/ansible/cmdb_inventory.py --list

# 查看特定主机变量
ansible-inventory -i /data/cmdb/ansible/cmdb_inventory.py --host sazhuo-3
```

### 2. Ping 所有主机
```bash
ansible -i /data/cmdb/ansible/cmdb_inventory.py all -m ping
```

### 3. 运行 Playbook
```bash
# 基础配置
ansible-playbook -i /data/cmdb/ansible/cmdb_inventory.py /data/cmdb/ansible/playbooks/bootstrap.yml

# 磁盘监控
ansible-playbook -i /data/cmdb/ansible/cmdb_inventory.py /data/cmdb/ansible/playbooks/disk_monitor.yml
```

## 📁 常用命令

| 命令 | 说明 |
|------|------|
| `ansible all -m ping` | Ping 所有主机 |
| `ansible production -m shell -a "uptime"` | 在生产环境执行命令 |
| `ansible-inventory --graph` | 查看主机组关系图 |
| `ansible-doc -l` | 列出所有模块 |
| `ansible-doc <module>` | 查看模块文档 |

## 🔧 配置文件

Ansible 配置文件位置：`/data/cmdb/ansible/ansible.cfg`

主要配置：
- 默认 inventory: CMDB 动态脚本
- 关闭主机密钥检查
- 启用 pipelining 加速

## 📚 示例

### 执行临时命令
```bash
# 查看所有主机的磁盘使用
ansible -i /data/cmdb/ansible/cmdb_inventory.py all -m shell -a "df -h"

# 查看内存
ansible -i /data/cmdb/ansible/cmdb_inventory.py all -m shell -a "free -h"
```

### 使用 Playbook
```bash
# 部署 Nginx
ansible-playbook -i /data/cmdb/ansible/cmdb_inventory.py /data/cmdb/ansible/playbooks/deploy_nginx.yml

# 磁盘监控
ansible-playbook -i /data/cmdb/ansible/cmdb_inventory.py /data/cmdb/ansible/playbooks/disk_monitor.yml
```

## 🔑 SSH 免密配置

如果 Ping 失败，需要配置 SSH 免密：
```bash
# 生成密钥（如果没有）
ssh-keygen -t rsa -b 4096

# 复制到其他主机
ssh-copy-id root@192.168.101.131
ssh-copy-id root@192.168.101.132
```

---

_最后更新：2026-03-20_
