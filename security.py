# 安全工具模块
import hashlib
import secrets
import string
import logging


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PasswordSecurity:
    """密码安全处理类"""
    
    ITERATIONS = 100000
    SALT_LENGTH = 32
    
    @staticmethod
    def generate_salt(length=32):
        """
        生成随机盐值
        
        参数:
            length: 盐值长度
        
        返回:
            十六进制编码的盐值字符串
        """
        salt = secrets.token_bytes(length)
        return salt.hex()
    
    @staticmethod
    def hash_password(password, salt=None):
        """
        使用 PBKDF2 算法哈希密码
        
        参数:
            password: 原始密码
            salt: 盐值，如果为 None 则自动生成
        
        返回:
            (哈希后的密码, 盐值) 元组
        """
        if salt is None:
            salt = PasswordSecurity.generate_salt()
        
        salt_bytes = bytes.fromhex(salt)
        password_bytes = password.encode('utf-8')
        
        hash_result = hashlib.pbkdf2_hmac(
            'sha256',
            password_bytes,
            salt_bytes,
            PasswordSecurity.ITERATIONS
        )
        
        password_hash = hash_result.hex()
        
        return password_hash, salt
    
    @staticmethod
    def verify_password(password, stored_hash, stored_salt):
        """
        验证密码
        
        参数:
            password: 用户输入的密码
            stored_hash: 存储的哈希值
            stored_salt: 存储的盐值
        
        返回:
            验证成功返回 True，否则返回 False
        """
        try:
            computed_hash, _ = PasswordSecurity.hash_password(password, stored_salt)
            return secrets.compare_digest(computed_hash, stored_hash)
        except Exception as e:
            logger.error(f"密码验证失败: {str(e)}")
            return False
    
    @staticmethod
    def generate_secure_password(length=12, include_symbols=True):
        """
        生成安全的随机密码
        
        参数:
            length: 密码长度
            include_symbols: 是否包含特殊字符
        
        返回:
            生成的密码字符串
        """
        if length < 8:
            length = 8
        
        uppercase = string.ascii_uppercase
        lowercase = string.ascii_lowercase
        digits = string.digits
        symbols = '!@#$%^&*()_+-=[]{}|;:,.<>?'
        
        # 确保包含至少一个大写字母、小写字母和数字
        password_chars = [
            secrets.choice(uppercase),
            secrets.choice(lowercase),
            secrets.choice(digits)
        ]
        
        all_chars = uppercase + lowercase + digits
        if include_symbols:
            all_chars += symbols
            password_chars.append(secrets.choice(symbols))
        
        remaining_length = length - len(password_chars)
        password_chars.extend(
            secrets.choice(all_chars) for _ in range(remaining_length)
        )
        
        secrets.SystemRandom().shuffle(password_chars)
        
        return ''.join(password_chars)
    
    @staticmethod
    def check_password_strength(password):
        """
        检查密码强度
        
        参数:
            password: 密码字符串
        
        返回:
            包含强度评分和建议的字典
        """
        score = 0
        suggestions = []
        
        if len(password) < 8:
            suggestions.append("密码长度应至少为8个字符")
        else:
            score += 1
            if len(password) >= 12:
                score += 1
        
        if not any(c.islower() for c in password):
            suggestions.append("密码应包含小写字母")
        else:
            score += 1
        
        if not any(c.isupper() for c in password):
            suggestions.append("密码应包含大写字母")
        else:
            score += 1
        
        if not any(c.isdigit() for c in password):
            suggestions.append("密码应包含数字")
        else:
            score += 1
        
        symbols = set('!@#$%^&*()_+-=[]{}|;:,.<>?')
        if not any(c in symbols for c in password):
            suggestions.append("建议添加特殊字符以增强密码强度")
        else:
            score += 1
        
        if score <= 2:
            strength = "弱"
        elif score <= 4:
            strength = "中"
        else:
            strength = "强"
        
        return {
            'score': score,
            'max_score': 6,
            'strength': strength,
            'suggestions': suggestions
        }


