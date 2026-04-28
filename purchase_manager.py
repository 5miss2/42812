# 食材采购管理模块
from datetime import datetime
from database import Database


class PurchaseManager:
    def __init__(self):
        self.db = Database()

    def add_ingredient(self, name, unit, category=None, min_stock=10, unit_price=0, supplier=None):
        """
        添加新食材
        
        参数:
            name: 食材名称
            unit: 计量单位（千克、个、包等）
            category: 分类（蔬菜、肉类、粮油等）
            min_stock: 最低库存预警阈值
            unit_price: 单价
            supplier: 供应商
        
        返回:
            成功返回食材ID，失败返回None
        """
        if not name or not unit:
            print("错误：食材名称和计量单位不能为空")
            return None
        
        # 检查食材是否已存在
        existing = self.db.query(
            "SELECT * FROM ingredients WHERE name = ? AND status = 'active'",
            (name,),
            fetch_one=True
        )
        
        if existing:
            print(f"错误：食材 '{name}' 已存在")
            return None
        
        ingredient_id = self.db.create_ingredient(
            name=name,
            unit=unit,
            category=category,
            min_stock=min_stock,
            unit_price=unit_price,
            supplier=supplier
        )
        
        if ingredient_id:
            print(f"成功添加食材: {name}")
            return ingredient_id
        else:
            print("添加食材失败")
            return None

    def update_ingredient(self, ingredient_id, name=None, unit=None, category=None, 
                          min_stock=None, unit_price=None, supplier=None, status=None):
        """
        更新食材信息
        
        参数:
            ingredient_id: 食材ID
            其他参数: 需要更新的字段
        
        返回:
            成功返回True，失败返回False
        """
        # 获取现有食材信息
        ingredient = self.db.get_ingredient_by_id(ingredient_id)
        if not ingredient:
            print(f"错误：找不到ID为 {ingredient_id} 的食材")
            return False
        
        # 构建更新字段
        update_fields = []
        update_values = []
        
        if name and name != ingredient['name']:
            # 检查新名称是否已存在
            existing = self.db.query(
                "SELECT * FROM ingredients WHERE name = ? AND id != ? AND status = 'active'",
                (name, ingredient_id),
                fetch_one=True
            )
            if existing:
                print(f"错误：食材名称 '{name}' 已被其他食材使用")
                return False
            update_fields.append("name = ?")
            update_values.append(name)
        
        if unit and unit != ingredient['unit']:
            update_fields.append("unit = ?")
            update_values.append(unit)
        
        if category and category != ingredient['category']:
            update_fields.append("category = ?")
            update_values.append(category)
        
        if min_stock is not None and min_stock != ingredient['min_stock']:
            if min_stock < 0:
                print("错误：最低库存不能为负数")
                return False
            update_fields.append("min_stock = ?")
            update_values.append(min_stock)
        
        if unit_price is not None and unit_price != ingredient['unit_price']:
            if unit_price < 0:
                print("错误：单价不能为负数")
                return False
            update_fields.append("unit_price = ?")
            update_values.append(unit_price)
        
        if supplier and supplier != ingredient['supplier']:
            update_fields.append("supplier = ?")
            update_values.append(supplier)
        
        if status and status != ingredient['status']:
            if status not in ['active', 'inactive']:
                print("错误：状态必须是 'active' 或 'inactive'")
                return False
            update_fields.append("status = ?")
            update_values.append(status)
        
        if not update_fields:
            print("没有需要更新的字段")
            return True
        
        # 执行更新
        update_values.append(ingredient_id)
        query = f"UPDATE ingredients SET {', '.join(update_fields)} WHERE id = ?"
        
        if self.db.execute(query, update_values) is not None:
            print(f"成功更新食材ID: {ingredient_id}")
            return True
        else:
            print("更新食材失败")
            return False

    def delete_ingredient(self, ingredient_id):
        """
        删除食材（软删除，将状态设置为inactive）
        
        参数:
            ingredient_id: 食材ID
        
        返回:
            成功返回True，失败返回False
        """
        return self.update_ingredient(ingredient_id, status='inactive')

    def get_ingredient_by_id(self, ingredient_id):
        """
        根据ID获取食材信息
        
        参数:
            ingredient_id: 食材ID
        
        返回:
            食材字典，不存在返回None
        """
        return self.db.get_ingredient_by_id(ingredient_id)

    def get_all_ingredients(self, category=None, status='active'):
        """
        获取所有食材
        
        参数:
            category: 分类筛选
            status: 状态筛选
        
        返回:
            食材列表
        """
        if category:
            query = "SELECT * FROM ingredients WHERE category = ? AND status = ? ORDER BY id"
            return self.db.query(query, (category, status))
        else:
            query = "SELECT * FROM ingredients WHERE status = ? ORDER BY id"
            return self.db.query(query, (status,))

    def search_ingredients(self, keyword):
        """
        搜索食材
        
        参数:
            keyword: 搜索关键词
        
        返回:
            匹配的食材列表
        """
        query = """
            SELECT * FROM ingredients 
            WHERE status = 'active' 
            AND (name LIKE ? OR category LIKE ? OR supplier LIKE ?)
            ORDER BY id
        """
        like_keyword = f"%{keyword}%"
        return self.db.query(query, (like_keyword, like_keyword, like_keyword))

    def create_purchase_order(self, ingredient_id, quantity, unit_price=None, supplier=None, operator_id=None):
        """
        创建采购订单
        
        参数:
            ingredient_id: 食材ID
            quantity: 采购数量
            unit_price: 单价（不指定则使用食材当前单价）
            supplier: 供应商（不指定则使用食材当前供应商）
            operator_id: 操作人ID
        
        返回:
            成功返回订单ID，失败返回None
        """
        # 检查食材是否存在
        ingredient = self.db.get_ingredient_by_id(ingredient_id)
        if not ingredient:
            print(f"错误：找不到ID为 {ingredient_id} 的食材")
            return None
        
        if quantity <= 0:
            print("错误：采购数量必须大于0")
            return None
        
        # 使用食材的默认单价和供应商
        if unit_price is None:
            unit_price = ingredient['unit_price']
        
        if supplier is None:
            supplier = ingredient['supplier']
        
        if unit_price <= 0:
            print("错误：单价必须大于0")
            return None
        
        order_id = self.db.create_purchase_order(
            ingredient_id=ingredient_id,
            quantity=quantity,
            unit_price=unit_price,
            supplier=supplier,
            operator_id=operator_id
        )
        
        if order_id:
            print(f"成功创建采购订单，订单ID: {order_id}")
            return order_id
        else:
            print("创建采购订单失败")
            return None

    def receive_purchase_order(self, order_id, operator_id=None):
        """
        确认采购订单收货
        
        参数:
            order_id: 订单ID
            operator_id: 操作人ID
        
        返回:
            成功返回True，失败返回False
        """
        # 获取订单信息
        order = self.db.query(
            "SELECT * FROM purchase_orders WHERE id = ?",
            (order_id,),
            fetch_one=True
        )
        
        if not order:
            print(f"错误：找不到ID为 {order_id} 的采购订单")
            return False
        
        if order['status'] != 'pending':
            print(f"错误：订单状态不是待收货，当前状态: {order['status']}")
            return False
        
        if self.db.receive_purchase_order(order_id, operator_id):
            print(f"成功确认收货，订单ID: {order_id}")
            return True
        else:
            print("确认收货失败")
            return False

    def cancel_purchase_order(self, order_id):
        """
        取消采购订单
        
        参数:
            order_id: 订单ID
        
        返回:
            成功返回True，失败返回False
        """
        # 获取订单信息
        order = self.db.query(
            "SELECT * FROM purchase_orders WHERE id = ?",
            (order_id,),
            fetch_one=True
        )
        
        if not order:
            print(f"错误：找不到ID为 {order_id} 的采购订单")
            return False
        
        if order['status'] != 'pending':
            print(f"错误：只能取消待收货的订单，当前状态: {order['status']}")
            return False
        
        # 更新订单状态
        query = "UPDATE purchase_orders SET status = 'cancelled' WHERE id = ?"
        if self.db.execute(query, (order_id,)) is not None:
            print(f"成功取消订单，订单ID: {order_id}")
            return True
        else:
            print("取消订单失败")
            return False

    def get_purchase_orders(self, status=None, start_date=None, end_date=None):
        """
        获取采购订单列表
        
        参数:
            status: 订单状态筛选
            start_date: 开始日期
            end_date: 结束日期
        
        返回:
            订单列表
        """
        query = """
            SELECT po.*, i.name as ingredient_name, i.unit as ingredient_unit
            FROM purchase_orders po
            LEFT JOIN ingredients i ON po.ingredient_id = i.id
            WHERE 1=1
        """
        params = []
        
        if status:
            query += " AND po.status = ?"
            params.append(status)
        
        if start_date:
            query += " AND date(po.order_date) >= ?"
            params.append(start_date)
        
        if end_date:
            query += " AND date(po.order_date) <= ?"
            params.append(end_date)
        
        query += " ORDER BY po.order_date DESC"
        
        return self.db.query(query, params)

    def display_ingredient_list(self, ingredients=None):
        """
        显示食材列表
        
        参数:
            ingredients: 食材列表，为None时显示所有活跃食材
        """
        if ingredients is None:
            ingredients = self.get_all_ingredients()
        
        if not ingredients:
            print("没有找到食材")
            return
        
        print("\n" + "="*100)
        print("食材列表")
        print("="*100)
        print(f"{'ID':<5} {'名称':<15} {'分类':<10} {'单位':<8} {'当前库存':<12} {'最低库存':<10} {'单价':<10} {'供应商':<20}")
        print("-"*100)
        
        for ing in ingredients:
            stock_status = ""
            if ing['current_stock'] <= ing['min_stock']:
                stock_status = " [预警]"
            
            print(f"{ing['id']:<5} {ing['name']:<15} {ing['category'] if ing['category'] else '-':<10} "
                  f"{ing['unit']:<8} {ing['current_stock']:.2f}{stock_status:<12} "
                  f"{ing['min_stock']:<10.2f} ¥{ing['unit_price']:<8.2f} "
                  f"{ing['supplier'] if ing['supplier'] else '-':<20}")
        
        print("="*100)

    def display_purchase_order_list(self, orders=None):
        """
        显示采购订单列表
        
        参数:
            orders: 订单列表，为None时显示所有订单
        """
        if orders is None:
            orders = self.get_purchase_orders()
        
        if not orders:
            print("没有找到采购订单")
            return
        
        print("\n" + "="*120)
        print("采购订单列表")
        print("="*120)
        print(f"{'ID':<5} {'订单号':<20} {'食材':<15} {'数量':<10} {'单价':<10} {'总价':<12} {'状态':<10} {'订单日期':<20}")
        print("-"*120)
        
        status_map = {
            'pending': '待收货',
            'received': '已收货',
            'cancelled': '已取消'
        }
        
        for order in orders:
            status_text = status_map.get(order['status'], order['status'])
            print(f"{order['id']:<5} {order['order_number']:<20} "
                  f"{order['ingredient_name'] if order['ingredient_name'] else '-':<15} "
                  f"{order['quantity']:.2f} {order['ingredient_unit'] if order['ingredient_unit'] else '':<5} "
                  f"¥{order['unit_price']:<8.2f} ¥{order['total_amount']:<10.2f} "
                  f"{status_text:<10} {order['order_date']:<20}")
        
        print("="*120)

    def close(self):
        """关闭数据库连接"""
        self.db.close()


