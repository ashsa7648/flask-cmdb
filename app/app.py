#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CMDB - Configuration Management Database
Flask API for host management
"""

from flask import Flask, jsonify, request, send_from_directory, send_file, make_response, g
from flask_cors import CORS
import pymysql
import os
import base64
import logging
from datetime import datetime
from host_collector import HostCollector
from crypto_utils import encrypt_credential, decrypt_credential
from auth import (
    init_db, create_session, validate_session, invalidate_session,
    cleanup_expired_sessions, hash_password, verify_password,
    require_login, optional_login, SESSION_COOKIE_NAME, SESSION_DURATION
)
from host_status_checker import check_host_status, HostStatusChecker

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__, static_folder='../static', static_url_path='')
CORS(app)

@app.route('/')
@optional_login
def index():
    """Serve main page"""
    return send_from_directory(app.static_folder, 'index.html')

# Database configuration
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'cmdb',
    'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor
}

def get_db_connection():
    """Get database connection"""
    return pymysql.connect(**DB_CONFIG)


# 初始化数据库表（用户和 session）
try:
    conn = get_db_connection()
    init_db(conn)
    conn.close()
    logger.info("认证数据库表初始化完成")
except Exception as e:
    logger.error(f"初始化认证表失败：{str(e)}")

@app.route('/api/hosts', methods=['GET'])
@require_login
def get_hosts():
    """Get all hosts with optional filtering and pagination"""
    status = request.args.get('status')
    environment = request.args.get('environment')
    search = request.args.get('search')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    per_page = min(per_page, 100)  # Max 100 per page
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Build count query for pagination
    count_query = "SELECT COUNT(*) as total FROM hosts WHERE 1=1"
    count_params = []
    
    if status:
        count_query += " AND status = %s"
        count_params.append(status)
    if environment:
        count_query += " AND environment = %s"
        count_params.append(environment)
    if search:
        count_query += " AND (hostname LIKE %s OR ip_address LIKE %s OR owner LIKE %s)"
        search_pattern = f"%{search}%"
        count_params.extend([search_pattern, search_pattern, search_pattern])
    
    cursor.execute(count_query, count_params)
    total = cursor.fetchone()['total']
    
    # Build main query with pagination
    query = "SELECT * FROM hosts WHERE 1=1"
    params = []
    
    if status:
        query += " AND status = %s"
        params.append(status)
    if environment:
        query += " AND environment = %s"
        params.append(environment)
    if search:
        query += " AND (hostname LIKE %s OR ip_address LIKE %s OR owner LIKE %s)"
        search_pattern = f"%{search}%"
        params.extend([search_pattern, search_pattern, search_pattern])
    
    query += " ORDER BY created_at DESC"
    query += " LIMIT %s OFFSET %s"
    params.extend([per_page, (page - 1) * per_page])
    
    cursor.execute(query, params)
    hosts = cursor.fetchall()
    cursor.close()
    conn.close()
    
    # Convert decimal to float for JSON serialization, remove sensitive data
    for host in hosts:
        if host.get('memory_gb'):
            host['memory_gb'] = float(host['memory_gb'])
        if host.get('disk_gb'):
            host['disk_gb'] = float(host['disk_gb'])
        if host.get('created_at'):
            host['created_at'] = host['created_at'].strftime('%Y-%m-%d %H:%M:%S')
        # Remove encrypted password from response
        host.pop('ssh_password', None)
    
    return jsonify({
        'success': True,
        'data': hosts,
        'total': total,
        'page': page,
        'per_page': per_page,
        'total_pages': (total + per_page - 1) // per_page
    })

@app.route('/api/hosts/<int:host_id>', methods=['GET'])
@require_login
def get_host(host_id):
    """Get single host by ID"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM hosts WHERE id = %s", (host_id,))
    host = cursor.fetchone()
    cursor.close()
    conn.close()
    
    if not host:
        return jsonify({'success': False, 'message': 'Host not found'}), 404
    
    if host.get('memory_gb'):
        host['memory_gb'] = float(host['memory_gb'])
    if host.get('disk_gb'):
        host['disk_gb'] = float(host['disk_gb'])
    if host.get('created_at'):
        host['created_at'] = host['created_at'].strftime('%Y-%m-%d %H:%M:%S')
    # Remove encrypted password from response
    host.pop('ssh_password', None)
    
    return jsonify({'success': True, 'data': host})

