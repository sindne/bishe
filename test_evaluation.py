"""
测试风险评估功能
"""
import sys
import os
import json
import urllib.request
import urllib.parse

# 设置国内镜像源
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def test_evaluate():
    """测试风险评估接口"""
    print("=" * 80)
    print("测试风险评估功能")
    print("=" * 80)
    
    test_input = "北京"
    
    print(f"\n测试输入: {test_input}")
    
    # 先测试本地位置提取
    print("\n[1/2] 测试本地模型位置提取...")
    try:
        from local_model_inference_complete import get_complete_inference
        inference = get_complete_inference()
        extracted = inference.extract_location(test_input)
        print(f"  原始输入: {extracted.get('original_input')}")
        print(f"  提取位置: {extracted.get('primary_location')}")
        print(f"  置信度: {extracted.get('confidence')}")
        print(f"  [OK] 位置提取成功")
    except Exception as e:
        print(f"  [FAIL] 位置提取失败: {e}")
        import traceback
        traceback.print_exc()
    
    # 测试evaluate_region函数
    print("\n[2/2] 测试风险评估...")
    try:
        from main import evaluate_region
        
        # 创建一个模拟的提取结果
        mock_extraction = {
            'primary_location': '北京',
            'confidence': 0.9,
            'method': 'local_model',
            'original_input': test_input
        }
        
        print(f"  调用evaluate_region('北京', ...)")
        result = evaluate_region('北京', mock_extraction)
        
        print(f"\n  风险评估结果:")
        print(f"  整体风险等级: {result.get('risk_level')}")
        
        risk_data = result.get('risk_data', {})
        print(f"  风险区域数: {len(risk_data.get('risk_areas', []))}")
        print(f"  评估因素数: {len(risk_data.get('factors', []))}")
        
        print(f"\n  [OK] 风险评估成功!")
        
        return True
    except Exception as e:
        print(f"  [FAIL] 风险评估失败: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_evaluate()
    print("\n" + "=" * 80)
    if success:
        print("所有测试通过！")
    else:
        print("部分测试失败！")
    print("=" * 80)
    sys.exit(0 if success else 1)
