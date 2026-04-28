#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
食堂餐饮管理系统
基于 Python 开发，完整实现菜谱管理、食材采购、库存预警、
刷卡就餐、充值消费、收支统计、卫生检查等核心功能。
"""

import sys
from datetime import datetime
from getpass import getpass

# 导入各个模块
from config import SYSTEM_CONFIG, DATABASE_CONFIG
from database import initialize_database, Database
from recipe_manager import RecipeManager
from purchase_manager import PurchaseManager
from inventory_manager import InventoryManager
from transaction_manager import TransactionManager
from statistics_manager import StatisticsManager
from hygiene_manager import HygieneManager
from security import RolePermission, AuthSecurity


class CanteenManagementSystem:
    def __init__(self):
        initialize_database()
        
        self.recipe_manager = RecipeManager()
        self.purchase_manager = PurchaseManager()
        self.inventory_manager = InventoryManager()
        self.transaction_manager = TransactionManager()
        self.statistics_manager = StatisticsManager()
        self.hygiene_manager = HygieneManager()
        
        self.current_user = None
        
        self.system_name = SYSTEM_CONFIG['system_name']
        self.version = SYSTEM_CONFIG['version']
        
        self._menu_permissions = {
            1: {'permission': 'recipe_view', 'manage_permission': 'recipe_manage', 'text': '菜谱管理'},
            2: {'permission': 'purchase_view', 'manage_permission': 'purchase_manage', 'text': '食材采购管理'},
            3: {'permission': 'inventory_view', 'manage_permission': 'inventory_manage', 'text': '库存管理'},
            4: {'permission': 'transaction_manage', 'text': '交易管理（刷卡/充值）'},
            5: {'permission': 'statistics_view', 'text': '统计分析'},
            6: {'permission': 'hygiene_view', 'manage_permission': 'hygiene_manage', 'text': '卫生检查管理'},
            8: {'permission': 'system_config', 'text': '系统管理'},
            7: {'permission': None, 'text': '切换用户'},
            0: {'permission': None, 'text': '退出系统'},
        }

    def has_permission(self, permission):
        """
        检查当前用户是否有指定权限
        
        参数:
            permission: 权限名称
        
        返回:
            有权限返回True，否则返回False
        """
        if not self.current_user:
            return False
        
        if permission is None:
            return True
        
        role = self.current_user.get('role')
        return RolePermission.has_permission(role, permission)

    def check_permission(self, permission):
        """
        检查权限并显示提示
        
        参数:
            permission: 权限名称
        
        返回:
            有权限返回True，否则返回False
        """
        if not self.has_permission(permission):
            print("\n错误：权限不足，无法执行此操作！")
            role_name = RolePermission.get_role_name(self.current_user.get('role', 'user')) if self.current_user else '未知'
            print(f"当前角色: {role_name}，需要权限: {permission}")
            self.pause()
            return False
        return True

    def get_available_menu_items(self):
        """
        获取当前用户可用的菜单项
        
        返回:
            可用的菜单项字典
        """
        available = {}
        for key, item in self._menu_permissions.items():
            permission = item.get('permission')
            manage_permission = item.get('manage_permission')
            
            if permission is None:
                available[key] = item
            elif self.has_permission(permission):
                available[key] = item
            elif manage_permission and self.has_permission(manage_permission):
                available[key] = item
        
        return available

    def clear_screen(self):
        """清屏"""
        import os
        os.system('cls' if os.name == 'nt' else 'clear')

    def print_header(self, title=""):
        """打印标题"""
        self.clear_screen()
        print("="*80)
        print(f"{self.system_name} v{self.version}")
        if title:
            print(f"- {title}")
        if self.current_user:
            print(f"当前用户: {self.current_user['name']} ({self.current_user['role']})")
        print("="*80)
        print()

    def pause(self):
        """暂停等待用户输入"""
        input("\n按回车键继续...")

    def get_input(self, prompt, required=True, default=None):
        """获取用户输入"""
        while True:
            if default:
                value = input(f"{prompt} (默认: {default}): ").strip()
                if not value:
                    return default
            else:
                value = input(f"{prompt}: ").strip()
            
            if required and not value:
                print("输入不能为空，请重新输入！")
                continue
            return value

    def get_number(self, prompt, min_value=None, max_value=None, default=None):
        """获取数字输入"""
        while True:
            value_str = self.get_input(prompt, required=(default is None), default=default)
            if value_str is None:
                return None
            
            try:
                value = float(value_str)
                
                if min_value is not None and value < min_value:
                    print(f"输入不能小于 {min_value}")
                    continue
                
                if max_value is not None and value > max_value:
                    print(f"输入不能大于 {max_value}")
                    continue
                
                return value
            except ValueError:
                print("请输入有效的数字！")
                continue

    def get_choice(self, prompt, choices, default=None):
        """获取选择输入"""
        while True:
            print(prompt)
            for i, choice in enumerate(choices, 1):
                print(f"  {i}. {choice}")
            
            if default:
                value = self.get_input(f"请选择 (1-{len(choices)}, 默认: {default})", 
                                       required=False, default=default)
            else:
                value = self.get_input(f"请选择 (1-{len(choices)})")
            
            try:
                index = int(value) - 1
                if 0 <= index < len(choices):
                    return choices[index]
            except ValueError:
                pass
            
            # 检查是否直接输入了选项文字
            if value in choices:
                return value
            
            print("无效的选择，请重新输入！")

    def login(self):
        """用户登录"""
        self.print_header("用户登录")
        
        print("默认管理员账户: admin / admin123")
        print()
        
        db = Database()
        
        while True:
            username = self.get_input("请输入用户名")
            
            if AuthSecurity.is_user_locked(username):
                remaining = AuthSecurity.get_remaining_lock_time(username)
                print(f"错误：账户已被临时锁定，请 {remaining} 分钟后重试")
                self.pause()
                db.close()
                return False
            
            password = getpass("请输入密码: ")
            
            user = db.verify_user_password(username, password)
            
            if user:
                if user['status'] != 'active':
                    print("错误：账户已被冻结，请联系管理员！")
                    continue
                
                AuthSecurity.reset_login_attempts(username)
                self.current_user = user
                print(f"\n登录成功！欢迎 {user['name']}")
                self.pause()
                db.close()
                return True
            else:
                AuthSecurity.record_failed_login(username)
                print("用户名或密码错误，请重新输入！")
                
                if AuthSecurity.is_user_locked(username):
                    remaining = AuthSecurity.get_remaining_lock_time(username)
                    print(f"由于多次登录失败，账户已被临时锁定 {remaining} 分钟")
                
                retry = self.get_choice("是否重试？", ["是", "否"], default="是")
                if retry == "否":
                    db.close()
                    return False

    def logout(self):
        """用户注销"""
        self.current_user = None
        print("已注销登录")
        self.pause()

    # ==================== 菜谱管理功能 ====================
    
    def menu_recipe_management(self):
        """菜谱管理菜单"""
        while True:
            self.print_header("菜谱管理")
            
            print("1. 查看所有菜谱")
            print("2. 搜索菜谱")
            print("3. 按分类查看菜谱")
            print("4. 查看菜谱详情")
            print("5. 添加新菜谱")
            print("6. 修改菜谱信息")
            print("7. 删除菜谱")
            print("0. 返回主菜单")
            print()
            
            choice = self.get_number("请选择功能", min_value=0, max_value=7)
            
            if choice == 0:
                break
            elif choice == 1:
                self.show_all_recipes()
            elif choice == 2:
                self.search_recipes()
            elif choice == 3:
                self.show_recipes_by_category()
            elif choice == 4:
                self.show_recipe_detail()
            elif choice == 5:
                self.add_recipe()
            elif choice == 6:
                self.update_recipe()
            elif choice == 7:
                self.delete_recipe()

    def show_all_recipes(self):
        """显示所有菜谱"""
        self.print_header("菜谱列表")
        self.recipe_manager.display_recipe_list()
        self.pause()

    def search_recipes(self):
        """搜索菜谱"""
        self.print_header("搜索菜谱")
        keyword = self.get_input("请输入搜索关键词")
        results = self.recipe_manager.search_recipes(keyword)
        print(f"\n搜索结果 (共 {len(results)} 条):")
        self.recipe_manager.display_recipe_list(results)
        self.pause()

    def show_recipes_by_category(self):
        """按分类查看菜谱"""
        self.print_header("按分类查看菜谱")
        categories = ["早餐", "午餐", "晚餐", "特色菜"]
        category = self.get_choice("请选择分类", categories)
        recipes = self.recipe_manager.get_recipes_by_category(category)
        print(f"\n{category}菜谱列表:")
        self.recipe_manager.display_recipe_list(recipes)
        self.pause()

    def show_recipe_detail(self):
        """查看菜谱详情"""
        self.print_header("查看菜谱详情")
        self.recipe_manager.display_recipe_list()
        recipe_id = int(self.get_number("请输入菜谱ID", min_value=1))
        self.recipe_manager.display_recipe_detail(recipe_id)
        self.pause()

    def add_recipe(self):
        """添加新菜谱"""
        self.print_header("添加新菜谱")
        
        name = self.get_input("请输入菜谱名称")
        price = self.get_number("请输入价格", min_value=0.01)
        categories = ["早餐", "午餐", "晚餐", "特色菜"]
        category = self.get_choice("请选择分类", categories)
        description = self.get_input("请输入描述（可选）", required=False)
        
        # 添加食材列表（简化处理）
        add_ingredients = self.get_choice("是否添加食材列表？", ["是", "否"], default="否")
        ingredients = []
        if add_ingredients == "是":
            while True:
                ing_name = self.get_input("请输入食材名称（输入 0 结束）", required=False)
                if ing_name == "0" or not ing_name:
                    break
                ing_amount = self.get_input("请输入用量（如：500克）", required=False)
                ingredients.append({"name": ing_name, "amount": ing_amount, "unit": ""})
        
        recipe_id = self.recipe_manager.add_recipe(
            name=name,
            price=price,
            category=category,
            description=description,
            ingredients=ingredients if ingredients else None
        )
        
        if recipe_id:
            print(f"\n菜谱添加成功！ID: {recipe_id}")
        self.pause()

    def update_recipe(self):
        """修改菜谱信息"""
        self.print_header("修改菜谱信息")
        self.recipe_manager.display_recipe_list()
        recipe_id = int(self.get_number("请输入要修改的菜谱ID", min_value=1))
        
        recipe = self.recipe_manager.get_recipe_by_id(recipe_id)
        if not recipe:
            print("菜谱不存在！")
            self.pause()
            return
        
        print(f"\n当前菜谱信息:")
        print(f"  名称: {recipe['name']}")
        print(f"  价格: ¥{recipe['price']:.2f}")
        print(f"  分类: {recipe['category']}")
        print(f"  描述: {recipe['description'] or '无'}")
        print()
        
        name = self.get_input("新名称（回车保持不变）", required=False, default=recipe['name'])
        price = self.get_number("新价格（回车保持不变）", min_value=0.01, default=recipe['price'])
        categories = ["早餐", "午餐", "晚餐", "特色菜"]
        current_category_index = categories.index(recipe['category']) if recipe['category'] in categories else 0
        category = self.get_choice("新分类（当前选择）", categories, default=str(current_category_index + 1))
        description = self.get_input("新描述（回车保持不变）", required=False, default=recipe['description'] or "")
        
        success = self.recipe_manager.update_recipe(
            recipe_id=recipe_id,
            name=name if name != recipe['name'] else None,
            price=price if price != recipe['price'] else None,
            category=category if category != recipe['category'] else None,
            description=description if description != (recipe['description'] or "") else None
        )
        
        if success:
            print("\n菜谱信息修改成功！")
        self.pause()

    def delete_recipe(self):
        """删除菜谱"""
        self.print_header("删除菜谱")
        self.recipe_manager.display_recipe_list()
        recipe_id = int(self.get_number("请输入要删除的菜谱ID", min_value=1))
        
        recipe = self.recipe_manager.get_recipe_by_id(recipe_id)
        if not recipe:
            print("菜谱不存在！")
            self.pause()
            return
        
        confirm = self.get_choice(f"确定要删除菜谱 '{recipe['name']}' 吗？", ["是", "否"], default="否")
        if confirm == "是":
            success = self.recipe_manager.delete_recipe(recipe_id)
            if success:
                print("菜谱删除成功！")
        self.pause()

    # ==================== 食材采购功能 ====================
    
    def menu_purchase_management(self):
        """食材采购管理菜单"""
        while True:
            self.print_header("食材采购管理")
            
            print("1. 查看所有食材")
            print("2. 搜索食材")
            print("3. 添加新食材")
            print("4. 修改食材信息")
            print("5. 删除食材")
            print("6. 创建采购订单")
            print("7. 确认采购订单收货")
            print("8. 取消采购订单")
            print("9. 查看采购订单列表")
            print("0. 返回主菜单")
            print()
            
            choice = self.get_number("请选择功能", min_value=0, max_value=9)
            
            if choice == 0:
                break
            elif choice == 1:
                self.show_all_ingredients()
            elif choice == 2:
                self.search_ingredients()
            elif choice == 3:
                self.add_ingredient()
            elif choice == 4:
                self.update_ingredient()
            elif choice == 5:
                self.delete_ingredient()
            elif choice == 6:
                self.create_purchase_order()
            elif choice == 7:
                self.receive_purchase_order()
            elif choice == 8:
                self.cancel_purchase_order()
            elif choice == 9:
                self.show_purchase_orders()

    def show_all_ingredients(self):
        """显示所有食材"""
        self.print_header("食材列表")
        self.purchase_manager.display_ingredient_list()
        self.pause()

    def search_ingredients(self):
        """搜索食材"""
        self.print_header("搜索食材")
        keyword = self.get_input("请输入搜索关键词")
        results = self.purchase_manager.search_ingredients(keyword)
        print(f"\n搜索结果 (共 {len(results)} 条):")
        self.purchase_manager.display_ingredient_list(results)
        self.pause()

    def add_ingredient(self):
        """添加新食材"""
        self.print_header("添加新食材")
        
        name = self.get_input("请输入食材名称")
        unit = self.get_input("请输入计量单位（如：千克、个、包）")
        categories = ["蔬菜", "肉类", "粮油", "调料", "其他"]
        category = self.get_choice("请选择分类", categories)
        min_stock = self.get_number("请输入最低库存预警阈值", min_value=0, default=10.0)
        unit_price = self.get_number("请输入单价", min_value=0, default=0.0)
        supplier = self.get_input("请输入供应商（可选）", required=False)
        
        ingredient_id = self.purchase_manager.add_ingredient(
            name=name,
            unit=unit,
            category=category,
            min_stock=min_stock,
            unit_price=unit_price,
            supplier=supplier
        )
        
        if ingredient_id:
            print(f"\n食材添加成功！ID: {ingredient_id}")
        self.pause()

    def update_ingredient(self):
        """修改食材信息"""
        self.print_header("修改食材信息")
        self.purchase_manager.display_ingredient_list()
        ingredient_id = int(self.get_number("请输入要修改的食材ID", min_value=1))
        
        ingredient = self.purchase_manager.get_ingredient_by_id(ingredient_id)
        if not ingredient:
            print("食材不存在！")
            self.pause()
            return
        
        print(f"\n当前食材信息:")
        print(f"  名称: {ingredient['name']}")
        print(f"  单位: {ingredient['unit']}")
        print(f"  分类: {ingredient['category'] or '未分类'}")
        print(f"  最低库存: {ingredient['min_stock']}")
        print(f"  单价: ¥{ingredient['unit_price']:.2f}")
        print(f"  供应商: {ingredient['supplier'] or '无'}")
        print()
        
        name = self.get_input("新名称（回车保持不变）", required=False, default=ingredient['name'])
        unit = self.get_input("新单位（回车保持不变）", required=False, default=ingredient['unit'])
        categories = ["蔬菜", "肉类", "粮油", "调料", "其他"]
        category = self.get_choice("新分类", categories, default="1" if ingredient['category'] in categories else "5")
        min_stock = self.get_number("新最低库存（回车保持不变）", min_value=0, default=ingredient['min_stock'])
        unit_price = self.get_number("新单价（回车保持不变）", min_value=0, default=ingredient['unit_price'])
        supplier = self.get_input("新供应商（回车保持不变）", required=False, default=ingredient['supplier'] or "")
        
        success = self.purchase_manager.update_ingredient(
            ingredient_id=ingredient_id,
            name=name if name != ingredient['name'] else None,
            unit=unit if unit != ingredient['unit'] else None,
            category=category if category != ingredient['category'] else None,
            min_stock=min_stock if min_stock != ingredient['min_stock'] else None,
            unit_price=unit_price if unit_price != ingredient['unit_price'] else None,
            supplier=supplier if supplier != (ingredient['supplier'] or "") else None
        )
        
        if success:
            print("\n食材信息修改成功！")
        self.pause()

    def delete_ingredient(self):
        """删除食材"""
        self.print_header("删除食材")
        self.purchase_manager.display_ingredient_list()
        ingredient_id = int(self.get_number("请输入要删除的食材ID", min_value=1))
        
        ingredient = self.purchase_manager.get_ingredient_by_id(ingredient_id)
        if not ingredient:
            print("食材不存在！")
            self.pause()
            return
        
        confirm = self.get_choice(f"确定要删除食材 '{ingredient['name']}' 吗？", ["是", "否"], default="否")
        if confirm == "是":
            success = self.purchase_manager.delete_ingredient(ingredient_id)
            if success:
                print("食材删除成功！")
        self.pause()

    def create_purchase_order(self):
        """创建采购订单"""
        self.print_header("创建采购订单")
        self.purchase_manager.display_ingredient_list()
        ingredient_id = int(self.get_number("请输入食材ID", min_value=1))
        
        ingredient = self.purchase_manager.get_ingredient_by_id(ingredient_id)
        if not ingredient:
            print("食材不存在！")
            self.pause()
            return
        
        quantity = self.get_number("请输入采购数量", min_value=0.01)
        unit_price = self.get_number("请输入单价（回车使用默认）", min_value=0, default=ingredient['unit_price'])
        supplier = self.get_input("请输入供应商（回车使用默认）", required=False, default=ingredient['supplier'] or "")
        
        order_id = self.purchase_manager.create_purchase_order(
            ingredient_id=ingredient_id,
            quantity=quantity,
            unit_price=unit_price,
            supplier=supplier,
            operator_id=self.current_user['id'] if self.current_user else None
        )
        
        if order_id:
            print(f"\n采购订单创建成功！订单ID: {order_id}")
        self.pause()

    def receive_purchase_order(self):
        """确认采购订单收货"""
        self.print_header("确认采购订单收货")
        pending_orders = self.purchase_manager.get_purchase_orders(status='pending')
        if not pending_orders:
            print("没有待收货的采购订单")
            self.pause()
            return
        
        self.purchase_manager.display_purchase_order_list(pending_orders)
        order_id = int(self.get_number("请输入订单ID", min_value=1))
        
        success = self.purchase_manager.receive_purchase_order(
            order_id=order_id,
            operator_id=self.current_user['id'] if self.current_user else None
        )
        
        if success:
            print("\n收货确认成功！库存已更新")
        self.pause()

    def cancel_purchase_order(self):
        """取消采购订单"""
        self.print_header("取消采购订单")
        pending_orders = self.purchase_manager.get_purchase_orders(status='pending')
        if not pending_orders:
            print("没有待收货的采购订单")
            self.pause()
            return
        
        self.purchase_manager.display_purchase_order_list(pending_orders)
        order_id = int(self.get_number("请输入订单ID", min_value=1))
        
        success = self.purchase_manager.cancel_purchase_order(order_id=order_id)
        
        if success:
            print("\n订单已取消")
        self.pause()

    def show_purchase_orders(self):
        """显示采购订单列表"""
        self.print_header("采购订单列表")
        
        status_choices = ["全部", "待收货", "已收货", "已取消"]
        status_choice = self.get_choice("请选择订单状态", status_choices, default="1")
        
        status_map = {"待收货": "pending", "已收货": "received", "已取消": "cancelled"}
        status = status_map.get(status_choice)
        
        orders = self.purchase_manager.get_purchase_orders(status=status)
        self.purchase_manager.display_purchase_order_list(orders)
        self.pause()

    # ==================== 库存管理功能 ====================
    
    def menu_inventory_management(self):
        """库存管理菜单"""
        while True:
            self.print_header("库存管理")
            
            print("1. 查看库存汇总")
            print("2. 检查库存预警")
            print("3. 调整库存")
            print("4. 查看库存变动记录")
            print("5. 库存盘点")
            print("0. 返回主菜单")
            print()
            
            choice = self.get_number("请选择功能", min_value=0, max_value=5)
            
            if choice == 0:
                break
            elif choice == 1:
                self.show_inventory_summary()
            elif choice == 2:
                self.check_inventory_warnings()
            elif choice == 3:
                self.adjust_inventory()
            elif choice == 4:
                self.show_inventory_transactions()
            elif choice == 5:
                self.do_inventory_check()

    def show_inventory_summary(self):
        """显示库存汇总"""
        self.print_header("库存汇总")
        self.inventory_manager.display_inventory_summary()
        self.pause()

    def check_inventory_warnings(self):
        """检查库存预警"""
        self.print_header("库存预警检查")
        self.inventory_manager.display_inventory_warnings()
        self.pause()

    def adjust_inventory(self):
        """调整库存"""
        self.print_header("调整库存")
        self.purchase_manager.display_ingredient_list()
        ingredient_id = int(self.get_number("请输入食材ID", min_value=1))
        
        ingredient = self.purchase_manager.get_ingredient_by_id(ingredient_id)
        if not ingredient:
            print("食材不存在！")
            self.pause()
            return
        
        print(f"\n当前库存: {ingredient['current_stock']} {ingredient['unit']}")
        
        adjust_type = self.get_choice("请选择调整类型", ["增加库存", "减少库存"])
        quantity = self.get_number("请输入调整数量", min_value=0.01)
        
        if adjust_type == "减少库存":
            quantity = -quantity
        
        transaction_type = self.get_choice("请选择交易类型", ["库存调整", "报损"])
        trans_type_map = {"库存调整": "adjust", "报损": "waste"}
        
        notes = self.get_input("请输入备注（可选）", required=False)
        
        success = self.inventory_manager.adjust_inventory(
            ingredient_id=ingredient_id,
            quantity=quantity,
            transaction_type=trans_type_map[transaction_type],
            operator_id=self.current_user['id'] if self.current_user else None,
            notes=notes
        )
        
        if success:
            print("\n库存调整成功！")
        self.pause()

    def show_inventory_transactions(self):
        """显示库存变动记录"""
        self.print_header("库存变动记录")
        transactions = self.inventory_manager.get_inventory_transactions(limit=50)
        self.inventory_manager.display_inventory_transactions(transactions)
        self.pause()

    def do_inventory_check(self):
        """库存盘点"""
        self.print_header("库存盘点")
        self.purchase_manager.display_ingredient_list()
        
        check_list = []
        while True:
            ingredient_id = int(self.get_number("请输入食材ID（输入 0 结束盘点）", min_value=0))
            if ingredient_id == 0:
                break
            
            ingredient = self.purchase_manager.get_ingredient_by_id(ingredient_id)
            if not ingredient:
                print("食材不存在！")
                continue
            
            print(f"\n食材: {ingredient['name']}")
            print(f"系统库存: {ingredient['current_stock']} {ingredient['unit']}")
            actual_stock = self.get_number("请输入实际库存数量", min_value=0)
            
            check_list.append({
                'ingredient_id': ingredient_id,
                'actual_stock': actual_stock
            })
        
        if not check_list:
            print("未进行任何盘点")
            self.pause()
            return
        
        confirm = self.get_choice("确定要执行盘点并调整库存吗？", ["是", "否"], default="否")
        if confirm == "是":
            discrepancies = self.inventory_manager.do_inventory_check(
                ingredient_check_list=check_list,
                operator_id=self.current_user['id'] if self.current_user else None
            )
            
            if discrepancies:
                print("\n盘点差异:")
                for diff in discrepancies:
                    print(f"  {diff['ingredient_name']}: 系统库存 {diff['system_stock']:.2f}{diff['unit']}，"
                          f"实际库存 {diff['actual_stock']:.2f}{diff['unit']}，"
                          f"差异 {diff['difference']:+.2f}{diff['unit']}")
            else:
                print("\n盘点完成，无差异")
        
        self.pause()

    # ==================== 交易管理功能 ====================
    
    def menu_transaction_management(self):
        """交易管理菜单"""
        while True:
            self.print_header("交易管理")
            
            print("1. 查看所有用户")
            print("2. 添加新用户")
            print("3. 修改用户信息")
            print("4. 账户充值")
            print("5. 刷卡消费")
            print("6. 查看交易记录")
            print("7. 查看用户交易记录")
            print("0. 返回主菜单")
            print()
            
            choice = self.get_number("请选择功能", min_value=0, max_value=7)
            
            if choice == 0:
                break
            elif choice == 1:
                self.show_all_users()
            elif choice == 2:
                self.add_user()
            elif choice == 3:
                self.update_user()
            elif choice == 4:
                self.recharge_account()
            elif choice == 5:
                self.swipe_card_consume()
            elif choice == 6:
                self.show_transactions()
            elif choice == 7:
                self.show_user_transactions()

    def show_all_users(self):
        """显示所有用户"""
        self.print_header("用户列表")
        self.transaction_manager.display_user_list()
        self.pause()

    def add_user(self):
        """添加新用户"""
        self.print_header("添加新用户")
        
        username = self.get_input("请输入用户名")
        password = self.get_input("请输入密码")
        name = self.get_input("请输入姓名")
        roles = ["普通用户", "员工", "管理员"]
        role_choice = self.get_choice("请选择角色", roles, default="1")
        role_map = {"普通用户": "user", "员工": "staff", "管理员": "admin"}
        role = role_map[role_choice]
        phone = self.get_input("请输入手机号（可选）", required=False)
        card_number = self.get_input("请输入卡号（可选）", required=False)
        initial_balance = self.get_number("请输入初始余额", min_value=0, default=0.0)
        
        user_id = self.transaction_manager.add_user(
            username=username,
            password=password,
            name=name,
            role=role,
            phone=phone,
            card_number=card_number,
            initial_balance=initial_balance
        )
        
        if user_id:
            print(f"\n用户添加成功！ID: {user_id}")
        self.pause()

    def update_user(self):
        """修改用户信息"""
        self.print_header("修改用户信息")
        self.transaction_manager.display_user_list()
        user_id = int(self.get_number("请输入要修改的用户ID", min_value=1))
        
        user = self.transaction_manager.get_user_by_id(user_id)
        if not user:
            print("用户不存在！")
            self.pause()
            return
        
        print(f"\n当前用户信息:")
        print(f"  用户名: {user['username']}")
        print(f"  姓名: {user['name']}")
        print(f"  角色: {user['role']}")
        print(f"  手机号: {user['phone'] or '无'}")
        print(f"  卡号: {user['card_number'] or '无'}")
        print(f"  余额: ¥{user['balance']:.2f}")
        print()
        
        name = self.get_input("新姓名（回车保持不变）", required=False, default=user['name'])
        phone = self.get_input("新手机号（回车保持不变）", required=False, default=user['phone'] or "")
        card_number = self.get_input("新卡号（回车保持不变）", required=False, default=user['card_number'] or "")
        
        success = self.transaction_manager.update_user(
            user_id=user_id,
            name=name if name != user['name'] else None,
            phone=phone if phone != (user['phone'] or "") else None,
            card_number=card_number if card_number != (user['card_number'] or "") else None
        )
        
        if success:
            print("\n用户信息修改成功！")
        self.pause()

    def recharge_account(self):
        """账户充值"""
        self.print_header("账户充值")
        self.transaction_manager.display_user_list()
        user_id = int(self.get_number("请输入用户ID", min_value=1))
        
        user = self.transaction_manager.get_user_by_id(user_id)
        if not user:
            print("用户不存在！")
            self.pause()
            return
        
        print(f"\n当前用户: {user['name']}")
        print(f"当前余额: ¥{user['balance']:.2f}")
        
        amount = self.get_number("请输入充值金额", min_value=0.01)
        payment_methods = ["现金", "刷卡", "移动支付"]
        method_choice = self.get_choice("请选择支付方式", payment_methods, default="1")
        method_map = {"现金": "cash", "刷卡": "card", "移动支付": "mobile"}
        
        notes = self.get_input("请输入备注（可选）", required=False)
        
        transaction_id = self.transaction_manager.recharge(
            user_id=user_id,
            amount=amount,
            payment_method=method_map[method_choice],
            operator_id=self.current_user['id'] if self.current_user else None,
            notes=notes
        )
        
        if transaction_id:
            print(f"\n充值成功！交易ID: {transaction_id}")
        self.pause()

    def swipe_card_consume(self):
        """刷卡消费"""
        self.print_header("刷卡消费")
        
        card_number = self.get_input("请输入卡号")
        
        # 验证用户
        user = self.transaction_manager.get_user_by_card(card_number)
        if not user:
            print("错误：无效的卡号！")
            self.pause()
            return
        
        if user['status'] != 'active':
            print("错误：账户已被冻结！")
            self.pause()
            return
        
        print(f"\n用户: {user['name']}")
        print(f"当前余额: ¥{user['balance']:.2f}")
        print()
        
        # 显示菜谱
        print("菜谱列表:")
        recipes = self.recipe_manager.get_all_recipes()
        self.recipe_manager.display_recipe_list(recipes)
        print()
        
        # 选择菜品
        order_items = []
        while True:
            recipe_id = int(self.get_number("请输入菜谱ID（输入 0 结束点餐）", min_value=0))
            if recipe_id == 0:
                break
            
            recipe = self.recipe_manager.get_recipe_by_id(recipe_id)
            if not recipe or recipe['status'] != 'active':
                print("菜谱不存在或已下架！")
                continue
            
            quantity = int(self.get_number(f"请输入 '{recipe['name']}' 的数量", min_value=1, default=1))
            
            order_items.append({
                'recipe_id': recipe_id,
                'quantity': quantity
            })
            
            print(f"已添加: {recipe['name']} x{quantity}")
            print()
        
        if not order_items:
            print("未选择任何菜品")
            self.pause()
            return
        
        # 确认消费
        print("\n订单确认:")
        total_amount = 0
        for item in order_items:
            recipe = self.recipe_manager.get_recipe_by_id(item['recipe_id'])
            item_total = recipe['price'] * item['quantity']
            total_amount += item_total
            print(f"  {recipe['name']} x{item['quantity']} = ¥{item_total:.2f}")
        
        print(f"\n消费总额: ¥{total_amount:.2f}")
        print(f"当前余额: ¥{user['balance']:.2f}")
        print(f"消费后余额: ¥{user['balance'] - total_amount:.2f}")
        
        if user['balance'] < total_amount:
            print("错误：余额不足！")
            self.pause()
            return
        
        confirm = self.get_choice("确认消费？", ["是", "否"], default="是")
        if confirm == "是":
            transaction_id = self.transaction_manager.swipe_card_consume(
                card_number=card_number,
                order_items=order_items,
                operator_id=self.current_user['id'] if self.current_user else None
            )
            
            if transaction_id:
                print(f"\n消费成功！交易ID: {transaction_id}")
        
        self.pause()

    def show_transactions(self):
        """显示交易记录"""
        self.print_header("交易记录")
        self.transaction_manager.display_transaction_list()
        self.pause()

    def show_user_transactions(self):
        """显示用户交易记录"""
        self.print_header("用户交易记录")
        self.transaction_manager.display_user_list()
        user_id = int(self.get_number("请输入用户ID", min_value=1))
        
        user = self.transaction_manager.get_user_by_id(user_id)
        if not user:
            print("用户不存在！")
            self.pause()
            return
        
        transactions = self.transaction_manager.get_user_transactions(user_id=user_id, limit=50)
        
        print(f"\n用户: {user['name']} 的交易记录:")
        self.transaction_manager.display_transaction_list(transactions)
        self.pause()

    # ==================== 统计分析功能 ====================
    
    def menu_statistics(self):
        """统计分析菜单"""
        while True:
            self.print_header("统计分析")
            
            print("1. 每日统计")
            print("2. 每周统计")
            print("3. 时间段统计")
            print("4. 热销菜谱排行")
            print("5. 用户消费排行")
            print("0. 返回主菜单")
            print()
            
            choice = self.get_number("请选择功能", min_value=0, max_value=5)
            
            if choice == 0:
                break
            elif choice == 1:
                self.show_daily_statistics()
            elif choice == 2:
                self.show_weekly_statistics()
            elif choice == 3:
                self.show_period_statistics()
            elif choice == 4:
                self.show_top_selling_recipes()
            elif choice == 5:
                self.show_user_consumption_ranking()

    def show_daily_statistics(self):
        """显示每日统计"""
        self.print_header("每日统计")
        
        today = datetime.now().strftime('%Y-%m-%d')
        date = self.get_input("请输入日期（格式：YYYY-MM-DD，回车默认今天）", 
                             required=False, default=today)
        
        self.statistics_manager.display_daily_statistics(date)
        self.pause()

    def show_weekly_statistics(self):
        """显示每周统计"""
        self.print_header("每周统计")
        self.statistics_manager.display_weekly_statistics()
        self.pause()

    def show_period_statistics(self):
        """显示时间段统计"""
        self.print_header("时间段统计")
        
        start_date = self.get_input("请输入开始日期（格式：YYYY-MM-DD）")
        end_date = self.get_input("请输入结束日期（格式：YYYY-MM-DD）")
        
        self.statistics_manager.display_period_statistics(start_date, end_date)
        self.pause()

    def show_top_selling_recipes(self):
        """显示热销菜谱排行"""
        self.print_header("热销菜谱排行")
        
        use_date_range = self.get_choice("是否指定统计时间段？", ["否", "是"], default="1")
        
        if use_date_range == "是":
            start_date = self.get_input("请输入开始日期（格式：YYYY-MM-DD）")
            end_date = self.get_input("请输入结束日期（格式：YYYY-MM-DD）")
            self.statistics_manager.display_top_selling_recipes(start_date, end_date, limit=10)
        else:
            self.statistics_manager.display_top_selling_recipes(limit=10)
        
        self.pause()

    def show_user_consumption_ranking(self):
        """显示用户消费排行"""
        self.print_header("用户消费排行")
        
        use_date_range = self.get_choice("是否指定统计时间段？", ["否", "是"], default="1")
        
        if use_date_range == "是":
            start_date = self.get_input("请输入开始日期（格式：YYYY-MM-DD）")
            end_date = self.get_input("请输入结束日期（格式：YYYY-MM-DD）")
            self.statistics_manager.display_user_consumption_ranking(start_date, end_date, limit=10)
        else:
            self.statistics_manager.display_user_consumption_ranking(limit=10)
        
        self.pause()

    # ==================== 卫生检查功能 ====================
    
    def menu_hygiene_management(self):
        """卫生检查管理菜单"""
        while True:
            self.print_header("卫生检查管理")
            
            print("1. 查看检查项模板")
            print("2. 创建检查记录")
            print("3. 查看检查记录列表")
            print("4. 查看检查记录详情")
            print("5. 即将到期检查提醒")
            print("6. 各区域检查统计")
            print("0. 返回主菜单")
            print()
            
            choice = self.get_number("请选择功能", min_value=0, max_value=6)
            
            if choice == 0:
                break
            elif choice == 1:
                self.show_check_templates()
            elif choice == 2:
                self.create_check_record()
            elif choice == 3:
                self.show_check_records()
            elif choice == 4:
                self.show_check_record_detail()
            elif choice == 5:
                self.show_upcoming_checks()
            elif choice == 6:
                self.show_hygiene_statistics()

    def show_check_templates(self):
        """显示检查项模板"""
        self.print_header("卫生检查项模板")
        self.hygiene_manager.display_check_templates()
        self.pause()

    def create_check_record(self):
        """创建检查记录"""
        self.print_header("创建卫生检查记录")
        
        # 选择区域
        areas = ["厨房", "餐厅", "仓库", "卫生间"]
        area = self.get_choice("请选择检查区域", areas)
        
        # 获取该区域的检查项模板
        templates = self.hygiene_manager.check_item_templates.get(area, [])
        
        check_items = []
        print(f"\n请为每个检查项打分（合格/不合格）:")
        print("-"*60)
        
        for i, template in enumerate(templates, 1):
            print(f"\n{i}. {template['name']}")
            print(f"   说明: {template['description']}")
            
            result_choice = self.get_choice("   结果", ["合格", "不合格"], default="1")
            result = 'pass' if result_choice == "合格" else 'fail'
            
            notes = self.get_input("   备注（可选）", required=False)
            
            check_items.append({
                'name': template['name'],
                'result': result,
                'notes': notes
            })
        
        # 确定整体结果
        print("\n" + "="*60)
        print("检查结果汇总:")
        pass_count = sum(1 for item in check_items if item['result'] == 'pass')
        fail_count = len(check_items) - pass_count
        print(f"合格: {pass_count} 项")
        print(f"不合格: {fail_count} 项")
        
        if fail_count == 0:
            suggested_result = "合格"
        elif fail_count <= 2:
            suggested_result = "有条件合格"
        else:
            suggested_result = "不合格"
        
        result_choices = ["合格", "不合格", "有条件合格"]
        overall_choice = self.get_choice("请选择整体结果", result_choices, 
                                          default=str(result_choices.index(suggested_result) + 1))
        overall_map = {"合格": "pass", "不合格": "fail", "有条件合格": "conditional"}
        
        notes = self.get_input("请输入备注（可选）", required=False)
        
        # 创建记录
        today = datetime.now().strftime('%Y-%m-%d')
        record_id = self.hygiene_manager.create_check_record(
            check_date=today,
            inspector_id=self.current_user['id'] if self.current_user else 1,
            area=area,
            check_items=check_items,
            overall_result=overall_map[overall_choice],
            notes=notes
        )
        
        if record_id:
            print(f"\n检查记录创建成功！ID: {record_id}")
        self.pause()

    def show_check_records(self):
        """显示检查记录列表"""
        self.print_header("卫生检查记录列表")
        
        records = self.hygiene_manager.get_check_records(limit=50)
        self.hygiene_manager.display_check_record_list(records)
        self.pause()

    def show_check_record_detail(self):
        """显示检查记录详情"""
        self.print_header("卫生检查记录详情")
        
        records = self.hygiene_manager.get_check_records(limit=50)
        self.hygiene_manager.display_check_record_list(records)
        
        record_id = int(self.get_number("请输入记录ID", min_value=1))
        self.hygiene_manager.display_check_record_detail(record_id)
        self.pause()

    def show_upcoming_checks(self):
        """显示即将到期检查"""
        self.print_header("即将到期检查提醒")
        
        days = int(self.get_number("请输入查询天数（默认7天）", min_value=1, default=7))
        self.hygiene_manager.display_upcoming_checks(days)
        self.pause()

    def show_hygiene_statistics(self):
        """显示卫生检查统计"""
        self.print_header("卫生检查统计")
        
        use_date_range = self.get_choice("是否指定统计时间段？", ["否", "是"], default="1")
        
        if use_date_range == "是":
            start_date = self.get_input("请输入开始日期（格式：YYYY-MM-DD）")
            end_date = self.get_input("请输入结束日期（格式：YYYY-MM-DD）")
            self.hygiene_manager.display_area_statistics(start_date, end_date)
        else:
            self.hygiene_manager.display_area_statistics()
        
        self.pause()

    # ==================== 主菜单 ====================
    
    def main_menu(self):
        """主菜单"""
        while True:
            self.print_header("主菜单")
            
            # 检查库存预警（仅有权限的用户）
            if self.has_permission('inventory_view'):
                warnings = self.inventory_manager.check_inventory_warnings()
                if warnings:
                    print(f"⚠️  当前有 {len(warnings)} 条库存预警，请及时处理！")
                    print()
            
            # 获取可用菜单项
            available_menu = self.get_available_menu_items()
            
            # 显示可用菜单项
            menu_keys = sorted(available_menu.keys())
            for key in menu_keys:
                if key == 8:
                    print()  # 系统管理前换行
                print(f"{key}. {available_menu[key]['text']}")
            
            print()
            
            # 获取用户选择
            while True:
                choice = int(self.get_number("请选择功能", min_value=0, max_value=10))
                
                if choice not in available_menu:
                    print("错误：无效的选择或权限不足！")
                    continue
                break
            
            # 处理选择
            if choice == 0:
                print("\n感谢使用食堂餐饮管理系统，再见！")
                break
            elif choice == 1:
                if self.check_permission('recipe_view'):
                    self.menu_recipe_management()
            elif choice == 2:
                if self.check_permission('purchase_view'):
                    self.menu_purchase_management()
            elif choice == 3:
                if self.check_permission('inventory_view'):
                    self.menu_inventory_management()
            elif choice == 4:
                if self.check_permission('transaction_manage'):
                    self.menu_transaction_management()
            elif choice == 5:
                if self.check_permission('statistics_view'):
                    self.menu_statistics()
            elif choice == 6:
                if self.check_permission('hygiene_view'):
                    self.menu_hygiene_management()
            elif choice == 8:
                if self.check_permission('system_config'):
                    self.menu_system_management()
            elif choice == 7:
                self.logout()
                if not self.login():
                    break

    def menu_system_management(self):
        """系统管理菜单"""
        while True:
            self.print_header("系统管理")
            
            print("1. 查看系统日志")
            print("2. 数据备份")
            print("3. 数据恢复")
            print("4. 修改当前用户密码")
            print("0. 返回主菜单")
            print()
            
            choice = int(self.get_number("请选择功能", min_value=0, max_value=4))
            
            if choice == 0:
                break
            elif choice == 1:
                self.view_system_logs()
            elif choice == 2:
                self.backup_database()
            elif choice == 3:
                self.restore_database()
            elif choice == 4:
                self.change_password()

    def view_system_logs(self):
        """查看系统日志"""
        self.print_header("系统日志")
        
        db = Database()
        logs = db.get_system_logs(limit=50)
        db.close()
        
        if not logs:
            print("没有找到系统日志")
            self.pause()
            return
        
        print("\n" + "="*120)
        print("系统日志列表")
        print("="*120)
        print(f"{'ID':<5} {'操作人':<10} {'操作':<20} {'模块':<20} {'状态':<8} {'时间':<25}")
        print("-"*120)
        
        for log in logs:
            user_name = log.get('user_name', '系统') if log.get('user_name') else '系统'
            action = log.get('action', '-')
            module = log.get('module', '-')
            if len(action) > 18:
                action = action[:18] + "..."
            if len(module) > 18:
                module = module[:18] + "..."
            
            status_text = "成功" if log.get('status') == 'success' else "失败"
            
            print(f"{log['id']:<5} {user_name:<10} {action:<20} {module:<20} {status_text:<8} {log.get('created_at', '-'):<25}")
        
        print("="*120)
        self.pause()

    def backup_database(self):
        """数据备份"""
        import shutil
        import os
        from datetime import datetime
        
        self.print_header("数据备份")
        
        db_path = DATABASE_CONFIG['database'] if 'DATABASE_CONFIG' in dir() else 'canteen.db'
        
        if not os.path.exists(db_path):
            print(f"错误：找不到数据库文件: {db_path}")
            self.pause()
            return
        
        backup_dir = 'backups'
        if not os.path.exists(backup_dir):
            os.makedirs(backup_dir)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_name = f"canteen_backup_{timestamp}.db"
        backup_path = os.path.join(backup_dir, backup_name)
        
        try:
            shutil.copy2(db_path, backup_path)
            
            db = Database()
            db.log_action(
                user_id=self.current_user['id'] if self.current_user else None,
                action='database_backup',
                module='system_management',
                details=f"数据库备份: {backup_name}"
            )
            db.close()
            
            print(f"\n✓ 数据备份成功！")
            print(f"  备份文件: {backup_path}")
            print(f"  备份时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            
        except Exception as e:
            print(f"\n错误：数据备份失败 - {str(e)}")
        
        self.pause()

    def restore_database(self):
        """数据恢复"""
        import shutil
        import os
        from datetime import datetime
        
        self.print_header("数据恢复")
        
        backup_dir = 'backups'
        if not os.path.exists(backup_dir):
            print(f"错误：找不到备份目录: {backup_dir}")
            self.pause()
            return
        
        backup_files = [f for f in os.listdir(backup_dir) if f.endswith('.db')]
        if not backup_files:
            print("没有找到备份文件")
            self.pause()
            return
        
        backup_files.sort(reverse=True)
        
        print("\n可用的备份文件:")
        print("-"*60)
        for i, f in enumerate(backup_files[:10], 1):
            file_path = os.path.join(backup_dir, f)
            stat = os.stat(file_path)
            size_mb = stat.st_size / 1024 / 1024
            print(f"{i}. {f} ({size_mb:.2f} MB)")
        print("-"*60)
        print("0. 取消")
        
        choice = int(self.get_number("请选择要恢复的备份文件", min_value=0, max_value=min(10, len(backup_files))))
        
        if choice == 0:
            return
        
        selected_backup = backup_files[choice - 1]
        backup_path = os.path.join(backup_dir, selected_backup)
        
        confirm = self.get_choice(
            f"\n警告：恢复数据库将覆盖当前数据！\n确定要恢复备份 '{selected_backup}' 吗？",
            ["取消", "确认恢复"],
            default="1"
        )
        
        if confirm == "取消":
            return
        
        db_path = DATABASE_CONFIG['database'] if 'DATABASE_CONFIG' in dir() else 'canteen.db'
        
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            pre_restore_backup = os.path.join(backup_dir, f"pre_restore_{timestamp}.db")
            shutil.copy2(db_path, pre_restore_backup)
            
            shutil.copy2(backup_path, db_path)
            
            db = Database()
            db.log_action(
                user_id=self.current_user['id'] if self.current_user else None,
                action='database_restore',
                module='system_management',
                details=f"从备份恢复: {selected_backup}，恢复前备份: pre_restore_{timestamp}.db"
            )
            db.close()
            
            print(f"\n✓ 数据恢复成功！")
            print(f"  恢复自: {selected_backup}")
            print(f"  恢复前备份: pre_restore_{timestamp}.db")
            print("\n提示：建议重新登录系统以确保数据同步。")
            
        except Exception as e:
            print(f"\n错误：数据恢复失败 - {str(e)}")
        
        self.pause()

    def change_password(self):
        """修改当前用户密码"""
        self.print_header("修改密码")
        
        if not self.current_user:
            print("错误：请先登录！")
            self.pause()
            return
        
        from security import PasswordSecurity
        from database import Database
        
        old_password = getpass("请输入当前密码: ")
        
        db = Database()
        user = db.verify_user_password(self.current_user['username'], old_password)
        
        if not user:
            print("错误：当前密码不正确！")
            db.close()
            self.pause()
            return
        
        new_password = getpass("请输入新密码: ")
        confirm_password = getpass("请再次输入新密码: ")
        
        if new_password != confirm_password:
            print("错误：两次输入的新密码不一致！")
            db.close()
            self.pause()
            return
        
        strength = PasswordSecurity.check_password_strength(new_password)
        if strength['score'] < 3:
            print(f"\n警告：密码强度较弱 ({strength['strength']})")
            if strength['suggestions']:
                print("建议：")
                for s in strength['suggestions']:
                    print(f"  - {s}")
            
            confirm = self.get_choice("确定要使用此密码吗？", ["否", "是"], default="1")
            if confirm == "否":
                db.close()
                return
        
        success = db.update_user_password(self.current_user['id'], new_password)
        db.close()
        
        if success:
            print("\n✓ 密码修改成功！")
            
            db = Database()
            db.log_action(
                user_id=self.current_user['id'],
                action='change_password',
                module='user_management',
                details="用户修改密码"
            )
            db.close()
        else:
            print("\n错误：密码修改失败！")
        
        self.pause()

    def run(self):
        """运行系统"""
        self.print_header("系统启动")
        print("正在初始化系统...")
        print("系统初始化完成！")
        print()
        
        # 登录
        if not self.login():
            print("登录失败，退出系统")
            return
        
        # 进入主菜单
        self.main_menu()
        
        # 清理资源
        self.close()

    def close(self):
        """关闭所有资源"""
        self.recipe_manager.close()
        self.purchase_manager.close()
        self.inventory_manager.close()
        self.transaction_manager.close()
        self.statistics_manager.close()
        self.hygiene_manager.close()


def main():
    """主函数"""
    try:
        system = CanteenManagementSystem()
        system.run()
    except KeyboardInterrupt:
        print("\n\n系统被用户中断")
    except Exception as e:
        print(f"\n系统发生错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("\n系统已退出")


if __name__ == '__main__':
    main()
