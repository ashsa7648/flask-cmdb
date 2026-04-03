#!/bin/bash
# CMDB Flask 应用启动脚本
# 自动加载加密密钥并启动应用

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
KEY_FILE="${SCRIPT_DIR}/.encryption_key"
LOG_FILE="/data/cmdb/flask.log"

# 检查密钥文件
if [ ! -f "$KEY_FILE" ]; then
    echo "错误：未找到加密密钥文件：$KEY_FILE"
    echo "请运行以下命令生成密钥："
    echo "  cd $SCRIPT_DIR && python3.9 crypto_utils.py --generate-key"
    exit 1
fi

# 设置权限（确保只有所有者可读写）
chmod 600 "$KEY_FILE"

# 读取密钥并设置环境变量
export CMDB_ENCRYPTION_KEY=$(cat "$KEY_FILE")

echo "启动 CMDB Flask 应用..."
echo "工作目录：$SCRIPT_DIR"
echo "日志文件：$LOG_FILE"

# 启动 Flask
cd "$SCRIPT_DIR"
nohup /usr/local/bin/python3.9 app.py > "$LOG_FILE" 2>&1 &

echo "Flask 已启动 (PID: $!)"
sleep 2
echo "检查服务状态..."
curl -s http://localhost:5000/api/health || echo "服务启动中..."