@app.route('/api/hosts', methods=['POST'])
@require_login
def create_host():
    """Create new host"""
    data = request.get_json()
    
    required_fields = ['hostname', 'ip_address']
    for field in required_fields:
        if not data.get(field):
            return jsonify({'success': False, 'message': f'{field} is required'}), 400
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # 加密 SSH 密码（如果提供）
        ssh_password_enc = None
        if data.get('ssh_password'):
            try:
                ssh_password_enc = encrypt_credential(data.get('ssh_password'))
            except Exception as e:
                logger.error(f"加密密码失败：{str(e)}")
                return jsonify({'success': False, 'message': '密码加密失败'}), 500
        
        cursor.execute("""
            INSERT INTO hosts (hostname, ip_address, os, cpu_cores, memory_gb, disk_gb, 
                              status, environment, location, owner,
                              ssh_port, ssh_user, ssh_password, ssh_key_path)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            data.get('hostname'),
            data.get('ip_address'),
            data.get('os', ''),
            data.get('cpu_cores', 0),
            data.get('memory_gb', 0),
            data.get('disk_gb', 0),
            data.get('status', 'online'),
            data.get('environment', 'production'),
            data.get('location', ''),
            data.get('owner', ''),
            data.get('ssh_port', 22),
            data.get('ssh_user', 'root'),
            ssh_password_enc,
            data.get('ssh_key_path')
        ))
        conn.commit()
        host_id = cursor.lastrowid
        
        cursor.execute("SELECT * FROM hosts WHERE id = %s", (host_id,))
        host = cursor.fetchone()
        host['memory_gb'] = float(host['memory_gb']) if host.get('memory_gb') else 0
        host['disk_gb'] = float(host['disk_gb']) if host.get('disk_gb') else 0
        host['created_at'] = host['created_at'].strftime('%Y-%m-%d %H:%M:%S')
        # 不返回加密的密码
        host.pop('ssh_password', None)
        
        return jsonify({'success': True, 'data': host, 'message': 'Host created successfully'}), 201
    except pymysql.err.IntegrityError as e:
        return jsonify({'success': False, 'message': 'Hostname already exists'}), 400
    finally:
        cursor.close()
        conn.close()

@app.route('/api/hosts/<int:host_id>', methods=['PUT'])
@require_login
def update_host(host_id):
    """Update host"""
    data = request.get_json()
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check if host exists
    cursor.execute("SELECT id FROM hosts WHERE id = %s", (host_id,))
    if not cursor.fetchone():
        cursor.close()
        conn.close()
        return jsonify({'success': False, 'message': 'Host not found'}), 404
    
    # Build update query dynamically
    updatable_fields = ['hostname', 'ip_address', 'os', 'cpu_cores', 'memory_gb', 
                        'disk_gb', 'status', 'environment', 'location', 'owner',
                        'ssh_port', 'ssh_user', 'ssh_key_path']
    
    updates = []
    params = []
    for field in updatable_fields:
        if field in data:
            updates.append(f"{field} = %s")
            params.append(data[field])
    
    # 特殊处理 SSH 密码（需要加密）
    if 'ssh_password' in data:
        updates.append("ssh_password = %s")
        if data['ssh_password']:
            try:
                params.append(encrypt_credential(data['ssh_password']))
            except Exception as e:
                logger.error(f"加密密码失败：{str(e)}")
                return jsonify({'success': False, 'message': '密码加密失败'}), 500
        else:
            params.append(None)
    
    if not updates:
        return jsonify({'success': False, 'message': 'No fields to update'}), 400
    
    params.append(host_id)
    query = f"UPDATE hosts SET {', '.join(updates)} WHERE id = %s"
    
    try:
        cursor.execute(query, params)
        conn.commit()
        
        cursor.execute("SELECT * FROM hosts WHERE id = %s", (host_id,))
        host = cursor.fetchone()
        host['memory_gb'] = float(host['memory_gb']) if host.get('memory_gb') else 0
        host['disk_gb'] = float(host['disk_gb']) if host.get('disk_gb') else 0
        host['created_at'] = host['created_at'].strftime('%Y-%m-%d %H:%M:%S')
        # 不返回加密的密码
        host.pop('ssh_password', None)
        
        return jsonify({'success': True, 'data': host, 'message': 'Host updated successfully'})
    except pymysql.err.IntegrityError as e:
        return jsonify({'success': False, 'message': 'Hostname already exists'}), 400
    finally:
        cursor.close()
        conn.close()

@app.route('/api/hosts/<int:host_id>', methods=['DELETE'])
@require_login
def delete_host(host_id):
    """Delete host"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT id FROM hosts WHERE id = %s", (host_id,))
    if not cursor.fetchone():
        cursor.close()
        conn.close()
        return jsonify({'success': False, 'message': 'Host not found'}), 404
    
    cursor.execute("DELETE FROM hosts WHERE id = %s", (host_id,))
    conn.commit()
    cursor.close()
    conn.close()
    
    return jsonify({'success': True, 'message': 'Host deleted successfully'})

@app.route('/api/hosts/batch-delete', methods=['POST'])
@require_login
def batch_delete_hosts():
    """Batch delete hosts"""
    data = request.get_json()
    ids = data.get('ids', [])
    
    if not ids:
        return jsonify({'success': False, 'message': 'No IDs provided'}), 400
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    placeholders = ','.join(['%s'] * len(ids))
    cursor.execute(f"DELETE FROM hosts WHERE id IN ({placeholders})", ids)
    deleted = cursor.rowcount
    conn.commit()
    cursor.close()
    conn.close()
    
    return jsonify({'success': True, 'message': f'Deleted {deleted} hosts', 'deleted': deleted})

@app.route('/api/hosts/batch-update', methods=['POST'])
@require_login
def batch_update_hosts():
    """Batch update hosts status"""
    data = request.get_json()
    ids = data.get('ids', [])
    updates = {}
    
    if not ids:
        return jsonify({'success': False, 'message': 'No IDs provided'}), 400
    
    # Allowed fields for batch update
    allowed_fields = ['status', 'environment', 'location', 'owner']
    for field in allowed_fields:
        if field in data:
            updates[field] = data[field]
    
    if not updates:
        return jsonify({'success': False, 'message': 'No fields to update'}), 400
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Build update query
    set_clause = ', '.join([f"{field} = %s" for field in updates.keys()])
    placeholders = ','.join(['%s'] * len(ids))
    params = list(updates.values()) + ids
    
    cursor.execute(f"UPDATE hosts SET {set_clause} WHERE id IN ({placeholders})", params)
    updated = cursor.rowcount
    conn.commit()
    cursor.close()
    conn.close()
    
    return jsonify({'success': True, 'message': f'Updated {updated} hosts', 'updated': updated})

