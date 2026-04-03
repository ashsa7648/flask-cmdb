#!/usr/local/bin/python3.9
# -*- coding: utf-8 -*-
"""
CMDB Ansible Dynamic Inventory Script
从 MySQL 数据库实时获取主机信息，生成 Ansible inventory
"""

import argparse
import json
import pymysql
import sys

# 数据库配置
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'cmdb',
    'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor
}

def get_db_connection():
    """获取数据库连接"""
    return pymysql.connect(**DB_CONFIG)

def get_hosts():
    """从数据库获取所有主机"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 获取所有主机及网卡、磁盘信息
    cursor.execute("""
        SELECT 
            h.id, h.hostname, h.ip_address, h.os, h.cpu_cores, 
            h.memory_gb, h.disk_gb, h.status, h.environment, 
            h.location, h.owner, h.created_at,
            GROUP_CONCAT(DISTINCT CONCAT(n.device_name, ':', n.ip_address) SEPARATOR ',') as networks,
            GROUP_CONCAT(DISTINCT CONCAT(d.device_name, ':', d.mount_point, ':', d.total_gb, ':', d.used_gb, ':', d.free_gb, ':', d.usage_percent) SEPARATOR ';') as disks
        FROM hosts h
        LEFT JOIN host_networks n ON h.id = n.host_id
        LEFT JOIN host_disks d ON h.id = d.host_id
        WHERE h.status = 'online'
        GROUP BY h.id
        ORDER BY h.environment, h.hostname
    """)
    
    hosts = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return hosts

def build_inventory():
    """构建 Ansible inventory"""
    hosts = get_hosts()
    
    # 按环境分组
    inventory = {
        "_meta": {
            "hostvars": {}
        },
        "all": {
            "children": []
        }
    }
    
    # 收集所有环境
    environments = set()
    status_groups = {'online': [], 'offline': []}
    
    for host in hosts:
        env = host['environment'] or 'default'
        environments.add(env)
        
        # 主机变量
        host_vars = {
            "ansible_host": host['ip_address'],
            "ansible_user": "root",
            "ansible_ssh_private_key_file": "~/.ssh/id_rsa",
            "cmdb_id": host['id'],
            "cmdb_hostname": host['hostname'],
            "cmdb_os": host['os'] or "",
            "cmdb_cpu_cores": host['cpu_cores'] or 0,
            "cmdb_memory_gb": float(host['memory_gb']) if host['memory_gb'] else 0,
            "cmdb_disk_gb": float(host['disk_gb']) if host['disk_gb'] else 0,
            "cmdb_status": host['status'],
            "cmdb_environment": env,
            "cmdb_location": host['location'] or "",
            "cmdb_owner": host['owner'] or "",
        }
        
        # 解析网卡信息
        if host['networks']:
            networks = {}
            for net in host['networks'].split(','):
                if ':' in net:
                    dev, ip = net.split(':', 1)
                    networks[dev] = ip
            host_vars["cmdb_networks"] = networks
        
        # 解析磁盘信息
        if host['disks']:
            disks = []
            for disk_str in host['disks'].split(';'):
                if disk_str.count(':') >= 5:
                    parts = disk_str.split(':')
                    disk_info = {
                        'device_name': parts[0],
                        'mount_point': parts[1],
                        'total_gb': float(parts[2]) if parts[2] else 0,
                        'used_gb': float(parts[3]) if parts[3] else 0,
                        'free_gb': float(parts[4]) if parts[4] else 0,
                        'usage_percent': float(parts[5]) if len(parts) > 5 and parts[5] else 0
                    }
                    disks.append(disk_info)
            host_vars["cmdb_disks"] = disks
        
        # 添加到环境组
        if env not in inventory:
            inventory[env] = {
                "hosts": [],
                "vars": {
                    "env_name": env
                }
            }
            inventory["all"]["children"].append(env)
        
        inventory[env]["hosts"].append(host['hostname'])
        inventory["_meta"]["hostvars"][host['hostname']] = host_vars
        
        # 按状态分组
        if host['status'] == 'online':
            status_groups['online'].append(host['hostname'])
        else:
            status_groups['offline'].append(host['hostname'])
    
    # 添加状态分组
    inventory["online"] = {
        "hosts": status_groups['online'],
        "vars": {"status": "online"}
    }
    inventory["offline"] = {
        "hosts": status_groups['offline'],
        "vars": {"status": "offline"}
    }
    inventory["all"]["children"].extend(["online", "offline"])
    
    # 添加按位置分组
    locations = {}
    for hostname, vars in inventory["_meta"]["hostvars"].items():
        loc = vars.get("cmdb_location", "unknown") or "unknown"
        if loc not in locations:
            locations[loc] = []
        locations[loc].append(hostname)
    
    for loc, hostnames in locations.items():
        safe_loc = loc.replace(" ", "_").replace("/", "_")
        inventory[f"location_{safe_loc}"] = {
            "hosts": hostnames,
            "vars": {"location": loc}
        }
        inventory["all"]["children"].append(f"location_{safe_loc}")
    
    return inventory

def get_host_vars(hostname):
    """获取单个主机的变量"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 获取主机及网卡、磁盘信息
    cursor.execute("""
        SELECT 
            h.id, h.hostname, h.ip_address, h.os, h.cpu_cores, 
            h.memory_gb, h.disk_gb, h.status, h.environment, 
            h.location, h.owner, h.created_at,
            GROUP_CONCAT(DISTINCT CONCAT(n.device_name, ':', n.ip_address) SEPARATOR ',') as networks,
            GROUP_CONCAT(DISTINCT CONCAT(d.device_name, ':', d.mount_point, ':', d.total_gb, ':', d.used_gb, ':', d.free_gb, ':', d.usage_percent) SEPARATOR ';') as disks
        FROM hosts h
        LEFT JOIN host_networks n ON h.id = n.host_id
        LEFT JOIN host_disks d ON h.id = d.host_id
        WHERE h.hostname = %s
        GROUP BY h.id
    """, (hostname,))
    
    host = cursor.fetchone()
    cursor.close()
    conn.close()
    
    if not host:
        return {}
    
    host_vars = {
        "ansible_host": host['ip_address'],
        "ansible_user": "root",
        "ansible_ssh_private_key_file": "~/.ssh/id_rsa",
        "cmdb_id": host['id'],
        "cmdb_hostname": host['hostname'],
        "cmdb_os": host['os'] or "",
        "cmdb_cpu_cores": host['cpu_cores'] or 0,
        "cmdb_memory_gb": float(host['memory_gb']) if host['memory_gb'] else 0,
        "cmdb_disk_gb": float(host['disk_gb']) if host['disk_gb'] else 0,
        "cmdb_status": host['status'],
        "cmdb_environment": host['environment'] or "default",
        "cmdb_location": host['location'] or "",
        "cmdb_owner": host['owner'] or "",
    }
    
    # 解析网卡信息
    if host['networks']:
        networks = {}
        for net in host['networks'].split(','):
            if ':' in net:
                dev, ip = net.split(':', 1)
                networks[dev] = ip
        host_vars["cmdb_networks"] = networks
    
    # 解析磁盘信息
    if host['disks']:
        disks = []
        for disk_str in host['disks'].split(';'):
            if disk_str.count(':') >= 5:
                parts = disk_str.split(':')
                disk_info = {
                    'device_name': parts[0],
                    'mount_point': parts[1],
                    'total_gb': float(parts[2]) if parts[2] else 0,
                    'used_gb': float(parts[3]) if parts[3] else 0,
                    'free_gb': float(parts[4]) if parts[4] else 0,
                    'usage_percent': float(parts[5]) if len(parts) > 5 and parts[5] else 0
                }
                disks.append(disk_info)
        host_vars["cmdb_disks"] = disks
    
    return host_vars

def main():
    parser = argparse.ArgumentParser(description='CMDB Ansible Dynamic Inventory')
    parser.add_argument('--list', action='store_true', help='List all hosts')
    parser.add_argument('--host', type=str, help='Get variables for specific host')
    args = parser.parse_args()
    
    try:
        if args.list:
            inventory = build_inventory()
            print(json.dumps(inventory, indent=2, ensure_ascii=False))
        elif args.host:
            host_vars = get_host_vars(args.host)
            print(json.dumps(host_vars, indent=2, ensure_ascii=False))
        else:
            # 默认行为：列出所有
            inventory = build_inventory()
            print(json.dumps(inventory, indent=2, ensure_ascii=False))
    except pymysql.Error as e:
        print(json.dumps({"_error": f"Database error: {str(e)}"}), file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(json.dumps({"_error": f"Error: {str(e)}"}), file=sys.stderr)
        sys.exit(1)

if __name__ == '__main__':
    main()
