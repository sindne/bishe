"""
GIS空间算子分析模块 - 提供空间分析功能
"""
import math
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass


@dataclass
class Point:
    """点坐标"""
    lng: float
    lat: float
    
    def to_list(self) -> List[float]:
        return [self.lng, self.lat]
    
    @classmethod
    def from_list(cls, coords: List[float]) -> 'Point':
        return cls(lng=coords[0], lat=coords[1])


@dataclass
class Polygon:
    """多边形"""
    coordinates: List[List[float]]
    
    def to_list(self) -> List[List[float]]:
        return self.coordinates
    
    @classmethod
    def from_list(cls, coords: List[List[float]]) -> 'Polygon':
        return cls(coordinates=coords)


class GISSpatialOperators:
    """GIS空间算子分析工具"""
    
    def __init__(self):
        self.earth_radius = 6371.0  # 地球半径，单位：公里
    
    def calculate_haversine_distance(self, point1: Point, point2: Point) -> float:
        """
        使用Haversine公式计算两点之间的球面距离
        
        Args:
            point1: 第一个点
            point2: 第二个点
            
        Returns:
            距离，单位：公里
        """
        lat1_rad = math.radians(point1.lat)
        lat2_rad = math.radians(point2.lat)
        delta_lat = math.radians(point2.lat - point1.lat)
        delta_lng = math.radians(point2.lng - point1.lng)
        
        a = math.sin(delta_lat / 2) ** 2 + \
            math.cos(lat1_rad) * math.cos(lat2_rad) * \
            math.sin(delta_lng / 2) ** 2
        
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        
        return self.earth_radius * c
    
    def point_in_polygon_ray_casting(self, point: Point, polygon: Polygon) -> bool:
        """
        使用射线法判断点是否在多边形内
        
        Args:
            point: 待判断的点
            polygon: 多边形
            
        Returns:
            True如果点在多边形内，False否则
        """
        x, y = point.lng, point.lat
        inside = False
        
        coords = polygon.coordinates
        n = len(coords)
        
        for i in range(n):
            j = (i + 1) % n
            xi, yi = coords[i]
            xj, yj = coords[j]
            
            if ((yi > y) != (yj > y)):
                x_intersect = (y - yi) * (xj - xi) / (yj - yi) + xi
                if x < x_intersect:
                    inside = not inside
        
        return inside
    
    def calculate_polygon_area(self, polygon: Polygon) -> float:
        """
        计算多边形的面积（使用 shoelace 公式）
        
        Args:
            polygon: 多边形
            
        Returns:
            面积，单位：平方公里
        """
        coords = polygon.coordinates
        n = len(coords)
        
        if n < 3:
            return 0.0
        
        area = 0.0
        for i in range(n):
            j = (i + 1) % n
            lng1, lat1 = coords[i]
            lng2, lat2 = coords[j]
            
            area += (lng1 * lat2 - lng2 * lat1)
        
        area = abs(area) / 2.0
        
        # 转换为平方公里（近似）
        lat_avg = sum(coord[1] for coord in coords) / n
        km_per_degree_lng = 111.32 * math.cos(math.radians(lat_avg))
        km_per_degree_lat = 110.574
        
        return area * km_per_degree_lng * km_per_degree_lat
    
    def calculate_polygon_centroid(self, polygon: Polygon) -> Point:
        """
        计算多边形的中心点
        
        Args:
            polygon: 多边形
            
        Returns:
            中心点
        """
        coords = polygon.coordinates
        n = len(coords)
        
        if n == 0:
            return Point(0.0, 0.0)
        
        avg_lng = sum(coord[0] for coord in coords) / n
        avg_lat = sum(coord[1] for coord in coords) / n
        
        return Point(avg_lng, avg_lat)
    
    def calculate_bounding_box(self, polygon: Polygon) -> Dict[str, float]:
        """
        计算多边形的边界框
        
        Args:
            polygon: 多边形
            
        Returns:
            边界框信息：{min_lng, max_lng, min_lat, max_lat}
        """
        coords = polygon.coordinates
        
        if not coords:
            return {'min_lng': 0, 'max_lng': 0, 'min_lat': 0, 'max_lat': 0}
        
        lngs = [coord[0] for coord in coords]
        lats = [coord[1] for coord in coords]
        
        return {
            'min_lng': min(lngs),
            'max_lng': max(lngs),
            'min_lat': min(lats),
            'max_lat': max(lats)
        }
    
    def buffer_point(self, point: Point, radius_km: float, num_points: int = 32) -> Polygon:
        """
        为点创建缓冲区（圆形区域）
        
        Args:
            point: 中心点
            radius_km: 缓冲半径，单位：公里
            num_points: 多边形顶点数量
            
        Returns:
            缓冲区多边形
        """
        coordinates = []
        
        km_per_degree_lng = 111.32 * math.cos(math.radians(point.lat))
        km_per_degree_lat = 110.574
        
        for i in range(num_points):
            angle = 2 * math.pi * i / num_points
            delta_lng = (radius_km * math.cos(angle)) / km_per_degree_lng
            delta_lat = (radius_km * math.sin(angle)) / km_per_degree_lat
            
            coordinates.append([
                point.lng + delta_lng,
                point.lat + delta_lat
            ])
        
        # 闭合多边形
        coordinates.append(coordinates[0])
        
        return Polygon(coordinates=coordinates)
    
    def analyze_spatial_relationship(self, point: Point, polygon: Polygon, 
                                      distance_threshold_km: float = 5.0) -> Dict[str, Any]:
        """
        综合分析点与多边形的空间关系
        
        Args:
            point: 点
            polygon: 多边形
            distance_threshold_km: 距离阈值，单位：公里
            
        Returns:
            空间关系分析结果
        """
        centroid = self.calculate_polygon_centroid(polygon)
        distance_to_centroid = self.calculate_haversine_distance(point, centroid)
        inside = self.point_in_polygon_ray_casting(point, polygon)
        area = self.calculate_polygon_area(polygon)
        bbox = self.calculate_bounding_box(polygon)
        
        risk_level = "低风险"
        if inside:
            risk_level = "高风险"
        elif distance_to_centroid < distance_threshold_km:
            risk_level = "中等风险"
        
        return {
            "point": point.to_list(),
            "inside_polygon": inside,
            "distance_to_centroid_km": round(distance_to_centroid, 2),
            "polygon_area_km2": round(area, 2),
            "polygon_centroid": centroid.to_list(),
            "bounding_box": bbox,
            "spatial_risk_level": risk_level,
            "analysis_timestamp": None
        }
    
    def analyze_multiple_points(self, points: List[Point], polygon: Polygon,
                                 distance_threshold_km: float = 5.0) -> List[Dict[str, Any]]:
        """
        批量分析多个点与多边形的空间关系
        
        Args:
            points: 点列表
            polygon: 多边形
            distance_threshold_km: 距离阈值
            
        Returns:
            分析结果列表
        """
        results = []
        for point in points:
            result = self.analyze_spatial_relationship(point, polygon, distance_threshold_km)
            results.append(result)
        return results


# 单例模式
_gis_spatial_instance = None


def get_gis_spatial_operators() -> GISSpatialOperators:
    """获取GIS空间算子分析工具单例"""
    global _gis_spatial_instance
    if _gis_spatial_instance is None:
        _gis_spatial_instance = GISSpatialOperators()
    return _gis_spatial_instance
