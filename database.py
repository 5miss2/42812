# 数据库操作模块（优化版）
import sqlite3
import logging
from datetime import datetime
from config import DATABASE_CONFIG
from security import PasswordSecurity


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class Database:
    def __init__(self):
        self.db_path = DATABASE_CONFIG['database']
        self.connection = None
        self.cursor = None
        self._connect()
        self._init_tables()
        self._create_indexes()

    def _connect(self):
        """连接数据库"""
        try:
            self.connection = sqlite3.connect(self.db_path)
            self.connection.row_factory = sqlite3.Row
            self.connection.execute('PRAGMA foreign_keys = ON')
            self.cursor = self.connection.cursor()
            logger.info("数据库连接成功")
        except sqlite3.Error as e:
            logger.error(f"数据库连接失败: {str(e)}")
            raise

    def _close(self):
        """关闭数据库连接"""
        try:
            if self.connection:
                self.connection.close()
                logger.info("数据库连接已关闭")
        except sqlite3.Error as e:
            logger.error(f"关闭数据库连接失败: {str(e)}")

    def _init_tables(self):
        """初始化数据库表"""
        try:
            # 用户表（添加密码盐值字段）
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    password_salt TEXT NOT NULL,
                    role TEXT NOT NULL,  -- admin, staff, user
                    name TEXT NOT NULL,
                    phone TEXT,
                    card_number TEXT UNIQUE,
                    balance REAL DEFAULT 0,
                    status TEXT DEFAULT 'active',
                    last_login_at TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # 菜谱表
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS recipes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    description TEXT,
                    price REAL NOT NULL,
                    category TEXT NOT NULL,  -- 早餐、午餐、晚餐、特色菜
                    ingredients TEXT,  -- JSON格式存储食材列表
                    image_path TEXT,
                    status TEXT DEFAULT 'active',  -- active, inactive
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # 食材表
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS ingredients (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    unit TEXT NOT NULL,  -- 千克、个、包等
                    category TEXT,  -- 蔬菜、肉类、粮油等
                    current_stock REAL DEFAULT 0,
                    min_stock REAL DEFAULT 10,  -- 库存预警阈值
                    unit_price REAL DEFAULT 0,
                    supplier TEXT,
                    supplier_phone TEXT,
                    status TEXT DEFAULT 'active',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # 采购订单表
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS purchase_orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_number TEXT UNIQUE NOT NULL,
                    ingredient_id INTEGER NOT NULL,
                    quantity REAL NOT NULL,
                    unit_price REAL NOT NULL,
                    total_amount REAL NOT NULL,
                    supplier TEXT,
                    order_date TEXT DEFAULT CURRENT_TIMESTAMP,
                    received_date TEXT,
                    status TEXT DEFAULT 'pending',  -- pending, received, cancelled
                    operator_id INTEGER,
                    notes TEXT,
                    FOREIGN KEY (ingredient_id) REFERENCES ingredients (id),
                    FOREIGN KEY (operator_id) REFERENCES users (id)
                )
            ''')

            # 库存变动记录表
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS inventory_transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ingredient_id INTEGER NOT NULL,
                    transaction_type TEXT NOT NULL,  -- purchase, use, adjust, waste, return
                    quantity REAL NOT NULL,
                    previous_stock REAL NOT NULL,
                    current_stock REAL NOT NULL,
                    reference_id INTEGER,  -- 关联的订单ID或消费记录ID
                    operator_id INTEGER,
                    transaction_date TEXT DEFAULT CURRENT_TIMESTAMP,
                    notes TEXT,
                    FOREIGN KEY (ingredient_id) REFERENCES ingredients (id),
                    FOREIGN KEY (operator_id) REFERENCES users (id)
                )
            ''')

            # 消费记录表
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    transaction_number TEXT UNIQUE NOT NULL,
                    user_id INTEGER NOT NULL,
                    type TEXT NOT NULL,  -- recharge, consume
                    amount REAL NOT NULL,
                    previous_balance REAL NOT NULL,
                    current_balance REAL NOT NULL,
                    payment_method TEXT DEFAULT 'card',  -- card, cash, mobile
                    transaction_date TEXT DEFAULT CURRENT_TIMESTAMP,
                    operator_id INTEGER,
                    notes TEXT,
                    FOREIGN KEY (user_id) REFERENCES users (id),
                    FOREIGN KEY (operator_id) REFERENCES users (id)
                )
            ''')

            # 订单明细表
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS order_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    transaction_id INTEGER NOT NULL,
                    recipe_id INTEGER NOT NULL,
                    quantity INTEGER NOT NULL,
                    unit_price REAL NOT NULL,
                    total_price REAL NOT NULL,
                    FOREIGN KEY (transaction_id) REFERENCES transactions (id),
                    FOREIGN KEY (recipe_id) REFERENCES recipes (id)
                )
            ''')

            # 卫生检查表
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS hygiene_checks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    check_date TEXT NOT NULL,
                    inspector_id INTEGER NOT NULL,
                    area TEXT NOT NULL,  -- 厨房、餐厅、仓库等
                    check_items TEXT,  -- JSON格式存储检查项
                    overall_result TEXT NOT NULL,  -- pass, fail, conditional
                    notes TEXT,
                    next_check_date TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (inspector_id) REFERENCES users (id)
                )
            ''')

            # 系统日志表
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS system_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    action TEXT NOT NULL,
                    module TEXT,
                    details TEXT,
                    ip_address TEXT,
                    status TEXT DEFAULT 'success',  -- success, failed
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (id)
                )
            ''')

            # 供应商表
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS suppliers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    contact_person TEXT,
                    phone TEXT,
                    address TEXT,
                    email TEXT,
                    status TEXT DEFAULT 'active',
                    notes TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            self.connection.commit()
            logger.info("数据库表初始化完成")
            
        except sqlite3.Error as e:
            logger.error(f"初始化数据库表失败: {str(e)}")
            self.connection.rollback()
            raise

    def _create_indexes(self):
        """创建数据库索引"""
        try:
            # 用户表索引
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_username ON users(username)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_card_number ON users(card_number)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_role ON users(role)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_status ON users(status)')

            # 菜谱表索引
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_recipes_name ON recipes(name)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_recipes_category ON recipes(category)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_recipes_status ON recipes(status)')

            # 食材表索引
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_ingredients_name ON ingredients(name)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_ingredients_category ON ingredients(category)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_ingredients_status ON ingredients(status)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_ingredients_stock ON ingredients(current_stock, min_stock)')

            # 采购订单表索引
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_purchase_orders_order_number ON purchase_orders(order_number)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_purchase_orders_ingredient ON purchase_orders(ingredient_id)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_purchase_orders_status ON purchase_orders(status)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_purchase_orders_date ON purchase_orders(order_date)')

            # 库存变动记录表索引
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_inventory_transactions_ingredient ON inventory_transactions(ingredient_id)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_inventory_transactions_type ON inventory_transactions(transaction_type)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_inventory_transactions_date ON inventory_transactions(transaction_date)')

            # 交易记录表索引
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_transactions_transaction_number ON transactions(transaction_number)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_transactions_user ON transactions(user_id)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_transactions_type ON transactions(type)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(transaction_date)')

            # 订单明细表索引
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_order_items_transaction ON order_items(transaction_id)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_order_items_recipe ON order_items(recipe_id)')

            # 卫生检查表索引
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_hygiene_checks_date ON hygiene_checks(check_date)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_hygiene_checks_inspector ON hygiene_checks(inspector_id)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_hygiene_checks_area ON hygiene_checks(area)')

            # 系统日志表索引
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_system_logs_user ON system_logs(user_id)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_system_logs_action ON system_logs(action)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_system_logs_date ON system_logs(created_at)')

            # 供应商表索引
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_suppliers_name ON suppliers(name)')
            self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_suppliers_status ON suppliers(status)')

            self.connection.commit()
            logger.info("数据库索引创建完成")
            
        except sqlite3.Error as e:
            logger.warning(f"创建索引失败（可能已存在）: {str(e)}")

    def execute(self, query, params=None):
        """执行SQL查询"""
        try:
            if params:
                self.cursor.execute(query, params)
            else:
                self.cursor.execute(query)
            self.connection.commit()
            return self.cursor.lastrowid
        except sqlite3.Error as e:
            logger.error(f"数据库执行错误: {str(e)}，查询: {query}")
            self.connection.rollback()
            return None

    def query(self, query, params=None, fetch_one=False):
        """执行查询并返回结果"""
        try:
            if params:
                self.cursor.execute(query, params)
            else:
                self.cursor.execute(query)
            
            if fetch_one:
                result = self.cursor.fetchone()
                return dict(result) if result else None
            else:
                results = self.cursor.fetchall()
                return [dict(row) for row in results]
        except sqlite3.Error as e:
            logger.error(f"数据库查询错误: {str(e)}，查询: {query}")
            return None

    def execute_script(self, script):
        """执行SQL脚本"""
        try:
            self.cursor.executescript(script)
            self.connection.commit()
            return True
        except sqlite3.Error as e:
            logger.error(f"执行SQL脚本错误: {str(e)}")
            self.connection.rollback()
            return False

    def create_user(self, username, password, role, name, phone=None, card_number=None):
        """创建用户（密码加密）"""
        try:
            password_hash, password_salt = PasswordSecurity.hash_password(password)
            
            query = '''
                INSERT INTO users (username, password_hash, password_salt, role, name, phone, card_number)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            '''
            user_id = self.execute(query, (username, password_hash, password_salt, role, name, phone, card_number))
            
            if user_id:
                logger.info(f"用户创建成功: {username} (ID: {user_id})")
                self.log_action(user_id, 'create_user', 'user_management', f"创建用户: {username}")
            
            return user_id
            
        except Exception as e:
            logger.error(f"创建用户失败: {str(e)}")
            return None

    def verify_user_password(self, username, password):
        """验证用户密码"""
        try:
            query = '''SELECT * FROM users WHERE username = ?'''
            user = self.query(query, (username,), fetch_one=True)
            
            if not user:
                logger.warning(f"用户不存在: {username}")
                return None
            
            is_valid = PasswordSecurity.verify_password(
                password,
                user['password_hash'],
                user['password_salt']
            )
            
            if is_valid:
                query = '''UPDATE users SET last_login_at = CURRENT_TIMESTAMP WHERE id = ?'''
                self.execute(query, (user['id'],))
                self.log_action(user['id'], 'login', 'authentication', f"用户登录: {username}")
                return user
            else:
                logger.warning(f"密码验证失败: {username}")
                self.log_action(user['id'], 'login_failed', 'authentication', f"登录失败: {username}")
                return None
                
        except Exception as e:
            logger.error(f"验证密码失败: {str(e)}")
            return None

    def update_user_password(self, user_id, new_password):
        """更新用户密码"""
        try:
            password_hash, password_salt = PasswordSecurity.hash_password(new_password)
            
            query = '''UPDATE users SET password_hash = ?, password_salt = ? WHERE id = ?'''
            result = self.execute(query, (password_hash, password_salt, user_id))
            
            if result is not None:
                logger.info(f"用户密码更新成功: ID {user_id}")
                self.log_action(user_id, 'update_password', 'user_management', "更新密码")
                return True
            return False
            
        except Exception as e:
            logger.error(f"更新用户密码失败: {str(e)}")
            return False

    def get_user_by_username(self, username):
        """根据用户名获取用户"""
        query = '''SELECT * FROM users WHERE username = ?'''
        return self.query(query, (username,), fetch_one=True)

    def get_user_by_card_number(self, card_number):
        """根据卡号获取用户"""
        query = '''SELECT * FROM users WHERE card_number = ?'''
        return self.query(query, (card_number,), fetch_one=True)

    def get_user_by_id(self, user_id):
        """根据ID获取用户"""
        query = '''SELECT * FROM users WHERE id = ?'''
        return self.query(query, (user_id,), fetch_one=True)

    def update_user_balance(self, user_id, amount):
        """更新用户余额"""
        user = self.query('SELECT * FROM users WHERE id = ?', (user_id,), fetch_one=True)
        if not user:
            return False
        
        new_balance = user['balance'] + amount
        query = '''UPDATE users SET balance = ? WHERE id = ?'''
        return self.execute(query, (new_balance, user_id)) is not None

    def create_recipe(self, name, price, category, description=None, ingredients=None, image_path=None):
        """创建菜谱"""
        query = '''
            INSERT INTO recipes (name, price, category, description, ingredients, image_path)
            VALUES (?, ?, ?, ?, ?, ?)
        '''
        return self.execute(query, (name, price, category, description, ingredients, image_path))

    def get_all_recipes(self, status='active'):
        """获取所有菜谱"""
        query = '''SELECT * FROM recipes WHERE status = ?'''
        return self.query(query, (status,))

    def get_recipe_by_id(self, recipe_id):
        """根据ID获取菜谱"""
        query = '''SELECT * FROM recipes WHERE id = ?'''
        return self.query(query, (recipe_id,), fetch_one=True)

    def create_ingredient(self, name, unit, category=None, min_stock=10, unit_price=0, supplier=None):
        """创建食材"""
        query = '''
            INSERT INTO ingredients (name, unit, category, min_stock, unit_price, supplier)
            VALUES (?, ?, ?, ?, ?, ?)
        '''
        return self.execute(query, (name, unit, category, min_stock, unit_price, supplier))

    def get_all_ingredients(self, status='active'):
        """获取所有食材"""
        query = '''SELECT * FROM ingredients WHERE status = ?'''
        return self.query(query, (status,))

    def get_ingredient_by_id(self, ingredient_id):
        """根据ID获取食材"""
        query = '''SELECT * FROM ingredients WHERE id = ?'''
        return self.query(query, (ingredient_id,), fetch_one=True)

    def update_ingredient_stock(self, ingredient_id, quantity, transaction_type, operator_id=None, reference_id=None, notes=None):
        """更新食材库存"""
        ingredient = self.get_ingredient_by_id(ingredient_id)
        if not ingredient:
            return False
        
        previous_stock = ingredient['current_stock']
        new_stock = previous_stock + quantity
        
        query = '''UPDATE ingredients SET current_stock = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?'''
        if self.execute(query, (new_stock, ingredient_id)) is None:
            return False
        
        transaction_query = '''
            INSERT INTO inventory_transactions 
            (ingredient_id, transaction_type, quantity, previous_stock, current_stock, reference_id, operator_id, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        '''
        self.execute(transaction_query, (
            ingredient_id, transaction_type, quantity, previous_stock, new_stock, reference_id, operator_id, notes
        ))
        
        return True

    def create_purchase_order(self, ingredient_id, quantity, unit_price, supplier=None, operator_id=None):
        """创建采购订单"""
        ingredient = self.get_ingredient_by_id(ingredient_id)
        if not ingredient:
            return None
        
        total_amount = quantity * unit_price
        order_number = f"PO{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        query = '''
            INSERT INTO purchase_orders 
            (order_number, ingredient_id, quantity, unit_price, total_amount, supplier, operator_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        '''
        return self.execute(query, (order_number, ingredient_id, quantity, unit_price, total_amount, supplier, operator_id))

    def receive_purchase_order(self, order_id, operator_id=None):
        """确认采购订单收货"""
        order = self.query('SELECT * FROM purchase_orders WHERE id = ?', (order_id,), fetch_one=True)
        if not order or order['status'] != 'pending':
            return False
        
        query = '''
            UPDATE purchase_orders 
            SET status = 'received', received_date = CURRENT_TIMESTAMP 
            WHERE id = ?
        '''
        if self.execute(query, (order_id,)) is None:
            return False
        
        return self.update_ingredient_stock(
            order['ingredient_id'],
            order['quantity'],
            'purchase',
            operator_id,
            order_id,
            f"采购订单收货: {order['order_number']}"
        )

    def create_transaction(self, user_id, transaction_type, amount, payment_method='card', operator_id=None, notes=None):
        """创建交易记录（充值/消费）"""
        user = self.query('SELECT * FROM users WHERE id = ?', (user_id,), fetch_one=True)
        if not user:
            return None
        
        previous_balance = user['balance']
        
        if transaction_type == 'recharge':
            current_balance = previous_balance + amount
        elif transaction_type == 'consume':
            if previous_balance < amount:
                return None
            current_balance = previous_balance - amount
        else:
            return None
        
        self.update_user_balance(user_id, current_balance - previous_balance)
        
        transaction_number = f"TX{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        query = '''
            INSERT INTO transactions 
            (transaction_number, user_id, type, amount, previous_balance, current_balance, payment_method, operator_id, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        '''
        return self.execute(query, (
            transaction_number, user_id, transaction_type, amount, previous_balance, current_balance, 
            payment_method, operator_id, notes
        ))

    def get_low_stock_ingredients(self):
        """获取库存不足的食材"""
        query = '''
            SELECT * FROM ingredients 
            WHERE current_stock <= min_stock AND status = 'active'
            ORDER BY current_stock ASC
        '''
        return self.query(query)

    def create_hygiene_check(self, check_date, inspector_id, area, check_items, overall_result, notes=None, next_check_date=None):
        """创建卫生检查记录"""
        query = '''
            INSERT INTO hygiene_checks 
            (check_date, inspector_id, area, check_items, overall_result, notes, next_check_date)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        '''
        return self.execute(query, (check_date, inspector_id, area, check_items, overall_result, notes, next_check_date))

    def log_action(self, user_id, action, module=None, details=None, ip_address=None, status='success'):
        """
        记录操作日志
        
        参数:
            user_id: 用户ID
            action: 操作类型
            module: 模块名称
            details: 详细信息
            ip_address: IP地址
            status: 操作状态 (success, failed)
        """
        try:
            query = '''
                INSERT INTO system_logs (user_id, action, module, details, ip_address, status)
                VALUES (?, ?, ?, ?, ?, ?)
            '''
            return self.execute(query, (user_id, action, module, details, ip_address, status))
        except Exception as e:
            logger.error(f"记录操作日志失败: {str(e)}")
            return None

    def get_system_logs(self, user_id=None, action=None, module=None, start_date=None, end_date=None, limit=100):
        """
        获取系统日志
        
        参数:
            user_id: 用户ID筛选
            action: 操作类型筛选
            module: 模块筛选
            start_date: 开始日期
            end_date: 结束日期
            limit: 返回数量限制
        
        返回:
            日志列表
        """
        query = '''
            SELECT sl.*, u.name as user_name
            FROM system_logs sl
            LEFT JOIN users u ON sl.user_id = u.id
            WHERE 1=1
        '''
        params = []
        
        if user_id:
            query += " AND sl.user_id = ?"
            params.append(user_id)
        
        if action:
            query += " AND sl.action = ?"
            params.append(action)
        
        if module:
            query += " AND sl.module = ?"
            params.append(module)
        
        if start_date:
            query += " AND date(sl.created_at) >= ?"
            params.append(start_date)
        
        if end_date:
            query += " AND date(sl.created_at) <= ?"
            params.append(end_date)
        
        query += " ORDER BY sl.created_at DESC LIMIT ?"
        params.append(limit)
        
        return self.query(query, params)

    def create_supplier(self, name, contact_person=None, phone=None, address=None, email=None, notes=None):
        """
        创建供应商
        
        参数:
            name: 供应商名称
            contact_person: 联系人
            phone: 联系电话
            address: 地址
            email: 邮箱
            notes: 备注
        
        返回:
            供应商ID
        """
        query = '''
            INSERT INTO suppliers (name, contact_person, phone, address, email, notes)
            VALUES (?, ?, ?, ?, ?, ?)
        '''
        return self.execute(query, (name, contact_person, phone, address, email, notes))

    def get_all_suppliers(self, status='active'):
        """获取所有供应商"""
        query = '''SELECT * FROM suppliers WHERE status = ? ORDER BY name'''
        return self.query(query, (status,))

    def get_supplier_by_id(self, supplier_id):
        """根据ID获取供应商"""
        query = '''SELECT * FROM suppliers WHERE id = ?'''
        return self.query(query, (supplier_id,), fetch_one=True)

    def get_daily_statistics(self, date=None):
        """获取每日统计数据"""
        if not date:
            date = datetime.now().strftime('%Y-%m-%d')
        
        consume_query = '''
            SELECT SUM(amount) as total_consume, COUNT(*) as consume_count
            FROM transactions 
            WHERE type = 'consume' AND date(transaction_date) = ?
        '''
        consume_stats = self.query(consume_query, (date,), fetch_one=True)
        
        recharge_query = '''
            SELECT SUM(amount) as total_recharge, COUNT(*) as recharge_count
            FROM transactions 
            WHERE type = 'recharge' AND date(transaction_date) = ?
        '''
        recharge_stats = self.query(recharge_query, (date,), fetch_one=True)
        
        purchase_query = '''
            SELECT SUM(total_amount) as total_purchase, COUNT(*) as purchase_count
            FROM purchase_orders 
            WHERE status = 'received' AND date(received_date) = ?
        '''
        purchase_stats = self.query(purchase_query, (date,), fetch_one=True)
        
        return {
            'date': date,
            'total_consume': consume_stats['total_consume'] if consume_stats and consume_stats['total_consume'] else 0,
            'consume_count': consume_stats['consume_count'] if consume_stats else 0,
            'total_recharge': recharge_stats['total_recharge'] if recharge_stats and recharge_stats['total_recharge'] else 0,
            'recharge_count': recharge_stats['recharge_count'] if recharge_stats else 0,
            'total_purchase': purchase_stats['total_purchase'] if purchase_stats and purchase_stats['total_purchase'] else 0,
            'purchase_count': purchase_stats['purchase_count'] if purchase_stats else 0,
            'net_income': (consume_stats['total_consume'] if consume_stats and consume_stats['total_consume'] else 0) - 
                       (purchase_stats['total_purchase'] if purchase_stats and purchase_stats['total_purchase'] else 0)
        }

    def close(self):
        """关闭数据库连接"""
        self._close()


def migrate_old_passwords():
    """迁移旧的明文密码到加密密码"""
    db = Database()
    
    try:
        users = db.query("SELECT id, username, password FROM users WHERE password IS NOT NULL")
        
        if users:
            logger.info(f"发现 {len(users)} 个旧格式密码用户，开始迁移...")
            
            for user in users:
                password_hash, password_salt = PasswordSecurity.hash_password(user['password'])
                
                query = '''
                    UPDATE users 
                    SET password_hash = ?, password_salt = ?, password = NULL 
                    WHERE id = ?
                '''
                db.execute(query, (password_hash, password_salt, user['id']))
                logger.info(f"用户密码迁移成功: {user['username']}")
            
            logger.info("密码迁移完成")
        else:
            logger.info("没有需要迁移的旧格式密码")
            
    except Exception as e:
        logger.error(f"密码迁移失败: {str(e)}")
    finally:
        db.close()


def initialize_database():
    db = Database()
    
    admin = db.get_user_by_username('admin')
    if not admin:
        db.create_user(
            username='admin',
            password='admin123',
            role='admin',
            name='系统管理员',
            phone='10000000000',
            card_number='ADMIN001'
        )
        print("默认管理员账户已创建: admin / admin123")
        print("提示: 首次登录后请立即修改密码！")
    
    db.close()


if __name__ == '__main__':
    initialize_database()