@app.route('/api/hosts/batch-set-ssh', methods=['POST'])
@require_login
def batch_set_ssh():
    """批量设置主机的 SSH 配置"""
    data = request.get_json()
    ids = data.get('ids', [])
    
    if not ids:
        return jsonify({'success': False, 'message': '未选择主机'}), 400
    
    ssh_port = data.get('ssh_port', 22)
    ssh_user = data.get('ssh_user', 'root')
    ssh_password = data.get('ssh_password', '')
    ssh_key_path = data.get('ssh_key_path', '')
    
    if not ssh_password and not ssh_key_path:
        return jsonify({'success': False, 'message': '请提供 SSH 密码或密钥路径'}), 400
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # 构建更新 SQL
        if ssh_password:
            encrypted_password = encrypt_credential(ssh_password)
            update_sql = """
                UPDATE hosts SET 
                    ssh_port = %s,
                    ssh_user = %s,
                    ssh_password = %s,
                    ssh_key_path = %s
                WHERE id IN (%s)
            """
            placeholders = ','.join(['%s'] * len(ids))
            params = [ssh_port, ssh_user, encrypted_password, ssh_key_path] + ids
        else:
            update_sql = """
                UPDATE hosts SET 
                    ssh_port = %s,
                    ssh_user = %s,
                    ssh_key_path = %s
                WHERE id IN (%s)
            """
            placeholders = ','.join(['%s'] * len(ids))
            params = [ssh_port, ssh_user, ssh_key_path] + ids
        
        cursor.execute(update_sql % placeholders, params)
        updated = cursor.rowcount
        conn.commit()
        
        return jsonify({
            'success': True, 
            'message': f'已为 {updated} 台主机设置 SSH 配置',
            'updated': updated
        })
    except Exception as e:
        logger.error(f"批量设置 SSH 失败：{str(e)}")
        return jsonify({'success': False, 'message': f'批量设置失败：{str(e)}'}), 500
    finally:
        cursor.close()
        conn.close()

@app.route('/api/hosts/batch-collect', methods=['POST'])
@require_login
def batch_collect():
    """批量采集主机信息"""
    data = request.get_json()
    ids = data.get('ids', [])
    
    if not ids:
        return jsonify({'success': False, 'message': '未选择主机'}), 400
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    results = {
        'success': 0,
        'failed': 0,
        'details': []
    }
    
    for host_id in ids:
        try:
            # 获取主机信息
            cursor.execute("SELECT * FROM hosts WHERE id = %s", (host_id,))
            host = cursor.fetchone()
            
            if not host:
                results['details'].append({
                    'id': host_id,
                    'success': False,
                    'message': '主机不存在'
                })
                results['failed'] += 1
                continue
            
            # 检查 SSH 配置
            ssh_port = host.get('ssh_port') or 22
            ssh_user = host.get('ssh_user') or 'root'
            ssh_key_path = host.get('ssh_key_path')
            ssh_password = None
            
            if host.get('ssh_password'):
                try:
                    ssh_password = decrypt_credential(host['ssh_password'])
                except Exception as e:
                    logger.error(f"解密密码失败：{str(e)}")
            
            if not ssh_password and not ssh_key_path:
                results['details'].append({
                    'id': host_id,
                    'hostname': host['hostname'],
                    'success': False,
                    'message': '未配置 SSH 密码或密钥'
                })
                results['failed'] += 1
                continue
            
            # 创建采集器
            collector = HostCollector(
                host=host['ip_address'],
                port=ssh_port,
                username=ssh_user,
                password=ssh_password,
                key_file=ssh_key_path
            )
            
            result = collector.collect_all()
            
            if not result['success']:
                results['details'].append({
                    'id': host_id,
                    'hostname': host['hostname'],
                    'success': False,
                    'message': result['message']
                })
                results['failed'] += 1
                continue
            
            # 更新数据库
            basic = result['basic']
            networks = result['networks']
            disks = result['disks']
            
            cursor.execute("""
                UPDATE hosts SET 
                    hostname = %s,
                    ip_address = %s,
                    os = %s,
                    cpu_cores = %s,
                    memory_gb = %s,
                    disk_gb = %s,
                    last_collected_at = NOW()
                WHERE id = %s
            """, (
                basic.get('hostname', ''),
                basic.get('ip_address', ''),
                basic.get('os', ''),
                basic.get('cpu_cores', 0),
                basic.get('memory_gb', 0),
                basic.get('disk_gb', 0),
                host_id
            ))
            
            # 更新网卡信息
            cursor.execute("DELETE FROM host_networks WHERE host_id = %s", (host_id,))
            for net in networks:
                cursor.execute("""
                    INSERT INTO host_networks (host_id, device_name, mac_address, ip_address, netmask, gateway, status, speed, mtu)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (host_id, net.get('device_name'), net.get('mac_address'), net.get('ip_address'),
                      net.get('netmask'), net.get('gateway'), net.get('status', 'up'),
                      net.get('speed'), net.get('mtu', 1500)))
            
            # 更新磁盘信息
            cursor.execute("DELETE FROM host_disks WHERE host_id = %s", (host_id,))
            for disk in disks:
                cursor.execute("""
                    INSERT INTO host_disks (host_id, device_name, mount_point, disk_type, total_gb, used_gb, free_gb, usage_percent, fs_type, status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (host_id, disk.get('device_name'), disk.get('mount_point'), disk.get('disk_type', 'hdd'),
                      disk.get('total_gb'), disk.get('used_gb'), disk.get('free_gb'),
                      disk.get('usage_percent'), disk.get('fs_type'), disk.get('status', 'normal')))
            
            results['details'].append({
                'id': host_id,
                'hostname': host['hostname'],
                'success': True,
                'message': f'采集成功：{len(networks)} 个网卡，{len(disks)} 个磁盘'
            })
            results['success'] += 1
            
        except Exception as e:
            logger.error(f"批量采集主机 {host_id} 失败：{str(e)}")
            results['details'].append({
                'id': host_id,
                'success': False,
                'message': str(e)
            })
            results['failed'] += 1
    
    conn.commit()
    cursor.close()
    conn.close()
    
    return jsonify({
        'success': True,
        'message': f'批量采集完成：成功 {results["success"]} 台，失败 {results["failed"]} 台',
        'results': results
    })
@require_login
def export_hosts():
    """Export hosts as CSV"""
    status = request.args.get('status')
    environment = request.args.get('environment')
    search = request.args.get('search')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    query = "SELECT * FROM hosts WHERE 1=1"
    params = []
    
    if status:
        query += " AND status = %s"
        params.append(status)
    if environment:
        query += " AND environment = %s"
        params.append(environment)
    if search:
        query += " AND (hostname LIKE %s OR ip_address LIKE %s OR owner LIKE %s)"
        search_pattern = f"%{search}%"
        params.extend([search_pattern, search_pattern, search_pattern])
    
    query += " ORDER BY created_at DESC"
    
    cursor.execute(query, params)
    hosts = cursor.fetchall()
    cursor.close()
    conn.close()
    
    # Generate CSV
    import csv
    import io
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'Hostname', 'IP Address', 'OS', 'CPU Cores', 'Memory GB', 
                     'Disk GB', 'Status', 'Environment', 'Location', 'Owner', 'Created At'])
    
    for host in hosts:
        writer.writerow([
            host['id'], host['hostname'], host['ip_address'], host.get('os', ''),
            host.get('cpu_cores', 0), float(host.get('memory_gb', 0)) if host.get('memory_gb') else 0,
            float(host.get('disk_gb', 0)) if host.get('disk_gb') else 0,
            host['status'], host['environment'], host.get('location', ''),
            host.get('owner', ''), host['created_at'].strftime('%Y-%m-%d %H:%M:%S') if host.get('created_at') else ''
        ])
    
    return output.getvalue(), 200, {
        'Content-Type': 'text/csv',
        'Content-Disposition': 'attachment; filename=cmdb_hosts.csv'
    }

