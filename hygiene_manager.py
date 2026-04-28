# 卫生检查管理模块
import json
from datetime import datetime, timedelta
from database import Database


class HygieneManager:
    def __init__(self):
        self.db = Database()
        
        # 默认检查项模板
        self.check_item_templates = {
            '厨房': [
                {'name': '地面清洁', 'description': '地面是否干净整洁，无积水、无油污'},
                {'name': '墙面清洁', 'description': '墙面是否干净，无污渍、无蜘蛛网'},
                {'name': '台面清洁', 'description': '工作台面是否干净整洁'},
                {'name': '设备清洁', 'description': '厨具设备是否清洁完好'},
                {'name': '冰箱清洁', 'description': '冰箱内部是否清洁，物品摆放整齐'},
                {'name': '通风情况', 'description': '通风是否良好，无异味'},
                {'name': '垃圾处理', 'description': '垃圾桶是否及时清理，无异味'}
            ],
            '餐厅': [
                {'name': '地面清洁', 'description': '地面是否干净整洁，无杂物'},
                {'name': '桌椅清洁', 'description': '餐桌椅是否干净，无污渍'},
                {'name': '墙面清洁', 'description': '墙面是否干净，无污渍'},
                {'name': '门窗清洁', 'description': '门窗玻璃是否干净明亮'},
                {'name': '通风情况', 'description': '通风是否良好，无异味'},
                {'name': '照明情况', 'description': '照明是否充足，灯具完好'}
            ],
            '仓库': [
                {'name': '地面清洁', 'description': '地面是否干净整洁，无杂物'},
                {'name': '货物摆放', 'description': '货物是否分类摆放整齐'},
                {'name': '温湿度控制', 'description': '仓库温湿度是否符合要求'},
                {'name': '通风情况', 'description': '通风是否良好'},
                {'name': '防虫防鼠', 'description': '是否有防虫防鼠措施'}
            ],
            '卫生间': [
                {'name': '地面清洁', 'description': '地面是否干净整洁，无积水'},
                {'name': '便池清洁', 'description': '便池是否干净，无异味'},
                {'name': '洗手池清洁', 'description': '洗手池是否干净'},
                {'name': '通风情况', 'description': '通风是否良好，无异味'},
                {'name': '卫生用品', 'description': '卫生纸、洗手液等是否充足'}
            ]
        }

    def create_check_record(self, check_date, inspector_id, area, check_items, overall_result, 
                            notes=None, next_check_date=None):
        """
        创建卫生检查记录
        
        参数:
            check_date: 检查日期，格式为 'YYYY-MM-DD'
            inspector_id: 检查人ID
            area: 检查区域（厨房、餐厅、仓库、卫生间等）
            check_items: 检查项列表，格式为 [{'name': '项名', 'result': 'pass/fail', 'notes': '备注'}, ...]
            overall_result: 整体结果（pass, fail, conditional）
            notes: 备注
            next_check_date: 下次检查日期
        
        返回:
            成功返回记录ID，失败返回None
        """
        if not check_date or not area or not check_items:
            print("错误：检查日期、区域和检查项不能为空")
            return None
        
        # 验证整体结果
        valid_results = ['pass', 'fail', 'conditional']
        if overall_result not in valid_results:
            print(f"错误：整体结果无效，有效结果: {', '.join(valid_results)}")
            return None
        
        # 将检查项转换为JSON
        check_items_json = json.dumps(check_items, ensure_ascii=False)
        
        record_id = self.db.create_hygiene_check(
            check_date=check_date,
            inspector_id=inspector_id,
            area=area,
            check_items=check_items_json,
            overall_result=overall_result,
            notes=notes,
            next_check_date=next_check_date
        )
        
        if record_id:
            result_text = self._get_result_text(overall_result)
            print(f"成功创建卫生检查记录: {area} - {result_text}")
            return record_id
        else:
            print("创建卫生检查记录失败")
            return None

    def get_check_records(self, area=None, overall_result=None, start_date=None, end_date=None, limit=50):
        """
        获取卫生检查记录列表
        
        参数:
            area: 区域筛选
            overall_result: 结果筛选
            start_date: 开始日期
            end_date: 结束日期
            limit: 返回记录数量限制
        
        返回:
            检查记录列表
        """
        query = '''
            SELECT hc.*, u.name as inspector_name
            FROM hygiene_checks hc
            LEFT JOIN users u ON hc.inspector_id = u.id
            WHERE 1=1
        '''
        params = []
        
        if area:
            query += " AND hc.area = ?"
            params.append(area)
        
        if overall_result:
            query += " AND hc.overall_result = ?"
            params.append(overall_result)
        
        if start_date:
            query += " AND date(hc.check_date) >= ?"
            params.append(start_date)
        
        if end_date:
            query += " AND date(hc.check_date) <= ?"
            params.append(end_date)
        
        query += " ORDER BY hc.check_date DESC, hc.id DESC LIMIT ?"
        params.append(limit)
        
        records = self.db.query(query, params)
        
        # 解析检查项JSON
        for record in records:
            if record['check_items']:
                try:
                    record['check_items'] = json.loads(record['check_items'])
                except:
                    pass
        
        return records

    def get_check_record_by_id(self, record_id):
        """
        根据ID获取检查记录详情
        
        参数:
            record_id: 记录ID
        
        返回:
            检查记录字典，不存在返回None
        """
        query = '''
            SELECT hc.*, u.name as inspector_name
            FROM hygiene_checks hc
            LEFT JOIN users u ON hc.inspector_id = u.id
            WHERE hc.id = ?
        '''
        record = self.db.query(query, (record_id,), fetch_one=True)
        
        if record and record['check_items']:
            try:
                record['check_items'] = json.loads(record['check_items'])
            except:
                pass
        
        return record

    def get_upcoming_checks(self, days=7):
        """
        获取即将到期的检查
        
        参数:
            days: 未来多少天内
        
        返回:
            即将到期的检查记录列表
        """
        today = datetime.now().strftime('%Y-%m-%d')
        future_date = (datetime.now() + timedelta(days=days)).strftime('%Y-%m-%d')
        
        query = '''
            SELECT hc.*, u.name as inspector_name
            FROM hygiene_checks hc
            LEFT JOIN users u ON hc.inspector_id = u.id
            WHERE hc.next_check_date IS NOT NULL
            AND date(hc.next_check_date) >= ?
            AND date(hc.next_check_date) <= ?
            ORDER BY hc.next_check_date ASC
        '''
        
        records = self.db.query(query, (today, future_date))
        
        # 解析检查项JSON
        for record in records:
            if record['check_items']:
                try:
                    record['check_items'] = json.loads(record['check_items'])
                except:
                    pass
        
        return records

    def get_area_check_statistics(self, start_date=None, end_date=None):
        """
        获取各区域检查统计
        
        参数:
            start_date: 开始日期
            end_date: 结束日期
        
        返回:
            区域统计列表
        """
        query = '''
            SELECT 
                area,
                COUNT(*) as total_checks,
                SUM(CASE WHEN overall_result = 'pass' THEN 1 ELSE 0 END) as pass_count,
                SUM(CASE WHEN overall_result = 'fail' THEN 1 ELSE 0 END) as fail_count,
                SUM(CASE WHEN overall_result = 'conditional' THEN 1 ELSE 0 END) as conditional_count
            FROM hygiene_checks
            WHERE 1=1
        '''
        params = []
        
        if start_date:
            query += " AND date(check_date) >= ?"
            params.append(start_date)
        
        if end_date:
            query += " AND date(check_date) <= ?"
            params.append(end_date)
        
        query += " GROUP BY area ORDER BY total_checks DESC"
        
        return self.db.query(query, params)

    def _get_result_text(self, result):
        """获取结果文本"""
        result_map = {
            'pass': '合格',
            'fail': '不合格',
            'conditional': '有条件合格'
        }
        return result_map.get(result, result)

    def display_check_record_list(self, records=None):
        """
        显示检查记录列表
        
        参数:
            records: 检查记录列表，为None时显示最近50条
        """
        if records is None:
            records = self.get_check_records()
        
        if not records:
            print("没有找到卫生检查记录")
            return
        
        print("\n" + "="*100)
        print("卫生检查记录列表")
        print("="*100)
        print(f"{'ID':<5} {'检查日期':<12} {'检查区域':<10} {'检查人':<10} {'整体结果':<12} {'下次检查':<12}")
        print("-"*100)
        
        for record in records:
            result_text = self._get_result_text(record['overall_result'])
            next_check = record['next_check_date'] if record['next_check_date'] else '-'
            inspector_name = record['inspector_name'] if record['inspector_name'] else '-'
            
            # 结果颜色标记
            if record['overall_result'] == 'fail':
                result_display = f"[{result_text}]"
            elif record['overall_result'] == 'conditional':
                result_display = f"[{result_text}]"
            else:
                result_display = result_text
            
            print(f"{record['id']:<5} {record['check_date']:<12} {record['area']:<10} "
                  f"{inspector_name:<10} {result_display:<12} {next_check:<12}")
        
        print("="*100)

    def display_check_record_detail(self, record_id):
        """
        显示检查记录详情
        
        参数:
            record_id: 记录ID
        """
        record = self.get_check_record_by_id(record_id)
        if not record:
            print(f"错误：找不到ID为 {record_id} 的检查记录")
            return
        
        result_text = self._get_result_text(record['overall_result'])
        inspector_name = record['inspector_name'] if record['inspector_name'] else '-'
        next_check = record['next_check_date'] if record['next_check_date'] else '-'
        
        print("\n" + "="*80)
        print(f"卫生检查记录详情 - ID: {record['id']}")
        print("="*80)
        print(f"检查日期: {record['check_date']}")
        print(f"检查区域: {record['area']}")
        print(f"检查人: {inspector_name}")
        print(f"整体结果: {result_text}")
        print(f"下次检查日期: {next_check}")
        
        if record['notes']:
            print(f"备注: {record['notes']}")
        
        # 显示检查项详情
        if record['check_items']:
            print("\n检查项详情:")
            print("-"*60)
            print(f"{'序号':<5} {'检查项':<25} {'结果':<10} {'备注':<30}")
            print("-"*60)
            
            for i, item in enumerate(record['check_items'], 1):
                item_name = item.get('name', '未知')
                item_result = item.get('result', '未知')
                item_notes = item.get('notes', '-')
                
                result_text = '合格' if item_result == 'pass' else '不合格' if item_result == 'fail' else item_result
                
                print(f"{i:<5} {item_name:<25} {result_text:<10} {item_notes:<30}")
        
        print(f"\n记录创建时间: {record['created_at']}")
        print("="*80)

    def display_upcoming_checks(self, days=7):
        """
        显示即将到期的检查
        
        参数:
            days: 未来多少天内
        """
        records = self.get_upcoming_checks(days)
        
        if not records:
            print(f"\n[提示] 未来 {days} 天内没有即将到期的检查。")
            return
        
        print("\n" + "="*80)
        print(f"⚠️  即将到期的检查 (未来 {days} 天内)")
        print("="*80)
        print(f"{'ID':<5} {'检查区域':<10} {'上次检查':<12} {'下次检查':<12} {'上次结果':<12}")
        print("-"*80)
        
        for record in records:
            result_text = self._get_result_text(record['overall_result'])
            
            print(f"{record['id']:<5} {record['area']:<10} {record['check_date']:<12} "
                  f"{record['next_check_date']:<12} {result_text:<12}")
        
        print("="*80)

    def display_area_statistics(self, start_date=None, end_date=None):
        """
        显示各区域检查统计
        
        参数:
            start_date: 开始日期
            end_date: 结束日期
        """
        stats = self.get_area_check_statistics(start_date, end_date)
        
        if not stats:
            print("没有找到检查统计数据")
            return
        
        print("\n" + "="*100)
        print("📊 各区域卫生检查统计")
        if start_date and end_date:
            print(f"   统计区间: {start_date} 至 {end_date}")
        print("="*100)
        print(f"{'区域':<10} {'总检查次数':<12} {'合格':<10} {'不合格':<10} {'有条件合格':<12} {'合格率':<10}")
        print("-"*100)
        
        for stat in stats:
            total = stat['total_checks']
            pass_rate = (stat['pass_count'] / total * 100) if total > 0 else 0
            
            print(f"{stat['area']:<10} {total:<12} {stat['pass_count']:<10} "
                  f"{stat['fail_count']:<10} {stat['conditional_count']:<12} {pass_rate:.1f}%{'':<6}")
        
        print("="*100)

    def display_check_templates(self):
        """
        显示检查项模板
        """
        print("\n" + "="*80)
        print("📋 卫生检查项模板")
        print("="*80)
        
        for area, items in self.check_item_templates.items():
            print(f"\n【{area}】")
            print("-"*60)
            for i, item in enumerate(items, 1):
                print(f"  {i}. {item['name']}")
                print(f"     说明: {item['description']}")
        
        print("="*80)

    def close(self):
        """关闭数据库连接"""
        self.db.close()


