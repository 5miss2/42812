# 菜谱管理模块
import json
from database import Database


class RecipeManager:
    def __init__(self):
        self.db = Database()

    def add_recipe(self, name, price, category, description=None, ingredients=None, image_path=None):
        """
        添加新菜谱
        
        参数:
            name: 菜谱名称
            price: 价格
            category: 分类（早餐、午餐、晚餐、特色菜）
            description: 描述
            ingredients: 食材列表（字典格式）
            image_path: 图片路径
        
        返回:
            成功返回菜谱ID，失败返回None
        """
        if not name or price <= 0:
            print("错误：菜谱名称和价格不能为空，价格必须大于0")
            return None
        
        # 检查菜谱是否已存在
        existing = self.db.query(
            "SELECT * FROM recipes WHERE name = ? AND status = 'active'",
            (name,),
            fetch_one=True
        )
        
        if existing:
            print(f"错误：菜谱 '{name}' 已存在")
            return None
        
        # 处理食材列表
        if ingredients:
            if isinstance(ingredients, list):
                ingredients_json = json.dumps(ingredients, ensure_ascii=False)
            else:
                ingredients_json = ingredients
        else:
            ingredients_json = None
        
        recipe_id = self.db.create_recipe(
            name=name,
            price=price,
            category=category,
            description=description,
            ingredients=ingredients_json,
            image_path=image_path
        )
        
        if recipe_id:
            print(f"成功添加菜谱: {name}")
            return recipe_id
        else:
            print("添加菜谱失败")
            return None

    def update_recipe(self, recipe_id, name=None, price=None, category=None, description=None, ingredients=None, image_path=None, status=None):
        """
        更新菜谱信息
        
        参数:
            recipe_id: 菜谱ID
            其他参数: 需要更新的字段
        
        返回:
            成功返回True，失败返回False
        """
        # 获取现有菜谱信息
        recipe = self.db.get_recipe_by_id(recipe_id)
        if not recipe:
            print(f"错误：找不到ID为 {recipe_id} 的菜谱")
            return False
        
        # 构建更新字段
        update_fields = []
        update_values = []
        
        if name and name != recipe['name']:
            # 检查新名称是否已存在
            existing = self.db.query(
                "SELECT * FROM recipes WHERE name = ? AND id != ? AND status = 'active'",
                (name, recipe_id),
                fetch_one=True
            )
            if existing:
                print(f"错误：菜谱名称 '{name}' 已被其他菜谱使用")
                return False
            update_fields.append("name = ?")
            update_values.append(name)
        
        if price is not None and price != recipe['price']:
            if price <= 0:
                print("错误：价格必须大于0")
                return False
            update_fields.append("price = ?")
            update_values.append(price)
        
        if category and category != recipe['category']:
            update_fields.append("category = ?")
            update_values.append(category)
        
        if description is not None and description != recipe['description']:
            update_fields.append("description = ?")
            update_values.append(description)
        
        if ingredients is not None:
            if isinstance(ingredients, list):
                ingredients_json = json.dumps(ingredients, ensure_ascii=False)
            else:
                ingredients_json = ingredients
            if ingredients_json != recipe['ingredients']:
                update_fields.append("ingredients = ?")
                update_values.append(ingredients_json)
        
        if image_path is not None and image_path != recipe['image_path']:
            update_fields.append("image_path = ?")
            update_values.append(image_path)
        
        if status and status != recipe['status']:
            if status not in ['active', 'inactive']:
                print("错误：状态必须是 'active' 或 'inactive'")
                return False
            update_fields.append("status = ?")
            update_values.append(status)
        
        if not update_fields:
            print("没有需要更新的字段")
            return True
        
        # 执行更新
        update_values.append(recipe_id)
        query = f"UPDATE recipes SET {', '.join(update_fields)} WHERE id = ?"
        
        if self.db.execute(query, update_values) is not None:
            print(f"成功更新菜谱ID: {recipe_id}")
            return True
        else:
            print("更新菜谱失败")
            return False

    def delete_recipe(self, recipe_id):
        """
        删除菜谱（软删除，将状态设置为inactive）
        
        参数:
            recipe_id: 菜谱ID
        
        返回:
            成功返回True，失败返回False
        """
        return self.update_recipe(recipe_id, status='inactive')

    def get_recipe_by_id(self, recipe_id):
        """
        根据ID获取菜谱信息
        
        参数:
            recipe_id: 菜谱ID
        
        返回:
            菜谱字典，不存在返回None
        """
        recipe = self.db.get_recipe_by_id(recipe_id)
        if recipe and recipe['ingredients']:
            try:
                recipe['ingredients'] = json.loads(recipe['ingredients'])
            except:
                pass
        return recipe

    def get_all_recipes(self, category=None, status='active'):
        """
        获取所有菜谱
        
        参数:
            category: 分类筛选
            status: 状态筛选
        
        返回:
            菜谱列表
        """
        if category:
            query = "SELECT * FROM recipes WHERE category = ? AND status = ? ORDER BY id"
            recipes = self.db.query(query, (category, status))
        else:
            query = "SELECT * FROM recipes WHERE status = ? ORDER BY id"
            recipes = self.db.query(query, (status,))
        
        # 解析食材JSON
        for recipe in recipes:
            if recipe['ingredients']:
                try:
                    recipe['ingredients'] = json.loads(recipe['ingredients'])
                except:
                    pass
        
        return recipes

    def search_recipes(self, keyword):
        """
        搜索菜谱
        
        参数:
            keyword: 搜索关键词
        
        返回:
            匹配的菜谱列表
        """
        query = """
            SELECT * FROM recipes 
            WHERE status = 'active' 
            AND (name LIKE ? OR description LIKE ? OR category LIKE ?)
            ORDER BY id
        """
        like_keyword = f"%{keyword}%"
        recipes = self.db.query(query, (like_keyword, like_keyword, like_keyword))
        
        # 解析食材JSON
        for recipe in recipes:
            if recipe['ingredients']:
                try:
                    recipe['ingredients'] = json.loads(recipe['ingredients'])
                except:
                    pass
        
        return recipes

    def get_recipes_by_category(self, category):
        """
        按分类获取菜谱
        
        参数:
            category: 分类
        
        返回:
            该分类下的菜谱列表
        """
        return self.get_all_recipes(category=category)

    def display_recipe_list(self, recipes=None):
        """
        显示菜谱列表
        
        参数:
            recipes: 菜谱列表，为None时显示所有活跃菜谱
        """
        if recipes is None:
            recipes = self.get_all_recipes()
        
        if not recipes:
            print("没有找到菜谱")
            return
        
        print("\n" + "="*80)
        print("菜谱列表")
        print("="*80)
        print(f"{'ID':<5} {'名称':<20} {'价格':<10} {'分类':<10} {'状态':<10} {'描述':<30}")
        print("-"*80)
        
        for recipe in recipes:
            status_text = "在售" if recipe['status'] == 'active' else "下架"
            description = recipe['description'] if recipe['description'] else ""
            if len(description) > 20:
                description = description[:20] + "..."
            
            print(f"{recipe['id']:<5} {recipe['name']:<20} ¥{recipe['price']:<8.2f} {recipe['category']:<10} {status_text:<10} {description:<30}")
        
        print("="*80)

    def display_recipe_detail(self, recipe_id):
        """
        显示菜谱详情
        
        参数:
            recipe_id: 菜谱ID
        """
        recipe = self.get_recipe_by_id(recipe_id)
        if not recipe:
            print(f"错误：找不到ID为 {recipe_id} 的菜谱")
            return
        
        status_text = "在售" if recipe['status'] == 'active' else "下架"
        
        print("\n" + "="*80)
        print(f"菜谱详情 - {recipe['name']}")
        print("="*80)
        print(f"ID: {recipe['id']}")
        print(f"名称: {recipe['name']}")
        print(f"价格: ¥{recipe['price']:.2f}")
        print(f"分类: {recipe['category']}")
        print(f"状态: {status_text}")
        print(f"描述: {recipe['description'] if recipe['description'] else '无'}")
        print(f"图片: {recipe['image_path'] if recipe['image_path'] else '无'}")
        
        if recipe['ingredients']:
            print("\n食材列表:")
            for i, ing in enumerate(recipe['ingredients'], 1):
                if isinstance(ing, dict):
                    name = ing.get('name', '未知')
                    amount = ing.get('amount', '')
                    unit = ing.get('unit', '')
                    print(f"  {i}. {name}: {amount} {unit}")
                else:
                    print(f"  {i}. {ing}")
        
        print(f"\n创建时间: {recipe['created_at']}")
        print("="*80)

    def close(self):
        """关闭数据库连接"""
        self.db.close()


