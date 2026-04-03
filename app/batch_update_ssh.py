#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
批量更新主机 SSH 密码
"""

import pymysql
import base64
import getpass

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'cmdb',
    'charset': 'utf8mb4'
}

# 获取密码
password = input("请输入 SSH 密码：")
encoded_password = base64.b64encode(password.encode('utf-8')).decode('utf-8')

conn = pymysql.connect(**DB_CONFIG)
cursor = conn.cursor()

try:
    # 更新所有主机的 SSH 配置
    cursor.execute("""
        UPDATE hosts 
        SET ssh_user = %s, 
            ssh_password = %s,
            ssh_port = 22
        WHERE ssh_password IS NULL OR ssh_password = ''
    """, ('root', encoded_password))
    
    updated = cursor.rowcount
    conn.commit()
    
    print(f"\n✅ 已更新 {updated} 台主机的 SSH 配置")
    print(f"   SSH 用户：root")
    print(f"   SSH 端口：22")
    print(f"   SSH 密码：已 base64 编码保存")
    
    # 显示更新的主机列表
    cursor.execute("SELECT id, hostname, ip_address FROM hosts")
    print("\n📋 主机列表:")
    for row in cursor.fetchall():
        print(f"   - {row[1]} ({row[2]})")
    
except Exception as e:
    print(f"\n❌ 更新失败：{e}")
    conn.rollback()
finally:
    cursor.close()
    conn.close()