class AuthSecurity:
    """认证安全类"""
    
    FAILED_LOGIN_LIMIT = 5
    LOCKOUT_DURATION_MINUTES = 30
    
    _failed_attempts = {}
    _locked_users = {}
    
    @staticmethod
    def record_failed_login(username):
        """
        记录失败的登录尝试
        
        参数:
            username: 用户名
        """
        now = datetime.now()
        
        if username not in AuthSecurity._failed_attempts:
            AuthSecurity._failed_attempts[username] = []
        
        AuthSecurity._failed_attempts[username].append(now)
        
        AuthSecurity._cleanup_old_attempts(username)
        
        if len(AuthSecurity._failed_attempts[username]) >= AuthSecurity.FAILED_LOGIN_LIMIT:
            AuthSecurity._locked_users[username] = now
            logger.warning(f"用户 '{username}' 因多次登录失败被临时锁定")
    
    @staticmethod
    def _cleanup_old_attempts(username):
        """清理过期的登录尝试记录"""
        if username not in AuthSecurity._failed_attempts:
            return
        
        cutoff = datetime.now() - timedelta(minutes=AuthSecurity.LOCKOUT_DURATION_MINUTES)
        AuthSecurity._failed_attempts[username] = [
            t for t in AuthSecurity._failed_attempts[username] if t > cutoff
        ]
        
        if not AuthSecurity._failed_attempts[username]:
            del AuthSecurity._failed_attempts[username]
    
    @staticmethod
    def is_user_locked(username):
        """
        检查用户是否被锁定
        
        参数:
            username: 用户名
        
        返回:
            被锁定返回 True，否则返回 False
        """
        if username not in AuthSecurity._locked_users:
            return False
        
        lock_time = AuthSecurity._locked_users[username]
        lock_duration = datetime.now() - lock_time
        
        if lock_duration > timedelta(minutes=AuthSecurity.LOCKOUT_DURATION_MINUTES):
            del AuthSecurity._locked_users[username]
            if username in AuthSecurity._failed_attempts:
                del AuthSecurity._failed_attempts[username]
            return False
        
        return True
    
    @staticmethod
    def get_remaining_lock_time(username):
        """
        获取用户剩余锁定时间
        
        参数:
            username: 用户名
        
        返回:
            剩余分钟数，如果未被锁定返回 0
        """
        if not AuthSecurity.is_user_locked(username):
            return 0
        
        lock_time = AuthSecurity._locked_users[username]
        elapsed = datetime.now() - lock_time
        remaining = AuthSecurity.LOCKOUT_DURATION_MINUTES - elapsed.total_seconds() / 60
        
        return max(0, int(remaining))
    
    @staticmethod
    def reset_login_attempts(username):
        """
        重置登录尝试记录（登录成功后调用）
        
        参数:
            username: 用户名
        """
        if username in AuthSecurity._failed_attempts:
            del AuthSecurity._failed_attempts[username]
        if username in AuthSecurity._locked_users:
            del AuthSecurity._locked_users[username]


from datetime import datetime, timedelta