if __name__ == '__main__':
    # 测试菜谱管理功能
    manager = RecipeManager()
    
    # 添加示例菜谱
    print("添加示例菜谱...")
    manager.add_recipe(
        name="红烧肉",
        price=28.0,
        category="午餐",
        description="经典中式红烧肉，肥而不腻",
        ingredients=[
            {"name": "五花肉", "amount": "500", "unit": "克"},
            {"name": "酱油", "amount": "适量", "unit": ""},
            {"name": "冰糖", "amount": "30", "unit": "克"}
        ]
    )
    
    manager.add_recipe(
        name="清炒时蔬",
        price=12.0,
        category="午餐",
        description="新鲜时令蔬菜，健康美味",
        ingredients=[
            {"name": "青菜", "amount": "300", "unit": "克"},
            {"name": "大蒜", "amount": "3", "unit": "瓣"}
        ]
    )
    
    manager.add_recipe(
        name="豆浆",
        price=3.0,
        category="早餐",
        description="现磨豆浆，营养健康",
        ingredients=[{"name": "黄豆", "amount": "50", "unit": "克"}]
    )
    
    manager.add_recipe(
        name="包子",
        price=2.0,
        category="早餐",
        description="手工鲜肉包，皮薄馅大"
    )
    
    # 显示所有菜谱
    manager.display_recipe_list()
    
    # 显示菜谱详情
    manager.display_recipe_detail(1)
    
    # 搜索菜谱
    print("\n搜索包含'肉'的菜谱:")
    search_results = manager.search_recipes("肉")
    manager.display_recipe_list(search_results)
    
    manager.close()