if __name__ == '__main__':
    # 测试卫生检查管理功能
    manager = HygieneManager()
    
    # 显示检查项模板
    manager.display_check_templates()
    
    # 创建示例检查记录
    print("\n创建示例检查记录...")
    check_items = [
        {'name': '地面清洁', 'result': 'pass', 'notes': '干净整洁'},
        {'name': '墙面清洁', 'result': 'pass', 'notes': '无污渍'},
        {'name': '台面清洁', 'result': 'pass', 'notes': '干净'},
        {'name': '设备清洁', 'result': 'conditional', 'notes': '部分设备有油污'},
        {'name': '冰箱清洁', 'result': 'pass', 'notes': '内部整洁'},
        {'name': '通风情况', 'result': 'pass', 'notes': '良好'},
        {'name': '垃圾处理', 'result': 'fail', 'notes': '垃圾桶未及时清理'}
    ]
    
    from datetime import datetime
    today = datetime.now().strftime('%Y-%m-%d')
    
    record_id = manager.create_check_record(
        check_date=today,
        inspector_id=1,
        area='厨房',
        check_items=check_items,
        overall_result='conditional',
        notes='需要加强垃圾处理和设备清洁',
        next_check_date=None
    )
    
    # 显示检查记录列表
    manager.display_check_record_list()
    
    # 显示检查记录详情
    if record_id:
        manager.display_check_record_detail(record_id)
    
    # 显示区域统计
    manager.display_area_statistics()
    
    manager.close()
