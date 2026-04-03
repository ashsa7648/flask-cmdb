#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试采集 API
"""

import requests
import json

# 请修改为实际的密码
SSH_PASSWORD = "请在此输入 SSH 密码"

BASE_URL = "http://localhost:5000/api"

def test_collect(host_id, hostname, ip, password):
    print(f"\n{'='*60}")
    print(f"测试主机：{hostname} ({ip})")
    print(f"{'='*60}")
    
    # 1. 先更新 SSH 配置
    print("\n1️⃣  保存 SSH 配置...")
    res = requests.put(f"{BASE_URL}/hosts/{host_id}", json={
        "ssh_user": "root",
        "ssh_password": password,
        "ssh_port": 22
    })
    result = res.json()
    print(f"   结果：{'✅ 成功' if result.get('success') else '❌ 失败'}")
    if not result.get('success'):
        print(f"   错误：{result.get('message')}")
        return
    
    # 2. 测试 SSH 连接
    print("\n2️⃣  测试 SSH 连接...")
    res = requests.post(f"{BASE_URL}/hosts/{host_id}/test-connection", json={
        "ssh_user": "root",
        "ssh_password": password
    })
    result = res.json()
    print(f"   结果：{'✅ 成功' if result.get('success') else '❌ 失败'}")
    print(f"   消息：{result.get('message')}")
    
    if not result.get('success'):
        print("\n   ⚠️ SSH 连接失败，请检查密码是否正确")
        return
    
    # 3. 执行采集
    print("\n3️⃣  执行数据采集...")
    res = requests.post(f"{BASE_URL}/hosts/{host_id}/collect", json={
        "ssh_user": "root",
        "ssh_password": password,
        "save_credentials": True
    })
    result = res.json()
    print(f"   结果：{'✅ 成功' if result.get('success') else '❌ 失败'}")
    print(f"   消息：{result.get('message')}")
    
    if result.get('success'):
        print(f"   采集数据：{result.get('data')}")
    
    # 4. 验证磁盘数据
    print("\n4️⃣  验证磁盘数据...")
    res = requests.get(f"{BASE_URL}/hosts/{host_id}/disks")
    result = res.json()
    if result.get('success'):
        disks = result.get('data', [])
        print(f"   磁盘数量：{len(disks)}")
        for disk in disks:
            print(f"   - {disk['device_name']} -> {disk['mount_point']}: {disk['total_gb']}GB, 已用{disk['used_gb']}GB ({disk['usage_percent']}%)")

if __name__ == '__main__':
    import getpass
    password = getpass.getpass("请输入 SSH 密码：")
    
    # 测试 sazhuo-3 (192.168.101.132)
    test_collect(1, "sazhuo-3", "192.168.101.132", password)
    
    # 测试 sazhuo-2 (192.168.101.131)
    # test_collect(2, "sazhuo-2", "192.168.101.131", password)
    
    print(f"\n{'='*60}")
    print("测试完成！请刷新页面查看最新数据。")
    print(f"{'='*60}")
