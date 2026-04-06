"""
测试不同行政区划的风险评估差异
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 80)
print("测试不同行政区划的风险评估差异")
print("=" * 80)
print()

from mcp_tools.real_data_provider import get_real_data_provider

# 初始化真实数据提供者
provider = get_real_data_provider()

# 测试城市
test_city = "武汉"

# 测试不同的子区域
test_districts = [
    "江岸区",
    "江汉区",
    "硚口区",
    "汉阳区",
    "武昌区",
    "青山区",
    "洪山区",
    "东西湖区",
    "汉南区",
    "蔡甸区",
    "江夏区",
    "黄陂区",
    "新洲区",
    "武汉经济技术开发区",
    "武汉东湖新技术开发区"
]

print(f"测试城市: {test_city}")
print(f"测试子区域数量: {len(test_districts)}")
print()
print("-" * 80)
print(f"{'子区域名称':<25} {'风险等级':<10} {'风险分数':<10} {'与基础分差异':<15}")
print("-" * 80)

# 首先获取城市基础风险
base_level, base_score = provider.calculate_risk_level(test_city)
print()
print(f"城市基础风险: {base_level} (分数: {base_score:.3f})")
print()
print("-" * 80)
print(f"{'子区域名称':<25} {'风险等级':<10} {'风险分数':<10} {'与基础分差异':<15}")
print("-" * 80)

# 测试每个子区域
results = []
for district in test_districts:
    level, score = provider.calculate_risk_level(test_city, district)
    diff = score - base_score
    results.append({
        'name': district,
        'level': level,
        'score': score,
        'diff': diff
    })
    
    diff_str = f"{diff:+.3f}" if diff != 0 else "0.000"
    print(f"{district:<25} {level:<10} {score:.3f}{'':<5} {diff_str:<15}")

print("-" * 80)
print()

# 分析结果
print("结果分析:")
print("-" * 80)

# 统计不同风险等级的数量
level_counts = {}
for result in results:
    level = result['level']
    level_counts[level] = level_counts.get(level, 0) + 1

print("风险等级分布:")
for level in ['高风险', '较高风险', '中等风险', '较低风险', '低风险']:
    count = level_counts.get(level, 0)
    if count > 0:
        print(f"  {level}: {count}个")

# 检查是否有差异
scores = [r['score'] for r in results]
unique_scores = len(set(scores))
print()
print(f"不同风险分数的数量: {unique_scores}/{len(results)}")

if unique_scores > 1:
    print("✓ 不同行政区划有不同的风险评估！")
    print(f"  分数范围: {min(scores):.3f} - {max(scores):.3f}")
else:
    print("✗ 所有行政区划风险相同！")

print()
print("=" * 80)