@app.route('/api/hosts/import', methods=['POST'])
@require_login
def import_hosts():
    """Import hosts from CSV"""
    if 'file' not in request.files:
        return jsonify({'success': False, 'message': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'message': 'No file selected'}), 400
    
    import csv
    import io
    
    try:
        content = file.read().decode('utf-8')
        reader = csv.DictReader(io.StringIO(content))
        
        # 获取批量 SSH 配置参数（可选）
        ssh_port = request.form.get('ssh_port', 22, type=int)
        ssh_user = request.form.get('ssh_user', 'root')
        ssh_password = request.form.get('ssh_password', '')
        ssh_key_path = request.form.get('ssh_key_path', '')
        save_credentials = request.form.get('save_credentials', 'false').lower() == 'true'
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        imported = 0
        errors = []
        host_ids = []
        
        for i, row in enumerate(reader, start=2):  # Start at 2 (1 is header)
            try:
                if not row.get('Hostname') or not row.get('IP Address'):
                    errors.append(f"Row {i}: Missing required fields")
                    continue
                
                cursor.execute("""
                    INSERT INTO hosts (hostname, ip_address, os, cpu_cores, memory_gb, disk_gb,
                                      status, environment, location, owner,
                                      ssh_port, ssh_user, ssh_password, ssh_key_path)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    row.get('Hostname', ''),
                    row.get('IP Address', ''),
                    row.get('OS', ''),
                    int(row.get('CPU Cores', 0) or 0),
                    float(row.get('Memory GB', 0) or 0),
                    float(row.get('Disk GB', 0) or 0),
                    row.get('Status', 'online'),
                    row.get('Environment', 'production'),
                    row.get('Location', ''),
                    row.get('Owner', ''),
                    ssh_port if save_credentials else None,
                    ssh_user if save_credentials else None,
                    encrypt_credential(ssh_password) if save_credentials and ssh_password else None,
                    ssh_key_path if save_credentials else None
                ))
                host_ids.append(cursor.lastrowid)
                imported += 1
            except Exception as e:
                errors.append(f"Row {i}: {str(e)}")
        
        conn.commit()
        cursor.close()
        conn.close()
        
        result = {
            'success': True, 
            'imported': imported, 
            'message': f'Imported {imported} hosts',
            'host_ids': host_ids
        }
        if errors:
            result['errors'] = errors[:10]  # Limit errors shown
            result['message'] = f'Imported {imported} hosts with {len(errors)} errors'
        
        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'message': f'Import failed: {str(e)}'}), 500

@app.route('/api/stats', methods=['GET'])
@require_login
def get_stats():
    """Get statistics"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    stats = {}
    
    # Total hosts
    cursor.execute("SELECT COUNT(*) as count FROM hosts")
    stats['total'] = cursor.fetchone()['count']
    
    # By status
    cursor.execute("SELECT status, COUNT(*) as count FROM hosts GROUP BY status")
    stats['by_status'] = {row['status']: row['count'] for row in cursor.fetchall()}
    
    # By environment
    cursor.execute("SELECT environment, COUNT(*) as count FROM hosts GROUP BY environment")
    stats['by_environment'] = {row['environment']: row['count'] for row in cursor.fetchall()}
    
    cursor.close()
    conn.close()
    
    return jsonify({'success': True, 'data': stats})

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'service': 'CMDB API'})


