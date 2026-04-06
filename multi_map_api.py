"""
多地图API支持 - 统一管理多个国内地图API
支持高德地图、百度地图、腾讯地图等
"""
import os
import json
import urllib.request
import urllib.parse
from typing import List, Dict, Any, Optional, Tuple
import math
import random


class MultiMapAPI:
    """多地图API管理器"""
    
    def __init__(self, amap_key: Optional[str] = None, baidu_key: Optional[str] = None, tencent_key: Optional[str] = None):
        self.amap_key = amap_key or os.environ.get('AMAP_KEY', '')
        self.baidu_key = baidu_key or os.environ.get('BAIDU_MAP_KEY', '')
        self.tencent_key = tencent_key or os.environ.get('TENCENT_MAP_KEY', '')
        self.cache = {}
        self.api_order = ['amap', 'baidu', 'tencent']
    
    def get_administrative_boundary(
        self, 
        keywords: str, 
        subdistrict: int = 0,
        extensions: str = 'all'
    ) -> Tuple[Optional[Dict[str, Any]], str]:
        """
        获取行政区划边界 - 依次尝试多个API
        返回 (result, api_name)
        """
        cache_key = f"boundary_{keywords}_{subdistrict}_{extensions}"
        
        if cache_key in self.cache:
            print(f"[MultiMapAPI] 使用缓存: {keywords}")
            return self.cache[cache_key]
        
        for api_name in self.api_order:
            result = None
            try:
                if api_name == 'amap' and self.amap_key:
                    result = self._query_amap_boundary(keywords, subdistrict, extensions)
                elif api_name == 'baidu' and self.baidu_key:
                    result = self._query_baidu_boundary(keywords, subdistrict, extensions)
                elif api_name == 'tencent' and self.tencent_key:
                    result = self._query_tencent_boundary(keywords, subdistrict, extensions)
            except Exception as e:
                print(f"[MultiMapAPI] {api_name} API失败: {str(e)}")
                continue
            
            if result and self._has_valid_boundary(result):
                print(f"[MultiMapAPI] {api_name}成功获取: {keywords}")
                self.cache[cache_key] = (result, api_name)
                return result, api_name
        
        print(f"[MultiMapAPI] 所有API都无法获取边界数据: {keywords}")
        return None, None
    
    def _query_amap_boundary(
        self, 
        keywords: str, 
        subdistrict: int, 
        extensions: str
    ) -> Optional[Dict[str, Any]]:
        """查询高德地图API"""
        try:
            encoded_keywords = urllib.parse.quote(keywords)
            url = f"https://restapi.amap.com/v3/config/district?key={self.amap_key}&keywords={encoded_keywords}&subdistrict={subdistrict}&extensions={extensions}"
            
            print(f"[MultiMapAPI] 查询高德地图: {keywords}")
            
            with urllib.request.urlopen(url, timeout=15) as response:
                data = json.loads(response.read().decode('utf-8'))
                if data.get('status') == '1' and data.get('districts'):
                    return data['districts'][0]
        except Exception as e:
            print(f"[MultiMapAPI] 高德地图查询失败: {str(e)}")
        
        return None
    
    def _query_baidu_boundary(
        self, 
        keywords: str, 
        subdistrict: int, 
        extensions: str
    ) -> Optional[Dict[str, Any]]:
        """查询百度地图API"""
        try:
            encoded_keywords = urllib.parse.quote(keywords)
            url = f"https://api.map.baidu.com/api_region_search/v1/?ak={self.baidu_key}&keyword={encoded_keywords}&sub_admin={subdistrict}&extensions_code=1"
            
            print(f"[MultiMapAPI] 查询百度地图: {keywords}")
            
            with urllib.request.urlopen(url, timeout=15) as response:
                data = json.loads(response.read().decode('utf-8'))
                if data.get('status') == 0 and data.get('result'):
                    result = data['result'][0]
                    return self._convert_baidu_to_amap_format(result)
        except Exception as e:
            print(f"[MultiMapAPI] 百度地图查询失败: {str(e)}")
        
        return None
    
    def _query_tencent_boundary(
        self, 
        keywords: str, 
        subdistrict: int, 
        extensions: str
    ) -> Optional[Dict[str, Any]]:
        """查询腾讯地图API"""
        try:
            encoded_keywords = urllib.parse.quote(keywords)
            url = f"https://apis.map.qq.com/ws/geocoder/v1/?address={encoded_keywords}&key={self.tencent_key}"
            
            print(f"[MultiMapAPI] 查询腾讯地图: {keywords}")
            
            with urllib.request.urlopen(url, timeout=15) as response:
                data = json.loads(response.read().decode('utf-8'))
                if data.get('status') == 0 and data.get('result'):
                    return self._convert_tencent_to_amap_format(data['result'])
        except Exception as e:
            print(f"[MultiMapAPI] 腾讯地图查询失败: {str(e)}")
        
        return None
    
    def _convert_baidu_to_amap_format(self, baidu_result: Dict[str, Any]) -> Dict[str, Any]:
        """将百度地图格式转换为高德地图格式"""
        result = {
            'name': baidu_result.get('name', ''),
            'center': '',
            'polyline': ''
        }
        
        if 'center' in baidu_result:
            lng = baidu_result['center'].get('lng', 0)
            lat = baidu_result['center'].get('lat', 0)
            result['center'] = f"{lng},{lat}"
        
        if 'boundary' in baidu_result:
            result['polyline'] = baidu_result['boundary']
        
        return result
    
    def _convert_tencent_to_amap_format(self, tencent_result: Dict[str, Any]) -> Dict[str, Any]:
        """将腾讯地图格式转换为高德地图格式"""
        result = {
            'name': tencent_result.get('title', ''),
            'center': '',
            'polyline': ''
        }
        
        if 'location' in tencent_result:
            lng = tencent_result['location'].get('lng', 0)
            lat = tencent_result['location'].get('lat', 0)
            result['center'] = f"{lng},{lat}"
        
        return result
    
    def _has_valid_boundary(self, district: Dict[str, Any]) -> bool:
        """检查是否有有效的边界数据"""
        if 'polyline' in district and district['polyline']:
            return True
        if 'districts' in district and district['districts']:
            for sub in district['districts']:
                if 'polyline' in sub and sub['polyline']:
                    return True
        return False
    
    def generate_fallback_boundary(
        self, 
        center_lng: float, 
        center_lat: float, 
        area_name: Optional[str] = None,
        size_factor: float = 1.0
    ) -> List[List[float]]:
        """
        生成备用边界 - 更自然的形状
        """
        base_size = 0.08 * size_factor
        
        if area_name:
            if '区' in area_name or '县' in area_name:
                base_size = 0.05 * size_factor
            elif '市' in area_name:
                base_size = 0.15 * size_factor
            elif '省' in area_name:
                base_size = 0.5 * size_factor
        
        num_points = 12
        polygon = []
        
        random.seed(hash(area_name) if area_name else 0)
        
        for i in range(num_points):
            angle = (2 * math.pi * i) / num_points
            base_radius = 0.9
            perturbation = (
                0.1 * math.sin(3 * angle) +
                0.05 * math.sin(5 * angle) +
                0.03 * random.random()
            )
            radius = base_radius + perturbation
            
            lng = center_lng + base_size * radius * math.cos(angle)
            lat = center_lat + base_size * radius * math.sin(angle)
            polygon.append([lng, lat])
        
        polygon.append(polygon[0])
        return polygon
    
    def parse_polyline(self, polyline_str: str) -> List[List[List[float]]]:
        """解析polyline格式"""
        if not polyline_str:
            return []
        
        coordinates = []
        for ring in polyline_str.split('|'):
            ring_coords = []
            for point in ring.split(';'):
                if ',' in point:
                    try:
                        lng, lat = point.split(',')
                        ring_coords.append([float(lng), float(lat)])
                    except (ValueError, IndexError):
                        continue
            if ring_coords:
                coordinates.append(ring_coords)
        
        return coordinates


_multi_map_api: Optional[MultiMapAPI] = None


def get_multi_map_api(
    amap_key: Optional[str] = None,
    baidu_key: Optional[str] = None,
    tencent_key: Optional[str] = None
) -> MultiMapAPI:
    """获取多地图API管理器单例"""
    global _multi_map_api
    if _multi_map_api is None:
        _multi_map_api = MultiMapAPI(amap_key, baidu_key, tencent_key)
    return _multi_map_api