class RolePermission:
    """角色权限管理类"""
    
    ROLES = {
        'admin': {
            'name': '管理员',
            'permissions': [
                'user_manage',
                'recipe_manage',
                'ingredient_manage',
                'purchase_manage',
                'inventory_manage',
                'transaction_manage',
                'statistics_view',
                'hygiene_manage',
                'system_config'
            ]
        },
        'staff': {
            'name': '员工',
            'permissions': [
                'recipe_view',
                'ingredient_view',
                'purchase_view',
                'inventory_view',
                'transaction_manage',
                'statistics_view',
                'hygiene_view'
            ]
        },
        'user': {
            'name': '普通用户',
            'permissions': [
                'recipe_view',
                'self_transaction_view'
            ]
        }
    }
    
    @staticmethod
    def has_permission(role, permission):
        """
        检查角色是否具有某个权限
        
        参数:
            role: 角色名称
            permission: 权限名称
        
        返回:
            有权限返回 True，否则返回 False
        """
        role_config = RolePermission.ROLES.get(role)
        if not role_config:
            return False
        
        return permission in role_config['permissions']
    
    @staticmethod
    def get_role_name(role):
        """
        获取角色显示名称
        
        参数:
            role: 角色名称
        
        返回:
            显示名称
        """
        role_config = RolePermission.ROLES.get(role)
        return role_config['name'] if role_config else role
    
    @staticmethod
    def get_role_permissions(role):
        """
        获取角色的所有权限
        
        参数:
            role: 角色名称
        
        返回:
            权限列表
        """
        role_config = RolePermission.ROLES.get(role)
        return role_config['permissions'] if role_config else []
    
    @staticmethod
    def check_permission_decorator(required_permission):
        """
        权限检查装饰器工厂
        
        参数:
            required_permission: 需要的权限
        
        返回:
            装饰器函数
        """
        def decorator(func):
            def wrapper(self, *args, **kwargs):
                if not hasattr(self, 'current_user') or not self.current_user:
                    logger.warning("权限检查失败：用户未登录")
                    return False, "用户未登录"
                
                role = self.current_user.get('role')
                if not RolePermission.has_permission(role, required_permission):
                    logger.warning(f"权限检查失败：用户角色 '{role}' 没有权限 '{required_permission}'")
                    return False, f"权限不足：需要 '{required_permission}' 权限"
                
                return func(self, *args, **kwargs)
            
            return wrapper
        
        return decorator


if __name__ == '__main__':
    print("="*60)
    print("密码安全模块测试")
    print("="*60)
    
    test_password = "TestPass123!"
    
    print(f"\n原始密码: {test_password}")
    
    strength = PasswordSecurity.check_password_strength(test_password)
    print(f"\n密码强度: {strength['strength']} ({strength['score']}/{strength['max_score']})")
    if strength['suggestions']:
        print("建议:")
        for suggestion in strength['suggestions']:
            print(f"  - {suggestion}")
    
    print("\n" + "-"*60)
    print("测试密码哈希和验证")
    print("-"*60)
    
    password_hash, salt = PasswordSecurity.hash_password(test_password)
    print(f"哈希值: {password_hash[:50]}...")
    print(f"盐值: {salt}")
    
    is_valid = PasswordSecurity.verify_password(test_password, password_hash, salt)
    print(f"\n验证正确密码: {'成功' if is_valid else '失败'}")
    
    is_invalid = PasswordSecurity.verify_password("WrongPass123!", password_hash, salt)
    print(f"验证错误密码: {'成功' if is_invalid else '失败（预期）'}")
    
    print("\n" + "-"*60)
    print("生成随机密码")
    print("-"*60)
    
    for i in range(3):
        random_pass = PasswordSecurity.generate_secure_password(length=12)
        strength = PasswordSecurity.check_password_strength(random_pass)
        print(f"密码 {i+1}: {random_pass} (强度: {strength['strength']})")
    
    print("\n" + "-"*60)
    print("测试角色权限")
    print("-"*60)
    
    test_cases = [
        ('admin', 'user_manage'),
        ('admin', 'system_config'),
        ('staff', 'transaction_manage'),
        ('staff', 'user_manage'),
        ('user', 'recipe_view'),
        ('user', 'transaction_manage')
    ]
    
    for role, permission in test_cases:
        has_perm = RolePermission.has_permission(role, permission)
        role_name = RolePermission.get_role_name(role)
        print(f"{role_name} 是否有 '{permission}' 权限: {'是' if has_perm else '否'}")
    
    print("\n" + "="*60)
    print("测试完成")
    print("="*60)
