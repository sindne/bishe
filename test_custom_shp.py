"""
测试定制SHP读取器
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 80)
print("测试定制SHP读取器")
print("=" * 80)

try:
    from mcp_tools.custom_shp_reader import get_custom_shp_reader
    
    print("\n初始化定制SHP读取器...")
    reader = get_custom_shp_reader()
    
    if reader.is_available():
        print(f"\n[OK] SHP数据可用，共 {len(reader.data_cache)} 个城市")
        
        # 列出一些城市
        print("\n前10个城市:")
        city_names = list(reader.data_cache.keys())[:10]
        for i, name in enumerate(city_names, 1):
            data = reader.data_cache[name]
            print(f"  {i}. {name} ({data.get('province', '')})")
        
        # 测试黄石
        print("\n" + "=" * 80)
        print("测试黄石市")
        print("=" * 80)
        
        huangshi = reader.get_boundary('黄石')
        if huangshi:
            print(f"[OK] 找到黄石市!")
            print(f"  名称: {huangshi['name']}")
            print(f"  省份: {huangshi.get('province', '')}")
            print(f"  中心: {huangshi['center']}")
            print(f"  坐标环数: {len(huangshi['coordinates'])}")
            
            # 测试高德格式转换
            amap_format = reader.to_amap_format('黄石')
            if amap_format:
                print(f"\n[OK] 高德格式转换成功!")
                print(f"  名称: {amap_format['name']}")
                print(f"  中心: {amap_format['center']}")
                print(f"  Polyline长度: {len(amap_format['polyline'])}")
        else:
            print("[-] 未找到黄石市")
        
        # 测试武汉
        print("\n" + "=" * 80)
        print("测试武汉市")
        print("=" * 80)
        
        wuhan = reader.get_boundary('武汉')
        if wuhan:
            print(f"[OK] 找到武汉市!")
            print(f"  名称: {wuhan['name']}")
            print(f"  省份: {wuhan.get('province', '')}")
            print(f"  中心: {wuhan['center']}")
        else:
            print("[-] 未找到武汉市")
        
    else:
        print("[-] SHP数据不可用")

except Exception as e:
    print(f"\n[FAIL] 测试失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "=" * 80)
print("测试完成!")
print("=" * 80)
