"""
GIS工具
"""
from typing import List, Dict, Any, Optional


class GISTool:
    """GIS工具"""
    
    def __init__(self):
        pass
    
    def get_geocode(self, address: str) -> Optional[Dict[str, Any]]:
        """获取地理编码"""
        return None
    
    def calculate_distance(self, point1: List[float], point2: List[float]) -> float:
        """计算两点距离"""
        return 0.0
    
    def point_in_polygon(self, point: List[float], polygon: List[List[float]]) -> bool:
        """判断点是否在多边形内"""
        return False
