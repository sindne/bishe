"""
环境因子处理模块 - 处理天气、地形、人口密度等环境因子
"""
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from datetime import datetime


@dataclass
class WeatherData:
    """天气数据"""
    condition: str
    temperature: float
    humidity: float
    wind_speed: float
    wind_direction: str
    visibility: Optional[float] = None
    report_time: Optional[str] = None


@dataclass
class TerrainData:
    """地形数据"""
    elevation: float
    slope: float
    complexity: str
    land_cover: Optional[str] = None


@dataclass
class PopulationData:
    """人口数据"""
    density: float
    urban_level: str
    building_density: Optional[float] = None


class EnvironmentalFactorsProcessor:
    """环境因子处理工具"""
    
    def __init__(self):
        self.weather_risk_weights = {
            "晴天": 0.0,
            "多云": 0.1,
            "阴": 0.2,
            "小雨": 0.3,
            "中雨": 0.5,
            "大雨": 0.7,
            "暴雨": 0.9,
            "雷阵雨": 0.8,
            "雾": 0.6,
            "霾": 0.5,
            "雪": 0.6,
            "冻雨": 0.8
        }
        
        self.terrain_risk_weights = {
            "平坦": 0.1,
            "轻微起伏": 0.2,
            "中等起伏": 0.4,
            "复杂": 0.7,
            "非常复杂": 0.9
        }
        
        self.population_risk_weights = {
            "低密度": 0.1,
            "中低密度": 0.3,
            "中等密度": 0.5,
            "中高密度": 0.7,
            "高密度": 0.9
        }
    
    def process_weather_data(self, weather_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理天气数据并评估风险
        
        Args:
            weather_data: 原始天气数据
            
        Returns:
            处理后的天气风险评估
        """
        condition = weather_data.get("condition", "未知")
        temperature = weather_data.get("temperature", 0.0)
        humidity = weather_data.get("humidity", 0.0)
        wind_speed = weather_data.get("wind_speed", 0.0)
        
        if isinstance(temperature, str):
            temperature = float(temperature.replace("°C", ""))
        
        if isinstance(humidity, str):
            humidity = float(humidity.replace("%", ""))
        
        if isinstance(wind_speed, str):
            wind_speed = self._parse_wind_speed(wind_speed)
        
        weather_risk = self._calculate_weather_risk(condition, temperature, humidity, wind_speed)
        
        return {
            "condition": condition,
            "temperature_c": temperature,
            "humidity_pct": humidity,
            "wind_speed_ms": wind_speed,
            "risk_score": round(weather_risk, 3),
            "risk_level": self._score_to_level(weather_risk),
            "assessment": self._generate_weather_assessment(condition, weather_risk)
        }
    
    def _parse_wind_speed(self, wind_speed_str: str) -> float:
        """
        解析风速字符串
        
        Args:
            wind_speed_str: 风速字符串（如"≤3级"）
            
        Returns:
            风速，单位：米/秒
        """
        if "≤3" in wind_speed_str:
            return 3.4
        elif "3-4" in wind_speed_str or "4-5" in wind_speed_str:
            return 8.0
        elif "5-6" in wind_speed_str:
            return 13.9
        elif "6-7" in wind_speed_str:
            return 17.2
        elif ">7" in wind_speed_str or "≥8" in wind_speed_str:
            return 20.0
        else:
            try:
                level = float(wind_speed_str.replace("级", ""))
                if level <= 3:
                    return 3.4
                elif level <= 5:
                    return 8.0
                elif level <= 7:
                    return 13.9
                else:
                    return 20.0
            except:
                return 5.0
    
    def _calculate_weather_risk(self, condition: str, temperature: float, 
                                 humidity: float, wind_speed: float) -> float:
        """
        计算天气风险分数
        
        Args:
            condition: 天气状况
            temperature: 温度
            humidity: 湿度
            wind_speed: 风速
            
        Returns:
            风险分数（0-1）
        """
        base_risk = self.weather_risk_weights.get(condition, 0.3)
        
        temp_risk = 0.0
        if temperature < -10 or temperature > 35:
            temp_risk = 0.3
        elif temperature < 0 or temperature > 30:
            temp_risk = 0.15
        
        humidity_risk = 0.0
        if humidity > 90 or humidity < 20:
            humidity_risk = 0.2
        elif humidity > 80 or humidity < 30:
            humidity_risk = 0.1
        
        wind_risk = 0.0
        if wind_speed > 15:
            wind_risk = 0.4
        elif wind_speed > 10:
            wind_risk = 0.2
        elif wind_speed > 8:
            wind_risk = 0.1
        
        total_risk = (
            base_risk * 0.5 +
            temp_risk * 0.15 +
            humidity_risk * 0.15 +
            wind_risk * 0.2
        )
        
        return min(1.0, max(0.0, total_risk))
    
    def process_terrain_data(self, terrain_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理地形数据并评估风险
        
        Args:
            terrain_data: 原始地形数据
            
        Returns:
            处理后的地形风险评估
        """
        elevation = terrain_data.get("elevation", 0.0)
        complexity = terrain_data.get("complexity", "平坦")
        
        terrain_risk = self._calculate_terrain_risk(elevation, complexity)
        
        return {
            "elevation_m": elevation,
            "complexity": complexity,
            "risk_score": round(terrain_risk, 3),
            "risk_level": self._score_to_level(terrain_risk),
            "assessment": self._generate_terrain_assessment(complexity, terrain_risk)
        }
    
    def _calculate_terrain_risk(self, elevation: float, complexity: str) -> float:
        """
        计算地形风险分数
        
        Args:
            elevation: 海拔
            complexity: 地形复杂度
            
        Returns:
            风险分数（0-1）
        """
        base_risk = self.terrain_risk_weights.get(complexity, 0.3)
        
        elevation_risk = 0.0
        if elevation > 2000:
            elevation_risk = 0.3
        elif elevation > 1000:
            elevation_risk = 0.15
        
        total_risk = base_risk * 0.8 + elevation_risk * 0.2
        return min(1.0, max(0.0, total_risk))
    
    def process_population_data(self, population_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        处理人口数据并评估风险
        
        Args:
            population_data: 原始人口数据
            
        Returns:
            处理后的人口风险评估
        """
        density = population_data.get("density", 0.0)
        urban_level = population_data.get("urban_level", "低密度")
        
        population_risk = self._calculate_population_risk(density, urban_level)
        
        return {
            "density_people_km2": density,
            "urban_level": urban_level,
            "risk_score": round(population_risk, 3),
            "risk_level": self._score_to_level(population_risk),
            "assessment": self._generate_population_assessment(urban_level, population_risk)
        }
    
    def _calculate_population_risk(self, density: float, urban_level: str) -> float:
        """
        计算人口风险分数
        
        Args:
            density: 人口密度
            urban_level: 城市化水平
            
        Returns:
            风险分数（0-1）
        """
        base_risk = self.population_risk_weights.get(urban_level, 0.5)
        
        density_risk = 0.0
        if density > 10000:
            density_risk = 0.3
        elif density > 5000:
            density_risk = 0.15
        
        total_risk = base_risk * 0.8 + density_risk * 0.2
        return min(1.0, max(0.0, total_risk))
    
    def integrate_all_factors(self, weather_result: Dict[str, Any], 
                              terrain_result: Dict[str, Any],
                              population_result: Dict[str, Any],
                              weights: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
        """
        综合所有环境因子
        
        Args:
            weather_result: 天气评估结果
            terrain_result: 地形评估结果
            population_result: 人口评估结果
            weights: 各因子权重
            
        Returns:
            综合风险评估
        """
        if weights is None:
            weights = {
                "weather": 0.35,
                "terrain": 0.25,
                "population": 0.40
            }
        
        weather_score = weather_result.get("risk_score", 0.5)
        terrain_score = terrain_result.get("risk_score", 0.5)
        population_score = population_result.get("risk_score", 0.5)
        
        total_score = (
            weather_score * weights["weather"] +
            terrain_score * weights["terrain"] +
            population_score * weights["population"]
        )
        
        risk_level = self._score_to_level(total_score)
        
        return {
            "weather": weather_result,
            "terrain": terrain_result,
            "population": population_result,
            "weights": weights,
            "total_risk_score": round(total_score, 3),
            "overall_risk_level": risk_level,
            "integrated_assessment": self._generate_integrated_assessment(total_score, risk_level),
            "analysis_timestamp": datetime.now().isoformat()
        }
    
    def _score_to_level(self, score: float) -> str:
        """
        将分数转换为风险等级
        
        Args:
            score: 风险分数（0-1）
            
        Returns:
            风险等级
        """
        if score < 0.2:
            return "低风险"
        elif score < 0.4:
            return "较低风险"
        elif score < 0.6:
            return "中等风险"
        elif score < 0.8:
            return "较高风险"
        else:
            return "高风险"
    
    def _generate_weather_assessment(self, condition: str, risk: float) -> str:
        """生成天气评估说明"""
        if risk < 0.3:
            return f"当前天气为{condition}，气象条件良好，对飞行影响较小。"
        elif risk < 0.6:
            return f"当前天气为{condition}，气象条件一般，飞行时需注意观察。"
        else:
            return f"当前天气为{condition}，气象条件较差，建议谨慎飞行或取消飞行。"
    
    def _generate_terrain_assessment(self, complexity: str, risk: float) -> str:
        """生成地形评估说明"""
        if risk < 0.3:
            return f"地形{complexity}，地形条件良好，对飞行影响较小。"
        elif risk < 0.6:
            return f"地形{complexity}，地形条件一般，飞行时需注意高度控制。"
        else:
            return f"地形{complexity}，地形条件复杂，建议谨慎飞行。"
    
    def _generate_population_assessment(self, urban_level: str, risk: float) -> str:
        """生成人口评估说明"""
        if risk < 0.3:
            return f"区域为{urban_level}，人口暴露度较低，事故后果相对可控。"
        elif risk < 0.6:
            return f"区域为{urban_level}，人口暴露度中等，需注意飞行安全。"
        else:
            return f"区域为{urban_level}，人口暴露度较高，建议谨慎飞行或避开该区域。"
    
    def _generate_integrated_assessment(self, total_score: float, risk_level: str) -> str:
        """生成综合评估说明"""
        if total_score < 0.3:
            return f"综合风险等级为{risk_level}，综合环境条件良好，适合进行低空飞行活动。"
        elif total_score < 0.6:
            return f"综合风险等级为{risk_level}，综合环境条件一般，飞行时需保持警惕。"
        elif total_score < 0.8:
            return f"综合风险等级为{risk_level}，综合环境条件较差，建议谨慎飞行。"
        else:
            return f"综合风险等级为{risk_level}，综合环境条件很差，建议取消或推迟飞行活动。"


# 单例模式
_env_factors_instance = None


def get_environmental_factors_processor() -> EnvironmentalFactorsProcessor:
    """获取环境因子处理工具单例"""
    global _env_factors_instance
    if _env_factors_instance is None:
        _env_factors_instance = EnvironmentalFactorsProcessor()
    return _env_factors_instance
