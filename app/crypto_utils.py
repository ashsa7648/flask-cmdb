#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
加密工具模块
使用 Fernet 对称加密保护敏感数据（SSH 密码、密钥等）
"""

import os
import base64
import logging
from typing import Optional
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

logger = logging.getLogger(__name__)


class CredentialCrypto:
    """凭证加密工具类"""
    
    def __init__(self, key: Optional[bytes] = None):
        """
        初始化加密器
        
        Args:
            key: 加密密钥（32 字节），如果为 None 则从环境变量读取
        """
        if key is None:
            # 从环境变量读取密钥
            key_str = os.environ.get('CMDB_ENCRYPTION_KEY')
            if not key_str:
                # 尝试从密钥文件读取
                key_file = os.environ.get('CMDB_ENCRYPTION_KEY_FILE', '/data/cmdb/app/.encryption_key')
                if os.path.exists(key_file):
                    with open(key_file, 'rb') as f:
                        key_str = f.read().strip().decode('utf-8')
                else:
                    raise ValueError(
                        "未找到加密密钥！请设置环境变量 CMDB_ENCRYPTION_KEY 或创建密钥文件。\n"
                        "生成新密钥：python3.9 crypto_utils.py --generate-key"
                    )
            
            # 支持两种格式：原始 32 字节密钥 或 base64 编码的密钥
            try:
                # 尝试 base64 解码
                key = base64.b64decode(key_str)
            except:
                # 直接使用原始密钥
                key = key_str.encode('utf-8') if isinstance(key_str, str) else key_str
        
        if len(key) < 32:
            # 如果密钥不足 32 字节，使用 PBKDF2 派生
            key = self._derive_key(key)
        
        # Fernet 需要 base64 编码的 32 字节密钥
        fernet_key = base64.urlsafe_b64encode(key[:32])
        self.fernet = Fernet(fernet_key)
    
    def _derive_key(self, password: bytes) -> bytes:
        """从密码派生 32 字节密钥"""
        # 使用固定 salt（生产环境应该使用随机 salt 并存储）
        salt = b'cmdb_credential_salt_v1'
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        return kdf.derive(password)
    
    def encrypt(self, plaintext: str) -> str:
        """
        加密明文
        
        Args:
            plaintext: 待加密的明文
            
        Returns:
            base64 编码的密文
        """
        if not plaintext:
            return ''
        
        try:
            encrypted = self.fernet.encrypt(plaintext.encode('utf-8'))
            return base64.b64encode(encrypted).decode('utf-8')
        except Exception as e:
            logger.error(f"加密失败：{str(e)}")
            raise
    
    def decrypt(self, ciphertext: str) -> str:
        """
        解密密文
        
        Args:
            ciphertext: base64 编码的密文
            
        Returns:
            解密后的明文
        """
        if not ciphertext:
            return ''
        
        try:
            # 先 base64 解码
            encrypted = base64.b64decode(ciphertext)
            decrypted = self.fernet.decrypt(encrypted)
            return decrypted.decode('utf-8')
        except Exception as e:
            logger.error(f"解密失败：{str(e)}")
            # 如果是旧数据（base64 明文），尝试直接解码
            try:
                return base64.b64decode(ciphertext).decode('utf-8')
            except:
                return ciphertext  # 返回原文（兼容明文）


# 单例实例
_crypto_instance: Optional[CredentialCrypto] = None


def get_crypto() -> CredentialCrypto:
    """获取加密器单例"""
    global _crypto_instance
    if _crypto_instance is None:
        _crypto_instance = CredentialCrypto()
    return _crypto_instance


def encrypt_credential(plaintext: str) -> str:
    """加密凭证"""
    return get_crypto().encrypt(plaintext)


def decrypt_credential(ciphertext: str) -> str:
    """解密凭证"""
    return get_crypto().decrypt(ciphertext)


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1:
        if sys.argv[1] == '--generate-key':
            # 生成新密钥
            key = Fernet.generate_key()
            key_str = key.decode('utf-8')
            print(f"\n生成的加密密钥:\n{key_str}\n")
            print("请将此密钥保存到安全位置，并设置环境变量:")
            print(f"  export CMDB_ENCRYPTION_KEY='{key_str}'")
            print("或保存到文件:")
            print(f"  echo '{key_str}' > /data/cmdb/app/.encryption_key")
            print("  chmod 600 /data/cmdb/app/.encryption_key\n")
        elif sys.argv[1] == '--test':
            # 测试加密解密
            test_password = "test_password_123"
            print(f"原始密码：{test_password}")
            
            encrypted = encrypt_credential(test_password)
            print(f"加密后：{encrypted}")
            
            decrypted = decrypt_credential(encrypted)
            print(f"解密后：{decrypted}")
            
            if decrypted == test_password:
                print("\n✓ 加密解密测试成功！")
            else:
                print("\n✗ 加密解密测试失败！")
    else:
        print("用法：python3.9 crypto_utils.py [--generate-key|--test]")
