"""
测试PostGIS集成功能
"""
import sys
import os
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mcp_tools.postgis_database import get_postgis_database


def test_postgis_connection():
    """测试PostGIS连接"""
    print("=" * 60)
    print("测试1: PostGIS数据库连接")
    print("=" * 60)
    
    try:
        db = get_postgis_database(
            host='localhost',
            port=5432,
            database='postgres',
            user='postgres',
            password='035548'
        )
        print("[OK] 数据库连接成功\n")
        return db
    except Exception as e:
        print(f"[ERROR] 数据库连接失败: {e}\n")
        return None


def test_database_stats(db):
    """测试数据库统计"""
    print("=" * 60)
    print("测试2: 数据库统计查询")
    print("=" * 60)
    
    try:
        with db.conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM cities;")
            cities_count = cur.fetchone()[0]
            
            cur.execute("SELECT COUNT(*) FROM infrastructure;")
            infra_count = cur.fetchone()[0]
            
            cur.execute("SELECT COUNT(*) FROM sensitive_areas;")
            sensitive_count = cur.fetchone()[0]
            
            cur.execute("SELECT COUNT(*) FROM assessment_history;")
            assessment_count = cur.fetchone()[0]
            
            cur.execute("SELECT COUNT(*) FROM risk_areas;")
            risk_areas_count = cur.fetchone()[0]
        
        print(f"城市数量: {cities_count}")
        print(f"基础设施数量: {infra_count}")
        print(f"敏感区域数量: {sensitive_count}")
        print(f"评估历史数量: {assessment_count}")
        print(f"风险区域数量: {risk_areas_count}")
        print("[OK] 统计查询成功\n")
        return True
    except Exception as e:
        print(f"[ERROR] 统计查询失败: {e}\n")
        import traceback
        traceback.print_exc()
        return False


def test_save_assessment(db):
    """测试保存评估历史"""
    print("=" * 60)
    print("测试3: 保存评估历史")
    print("=" * 60)
    
    try:
        # 模拟评估数据
        assessment_id = db.add_assessment_history(
            region="测试城市",
            risk_level="中等风险",
            risk_score=2.5,
            risk_data={"test": "data"},
            user_input="测试输入"
        )
        
        if assessment_id:
            print(f"[OK] 评估历史保存成功，ID: {assessment_id}")
            
            # 测试保存风险区域
            area1_id = db.add_risk_area(
                assessment_id=assessment_id,
                name="测试区域1",
                level="高风险",
                coordinates=[[114.0, 30.0], [114.1, 30.0], [114.1, 30.1], [114.0, 30.1], [114.0, 30.0]],
                explanation="测试说明1",
                key_factors=["人口密度", "建筑物高度"]
            )
            
            area2_id = db.add_risk_area(
                assessment_id=assessment_id,
                name="测试区域2",
                level="低风险",
                coordinates=[[114.2, 30.2], [114.3, 30.2], [114.3, 30.3], [114.2, 30.3], [114.2, 30.2]],
                explanation="测试说明2",
                key_factors=["天气条件"]
            )
            
            print(f"[OK] 风险区域保存成功: {area1_id}, {area2_id}\n")
            return assessment_id
        else:
            print("[ERROR] 评估历史保存失败\n")
            return None
    except Exception as e:
        print(f"[ERROR] 保存评估失败: {e}\n")
        import traceback
        traceback.print_exc()
        return None


def test_get_assessment_detail(db, assessment_id):
    """测试获取评估详情"""
    print("=" * 60)
    print("测试4: 获取评估详情")
    print("=" * 60)
    
    try:
        detail = db.get_assessment_with_risk_areas(assessment_id)
        if detail:
            print(f"评估ID: {detail['id']}")
            print(f"区域: {detail['region']}")
            print(f"风险等级: {detail['risk_level']}")
            print(f"风险区域数量: {len(detail.get('risk_areas', []))}")
            for area in detail.get('risk_areas', []):
                print(f"  - {area['name']}: {area['level']}")
            print("[OK] 获取评估详情成功\n")
            return True
        else:
            print("[ERROR] 未找到评估记录\n")
            return False
    except Exception as e:
        print(f"[ERROR] 获取评估详情失败: {e}\n")
        import traceback
        traceback.print_exc()
        return False


def test_get_history(db):
    """测试获取评估历史"""
    print("=" * 60)
    print("测试5: 获取评估历史列表")
    print("=" * 60)
    
    try:
        history = db.get_assessment_history(limit=10)
        print(f"获取到 {len(history)} 条历史记录")
        for record in history[:3]:
            print(f"  - {record['id']}: {record['region']} - {record['risk_level']}")
        print("[OK] 获取历史列表成功\n")
        return True
    except Exception as e:
        print(f"[ERROR] 获取历史列表失败: {e}\n")
        import traceback
        traceback.print_exc()
        return False


def main():
    """主测试函数"""
    print("\n")
    print("=" * 60)
    print("PostGIS集成功能测试")
    print("=" * 60)
    print("\n")
    
    # 测试1: 连接数据库
    db = test_postgis_connection()
    if not db:
        print("测试失败，无法连接数据库")
        return
    
    # 测试2: 获取统计数据
    test_database_stats(db)
    
    # 测试3: 保存评估
    assessment_id = test_save_assessment(db)
    if not assessment_id:
        print("测试失败，无法保存评估")
        return
    
    # 测试4: 获取评估详情
    test_get_assessment_detail(db, assessment_id)
    
    # 测试5: 获取历史列表
    test_get_history(db)
    
    print("=" * 60)
    print("所有测试完成！")
    print("=" * 60)


if __name__ == '__main__':
    main()
