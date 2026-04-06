"""
调试位置提取问题
"""
import sys
import os
import re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 80)
print("调试位置提取问题")
print("=" * 80)

test_input = "检测一下黑龙江的低空风险"

print(f"\n测试输入: '{test_input}'")
print()

# 模拟常见城市列表
common_cities = [
    '黑龙江', '北京', '上海', '广州', '深圳', '武汉', '西安', '成都', '重庆',
    '杭州', '南京', '苏州', '天津', '长沙', '郑州', '青岛', '大连',
    '沈阳', '哈尔滨', '长春', '济南', '合肥', '福州', '厦门', '南昌',
    '南宁', '昆明', '贵阳', '石家庄', '太原', '呼和浩特', '兰州',
    '西宁', '银川', '乌鲁木齐', '拉萨', '海口', '三亚',
    '河北', '山西', '内蒙古', '辽宁', '吉林', '江苏', '浙江', '安徽',
    '福建', '江西', '山东', '河南', '湖北', '湖南', '广东', '广西',
    '海南', '四川', '贵州', '云南', '西藏', '陕西', '甘肃', '青海',
    '宁夏', '新疆', '香港', '澳门', '台湾'
]

print("1. 检查常见城市列表中的城市是否在输入中:")
print("-" * 60)
locations = []
for city in common_cities:
    if city in test_input:
        print(f"  [OK] 找到: '{city}'")
        locations.append(city)

print(f"\n找到的位置: {locations}")
print()

# 检查关键词匹配
print("2. 关键词匹配:")
print("-" * 60)
city_keywords = ['市', '区', '县', '省', '州', '镇', '乡', '街道']
for keyword in city_keywords:
    pattern = r'([^\s，。；、]+?)' + keyword
    matches = re.findall(pattern, test_input)
    if matches:
        print(f"  关键词 '{keyword}' 匹配到: {matches}")

print()

# 检查正则模式匹配
print("3. 正则模式匹配:")
print("-" * 60)
location_patterns = [
    r'在(.+?)(?:的|进行|开展|评估|飞行|查看)',
    r'(.+?)(?:的|进行|开展|评估|飞行|查看)?低空空域',
    r'(.+?)(?:的|进行|开展|评估|飞行|查看)?风险评估',
    r'评估(.+?)(?:的|风险)',
    r'(.+?)(?:空域|飞行|区域)',
    r'请评估(.+?)(?:的|风险)',
    r'(.+?)怎么样',
    r'(.+?)安全吗',
    r'(.+?)的风险',
    r'(.+?)空域',
    r'(.+?)地区',
    r'(.+?)城市'
]

for pattern in location_patterns:
    matches = re.findall(pattern, test_input)
    if matches:
        print(f"  模式 '{pattern[:30]}...' 匹配到: {matches}")

print()

all_locations = list(set(locations))
print(f"4. 最终所有位置: {all_locations}")

if all_locations:
    print("   位置提取成功！")
else:
    print("   位置提取失败！")

print()
print("=" * 80)
print("现在测试实际的代码:")
print("=" * 80)

try:
    from local_model_inference_complete import get_complete_inference
    
    print("\n初始化推理器...")
    inference = get_complete_inference()
    
    print("\n调用extract_location...")
    result = inference.extract_location(test_input)
    
    print(f"\n结果:")
    print(f"  原始输入: {result['original_input']}")
    print(f"  提取到的位置: {result['extracted_locations']}")
    print(f"  主要位置: {result['primary_location']}")
    print(f"  置信度: {result['confidence']}")
    print(f"  提取方法: {result['method']}")
    
except Exception as e:
    print(f"\n错误: {e}")
    import traceback
    traceback.print_exc()