# ========== 认证相关 API ==========
@app.route('/api/auth/login', methods=['POST'])
def login():
    """用户登录"""
    data = request.get_json() or {}
    username = data.get('username', '').strip()
    password = data.get('password', '')
    
    if not username or not password:
        return jsonify({'success': False, 'message': '用户名和密码不能为空'}), 400
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 查询用户
    cursor.execute("""
        SELECT id, username, password_hash, role, is_active, last_login_at
        FROM users WHERE username = %s
    """, (username,))
    user = cursor.fetchone()
    
    if not user:
        cursor.close()
        conn.close()
        return jsonify({'success': False, 'message': '用户名或密码错误'}), 401
    
    # 验证密码
    if not verify_password(password, user['password_hash']):
        cursor.close()
        conn.close()
        return jsonify({'success': False, 'message': '用户名或密码错误'}), 401
    
    # 检查用户是否活跃
    if not user['is_active']:
        cursor.close()
        conn.close()
        return jsonify({'success': False, 'message': '用户已被禁用'}), 403
    
    # 创建 session
    ip_address = request.remote_addr or ''
    user_agent = request.headers.get('User-Agent', '')[:255]
    token = create_session(conn, user['id'], ip_address, user_agent)
    
    # 更新最后登录时间
    cursor.execute("UPDATE users SET last_login_at = NOW() WHERE id = %s", (user['id'],))
    conn.commit()
    
    cursor.close()
    conn.close()
    
    # 设置 Cookie
    response = make_response(jsonify({
        'success': True,
        'message': '登录成功',
        'user': {
            'id': user['id'],
            'username': user['username'],
            'role': user['role']
        }
    }))
    
    response.set_cookie(
        SESSION_COOKIE_NAME,
        token,
        max_age=SESSION_DURATION,
        httponly=True,
        samesite='Lax'
    )
    
    return response


@app.route('/api/auth/logout', methods=['POST'])
@require_login
def logout():
    """用户登出"""
    token = request.cookies.get(SESSION_COOKIE_NAME) or request.headers.get('X-Session-Token')
    
    if token:
        conn = get_db_connection()
        invalidate_session(conn, token)
        conn.close()
    
    response = make_response(jsonify({'success': True, 'message': '已登出'}))
    response.delete_cookie(SESSION_COOKIE_NAME)
    return response


@app.route('/api/auth/register', methods=['POST'])
def register():
    """用户注册（仅允许管理员创建或开启注册）"""
    data = request.get_json() or {}
    username = data.get('username', '').strip()
    password = data.get('password', '')
    email = data.get('email', '').strip()
    
    if not username or not password:
        return jsonify({'success': False, 'message': '用户名和密码不能为空'}), 400
    
    if len(username) < 3:
        return jsonify({'success': False, 'message': '用户名至少 3 个字符'}), 400
    
    if len(password) < 6:
        return jsonify({'success': False, 'message': '密码至少 6 个字符'}), 400
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # 检查用户名是否存在
        cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
        if cursor.fetchone():
            cursor.close()
            conn.close()
            return jsonify({'success': False, 'message': '用户名已存在'}), 400
        
        # 创建用户
        password_hash = hash_password(password)
        cursor.execute("""
            INSERT INTO users (username, password_hash, email)
            VALUES (%s, %s, %s)
        """, (username, password_hash, email or None))
        conn.commit()
        
        user_id = cursor.lastrowid
        cursor.execute("SELECT id, username, email, role FROM users WHERE id = %s", (user_id,))
        user = cursor.fetchone()
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': '注册成功',
            'user': user
        }), 201
        
    except Exception as e:
        cursor.close()
        conn.close()
        return jsonify({'success': False, 'message': f'注册失败：{str(e)}'}), 500


@app.route('/api/auth/me', methods=['GET'])
@require_login
def get_current_user():
    """获取当前登录用户信息"""
    return jsonify({
        'success': True,
        'user': g.current_user
    })


@app.route('/api/auth/change-password', methods=['POST'])
@require_login
def change_password():
    """修改密码"""
    data = request.get_json() or {}
    old_password = data.get('old_password', '')
    new_password = data.get('new_password', '')
    
    if not old_password or not new_password:
        return jsonify({'success': False, 'message': '请提供旧密码和新密码'}), 400
    
    if len(new_password) < 6:
        return jsonify({'success': False, 'message': '新密码至少 6 个字符'}), 400
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 获取当前用户密码
    cursor.execute("SELECT password_hash FROM users WHERE id = %s", (g.current_user['id'],))
    user = cursor.fetchone()
    
    if not user or not verify_password(old_password, user['password_hash']):
        cursor.close()
        conn.close()
        return jsonify({'success': False, 'message': '旧密码错误'}), 401
    
    # 更新密码
    new_password_hash = hash_password(new_password)
    cursor.execute("UPDATE users SET password_hash = %s WHERE id = %s", (new_password_hash, g.current_user['id']))
    conn.commit()
    cursor.close()
    conn.close()
    
    return jsonify({'success': True, 'message': '密码修改成功'})


@app.route('/api/auth/sessions', methods=['GET'])
@require_login
def get_user_sessions():
    """获取当前用户的活跃 session 列表"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, ip_address, user_agent, created_at, expires_at, last_activity
        FROM sessions
        WHERE user_id = %s AND is_valid = 1 AND expires_at > NOW()
        ORDER BY last_activity DESC
    """, (g.current_user['id'],))
    sessions = cursor.fetchall()
    cursor.close()
    conn.close()
    
    # 格式化返回
    for s in sessions:
        s['created_at'] = s['created_at'].strftime('%Y-%m-%d %H:%M:%S') if s['created_at'] else None
        s['expires_at'] = s['expires_at'].strftime('%Y-%m-%d %H:%M:%S') if s['expires_at'] else None
        s['last_activity'] = s['last_activity'].strftime('%Y-%m-%d %H:%M:%S') if s['last_activity'] else None
        # 隐藏部分 user_agent
        if s['user_agent']:
            s['user_agent'] = s['user_agent'][:50] + '...' if len(s['user_agent']) > 50 else s['user_agent']
    
    return jsonify({'success': True, 'sessions': sessions})


