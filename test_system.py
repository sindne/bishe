"""
系统测试脚本 - 验证MCP工具、训练数据生成、本地模型集成
"""
import sys
import os
import json
from datetime import datetime

# 设置国内镜像源
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
os.environ["HF_HOME"] = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hf_cache")
os.environ["TRANSFORMERS_CACHE"] = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hf_cache", "transformers")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def print_section(title):
    """打印分隔线"""
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80)


def test_config_manager():
    """测试配置管理器"""
    print_section("测试配置管理器")
    
    try:
        from core import get_config_manager
        config = get_config_manager()
        
        print("[OK] 配置管理器初始化成功")
        
        # 验证必需的配置
        validation = config.validate_required_configs()
        print(f"  配置验证结果: {validation}")
        
        # 显示配置信息（不包含敏感信息）
        all_configs = config.get_all_configs(include_sensitive=False)
        print(f"  系统配置: {json.dumps(all_configs, ensure_ascii=False, indent=2)}")
        
        return True
    except Exception as e:
        print(f"[FAIL] 配置管理器测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_mcp_tools():
    """测试MCP工具集"""
    print_section("测试MCP工具集")
    
    results = {}
    
    # 测试数据库工具
    try:
        from mcp_tools import get_database_tool
        db = get_database_tool()
        print("[OK] 数据库工具初始化成功")
        
        # 获取统计信息
        stats = db.get_statistics()
        print(f"  数据库统计: {json.dumps(stats, ensure_ascii=False, indent=2)}")
        results['database'] = True
    except Exception as e:
        print(f"[FAIL] 数据库工具测试失败: {e}")
        import traceback
        traceback.print_exc()
        results['database'] = False
    
    # 测试监控工具
    try:
        from mcp_tools import get_monitoring_tool
        monitor = get_monitoring_tool()
        print("[OK] 监控工具初始化成功")
        
        # 收集指标
        metrics = monitor.collect_metrics()
        print(f"  系统监控指标: {json.dumps(metrics, ensure_ascii=False, indent=2)}")
        results['monitoring'] = True
    except Exception as e:
        print(f"[FAIL] 监控工具测试失败: {e}")
        import traceback
        traceback.print_exc()
        results['monitoring'] = False
    
    # 测试多地图API
    try:
        from mcp_tools.multi_map_api import get_multi_map_api
        from core import get_config_manager
        
        config = get_config_manager()
        multi_map = get_multi_map_api(
            amap_key=config.amap_key,
            baidu_key=config.baidu_map_key,
            tencent_key=config.tencent_map_key
        )
        print("[OK] 多地图API初始化成功")
        
        # 测试获取武汉的行政区划
        district_result, api_used = multi_map.get_administrative_boundary(
            "武汉", subdistrict=1, extensions="all"
        )
        
        if district_result:
            print(f"  [OK] 获取武汉行政区划成功 (API: {api_used})")
            print(f"  城市: {district_result.get('name')}")
            print(f"  中心坐标: {district_result.get('center')}")
        else:
            print(f"  [WARN] 无法获取行政区划数据")
        
        results['multi_map'] = True
    except Exception as e:
        print(f"[FAIL] 多地图API测试失败: {e}")
        import traceback
        traceback.print_exc()
        results['multi_map'] = False
    
    return results


def test_real_data_generator():
    """测试真实训练数据生成器"""
    print_section("测试真实训练数据生成器")
    
    try:
        from training import get_real_data_generator
        generator = get_real_data_generator()
        print("[OK] 真实训练数据生成器初始化成功")
        
        # 测试获取单个城市的真实数据
        print("\n[1/4] 测试获取武汉真实数据...")
        wuhan_data = generator.get_city_real_data("武汉")
        if wuhan_data:
            print(f"  [OK] 成功获取武汉数据")
            print(f"  时间戳: {wuhan_data.get('timestamp')}")
            if 'administrative_data' in wuhan_data:
                print(f"  行政区划数据: 已获取")
            if 'weather_data' in wuhan_data:
                print(f"  天气数据: {wuhan_data['weather_data']}")
            if 'risk_factors' in wuhan_data:
                print(f"  风险因素: {len(wuhan_data['risk_factors'])}个")
        else:
            print(f"  [WARN] 无法获取武汉真实数据，使用模拟数据")
        
        # 测试生成单个风险评估案例
        print("\n[2/4] 测试生成风险评估案例...")
        case = generator.generate_risk_assessment_case("武汉", use_real_data=True)
        if case:
            print(f"  [OK] 成功生成风险评估案例")
            print(f"  案例ID: {case.get('id')}")
            print(f"  区域: {case.get('region')}")
            print(f"  风险等级: {case.get('risk_level')}")
            print(f"  风险因素: {len(case.get('factors', []))}个")
        else:
            print(f"  [FAIL] 生成风险评估案例失败")
        
        # 测试生成对话案例
        print("\n[3/4] 测试生成对话案例...")
        conv_case = generator.generate_conversation_case("北京")
        if conv_case:
            print(f"  [OK] 成功生成对话案例")
            print(f"  案例ID: {conv_case.get('id')}")
            print(f"  区域: {conv_case.get('region')}")
            print(f"  消息数: {len(conv_case.get('messages', []))}")
        else:
            print(f"  [FAIL] 生成对话案例失败")
        
        # 测试批量生成（小批量，不保存到数据库）
        print("\n[4/4] 测试批量生成训练数据...")
        batch_data = generator.generate_batch_training_data(
            num_cities=2, 
            cases_per_city=1, 
            save_to_db=False
        )
        if batch_data:
            print(f"  [OK] 成功批量生成 {len(batch_data)} 个训练案例")
            for idx, data in enumerate(batch_data):
                print(f"    [{idx+1}] {data.get('type')} - {data.get('region')}")
        else:
            print(f"  [FAIL] 批量生成失败")
        
        return True
    except Exception as e:
        print(f"[FAIL] 真实训练数据生成器测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_local_model_inference():
    """测试本地模型推理器"""
    print_section("测试本地模型推理器")
    
    try:
        from local_model_inference_complete import get_complete_inference
        inference = get_complete_inference()
        print("[OK] 本地模型推理器初始化成功")
        
        # 检查可用模型
        latest_model = inference.get_latest_model()
        if latest_model:
            print(f"  [OK] 找到最新微调模型: {latest_model.get('name')}")
            if 'num_samples' in latest_model:
                print(f"    训练样本数: {latest_model.get('num_samples')}")
            if 'completed_at' in latest_model:
                print(f"    完成时间: {latest_model.get('completed_at')}")
        else:
            print(f"  [WARN] 未找到微调模型，使用基础模型")
        
        # 测试位置提取
        print("\n[1/3] 测试位置关键词提取...")
        test_inputs = [
            "武汉的低空空域风险如何？",
            "评估一下北京的飞行风险",
            "在上海进行无人机飞行安全吗？"
        ]
        
        for test_input in test_inputs:
            result = inference.extract_location(test_input)
            print(f"\n  输入: {test_input}")
            print(f"  提取位置: {result.get('primary_location')}")
            print(f"  置信度: {result.get('confidence')}")
            print(f"  使用模型: {result.get('model_used')}")
        
        # 测试生成城市特定评估因素
        print("\n[2/3] 测试生成城市特定评估因素...")
        factors_result = inference.generate_city_specific_factors("武汉")
        if factors_result:
            print(f"  [OK] 成功生成评估因素")
            print(f"  因素数量: {len(factors_result.get('factors', []))}")
            print(f"  使用模型: {factors_result.get('model_used')}")
        
        # 测试区县评估
        print("\n[3/3] 测试区县风险评估...")
        test_districts = [
            {"name": "江汉区", "center": [114.26, 30.59]},
            {"name": "洪山区", "center": [114.36, 30.50]},
            {"name": "东西湖区", "center": [114.10, 30.62]}
        ]
        test_factors = [
            {"name": "人口密度", "weight": 20, "description": "区域人口密集程度"},
            {"name": "建筑物密度", "weight": 18, "description": "建筑物分布密度"},
            {"name": "空中交通", "weight": 17, "description": "航线密集度"}
        ]
        
        eval_result = inference.evaluate_districts(
            "武汉",
            test_districts,
            test_factors,
            [114.30, 30.55]
        )
        
        if eval_result:
            print(f"  [OK] 成功评估区县")
            results = eval_result.get('results', {})
            print(f"  评估区域数: {len(results)}")
            for district_name, district_result in results.items():
                print(f"    {district_name}: {district_result.get('risk_level')}")
        
        return True
    except Exception as e:
        print(f"[FAIL] 本地模型推理器测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_save_to_database():
    """测试保存训练数据到数据库"""
    print_section("测试保存训练数据到数据库")
    
    try:
        from mcp_tools import get_database_tool
        from training import get_real_data_generator
        
        db = get_database_tool()
        generator = get_real_data_generator()
        
        # 生成一个案例并保存
        print("生成测试案例...")
        case = generator.generate_risk_assessment_case("武汉", use_real_data=True)
        
        if case:
            print("保存到数据库...")
            case_id = db.save_training_data(
                data_type=case["type"],
                content=case,
                source=case.get("source", "test")
            )
            print(f"[OK] 成功保存案例，ID: {case_id}")
            
            # 查询刚保存的数据
            print("\n查询训练数据...")
            training_data = db.get_training_data(limit=5)
            print(f"[OK] 数据库中共有 {len(training_data)} 条训练数据")
            
            # 获取统计信息
            print("\n获取数据库统计...")
            stats = db.get_statistics()
            print(f"  总评估数: {stats.get('total_assessments', 0)}")
            print(f"  总训练数据: {stats.get('total_training_data', 0)}")
            print(f"  总模型数: {stats.get('total_models', 0)}")
            print(f"  总API调用: {stats.get('total_api_calls', 0)}")
            
            return True
        else:
            print("[FAIL] 生成测试案例失败")
            return False
    except Exception as e:
        print(f"[FAIL] 数据库保存测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """主测试函数"""
    print("=" * 80)
    print("  低空空域环境风险智能评估问答系统 - 系统测试")
    print("  " + datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    print("=" * 80)
    
    test_results = {}
    
    # 1. 测试配置管理器
    test_results['config'] = test_config_manager()
    
    # 2. 测试MCP工具集
    mcp_results = test_mcp_tools()
    test_results.update(mcp_results)
    
    # 3. 测试本地模型推理器
    test_results['local_inference'] = test_local_model_inference()
    
    # 4. 测试真实训练数据生成器
    test_results['real_data_generator'] = test_real_data_generator()
    
    # 5. 测试数据库保存
    test_results['database_save'] = test_save_to_database()
    
    # 打印测试总结
    print_section("测试总结")
    
    all_passed = True
    for test_name, result in test_results.items():
        status = "[OK] 通过" if result else "[FAIL] 失败"
        print(f"  {test_name}: {status}")
        if not result:
            all_passed = False
    
    print("\n" + "=" * 80)
    if all_passed:
        print("  所有测试通过！系统运行正常。")
    else:
        print("  部分测试失败，请检查错误信息。")
    print("=" * 80)
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
