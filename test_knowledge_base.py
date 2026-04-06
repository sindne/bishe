"""
测试知识图谱知识库功能
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 80)
print("测试知识图谱知识库功能")
print("=" * 80)

try:
    from knowledge_graph.knowledge_base import get_knowledge_base
    print("知识库模块导入成功")
    
    print("\n初始化知识库...")
    kb = get_knowledge_base()
    print("知识库初始化成功！")
    
    print("\n获取知识库统计信息...")
    stats = kb.get_statistics()
    print(f"总知识图谱数: {stats.get('total_kgs', 0)}")
    print(f"可用城市: {stats.get('available_cities', [])}")
    print(f"存储目录: {stats.get('storage_dir', '')}")
    
    print("\n获取通用知识图谱...")
    general_kg = kb.get_general_kg()
    print(f"通用知识图谱节点数: {len(general_kg.get('entities', []))}")
    print(f"通用知识图谱关系数: {len(general_kg.get('relations', []))}")
    
    print("\n列出所有可用知识图谱...")
    available_kgs = kb.list_available_kgs()
    print(f"可用知识图谱: {available_kgs}")
    
    print("\n=" * 80)
    print("测试成功完成！")
    print("=" * 80)
    
except Exception as e:
    print(f"\n测试失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
