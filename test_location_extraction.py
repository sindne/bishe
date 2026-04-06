"""
测试位置提取功能
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 80)
print("测试位置提取功能")
print("=" * 80)

try:
    from local_model_inference_complete import get_complete_inference
    
    print("\n初始化完整本地推理器...")
    inference = get_complete_inference()
    print("初始化成功！")
    
    test_cases = [
        "检测一下黑龙江的低空风险",
        "评估一下三亚的风险",
        "帮我看看深圳怎么样",
        "查询一下北京的低空空域风险",
        "上海的安全吗",
        "我想了解一下武汉的风险评估",
        "看看西安的风险如何",
        "检测一下桂林的低空风险"
    ]
    
    print("\n" + "=" * 80)
    print("开始测试位置提取")
    print("=" * 80)
    
    for i, test_input in enumerate(test_cases, 1):
        print(f"\n测试 {i}: '{test_input}'")
        print("-" * 60)
        
        result = inference.extract_location(test_input)
        
        print(f"  提取结果:")
        print(f"    原始输入: {result['original_input']}")
        print(f"    提取到的位置: {result['extracted_locations']}")
        print(f"    主要位置: {result['primary_location']}")
        print(f"    置信度: {result['confidence']:.2f}")
        print(f"    提取方法: {result['method']}")
        print(f"    意图: {result['intent']}")
    
    print("\n" + "=" * 80)
    print("测试完成！")
    print("=" * 80)
    
except Exception as e:
    print(f"\n测试失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
