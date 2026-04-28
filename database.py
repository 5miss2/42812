# 数据库操作模块
import sqlite3
from datetime import datetime
from config import DATABASE_CONFIG


class Database:
    def __init__(self):
        self.db_path = DATABASE_CONFIG['database']
        self.connection = None
        self.cursor = None
        self._connect()
        self._init_tables()

    def _connect(self):
        """连接数据库"""
        self.connection = sqlite3.connect(self.db_path)
        self.connection.row_factory = sqlite3.Row
        self.cursor = self.connection.cursor()

    def _close(self):
        """关闭数据库连接"""
        if self.connection:
            self.connection.close()

    def _init_tables(self):
        """初始化数据库表"""
        # 用户表
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT NOT NULL,  -- admin, staff, user
                name TEXT NOT NULL,
                phone TEXT,
                card_number TEXT UNIQUE,
                balance REAL DEFAULT 0,
                status TEXT DEFAULT 'active',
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
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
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
                status TEXT DEFAULT 'active',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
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
                FOREIGN KEY (ingredient_id) REFERENCES ingredients (id),
                FOREIGN KEY (operator_id) REFERENCES users (id)
            )
        ''')

        # 库存变动记录表
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS inventory_transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ingredient_id INTEGER NOT NULL,
                transaction_type TEXT NOT NULL,  -- purchase, use, adjust, waste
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
                details TEXT,
                ip_address TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')

        self.connection.commit()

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
            print(f"数据库错误: {e}")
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
            print(f"数据库查询错误: {e}")
            return None

    def create_user(self, username, password, role, name, phone=None, card_number=None):
        """创建用户"""
        query = '''
            INSERT INTO users (username, password, role, name, phone, card_number)
            VALUES (?, ?, ?, ?, ?, ?)
        '''
        return self.execute(query, (username, password, role, name, phone, card_number))

    def get_user_by_username(self, username):
        """根据用户名获取用户"""
        query = '''SELECT * FROM users WHERE username = ?'''
        return self.query(query, (username,), fetch_one=True)

    def get_user_by_card_number(self, card_number):
        """根据卡号获取用户"""
        query = '''SELECT * FROM users WHERE card_number = ?'''
        return self.query(query, (card_number,), fetch_one=True)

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
        
        # 更新库存
        query = '''UPDATE ingredients SET current_stock = ? WHERE id = ?'''
        if self.execute(query, (new_stock, ingredient_id)) is None:
            return False
        
        # 记录库存变动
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
        
        # 更新订单状态
        query = '''
            UPDATE purchase_orders 
            SET status = 'received', received_date = CURRENT_TIMESTAMP 
            WHERE id = ?
        '''
        if self.execute(query, (order_id,)) is None:
            return False
        
        # 更新库存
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
        
        # 更新用户余额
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

    def get_daily_statistics(self, date=None):
        """获取每日统计数据"""
        if not date:
            date = datetime.now().strftime('%Y-%m-%d')
        
        # 消费统计
        consume_query = '''
            SELECT SUM(amount) as total_consume, COUNT(*) as consume_count
            FROM transactions 
            WHERE type = 'consume' AND date(transaction_date) = ?
        '''
        consume_stats = self.query(consume_query, (date,), fetch_one=True)
        
        # 充值统计
        recharge_query = '''
            SELECT SUM(amount) as total_recharge, COUNT(*) as recharge_count
            FROM transactions 
            WHERE type = 'recharge' AND date(transaction_date) = ?
        '''
        recharge_stats = self.query(recharge_query, (date,), fetch_one=True)
        
        # 采购统计
        purchase_query = '''
            SELECT SUM(total_amount) as total_purchase, COUNT(*) as purchase_count
            FROM purchase_orders 
            WHERE status = 'received' AND date(received_date) = ?
        '''
        purchase_stats = self.query(purchase_query, (date,), fetch_one=True)
        
        return {
            'date': date,
            'total_consume': consume_stats['total_consume'] or 0,
            'consume_count': consume_stats['consume_count'] or 0,
            'total_recharge': recharge_stats['total_recharge'] or 0,
            'recharge_count': recharge_stats['recharge_count'] or 0,
            'total_purchase': purchase_stats['total_purchase'] or 0,
            'purchase_count': purchase_stats['purchase_count'] or 0,
            'net_income': (consume_stats['total_consume'] or 0) - (purchase_stats['total_purchase'] or 0)
        }

    def close(self):
        """关闭数据库连接"""
        self._close()


# 创建默认管理员账户
def initialize_database():
    db = Database()
    
    # 检查是否已有管理员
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
    
    db.close()


if __name__ == '__main__':
    initialize_database()
