#!/bin/bash
# CMDB 部署脚本
# 用途：一键安装依赖、初始化数据库、构建前端

set -e

echo "=========================================="
echo "  CMDB 主机资产管理系统 - 部署脚本"
echo "=========================================="
echo ""

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 检查是否以 root 运行
if [ "$EUID" -ne 0 ]; then
  echo -e "${RED}请使用 root 用户运行此脚本${NC}"
  exit 1
fi

# 项目路径
PROJECT_ROOT="/data/cmdb"
APP_DIR="$PROJECT_ROOT/app"
VUE_DIR="$PROJECT_ROOT/vue-src"
LOG_DIR="$PROJECT_ROOT/logs"

echo -e "${GREEN}[1/8] 创建必要的目录...${NC}"
mkdir -p "$LOG_DIR"
chmod 755 "$LOG_DIR"

echo -e "${GREEN}[2/8] 检查 Python 环境...${NC}"
if ! command -v python3.9 &> /dev/null; then
  echo -e "${RED}错误：未找到 Python 3.9${NC}"
  exit 1
fi
PYTHON_VERSION=$(python3.9 --version)
echo "  ✓ 已安装 $PYTHON_VERSION"

echo -e "${GREEN}[3/8] 安装 Python 依赖...${NC}"
cd "$APP_DIR"
if [ -f "requirements.txt" ]; then
  pip3.9 install -r requirements.txt
  echo "  ✓ Python 依赖安装完成"
else
  echo -e "${RED}错误：未找到 requirements.txt${NC}"
  exit 1
fi

echo -e "${GREEN}[4/8] 检查 Node.js 环境...${NC}"
if ! command -v node &> /dev/null; then
  echo -e "${RED}错误：未找到 Node.js${NC}"
  exit 1
fi
NODE_VERSION=$(node --version)
echo "  ✓ 已安装 Node.js $NODE_VERSION"

echo -e "${GREEN}[5/8] 安装前端依赖...${NC}"
cd "$VUE_DIR"
if [ -f "package.json" ]; then
  npm install
  echo "  ✓ 前端依赖安装完成"
else
  echo -e "${RED}错误：未找到 package.json${NC}"
  exit 1
fi

echo -e "${GREEN}[6/8] 构建前端...${NC}"
npm run build
echo "  ✓ 前端构建完成"

echo -e "${GREEN}[7/8] 检查加密密钥...${NC}"
if [ -f "$APP_DIR/.encryption_key" ]; then
  chmod 600 "$APP_DIR/.encryption_key"
  echo "  ✓ 加密密钥权限已设置 (600)"
else
  echo -e "${YELLOW}  警告：未找到加密密钥，首次启动时会自动生成${NC}"
fi

echo -e "${GREEN}[8/8] 配置定时任务...${NC}"
# 检查是否已存在
if crontab -l 2>/dev/null | grep -q "scheduled_status_check.py"; then
  echo "  ✓ 定时任务已存在"
else
  # 添加定时任务
  (crontab -l 2>/dev/null; echo "*/5 * * * * /usr/local/bin/python3.9 $APP_DIR/scheduled_status_check.py >> $LOG_DIR/status_check.log 2>&1") | crontab -
  echo "  ✓ 定时任务已添加（每 5 分钟检测一次）"
fi

echo ""
echo "=========================================="
echo -e "${GREEN}  ✓ 部署完成！${NC}"
echo "=========================================="
echo ""
echo "下一步操作："
echo "1. 启动 Flask 服务:"
echo "   cd $APP_DIR && ./start_flask.sh"
echo ""
echo "2. 访问系统："
echo "   http://your-server-ip/"
echo ""
echo "3. 默认管理员账号:"
echo "   用户名：admin"
echo "   密码：admin123"
echo ""
echo -e "${YELLOW}⚠️  首次登录后请立即修改密码！${NC}"
echo ""
echo "查看日志:"
echo "  tail -f $PROJECT_ROOT/flask.log"
echo "  tail -f $LOG_DIR/status_check.log"
echo ""
