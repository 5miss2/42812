# 配置文件
import os

# 项目基础路径
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# 数据库配置
DATABASE_CONFIG = {
    'database': os.path.join(BASE_DIR, 'canteen.db'),
}

# 系统配置
SYSTEM_CONFIG = {
    'system_name': '食堂餐饮管理系统',
    'version': '1.0.0',
    'default_admin_username': 'admin',
    'default_admin_password': 'admin123',
}

# 库存预警阈值（默认值）
INVENTORY_WARNING_THRESHOLD = 10  # 当库存低于10时触发预警