@app.route('/api/auth/sessions/<int:session_id>', methods=['DELETE'])
@require_login
def revoke_session(session_id):
    """撤销指定 session"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 确保只能撤销自己的 session
    cursor.execute("""
        UPDATE sessions SET is_valid = 0
        WHERE id = %s AND user_id = %s
    """, (session_id, g.current_user['id']))
    affected = cursor.rowcount
    conn.commit()
    cursor.close()
    conn.close()
    
    if affected > 0:
        return jsonify({'success': True, 'message': 'Session 已撤销'})
    else:
        return jsonify({'success': False, 'message': 'Session 不存在'}), 404


@app.route('/api/auth/cleanup', methods=['POST'])
@require_login
def cleanup_sessions():
    """清理过期 session（仅管理员）"""
    if g.current_user.get('role') != 'admin':
        return jsonify({'success': False, 'message': '权限不足'}), 403
    
    conn = get_db_connection()
    cleaned = cleanup_expired_sessions(conn)
    conn.close()
    
    return jsonify({'success': True, 'message': f'清理了 {cleaned} 个过期 session'})

# ========== 主机信息采集 ==========
@app.route('/api/hosts/<int:host_id>/test-connection', methods=['POST'])
@require_login
def test_ssh_connection(host_id):
    """测试 SSH 连接"""
    data = request.get_json() or {}
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM hosts WHERE id = %s", (host_id,))
    host = cursor.fetchone()
    cursor.close()
    conn.close()
    
    if not host:
        return jsonify({'success': False, 'message': '主机不存在'}), 404
    
    # 使用表单提供的 SSH 信息，或使用数据库中保存的
    ssh_port = data.get('ssh_port') or host.get('ssh_port') or 22
    ssh_user = data.get('ssh_user') or host.get('ssh_user') or 'root'
    ssh_key_path = data.get('ssh_key_path') or host.get('ssh_key_path')
    
    # 密码处理：优先使用表单提供的，否则使用数据库中的（需要解密）
    ssh_password = data.get('ssh_password')
    if not ssh_password and host.get('ssh_password'):
        try:
            ssh_password = decrypt_credential(host['ssh_password'])
        except Exception as e:
            logger.error(f"解密密码失败：{str(e)}")
            return jsonify({'success': False, 'message': '密码解密失败'}), 500
    
    collector = HostCollector(
        host=host['ip_address'],
        port=ssh_port,
        username=ssh_user,
        password=ssh_password,
        key_file=ssh_key_path
    )
    
    success, message = collector.connect()
    collector.close()
    
    return jsonify({
        'success': success,
        'message': message
    })

# ========== 主机状态检测 ==========
@app.route('/api/hosts/<int:host_id>/check-status', methods=['POST'])
@require_login
def check_single_host_status(host_id):
    """检测单台主机状态"""
    data = request.get_json() or {}
    method = data.get('method', 'auto')  # auto | ping | ssh
    update_db = data.get('update_db', True)  # 是否更新数据库
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM hosts WHERE id = %s", (host_id,))
    host = cursor.fetchone()
    cursor.close()
    conn.close()
    
    if not host:
        return jsonify({'success': False, 'message': '主机不存在'}), 404
    
    # 获取 SSH 信息
    ssh_port = host.get('ssh_port') or 22
    ssh_user = host.get('ssh_user') or 'root'
    ssh_key_path = host.get('ssh_key_path')
    ssh_password = None
    
    if host.get('ssh_password'):
        try:
            ssh_password = decrypt_credential(host['ssh_password'])
        except Exception as e:
            logger.error(f"解密密码失败：{str(e)}")
    
    # 检测状态
    result = check_host_status(
        host_id=host_id,
        ip_address=host['ip_address'],
        ssh_port=ssh_port,
        ssh_user=ssh_user,
        ssh_password=ssh_password,
        ssh_key_path=ssh_key_path,
        method=method
    )
    
    # 更新数据库
    if update_db and result['success']:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE hosts SET 
                status = %s,
                last_collected_at = NOW()
            WHERE id = %s
        """, (result['status'], host_id))
        conn.commit()
        cursor.close()
        conn.close()
    
    return jsonify({
        'success': True,
        'data': result
    })


@app.route('/api/hosts/batch-check-status', methods=['POST'])
@require_login
def batch_check_status():
    """批量检测主机状态"""
    data = request.get_json() or {}
    ids = data.get('ids', [])
    method = data.get('method', 'auto')
    update_db = data.get('update_db', True)
    
    if not ids:
        return jsonify({'success': False, 'message': '未选择主机'}), 400
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 获取所有选中主机的信息
    placeholders = ','.join(['%s'] * len(ids))
    cursor.execute(f"SELECT * FROM hosts WHERE id IN ({placeholders})", ids)
    hosts = cursor.fetchall()
    
    results = {
        'online': 0,
        'offline': 0,
        'details': []
    }
    
    updates = []  # 批量更新数据
    
    for host in hosts:
        # 获取 SSH 信息
        ssh_port = host.get('ssh_port') or 22
        ssh_user = host.get('ssh_user') or 'root'
        ssh_key_path = host.get('ssh_key_path')
        ssh_password = None
        
        if host.get('ssh_password'):
            try:
                ssh_password = decrypt_credential(host['ssh_password'])
            except Exception as e:
                logger.error(f"解密密码失败：{str(e)}")
        
        # 检测状态
        result = check_host_status(
            host_id=host['id'],
            ip_address=host['ip_address'],
            ssh_port=ssh_port,
            ssh_user=ssh_user,
            ssh_password=ssh_password,
            ssh_key_path=ssh_key_path,
            method=method
        )
        
        if result['status'] == 'online':
            results['online'] += 1
        else:
            results['offline'] += 1
        
        results['details'].append({
            'id': host['id'],
            'hostname': host['hostname'],
            'ip_address': host['ip_address'],
            'status': result['status'],
            'message': result['message'],
            'method': result['method']
        })
        
        # 准备批量更新
        if update_db:
            updates.append((result['status'], host['id']))
    
    # 批量更新数据库
    if update_db and updates:
        cursor.executemany("""
            UPDATE hosts SET 
                status = %s,
                last_collected_at = NOW()
            WHERE id = %s
        """, updates)
        conn.commit()
    
    cursor.close()
    conn.close()
    
    return jsonify({
        'success': True,
        'message': f'检测完成：在线 {results["online"]} 台，离线 {results["offline"]} 台',
        'results': results
    })


