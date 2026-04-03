#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据库迁移脚本 - 添加 SSH 连接字段
"""

import pymysql

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'cmdb',
    'charset': 'utf8mb4'
}

def migrate():
    """执行迁移"""
    conn = pymysql.connect(**DB_CONFIG)
    cursor = conn.cursor()
    
    try:
        # 先检查列是否存在
        cursor.execute("DESCRIBE hosts")
        columns = [row[0] for row in cursor.fetchall()]
        
        # 添加 SSH 连接字段
        columns_to_add = [
            ('ssh_port', "ALTER TABLE hosts ADD COLUMN ssh_port INT DEFAULT 22 COMMENT 'SSH 端口'"),
            ('ssh_user', "ALTER TABLE hosts ADD COLUMN ssh_user VARCHAR(64) DEFAULT 'root' COMMENT 'SSH 用户名'"),
            ('ssh_password', "ALTER TABLE hosts ADD COLUMN ssh_password TEXT COMMENT 'SSH 密码 (base64 编码)'"),
            ('ssh_key_path', "ALTER TABLE hosts ADD COLUMN ssh_key_path VARCHAR(255) COMMENT 'SSH 私钥路径'"),
            ('last_collected_at', "ALTER TABLE hosts ADD COLUMN last_collected_at DATETIME COMMENT '最后采集时间'"),
        ]
        
        for col_name, sql in columns_to_add:
            if col_name in columns:
                print(f"⊘ 跳过（列已存在）: {col_name}")
            else:
                cursor.execute(sql)
                print(f"✓ 添加列：{col_name}")
        
        conn.commit()
        print("\n✓ 数据库迁移完成！")
        
    except Exception as e:
        print(f"\n✗ 迁移失败：{str(e)}")
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()

if __name__ == '__main__':
    migrate()
