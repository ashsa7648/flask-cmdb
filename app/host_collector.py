#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Host Information Collector
通过 SSH 连接主机，自动采集硬件、网卡、磁盘信息
"""

import paramiko
import re
import base64
import logging
from typing import Dict, List, Optional, Tuple

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class HostCollector:
    """主机信息采集器"""
    
    def __init__(self, host: str, port: int = 22, username: str = 'root', 
                 password: Optional[str] = None, key_file: Optional[str] = None):
        """
        初始化采集器
        
        Args:
            host: 主机 IP 地址
            port: SSH 端口
            username: SSH 用户名
            password: SSH 密码（可选，与 key_file 二选一）
            key_file: SSH 私钥文件路径（可选，与 password 二选一）
        """
        self.host = host
        self.port = port
        self.username = username
        self.password = self._decode_password(password) if password else None
        self.key_file = key_file
        self.client = None
    
    def _decode_password(self, password: str) -> str:
        """解码 base64 密码"""
        try:
            # 尝试 base64 解码
            decoded = base64.b64decode(password).decode('utf-8')
            return decoded
        except:
            # 如果不是 base64，直接返回原密码（兼容明文）
            return password
    
    def connect(self, timeout: int = 10) -> Tuple[bool, str]:
        """
        连接 SSH
        
        Returns:
            (success, message)
        """
        try:
            self.client = paramiko.SSHClient()
            self.client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            
            if self.key_file:
                self.client.connect(
                    hostname=self.host,
                    port=self.port,
                    username=self.username,
                    key_filename=self.key_file,
                    timeout=timeout,
                    allow_agent=False,
                    look_for_keys=False
                )
            else:
                self.client.connect(
                    hostname=self.host,
                    port=self.port,
                    username=self.username,
                    password=self.password,
                    timeout=timeout,
                    allow_agent=False,
                    look_for_keys=False
                )
            
            logger.info(f"SSH 连接成功：{self.username}@{self.host}:{self.port}")
            return True, "连接成功"
        except paramiko.AuthenticationException:
            logger.error(f"SSH 认证失败：{self.host}")
            return False, "SSH 认证失败，请检查用户名和密码/密钥"
        except paramiko.SSHException as e:
            logger.error(f"SSH 连接错误：{self.host} - {str(e)}")
            return False, f"SSH 连接错误：{str(e)}"
        except Exception as e:
            logger.error(f"连接失败：{self.host} - {str(e)}")
            return False, f"连接失败：{str(e)}"
    
    def exec_command(self, command: str, timeout: int = 30) -> Tuple[int, str, str]:
        """
        执行命令
        
        Returns:
            (exit_code, stdout, stderr)
        """
        if not self.client:
            return -1, "", "未连接 SSH"
        
        try:
            stdin, stdout, stderr = self.client.exec_command(command, timeout=timeout)
            exit_code = stdout.channel.recv_exit_status()
            return exit_code, stdout.read().decode('utf-8', errors='ignore'), stderr.read().decode('utf-8', errors='ignore')
        except Exception as e:
            logger.error(f"命令执行失败：{command} - {str(e)}")
            return -1, "", str(e)
    
    def close(self):
        """关闭连接"""
        if self.client:
            self.client.close()
            self.client = None
    
    def collect_basic_info(self) -> Dict:
        """
        采集主机基本信息
        
        Returns:
            {
                'hostname': str,
                'ip_address': str,
                'os': str,
                'cpu_cores': int,
                'memory_gb': float,
                'disk_gb': float
            }
        """
        info = {
            'hostname': '',
            'ip_address': '',
            'os': '',
            'cpu_cores': 0,
            'memory_gb': 0.0,
            'disk_gb': 0.0
        }
        
        # 主机名
        exit_code, stdout, stderr = self.exec_command("hostname")
        if exit_code == 0:
            info['hostname'] = stdout.strip()
        
        # 操作系统
        exit_code, stdout, stderr = self.exec_command("uname -a")
        if exit_code == 0:
            info['os'] = stdout.strip()[:100]
        
        # CPU 核心数
        exit_code, stdout, stderr = self.exec_command("nproc")
        if exit_code == 0:
            try:
                info['cpu_cores'] = int(stdout.strip())
            except:
                pass
        
        # 内存（GB）
        exit_code, stdout, stderr = self.exec_command("free -g | awk '/^Mem:/ {print $2}'")
        if exit_code == 0:
            try:
                info['memory_gb'] = float(stdout.strip())
            except:
                pass
        
        # 总磁盘空间（GB）
        exit_code, stdout, stderr = self.exec_command("df -BG / | awk 'NR==2 {gsub(/G/,\"\",$2); print $2}'")
        if exit_code == 0:
            try:
                info['disk_gb'] = float(stdout.strip())
            except:
                pass
        
        # 主 IP 地址（默认路由的源地址）
        exit_code, stdout, stderr = self.exec_command("hostname -I | awk '{print $1}'")
        if exit_code == 0 and stdout.strip():
            info['ip_address'] = stdout.strip()
        else:
            # 备用方案：从默认网卡获取
            exit_code, stdout, stderr = self.exec_command("ip -4 addr show | grep -oP '(?<=inet\\s)\\d+(\\.\\d+){3}' | grep -v '127.0.0.1' | head -1")
            if exit_code == 0 and stdout.strip():
                info['ip_address'] = stdout.strip()
        
        return info
    
    def collect_networks(self) -> List[Dict]:
        """
        采集网卡信息
        
        Returns:
            [
                {
                    'device_name': str,
                    'mac_address': str,
                    'ip_address': str,
                    'netmask': str,
                    'gateway': str,
                    'status': str,
                    'speed': str,
                    'mtu': int
                }
            ]
        """
        networks = []
        
        # 获取所有网卡
        exit_code, stdout, stderr = self.exec_command("ip -o link show | awk -F': ' '{print $2}' | grep -v lo")
        if exit_code != 0:
            return networks
        
        devices = [d.strip() for d in stdout.strip().split('\n') if d.strip()]
        
        for device in devices:
            net_info = {
                'device_name': device,
                'mac_address': '',
                'ip_address': '',
                'netmask': '',
                'gateway': '',
                'status': 'down',
                'speed': '',
                'mtu': 1500
            }
            
            # MAC 地址
            exit_code, stdout, stderr = self.exec_command(f"cat /sys/class/net/{device}/address 2>/dev/null")
            if exit_code == 0:
                net_info['mac_address'] = stdout.strip()
            
            # 状态
            exit_code, stdout, stderr = self.exec_command(f"cat /sys/class/net/{device}/operstate 2>/dev/null")
            if exit_code == 0:
                net_info['status'] = stdout.strip()
            
            # MTU
            exit_code, stdout, stderr = self.exec_command(f"cat /sys/class/net/{device}/mtu 2>/dev/null")
            if exit_code == 0:
                try:
                    net_info['mtu'] = int(stdout.strip())
                except:
                    pass
            
            # IP 地址和子网掩码
            exit_code, stdout, stderr = self.exec_command(f"ip addr show {device} | grep 'inet '")
            if exit_code == 0 and stdout.strip():
                lines = stdout.strip().split('\n')
                for line in lines:
                    # 解析：inet 192.168.1.100/24 brd ...
                    match = re.search(r'inet\s+([\d.]+)/(\d+)', line)
                    if match:
                        net_info['ip_address'] = match.group(1)
                        # CIDR 转子网掩码
                        cidr = int(match.group(2))
                        net_info['netmask'] = self._cidr_to_netmask(cidr)
                        break
            
            # 网关（每个网卡不一定有独立网关，这里取默认网关）
            if net_info['ip_address']:
                exit_code, stdout, stderr = self.exec_command("ip route | grep default | awk '{print $3}'")
                if exit_code == 0 and stdout.strip():
                    net_info['gateway'] = stdout.strip().split('\n')[0]
            
            # 速度
            exit_code, stdout, stderr = self.exec_command(f"cat /sys/class/net/{device}/speed 2>/dev/null")
            if exit_code == 0 and stdout.strip() and stdout.strip() != '-1':
                try:
                    speed = int(stdout.strip())
                    if speed >= 1000:
                        net_info['speed'] = f"{speed // 1000}Gbps"
                    else:
                        net_info['speed'] = f"{speed}Mbps"
                except:
                    pass
            
            # 只添加有 IP 地址的网卡
            if net_info['ip_address']:
                networks.append(net_info)
        
        return networks
    
    def _cidr_to_netmask(self, cidr: int) -> str:
        """CIDR 转子网掩码"""
        mask = (0xffffffff >> (32 - cidr)) << (32 - cidr)
        return '.'.join(str((mask >> (8 * i)) & 255) for i in range(3, -1, -1))
    
    def collect_disks(self) -> List[Dict]:
        """
        采集磁盘挂载信息
        
        Returns:
            [
                {
                    'device_name': str,
                    'mount_point': str,
                    'disk_type': str,
                    'total_gb': float,
                    'used_gb': float,
                    'free_gb': float,
                    'usage_percent': float,
                    'fs_type': str,
                    'status': str
                }
            ]
        """
        disks = []
        
        # 使用 df 获取挂载点信息
        exit_code, stdout, stderr = self.exec_command("df -BG -T | awk 'NR>1 && $1 !~ /^(tmpfs|devtmpfs|overlay)/ {print $1,$2,$3,$4,$5,$6,$7}'")
        if exit_code != 0:
            return disks
        
        lines = stdout.strip().split('\n')
        for line in lines:
            if not line.strip():
                continue
            
            parts = line.split()
            if len(parts) < 6:
                continue
            
            try:
                device = parts[0]
                fs_type = parts[1]
                total_gb = float(parts[2].replace('G', ''))
                used_gb = float(parts[3].replace('G', ''))
                free_gb = float(parts[4].replace('G', ''))
                usage_percent = float(parts[5].replace('%', ''))
                mount_point = parts[6] if len(parts) > 6 else '/'
                
                # 跳过太小的分区（< 100MB）
                if total_gb < 0.1:
                    continue
                
                # 判断磁盘类型
                disk_type = 'hdd'
                if 'nvme' in device.lower():
                    disk_type = 'nvme'
                elif 'ssd' in device.lower() or 'vd' in device.lower():
                    disk_type = 'ssd'
                
                # 判断状态
                status = 'normal'
                if usage_percent >= 90:
                    status = 'full'
                elif usage_percent >= 80:
                    status = 'warning'
                
                disk_info = {
                    'device_name': device,
                    'mount_point': mount_point,
                    'disk_type': disk_type,
                    'total_gb': round(total_gb, 2),
                    'used_gb': round(used_gb, 2),
                    'free_gb': round(free_gb, 2),
                    'usage_percent': round(usage_percent, 2),
                    'fs_type': fs_type,
                    'status': status
                }
                
                disks.append(disk_info)
            except Exception as e:
                logger.warning(f"解析磁盘信息失败：{line} - {str(e)}")
                continue
        
        return disks
    
    def collect_all(self) -> Dict:
        """
        采集所有信息
        
        Returns:
            {
                'basic': Dict,      # 基本信息
                'networks': List,   # 网卡列表
                'disks': List,      # 磁盘列表
                'success': bool,
                'message': str
            }
        """
        success, message = self.connect()
        if not success:
            return {
                'basic': {},
                'networks': [],
                'disks': [],
                'success': False,
                'message': message
            }
        
        try:
            basic = self.collect_basic_info()
            networks = self.collect_networks()
            disks = self.collect_disks()
            
            return {
                'basic': basic,
                'networks': networks,
                'disks': disks,
                'success': True,
                'message': f'采集成功：{len(networks)} 个网卡，{len(disks)} 个磁盘'
            }
        except Exception as e:
            logger.error(f"采集失败：{str(e)}")
            return {
                'basic': {},
                'networks': [],
                'disks': [],
                'success': False,
                'message': f'采集失败：{str(e)}'
            }
        finally:
            self.close()


# 测试用
if __name__ == '__main__':
    import json
    
    # 示例：采集本地测试
    collector = HostCollector(
        host='192.168.101.132',
        port=22,
        username='root',
        password='your_password'  # 或使用 key_file='/root/.ssh/id_rsa'
    )
    
    result = collector.collect_all()
    print(json.dumps(result, indent=2, ensure_ascii=False))
