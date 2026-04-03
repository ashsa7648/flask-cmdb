#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
定时主机状态检测脚本
可通过 cron 定期执行，自动更新所有主机状态

使用方法：
1. 手动执行：python3 scheduled_status_check.py
2. 添加 cron 任务：crontab -e
   */5 * * * * /usr/local/bin/python3.9 /data/cmdb/app/scheduled_status_check.py >> /data/cmdb/logs/status_check.log 2>&1
"""

import sys
import os
import logging
from datetime import datetime

# 添加 app 目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from host_status_checker import check_host_status
import pymysql

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 数据库配置
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'cmdb',
    'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor
}

# 从 crypto_utils 导入解密函数
try:
    from crypto_utils import decrypt_credential
except ImportError:
    logger.error("无法导入 crypto_utils，密码解密将不可用")
    def decrypt_credential(encrypted):
        return None


def get_all_hosts():
    """获取所有主机列表"""
    conn = pymysql.connect(**DB_CONFIG)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, hostname, ip_address, ssh_port, ssh_user, ssh_password, ssh_key_path
        FROM hosts
        ORDER BY id
    """)
    hosts = cursor.fetchall()
    cursor.close()
    conn.close()
    return hosts


def check_all_hosts():
    """检测所有主机状态"""
    logger.info("=" * 60)
    logger.info(f"开始定时状态检测 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 60)
    
    hosts = get_all_hosts()
    logger.info(f"共找到 {len(hosts)} 台主机")
    
    results = {
        'online': 0,
        'offline': 0,
        'error': 0,
        'details': []
    }
    
    conn = pymysql.connect(**DB_CONFIG)
    cursor = conn.cursor()
    
    for i, host in enumerate(hosts, 1):
        try:
            logger.info(f"[{i}/{len(hosts)}] 检测 {host['hostname']} ({host['ip_address']})...")
            
            # 获取 SSH 信息
            ssh_port = host.get('ssh_port') or 22
            ssh_user = host.get('ssh_user') or 'root'
            ssh_key_path = host.get('ssh_key_path')
            ssh_password = None
            
            if host.get('ssh_password'):
                try:
                    ssh_password = decrypt_credential(host['ssh_password'])
                except Exception as e:
                    logger.warning(f"解密密码失败：{str(e)}")
            
            # 检测状态
            result = check_host_status(
                host_id=host['id'],
                ip_address=host['ip_address'],
                ssh_port=ssh_port,
                ssh_user=ssh_user,
                ssh_password=ssh_password,
                ssh_key_path=ssh_key_path,
                method='auto'
            )
            
            # 更新数据库
            cursor.execute("""
                UPDATE hosts SET 
                    status = %s,
                    last_collected_at = NOW()
                WHERE id = %s
            """, (result['status'], host['id']))
            
            # 统计结果
            if result['status'] == 'online':
                results['online'] += 1
            else:
                results['offline'] += 1
            
            results['details'].append({
                'hostname': host['hostname'],
                'ip': host['ip_address'],
                'status': result['status'],
                'method': result['method'],
                'message': result['message']
            })
            
            logger.info(f"  → {result['status'].upper()} ({result['method']}): {result['message']}")
            
        except Exception as e:
            logger.error(f"[{i}/{len(hosts)}] 检测 {host['hostname']} 失败：{str(e)}")
            results['error'] += 1
            results['details'].append({
                'hostname': host['hostname'],
                'ip': host['ip_address'],
                'error': str(e)
            })
    
    # 提交数据库更新
    conn.commit()
    cursor.close()
    conn.close()
    
    # 输出汇总
    logger.info("=" * 60)
    logger.info("检测完成汇总:")
    logger.info(f"  ✅ 在线：{results['online']} 台")
    logger.info(f"  ❌ 离线：{results['offline']} 台")
    if results['error'] > 0:
        logger.info(f"  ⚠️  错误：{results['error']} 台")
    logger.info("=" * 60)
    
    return results


if __name__ == '__main__':
    try:
        results = check_all_hosts()
        
        # 如果有离线主机，可以在这里添加告警逻辑
        if results['offline'] > 0:
            offline_hosts = [d for d in results['details'] if d.get('status') == 'offline']
            logger.warning(f"\n⚠️  发现 {len(offline_hosts)} 台主机离线:")
            for h in offline_hosts:
                logger.warning(f"  - {h['hostname']} ({h['ip']}): {h.get('message', 'N/A')}")
        
        sys.exit(0)
        
    except Exception as e:
        logger.error(f"定时检测执行失败：{str(e)}", exc_info=True)
        sys.exit(1)
