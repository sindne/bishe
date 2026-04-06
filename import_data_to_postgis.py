"""
将真实数据导入PostGIS数据库的脚本
"""
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mcp_tools.postgis_database import get_postgis_database
from mcp_tools.real_data_provider import get_real_data_provider


def import_real_data():
    """导入真实数据到PostGIS数据库"""
    print("=" * 60)
    print("开始导入真实数据到PostGIS数据库")
    print("=" * 60)
    
    try:
        # 1. 初始化数据库连接
        print("\n[1/4] 初始化数据库连接...")
        db = get_postgis_database(
            host='localhost',
            port=5432,
            database='postgres',
            user='postgres',
            password='035548'
        )
        print("  [OK] 数据库连接成功")
        
        # 2. 初始化真实数据提供者
        print("\n[2/4] 加载真实数据...")
        real_data = get_real_data_provider()
        print("  [OK] 真实数据加载成功")
        
        # 3. 导入城市数据
        print("\n[3/4] 导入城市数据...")
        imported_cities = 0
        
        # 导入所有有数据的城市
        for city_name in real_data.infrastructure_db.keys():
            print(f"  导入城市: {city_name}")
            
            # 获取城市基本信息
            population_density = real_data.get_population_density(city_name)
            gdp = real_data.get_gdp(city_name)
            
            # 添加城市到数据库
            city_id = db.add_city(
                name=city_name,
                population_density=population_density,
                gdp=gdp
            )
            
            if city_id:
                imported_cities += 1
                
                # 导入基础设施
                infrastructures = real_data.get_infrastructure(city_name)
                for infra in infrastructures:
                    if infra.get('location'):
                        db.add_infrastructure(
                            city_id=city_id,
                            name=infra['name'],
                            infra_type=infra['type'],
                            lng=infra['location'][0],
                            lat=infra['location'][1]
                        )
                
                # 导入敏感区域
                sensitive_areas = real_data.get_sensitive_areas(city_name)
                for area in sensitive_areas:
                    db.add_sensitive_area(
                        city_id=city_id,
                        name=area['name'],
                        area_type=area['type'],
                        priority=area.get('priority', 1),
                        lng=116.4,  # 临时坐标
                        lat=39.9
                    )
                
                print(f"    [OK] {len(infrastructures)}个基础设施, {len(sensitive_areas)}个敏感区域")
        
        print(f"  [OK] 成功导入 {imported_cities} 个城市")
        
        # 4. 验证导入结果
        print("\n[4/4] 验证导入结果...")
        test_city = list(real_data.infrastructure_db.keys())[0]
        city_info = db.get_city(test_city)
        
        if city_info:
            print(f"  测试城市: {city_info['name']}")
            print(f"    人口密度: {city_info['population_density']}人/平方公里")
            print(f"    GDP: {city_info['gdp']}亿元")
            
            # 检查基础设施
            infrastructures = db.get_infrastructure(test_city)
            print(f"    基础设施数量: {len(infrastructures)}")
            
            # 检查敏感区域
            sensitive_areas = db.get_sensitive_areas(test_city)
            print(f"    敏感区域数量: {len(sensitive_areas)}")
            
            print("  [OK] 数据验证成功")
        
        print("\n" + "=" * 60)
        print("数据导入完成!")
        print("=" * 60)
        
        return True
        
    except Exception as e:
        print(f"\n[ERROR] 数据导入失败: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == '__main__':
    success = import_real_data()
    sys.exit(0 if success else 1)