@app.route('/api/hosts/<int:host_id>/collect', methods=['POST'])
@require_login
def collect_host_info(host_id):
    """采集主机信息"""
    data = request.get_json() or {}
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM hosts WHERE id = %s", (host_id,))
    host = cursor.fetchone()
    cursor.close()
    conn.close()
    
    if not host:
        return jsonify({'success': False, 'message': '主机不存在'}), 404
    
    logger.info(f"开始采集主机 {host['hostname']} (ID: {host_id})")
    
    # 使用表单提供的 SSH 信息，或使用数据库中保存的
    ssh_port = data.get('ssh_port') or host.get('ssh_port') or 22
    ssh_user = data.get('ssh_user') or host.get('ssh_user') or 'root'
    ssh_key_path = data.get('ssh_key_path') or host.get('ssh_key_path')
    
    # 密码处理：优先使用表单提供的，否则使用数据库中的（需要解密）
    ssh_password = data.get('ssh_password')
    if not ssh_password and host.get('ssh_password'):
        try:
            ssh_password = decrypt_credential(host['ssh_password'])
        except Exception as e:
            logger.error(f"解密密码失败：{str(e)}")
            return jsonify({'success': False, 'message': '密码解密失败'}), 500
    
    # 检查是否有有效的认证方式
    if not ssh_password and not ssh_key_path:
        logger.warning(f"主机 {host['hostname']} 没有配置 SSH 密码或密钥")
        return jsonify({'success': False, 'message': '未配置 SSH 密码或密钥，请先配置 SSH 连接信息'}), 400
    
    logger.info(f"SSH 连接信息：{ssh_user}@{host['ip_address']}:{ssh_port}, 密钥：{ssh_key_path is not None}, 密码：{'已配置' if ssh_password else '未配置'}")
    
    # 是否保存 SSH 密码到数据库
    save_credentials = data.get('save_credentials', False)
    
    collector = HostCollector(
        host=host['ip_address'],
        port=ssh_port,
        username=ssh_user,
        password=ssh_password,
        key_file=ssh_key_path
    )
    
    logger.info(f"开始 SSH 连接和采集...")
    result = collector.collect_all()
    logger.info(f"采集结果：success={result['success']}, message={result['message']}")
    
    if not result['success']:
        return jsonify({
            'success': False,
            'message': result['message']
        })
    
    # 更新主机基本信息
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        basic = result['basic']
        networks = result['networks']
        disks = result['disks']
        
        # 更新主机基本信息（包括 hostname 和 ip_address）
        update_sql = """
            UPDATE hosts SET 
                hostname = %s,
                ip_address = %s,
                os = %s,
                cpu_cores = %s,
                memory_gb = %s,
                disk_gb = %s,
                ssh_port = %s,
                ssh_user = %s,
                last_collected_at = NOW()
            WHERE id = %s
        """
        update_params = [
            basic.get('hostname', ''),
            basic.get('ip_address', ''),
            basic.get('os', ''),
            basic.get('cpu_cores', 0),
            basic.get('memory_gb', 0),
            basic.get('disk_gb', 0),
            ssh_port,
            ssh_user,
            host_id
        ]
        
        # 如果选择保存凭证且提供了密码，使用加密存储
        if save_credentials and ssh_password:
            try:
                encrypted_password = encrypt_credential(ssh_password)
                update_sql = """
                    UPDATE hosts SET 
                        hostname = %s,
                        ip_address = %s,
                        os = %s,
                        cpu_cores = %s,
                        memory_gb = %s,
                        disk_gb = %s,
                        ssh_port = %s,
                        ssh_user = %s,
                        ssh_password = %s,
                        last_collected_at = NOW()
                    WHERE id = %s
                """
                update_params = [
                    basic.get('hostname', ''),
                    basic.get('ip_address', ''),
                    basic.get('os', ''),
                    basic.get('cpu_cores', 0),
                    basic.get('memory_gb', 0),
                    basic.get('disk_gb', 0),
                    ssh_port,
                    ssh_user,
                    encrypted_password,
                    host_id
                ]
            except Exception as e:
                logger.error(f"加密密码失败：{str(e)}")
                return jsonify({'success': False, 'message': '密码加密失败'}), 500
        
        cursor.execute(update_sql, update_params)
        
        # 清空旧的网卡信息，插入新的
        cursor.execute("DELETE FROM host_networks WHERE host_id = %s", (host_id,))
        for net in networks:
            cursor.execute("""
                INSERT INTO host_networks (host_id, device_name, mac_address, ip_address, netmask, gateway, status, speed, mtu)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (host_id, net.get('device_name'), net.get('mac_address'), net.get('ip_address'),
                  net.get('netmask'), net.get('gateway'), net.get('status', 'up'),
                  net.get('speed'), net.get('mtu', 1500)))
        
        # 清空旧的磁盘信息，插入新的
        cursor.execute("DELETE FROM host_disks WHERE host_id = %s", (host_id,))
        for disk in disks:
            cursor.execute("""
                INSERT INTO host_disks (host_id, device_name, mount_point, disk_type, total_gb, used_gb, free_gb, usage_percent, fs_type, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (host_id, disk.get('device_name'), disk.get('mount_point'), disk.get('disk_type', 'hdd'),
                  disk.get('total_gb'), disk.get('used_gb'), disk.get('free_gb'),
                  disk.get('usage_percent'), disk.get('fs_type'), disk.get('status', 'normal')))
        
        conn.commit()
        
        return jsonify({
            'success': True,
            'message': result['message'],
            'data': {
                'basic': basic,
                'networks_count': len(networks),
                'disks_count': len(disks)
            }
        })
        
    except Exception as e:
        conn.rollback()
        return jsonify({
            'success': False,
            'message': f'保存采集结果失败：{str(e)}'
        }), 500
    finally:
        cursor.close()
        conn.close()

# ========== 网卡管理 ==========
@app.route('/api/hosts/<int:host_id>/networks', methods=['GET'])
@require_login
def get_host_networks(host_id):
    """Get host network interfaces"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM host_networks WHERE host_id = %s ORDER BY device_name", (host_id,))
    networks = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify({'success': True, 'data': networks})

@app.route('/api/hosts/<int:host_id>/networks', methods=['POST'])
@require_login
def create_network(host_id):
    """Add network interface"""
    data = request.get_json()
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO host_networks (host_id, device_name, mac_address, ip_address, netmask, gateway, status, speed, mtu)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (host_id, data.get('device_name'), data.get('mac_address'), data.get('ip_address'),
              data.get('netmask'), data.get('gateway'), data.get('status', 'up'),
              data.get('speed'), data.get('mtu', 1500)))
        conn.commit()
        network_id = cursor.lastrowid
        cursor.execute("SELECT * FROM host_networks WHERE id = %s", (network_id,))
        network = cursor.fetchone()
        return jsonify({'success': True, 'data': network})
    finally:
        cursor.close()
        conn.close()

@app.route('/api/networks/<int:net_id>', methods=['PUT'])
@require_login
def update_network(net_id):
    """Update network interface"""
    data = request.get_json()
    conn = get_db_connection()
    cursor = conn.cursor()
    fields = ['device_name', 'mac_address', 'ip_address', 'netmask', 'gateway', 'status', 'speed', 'mtu']
    updates = []
    params = []
    for f in fields:
        if f in data:
            updates.append(f"{f} = %s")
            params.append(data[f])
    params.append(net_id)
    cursor.execute(f"UPDATE host_networks SET {', '.join(updates)} WHERE id = %s", params)
    conn.commit()
    cursor.execute("SELECT * FROM host_networks WHERE id = %s", (net_id,))
    network = cursor.fetchone()
    cursor.close()
    conn.close()
    return jsonify({'success': True, 'data': network})

@app.route('/api/networks/<int:net_id>', methods=['DELETE'])
@require_login
def delete_network(net_id):
    """Delete network interface"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM host_networks WHERE id = %s", (net_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'success': True, 'message': 'Deleted'})