if __name__ == '__main__':
    # 测试采购管理功能
    manager = PurchaseManager()
    
    # 添加示例食材
    print("添加示例食材...")
    manager.add_ingredient(
        name="五花肉",
        unit="千克",
        category="肉类",
        min_stock=5.0,
        unit_price=35.0,
        supplier="本地肉类供应商"
    )
    
    manager.add_ingredient(
        name="青菜",
        unit="千克",
        category="蔬菜",
        min_stock=10.0,
        unit_price=5.0,
        supplier="本地蔬菜基地"
    )
    
    manager.add_ingredient(
        name="黄豆",
        unit="千克",
        category="粮油",
        min_stock=20.0,
        unit_price=8.0,
        supplier="粮油批发市场"
    )
    
    # 显示食材列表
    manager.display_ingredient_list()
    
    # 创建采购订单
    print("\n创建采购订单...")
    order1 = manager.create_purchase_order(
        ingredient_id=1,
        quantity=10.0,
        unit_price=35.0,
        operator_id=1
    )
    
    order2 = manager.create_purchase_order(
        ingredient_id=2,
        quantity=20.0,
        unit_price=5.0,
        operator_id=1
    )
    
    # 显示采购订单
    manager.display_purchase_order_list()
    
    # 确认收货
    if order1:
        print("\n确认订单1收货...")
        manager.receive_purchase_order(order1, operator_id=1)
    
    # 再次显示食材列表（库存应该已更新）
    manager.display_ingredient_list()
    
    # 再次显示采购订单
    manager.display_purchase_order_list()
    
    manager.close()
