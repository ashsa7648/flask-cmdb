#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
密码加密迁移脚本
将数据库中现有的明文/base64 编码密码转换为 Fernet 加密格式

使用方法：
    python3.9 migrate_passwords.py [--dry-run]
"""

import sys
import os
import pymysql

# 添加当前目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from crypto_utils import encrypt_credential, decrypt_credential

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'cmdb',
    'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor
}

def migrate_passwords(dry_run=False):
    """迁移密码为加密格式"""
    conn = pymysql.connect(**DB_CONFIG)
    cursor = conn.cursor()
    
    # 查询所有有密码的主机
    cursor.execute("SELECT id, hostname, ssh_password FROM hosts WHERE ssh_password IS NOT NULL AND ssh_password != ''")
    hosts = cursor.fetchall()
    
    if not hosts:
        print("没有找到需要迁移的密码。")
        return
    
    print(f"找到 {len(hosts)} 台主机配置了 SSH 密码\n")
    
    migrated = 0
    errors = 0
    
    for host in hosts:
        host_id = host['id']
        hostname = host['hostname']
        current_password = host['ssh_password']
        
        try:
            # 检测是否为 Fernet 加密格式（以 gAAAAAB 开头）
            if current_password.startswith('gAAAAAB'):
                # 尝试用新方式解密验证
                try:
                    decrypted = decrypt_credential(current_password)
                    print(f"✓ {hostname}: 密码已是加密格式，跳过")
                    continue
                except Exception as e:
                    print(f"✗ {hostname}: 加密格式但解密失败 - {str(e)}")
                    errors += 1
                    continue
            
            # 不是加密格式，尝试识别是 base64 还是明文
            # 如果是有效的 base64 且解码后是可读文本，则是 base64 编码
            try:
                import base64
                decoded = base64.b64decode(current_password).decode('utf-8')
                # 检查解码后是否是合理的密码（可打印字符）
                if all(c.isprintable() or c.isspace() for c in decoded):
                    decrypted = decoded
                    print(f"  {hostname}: 检测到 base64 编码密码")
                else:
                    decrypted = current_password
                    print(f"  {hostname}: 检测到明文密码")
            except:
                decrypted = current_password
                print(f"  {hostname}: 检测到明文密码")
            
            if dry_run:
                print(f"  [DRY RUN] 将加密并更新密码")
                migrated += 1
            else:
                # 加密密码
                encrypted = encrypt_credential(decrypted)
                
                # 更新数据库
                cursor.execute("UPDATE hosts SET ssh_password = %s WHERE id = %s", (encrypted, host_id))
                conn.commit()
                print(f"✓ {hostname}: 密码已加密")
                migrated += 1
                
        except Exception as e:
            print(f"✗ {hostname}: 迁移失败 - {str(e)}")
            errors += 1
    
    cursor.close()
    conn.close()
    
    print(f"\n迁移完成:")
    print(f"  成功：{migrated}")
    print(f"  失败：{errors}")
    
    if dry_run:
        print(f"\n[DRY RUN] 未实际更新数据库")
        print(f"移除 --dry-run 参数执行实际迁移")


if __name__ == '__main__':
    dry_run = '--dry-run' in sys.argv
    
    if dry_run:
        print("=== 密码加密迁移 (预演模式) ===\n")
    else:
        print("=== 密码加密迁移 ===\n")
        confirm = input("此操作将更新数据库中的密码为加密格式，是否继续？(y/N): ")
        if confirm.lower() != 'y':
            print("已取消。")
            sys.exit(0)
        print()
    
    migrate_passwords(dry_run)
