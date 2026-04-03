#!/bin/bash
# CMDB Flask 管理服务脚本

ACTION=$1

case $ACTION in
    start)
        echo "启动 Flask 服务..."
        systemctl start cmdb-flask
        ;;
    stop)
        echo "停止 Flask 服务..."
        systemctl stop cmdb-flask
        ;;
    restart)
        echo "重启 Flask 服务..."
        systemctl restart cmdb-flask
        ;;
    status)
        systemctl status cmdb-flask --no-pager
        ;;
    logs)
        journalctl -u cmdb-flask --no-pager -n 50
        ;;
    enable)
        systemctl enable cmdb-flask
        echo "已设置开机自启"
        ;;
    *)
        echo "用法：$0 {start|stop|restart|status|logs|enable}"
        exit 1
        ;;
esac
