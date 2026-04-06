"""
将SHP数据导入到PostGIS数据库
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mcp_tools.postgis_database import get_postgis_database
from mcp_tools.custom_shp_reader import get_custom_shp_reader


def import_shp_data():
    """导入SHP数据到PostGIS数据库"""
    print("=" * 60)
    print("开始导入SHP数据到PostGIS数据库")
    print("=" * 60)
    
    try:
        # 1. 初始化数据库连接
        print("\n[1/4] 初始化PostGIS数据库连接...")
        db = get_postgis_database(
            host='localhost',
            port=5432,
            database='postgres',
            user='postgres',
            password='035548'
        )
        print("  [OK] 数据库连接成功")
        
        # 2. 加载SHP数据
        print("\n[2/4] 加载SHP数据...")
        shp_reader = get_custom_shp_reader()
        if not shp_reader.is_available():
            print("  [ERROR] SHP数据不可用")
            return False
        print(f"  [OK] 成功加载 {len(shp_reader.data_cache)} 个城市边界数据")
        
        # 3. 导入数据
        print("\n[3/4] 开始导入城市边界数据...")
        imported_count = 0
        updated_count = 0
        
        for city_name, city_data in shp_reader.data_cache.items():
            print(f"  处理城市: {city_name}")
            
            # 获取城市信息
            province = city_data.get('province', '')
            center_lng, center_lat = city_data.get('center', (0, 0))
            city_code = city_data.get('city_code', '')
            area = city_data.get('area', 0)
            
            # 准备边界坐标
            boundary_coords = city_data.get('coordinates', [])
            
            # 添加或更新城市
            city_id = db.add_city(
                name=city_name,
                province=province,
                center_lng=center_lng,
                center_lat=center_lat,
                city_code=city_code,
                area=area,
                boundary_coords=boundary_coords
            )
            
            if city_id:
                # 检查是新增还是更新
                # 这里我们简单计数
                imported_count += 1
                print(f"    [OK] 城市 {city_name} 已导入/更新 (ID: {city_id})")
            else:
                print(f"    [WARNING] 城市 {city_name} 导入失败")
        
        print(f"  [OK] 成功处理 {imported_count} 个城市边界数据")
        
        # 4. 验证导入结果
        print("\n[4/4] 验证导入结果...")
        
        # 获取第一个城市的完整信息
        test_city_name = list(shp_reader.data_cache.keys())[0] if shp_reader.data_cache else None
        if test_city_name:
            city_info = db.get_city(test_city_name)
            if city_info:
                print(f"  测试城市: {city_info['name']}")
                print(f"    省份: {city_info['province']}")
                print(f"    中心坐标: {city_info['center_lng']}, {city_info['center_lat']}")
                print(f"    面积: {city_info['area']} 平方公里")
                print(f"    有边界数据: {city_info['boundary_geojson'] is not None}")
                print("  [OK] 数据验证成功")
        
        print("\n" + "=" * 60)
        print("SHP数据导入完成!")
        print("=" * 60)
        
        return True
        
    except Exception as e:
        print(f"\n[ERROR] SHP数据导入失败: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == '__main__':
    success = import_shp_data()
    sys.exit(0 if success else 1)
