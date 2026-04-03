#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
用户认证和 Session 管理模块
"""

import os
import hashlib
import secrets
import time
import logging
from datetime import datetime, timedelta
from functools import wraps
from flask import request, jsonify, g
import pymysql

logger = logging.getLogger(__name__)

# Session 配置
SESSION_DURATION = 3600  # 1 小时（秒）
SESSION_COOKIE_NAME = 'cmdb_session'
SESSION_SECRET_KEY = os.environ.get('CMDB_SESSION_SECRET', secrets.token_hex(32))


def hash_password(password: str) -> str:
    """使用 SHA-256 加盐哈希密码"""
    salt = secrets.token_hex(16)
    pwd_hash = hashlib.sha256((salt + password).encode('utf-8')).hexdigest()
    return f"{salt}:{pwd_hash}"


def verify_password(password: str, stored_hash: str) -> bool:
    """验证密码"""
    try:
        salt, pwd_hash = stored_hash.split(':')
        check_hash = hashlib.sha256((salt + password).encode('utf-8')).hexdigest()
        return check_hash == pwd_hash
    except:
        return False


def generate_session_token() -> str:
    """生成安全的 session token"""
    return secrets.token_urlsafe(32)


def init_db(conn):
    """初始化用户和 session 表"""
    cursor = conn.cursor()
    
    # 创建用户表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(64) UNIQUE NOT NULL,
            password_hash VARCHAR(128) NOT NULL,
            email VARCHAR(128),
            role VARCHAR(20) DEFAULT 'user',
            is_active TINYINT(1) DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_login_at DATETIME
        )
    """)
    
    # 创建 session 表（兼容 MySQL 5.7）
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            token VARCHAR(128) UNIQUE NOT NULL,
            ip_address VARCHAR(45),
            user_agent VARCHAR(255),
            created_at DATETIME,
            expires_at DATETIME NOT NULL,
            last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            is_valid TINYINT(1) DEFAULT 1,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)
    
    # 创建索引（兼容 MariaDB）
    try:
        cursor.execute("CREATE INDEX idx_sessions_token ON sessions(token)")
    except: pass
    try:
        cursor.execute("CREATE INDEX idx_sessions_user_id ON sessions(user_id)")
    except: pass
    try:
        cursor.execute("CREATE INDEX idx_sessions_expires ON sessions(expires_at)")
    except: pass
    
    # 创建默认管理员账户（如果不存在）
    cursor.execute("SELECT id FROM users WHERE username = 'admin'")
    if not cursor.fetchone():
        default_password = 'admin123'  # 首次登录后应修改
        password_hash = hash_password(default_password)
        cursor.execute("""
            INSERT INTO users (username, password_hash, email, role)
            VALUES ('admin', %s, 'admin@cmdb.local', 'admin')
        """, (password_hash,))
        logger.info("已创建默认管理员账户：admin / admin123")
    
    conn.commit()
    cursor.close()


def create_session(conn, user_id: int, ip_address: str = '', user_agent: str = '') -> str:
    """创建新 session"""
    token = generate_session_token()
    now = datetime.now()
    expires_at = now + timedelta(seconds=SESSION_DURATION)
    
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO sessions (user_id, token, ip_address, user_agent, created_at, expires_at, last_activity)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """, (user_id, token, ip_address, user_agent, now, expires_at, now))
    conn.commit()
    cursor.close()
    
    return token


def validate_session(conn, token: str) -> dict:
    """
    验证 session token
    返回：{'valid': bool, 'user': dict or None, 'message': str}
    """
    if not token:
        return {'valid': False, 'user': None, 'message': '未提供 session token'}
    
    cursor = conn.cursor()
    
    # 查询 session 及关联用户
    cursor.execute("""
        SELECT s.id as session_id, s.user_id, s.expires_at, s.last_activity, s.is_valid,
               u.id as user_id, u.username, u.email, u.role, u.is_active
        FROM sessions s
        JOIN users u ON s.user_id = u.id
        WHERE s.token = %s
    """, (token,))
    
    row = cursor.fetchone()
    
    if not row:
        cursor.close()
        return {'valid': False, 'user': None, 'message': '无效的 session'}
    
    # 检查 session 是否有效
    if not row['is_valid']:
        cursor.close()
        return {'valid': False, 'user': None, 'message': 'Session 已失效'}
    
    # 检查是否过期
    if row['expires_at'] < datetime.now():
        # 标记为过期
        cursor.execute("UPDATE sessions SET is_valid = 0 WHERE id = %s", (row['session_id'],))
        conn.commit()
        cursor.close()
        return {'valid': False, 'user': None, 'message': 'Session 已过期'}
    
    # 检查用户是否活跃
    if not row['is_active']:
        cursor.close()
        return {'valid': False, 'user': None, 'message': '用户已被禁用'}
    
    # 更新最后活动时间（延长 session）
    cursor.execute("""
        UPDATE sessions 
        SET last_activity = NOW(), 
            expires_at = NOW() + INTERVAL %s SECOND
        WHERE id = %s
    """, (SESSION_DURATION, row['session_id']))
    conn.commit()
    
    user = {
        'id': row['user_id'],
        'username': row['username'],
        'email': row['email'],
        'role': row['role']
    }
    
    cursor.close()
    return {'valid': True, 'user': user, 'message': 'Session 有效'}


def invalidate_session(conn, token: str) -> bool:
    """使 session 失效（登出）"""
    cursor = conn.cursor()
    cursor.execute("UPDATE sessions SET is_valid = 0 WHERE token = %s", (token,))
    affected = cursor.rowcount
    conn.commit()
    cursor.close()
    return affected > 0


def cleanup_expired_sessions(conn):
    """清理过期的 session"""
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE sessions SET is_valid = 0 
        WHERE expires_at < NOW() AND is_valid = 1
    """)
    cleaned = cursor.rowcount
    conn.commit()
    cursor.close()
    if cleaned > 0:
        logger.info(f"清理了 {cleaned} 个过期 session")
    return cleaned


# Flask 装饰器
def require_login(f):
    """要求登录的装饰器"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        from app import get_db_connection
        
        # 从 Cookie 或 Header 获取 token
        token = request.cookies.get(SESSION_COOKIE_NAME) or \
                request.headers.get('X-Session-Token')
        
        if not token:
            return jsonify({
                'success': False,
                'message': '未登录',
                'require_login': True
            }), 401
        
        conn = get_db_connection()
        result = validate_session(conn, token)
        conn.close()
        
        if not result['valid']:
            return jsonify({
                'success': False,
                'message': result['message'],
                'require_login': True
            }), 401
        
        # 将用户信息存入 Flask g 对象
        g.current_user = result['user']
        return f(*args, **kwargs)
    
    return decorated_function


def optional_login(f):
    """可选登录的装饰器（有登录信息则注入）"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        from app import get_db_connection
        
        token = request.cookies.get(SESSION_COOKIE_NAME) or \
                request.headers.get('X-Session-Token')
        
        if token:
            conn = get_db_connection()
            result = validate_session(conn, token)
            conn.close()
            
            if result['valid']:
                g.current_user = result['user']
            else:
                g.current_user = None
        else:
            g.current_user = None
        
        return f(*args, **kwargs)
    
    return decorated_function
