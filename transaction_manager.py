# 刷卡就餐和充值消费模块
import logging
from datetime import datetime
from database import Database
from recipe_manager import RecipeManager
from inventory_manager import InventoryManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TransactionManager:
    def __init__(self):
        self.db = Database()
        self.recipe_manager = RecipeManager()
        self.inventory_manager = InventoryManager()

    def add_user(self, username, password, name, role='user', phone=None, card_number=None, initial_balance=0):
        """
        添加新用户
        
        参数:
            username: 用户名
            password: 密码
            name: 姓名
            role: 角色（admin, staff, user）
            phone: 手机号
            card_number: 卡号
            initial_balance: 初始余额
        
        返回:
            成功返回用户ID，失败返回None
        """
        if not username or not password or not name:
            print("错误：用户名、密码和姓名不能为空")
            return None
        
        # 检查用户名是否已存在
        existing = self.db.get_user_by_username(username)
        if existing:
            print(f"错误：用户名 '{username}' 已存在")
            return None
        
        # 检查卡号是否已存在
        if card_number:
            existing_card = self.db.get_user_by_card_number(card_number)
            if existing_card:
                print(f"错误：卡号 '{card_number}' 已被使用")
                return None
        
        user_id = self.db.create_user(
            username=username,
            password=password,
            role=role,
            name=name,
            phone=phone,
            card_number=card_number
        )
        
        if user_id and initial_balance > 0:
            # 添加初始余额（通过充值）
            self.recharge(user_id, initial_balance, 'cash', notes="初始余额")
        
        if user_id:
            print(f"成功添加用户: {name} (用户名: {username})")
            return user_id
        else:
            print("添加用户失败")
            return None

    def get_user_by_id(self, user_id):
        """
        根据ID获取用户信息
        
        参数:
            user_id: 用户ID
        
        返回:
            用户字典，不存在返回None
        """
        query = "SELECT * FROM users WHERE id = ?"
        return self.db.query(query, (user_id,), fetch_one=True)

    def get_user_by_card(self, card_number):
        """
        根据卡号获取用户信息
        
        参数:
            card_number: 卡号
        
        返回:
            用户字典，不存在返回None
        """
        return self.db.get_user_by_card_number(card_number)

    def get_user_by_username(self, username):
        """
        根据用户名获取用户信息
        
        参数:
            username: 用户名
        
        返回:
            用户字典，不存在返回None
        """
        return self.db.get_user_by_username(username)

    def update_user(self, user_id, username=None, password=None, name=None, 
                    phone=None, card_number=None, status=None):
        """
        更新用户信息
        
        参数:
            user_id: 用户ID
            其他参数: 需要更新的字段
        
        返回:
            成功返回True，失败返回False
        """
        # 获取现有用户信息
        user = self.get_user_by_id(user_id)
        if not user:
            print(f"错误：找不到ID为 {user_id} 的用户")
            return False
        
        # 构建更新字段
        update_fields = []
        update_values = []
        
        if username and username != user['username']:
            # 检查新用户名是否已存在
            existing = self.db.query(
                "SELECT * FROM users WHERE username = ? AND id != ?",
                (username, user_id),
                fetch_one=True
            )
            if existing:
                print(f"错误：用户名 '{username}' 已被其他用户使用")
                return False
            update_fields.append("username = ?")
            update_values.append(username)
        
        if password:
            update_fields.append("password = ?")
            update_values.append(password)
        
        if name and name != user['name']:
            update_fields.append("name = ?")
            update_values.append(name)
        
        if phone and phone != user['phone']:
            update_fields.append("phone = ?")
            update_values.append(phone)
        
        if card_number and card_number != user['card_number']:
            # 检查新卡号是否已存在
            existing_card = self.db.query(
                "SELECT * FROM users WHERE card_number = ? AND id != ?",
                (card_number, user_id),
                fetch_one=True
            )
            if existing_card:
                print(f"错误：卡号 '{card_number}' 已被其他用户使用")
                return False
            update_fields.append("card_number = ?")
            update_values.append(card_number)
        
        if status and status != user['status']:
            if status not in ['active', 'inactive']:
                print("错误：状态必须是 'active' 或 'inactive'")
                return False
            update_fields.append("status = ?")
            update_values.append(status)
        
        if not update_fields:
            print("没有需要更新的字段")
            return True
        
        # 执行更新
        update_values.append(user_id)
        query = f"UPDATE users SET {', '.join(update_fields)} WHERE id = ?"
        
        if self.db.execute(query, update_values) is not None:
            print(f"成功更新用户ID: {user_id}")
            return True
        else:
            print("更新用户失败")
            return False

    def recharge(self, user_id, amount, payment_method='cash', operator_id=None, notes=None):
        """
        账户充值
        
        参数:
            user_id: 用户ID
            amount: 充值金额
            payment_method: 支付方式（card, cash, mobile）
            operator_id: 操作人ID
            notes: 备注
        
        返回:
            成功返回交易ID，失败返回None
        """
        if amount <= 0:
            print("错误：充值金额必须大于0")
            return None
        
        # 检查用户是否存在
        user = self.get_user_by_id(user_id)
        if not user:
            print(f"错误：找不到ID为 {user_id} 的用户")
            return None
        
        if user['status'] != 'active':
            print(f"错误：用户账户已冻结，无法充值")
            return None
        
        transaction_id = self.db.create_transaction(
            user_id=user_id,
            transaction_type='recharge',
            amount=amount,
            payment_method=payment_method,
            operator_id=operator_id,
            notes=notes
        )
        
        if transaction_id:
            print(f"成功充值: 用户 {user['name']} 充值 ¥{amount:.2f}")
            return transaction_id
        else:
            print("充值失败")
            return None

    def swipe_card_consume(self, card_number, order_items, operator_id=None, deduct_inventory=True):
        """
        刷卡消费（就餐）
        
        参数:
            card_number: 卡号
            order_items: 订单明细，格式为 [{'recipe_id': 1, 'quantity': 2}, ...]
            operator_id: 操作人ID
            deduct_inventory: 是否扣减库存（默认为True）
        
        返回:
            成功返回交易ID，失败返回None
        """
        try:
            logger.info(f"开始刷卡消费，卡号: {card_number}, 订单项数: {len(order_items)}")
            
            user = self.get_user_by_card(card_number)
            if not user:
                logger.error(f"找不到卡号为 '{card_number}' 的用户")
                print(f"错误：找不到卡号为 '{card_number}' 的用户")
                return None
            
            if user['status'] != 'active':
                logger.error(f"用户账户已冻结，用户ID: {user['id']}")
                print(f"错误：用户账户已冻结，无法消费")
                return None
            
            if not order_items:
                logger.warning("订单明细为空")
                print("错误：订单明细不能为空")
                return None
            
            total_amount = 0
            valid_order_items = []
            all_ingredients = []
            
            for item in order_items:
                recipe_id = item.get('recipe_id')
                quantity = item.get('quantity', 1)
                
                if quantity <= 0:
                    logger.warning(f"跳过无效的数量，菜谱ID: {recipe_id}")
                    print(f"警告：跳过无效的数量，菜谱ID: {recipe_id}")
                    continue
                
                recipe = self.recipe_manager.get_recipe_by_id(recipe_id)
                if not recipe or recipe['status'] != 'active':
                    logger.error(f"找不到ID为 {recipe_id} 的在售菜谱")
                    print(f"错误：找不到ID为 {recipe_id} 的在售菜谱")
                    return None
                
                item_total = recipe['price'] * quantity
                total_amount += item_total
                valid_order_items.append({
                    'recipe_id': recipe_id,
                    'recipe_name': recipe['name'],
                    'quantity': quantity,
                    'unit_price': recipe['price'],
                    'total_price': item_total
                })
                
                if recipe.get('ingredients') and deduct_inventory:
                    recipe_ingredients = self._parse_recipe_ingredients(recipe['ingredients'], quantity)
                    all_ingredients.extend(recipe_ingredients)
            
            if total_amount <= 0:
                logger.warning("订单金额必须大于0")
                print("错误：订单金额必须大于0")
                return None
            
            if user['balance'] < total_amount:
                logger.warning(f"余额不足，用户ID: {user['id']}, 当前余额: {user['balance']}, 需要: {total_amount}")
                print(f"错误：余额不足，当前余额: ¥{user['balance']:.2f}，需要: ¥{total_amount:.2f}")
                return None
            
            if deduct_inventory and all_ingredients:
                inventory_check = self._check_and_deduct_inventory(all_ingredients, operator_id)
                if not inventory_check['success']:
                    logger.error(f"库存检查失败: {inventory_check['message']}")
                    print(f"错误：{inventory_check['message']}")
                    return None
                
                logger.info(f"库存扣减成功，共扣减 {len(all_ingredients)} 项食材")
            
            transaction_id = self.db.create_transaction(
                user_id=user['id'],
                transaction_type='consume',
                amount=total_amount,
                payment_method='card',
                operator_id=operator_id,
                notes=f"刷卡消费，共 {len(valid_order_items)} 项"
            )
            
            if not transaction_id:
                logger.error("创建消费交易失败")
                print("创建消费交易失败")
                return None
            
            for item in valid_order_items:
                query = """
                    INSERT INTO order_items (transaction_id, recipe_id, quantity, unit_price, total_price)
                    VALUES (?, ?, ?, ?, ?)
                """
                self.db.execute(query, (
                    transaction_id,
                    item['recipe_id'],
                    item['quantity'],
                    item['unit_price'],
                    item['total_price']
                ))
            
            if operator_id:
                self.db.log_action(
                    user_id=operator_id,
                    action='consume',
                    module='transaction_management',
                    details=f"用户 {user['name']} 刷卡消费 ¥{total_amount:.2f}，订单项数: {len(valid_order_items)}"
                )
            
            print("\n" + "="*60)
            print("消费成功！")
            print("="*60)
            print(f"用户: {user['name']}")
            print(f"卡号: {card_number}")
            print(f"\n订单明细:")
            for i, item in enumerate(valid_order_items, 1):
                print(f"  {i}. {item['recipe_name']} x{item['quantity']} = ¥{item['total_price']:.2f}")
            print(f"\n消费金额: ¥{total_amount:.2f}")
            print(f"消费前余额: ¥{user['balance']:.2f}")
            print(f"消费后余额: ¥{user['balance'] - total_amount:.2f}")
            print("="*60)
            
            logger.info(f"刷卡消费成功，交易ID: {transaction_id}, 金额: {total_amount}")
            return transaction_id
            
        except Exception as e:
            logger.error(f"刷卡消费发生异常: {str(e)}", exc_info=True)
            print(f"错误：刷卡消费失败 - {str(e)}")
            return None
    
    def _parse_recipe_ingredients(self, ingredients_data, quantity):
        """
        解析菜谱食材列表
        
        参数:
            ingredients_data: 食材数据（可以是列表或JSON字符串）
            quantity: 菜品数量
        
        返回:
            食材使用列表，格式为 [{'name': '食材名', 'quantity': 用量, 'unit': '单位'}, ...]
        """
        result = []
        
        if isinstance(ingredients_data, str):
            try:
                import json
                ingredients_data = json.loads(ingredients_data)
            except:
                logger.warning(f"解析食材JSON失败: {ingredients_data}")
                return result
        
        if not isinstance(ingredients_data, list):
            return result
        
        for ing in ingredients_data:
            if isinstance(ing, dict):
                name = ing.get('name', '').strip()
                if not name:
                    continue
                
                amount_str = ing.get('amount', '')
                unit = ing.get('unit', '')
                
                try:
                    amount = float(amount_str) if amount_str else 0
                except:
                    amount = 0
                
                if amount > 0:
                    total_amount = amount * quantity
                    result.append({
                        'name': name,
                        'quantity': total_amount,
                        'unit': unit
                    })
        
        return result
    
    def _check_and_deduct_inventory(self, ingredients_list, operator_id=None):
        """
        检查并扣减库存
        
        参数:
            ingredients_list: 食材列表，格式为 [{'name': '食材名', 'quantity': 用量, 'unit': '单位'}, ...]
            operator_id: 操作人ID
        
        返回:
            结果字典 {'success': bool, 'message': str}
        """
        if not ingredients_list:
            return {'success': True, 'message': '没有需要扣减的食材'}
        
        from collections import defaultdict
        merged_ingredients = defaultdict(float)
        
        for ing in ingredients_list:
            name = ing['name'].strip()
            if name:
                merged_ingredients[name] += ing['quantity']
        
        usage_list = []
        not_found = []
        insufficient = []
        
        all_ingredients_in_db = self.db.query(
            "SELECT id, name, current_stock, min_stock FROM ingredients WHERE status = 'active'"
        )
        
        name_to_ingredient = {}
        for ing in all_ingredients_in_db:
            name_to_ingredient[ing['name'].lower()] = ing
        
        for name, total_quantity in merged_ingredients.items():
            name_lower = name.lower()
            
            if name_lower not in name_to_ingredient:
                not_found.append(name)
                logger.warning(f"食材 '{name}' 未在库存中找到，跳过扣减")
                continue
            
            ing_data = name_to_ingredient[name_lower]
            
            if ing_data['current_stock'] < total_quantity:
                insufficient.append(
                    f"{name} (需要: {total_quantity}{ing_data.get('unit', '')}, 现有: {ing_data['current_stock']}{ing_data.get('unit', '')})"
                )
                continue
            
            usage_list.append({
                'ingredient_id': ing_data['id'],
                'quantity': total_quantity,
                'notes': f"制作菜品消耗: {name}"
            })
        
        if insufficient:
            return {
                'success': False,
                'message': f"库存不足: {', '.join(insufficient)}"
            }
        
        if usage_list:
            success = self.inventory_manager.use_ingredients(
                ingredient_usage_list=usage_list,
                operator_id=operator_id,
                atomic=True
            )
            
            if not success:
                return {
                    'success': False,
                    'message': '库存扣减失败'
                }
        
        message_parts = []
        if usage_list:
            message_parts.append(f"扣减 {len(usage_list)} 种食材")
        if not_found:
            message_parts.append(f"{len(not_found)} 种食材未找到（跳过）")
        
        return {
            'success': True,
            'message': ', '.join(message_parts) if message_parts else '库存处理完成'
        }

    def get_user_transactions(self, user_id, transaction_type=None, start_date=None, end_date=None, limit=50):
        """
        获取用户交易记录
        
        参数:
            user_id: 用户ID
            transaction_type: 交易类型筛选（recharge, consume）
            start_date: 开始日期
            end_date: 结束日期
            limit: 返回记录数量限制
        
        返回:
            交易记录列表
        """
        query = """
            SELECT * FROM transactions 
            WHERE user_id = ?
        """
        params = [user_id]
        
        if transaction_type:
            query += " AND type = ?"
            params.append(transaction_type)
        
        if start_date:
            query += " AND date(transaction_date) >= ?"
            params.append(start_date)
        
        if end_date:
            query += " AND date(transaction_date) <= ?"
            params.append(end_date)
        
        query += " ORDER BY transaction_date DESC LIMIT ?"
        params.append(limit)
        
        return self.db.query(query, params)

    def get_transaction_by_id(self, transaction_id):
        """
        根据ID获取交易记录
        
        参数:
            transaction_id: 交易ID
        
        返回:
            交易记录字典，不存在返回None
        """
        query = "SELECT * FROM transactions WHERE id = ?"
        return self.db.query(query, (transaction_id,), fetch_one=True)

    def get_order_items(self, transaction_id):
        """
        获取订单明细
        
        参数:
            transaction_id: 交易ID
        
        返回:
            订单明细列表
        """
        query = """
            SELECT oi.*, r.name as recipe_name
            FROM order_items oi
            LEFT JOIN recipes r ON oi.recipe_id = r.id
            WHERE oi.transaction_id = ?
        """
        return self.db.query(query, (transaction_id,))

    def display_user_list(self, users=None):
        """
        显示用户列表
        
        参数:
            users: 用户列表，为None时显示所有活跃用户
        """
        if users is None:
            query = "SELECT * FROM users WHERE status = 'active' ORDER BY id"
            users = self.db.query(query)
        
        if not users:
            print("没有找到用户")
            return
        
        print("\n" + "="*100)
        print("用户列表")
        print("="*100)
        print(f"{'ID':<5} {'用户名':<15} {'姓名':<10} {'角色':<10} {'卡号':<15} {'余额':<12} {'状态':<10}")
        print("-"*100)
        
        role_map = {
            'admin': '管理员',
            'staff': '员工',
            'user': '普通用户'
        }
        
        status_map = {
            'active': '正常',
            'inactive': '冻结'
        }
        
        for user in users:
            role_text = role_map.get(user['role'], user['role'])
            status_text = status_map.get(user['status'], user['status'])
            card_number = user['card_number'] if user['card_number'] else '-'
            
            print(f"{user['id']:<5} {user['username']:<15} {user['name']:<10} {role_text:<10} "
                  f"{card_number:<15} ¥{user['balance']:<10.2f} {status_text:<10}")
        
        print("="*100)

    def display_transaction_list(self, transactions=None):
        """
        显示交易记录列表
        
        参数:
            transactions: 交易记录列表，为None时显示最近50条
        """
        if transactions is None:
            query = """
                SELECT t.*, u.name as user_name
                FROM transactions t
                LEFT JOIN users u ON t.user_id = u.id
                ORDER BY t.transaction_date DESC LIMIT 50
            """
            transactions = self.db.query(query)
        
        if not transactions:
            print("没有找到交易记录")
            return
        
        type_map = {
            'recharge': '充值',
            'consume': '消费'
        }
        
        method_map = {
            'card': '刷卡',
            'cash': '现金',
            'mobile': '移动支付'
        }
        
        print("\n" + "="*120)
        print("交易记录")
        print("="*120)
        print(f"{'ID':<5} {'交易号':<20} {'用户':<10} {'类型':<8} {'金额':<12} {'支付方式':<10} {'交易时间':<25}")
        print("-"*120)
        
        for trans in transactions:
            type_text = type_map.get(trans['type'], trans['type'])
            method_text = method_map.get(trans['payment_method'], trans['payment_method'])
            user_name = trans['user_name'] if 'user_name' in trans else '-'
            
            print(f"{trans['id']:<5} {trans['transaction_number']:<20} {user_name:<10} "
                  f"{type_text:<8} ¥{trans['amount']:<10.2f} {method_text:<10} {trans['transaction_date']:<25}")
        
        print("="*120)

    def display_transaction_detail(self, transaction_id):
        """
        显示交易详情
        
        参数:
            transaction_id: 交易ID
        """
        trans = self.get_transaction_by_id(transaction_id)
        if not trans:
            print(f"错误：找不到ID为 {transaction_id} 的交易记录")
            return
        
        user = self.get_user_by_id(trans['user_id'])
        
        type_map = {
            'recharge': '充值',
            'consume': '消费'
        }
        
        method_map = {
            'card': '刷卡',
            'cash': '现金',
            'mobile': '移动支付'
        }
        
        type_text = type_map.get(trans['type'], trans['type'])
        method_text = method_map.get(trans['payment_method'], trans['payment_method'])
        
        print("\n" + "="*80)
        print(f"交易详情 - {type_text}")
        print("="*80)
        print(f"交易ID: {trans['id']}")
        print(f"交易号: {trans['transaction_number']}")
        print(f"用户: {user['name'] if user else '-'}")
        print(f"交易类型: {type_text}")
        print(f"交易金额: ¥{trans['amount']:.2f}")
        print(f"支付方式: {method_text}")
        print(f"交易前余额: ¥{trans['previous_balance']:.2f}")
        print(f"交易后余额: ¥{trans['current_balance']:.2f}")
        print(f"交易时间: {trans['transaction_date']}")
        
        if trans['notes']:
            print(f"备注: {trans['notes']}")
        
        # 如果是消费，显示订单明细
        if trans['type'] == 'consume':
            order_items = self.get_order_items(transaction_id)
            if order_items:
                print("\n订单明细:")
                print(f"  {'序号':<5} {'菜谱名称':<20} {'数量':<8} {'单价':<10} {'小计':<12}")
                print("  " + "-"*60)
                for i, item in enumerate(order_items, 1):
                    print(f"  {i:<5} {item['recipe_name']:<20} {item['quantity']:<8} ¥{item['unit_price']:<8.2f} ¥{item['total_price']:<10.2f}")
        
        print("="*80)

    def close(self):
        """关闭数据库连接"""
        try:
            self.db.close()
            self.recipe_manager.close()
            self.inventory_manager.close()
            logger.info("TransactionManager 已关闭")
        except Exception as e:
            logger.error(f"关闭 TransactionManager 失败: {str(e)}")


if __name__ == '__main__':
    # 测试交易管理功能
    manager = TransactionManager()
    
    # 添加示例用户
    print("添加示例用户...")
    user1_id = manager.add_user(
        username='zhangsan',
        password='123456',
        name='张三',
        role='user',
        phone='13800138001',
        card_number='CARD001',
        initial_balance=100.0
    )
    
    user2_id = manager.add_user(
        username='lisi',
        password='123456',
        name='李四',
        role='user',
        phone='13800138002',
        card_number='CARD002',
        initial_balance=200.0
    )
    
    # 显示用户列表
    manager.display_user_list()
    
    # 充值测试
    if user1_id:
        print("\n为张三充值50元...")
        manager.recharge(user1_id, 50.0, 'cash', operator_id=1)
    
    # 刷卡消费测试
    print("\n测试刷卡消费...")
    order_items = [
        {'recipe_id': 1, 'quantity': 1},  # 红烧肉
        {'recipe_id': 2, 'quantity': 1}   # 清炒时蔬
    ]
    manager.swipe_card_consume('CARD001', order_items, operator_id=1)
    
    # 显示交易记录
    manager.display_transaction_list()
    
    manager.close()
