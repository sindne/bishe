"""
用户输入处理模块 - 使用大模型提取位置关键词
"""
import json
import re
from typing import Dict, List, Optional, Any


class UserInputProcessor:
    """用户输入处理器 - 提取位置关键词和意图"""
    
    def __init__(self):
        self.common_cities = [
            '北京', '上海', '广州', '深圳', '武汉', '西安', '成都', '重庆',
            '杭州', '南京', '苏州', '天津', '长沙', '郑州', '青岛', '大连',
            '沈阳', '哈尔滨', '长春', '济南', '合肥', '福州', '厦门', '南昌',
            '南宁', '昆明', '贵阳', '石家庄', '太原', '呼和浩特', '兰州',
            '西宁', '银川', '乌鲁木齐', '拉萨', '海口', '三亚'
        ]
        self.city_keywords = ['市', '区', '县', '省', '州', '镇', '乡', '街道']
        self.location_patterns = [
            r'在(.+?)(?:的|进行|开展|评估|飞行|查看)',
            r'(.+?)(?:的|进行|开展|评估|飞行|查看)?低空空域',
            r'(.+?)(?:的|进行|开展|评估|飞行|查看)?风险评估',
            r'评估(.+?)(?:的|风险)',
            r'(.+?)(?:空域|飞行|区域)',
            r'请评估(.+?)(?:的|风险)',
            r'(.+?)怎么样',
            r'(.+?)安全吗',
        ]
    
    def extract_location_from_input(self, user_input: str, use_llm: bool = False) -> Dict[str, Any]:
        """
        从用户输入中提取位置关键词
        
        Args:
            user_input: 用户输入的文本
            use_llm: 是否使用大模型进行提取（默认关闭，避免卡住）
            
        Returns:
            包含提取结果的字典
        """
        result = {
            'original_input': user_input,
            'extracted_locations': [],
            'primary_location': None,
            'confidence': 0.0,
            'intent': 'risk_assessment',
            'method': 'hybrid'
        }
        
        if not user_input or not user_input.strip():
            result['primary_location'] = '武汉'
            result['confidence'] = 0.5
            result['method'] = 'fallback'
            return result
        
        # 方法1: 正则表达式提取（快速）
        regex_locations = self._extract_with_regex(user_input)
        
        # 方法2: 关键词匹配（快速）
        keyword_locations = self._extract_with_keywords(user_input)
        
        # 合并结果
        all_locations = list(set(regex_locations + keyword_locations))
        result['extracted_locations'] = all_locations
        
        # 确定主位置
        if all_locations:
            # 优先选择更具体的位置
            primary = self._select_primary_location(all_locations, user_input)
            result['primary_location'] = primary
            result['confidence'] = 0.75
            result['method'] = 'regex_keyword'
        else:
            # 默认回退到武汉
            result['primary_location'] = '武汉'
            result['confidence'] = 0.5
            result['method'] = 'fallback'
        
        # 分析用户意图
        result['intent'] = self._analyze_intent(user_input)
        
        return result
    
    def _extract_with_regex(self, text: str) -> List[str]:
        """使用正则表达式提取位置"""
        locations = []
        
        for pattern in self.location_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                location = match.strip()
                if location and len(location) <= 20:
                    # 清理位置名称
                    location = self._clean_location_name(location)
                    if location:
                        locations.append(location)
        
        return locations
    
    def _extract_with_keywords(self, text: str) -> List[str]:
        """使用关键词匹配提取位置"""
        locations = []
        
        # 检查常见城市
        for city in self.common_cities:
            if city in text:
                locations.append(city)
        
        # 检查带有关键词的位置
        for keyword in self.city_keywords:
            pattern = r'([^\s，。；、]+?)' + keyword
            matches = re.findall(pattern, text)
            for match in matches:
                location = match.strip() + keyword
                if len(location) <= 20:
                    location = self._clean_location_name(location)
                    if location:
                        locations.append(location)
        
        return locations
    
    def _extract_with_llm(self, text: str) -> List[str]:
        """使用大模型提取位置（使用DeepSeek API）"""
        locations = []
        
        try:
            from main import call_deepseek_api
            
            system_prompt = """你是一个专业的位置信息提取助手。请从用户输入的文本中提取地理位置信息。

请返回JSON格式，包含以下内容：
- locations: 提取到的位置列表（城市、区县、街道等）
- primary_location: 最主要的位置
- confidence: 提取置信度（0-1之间的浮点数）

示例：
输入："我想评估北京朝阳区的低空空域风险"
输出：
{
  "locations": ["北京", "朝阳区"],
  "primary_location": "北京朝阳区",
  "confidence": 0.95
}"""
            
            user_prompt = f"请从以下文本中提取位置信息：\n\n{text}"
            
            result, _ = call_deepseek_api(system_prompt, user_prompt, max_tokens=500, use_cache=True)
            
            if result:
                if isinstance(result, dict):
                    locations = result.get('locations', [])
                    if result.get('primary_location'):
                        locations.append(result['primary_location'])
            
        except Exception as e:
            print(f"使用LLM提取位置失败: {e}")
        
        return locations
    
    def _clean_location_name(self, location: str) -> Optional[str]:
        """清理位置名称"""
        if not location:
            return None
        
        # 移除常见的修饰词
        stop_words = ['今天', '明天', '后天', '现在', '刚才', '之前', '之后',
                      '我想', '请问', '帮我', '给我', '需要', '想要', '可以', '能',
                      '查看', '看看', '了解', '知道', '评估', '分析', '判断',
                      '的', '了', '吗', '呢', '啊', '吧', '哦', '呀']
        
        for word in stop_words:
            location = location.replace(word, '')
        
        location = location.strip()
        
        # 检查长度合理性
        if len(location) < 2 or len(location) > 20:
            return None
        
        return location
    
    def _select_primary_location(self, locations: List[str], original_text: str) -> str:
        """从多个位置中选择主位置"""
        if not locations:
            return '武汉'
        
        # 优先选择出现在文本开头的位置
        for location in locations:
            if original_text.startswith(location):
                return location
        
        # 优先选择更长、更具体的位置
        sorted_locations = sorted(locations, key=lambda x: (-len(x), original_text.find(x)))
        return sorted_locations[0]
    
    def _analyze_intent(self, text: str) -> str:
        """分析用户意图"""
        text_lower = text.lower()
        
        weather_keywords = ['天气', '气温', '温度', '风力', '风向', '下雨', '晴天', '多云']
        if any(k in text_lower for k in weather_keywords):
            return 'weather_query'
        
        high_risk_keywords = ['高风险', '高危', '风险高', '危险', '不安全']
        if any(k in text_lower for k in high_risk_keywords):
            return 'high_risk_analysis'
        
        compare_keywords = ['对比', '比较', '相比', '和...比', '与...比']
        if any(k in text_lower for k in compare_keywords):
            return 'comparison'
        
        report_keywords = ['报告', '报表', '总结', '生成报告']
        if any(k in text_lower for k in report_keywords):
            return 'report_generation'
        
        return 'risk_assessment'


# 创建全局实例
_input_processor = None


def get_input_processor() -> UserInputProcessor:
    """获取用户输入处理器单例"""
    global _input_processor
    if _input_processor is None:
        _input_processor = UserInputProcessor()
    return _input_processor
