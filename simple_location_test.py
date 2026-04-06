"""
简单测试位置提取
"""
import sys
import os
import re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 80)
print("测试位置提取功能")
print("=" * 80)

test_cases = [
    "检测一下黑龙江的低空风险",
    "评估一下三亚的风险",
    "帮我看看深圳怎么样",
    "查询一下北京的低空空域风险",
    "上海的安全吗",
    "我想了解一下武汉的风险评估",
    "看看西安的风险如何"
]

# 首先测试我们的规则
print("\n1. 测试位置提取规则")
print("-" * 80)

for test_input in test_cases:
    print(f"\n输入: '{test_input}'")
    
    # 首先尝试直接匹配省份
    all_provinces = ['黑龙江', '北京', '上海', '天津', '重庆', '河北', '山西', '内蒙古',
                    '辽宁', '吉林', '江苏', '浙江', '安徽', '福建', '江西', '山东',
                    '河南', '湖北', '湖南', '广东', '广西', '海南', '四川', '贵州',
                    '云南', '西藏', '陕西', '甘肃', '青海', '宁夏', '新疆', '香港',
                    '澳门', '台湾']
    
    found = False
    for province in all_provinces:
        if province in test_input:
            print(f"  [OK] 找到省份: {province}")
            found = True
            break
    
    if not found:
        # 尝试正则模式
        simple_patterns = [
            r'检测一下(.+?)的低空',
            r'评估一下(.+?)的风险',
            r'看看(.+?)怎么样',
            r'查询一下(.+?)的低空空域',
            r'(.+?)的安全吗',
            r'了解一下(.+?)的风险评估',
            r'看看(.+?)的风险如何',
            r'检测(.+?)的低空',
            r'评估(.+?)的风险',
            r'(.+?)的风险'
        ]
        
        for pattern in simple_patterns:
            matches = re.findall(pattern, test_input)
            if matches:
                city_candidate = matches[0].strip()
                stop_words = ['今天', '明天', '后天', '现在', '刚才', '之前', '之后',
                              '我想', '请问', '帮我', '给我', '需要', '想要', '可以', '能',
                              '查看', '看看', '了解', '知道', '评估', '分析', '判断',
                              '的', '了', '吗', '呢', '啊', '吧', '哦', '呀', '这个', '那个',
                              '一下', '进行', '开展', '飞行', '空域', '区域', '城市']
                for word in stop_words:
                    city_candidate = city_candidate.replace(word, '')
                city_candidate = city_candidate.strip()
                if len(city_candidate) >= 2:
                    print(f"  [OK] 正则模式找到: {city_candidate}")
                    found = True
                    break
    
    if not found:
        print("  [FAIL] 未找到城市")

print("\n" + "=" * 80)
print("测试完成！")
print("=" * 80)
