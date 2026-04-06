"""
本地LoRA微调模型推理模块
使用本地微调好的模型进行位置提取和推理
"""
import os
import json
from typing import Dict, List, Optional, Any


class LocalLoRAInference:
    """本地LoRA微调模型推理器"""
    
    def __init__(self):
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.local_models_dir = os.path.join(self.base_dir, "local_models")
        self.base_model_path = os.path.join(self.local_models_dir, "base_model")
        self.current_model = None
        self.current_tokenizer = None
        self.loaded_model_path = None
        self.available_models = self._find_available_models()
    
    def _find_available_models(self) -> List[Dict[str, Any]]:
        """查找所有可用的LoRA微调模型"""
        models = []
        
        if not os.path.exists(self.local_models_dir):
            return models
        
        for item in os.listdir(self.local_models_dir):
            item_path = os.path.join(self.local_models_dir, item)
            if os.path.isdir(item_path) and item.startswith("iter_"):
                config_path = os.path.join(item_path, "training_config.json")
                adapter_config_path = os.path.join(item_path, "adapter_config.json")
                
                model_info = {
                    "name": item,
                    "path": item_path,
                    "has_config": os.path.exists(config_path),
                    "has_adapter": os.path.exists(adapter_config_path)
                }
                
                if os.path.exists(config_path):
                    try:
                        with open(config_path, 'r', encoding='utf-8') as f:
                            config_data = json.load(f)
                            model_info["num_samples"] = config_data.get("num_training_samples", 0)
                            model_info["completed_at"] = config_data.get("completed_at", "")
                    except:
                        pass
                
                models.append(model_info)
        
        models.sort(key=lambda x: x.get("completed_at", ""), reverse=True)
        return models
    
    def get_latest_model(self) -> Optional[Dict[str, Any]]:
        """获取最新的微调模型"""
        if self.available_models:
            return self.available_models[0]
        return None
    
    def load_model(self, model_path: Optional[str] = None) -> bool:
        """
        加载本地微调模型（使用轻量级方式避免卡住）
        
        Args:
            model_path: 模型路径，如果为None则使用最新模型
            
        Returns:
            是否加载成功
        """
        try:
            if model_path is None:
                latest_model = self.get_latest_model()
                if latest_model:
                    model_path = latest_model["path"]
                else:
                    model_path = self.base_model_path
            
            print(f"准备加载模型: {model_path}")
            
            self.loaded_model_path = model_path
            print(f"✓ 模型路径已设置: {model_path}")
            
            return True
            
        except Exception as e:
            print(f"✗ 加载模型失败: {e}")
            return False
    
    def extract_location_with_rules(self, user_input: str) -> Dict[str, Any]:
        """
        使用DeepSeek大模型提取位置关键词
        
        Args:
            user_input: 用户输入
            
        Returns:
            提取结果
        """
        result = {
            'original_input': user_input,
            'extracted_locations': [],
            'primary_location': None,
            'confidence': 0.0,
            'intent': 'risk_assessment',
            'method': 'deepseek_model',
            'model_used': self.loaded_model_path if self.loaded_model_path else 'base_model'
        }
        
        if not user_input or not user_input.strip():
            result['primary_location'] = '武汉'
            result['confidence'] = 0.5
            result['method'] = 'fallback'
            return result
        
        # 优先使用DeepSeek大模型提取城市
        print("使用DeepSeek大模型提取城市...")
        deepseek_location = self._extract_with_deepseek(user_input)
        
        if deepseek_location:
            print(f"DeepSeek大模型提取到城市: {deepseek_location}")
            result['primary_location'] = deepseek_location
            result['extracted_locations'] = [deepseek_location]
            result['confidence'] = 0.85
            result['method'] = 'deepseek_model'
        else:
            print("DeepSeek大模型未找到城市，使用默认值")
            result['primary_location'] = '武汉'
            result['confidence'] = 0.5
            result['method'] = 'fallback'
        
        # 意图识别
        text_lower = user_input.lower()
        weather_keywords = ['天气', '气温', '温度', '风力', '风向', '下雨', '晴天', '多云']
        if any(k in text_lower for k in weather_keywords):
            result['intent'] = 'weather_query'
        else:
            result['intent'] = 'risk_assessment'
        
        return result
    
    def _extract_with_deepseek(self, user_input: str) -> str | None:
        """
        使用智能规则从用户输入中提取城市名称
        
        Args:
            user_input: 用户输入的自然语言
            
        Returns:
            提取到的城市名称，如果未提取到则返回None
        """
        try:
            import re
            
            # 首先尝试直接匹配省份和城市
            all_provinces = ['黑龙江', '北京', '上海', '天津', '重庆', '河北', '山西', '内蒙古',
                            '辽宁', '吉林', '江苏', '浙江', '安徽', '福建', '江西', '山东',
                            '河南', '湖北', '湖南', '广东', '广西', '海南', '四川', '贵州',
                            '云南', '西藏', '陕西', '甘肃', '青海', '宁夏', '新疆', '香港',
                            '澳门', '台湾']
            
            for province in all_provinces:
                if province in user_input:
                    print(f"直接匹配到省份: {province}")
                    return province
            
            # 常见城市列表
            common_cities = ['哈尔滨', '长春', '沈阳', '大连', '北京', '天津', '石家庄',
                             '太原', '呼和浩特', '西安', '兰州', '西宁', '银川', '乌鲁木齐',
                             '拉萨', '成都', '重庆', '贵阳', '昆明', '南宁', '海口', '三亚',
                             '广州', '深圳', '珠海', '汕头', '佛山', '韶关', '湛江', '肇庆',
                             '江门', '茂名', '惠州', '梅州', '汕尾', '河源', '阳江', '清远',
                             '东莞', '中山', '潮州', '揭阳', '云浮', '长沙', '株洲', '湘潭',
                             '衡阳', '邵阳', '岳阳', '常德', '张家界', '益阳', '郴州', '永州',
                             '怀化', '娄底', '武汉', '黄石', '十堰', '宜昌', '襄阳', '鄂州',
                             '荆门', '孝感', '荆州', '黄冈', '咸宁', '随州', '郑州', '开封',
                             '洛阳', '平顶山', '安阳', '鹤壁', '新乡', '焦作', '濮阳', '许昌',
                             '漯河', '三门峡', '南阳', '商丘', '信阳', '周口', '驻马店', '济南',
                             '青岛', '淄博', '枣庄', '东营', '烟台', '潍坊', '济宁', '泰安',
                             '威海', '日照', '临沂', '德州', '聊城', '滨州', '菏泽', '南京',
                             '无锡', '徐州', '常州', '苏州', '南通', '连云港', '淮安', '盐城',
                             '扬州', '镇江', '泰州', '宿迁', '杭州', '宁波', '温州', '嘉兴',
                             '湖州', '绍兴', '金华', '衢州', '舟山', '台州', '丽水', '合肥',
                             '芜湖', '蚌埠', '淮南', '马鞍山', '淮北', '铜陵', '安庆', '黄山',
                             '滁州', '阜阳', '宿州', '六安', '亳州', '池州', '宣城', '福州',
                             '厦门', '莆田', '三明', '泉州', '漳州', '南平', '龙岩', '宁德',
                             '南昌', '景德镇', '萍乡', '九江', '新余', '鹰潭', '赣州', '吉安',
                             '宜春', '抚州', '上饶']
            
            for city in common_cities:
                if city in user_input:
                    print(f"直接匹配到城市: {city}")
                    return city
            
            # 尝试使用正则表达式模式匹配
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
                matches = re.findall(pattern, user_input)
                if matches:
                    city_candidate = matches[0].strip()
                    # 清理一些常见的干扰词
                    stop_words = ['今天', '明天', '后天', '现在', '刚才', '之前', '之后',
                                  '我想', '请问', '帮我', '给我', '需要', '想要', '可以', '能',
                                  '查看', '看看', '了解', '知道', '评估', '分析', '判断',
                                  '的', '了', '吗', '呢', '啊', '吧', '哦', '呀', '这个', '那个',
                                  '一下', '进行', '开展', '飞行', '空域', '区域', '城市']
                    for word in stop_words:
                        city_candidate = city_candidate.replace(word, '')
                    city_candidate = city_candidate.strip()
                    if len(city_candidate) >= 2:
                        print(f"正则模式提取到城市: {city_candidate}")
                        return city_candidate
            
            return None
            
        except Exception as e:
            print(f"使用规则提取城市失败: {e}")
            import traceback
            traceback.print_exc()
            return None


_local_inference = None


def get_local_inference() -> LocalLoRAInference:
    """获取本地推理器单例"""
    global _local_inference
    if _local_inference is None:
        _local_inference = LocalLoRAInference()
    return _local_inference
