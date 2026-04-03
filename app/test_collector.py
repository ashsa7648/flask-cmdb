#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试主机信息采集功能
"""

import sys
sys.path.insert(0, '/data/cmdb/app')

from host_collector import HostCollector
import json

# 测试本地主机采集
print("🔍 测试主机信息采集...")
print("=" * 50)

collector = HostCollector(
    host='192.168.101.132',
    port=22,
    username='root',
    password='sazhuo@2024'  # 请替换为实际密码
)

result = collector.collect_all()

if result['success']:
    print("✅ 采集成功！")
    print(f"\n📊 基本信息:")
    basic = result['basic']
    print(f"   操作系统：{basic.get('os', 'N/A')[:50]}...")
    print(f"   CPU 核心：{basic.get('cpu_cores', 0)}")
    print(f"   内存：{basic.get('memory_gb', 0)} GB")
    print(f"   磁盘：{basic.get('disk_gb', 0)} GB")
    
    print(f"\n🌐 网卡信息 ({len(result['networks'])} 个):")
    for net in result['networks']:
        print(f"   - {net['device_name']}: {net['ip_address']} ({net['mac_address']})")
    
    print(f"\n💾 磁盘挂载 ({len(result['disks'])} 个):")
    for disk in result['disks']:
        print(f"   - {disk['device_name']} -> {disk['mount_point']}: {disk['total_gb']}GB (已用 {disk['usage_percent']}%)")
else:
    print(f"❌ 采集失败：{result['message']}")

print("=" * 50)
