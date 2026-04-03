#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速配置 SSH 并测试采集
"""

import pymysql
import base64
import requests
import getpass

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'cmdb',
    'charset': 'utf8mb4'
}

BASE_URL = "http://localhost:5000/api"

def get_db_connection():
    return pymysql.connect(**DB_CONFIG)

def update_ssh_config(host_id, ssh_user, ssh_password, ssh_port=22):
    """更新 SSH 配置"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Base64 编码密码
    try:
        encoded_password = base64.b64encode(ssh_password.encode('utf-8')).decode('utf-8')
    except:
        encoded_password = ssh_password
    
    cursor.execute("""
        UPDATE hosts 
        SET ssh_user = %s, 
            ssh_password = %s,
            ssh_port = %s
        WHERE id = %s
    """, (ssh_user, encoded_password, ssh_port, host_id))
    
    conn.commit()
    cursor.close()
    conn.close()

def test_connection(host_id, ssh_user, ssh_password):
    """测试 SSH 连接"""
    res = requests.post(f"{BASE_URL}/hosts/{host_id}/test-connection", json={
        "ssh_user": ssh_user,
        "ssh_password": ssh_password
    })
    return res.json()

def collect_info(host_id, ssh_user, ssh_password):
    """采集信息"""
    res = requests.post(f"{BASE_URL}/hosts/{host_id}/collect", json={
        "ssh_user": ssh_user,
        "ssh_password": ssh_password,
        "save_credentials": True
    })
    return res.json()

def show_disk_info(host_id):
    """显示磁盘信息"""
    res = requests.get(f"{BASE_URL}/hosts/{host_id}/disks")
    result = res.json()
    if result.get('success'):
        disks = result.get('data', [])
        print(f"\n💾 磁盘信息:")
        for disk in disks:
            usage_bar = '█' * int(disk['usage_percent'] / 5) + '░' * (20 - int(disk['usage_percent'] / 5))
            print(f"   {disk['mount_point']:15} [{usage_bar}] {disk['usage_percent']:5.1f}%  ({disk['used_gb']}/{disk['total_gb']}GB)")

def main():
    print("=" * 60)
    print("🔐 CMDB SSH 配置与采集工具")
    print("=" * 60)
    
    # 获取密码
    print("\n请输入 SSH 密码（用于所有主机）:")
    ssh_password = getpass.getpass("密码：")
    
    # 获取主机列表
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, hostname, ip_address FROM hosts")
    hosts = cursor.fetchall()
    cursor.close()
    conn.close()
    
    print(f"\n📋 找到 {len(hosts)} 台主机:")
    for i, host in enumerate(hosts, 1):
        print(f"   {i}. {host[1]} ({host[2]})")
    
    print("\n请选择操作:")
    print("   1. 配置所有主机并采集")
    print("   2. 配置单台主机并采集")
    print("   3. 仅测试连接")
    
    choice = input("\n选择 (1/2/3): ").strip()
    
    if choice == '1':
        # 配置所有主机
        for host in hosts:
            host_id, hostname, ip = host
            print(f"\n{'='*60}")
            print(f"📍 主机：{hostname} ({ip})")
            print(f"{'='*60}")
            
            # 更新配置
            print("   1️⃣  保存 SSH 配置...")
            update_ssh_config(host_id, 'root', ssh_password)
            
            # 测试连接
            print("   2️⃣  测试 SSH 连接...")
            result = test_connection(host_id, 'root', ssh_password)
            if result.get('success'):
                print(f"   ✅ {result.get('message')}")
            else:
                print(f"   ❌ {result.get('message')}")
                continue
            
            # 采集信息
            print("   3️⃣  执行数据采集...")
            result = collect_info(host_id, 'root', ssh_password)
            if result.get('success'):
                print(f"   ✅ {result.get('message')}")
                show_disk_info(host_id)
            else:
                print(f"   ❌ {result.get('message')}")
    
    elif choice == '2':
        host_num = input("请输入主机编号：").strip()
        try:
            host = hosts[int(host_num) - 1]
            host_id, hostname, ip = host
            
            print(f"\n📍 主机：{hostname} ({ip})")
            
            # 更新配置
            print("   1️⃣  保存 SSH 配置...")
            update_ssh_config(host_id, 'root', ssh_password)
            
            # 测试连接
            print("   2️⃣  测试 SSH 连接...")
            result = test_connection(host_id, 'root', ssh_password)
            if result.get('success'):
                print(f"   ✅ {result.get('message')}")
            else:
                print(f"   ❌ {result.get('message')}")
                return
            
            # 采集信息
            print("   3️⃣  执行数据采集...")
            result = collect_info(host_id, 'root', ssh_password)
            if result.get('success'):
                print(f"   ✅ {result.get('message')}")
                show_disk_info(host_id)
            else:
                print(f"   ❌ {result.get('message')}")
        except (IndexError, ValueError):
            print("❌ 无效的主机编号")
    
    elif choice == '3':
        host_num = input("请输入主机编号：").strip()
        try:
            host = hosts[int(host_num) - 1]
            host_id, hostname, ip = host
            
            print(f"\n📍 主机：{hostname} ({ip})")
            print("   测试 SSH 连接...")
            result = test_connection(host_id, 'root', ssh_password)
            if result.get('success'):
                print(f"   ✅ {result.get('message')}")
            else:
                print(f"   ❌ {result.get('message')}")
        except (IndexError, ValueError):
            print("❌ 无效的主机编号")
    
    print("\n" + "=" * 60)
    print("✅ 完成！请刷新 CMDB 页面查看最新数据。")
    print("=" * 60)

if __name__ == '__main__':
    main()
