#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Host Status Checker - 主机状态检测
通过 SSH 或 Ping 检测主机实际运行状态
"""

import subprocess
import paramiko
import socket
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class HostStatusChecker:
    """主机状态检测器"""
    
    def __init__(self, host, port=22, username='root', password=None, key_file=None, timeout=5):
        """
        初始化状态检测器
        
        Args:
            host: 主机 IP 地址
            port: SSH 端口
            username: SSH 用户名
            password: SSH 密码
            key_file: SSH 私钥文件路径
            timeout: 超时时间（秒）
        """
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.key_file = key_file
        self.timeout = timeout
    
    def check_by_ping(self):
        """
        通过 ping 检测主机是否在线
        
        Returns:
            tuple: (success: bool, message: str)
        """
        try:
            # 使用 ping 命令检测（发送 1 个包，超时 3 秒）
            cmd = ['ping', '-c', '1', '-W', '3', self.host]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            
            if result.returncode == 0:
                return True, '主机在线 (ping 通)'
            else:
                return False, '主机离线 (ping 不通)'
        except subprocess.TimeoutExpired:
            return False, '检测超时'
        except Exception as e:
            return False, f'检测失败：{str(e)}'
    
    def check_by_ssh(self):
        """
        通过 SSH 连接检测主机是否在线
        
        Returns:
            tuple: (success: bool, message: str)
        """
        client = None
        try:
            client = paramiko.SSHClient()
            client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            
            # 尝试连接
            if self.key_file:
                # 使用密钥认证
                client.connect(
                    hostname=self.host,
                    port=self.port,
                    username=self.username,
                    key_filename=self.key_file,
                    timeout=self.timeout,
                    allow_agent=False,
                    look_for_keys=False
                )
            elif self.password:
                # 使用密码认证
                client.connect(
                    hostname=self.host,
                    port=self.port,
                    username=self.username,
                    password=self.password,
                    timeout=self.timeout,
                    allow_agent=False,
                    look_for_keys=False
                )
            else:
                return False, '未配置 SSH 认证信息'
            
            # 执行简单命令验证连接
            stdin, stdout, stderr = client.exec_command('uptime', timeout=self.timeout)
            exit_status = stdout.channel.recv_exit_status()
            
            if exit_status == 0:
                return True, '主机在线 (SSH 连接成功)'
            else:
                return False, 'SSH 连接失败'
                
        except paramiko.AuthenticationException:
            return False, 'SSH 认证失败'
        except paramiko.SSHException as e:
            return False, f'SSH 错误：{str(e)}'
        except socket.timeout:
            return False, 'SSH 连接超时'
        except socket.error as e:
            return False, f'网络错误：{str(e)}'
        except Exception as e:
            return False, f'检测失败：{str(e)}'
        finally:
            if client:
                try:
                    client.close()
                except:
                    pass
    
    def check_status(self, method='auto'):
        """
        检测主机状态
        
        Args:
            method: 检测方法 ('auto' | 'ping' | 'ssh')
                   'auto': 优先 SSH，失败则 ping
        
        Returns:
            dict: {
                'success': bool,
                'status': 'online' | 'offline',
                'message': str,
                'method': str,  # 实际使用的检测方法
                'checked_at': str  # 检测时间
            }
        """
        result = {
            'success': False,
            'status': 'offline',
            'message': '',
            'method': '',
            'checked_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        if method == 'auto':
            # 优先尝试 SSH（如果有认证信息）
            if self.password or self.key_file:
                logger.info(f"尝试 SSH 检测 {self.host}:{self.port}")
                ssh_success, ssh_msg = self.check_by_ssh()
                if ssh_success:
                    result['success'] = True
                    result['status'] = 'online'
                    result['message'] = ssh_msg
                    result['method'] = 'ssh'
                    return result
                
                # SSH 失败，记录日志但继续尝试 ping
                logger.info(f"SSH 检测失败：{ssh_msg}，尝试 ping 检测")
            
            # 尝试 ping
            logger.info(f"尝试 ping 检测 {self.host}")
            ping_success, ping_msg = self.check_by_ping()
            result['success'] = ping_success
            result['status'] = 'online' if ping_success else 'offline'
            result['message'] = ping_msg
            result['method'] = 'ping'
            return result
            
        elif method == 'ssh':
            success, message = self.check_by_ssh()
            result['success'] = success
            result['status'] = 'online' if success else 'offline'
            result['message'] = message
            result['method'] = 'ssh'
            return result
            
        elif method == 'ping':
            success, message = self.check_by_ping()
            result['success'] = success
            result['status'] = 'online' if success else 'offline'
            result['message'] = message
            result['method'] = 'ping'
            return result
        
        return result


def check_host_status(host_id, ip_address, ssh_port=22, ssh_user='root', 
                      ssh_password=None, ssh_key_path=None, method='auto'):
    """
    检测主机状态的便捷函数
    
    Args:
        host_id: 主机 ID
        ip_address: 主机 IP
        ssh_port: SSH 端口
        ssh_user: SSH 用户名
        ssh_password: SSH 密码
        ssh_key_path: SSH 密钥路径
        method: 检测方法
    
    Returns:
        dict: 检测结果
    """
    checker = HostStatusChecker(
        host=ip_address,
        port=ssh_port,
        username=ssh_user,
        password=ssh_password,
        key_file=ssh_key_path,
        timeout=5
    )
    
    result = checker.check_status(method=method)
    result['host_id'] = host_id
    
    return result