# ========== 磁盘挂载管理 ==========
@app.route('/api/hosts/<int:host_id>/disks', methods=['GET'])
@require_login
def get_host_disks(host_id):
    """Get host disk mounts"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM host_disks WHERE host_id = %s ORDER BY mount_point", (host_id,))
    disks = cursor.fetchall()
    for disk in disks:
        if disk.get('total_gb'): disk['total_gb'] = float(disk['total_gb'])
        if disk.get('used_gb'): disk['used_gb'] = float(disk['used_gb'])
        if disk.get('free_gb'): disk['free_gb'] = float(disk['free_gb'])
    cursor.close()
    conn.close()
    return jsonify({'success': True, 'data': disks})

@app.route('/api/hosts/<int:host_id>/disks', methods=['POST'])
@require_login
def create_disk(host_id):
    """Add disk mount"""
    data = request.get_json()
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO host_disks (host_id, device_name, mount_point, disk_type, total_gb, used_gb, free_gb, usage_percent, fs_type, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (host_id, data.get('device_name'), data.get('mount_point'), data.get('disk_type', 'hdd'),
              data.get('total_gb'), data.get('used_gb'), data.get('free_gb'),
              data.get('usage_percent'), data.get('fs_type'), data.get('status', 'normal')))
        conn.commit()
        disk_id = cursor.lastrowid
        cursor.execute("SELECT * FROM host_disks WHERE id = %s", (disk_id,))
        disk = cursor.fetchone()
        if disk.get('total_gb'): disk['total_gb'] = float(disk['total_gb'])
        if disk.get('used_gb'): disk['used_gb'] = float(disk['used_gb'])
        if disk.get('free_gb'): disk['free_gb'] = float(disk['free_gb'])
        return jsonify({'success': True, 'data': disk})
    finally:
        cursor.close()
        conn.close()

@app.route('/api/disks/<int:disk_id>', methods=['PUT'])
@require_login
def update_disk(disk_id):
    """Update disk mount"""
    data = request.get_json()
    conn = get_db_connection()
    cursor = conn.cursor()
    fields = ['device_name', 'mount_point', 'disk_type', 'total_gb', 'used_gb', 'free_gb', 'usage_percent', 'fs_type', 'status']
    updates = []
    params = []
    for f in fields:
        if f in data:
            updates.append(f"{f} = %s")
            params.append(data.get(f))
    params.append(disk_id)
    cursor.execute(f"UPDATE host_disks SET {', '.join(updates)} WHERE id = %s", params)
    conn.commit()
    cursor.execute("SELECT * FROM host_disks WHERE id = %s", (disk_id,))
    disk = cursor.fetchone()
    if disk.get('total_gb'): disk['total_gb'] = float(disk['total_gb'])
    if disk.get('used_gb'): disk['used_gb'] = float(disk['used_gb'])
    if disk.get('free_gb'): disk['free_gb'] = float(disk['free_gb'])
    cursor.close()
    conn.close()
    return jsonify({'success': True, 'data': disk})

@app.route('/api/disks/<int:disk_id>', methods=['DELETE'])
@require_login
def delete_disk(disk_id):
    """Delete disk mount"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM host_disks WHERE id = %s", (disk_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'success': True, 'message': 'Deleted'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
