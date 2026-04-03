#!/bin/bash
# 快速测试动态 inventory

INVENTORY="/data/cmdb/ansible/cmdb_inventory.py"

echo "=========================================="
echo "CMDB Ansible Dynamic Inventory 测试"
echo "=========================================="
echo ""

echo "1. 列出所有主机组..."
$INVENTORY --list | jq 'keys'
echo ""

echo "2. 查看生产环境主机..."
$INVENTORY --list | jq '.production.hosts'
echo ""

echo "3. 查看 sazhuo-3 主机变量..."
$INVENTORY --host sazhuo-3 | jq '.'
echo ""

echo "4. 测试 Ansible ping..."
echo "   ansible -i $INVENTORY all -m ping"
ansible -i $INVENTORY all -m ping
echo ""

echo "=========================================="
echo "测试完成!"
echo "=========================================="
