# 库存管理和预警模块
from datetime import datetime, timedelta
from database import Database


class InventoryManager:
    def __init__(self):
        self.db = Database()

    def get_low_stock_ingredients(self):
        """
        获取库存不足的食材列表
        
        返回:
            库存不足的食材列表
        """
        return self.db.get_low_stock_ingredients()

    def check_inventory_warnings(self):
        """
        检查库存预警
        
        返回:
            预警信息列表
        """
        low_stock = self.get_low_stock_ingredients()
        warnings = []
        
        for ing in low_stock:
            warning_level = "紧急" if ing['current_stock'] <= ing['min_stock'] * 0.5 else "警告"
            warnings.append({
                'ingredient_id': ing['id'],
                'ingredient_name': ing['name'],
                'current_stock': ing['current_stock'],
                'min_stock': ing['min_stock'],
                'unit': ing['unit'],
                'warning_level': warning_level,
                'message': f"{ing['name']} 库存不足，当前库存: {ing['current_stock']}{ing['unit']}，最低库存: {ing['min_stock']}{ing['unit']}"
            })
        
        return warnings

    def display_inventory_warnings(self):
        """
        显示库存预警信息
        """
        warnings = self.check_inventory_warnings()
        
        if not warnings:
            print("\n[库存状态] 所有食材库存充足，无预警信息。")
            return
        
        print("\n" + "="*80)
        print("⚠️  库存预警信息")
        print("="*80)
        print(f"{'级别':<8} {'食材名称':<15} {'当前库存':<15} {'最低库存':<15} {'状态':<20}")
        print("-"*80)
        
        for warning in warnings:
            status = f"缺少 {warning['min_stock'] - warning['current_stock']:.2f}{warning['unit']}"
            print(f"{warning['warning_level']:<8} {warning['ingredient_name']:<15} "
                  f"{warning['current_stock']:.2f}{warning['unit']:<10} "
                  f"{warning['min_stock']:.2f}{warning['unit']:<10} {status:<20}")
        
        print("="*80)
        print(f"共发现 {len(warnings)} 条库存预警信息，请及时处理！")

    def adjust_inventory(self, ingredient_id, quantity, transaction_type, operator_id=None, notes=None):
        """
        调整库存
        
        参数:
            ingredient_id: 食材ID
            quantity: 调整数量（正数为增加，负数为减少）
            transaction_type: 交易类型（purchase, use, adjust, waste）
            operator_id: 操作人ID
            notes: 备注
        
        返回:
            成功返回True，失败返回False
        """
        # 验证交易类型
        valid_types = ['purchase', 'use', 'adjust', 'waste']
        if transaction_type not in valid_types:
            print(f"错误：交易类型无效，有效类型: {', '.join(valid_types)}")
            return False
        
        # 检查食材是否存在
        ingredient = self.db.get_ingredient_by_id(ingredient_id)
        if not ingredient:
            print(f"错误：找不到ID为 {ingredient_id} 的食材")
            return False
        
        # 检查库存是否足够（如果是减少库存）
        if quantity < 0 and ingredient['current_stock'] + quantity < 0:
            print(f"错误：库存不足，当前库存: {ingredient['current_stock']}{ingredient['unit']}，尝试减少: {abs(quantity)}{ingredient['unit']}")
            return False
        
        if self.db.update_ingredient_stock(
            ingredient_id=ingredient_id,
            quantity=quantity,
            transaction_type=transaction_type,
            operator_id=operator_id,
            notes=notes
        ):
            action = "增加" if quantity > 0 else "减少"
            print(f"成功{action}库存: {ingredient['name']} {abs(quantity)}{ingredient['unit']}")
            return True
        else:
            print("库存调整失败")
            return False

    def use_ingredients(self, ingredient_usage_list, operator_id=None):
        """
        批量使用食材（用于制作菜品）
        
        参数:
            ingredient_usage_list: 食材使用列表，格式为 [{'ingredient_id': 1, 'quantity': 0.5}, ...]
            operator_id: 操作人ID
        
        返回:
            成功返回True，失败返回False
        """
        for usage in ingredient_usage_list:
            ingredient_id = usage.get('ingredient_id')
            quantity = usage.get('quantity', 0)
            
            if quantity <= 0:
                print(f"警告：跳过无效的使用数量，食材ID: {ingredient_id}")
                continue
            
            # 使用食材，数量为负
            if not self.adjust_inventory(
                ingredient_id=ingredient_id,
                quantity=-quantity,
                transaction_type='use',
                operator_id=operator_id,
                notes="制作菜品消耗"
            ):
                print(f"错误：使用食材失败，食材ID: {ingredient_id}")
                return False
        
        print("成功批量使用食材")
        return True

    def get_inventory_transactions(self, ingredient_id=None, transaction_type=None, 
                                    start_date=None, end_date=None, limit=50):
        """
        获取库存变动记录
        
        参数:
            ingredient_id: 食材ID筛选
            transaction_type: 交易类型筛选
            start_date: 开始日期
            end_date: 结束日期
            limit: 返回记录数量限制
        
        返回:
            库存变动记录列表
        """
        query = """
            SELECT it.*, i.name as ingredient_name, i.unit as ingredient_unit
            FROM inventory_transactions it
            LEFT JOIN ingredients i ON it.ingredient_id = i.id
            WHERE 1=1
        """
        params = []
        
        if ingredient_id:
            query += " AND it.ingredient_id = ?"
            params.append(ingredient_id)
        
        if transaction_type:
            query += " AND it.transaction_type = ?"
            params.append(transaction_type)
        
        if start_date:
            query += " AND date(it.transaction_date) >= ?"
            params.append(start_date)
        
        if end_date:
            query += " AND date(it.transaction_date) <= ?"
            params.append(end_date)
        
        query += " ORDER BY it.transaction_date DESC LIMIT ?"
        params.append(limit)
        
        return self.db.query(query, params)

    def display_inventory_transactions(self, transactions=None):
        """
        显示库存变动记录
        
        参数:
            transactions: 变动记录列表，为None时显示最近50条
        """
        if transactions is None:
            transactions = self.get_inventory_transactions()
        
        if not transactions:
            print("没有找到库存变动记录")
            return
        
        type_map = {
            'purchase': '采购入库',
            'use': '使用消耗',
            'adjust': '库存调整',
            'waste': '报损'
        }
        
        print("\n" + "="*120)
        print("库存变动记录")
        print("="*120)
        print(f"{'ID':<5} {'食材':<15} {'类型':<12} {'变动数量':<15} {'变动前':<12} {'变动后':<12} {'日期':<25} {'备注':<20}")
        print("-"*120)
        
        for trans in transactions:
            type_text = type_map.get(trans['transaction_type'], trans['transaction_type'])
            quantity_text = f"+{trans['quantity']:.2f}" if trans['quantity'] > 0 else f"{trans['quantity']:.2f}"
            notes = trans['notes'] if trans['notes'] else "-"
            if len(notes) > 15:
                notes = notes[:15] + "..."
            
            print(f"{trans['id']:<5} {trans['ingredient_name'] if trans['ingredient_name'] else '-':<15} "
                  f"{type_text:<12} {quantity_text} {trans['ingredient_unit'] if trans['ingredient_unit'] else '':<8} "
                  f"{trans['previous_stock']:.2f}{'':<6} {trans['current_stock']:.2f}{'':<6} "
                  f"{trans['transaction_date']:<25} {notes:<20}")
        
        print("="*120)

    def get_inventory_summary(self):
        """
        获取库存汇总信息
        
        返回:
            库存汇总字典
        """
        # 总库存价值
        value_query = """
            SELECT SUM(current_stock * unit_price) as total_value
            FROM ingredients
            WHERE status = 'active'
        """
        total_value = self.db.query(value_query, fetch_one=True)
        
        # 食材分类统计
        category_query = """
            SELECT category, COUNT(*) as count, SUM(current_stock) as total_stock
            FROM ingredients
            WHERE status = 'active'
            GROUP BY category
        """
        category_stats = self.db.query(category_query)
        
        # 库存预警统计
        warning_query = """
            SELECT COUNT(*) as warning_count
            FROM ingredients
            WHERE current_stock <= min_stock AND status = 'active'
        """
        warning_count = self.db.query(warning_query, fetch_one=True)
        
        # 总食材数量
        total_query = """
            SELECT COUNT(*) as total_count
            FROM ingredients
            WHERE status = 'active'
        """
        total_count = self.db.query(total_query, fetch_one=True)
        
        return {
            'total_ingredients': total_count['total_count'] if total_count else 0,
            'total_value': total_value['total_value'] if total_value and total_value['total_value'] else 0,
            'warning_count': warning_count['warning_count'] if warning_count else 0,
            'category_stats': category_stats or []
        }

    def display_inventory_summary(self):
        """
        显示库存汇总信息
        """
        summary = self.get_inventory_summary()
        
        print("\n" + "="*80)
        print("📊 库存汇总")
        print("="*80)
        print(f"食材总数: {summary['total_ingredients']} 种")
        print(f"库存总价值: ¥{summary['total_value']:.2f}")
        print(f"库存预警数: {summary['warning_count']} 种")
        
        if summary['category_stats']:
            print("\n按分类统计:")
            for stat in summary['category_stats']:
                category = stat['category'] if stat['category'] else '未分类'
                print(f"  - {category}: {stat['count']} 种，总库存: {stat['total_stock']:.2f}")
        
        print("="*80)

    def do_inventory_check(self, ingredient_check_list, operator_id=None):
        """
        执行库存盘点
        
        参数:
            ingredient_check_list: 盘点列表，格式为 [{'ingredient_id': 1, 'actual_stock': 10.5}, ...]
            operator_id: 操作人ID
        
        返回:
            盘点差异列表
        """
        discrepancies = []
        
        for check in ingredient_check_list:
            ingredient_id = check.get('ingredient_id')
            actual_stock = check.get('actual_stock')
            
            if actual_stock is None:
                continue
            
            # 获取当前系统库存
            ingredient = self.db.get_ingredient_by_id(ingredient_id)
            if not ingredient:
                print(f"警告：找不到食材ID: {ingredient_id}")
                continue
            
            system_stock = ingredient['current_stock']
            difference = actual_stock - system_stock
            
            if abs(difference) > 0.001:  # 考虑浮点精度
                discrepancies.append({
                    'ingredient_id': ingredient_id,
                    'ingredient_name': ingredient['name'],
                    'system_stock': system_stock,
                    'actual_stock': actual_stock,
                    'difference': difference,
                    'unit': ingredient['unit']
                })
                
                # 调整库存
                if difference != 0:
                    self.adjust_inventory(
                        ingredient_id=ingredient_id,
                        quantity=difference,
                        transaction_type='adjust',
                        operator_id=operator_id,
                        notes=f"库存盘点调整，系统库存: {system_stock}{ingredient['unit']}，实际库存: {actual_stock}{ingredient['unit']}"
                    )
        
        return discrepancies

    def close(self):
        """关闭数据库连接"""
        self.db.close()


if __name__ == '__main__':
    # 测试库存管理功能
    manager = InventoryManager()
    
    # 显示库存汇总
    manager.display_inventory_summary()
    
    # 检查库存预警
    manager.display_inventory_warnings()
    
    # 显示库存变动记录
    manager.display_inventory_transactions()
    
    manager.close()
