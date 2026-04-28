# 收支统计模块
from datetime import datetime, timedelta
from database import Database


class StatisticsManager:
    def __init__(self):
        self.db = Database()

    def get_daily_statistics(self, date=None):
        """
        获取每日统计数据
        
        参数:
            date: 日期字符串，格式为 'YYYY-MM-DD'，默认为今天
        
        返回:
            统计数据字典
        """
        if not date:
            date = datetime.now().strftime('%Y-%m-%d')
        
        return self.db.get_daily_statistics(date)

    def get_weekly_statistics(self, start_date=None):
        """
        获取每周统计数据
        
        参数:
            start_date: 开始日期，默认为本周一
        
        返回:
            本周每天的统计数据列表
        """
        if not start_date:
            # 获取本周一
            today = datetime.now()
            start_date = today - timedelta(days=today.weekday())
            start_date = start_date.strftime('%Y-%m-%d')
        
        start_dt = datetime.strptime(start_date, '%Y-%m-%d')
        weekly_stats = []
        
        for i in range(7):
            current_date = start_dt + timedelta(days=i)
            current_date_str = current_date.strftime('%Y-%m-%d')
            daily_stats = self.get_daily_statistics(current_date_str)
            weekly_stats.append(daily_stats)
        
        return weekly_stats

    def get_monthly_statistics(self, year=None, month=None):
        """
        获取每月统计数据
        
        参数:
            year: 年份，默认为今年
            month: 月份，默认为本月
        
        返回:
            本月每天的统计数据列表
        """
        if not year:
            year = datetime.now().year
        if not month:
            month = datetime.now().month
        
        # 获取本月第一天
        first_day = datetime(year, month, 1)
        
        # 获取下个月第一天
        if month == 12:
            next_month = datetime(year + 1, 1, 1)
        else:
            next_month = datetime(year, month + 1, 1)
        
        # 计算本月天数
        days_in_month = (next_month - first_day).days
        
        monthly_stats = []
        
        for i in range(days_in_month):
            current_date = first_day + timedelta(days=i)
            current_date_str = current_date.strftime('%Y-%m-%d')
            daily_stats = self.get_daily_statistics(current_date_str)
            monthly_stats.append(daily_stats)
        
        return monthly_stats

    def get_period_statistics(self, start_date, end_date):
        """
        获取指定时间段的统计数据
        
        参数:
            start_date: 开始日期，格式为 'YYYY-MM-DD'
            end_date: 结束日期，格式为 'YYYY-MM-DD'
        
        返回:
            汇总统计数据字典
        """
        # 消费统计
        consume_query = '''
            SELECT SUM(amount) as total_consume, COUNT(*) as consume_count
            FROM transactions 
            WHERE type = 'consume' 
            AND date(transaction_date) >= ? 
            AND date(transaction_date) <= ?
        '''
        consume_stats = self.db.query(consume_query, (start_date, end_date), fetch_one=True)
        
        # 充值统计
        recharge_query = '''
            SELECT SUM(amount) as total_recharge, COUNT(*) as recharge_count
            FROM transactions 
            WHERE type = 'recharge' 
            AND date(transaction_date) >= ? 
            AND date(transaction_date) <= ?
        '''
        recharge_stats = self.db.query(recharge_query, (start_date, end_date), fetch_one=True)
        
        # 采购统计
        purchase_query = '''
            SELECT SUM(total_amount) as total_purchase, COUNT(*) as purchase_count
            FROM purchase_orders 
            WHERE status = 'received' 
            AND date(received_date) >= ? 
            AND date(received_date) <= ?
        '''
        purchase_stats = self.db.query(purchase_query, (start_date, end_date), fetch_one=True)
        
        return {
            'start_date': start_date,
            'end_date': end_date,
            'total_consume': consume_stats['total_consume'] or 0,
            'consume_count': consume_stats['consume_count'] or 0,
            'total_recharge': recharge_stats['total_recharge'] or 0,
            'recharge_count': recharge_stats['recharge_count'] or 0,
            'total_purchase': purchase_stats['total_purchase'] or 0,
            'purchase_count': purchase_stats['purchase_count'] or 0,
            'net_income': (consume_stats['total_consume'] or 0) - (purchase_stats['total_purchase'] or 0)
        }

    def get_top_selling_recipes(self, start_date=None, end_date=None, limit=10):
        """
        获取热销菜谱统计
        
        参数:
            start_date: 开始日期
            end_date: 结束日期
            limit: 返回数量限制
        
        返回:
            热销菜谱列表
        """
        query = '''
            SELECT 
                r.id as recipe_id,
                r.name as recipe_name,
                r.price as recipe_price,
                r.category as recipe_category,
                SUM(oi.quantity) as total_quantity,
                SUM(oi.total_price) as total_sales
            FROM order_items oi
            LEFT JOIN transactions t ON oi.transaction_id = t.id
            LEFT JOIN recipes r ON oi.recipe_id = r.id
            WHERE t.type = 'consume'
        '''
        params = []
        
        if start_date:
            query += " AND date(t.transaction_date) >= ?"
            params.append(start_date)
        
        if end_date:
            query += " AND date(t.transaction_date) <= ?"
            params.append(end_date)
        
        query += '''
            GROUP BY r.id, r.name, r.price, r.category
            ORDER BY total_sales DESC
            LIMIT ?
        '''
        params.append(limit)
        
        return self.db.query(query, params)

    def get_user_consumption_ranking(self, start_date=None, end_date=None, limit=10):
        """
        获取用户消费排行
        
        参数:
            start_date: 开始日期
            end_date: 结束日期
            limit: 返回数量限制
        
        返回:
            用户消费排行列表
        """
        query = '''
            SELECT 
                u.id as user_id,
                u.name as user_name,
                u.card_number as card_number,
                COUNT(t.id) as consume_count,
                SUM(t.amount) as total_consume
            FROM transactions t
            LEFT JOIN users u ON t.user_id = u.id
            WHERE t.type = 'consume'
        '''
        params = []
        
        if start_date:
            query += " AND date(t.transaction_date) >= ?"
            params.append(start_date)
        
        if end_date:
            query += " AND date(t.transaction_date) <= ?"
            params.append(end_date)
        
        query += '''
            GROUP BY u.id, u.name, u.card_number
            ORDER BY total_consume DESC
            LIMIT ?
        '''
        params.append(limit)
        
        return self.db.query(query, params)

    def display_daily_statistics(self, date=None):
        """
        显示每日统计
        
        参数:
            date: 日期
        """
        stats = self.get_daily_statistics(date)
        
        print("\n" + "="*80)
        print(f"📊 每日统计 - {stats['date']}")
        print("="*80)
        print(f"{'项目':<20} {'金额':<15} {'笔数':<10}")
        print("-"*80)
        print(f"{'营业收入':<20} ¥{stats['total_consume']:<14.2f} {stats['consume_count']:<10}")
        print(f"{'充值收入':<20} ¥{stats['total_recharge']:<14.2f} {stats['recharge_count']:<10}")
        print(f"{'采购支出':<20} ¥{stats['total_purchase']:<14.2f} {stats['purchase_count']:<10}")
        print("-"*80)
        net_income = stats['net_income']
        status = "盈利" if net_income >= 0 else "亏损"
        print(f"{'净收入(' + status + ')':<20} ¥{abs(net_income):<14.2f}")
        print("="*80)

    def display_weekly_statistics(self, start_date=None):
        """
        显示每周统计
        
        参数:
            start_date: 开始日期
        """
        weekly_stats = self.get_weekly_statistics(start_date)
        
        if not weekly_stats:
            print("没有找到统计数据")
            return
        
        # 计算汇总
        total_consume = sum(s['total_consume'] for s in weekly_stats)
        total_recharge = sum(s['total_recharge'] for s in weekly_stats)
        total_purchase = sum(s['total_purchase'] for s in weekly_stats)
        total_consume_count = sum(s['consume_count'] for s in weekly_stats)
        total_recharge_count = sum(s['recharge_count'] for s in weekly_stats)
        total_purchase_count = sum(s['purchase_count'] for s in weekly_stats)
        
        print("\n" + "="*120)
        print(f"📊 每周统计 - 从 {weekly_stats[0]['date']} 到 {weekly_stats[-1]['date']}")
        print("="*120)
        print(f"{'日期':<12} {'营业收入':<12} {'消费笔数':<10} {'充值收入':<12} {'充值笔数':<10} {'采购支出':<12} {'采购笔数':<10} {'净收入':<12}")
        print("-"*120)
        
        day_names = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
        
        for i, stats in enumerate(weekly_stats):
            day_name = day_names[i] if i < 7 else ""
            net_income = stats['net_income']
            net_str = f"¥{net_income:.2f}" if net_income >= 0 else f"¥{net_income:.2f}"
            
            print(f"{stats['date'][5:]:<6} {day_name:<6} ¥{stats['total_consume']:<10.2f} {stats['consume_count']:<10} "
                  f"¥{stats['total_recharge']:<10.2f} {stats['recharge_count']:<10} "
                  f"¥{stats['total_purchase']:<10.2f} {stats['purchase_count']:<10} {net_str:<12}")
        
        print("-"*120)
        total_net = total_consume - total_purchase
        total_net_str = f"¥{total_net:.2f}" if total_net >= 0 else f"¥{total_net:.2f}"
        print(f"{'合计':<12} ¥{total_consume:<10.2f} {total_consume_count:<10} "
              f"¥{total_recharge:<10.2f} {total_recharge_count:<10} "
              f"¥{total_purchase:<10.2f} {total_purchase_count:<10} {total_net_str:<12}")
        print("="*120)

    def display_period_statistics(self, start_date, end_date):
        """
        显示指定时间段统计
        
        参数:
            start_date: 开始日期
            end_date: 结束日期
        """
        stats = self.get_period_statistics(start_date, end_date)
        
        print("\n" + "="*80)
        print(f"📊 时间段统计 - {stats['start_date']} 至 {stats['end_date']}")
        print("="*80)
        print(f"{'项目':<20} {'金额':<15} {'笔数':<10}")
        print("-"*80)
        print(f"{'营业收入':<20} ¥{stats['total_consume']:<14.2f} {stats['consume_count']:<10}")
        print(f"{'充值收入':<20} ¥{stats['total_recharge']:<14.2f} {stats['recharge_count']:<10}")
        print(f"{'采购支出':<20} ¥{stats['total_purchase']:<14.2f} {stats['purchase_count']:<10}")
        print("-"*80)
        net_income = stats['net_income']
        status = "盈利" if net_income >= 0 else "亏损"
        print(f"{'净收入(' + status + ')':<20} ¥{abs(net_income):<14.2f}")
        print("="*80)

    def display_top_selling_recipes(self, start_date=None, end_date=None, limit=10):
        """
        显示热销菜谱统计
        
        参数:
            start_date: 开始日期
            end_date: 结束日期
            limit: 返回数量限制
        """
        recipes = self.get_top_selling_recipes(start_date, end_date, limit)
        
        if not recipes:
            print("没有找到销售数据")
            return
        
        print("\n" + "="*80)
        print(f"🔥 热销菜谱排行 (Top {limit})")
        if start_date and end_date:
            print(f"   统计区间: {start_date} 至 {end_date}")
        print("="*80)
        print(f"{'排名':<6} {'菜谱名称':<20} {'分类':<10} {'单价':<10} {'销量':<10} {'销售额':<12}")
        print("-"*80)
        
        for i, recipe in enumerate(recipes, 1):
            print(f"{i:<6} {recipe['recipe_name']:<20} {recipe['recipe_category']:<10} "
                  f"¥{recipe['recipe_price']:<8.2f} {recipe['total_quantity']:<10} "
                  f"¥{recipe['total_sales']:<10.2f}")
        
        print("="*80)

    def display_user_consumption_ranking(self, start_date=None, end_date=None, limit=10):
        """
        显示用户消费排行
        
        参数:
            start_date: 开始日期
            end_date: 结束日期
            limit: 返回数量限制
        """
        users = self.get_user_consumption_ranking(start_date, end_date, limit)
        
        if not users:
            print("没有找到消费数据")
            return
        
        print("\n" + "="*80)
        print(f"💰 用户消费排行 (Top {limit})")
        if start_date and end_date:
            print(f"   统计区间: {start_date} 至 {end_date}")
        print("="*80)
        print(f"{'排名':<6} {'用户姓名':<15} {'卡号':<15} {'消费次数':<10} {'消费总额':<12}")
        print("-"*80)
        
        for i, user in enumerate(users, 1):
            card_number = user['card_number'] if user['card_number'] else '-'
            print(f"{i:<6} {user['user_name']:<15} {card_number:<15} "
                  f"{user['consume_count']:<10} ¥{user['total_consume']:<10.2f}")
        
        print("="*80)

    def close(self):
        """关闭数据库连接"""
        self.db.close()


if __name__ == '__main__':
    # 测试统计功能
    manager = StatisticsManager()
    
    # 显示每日统计
    manager.display_daily_statistics()
    
    # 显示每周统计
    manager.display_weekly_statistics()
    
    # 显示热销菜谱
    manager.display_top_selling_recipes()
    
    # 显示用户消费排行
    manager.display_user_consumption_ranking()
    
    manager.close()
