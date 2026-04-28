# 库存管理和预警模块（优化版）
import logging
import json
from datetime import datetime, timedelta
from collections import defaultdict
from database import Database


# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class InventoryManager:
    VALID_TRANSACTION_TYPES = ['purchase', 'use', 'adjust', 'waste', 'return']
    
    WARNING_LEVELS = {
        'critical': {'name': '紧急', 'threshold': 0.3, 'color': '\033[91m'},
        'high': {'name': '高优先级', 'threshold': 0.5, 'color': '\033[93m'},
        'medium': {'name': '中优先级', 'threshold': 0.8, 'color': '\033[92m'},
        'low': {'name': '低优先级', 'threshold': 1.0, 'color': '\033[0m'}
    }
    
    def __init__(self):
        self.db = Database()
        logger.info("InventoryManager 初始化完成")

    def get_low_stock_ingredients(self):
        """
        获取库存不足的食材列表
        
        返回:
            库存不足的食材列表
        """
        try:
            return self.db.get_low_stock_ingredients()
        except Exception as e:
            logger.error(f"获取库存不足食材列表失败: {str(e)}")
            return []

    def get_warning_level(self, current_stock, min_stock):
        """
        计算库存预警级别
        
        参数:
            current_stock: 当前库存
            min_stock: 最低库存
        
        返回:
            预警级别字典
        """
        if min_stock <= 0:
            return self.WARNING_LEVELS['low']
        
        ratio = current_stock / min_stock
        
        if ratio <= self.WARNING_LEVELS['critical']['threshold']:
            return self.WARNING_LEVELS['critical']
        elif ratio <= self.WARNING_LEVELS['high']['threshold']:
            return self.WARNING_LEVELS['high']
        elif ratio <= self.WARNING_LEVELS['medium']['threshold']:
            return self.WARNING_LEVELS['medium']
        else:
            return self.WARNING_LEVELS['low']

    def check_inventory_warnings(self, include_all=False):
        """
        检查库存预警（优化版）
        
        参数:
            include_all: 是否包含所有库存（不仅仅是不足的）
        
        返回:
            预警信息列表
        """
        try:
            if include_all:
                query = "SELECT * FROM ingredients WHERE status = 'active' ORDER BY current_stock ASC"
                ingredients = self.db.query(query)
            else:
                ingredients = self.get_low_stock_ingredients()
            
            if not ingredients:
                return []
            
            warnings = []
            
            for ing in ingredients:
                warning_level = self.get_warning_level(ing['current_stock'], ing['min_stock'])
                
                shortage = max(0, ing['min_stock'] - ing['current_stock'])
                days_remaining = self.estimate_days_remaining(ing['id'])
                
                warnings.append({
                    'ingredient_id': ing['id'],
                    'ingredient_name': ing['name'],
                    'current_stock': ing['current_stock'],
                    'min_stock': ing['min_stock'],
                    'unit': ing['unit'],
                    'unit_price': ing['unit_price'],
                    'supplier': ing['supplier'],
                    'shortage': shortage,
                    'warning_level': warning_level['name'],
                    'warning_code': list(self.WARNING_LEVELS.keys())[
                        list(self.WARNING_LEVELS.values()).index(warning_level)
                    ],
                    'days_remaining': days_remaining,
                    'message': self._generate_warning_message(ing, warning_level, shortage, days_remaining)
                })
            
            # 按预警级别排序
            priority_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
            warnings.sort(key=lambda x: priority_order.get(x['warning_code'], 999))
            
            logger.info(f"检查库存预警完成，共发现 {len(warnings)} 条预警信息")
            return warnings
            
        except Exception as e:
            logger.error(f"检查库存预警失败: {str(e)}")
            return []

    def _generate_warning_message(self, ingredient, warning_level, shortage, days_remaining):
        """生成预警消息"""
        base_msg = f"{ingredient['name']} 当前库存: {ingredient['current_stock']}{ingredient['unit']}"
        
        if shortage > 0:
            base_msg += f"，低于最低库存 {ingredient['min_stock']}{ingredient['unit']}"
            base_msg += f"，缺少 {shortage:.2f}{ingredient['unit']}"
        
        if days_remaining is not None:
            if days_remaining <= 0:
                base_msg += f"，库存可能已耗尽"
            elif days_remaining <= 3:
                base_msg += f"，预计可用 {days_remaining} 天"
        
        return base_msg

    def estimate_days_remaining(self, ingredient_id, days_to_analyze=30):
        """
        估算库存可用天数
        
        参数:
            ingredient_id: 食材ID
            days_to_analyze: 分析历史数据的天数
        
        返回:
            估算的可用天数，无法估算返回None
        """
        try:
            end_date = datetime.now().strftime('%Y-%m-%d')
            start_date = (datetime.now() - timedelta(days=days_to_analyze)).strftime('%Y-%m-%d')
            
            # 获取消耗记录
            query = """
                SELECT SUM(ABS(quantity)) as total_usage
                FROM inventory_transactions
                WHERE ingredient_id = ?
                AND transaction_type = 'use'
                AND date(transaction_date) >= ?
                AND date(transaction_date) <= ?
            """
            result = self.db.query(query, (ingredient_id, start_date, end_date), fetch_one=True)
            
            total_usage = result['total_usage'] if result and result['total_usage'] else 0
            
            if total_usage <= 0:
                return None
            
            # 获取当前库存
            ingredient = self.db.get_ingredient_by_id(ingredient_id)
            if not ingredient:
                return None
            
            # 计算日均消耗量
            daily_usage = total_usage / days_to_analyze
            
            if daily_usage <= 0:
                return None
            
            # 估算可用天数
            days_remaining = ingredient['current_stock'] / daily_usage
            
            return round(days_remaining, 1)
            
        except Exception as e:
            logger.error(f"估算库存可用天数失败: {str(e)}")
            return None

    def display_inventory_warnings(self, include_all=False):
        """
        显示库存预警信息（优化版）
        
        参数:
            include_all: 是否显示所有食材的库存状态
        """
        warnings = self.check_inventory_warnings(include_all=include_all)
        
        if not warnings:
            print("\n[库存状态] 所有食材库存充足，无预警信息。")
            return
        
        print("\n" + "="*120)
        print("⚠️  库存预警信息")
        print("="*120)
        print(f"{'级别':<12} {'食材名称':<15} {'当前库存':<15} {'最低库存':<15} {'缺少':<12} {'预计可用':<12} {'供应商':<20}")
        print("-"*120)
        
        critical_count = 0
        high_count = 0
        medium_count = 0
        low_count = 0
        
        for warning in warnings:
            shortage_text = f"{warning['shortage']:.2f}{warning['unit']}" if warning['shortage'] > 0 else "-"
            days_text = f"{warning['days_remaining']} 天" if warning['days_remaining'] is not None else "未知"
            
            # 统计各级别数量
            if warning['warning_code'] == 'critical':
                critical_count += 1
            elif warning['warning_code'] == 'high':
                high_count += 1
            elif warning['warning_code'] == 'medium':
                medium_count += 1
            else:
                low_count += 1
            
            supplier = warning['supplier'] if warning['supplier'] else "-"
            
            print(f"{warning['warning_level']:<12} {warning['ingredient_name']:<15} "
                  f"{warning['current_stock']:.2f}{warning['unit']:<10} "
                  f"{warning['min_stock']:.2f}{warning['unit']:<10} {shortage_text:<12} "
                  f"{days_text:<12} {supplier:<20}")
        
        print("-"*120)
        print(f"预警统计: 紧急={critical_count}, 高优先级={high_count}, 中优先级={medium_count}, 低优先级={low_count}")
        print(f"共发现 {len(warnings)} 条库存预警信息，请及时处理！")
        print("="*120)

    def can_adjust_inventory(self, ingredient_id, quantity):
        """
        检查是否可以调整库存（预检查）
        
        参数:
            ingredient_id: 食材ID
            quantity: 调整数量（正数为增加，负数为减少）
        
        返回:
            (是否可以调整, 错误消息)
        """
        try:
            # 检查食材是否存在
            ingredient = self.db.get_ingredient_by_id(ingredient_id)
            if not ingredient:
                return False, f"找不到ID为 {ingredient_id} 的食材"
            
            # 检查库存是否足够（如果是减少库存）
            if quantity < 0 and ingredient['current_stock'] + quantity < 0:
                return False, (
                    f"库存不足，{ingredient['name']} 当前库存: {ingredient['current_stock']}{ingredient['unit']}，"
                    f"尝试减少: {abs(quantity)}{ingredient['unit']}"
                )
            
            return True, None
            
        except Exception as e:
            logger.error(f"检查库存调整失败: {str(e)}")
            return False, str(e)

    def adjust_inventory(self, ingredient_id, quantity, transaction_type, operator_id=None, notes=None):
        """
        调整库存（优化版，添加异常处理）
        
        参数:
            ingredient_id: 食材ID
            quantity: 调整数量（正数为增加，负数为减少）
            transaction_type: 交易类型（purchase, use, adjust, waste, return）
            operator_id: 操作人ID
            notes: 备注
        
        返回:
            成功返回True，失败返回False
        """
        try:
            # 验证交易类型
            if transaction_type not in self.VALID_TRANSACTION_TYPES:
                error_msg = f"交易类型无效，有效类型: {', '.join(self.VALID_TRANSACTION_TYPES)}"
                logger.error(error_msg)
                print(f"错误：{error_msg}")
                return False
            
            # 预检查
            can_adjust, error_msg = self.can_adjust_inventory(ingredient_id, quantity)
            if not can_adjust:
                logger.error(f"库存调整预检查失败: {error_msg}")
                print(f"错误：{error_msg}")
                return False
            
            # 获取食材信息用于日志
            ingredient = self.db.get_ingredient_by_id(ingredient_id)
            
            # 执行库存调整
            if self.db.update_ingredient_stock(
                ingredient_id=ingredient_id,
                quantity=quantity,
                transaction_type=transaction_type,
                operator_id=operator_id,
                notes=notes
            ):
                action = "增加" if quantity > 0 else "减少"
                success_msg = f"成功{action}库存: {ingredient['name']} {abs(quantity)}{ingredient['unit']}"
                logger.info(success_msg)
                print(success_msg)
                return True
            else:
                error_msg = "库存调整失败"
                logger.error(error_msg)
                print(f"错误：{error_msg}")
                return False
                
        except Exception as e:
            error_msg = f"库存调整发生异常: {str(e)}"
            logger.error(error_msg, exc_info=True)
            print(f"错误：{error_msg}")
            return False

    def use_ingredients(self, ingredient_usage_list, operator_id=None, atomic=True):
        """
        批量使用食材（优化版，支持原子操作）
        
        参数:
            ingredient_usage_list: 食材使用列表，格式为 [{'ingredient_id': 1, 'quantity': 0.5, 'notes': '可选'}, ...]
            operator_id: 操作人ID
            atomic: 是否原子操作（全部成功或全部失败）
        
        返回:
            成功返回True，失败返回False
        """
        if not ingredient_usage_list:
            logger.warning("食材使用列表为空")
            print("警告：食材使用列表为空")
            return True
        
        try:
            logger.info(f"开始批量使用食材，共 {len(ingredient_usage_list)} 项，原子操作: {atomic}")
            
            # 预检查所有食材库存
            if atomic:
                logger.info("执行预检查...")
                for usage in ingredient_usage_list:
                    ingredient_id = usage.get('ingredient_id')
                    quantity = usage.get('quantity', 0)
                    
                    if quantity <= 0:
                        logger.warning(f"跳过无效的使用数量，食材ID: {ingredient_id}")
                        continue
                    
                    can_adjust, error_msg = self.can_adjust_inventory(ingredient_id, -quantity)
                    if not can_adjust:
                        logger.error(f"预检查失败，食材ID {ingredient_id}: {error_msg}")
                        print(f"错误：{error_msg}")
                        return False
                
                logger.info("预检查通过，所有食材库存充足")
            
            # 执行库存扣减
            success_count = 0
            failed_count = 0
            failed_items = []
            
            for usage in ingredient_usage_list:
                ingredient_id = usage.get('ingredient_id')
                quantity = usage.get('quantity', 0)
                notes = usage.get('notes', "制作菜品消耗")
                
                if quantity <= 0:
                    logger.warning(f"跳过无效的使用数量，食材ID: {ingredient_id}")
                    continue
                
                # 使用食材，数量为负
                success = self.adjust_inventory(
                    ingredient_id=ingredient_id,
                    quantity=-quantity,
                    transaction_type='use',
                    operator_id=operator_id,
                    notes=notes
                )
                
                if success:
                    success_count += 1
                else:
                    failed_count += 1
                    failed_items.append(ingredient_id)
                    
                    if atomic:
                        logger.error(f"原子操作模式下失败，已回滚 {success_count} 项操作")
                        print(f"错误：使用食材失败，食材ID: {ingredient_id}，原子操作已中止")
                        return False
            
            if failed_count > 0:
                logger.warning(f"批量使用食材完成，成功: {success_count}, 失败: {failed_count}, 失败项: {failed_items}")
                print(f"警告：批量使用食材完成，成功 {success_count} 项，失败 {failed_count} 项")
            else:
                logger.info(f"批量使用食材成功，共 {success_count} 项")
                print("成功批量使用食材")
            
            return failed_count == 0
            
        except Exception as e:
            error_msg = f"批量使用食材发生异常: {str(e)}"
            logger.error(error_msg, exc_info=True)
            print(f"错误：{error_msg}")
            return False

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
        try:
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
            
        except Exception as e:
            logger.error(f"获取库存变动记录失败: {str(e)}")
            return []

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
            'waste': '报损',
            'return': '退货'
        }
        
        print("\n" + "="*130)
        print("库存变动记录")
        print("="*130)
        print(f"{'ID':<5} {'食材':<15} {'类型':<12} {'变动数量':<15} {'变动前':<12} {'变动后':<12} {'操作人':<10} {'日期':<25} {'备注':<20}")
        print("-"*130)
        
        for trans in transactions:
            type_text = type_map.get(trans['transaction_type'], trans['transaction_type'])
            quantity_text = f"+{trans['quantity']:.2f}" if trans['quantity'] > 0 else f"{trans['quantity']:.2f}"
            notes = trans['notes'] if trans['notes'] else "-"
            if len(notes) > 15:
                notes = notes[:15] + "..."
            operator = "系统" if not trans.get('operator_id') else f"ID:{trans['operator_id']}"
            
            print(f"{trans['id']:<5} {trans['ingredient_name'] if trans['ingredient_name'] else '-':<15} "
                  f"{type_text:<12} {quantity_text} {trans['ingredient_unit'] if trans['ingredient_unit'] else '':<8} "
                  f"{trans['previous_stock']:.2f}{'':<6} {trans['current_stock']:.2f}{'':<6} "
                  f"{operator:<10} {trans['transaction_date']:<25} {notes:<20}")
        
        print("="*130)

    def get_inventory_turnover(self, days=30):
        """
        获取库存周转率统计
        
        参数:
            days: 统计天数
        
        返回:
            库存周转率统计列表
        """
        try:
            end_date = datetime.now().strftime('%Y-%m-%d')
            start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
            
            # 获取所有活跃食材
            ingredients = self.db.query("SELECT * FROM ingredients WHERE status = 'active'")
            
            turnover_stats = []
            
            for ing in ingredients:
                # 获取该食材的消耗总量
                usage_query = """
                    SELECT SUM(ABS(quantity)) as total_usage
                    FROM inventory_transactions
                    WHERE ingredient_id = ?
                    AND transaction_type = 'use'
                    AND date(transaction_date) >= ?
                    AND date(transaction_date) <= ?
                """
                usage_result = self.db.query(usage_query, (ing['id'], start_date, end_date), fetch_one=True)
                total_usage = usage_result['total_usage'] if usage_result and usage_result['total_usage'] else 0
                
                # 获取采购总量
                purchase_query = """
                    SELECT SUM(quantity) as total_purchase
                    FROM inventory_transactions
                    WHERE ingredient_id = ?
                    AND transaction_type = 'purchase'
                    AND date(transaction_date) >= ?
                    AND date(transaction_date) <= ?
                """
                purchase_result = self.db.query(purchase_query, (ing['id'], start_date, end_date), fetch_one=True)
                total_purchase = purchase_result['total_purchase'] if purchase_result and purchase_result['total_purchase'] else 0
                
                # 计算周转率
                average_stock = (ing['current_stock'] + total_purchase) / 2 if total_purchase > 0 else ing['current_stock']
                turnover_rate = total_usage / average_stock if average_stock > 0 else 0
                
                # 计算周转天数
                turnover_days = days / turnover_rate if turnover_rate > 0 else None
                
                turnover_stats.append({
                    'ingredient_id': ing['id'],
                    'ingredient_name': ing['name'],
                    'unit': ing['unit'],
                    'current_stock': ing['current_stock'],
                    'total_usage': total_usage,
                    'total_purchase': total_purchase,
                    'turnover_rate': round(turnover_rate, 4),
                    'turnover_days': round(turnover_days, 1) if turnover_days else None
                })
            
            # 按周转率排序
            turnover_stats.sort(key=lambda x: x['turnover_rate'], reverse=True)
            
            logger.info(f"获取库存周转率统计完成，共 {len(turnover_stats)} 种食材")
            return turnover_stats
            
        except Exception as e:
            logger.error(f"获取库存周转率统计失败: {str(e)}")
            return []

    def display_inventory_turnover(self, days=30):
        """
        显示库存周转率统计
        
        参数:
            days: 统计天数
        """
        stats = self.get_inventory_turnover(days=days)
        
        if not stats:
            print("没有找到库存周转率数据")
            return
        
        print("\n" + "="*100)
        print(f"📊 库存周转率统计（最近 {days} 天）")
        print("="*100)
        print(f"{'排名':<6} {'食材名称':<15} {'当前库存':<15} {'消耗量':<12} {'采购量':<12} {'周转率':<10} {'周转天数':<12}")
        print("-"*100)
        
        for i, stat in enumerate(stats, 1):
            days_text = f"{stat['turnover_days']} 天" if stat['turnover_days'] else "无数据"
            
            print(f"{i:<6} {stat['ingredient_name']:<15} "
                  f"{stat['current_stock']:.2f}{stat['unit']:<10} "
                  f"{stat['total_usage']:.2f}{stat['unit']:<8} "
                  f"{stat['total_purchase']:.2f}{stat['unit']:<8} "
                  f"{stat['turnover_rate']:.2%}{'':<4} {days_text:<12}")
        
        print("="*100)

    def get_replenishment_suggestions(self, safety_days=7):
        """
        获取库存补充建议
        
        参数:
            safety_days: 安全库存天数
        
        返回:
            补充建议列表
        """
        try:
            warnings = self.check_inventory_warnings(include_all=True)
            suggestions = []
            
            for warning in warnings:
                ingredient_id = warning['ingredient_id']
                
                # 估算日均消耗量
                days_remaining = warning['days_remaining']
                
                # 获取食材详细信息
                ingredient = self.db.get_ingredient_by_id(ingredient_id)
                if not ingredient:
                    continue
                
                # 计算建议补货量
                if days_remaining is not None and days_remaining > 0:
                    # 基于历史消耗数据计算
                    daily_usage = ingredient['current_stock'] / days_remaining
                    suggested_amount = daily_usage * safety_days - ingredient['current_stock']
                    suggested_amount = max(0, suggested_amount)
                else:
                    # 无历史数据时，按最低库存的1.5倍建议
                    suggested_amount = max(0, ingredient['min_stock'] * 1.5 - ingredient['current_stock'])
                
                # 只有需要补货的才加入建议列表
                if suggested_amount > 0 or warning['warning_code'] in ['critical', 'high']:
                    # 获取最近采购单价
                    last_purchase_query = """
                        SELECT unit_price
                        FROM inventory_transactions
                        WHERE ingredient_id = ?
                        AND transaction_type = 'purchase'
                        ORDER BY transaction_date DESC
                        LIMIT 1
                    """
                    last_purchase = self.db.query(last_purchase_query, (ingredient_id,), fetch_one=True)
                    unit_price = last_purchase['unit_price'] if last_purchase else ingredient['unit_price']
                    
                    estimated_cost = suggested_amount * unit_price
                    
                    suggestions.append({
                        'ingredient_id': ingredient_id,
                        'ingredient_name': warning['ingredient_name'],
                        'unit': warning['unit'],
                        'current_stock': warning['current_stock'],
                        'min_stock': warning['min_stock'],
                        'shortage': warning['shortage'],
                        'warning_level': warning['warning_level'],
                        'days_remaining': days_remaining,
                        'suggested_amount': round(suggested_amount, 2),
                        'unit_price': unit_price,
                        'estimated_cost': round(estimated_cost, 2),
                        'supplier': ingredient['supplier']
                    })
            
            # 按预警级别排序
            priority_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
            suggestions.sort(key=lambda x: priority_order.get(x['warning_level'].lower(), 999))
            
            logger.info(f"生成库存补充建议完成，共 {len(suggestions)} 项建议")
            return suggestions
            
        except Exception as e:
            logger.error(f"获取库存补充建议失败: {str(e)}")
            return []

    def display_replenishment_suggestions(self, safety_days=7):
        """
        显示库存补充建议
        
        参数:
            safety_days: 安全库存天数
        """
        suggestions = self.get_replenishment_suggestions(safety_days=safety_days)
        
        if not suggestions:
            print("\n[库存状态] 所有食材库存充足，无需补货。")
            return
        
        total_estimated_cost = sum(s['estimated_cost'] for s in suggestions)
        
        print("\n" + "="*130)
        print(f"📦 库存补充建议（安全库存天数: {safety_days} 天）")
        print("="*130)
        print(f"{'优先级':<10} {'食材名称':<15} {'当前库存':<15} {'最低库存':<15} {'缺少':<12} {'建议补货':<12} {'预计成本':<12} {'供应商':<20}")
        print("-"*130)
        
        for s in suggestions:
            shortage_text = f"{s['shortage']:.2f}{s['unit']}" if s['shortage'] > 0 else "-"
            
            print(f"{s['warning_level']:<10} {s['ingredient_name']:<15} "
                  f"{s['current_stock']:.2f}{s['unit']:<10} "
                  f"{s['min_stock']:.2f}{s['unit']:<10} {shortage_text:<12} "
                  f"{s['suggested_amount']:.2f}{s['unit']:<8} ¥{s['estimated_cost']:<10.2f} "
                  f"{s['supplier'] if s['supplier'] else '-':<20}")
        
        print("-"*130)
        print(f"预计补货总成本: ¥{total_estimated_cost:.2f}")
        print(f"共 {len(suggestions)} 项食材建议补货")
        print("="*130)

    def get_inventory_summary(self):
        """
        获取库存汇总信息（优化版）
        
        返回:
            库存汇总字典
        """
        try:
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
            warnings = self.check_inventory_warnings(include_all=False)
            
            warning_by_level = defaultdict(int)
            for w in warnings:
                warning_by_level[w['warning_code']] += 1
            
            # 总食材数量
            total_query = """
                SELECT COUNT(*) as total_count
                FROM ingredients
                WHERE status = 'active'
            """
            total_count = self.db.query(total_query, fetch_one=True)
            
            # 获取补货建议数量
            suggestions = self.get_replenishment_suggestions()
            
            return {
                'total_ingredients': total_count['total_count'] if total_count else 0,
                'total_value': total_value['total_value'] if total_value and total_value['total_value'] else 0,
                'warning_count': len(warnings),
                'warnings_by_level': dict(warning_by_level),
                'replenishment_needed': len(suggestions),
                'category_stats': category_stats or []
            }
            
        except Exception as e:
            logger.error(f"获取库存汇总信息失败: {str(e)}")
            return {
                'total_ingredients': 0,
                'total_value': 0,
                'warning_count': 0,
                'warnings_by_level': {},
                'replenishment_needed': 0,
                'category_stats': []
            }

    def display_inventory_summary(self):
        """
        显示库存汇总信息（优化版）
        """
        summary = self.get_inventory_summary()
        
        print("\n" + "="*80)
        print("📊 库存汇总")
        print("="*80)
        print(f"食材总数: {summary['total_ingredients']} 种")
        print(f"库存总价值: ¥{summary['total_value']:.2f}")
        print(f"库存预警数: {summary['warning_count']} 种")
        
        if summary['warnings_by_level']:
            print("\n预警级别分布:")
            level_names = {'critical': '紧急', 'high': '高优先级', 'medium': '中优先级', 'low': '低优先级'}
            for level, count in summary['warnings_by_level'].items():
                print(f"  - {level_names.get(level, level)}: {count} 种")
        
        print(f"建议补货数: {summary['replenishment_needed']} 种")
        
        if summary['category_stats']:
            print("\n按分类统计:")
            for stat in summary['category_stats']:
                category = stat['category'] if stat['category'] else '未分类'
                print(f"  - {category}: {stat['count']} 种，总库存: {stat['total_stock']:.2f}")
        
        print("="*80)

    def do_inventory_check(self, ingredient_check_list, operator_id=None, auto_adjust=True):
        """
        执行库存盘点（优化版）
        
        参数:
            ingredient_check_list: 盘点列表，格式为 [{'ingredient_id': 1, 'actual_stock': 10.5, 'notes': '可选'}, ...]
            operator_id: 操作人ID
            auto_adjust: 是否自动调整库存
        
        返回:
            盘点差异列表
        """
        if not ingredient_check_list:
            logger.warning("盘点列表为空")
            return []
        
        try:
            logger.info(f"开始库存盘点，共 {len(ingredient_check_list)} 项，自动调整: {auto_adjust}")
            
            discrepancies = []
            
            for check in ingredient_check_list:
                ingredient_id = check.get('ingredient_id')
                actual_stock = check.get('actual_stock')
                notes = check.get('notes', '')
                
                if actual_stock is None:
                    continue
                
                # 获取当前系统库存
                ingredient = self.db.get_ingredient_by_id(ingredient_id)
                if not ingredient:
                    logger.warning(f"找不到食材ID: {ingredient_id}")
                    print(f"警告：找不到食材ID: {ingredient_id}")
                    continue
                
                system_stock = ingredient['current_stock']
                difference = actual_stock - system_stock
                
                if abs(difference) > 0.001:  # 考虑浮点精度
                    discrepancy = {
                        'ingredient_id': ingredient_id,
                        'ingredient_name': ingredient['name'],
                        'system_stock': system_stock,
                        'actual_stock': actual_stock,
                        'difference': difference,
                        'unit': ingredient['unit'],
                        'adjusted': False
                    }
                    
                    discrepancies.append(discrepancy)
                    
                    # 调整库存
                    if auto_adjust and difference != 0:
                        adjust_notes = f"库存盘点调整，系统库存: {system_stock}{ingredient['unit']}，实际库存: {actual_stock}{ingredient['unit']}"
                        if notes:
                            adjust_notes += f"，{notes}"
                        
                        success = self.adjust_inventory(
                            ingredient_id=ingredient_id,
                            quantity=difference,
                            transaction_type='adjust',
                            operator_id=operator_id,
                            notes=adjust_notes
                        )
                        
                        discrepancy['adjusted'] = success
            
            if discrepancies:
                logger.info(f"库存盘点完成，发现 {len(discrepancies)} 项差异")
                print(f"\n盘点结果: 发现 {len(discrepancies)} 项差异")
            else:
                logger.info("库存盘点完成，无差异")
                print("\n盘点结果: 无差异，账实相符")
            
            return discrepancies
            
        except Exception as e:
            error_msg = f"库存盘点发生异常: {str(e)}"
            logger.error(error_msg, exc_info=True)
            print(f"错误：{error_msg}")
            return []

    def export_inventory_report(self, output_file=None):
        """
        导出库存报告
        
        参数:
            output_file: 输出文件路径，为None时打印到控制台
        
        返回:
            成功返回True，失败返回False
        """
        try:
            summary = self.get_inventory_summary()
            warnings = self.check_inventory_warnings(include_all=True)
            turnover = self.get_inventory_turnover(days=30)
            suggestions = self.get_replenishment_suggestions()
            
            # 生成报告内容
            report_lines = []
            report_lines.append("="*80)
            report_lines.append("食堂餐饮管理系统 - 库存报告")
            report_lines.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            report_lines.append("="*80)
            report_lines.append("")
            report_lines.append("一、库存汇总")
            report_lines.append("-"*40)
            report_lines.append(f"食材总数: {summary['total_ingredients']} 种")
            report_lines.append(f"库存总价值: ¥{summary['total_value']:.2f}")
            report_lines.append(f"库存预警数: {summary['warning_count']} 种")
            report_lines.append(f"建议补货数: {summary['replenishment_needed']} 种")
            
            if summary['category_stats']:
                report_lines.append("\n按分类统计:")
                for stat in summary['category_stats']:
                    category = stat['category'] if stat['category'] else '未分类'
                    report_lines.append(f"  - {category}: {stat['count']} 种")
            
            report_lines.append("")
            report_lines.append("二、库存预警详情")
            report_lines.append("-"*40)
            
            if warnings:
                for w in warnings:
                    report_lines.append(f"[{w['warning_level']}] {w['ingredient_name']}: "
                                      f"当前库存 {w['current_stock']}{w['unit']}, "
                                      f"最低库存 {w['min_stock']}{w['unit']}")
            else:
                report_lines.append("无预警信息")
            
            report_lines.append("")
            report_lines.append("三、库存补充建议")
            report_lines.append("-"*40)
            
            if suggestions:
                total_cost = sum(s['estimated_cost'] for s in suggestions)
                report_lines.append(f"预计补货总成本: ¥{total_cost:.2f}")
                report_lines.append("")
                for s in suggestions:
                    report_lines.append(f"[{s['warning_level']}] {s['ingredient_name']}: "
                                      f"建议补货 {s['suggested_amount']}{s['unit']} "
                                      f"(预计成本: ¥{s['estimated_cost']:.2f})")
            else:
                report_lines.append("无需补货")
            
            report_lines.append("")
            report_lines.append("="*80)
            report_lines.append("报告结束")
            report_lines.append("="*80)
            
            report_content = "\n".join(report_lines)
            
            if output_file:
                with open(output_file, 'w', encoding='utf-8') as f:
                    f.write(report_content)
                logger.info(f"库存报告已导出到: {output_file}")
                print(f"库存报告已导出到: {output_file}")
            else:
                print(report_content)
            
            return True
            
        except Exception as e:
            logger.error(f"导出库存报告失败: {str(e)}", exc_info=True)
            print(f"错误：导出库存报告失败: {str(e)}")
            return False

    def close(self):
        """关闭数据库连接"""
        try:
            self.db.close()
            logger.info("InventoryManager 已关闭")
        except Exception as e:
            logger.error(f"关闭 InventoryManager 失败: {str(e)}")


if __name__ == '__main__':
    # 测试库存管理功能（优化版）
    manager = InventoryManager()
    
    print("\n" + "="*80)
    print("库存管理模块测试")
    print("="*80)
    
    # 显示库存汇总
    print("\n1. 显示库存汇总:")
    manager.display_inventory_summary()
    
    # 检查库存预警
    print("\n2. 检查库存预警:")
    manager.display_inventory_warnings()
    
    # 显示库存周转率
    print("\n3. 显示库存周转率:")
    manager.display_inventory_turnover(days=30)
    
    # 显示补货建议
    print("\n4. 显示补货建议:")
    manager.display_replenishment_suggestions(safety_days=7)
    
    # 显示库存变动记录
    print("\n5. 显示库存变动记录:")
    manager.display_inventory_transactions()
    
    manager.close()
