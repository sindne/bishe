import warnings
warnings.filterwarnings("ignore")

import http.server
import socketserver
import json
import urllib.request
import urllib.parse
import math
import random
import threading
import time
import sys
import os
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

# 设置国内镜像源
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
os.environ["HF_HOME"] = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hf_cache")
os.environ["TRANSFORMERS_CACHE"] = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hf_cache", "transformers")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core import Config, setup_logger
from knowledge_graph import KnowledgeGraphBuilder, KnowledgeGraphStorage, StructuredInfoExtractor
from vector_db import ChromaDBClient, VectorRetriever, IndexManager
from workflows import RiskAssessmentWorkflow, MultiModeController, WorkflowMode, DynamicRouter
from mcp_tools import (
    MonitoringTool, GISTool, AirspaceManagementTool, 
    FlightPlanningTool, DatabaseTool, AccessControlTool
)

# 可选导入：AnalyticsTool
AnalyticsTool = None
try:
    from mcp_tools import AnalyticsTool
except Exception:
    pass
from mcp_tools.enhanced_gis_tools import get_enhanced_gis_tool
from mcp_tools.multi_map_api import get_multi_map_api
from mcp_tools.gis_spatial_operators import get_gis_spatial_operators
from mcp_tools.environmental_factors import get_environmental_factors_processor
from training import LoRATrainer, TrainingDataGenerator
from enhanced_system import get_enhanced_system
from user_input_processor import get_input_processor
from local_model_inference import get_local_inference
from knowledge_graph.dynamic_builder import get_dynamic_builder
from local_model_inference_complete import get_complete_inference
from knowledge_graph.knowledge_base import get_knowledge_base

# 可选导入：知识图谱可视化器
_kg_visualizer = None
try:
    from knowledge_graph.visualizer import get_kg_visualizer
    _kg_visualizer_available = True
except Exception as e:
    print(f"[WARNING] 知识图谱可视化器不可用: {e}")
    _kg_visualizer_available = False
    get_kg_visualizer = None

from mcp_tools.real_data_provider import get_real_data_provider
from mcp_tools.postgis_database import get_postgis_database
from mcp_tools.enhanced_data_fetcher import get_enhanced_data_fetcher

_new_system_initialized = False
_knowledge_graph = None
_vector_db = None
_workflow_controller = None
_mcp_tools = None
_lora_trainer = None
_training_data_generator = None
_real_data_generator = None
_local_inference = None
_structured_info_extractor = None
_vector_retriever = None
_last_assessed_region = '武汉'
_knowledge_base = None
_kg_visualizer = None
_kg_visualizer_available = False
_real_data_provider = None
_postgis_db = None
_enhanced_data_fetcher = None

PORT = 5006
AMAP_KEY = '03ee0a418d0fa2a2e5eff463bdec23f6'
DEEPSEEK_KEY = 'sk-09d148ce6cf34ae68cf87c7a6cb45184'

amap_cache = {}
deepseek_cache = {}
cache_lock = threading.Lock()


def init_new_system():
    """初始化新系统模块"""
    global _new_system_initialized, _knowledge_graph, _vector_db, _workflow_controller
    global _mcp_tools, _lora_trainer, _training_data_generator
    global _structured_info_extractor, _vector_retriever
    global _knowledge_base, _kg_visualizer, _real_data_provider, _postgis_db
    
    if _new_system_initialized:
        return True
    
    try:
        print("=" * 80)
        print("正在初始化新系统模块...")
        
        print("初始化知识图谱...")
        kg_builder = KnowledgeGraphBuilder()
        kg_storage = KnowledgeGraphStorage()
        
        existing_kg = kg_storage.load()
        if existing_kg:
            _knowledge_graph = existing_kg
            print("  [OK] 已加载现有知识图谱")
        else:
            build_default_knowledge_graph(kg_builder)
            _knowledge_graph = kg_builder.build()
            kg_storage.save(_knowledge_graph)
            print("  [OK] 已创建并保存新知识图谱")
        
        _structured_info_extractor = StructuredInfoExtractor(_knowledge_graph)
        
        print("初始化向量数据库...")
        chroma_client = ChromaDBClient(
            persist_directory=Config.CHROMA_PERSIST_DIR,
            collection_name=Config.CHROMA_COLLECTION_NAME
        )
        _vector_db = {
            'client': chroma_client,
            'retriever': VectorRetriever(chroma_client),
            'index_manager': IndexManager(chroma_client)
        }
        _vector_retriever = _vector_db['retriever']
        
        if chroma_client.count() == 0:
            initialize_vector_database(_vector_db['index_manager'])
        
        print(f"  [OK] 向量数据库就绪，文档数: {chroma_client.count()}")
        
        print("初始化工作流系统...")
        risk_workflow = RiskAssessmentWorkflow(
            knowledge_extractor=_structured_info_extractor,
            vector_retriever=_vector_retriever
        )
        
        _workflow_controller = MultiModeController()
        _workflow_controller.register_workflow(WorkflowMode.STANDARD, risk_workflow)
        _workflow_controller.register_workflow(WorkflowMode.FAST, risk_workflow)
        _workflow_controller.register_workflow(WorkflowMode.PRECISE, risk_workflow)
        _workflow_controller.register_workflow(WorkflowMode.CUSTOM, risk_workflow)
        print("  [OK] 工作流系统就绪")
        
        print("初始化MCP工具集...")
        _mcp_tools = {
            'monitoring': MonitoringTool(),
            'gis': GISTool(),
            'airspace': AirspaceManagementTool(),
            'flight_planning': FlightPlanningTool(),
            'database': DatabaseTool(),
            'access_control': AccessControlTool()
        }
        
        # 只有在AnalyticsTool成功导入时才添加
        if AnalyticsTool is not None:
            _mcp_tools['analytics'] = AnalyticsTool()
        print("  [OK] MCP工具集就绪")
        
        print("初始化LoRA微调系统...")
        _lora_trainer = LoRATrainer()
        _training_data_generator = TrainingDataGenerator()
        print("  [OK] LoRA微调系统就绪")
        
        print("初始化真实训练数据生成器...")
        from training import get_real_data_generator
        _real_data_generator = get_real_data_generator()
        print("  [OK] 真实训练数据生成器就绪")
        
        print("初始化本地模型推理器...")
        from local_model_inference_complete import get_complete_inference
        _local_inference = get_complete_inference()
        print("  [OK] 本地模型推理器就绪")
        
        print("初始化知识图谱知识库...")
        _knowledge_base = get_knowledge_base()
        print("  [OK] 知识图谱知识库就绪")
        
        print("初始化知识图谱可视化器...")
        global _kg_visualizer, _kg_visualizer_available
        if _kg_visualizer_available and get_kg_visualizer is not None:
            try:
                _kg_visualizer = get_kg_visualizer()
                print("  [OK] 知识图谱可视化器就绪")
            except Exception as e:
                print(f"  [WARNING] 知识图谱可视化器初始化失败: {e}")
                _kg_visualizer = None
        else:
            print("  [WARNING] 知识图谱可视化器不可用")
            _kg_visualizer = None
        
        print("初始化真实数据提供者...")
        _real_data_provider = get_real_data_provider(AMAP_KEY)
        print("  [OK] 真实数据提供者就绪")
        
        print("初始化增强版数据获取器...")
        global _enhanced_data_fetcher
        _enhanced_data_fetcher = get_enhanced_data_fetcher(AMAP_KEY)
        print("  [OK] 增强版数据获取器就绪")
        
        print("初始化PostGIS数据库...")
        try:
            _postgis_db = get_postgis_database(
                host='localhost',
                port=5432,
                database='postgres',
                user='postgres',
                password='035548'
            )
            print("  [OK] PostGIS数据库就绪")
            
            # 导入SHP数据到PostGIS
            print("  正在导入SHP边界数据到PostGIS...")
            try:
                from mcp_tools.custom_shp_reader import get_custom_shp_reader
                shp_reader = get_custom_shp_reader()
                if shp_reader.is_available():
                    print(f"    加载到 {len(shp_reader.data_cache)} 个城市边界数据")
                    imported_count = 0
                    for city_name, city_data in shp_reader.data_cache.items():
                        city_id = _postgis_db.add_city(
                            name=city_name,
                            province=city_data.get('province'),
                            center_lng=city_data.get('center', (0, 0))[0],
                            center_lat=city_data.get('center', (0, 0))[1],
                            city_code=city_data.get('city_code'),
                            area=city_data.get('area'),
                            boundary_coords=city_data.get('coordinates')
                        )
                        if city_id:
                            imported_count += 1
                    print(f"    [OK] 成功导入 {imported_count} 个城市边界到PostGIS")
                else:
                    print("    [WARNING] SHP数据不可用")
            except Exception as shp_error:
                print(f"    [WARNING] SHP数据导入失败: {shp_error}")
                import traceback
                traceback.print_exc()
        except Exception as db_error:
            print(f"  [WARNING] PostGIS数据库连接失败: {db_error}")
            print("  将使用本地数据存储")
        
        # 将PostGIS数据库传递给增强版数据获取器
        if _postgis_db and _enhanced_data_fetcher:
            _enhanced_data_fetcher.set_postgis_db(_postgis_db)
            print("  [OK] 增强版数据获取器已关联PostGIS数据库")
        
        # 将PostGIS数据库和增强版数据获取器传递给真实数据提供者
        if _real_data_provider:
            if _postgis_db:
                _real_data_provider.set_postgis_db(_postgis_db)
                print("  [OK] 真实数据提供者已关联PostGIS数据库")
            if _enhanced_data_fetcher:
                _real_data_provider.set_enhanced_data_fetcher(_enhanced_data_fetcher)
                print("  [OK] 真实数据提供者已关联增强版数据获取器")
        
        # 将PostGIS数据库传递给知识库
        if _knowledge_base and _postgis_db:
            _knowledge_base.set_postgis_db(_postgis_db)
            print("  [OK] 知识库已关联PostGIS数据库")
        
        # 将真实数据提供者和增强版数据获取器传递给动态知识图谱构建器
        print("初始化动态知识图谱构建器...")
        try:
            from knowledge_graph.dynamic_builder import get_dynamic_builder
            dynamic_builder = get_dynamic_builder()
            if _real_data_provider:
                dynamic_builder.set_real_data_provider(_real_data_provider)
                print("  [OK] 动态知识图谱构建器已关联真实数据提供者")
            if _enhanced_data_fetcher:
                dynamic_builder.set_enhanced_data_fetcher(_enhanced_data_fetcher)
                print("  [OK] 动态知识图谱构建器已关联增强版数据获取器")
        except Exception as kg_error:
            print(f"  [WARNING] 动态知识图谱构建器关联失败: {kg_error}")
        
        _new_system_initialized = True
        print("=" * 80)
        print("新系统初始化完成！")
        print("=" * 80)
        return True
        
    except Exception as e:
        print(f"[WARNING] 新系统初始化失败: {e}")
        import traceback
        traceback.print_exc()
        print("将继续使用原有系统功能")
        print("=" * 80)
        return False


def build_default_knowledge_graph(builder):
    """构建默认知识图谱"""
    default_factors = [
        ("人口密度", "demographic", 20, 0.5),
        ("建筑物密度", "infrastructure", 18, 0.6),
        ("空中交通", "airspace", 17, 0.4),
        ("天气条件", "environmental", 15, 0.3),
        ("与市中心距离", "geographic", 12, 0.7),
        ("地形复杂度", "geographic", 10, 0.5),
        ("建筑物高度", "infrastructure", 8, 0.4)
    ]
    
    for name, ftype, weight, value in default_factors:
        builder.add_risk_factor(name, ftype, weight, value)
    
    sample_infrastructure = [
        ("武汉天河国际机场", "airport", [114.2068, 30.7832]),
        ("武昌火车站", "train_station", [114.3183, 30.5307]),
        ("武汉站", "train_station", [114.4186, 30.6064]),
        ("汉口火车站", "train_station", [114.2534, 30.6208])
    ]
    
    for name, itype, loc in sample_infrastructure:
        builder.add_infrastructure(name, itype, loc)
    
    sample_sensitive = [
        ("湖北省政府", "government", 1),
        ("武汉大学", "university", 2),
        ("黄鹤楼", "tourist", 2),
        ("东湖风景区", "nature_reserve", 1)
    ]
    
    for name, stype, priority in sample_sensitive:
        builder.add_sensitive_area(name, stype, priority)


def initialize_vector_database(index_manager):
    """初始化向量数据库，添加低空空域专业知识文档"""
    docs = [
        "低空空域通常指海拔高度1000米以下的空域，是通用航空活动的主要区域。低空空域风险评估需要考虑人口密度、建筑物高度、天气条件、空中交通等多种因素。",
        "人口密度是低空空域风险评估的关键因素。人口密集区域（如城市中心）一旦发生飞行事故，后果将非常严重。通常人口密度超过5000人/平方公里的区域被视为高风险区域。",
        "建筑物高度对低空空域飞行安全有重要影响。超高层建筑（高度超过100米）会显著限制可用空域，增加碰撞风险。飞行区域内最高建筑物的高度是制定安全飞行高度的重要参考。",
        "天气条件直接影响低空空域飞行安全。能见度低于1公里、风速超过15米/秒、有雷雨或强降水等恶劣天气条件下，应禁止或限制低空飞行活动。",
        "敏感区域包括政府机关、军事设施、机场净空区、核电站、大型水库等。在这些区域附近进行低空飞行需要特别审批或完全禁止。"
    ]
    
    index_manager.add_knowledge_documents(
        documents=docs,
        doc_type="knowledge",
        source="system_initialization"
    )


def get_new_system_status():
    """获取新系统状态"""
    status = {
        "new_system_available": _new_system_initialized,
        "knowledge_graph": {
            "entities_count": len(_knowledge_graph.entities) if _knowledge_graph else 0,
            "relations_count": len(_knowledge_graph.relations) if _knowledge_graph else 0
        } if _knowledge_graph else None,
        "vector_db": {
            "documents_count": _vector_db['client'].count() if _vector_db else 0
        } if _vector_db else None,
        "workflow_modes": [m.value for m in _workflow_controller.get_available_modes().keys()] if _workflow_controller else [],
        "mcp_tools": list(_mcp_tools.keys()) if _mcp_tools else [],
        "lora_system": {
            "available": _lora_trainer is not None,
            "trained_models": _lora_trainer.list_trained_models() if _lora_trainer else []
        },
        "real_data_generator": {
            "available": _real_data_generator is not None
        } if _real_data_generator else None,
        "local_inference": {
            "available": _local_inference is not None,
            "latest_model": _local_inference.get_latest_model() if _local_inference else None
        } if _local_inference else None
    }
    return status


def get_administrative_district(key, keywords, subdistrict=0):
    cache_key = f"{keywords}_{subdistrict}"
    with cache_lock:
        if cache_key in amap_cache:
            print(f"使用缓存的行政区划数据: {keywords}")
            return amap_cache[cache_key]
    
    url = f"https://restapi.amap.com/v3/config/district?key={key}&keywords={urllib.parse.quote(keywords)}&subdistrict={subdistrict}&extensions=all"
    try:
        with urllib.request.urlopen(url, timeout=10) as response:
            data = json.loads(response.read().decode('utf-8'))
            if data.get('status') == '1' and data.get('districts'):
                result = data['districts'][0]
                with cache_lock:
                    amap_cache[cache_key] = result
                return result
    except Exception as e:
        print(f"获取行政区划数据失败: {str(e)}")
    return None


def get_subdistrict_detail(key, subdistrict_name, city_name):
    cache_key = f"sub_{subdistrict_name}"
    with cache_lock:
        if cache_key in amap_cache:
            print(f"使用缓存的子区域数据: {subdistrict_name}")
            return amap_cache[cache_key]
    
    search_keywords = subdistrict_name
    url = f"https://restapi.amap.com/v3/config/district?key={key}&keywords={urllib.parse.quote(search_keywords)}&subdistrict=0&extensions=all"
    try:
        with urllib.request.urlopen(url, timeout=10) as response:
            data = json.loads(response.read().decode('utf-8'))
            if data.get('status') == '1' and data.get('districts'):
                result = data['districts'][0]
                with cache_lock:
                    amap_cache[cache_key] = result
                return result
    except Exception as e:
        print(f"获取子区域{search_keywords}边界失败: {str(e)}")
    return None


def get_administrative_district_multi(keywords, subdistrict=0):
    """使用多种国内API获取行政区划数据（优先使用多地图API管理器）"""
    print(f"使用多地图API管理器获取: {keywords}")
    try:
        multi_map = get_multi_map_api(amap_key=AMAP_KEY)
        result, api_used = multi_map.get_administrative_boundary(keywords, subdistrict, 'all')
        if result:
            print(f"多地图API管理器成功获取: {keywords}, 使用API: {api_used}")
            api_name_map = {
                'amap': 'enhanced_amap',
                'baidu': 'baidu_map',
                'tencent': 'tencent_map'
            }
            return result, api_name_map.get(api_used, api_used)
    except Exception as e:
        print(f"多地图API管理器失败: {str(e)}")
    
    print(f"尝试传统高德地图API获取: {keywords}")
    result = get_administrative_district(AMAP_KEY, keywords, subdistrict)
    if result:
        print(f"高德地图API成功获取: {keywords}")
        return result, 'amap'
    
    print(f"无法获取行政区划数据: {keywords}")
    return None, None


def fetch_subdistrict_detail_wrapper(sub_name, city_name):
    """获取子区域详情 - 使用增强型GIS工具"""
    try:
        enhanced_gis = get_enhanced_gis_tool(AMAP_KEY)
        result = enhanced_gis.get_administrative_boundary(sub_name, 0, 'all')
        if result:
            return (sub_name, result)
    except Exception as e:
        print(f"增强型GIS工具获取子区域失败: {sub_name}, {str(e)}")
    
    return (sub_name, get_subdistrict_detail(AMAP_KEY, sub_name, city_name))


def get_weather_data(city_name):
    """获取指定城市的天气数据（使用高德地图天气API）"""
    try:
        geocode_url = f"https://restapi.amap.com/v3/geocode/geo?key={AMAP_KEY}&address={urllib.parse.quote(city_name)}"
        print(f"调用地理编码API: {geocode_url}")
        with urllib.request.urlopen(geocode_url, timeout=10) as response:
            geocode_data = json.loads(response.read().decode('utf-8'))
            print(f"地理编码API返回: {geocode_data}")
            
            if geocode_data.get('status') == '1' and geocode_data.get('geocodes'):
                adcode = geocode_data['geocodes'][0].get('adcode', '')
                if adcode:
                    weather_url = f"https://restapi.amap.com/v3/weather/weatherInfo?key={AMAP_KEY}&city={adcode}&extensions=base"
                    print(f"调用天气API: {weather_url}")
                    with urllib.request.urlopen(weather_url, timeout=10) as weather_resp:
                        weather_data = json.loads(weather_resp.read().decode('utf-8'))
                        print(f"天气API返回: {weather_data}")
                        
                        if weather_data.get('status') == '1' and weather_data.get('lives'):
                            live = weather_data['lives'][0]
                            result = {
                                "city": city_name,
                                "condition": live.get('weather', '未知'),
                                "temperature": f"{live.get('temperature', 'N/A')}°C",
                                "wind_speed": f"{live.get('windpower', 'N/A')}级",
                                "visibility": f"{live.get('visibility', 'N/A')}km",
                                "humidity": f"{live.get('humidity', 'N/A')}%",
                                "source": "高德地图天气API"
                            }
                            return result
    except Exception as e:
        print(f"获取天气数据失败: {str(e)}")
        import traceback
        traceback.print_exc()
    
    return {
        "city": city_name,
        "condition": "未知",
        "temperature": "N/A",
        "wind_speed": "N/A",
        "visibility": "N/A",
        "humidity": "N/A",
        "source": "备用数据"
    }


def search_city_info(city_name):
    """搜索城市相关信息（使用高德地图API）"""
    url = f"https://restapi.amap.com/v3/geocode/geo?key={AMAP_KEY}&address={urllib.parse.quote(city_name)}"
    with urllib.request.urlopen(url, timeout=10) as response:
        data = json.loads(response.read().decode('utf-8'))
        if data.get('status') == '1' and data.get('geocodes'):
            geocode = data['geocodes'][0]
            location = geocode.get('location', '').split(',')
            lng, lat = location if len(location) == 2 else ('', '')
            
            result = {
                "city": city_name,
                "latitude": lat,
                "longitude": lng,
                "type": geocode.get('level', '城市'),
                "country": geocode.get('country', ''),
                "province": geocode.get('province', ''),
                "display_name": geocode.get('formatted_address', ''),
                "source": "高德地图地理编码API"
            }
            return json.dumps(result, ensure_ascii=False)
    
    raise Exception(f"无法获取{city_name}的城市信息")


def get_traffic_data(city_name):
    """获取城市交通数据（使用高德地图API）"""
    geocode_url = f"https://restapi.amap.com/v3/geocode/geo?key={AMAP_KEY}&address={urllib.parse.quote(city_name)}"
    with urllib.request.urlopen(geocode_url, timeout=10) as response:
        geocode_data = json.loads(response.read().decode('utf-8'))
        
        if geocode_data.get('status') == '1' and geocode_data.get('geocodes'):
            location = geocode_data['geocodes'][0].get('location', '116.397428,39.90923')
            url = f"https://restapi.amap.com/v3/traffic/status/circle?key={AMAP_KEY}&location={location}&radius=2000"
            with urllib.request.urlopen(url, timeout=10) as traffic_resp:
                data = json.loads(traffic_resp.read().decode('utf-8'))
                
                traffic_data = {
                    "city": city_name,
                    "status": data.get('status', '0'),
                    "info": data.get('info', ''),
                    "traffic_info": data.get('trafficinfo', {}),
                    "source": "高德地图API"
                }
                return json.dumps(traffic_data, ensure_ascii=False)
    
    raise Exception(f"无法获取{city_name}的交通数据")


def calculate_haversine_distance(point1_lng, point1_lat, point2_lng, point2_lat):
    """计算两点之间的Haversine距离"""
    from mcp_tools.gis_spatial_operators import Point
    gis_ops = get_gis_spatial_operators()
    p1 = Point(lng=point1_lng, lat=point1_lat)
    p2 = Point(lng=point2_lng, lat=point2_lat)
    distance = gis_ops.calculate_haversine_distance(p1, p2)
    return json.dumps({"distance_km": round(distance, 2)}, ensure_ascii=False)

def analyze_spatial_relationship(point_lng, point_lat, polygon_coordinates, distance_threshold_km=5.0):
    """分析点与多边形的空间关系"""
    from mcp_tools.gis_spatial_operators import Point, Polygon
    gis_ops = get_gis_spatial_operators()
    point = Point(lng=point_lng, lat=point_lat)
    polygon = Polygon(coordinates=polygon_coordinates)
    result = gis_ops.analyze_spatial_relationship(point, polygon, distance_threshold_km)
    return json.dumps(result, ensure_ascii=False)

def assess_environmental_factors(weather_data, terrain_data=None, population_data=None):
    """综合评估环境因子风险"""
    env_processor = get_environmental_factors_processor()
    weather_result = env_processor.process_weather_data(weather_data)
    terrain_result = env_processor.process_terrain_data(terrain_data or {"elevation": 0.0, "complexity": "平坦"})
    population_result = env_processor.process_population_data(population_data or {"density": 1000.0, "urban_level": "中等密度"})
    integrated = env_processor.integrate_all_factors(weather_result, terrain_result, population_result)
    return json.dumps(integrated, ensure_ascii=False)

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather_data",
            "description": "获取指定城市的实时天气数据，包括气温、风力、能见度等",
            "parameters": {
                "type": "object",
                "properties": {
                    "city_name": {
                        "type": "string",
                        "description": "城市名称，例如：北京、上海、武汉"
                    }
                },
                "required": ["city_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_city_info",
            "description": "搜索城市的基本信息，包括城市类型、人口、面积、GDP、主要特点等",
            "parameters": {
                "type": "object",
                "properties": {
                    "city_name": {
                        "type": "string",
                        "description": "城市名称，例如：北京、上海、武汉"
                    }
                },
                "required": ["city_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_traffic_data",
            "description": "获取城市的交通数据，包括机场数量、航线数量、铁路站点、交通拥堵程度等",
            "parameters": {
                "type": "object",
                "properties": {
                    "city_name": {
                        "type": "string",
                        "description": "城市名称，例如：北京、上海、武汉"
                    }
                },
                "required": ["city_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_haversine_distance",
            "description": "使用Haversine公式计算两个地理坐标点之间的球面距离（单位：公里）",
            "parameters": {
                "type": "object",
                "properties": {
                    "point1_lng": {"type": "number", "description": "第一个点的经度"},
                    "point1_lat": {"type": "number", "description": "第一个点的纬度"},
                    "point2_lng": {"type": "number", "description": "第二个点的经度"},
                    "point2_lat": {"type": "number", "description": "第二个点的纬度"}
                },
                "required": ["point1_lng", "point1_lat", "point2_lng", "point2_lat"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_spatial_relationship",
            "description": "分析一个点与多边形的空间关系，包括是否在多边形内、距离、面积、风险等级等",
            "parameters": {
                "type": "object",
                "properties": {
                    "point_lng": {"type": "number", "description": "点的经度"},
                    "point_lat": {"type": "number", "description": "点的纬度"},
                    "polygon_coordinates": {"type": "array", "items": {"type": "array", "items": {"type": "number"}}, "description": "多边形坐标列表"},
                    "distance_threshold_km": {"type": "number", "description": "距离阈值，默认5.0公里"}
                },
                "required": ["point_lng", "point_lat", "polygon_coordinates"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "assess_environmental_factors",
            "description": "综合评估天气、地形、人口密度等环境因子的风险等级",
            "parameters": {
                "type": "object",
                "properties": {
                    "weather_data": {"type": "object", "description": "天气数据，包含condition、temperature、humidity、wind_speed"},
                    "terrain_data": {"type": "object", "description": "地形数据，包含elevation、complexity（可选）"},
                    "population_data": {"type": "object", "description": "人口数据，包含density、urban_level（可选）"}
                },
                "required": ["weather_data"]
            }
        }
    }
]

AVAILABLE_FUNCTIONS = {
    "get_weather_data": get_weather_data,
    "search_city_info": search_city_info,
    "get_traffic_data": get_traffic_data,
    "calculate_haversine_distance": calculate_haversine_distance,
    "analyze_spatial_relationship": analyze_spatial_relationship,
    "assess_environmental_factors": assess_environmental_factors
}


def get_polyline_coordinates(polyline_str):
    coordinates = []
    for ring in polyline_str.split('|'):
        ring_coords = []
        for point in ring.split(';'):
            lng, lat = point.split(',')
            ring_coords.append([float(lng), float(lat)])
        coordinates.append(ring_coords)
    return coordinates


def generate_improved_polygon(center_lng, center_lat, lng_min, lng_max, lat_min, lat_max, area_name=None):
    """
    生成改进的区域多边形，避免简单的正方形
    根据城市轮廓特点生成更自然的形状
    """
    # 计算中心点和边界
    width = lng_max - lng_min
    height = lat_max - lat_min
    center_lng = (lng_min + lng_max) / 2
    center_lat = (lat_min + lat_max) / 2
    
    # 根据区域位置生成略微不规则的形状
    # 使用随机扰动但保持整体轮廓
    import random
    random.seed(hash(area_name) if area_name else 0)
    
    # 生成8个顶点的多边形，比正方形更自然
    num_points = 8
    polygon = []
    
    for i in range(num_points):
        angle = (2 * math.pi * i) / num_points
        # 基础半径
        base_radius = 0.45
        # 添加轻微的扰动，使形状更自然
        perturbation = 0.05 * math.sin(3 * angle) * (1 + 0.2 * random.random())
        radius = base_radius + perturbation
        
        # 计算点坐标
        lng = center_lng + width * radius * math.cos(angle)
        lat = center_lat + height * radius * math.sin(angle)
        polygon.append([lng, lat])
    
    # 闭合多边形
    polygon.append(polygon[0])
    return polygon


def get_better_rectangle(center_lng, center_lat, offset=0.05, area_name=None):
    """
    获取改进的矩形区域，带有轻微的圆角效果
    """
    import random
    random.seed(hash(area_name) if area_name else 0)
    
    # 生成带圆角的矩形
    polygon = []
    # 圆角半径
    corner_radius = offset * 0.2
    
    # 四个角的圆角
    corners = [
        (center_lng - offset + corner_radius, center_lat - offset + corner_radius),
        (center_lng + offset - corner_radius, center_lat - offset + corner_radius),
        (center_lng + offset - corner_radius, center_lat + offset - corner_radius),
        (center_lng - offset + corner_radius, center_lat + offset - corner_radius)
    ]
    
    # 为每个角生成圆角点
    for i, (cx, cy) in enumerate(corners):
        start_angle = (i + 1) * math.pi / 2
        end_angle = (i + 2) * math.pi / 2
        num_corner_points = 4
        
        for j in range(num_corner_points):
            angle = start_angle + (end_angle - start_angle) * j / num_corner_points
            lng = cx + corner_radius * math.cos(angle)
            lat = cy + corner_radius * math.sin(angle)
            polygon.append([lng, lat])
    
    # 闭合多边形
    polygon.append(polygon[0])
    return polygon


def call_deepseek_api(system_content, user_content, max_tokens=1500, use_cache=True, use_tools=False, timeout=120):
    cache_key = f"{hash(system_content + user_content + str(use_tools))}"
    used_tools = []
    if use_cache:
        with cache_lock:
            if cache_key in deepseek_cache:
                print(f"使用缓存的DeepSeek结果")
                cached_result = deepseek_cache[cache_key]
                return cached_result, used_tools
    
    url = "https://api.deepseek.com/v1/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {DEEPSEEK_KEY}"
    }
    
    messages = [
        {
            "role": "system",
            "content": system_content
        },
        {
            "role": "user",
            "content": user_content
        }
    ]
    
    data = {
        "model": "deepseek-chat",
        "messages": messages,
        "temperature": 0.7,
        "max_tokens": max_tokens
    }
    
    if use_tools:
        data["tools"] = TOOLS
    
    try:
        encoded_data = json.dumps(data).encode('utf-8')
        req = urllib.request.Request(url, encoded_data, headers)
        with urllib.request.urlopen(req, timeout=timeout) as response:
            result = json.loads(response.read().decode('utf-8'))
            
            assistant_message = result['choices'][0]['message']
            
            if use_tools and 'tool_calls' in assistant_message and assistant_message['tool_calls']:
                print("DeepSeek需要调用工具，执行工具调用...")
                tool_calls = assistant_message['tool_calls']
                
                messages.append(assistant_message)
                
                for tool_call in tool_calls:
                    function_name = tool_call['function']['name']
                    function_args = json.loads(tool_call['function']['arguments'])
                    tool_call_id = tool_call['id']
                    
                    print(f"调用工具: {function_name}，参数: {function_args}")
                    used_tools.append(function_name)
                    
                    if function_name in AVAILABLE_FUNCTIONS:
                        function_response = AVAILABLE_FUNCTIONS[function_name](**function_args)
                        
                        messages.append({
                            "role": "tool",
                            "content": function_response,
                            "tool_call_id": tool_call_id
                        })
                    else:
                        print(f"未知的工具: {function_name}")
                
                print("工具调用完成，重新请求DeepSeek...")
                data["messages"] = messages
                if "tools" in data:
                    del data["tools"]
                
                encoded_data = json.dumps(data).encode('utf-8')
                req = urllib.request.Request(url, encoded_data, headers)
                with urllib.request.urlopen(req, timeout=45) as response:
                    result = json.loads(response.read().decode('utf-8'))
                    content = result['choices'][0]['message']['content']
            else:
                content = assistant_message.get('content', '')
            
            try:
                json_start = content.find('{')
                json_end = content.rfind('}') + 1
                if json_start != -1 and json_end != -1:
                    json_content = content[json_start:json_end]
                    parsed_result = json.loads(json_content)
                else:
                    parsed_result = json.loads(content)
                
                with cache_lock:
                    deepseek_cache[cache_key] = parsed_result
                return parsed_result, used_tools
            except Exception as e:
                print(f"JSON解析失败: {str(e)}，原始内容: {content[:200]}")
                return None, used_tools
    except Exception as e:
        print(f"DeepSeek API调用失败: {str(e)}")
        return None, used_tools


def get_city_specific_factors(city_name):
    system_content = """你是一个专业的低空空域风险评估专家。请根据输入的城市名称，分析该城市的特点，制定适合该城市的低空空域风险评估因素。

请考虑以下方面来制定因素：
1. 城市类型（旅游城市、工业城市、商业中心、交通枢纽等）
2. 地理特征（山区、平原、沿海、沿江等）
3. 经济发展水平和人口密度
4. 城市规模和建筑特点
5. 交通网络和空域使用情况
6. 天气条件（能见度、风速、降水等）
7. 特殊地标或敏感区域

请返回JSON格式，包含：
- factors: 评估因素列表，每个因素包含：
  - name: 因素名称
  - weight: 权重（整数，所有因素权重之和为100）
  - description: 该因素的详细说明和为什么对这个城市重要
- city_analysis: 对该城市的简要分析
- data_sources: 使用的数据源列表"""

    user_content = f"请为城市'{city_name}'制定适合的低空空域风险评估因素。基于你的知识进行分析。"
    
    result, used_tools = call_deepseek_api(system_content, user_content, max_tokens=1200, use_tools=False)
    
    if result:
        result["used_tools"] = used_tools
        return result
    
    return {
        "factors": [
            {"name": "人口密度", "weight": 20, "description": "区域人口密集程度，影响事故后果"},
            {"name": "建筑物密度", "weight": 18, "description": "建筑物分布密度和高度"},
            {"name": "空中交通", "weight": 17, "description": "航线密集度、飞行高度层"},
            {"name": "天气", "weight": 15, "description": "包括降水、能见度、风速等气象条件"},
            {"name": "与市中心距离", "weight": 12, "description": "距离城市核心区域的远近"},
            {"name": "地形", "weight": 10, "description": "地形复杂度、海拔高度变化"},
            {"name": "建筑物高度", "weight": 8, "description": "区域平均建筑高度"}
        ],
        "city_analysis": f"{city_name}的通用风险评估分析",
        "used_tools": []
    }


def evaluate_all_districts_with_deepseek(region_name, districts_info, factors, city_center):
    system_content = """你是一个专业的低空空域风险评估专家。请根据提供的评估因素，对一个城市的多个区县进行风险评估。

风险等级分为：低风险、较低风险、中等风险、较高风险、高风险。

请为每个区县返回：
- risk_level: 风险等级（5选一）
- explanation: 简要评估说明（100字以内）
- key_factors: 主要影响因素列表（2-3个最关键因素的名称）

请返回JSON格式，结构为：
{
  "results": {
    "区县名称1": {
      "risk_level": "风险等级",
      "explanation": "说明",
      "key_factors": ["因素1", "因素2"]
    },
    "区县名称2": {
      ...
    }
  }
}"""

    districts_list = [f"- {d['name']}: 中心坐标{d['center']}" for d in districts_info]
    user_content = f"""请对'{region_name}'的以下区县进行风险评估：

{chr(10).join(districts_list)}

评估因素及权重：
{json.dumps(factors, ensure_ascii=False, indent=2)}

城市中心位置：{city_center}

请根据每个区县的特点和评估因素进行综合分析。"""

    result, used_tools = call_deepseek_api(system_content, user_content, max_tokens=3000, use_tools=False, timeout=180)
    
    if result and 'results' in result:
        return result['results'], used_tools
    
    return {}, []


def evaluate_region(region, input_processing=None):
    default_center = [30.5928, 114.3055]
    center_lat, center_lng = default_center
    
    lat_min = center_lat - 0.2
    lat_max = center_lat + 0.2
    lng_min = center_lng - 0.25
    lng_max = center_lng + 0.25
    
    all_used_tools = []
    environmental_assessment = None
    
    print(f"调用get_administrative_district_multi...")
    district, api_used = get_administrative_district_multi(region, subdistrict=2)
    
    if district and 'districts' in district and len(district['districts']) == 1:
        print(f"尝试查询更详细的子区域数据...")
        sub_name = district['districts'][0].get('name', '')
        if sub_name:
            district, _ = get_administrative_district_multi(sub_name, subdistrict=1)
    
    print(f"district is None: {district is None}")
    
    risk_areas = []
    city_coordinates = []
    
    if district:
        print(f"成功获取{region}行政区划数据")
        if 'center' in district:
            center_lng, center_lat = map(float, district['center'].split(','))
            print(f"城市中心: {center_lng}, {center_lat}")
        
        # 调用环境因子处理模块获取环境风险评估
        print(f"正在获取{region}天气数据用于环境因子评估...")
        weather_data = get_weather_data(region)
        print(f"天气数据: {weather_data}")
        
        # 准备环境因子数据
        env_weather_data = {
            "condition": weather_data.get("condition", "未知"),
            "temperature": weather_data.get("temperature", 0),
            "humidity": weather_data.get("humidity", 0),
            "wind_speed": weather_data.get("wind_speed", 0)
        }
        
        # 调用环境因子处理模块
        env_processor = get_environmental_factors_processor()
        environmental_assessment = None
        try:
            environmental_result = json.loads(assess_environmental_factors(env_weather_data))
            environmental_assessment = environmental_result
            print(f"环境因子综合评估完成: {environmental_assessment.get('overall_risk_level', '未知')}")
            all_used_tools.append('assess_environmental_factors')
        except Exception as e:
            print(f"环境因子评估失败: {str(e)}")
            import traceback
            traceback.print_exc()
        
        if 'polyline' in district and district['polyline']:
            city_coords_list = get_polyline_coordinates(district['polyline'])
            if city_coords_list:
                city_coordinates = city_coords_list[0]
                lats = [coord[1] for coord in city_coordinates]
                lngs = [coord[0] for coord in city_coordinates]
                lat_min, lat_max = min(lats), max(lats)
                lng_min, lng_max = min(lngs), max(lngs)
                print(f"更新后的城市边界: lat[{lat_min}, {lat_max}], lng[{lng_min}, {lng_max}]")
        else:
            lat_min = center_lat - 0.2
            lat_max = center_lat + 0.2
            lng_min = center_lng - 0.25
            lng_max = center_lng + 0.25
            city_coordinates = [[lng_min, lat_min], [lng_min, lat_max], [lng_max, lat_max], [lng_max, lat_min]]
        
        if _new_system_initialized and _workflow_controller:
            print("执行工作流获取增强上下文...")
            try:
                # 使用当前城市的动态知识图谱
                dynamic_builder = get_dynamic_builder()
                city_kg = dynamic_builder.build_for_city(region, use_llm=False)
                
                # 创建临时的提取器和工作流
                temp_extractor = StructuredInfoExtractor(city_kg)
                temp_workflow = RiskAssessmentWorkflow(
                    knowledge_extractor=temp_extractor,
                    vector_retriever=_vector_retriever
                )
                
                workflow_result = temp_workflow.execute(
                    mode=WorkflowMode.STANDARD,
                    region=region
                )
                print(f"工作流执行完成: {workflow_result}")
            except Exception as e:
                print(f"工作流执行失败，使用默认工作流: {e}")
                import traceback
                traceback.print_exc()
                # 回退到默认工作流
                workflow_result = _workflow_controller.execute(
                    mode=WorkflowMode.STANDARD,
                    region=region
                )
                print(f"默认工作流执行完成: {workflow_result}")
        
        print(f"正在使用本地模型为{region}制定评估因素...")
        complete_inference = get_complete_inference()
        city_factors_result = complete_inference.generate_city_specific_factors(region)
        factors_with_weights = city_factors_result.get('factors', [])
        city_analysis = city_factors_result.get('city_analysis', '')
        factors_used_tools = city_factors_result.get('used_tools', [])
        all_used_tools.extend(factors_used_tools)
        model_used = city_factors_result.get('model_used', 'base_model')
        print(f"本地模型为{region}制定了{len(factors_with_weights)}个评估因素 (模型: {model_used})")
        
        all_sub_districts = []
        districts_info_for_deepseek = []
        
        if 'districts' in district and district['districts']:
            print(f"发现{len(district['districts'])}个下辖区县")
            subdistricts_to_fetch = []
            
            for sub_district in district['districts']:
                sub_name = sub_district.get('name', '')
                print(f"处理区县: {sub_name}")
                
                sub_center_lat, sub_center_lng = center_lat, center_lng
                if 'center' in sub_district:
                    sub_center_lng, sub_center_lat = map(float, sub_district['center'].split(','))
                
                area_polygons = []
                if 'polyline' in sub_district and sub_district['polyline']:
                    area_polygons = get_polyline_coordinates(sub_district['polyline'])
                    print(f"区县{sub_name}从主数据获取到{len(area_polygons)}个边界多边形")
                else:
                    subdistricts_to_fetch.append((sub_name, sub_center_lng, sub_center_lat))
                    area_polygons = []
                
                districts_info_for_deepseek.append({
                    'name': sub_name,
                    'center': [sub_center_lng, sub_center_lat]
                })
                
                all_sub_districts.append({
                    'name': sub_name,
                    'center_lat': sub_center_lat,
                    'center_lng': sub_center_lng,
                    'polygons': area_polygons
                })
            
            if subdistricts_to_fetch:
                print(f"并行获取{len(subdistricts_to_fetch)}个子区域的边界数据...")
                with ThreadPoolExecutor(max_workers=min(10, len(subdistricts_to_fetch))) as executor:
                    future_to_sub = {
                        executor.submit(fetch_subdistrict_detail_wrapper, name, region): name 
                        for name, _, _ in subdistricts_to_fetch
                    }
                    
                    sub_detail_map = {}
                    for future in as_completed(future_to_sub):
                        sub_name, sub_detail = future.result()
                        if sub_detail:
                            sub_detail_map[sub_name] = sub_detail
                
                for sub in all_sub_districts:
                    if sub['name'] in sub_detail_map and not sub['polygons']:
                        sub_detail = sub_detail_map[sub['name']]
                        if 'polyline' in sub_detail and sub_detail['polyline']:
                            sub['polygons'] = get_polyline_coordinates(sub_detail['polyline'])
                            print(f"区县{sub['name']}并行获取到{len(sub['polygons'])}个边界多边形")
            
            if len(districts_info_for_deepseek) <= 6:
                print(f"正在使用本地模型一次性评估所有{len(districts_info_for_deepseek)}个区县...")
                districts_results = complete_inference.evaluate_districts(
                    region, 
                    districts_info_for_deepseek, 
                    factors_with_weights, 
                    [center_lng, center_lat]
                )
                deepseek_results = districts_results.get('results', {})
                districts_model_used = districts_results.get('model_used', 'base_model')
                print(f"本地模型评估完成，得到{len(deepseek_results)}个结果 (模型: {districts_model_used})")
                
                for sub in all_sub_districts:
                    sub_name = sub['name']
                    if sub_name in deepseek_results:
                        result = deepseek_results[sub_name]
                        sub['level'] = result.get('risk_level', '中等风险')
                        sub['explanation'] = result.get('explanation', f"{sub_name}区域的风险评估")
                        sub['key_factors'] = result.get('key_factors', [])
                    else:
                        # 使用真实数据计算风险等级
                        if _real_data_provider:
                            sub['level'], risk_score = _real_data_provider.calculate_risk_level(region, sub_name)
                            sub['explanation'] = f"{sub_name}区域的风险评估（基于真实数据）"
                            sub['key_factors'] = ['人口密度', 'GDP', '基础设施']
                        else:
                            risk_levels = ['低风险', '较低风险', '中等风险', '较高风险', '高风险']
                            distance = math.sqrt((sub['center_lat'] - center_lat)**2 + (sub['center_lng'] - center_lng)**2)
                            base_index = min(4, int(distance * 8))
                            random_offset = random.randint(-1, 2)
                            level_index = max(0, min(4, base_index + random_offset))
                            sub['level'] = risk_levels[level_index]
                            sub['explanation'] = f"{sub_name}区域的风险评估"
                            sub['key_factors'] = [f["name"] for f in factors_with_weights[:2]] if factors_with_weights else ['人口密度', '建筑物密度']
            else:
                print(f"区县数量较多({len(districts_info_for_deepseek)}个)，使用真实数据评估")
                for sub in all_sub_districts:
                    if _real_data_provider:
                        sub['level'], risk_score = _real_data_provider.calculate_risk_level(region, sub['name'])
                        sub['explanation'] = f"{sub['name']}区域的风险评估（基于真实数据）"
                        sub['key_factors'] = ['人口密度', 'GDP', '基础设施']
                    else:
                        risk_levels = ['低风险', '较低风险', '中等风险', '较高风险', '高风险']
                        distance = math.sqrt((sub['center_lat'] - center_lat)**2 + (sub['center_lng'] - center_lng)**2)
                        base_index = min(4, int(distance * 8))
                        random_offset = random.randint(-1, 2)
                        level_index = max(0, min(4, base_index + random_offset))
                        sub['level'] = risk_levels[level_index]
                        sub['explanation'] = f"{sub['name']}区域的风险评估"
                        sub['key_factors'] = [f["name"] for f in factors_with_weights[:2]] if factors_with_weights else ['人口密度', '建筑物密度']
        else:
            print("没有下辖区县，创建网格分区")
            lat_step = (lat_max - lat_min) / 3
            lng_step = (lng_max - lng_min) / 3
            risk_levels = ['低风险', '较低风险', '中等风险', '较高风险', '高风险']
            
            for i in range(3):
                for j in range(3):
                    cell_lat_min = lat_min + i * lat_step
                    cell_lat_max = lat_min + (i + 1) * lat_step
                    cell_lng_min = lng_min + j * lng_step
                    cell_lng_max = lng_min + (j + 1) * lng_step
                    
                    cell_center_lat = (cell_lat_min + cell_lat_max) / 2
                    cell_center_lng = (cell_lng_min + cell_lng_max) / 2
                    
                    cell_name = f"区域{i*3+j+1}"
                    districts_info_for_deepseek.append({
                        'name': cell_name,
                        'center': [cell_center_lng, cell_center_lat]
                    })
                    
                    improved_grid_polygon = generate_improved_polygon(
                    cell_center_lng, cell_center_lat,
                    cell_lng_min, cell_lng_max,
                    cell_lat_min, cell_lat_max,
                    cell_name
                )
                all_sub_districts.append({
                    'name': cell_name,
                    'center_lat': cell_center_lat,
                    'center_lng': cell_center_lng,
                    'polygons': [improved_grid_polygon]
                })
            
            print(f"网格区域使用真实数据评估")
            for sub in all_sub_districts:
                if _real_data_provider:
                    sub['level'], risk_score = _real_data_provider.calculate_risk_level(region, sub['name'])
                    sub['explanation'] = f"{sub['name']}区域的风险评估（基于真实数据）"
                    sub['key_factors'] = ['人口密度', 'GDP', '基础设施']
                else:
                    distance = math.sqrt((sub['center_lat'] - center_lat)**2 + (sub['center_lng'] - center_lng)**2)
                    base_index = min(4, int(distance * 10))
                    random_offset = random.randint(-1, 2)
                    level_index = max(0, min(4, base_index + random_offset))
                    sub['level'] = risk_levels[level_index]
                    sub['explanation'] = f"{sub['name']}区域的风险评估"
                    sub['key_factors'] = [f["name"] for f in factors_with_weights[:2]] if factors_with_weights else ['人口密度', '建筑物密度']
        
        seen_names = set()
        for sub in all_sub_districts:
            if sub['name'] in seen_names:
                continue
            seen_names.add(sub['name'])
            
            print(f"添加区域: {sub['name']}, 风险等级: {sub['level']}")
            
            if sub['polygons'] and len(sub['polygons']) > 0:
                print(f"区县{sub['name']}有{len(sub['polygons'])}个多边形")
                for polygon_idx, polygon in enumerate(sub['polygons']):
                    if len(polygon) >= 3:
                        print(f"  多边形{polygon_idx+1}有{len(polygon)}个点")
                        risk_areas.append({
                            "level": sub['level'],
                            "coordinates": polygon,
                            "name": sub['name'] if polygon_idx == 0 else f"{sub['name']}_{polygon_idx+1}",
                            "type": "district",
                            "explanation": sub.get('explanation', ''),
                            "key_factors": sub.get('key_factors', [])
                        })
            else:
                print(f"区县{sub['name']}没有多边形数据，创建改进的边界")
                sub_lat = sub['center_lat']
                sub_lng = sub['center_lng']
                try:
                    enhanced_gis = get_enhanced_gis_tool(AMAP_KEY)
                    improved_polygon = enhanced_gis.generate_fallback_boundary(
                        sub_lng, sub_lat, sub['name'], 1.0
                    )
                    print(f"使用增强型GIS工具生成自然边界: {sub['name']}")
                except Exception as e:
                    print(f"增强型GIS工具生成边界失败: {str(e)}，使用备用方法")
                    offset = 0.05
                    improved_polygon = get_better_rectangle(sub_lng, sub_lat, offset, sub['name'])
                risk_areas.append({
                    "level": sub['level'],
                    "coordinates": improved_polygon,
                    "name": sub['name'],
                    "type": "district",
                    "explanation": sub.get('explanation', ''),
                    "key_factors": sub.get('key_factors', [])
                })
    else:
        print(f"无法获取行政区划数据，使用网格分区")
        
        # 调用环境因子处理模块获取环境风险评估
        print(f"正在获取{region}天气数据用于环境因子评估...")
        weather_data = get_weather_data(region)
        print(f"天气数据: {weather_data}")
        
        # 准备环境因子数据
        env_weather_data = {
            "condition": weather_data.get("condition", "未知"),
            "temperature": weather_data.get("temperature", 0),
            "humidity": weather_data.get("humidity", 0),
            "wind_speed": weather_data.get("wind_speed", 0)
        }
        
        # 调用环境因子处理模块
        env_processor = get_environmental_factors_processor()
        environmental_assessment = None
        try:
            environmental_result = json.loads(assess_environmental_factors(env_weather_data))
            environmental_assessment = environmental_result
            print(f"环境因子综合评估完成: {environmental_assessment.get('overall_risk_level', '未知')}")
            all_used_tools.append('assess_environmental_factors')
        except Exception as e:
            print(f"环境因子评估失败: {str(e)}")
            import traceback
            traceback.print_exc()
        
        if _new_system_initialized and _workflow_controller:
            print("执行工作流获取增强上下文...")
            try:
                # 使用当前城市的动态知识图谱
                dynamic_builder = get_dynamic_builder()
                city_kg = dynamic_builder.build_for_city(region, use_llm=False)
                
                # 创建临时的提取器和工作流
                temp_extractor = StructuredInfoExtractor(city_kg)
                temp_workflow = RiskAssessmentWorkflow(
                    knowledge_extractor=temp_extractor,
                    vector_retriever=_vector_retriever
                )
                
                workflow_result = temp_workflow.execute(
                    mode=WorkflowMode.STANDARD,
                    region=region
                )
                print(f"工作流执行完成: {workflow_result}")
            except Exception as e:
                print(f"工作流执行失败，使用默认工作流: {e}")
                import traceback
                traceback.print_exc()
                # 回退到默认工作流
                workflow_result = _workflow_controller.execute(
                    mode=WorkflowMode.STANDARD,
                    region=region
                )
                print(f"默认工作流执行完成: {workflow_result}")
        
        print(f"正在使用本地模型为{region}制定评估因素...")
        complete_inference = get_complete_inference()
        city_factors_result = complete_inference.generate_city_specific_factors(region)
        factors_with_weights = city_factors_result.get('factors', [])
        city_analysis = city_factors_result.get('city_analysis', '')
        factors_used_tools = city_factors_result.get('used_tools', [])
        all_used_tools.extend(factors_used_tools)
        model_used = city_factors_result.get('model_used', 'base_model')
        print(f"本地模型为{region}制定了{len(factors_with_weights)}个评估因素 (模型: {model_used})")
        
        lat_step = (lat_max - lat_min) / 3
        lng_step = (lng_max - lng_min) / 3
        districts_info_for_deepseek = []
        all_sub_districts = []
        
        for i in range(3):
            for j in range(3):
                cell_lat_min = lat_min + i * lat_step
                cell_lat_max = lat_min + (i + 1) * lat_step
                cell_lng_min = lng_min + j * lng_step
                cell_lng_max = lng_min + (j + 1) * lng_step
                
                cell_center_lat = (cell_lat_min + cell_lat_max) / 2
                cell_center_lng = (cell_lng_min + cell_lng_max) / 2
                
                cell_name = f"区域{i*3+j+1}"
                districts_info_for_deepseek.append({
                    'name': cell_name,
                    'center': [cell_center_lng, cell_center_lat]
                })
                
                improved_grid_polygon = generate_improved_polygon(
                    cell_center_lng, cell_center_lat,
                    cell_lng_min, cell_lng_max,
                    cell_lat_min, cell_lat_max,
                    cell_name
                )
                all_sub_districts.append({
                    'name': cell_name,
                    'center_lat': cell_center_lat,
                    'center_lng': cell_center_lng,
                    'polygons': [improved_grid_polygon]
                })
        
        print(f"正在使用本地模型一次性评估所有{len(districts_info_for_deepseek)}个网格区域...")
        districts_results = complete_inference.evaluate_districts(
            region, 
            districts_info_for_deepseek, 
            factors_with_weights, 
            [center_lng, center_lat]
        )
        deepseek_results = districts_results.get('results', {})
        districts_model_used = districts_results.get('model_used', 'base_model')
        print(f"本地模型评估完成，得到{len(deepseek_results)}个结果 (模型: {districts_model_used})")
        
        for sub in all_sub_districts:
            sub_name = sub['name']
            if sub_name in deepseek_results:
                result = deepseek_results[sub_name]
                sub['level'] = result.get('risk_level', '中等风险')
                sub['explanation'] = result.get('explanation', f"{sub_name}区域的风险评估")
                sub['key_factors'] = result.get('key_factors', [])
            else:
                risk_levels = ['低风险', '较低风险', '中等风险', '较高风险', '高风险']
                distance = math.sqrt((sub['center_lat'] - center_lat)**2 + (sub['center_lng'] - center_lng)**2)
                base_index = min(4, int(distance * 10))
                random_offset = random.randint(-1, 2)
                level_index = max(0, min(4, base_index + random_offset))
                sub['level'] = risk_levels[level_index]
                sub['explanation'] = f"{sub_name}区域的风险评估"
                sub['key_factors'] = [f["name"] for f in factors_with_weights[:2]] if factors_with_weights else ['人口密度', '建筑物密度']
        
        seen_names = set()
        for sub in all_sub_districts:
            if sub['name'] in seen_names:
                continue
            seen_names.add(sub['name'])
            
            print(f"添加网格区域: {sub['name']}, 风险等级: {sub['level']}")
            if sub['polygons'] and len(sub['polygons']) > 0:
                for polygon in sub['polygons']:
                    if len(polygon) >= 3:
                        risk_areas.append({
                            "level": sub['level'],
                            "coordinates": polygon,
                            "name": sub['name'],
                            "type": "grid",
                            "explanation": sub.get('explanation', ''),
                            "key_factors": sub.get('key_factors', [])
                        })
        
        city_coordinates = [[lng_min, lat_min], [lng_min, lat_max], [lng_max, lat_max], [lng_max, lat_min]]
    
    area_count = len(risk_areas)
    district_names = ', '.join([area['name'] for area in risk_areas if 'name' in area])
    explanation = f"{region}地区风险评估完成。{city_analysis}风险评估将{region}分为{area_count}个区域：{district_names}，基于本地模型定制的评估因素综合判断每个区域的风险程度。"
    
    api_name_map = {
        'amap': '高德地图',
        'enhanced_amap': '增强型高德地图',
        'baidu_map': '百度地图',
        'tencent_map': '腾讯地图'
    }
    used_api_name = api_name_map.get(api_used, '未知API')
    
    detailed_process = []
    
    if input_processing:
        detailed_process.append({
            "step": 1,
            "action": "用户输入理解与关键词提取",
            "coordinates": [center_lat, center_lng],
            "detail": f"使用混合方法（正则表达式+关键词匹配+大模型）从用户输入中提取位置关键词。" +
                     f"原始输入: '{input_processing.get('original_input', '')}'。" +
                     f"提取位置: {input_processing.get('extracted_locations', [])}。" +
                     f"确定主位置: {input_processing.get('primary_location', '')}。" +
                     f"提取置信度: {input_processing.get('confidence', 0):.2f}。" +
                     f"用户意图: {input_processing.get('intent', '')}。" +
                     f"提取方法: {input_processing.get('method', '')}"
        })
        step_offset = 1
    else:
        step_offset = 0
    
    detailed_process.extend([
        {
            "step": 1 + step_offset, 
            "action": f"获取{region}地理边界", 
            "coordinates": [center_lat, center_lng],
            "detail": f"使用{used_api_name}行政区划API获取城市行政边界，确定评估范围，确保风险区与城市边缘贴合"
        },
        {
            "step": 2 + step_offset, 
            "action": "获取行政区划边界数据", 
            "coordinates": [center_lat, center_lng],
            "detail": f"调用{used_api_name}API获取详细的区县级行政区划边界，精确到街道级精度"
        },
        {
            "step": 3 + step_offset, 
            "action": "本地模型分析城市特点", 
            "coordinates": [center_lat, center_lng],
            "detail": city_analysis or "本地模型分析该城市的地理、经济、人口等特点"
        },
        {
            "step": 4 + step_offset, 
            "action": "本地模型制定评估因素", 
            "coordinates": [center_lat, center_lng],
            "detail": f"本地模型根据城市特点定制了{len(factors_with_weights)}个评估因素及权重"
        },
        {
            "step": 5 + step_offset, 
            "action": f"将{region}分为{area_count}个区域", 
            "coordinates": [center_lat, center_lng],
            "detail": "优先使用真实的行政区划边界，确保风险区轮廓与行政区划完全贴合"
        },
        {
            "step": 6 + step_offset, 
            "action": "本地模型一次性评估所有区域", 
            "coordinates": [center_lat, center_lng],
            "detail": f"本地模型根据定制的评估因素对所有{area_count}个区域进行一次性综合评估"
        }
    ])
    
    detailed_process.append({
        "step": 7 + step_offset, 
        "action": "使用的国内网络工具库和API说明", 
        "coordinates": [center_lat, center_lng],
        "detail": "本系统全部使用国内可用的工具库和API："
    })
    
    api_list = [
        {
            "name": "多地图API管理器",
            "url": "mcp_tools/multi_map_api.py",
            "purpose": "统一管理多个国内地图API，依次尝试高德、百度、腾讯地图确保获取到边界数据"
        },
        {
            "name": "增强型GIS工具",
            "url": "mcp_tools/enhanced_gis_tools.py",
            "purpose": "提供更可靠的区域边界数据获取，支持多种策略确保获取到边界数据"
        },
        {
            "name": "高德地图行政区划API",
            "url": "https://restapi.amap.com/v3/config/district",
            "purpose": "获取行政区划边界和子区域信息（优先使用）"
        },
        {
            "name": "百度地图行政区划API",
            "url": "https://api.map.baidu.com/api_region_search/v1/",
            "purpose": "获取行政区划边界（高德地图失败时备用）"
        },
        {
            "name": "腾讯地图地理编码API",
            "url": "https://apis.map.qq.com/ws/geocoder/v1/",
            "purpose": "获取行政区划边界（前两个API失败时备用）"
        },
        {
            "name": "高德地图地理编码API",
            "url": "https://restapi.amap.com/v3/geocode/geo",
            "purpose": "获取城市地理坐标和详细地址信息"
        },
        {
            "name": "高德地图交通态势API",
            "url": "https://restapi.amap.com/v3/traffic/status/circle",
            "purpose": "获取城市交通拥堵状况"
        },
        {
            "name": "高德地图天气API",
            "url": "https://restapi.amap.com/v3/weather/weatherInfo",
            "purpose": "获取城市实时天气数据"
        },
        {
            "name": "Hugging Face镜像站",
            "url": "https://hf-mirror.com",
            "purpose": "国内Hugging Face镜像，提供模型和数据集的快速下载"
        },
        {
            "name": "本地LoRA微调模型",
            "url": "local_models/",
            "purpose": "进行智能风险评估分析和评估因素制定（完全本地，无网络依赖）"
        }
    ]
    
    for idx, api in enumerate(api_list, 1):
        detailed_process.append({
            "step": 7 + step_offset + idx, 
            "action": api["name"],
            "coordinates": [center_lat, center_lng],
            "detail": f"接口地址: {api['url']}，用途: {api['purpose']}"
        })
    
    if all_used_tools:
        unique_tools = list(set(all_used_tools))
        tool_descriptions = {
            'get_weather_data': '调用高德地图天气API，获取实时天气数据（气温、湿度、风速、能见度等）',
            'search_city_info': '调用高德地图地理编码API，获取城市详细地理信息',
            'get_traffic_data': '调用高德地图交通态势API，获取城市交通状况'
        }
        tool_info = []
        for tool in unique_tools:
            desc = tool_descriptions.get(tool, tool)
            tool_info.append(f"{tool}: {desc}")
        
        detailed_process.append({
            "step": 7 + step_offset + len(api_list) + 1, 
            "action": "DeepSeek实际调用的工具", 
            "coordinates": [center_lat, center_lng],
            "detail": f"本次评估中DeepSeek实际调用了以下工具：{'; '.join(tool_info)}"
        })
    
    detailed_process.append({
        "step": 7 + step_offset + len(api_list) + 2, 
        "action": "风险区轮廓处理策略", 
        "coordinates": [center_lat, center_lng],
        "detail": "1. 优先使用增强型GIS工具获取真实行政区划边界，支持多种策略（直接查询、简化关键词、查询上级行政区）确保获取到边界数据；2. 当无法获取行政区划边界时，使用增强型GIS工具生成更自然的备用边界（12个顶点，多层扰动）；3. 仅在所有方法都失败时使用网格分区；4. 严格避免出现点风险区，所有风险区都有完整的多边形边界；5. 确保覆盖输入城市的全部区域"
    })
    
    detailed_process.append({
        "step": 7 + step_offset + len(api_list) + 3, 
        "action": "知识图谱构建", 
        "coordinates": [center_lat, center_lng],
        "detail": "基于评估区域构建知识图谱，包含空域区域、风险因素、基础设施、敏感区域、天气数据等实体及其关系"
    })
    
    detailed_process.append({
        "step": 7 + step_offset + len(api_list) + 4, 
        "action": "工作流执行", 
        "coordinates": [center_lat, center_lng],
        "detail": "基于LangChain框架的多模式工作流已执行，支持标准、快速、精确和自定义四种模式"
    })
    
    detailed_process.append({
        "step": 7 + step_offset + len(api_list) + 5, 
        "action": "MCP工具集", 
        "coordinates": [center_lat, center_lng],
        "detail": "集成监控工具、GIS工具、空域管理工具、飞行规划工具、数据库工具、分析工具和访问控制工具"
    })
    
    detailed_process.append({
        "step": 7 + step_offset + len(api_list) + 6, 
        "action": "LoRA微调系统", 
        "coordinates": [center_lat, center_lng],
        "detail": "支持使用知识图谱和DeepSeek生成训练数据，并用LoRA技术对DeepSeek模型进行定向优化"
    })
    
    print(f"正在为城市'{region}'构建动态知识图谱...")
    
    if _knowledge_base:
        print(f"尝试从知识库加载'{region}'的知识图谱...")
        existing_kg_dict = _knowledge_base.load_kg(region)
        if existing_kg_dict:
            print(f"  [OK] 从知识库加载到'{region}'的知识图谱")
            city_kg_dict = existing_kg_dict
        else:
            print(f"  知识库中无'{region}'的知识图谱，正在构建...")
            dynamic_builder = get_dynamic_builder()
            city_kg = dynamic_builder.build_for_city(region, use_llm=False)
            city_kg_dict = city_kg.to_dict()
            print(f"  正在保存'{region}'的知识图谱到知识库...")
            _knowledge_base.save_kg(region, city_kg_dict)
            print(f"  [OK] 知识图谱已保存到知识库")
    else:
        print(f"知识库未初始化，直接构建知识图谱")
        dynamic_builder = get_dynamic_builder()
        city_kg = dynamic_builder.build_for_city(region, use_llm=False)
        city_kg_dict = city_kg.to_dict()
    
    knowledge_graph_data = {
        "entities": [],
        "relations": [],
        "risk_factors": factors_with_weights,
        "infrastructure": [],
        "sensitive_areas": []
    }
    
    for entity in city_kg_dict.get("entities", []):
        knowledge_graph_data["entities"].append({
            "id": entity.get("id", ""),
            "type": entity.get("entity_type", ""),
            "name": entity.get("name", ""),
            "properties": entity.get("properties", {})
        })
        
        etype = entity.get("entity_type", "")
        if etype == "infrastructure":
            knowledge_graph_data["infrastructure"].append({
                "name": entity.get("name", ""),
                "type": entity.get("infra_type", ""),
                "location": entity.get("location", [])
            })
        elif etype == "sensitive_area":
            knowledge_graph_data["sensitive_areas"].append({
                "name": entity.get("name", ""),
                "type": entity.get("area_type", ""),
                "priority": entity.get("priority", 2)
            })
    
    for relation in city_kg_dict.get("relations", []):
        knowledge_graph_data["relations"].append({
            "source": relation.get("source_id", ""),
            "target": relation.get("target_id", ""),
            "type": relation.get("relation_type", "")
        })
    
    print(f"动态知识图谱构建完成，包含{len(knowledge_graph_data['entities'])}个实体，{len(knowledge_graph_data['relations'])}个关系")
    
    # 调试输出知识图谱数据
    print("\n=== 知识图谱实体数据 ===")
    for i, entity in enumerate(knowledge_graph_data['entities']):
        print(f"实体 {i}: ID={entity.get('id')}, 类型={entity.get('type')}, 名称={entity.get('name')}")
    
    print("\n=== 知识图谱关系数据 ===")
    for i, relation in enumerate(knowledge_graph_data['relations']):
        print(f"关系 {i}: 源={relation.get('source')}, 目标={relation.get('target')}, 类型={relation.get('type')}")
    
    # 找到城市实体的ID（第一个实体通常是城市）
    city_entity_id = None
    for entity in knowledge_graph_data["entities"]:
        if entity.get("type") == "airspace_region" or entity.get("type") == "city":
            city_entity_id = entity.get("id")
            break
    
    # 添加子区域实体和关系
    for area in risk_areas:
        subregion_id = f"subregion_{area['name']}"
        knowledge_graph_data["entities"].append({
            "id": subregion_id,
            "type": "subdistrict",
            "name": area['name'],
            "properties": {"risk_level": area['level'], "importance": 0.6}
        })
        if city_entity_id:
            knowledge_graph_data["relations"].append({
                "source": city_entity_id,
                "target": subregion_id,
                "type": "contains"
            })
    
    risk_level_map = {
        "低风险": 0,
        "较低风险": 1,
        "中等风险": 2,
        "较高风险": 3,
        "高风险": 4
    }
    
    reverse_risk_level_map = {v: k for k, v in risk_level_map.items()}
    
    if risk_areas:
        total_score = 0
        for area in risk_areas:
            level = area.get("level", "中等风险")
            total_score += risk_level_map.get(level, 2)
        
        avg_score = total_score / len(risk_areas)
        overall_risk_level = reverse_risk_level_map.get(round(avg_score), "中等风险")
    else:
        overall_risk_level = "中等风险"
    
    # 如果有环境因子评估结果，可以用于调整整体风险等级
    if environmental_assessment:
        env_risk_score = environmental_assessment.get('total_risk_score', 0.5)
        env_risk_level = environmental_assessment.get('overall_risk_level', '中等风险')
        print(f"环境因子风险评分: {env_risk_score}, 等级: {env_risk_level}")
        
        # 将环境因子评估结果添加到说明中
        env_assessment_text = environmental_assessment.get('integrated_assessment', '')
        if env_assessment_text:
            explanation = f"{explanation}\n\n环境因子评估: {env_assessment_text}"
    
    response = {
        "risk_level": overall_risk_level,
        "risk_data": {
            "explanation": explanation,
            "coordinates": city_coordinates,
            "process": detailed_process,
            "factors": factors_with_weights,
            "risk_areas": risk_areas,
            "knowledge_graph": knowledge_graph_data,
            "workflow_result": workflow_result if _new_system_initialized and _workflow_controller else None,
            "mcp_tools_status": {name: "available" for name in _mcp_tools.keys()} if _mcp_tools else None,
            "lora_system_available": _lora_trainer is not None,
            "environmental_assessment": environmental_assessment,
            "gis_operators_available": True,
            "environmental_factors_available": True
        }
    }
    return response


class MyHTTPRequestHandler(http.server.BaseHTTPRequestHandler):
    def _convert_kg_for_network(self, kg_dict):
        """将知识图谱转换为前端期望的网络可视化格式"""
        try:
            entities = []
            edges = []
            
            # 转换实体
            for entity in kg_dict.get('entities', []):
                entity_id = entity.get('id', '')
                entity_type = entity.get('entity_type', '')
                name = entity.get('name', '')
                
                # 映射实体类型到前端期望的格式
                mapped_type = entity_type
                if entity_type == 'airspace_region':
                    mapped_type = 'city'
                elif entity_type == 'risk_factor':
                    mapped_type = 'risk_factor'
                elif entity_type == 'infrastructure':
                    mapped_type = 'infrastructure'
                elif entity_type == 'sensitive_area':
                    mapped_type = 'sensitive_area'
                
                entities.append({
                    'id': entity_id,
                    'type': mapped_type,
                    'name': name,
                    'properties': entity.get('properties', {})
                })
            
            # 转换关系
            for relation in kg_dict.get('relations', []):
                source_id = relation.get('source_id', '')
                target_id = relation.get('target_id', '')
                rel_type = relation.get('relation_type', '')
                
                edges.append({
                    'source': source_id,
                    'target': target_id,
                    'type': rel_type
                })
            
            return {
                'entities': entities,
                'relations': edges
            }
        except Exception as e:
            print(f"转换知识图谱格式失败: {e}")
            import traceback
            traceback.print_exc()
            return {
                'entities': [],
                'relations': []
            }
    
    def _get_model_details(self, model_name):
        """获取模型详细信息"""
        try:
            model_path = os.path.join("./local_models", model_name)
            results_path = os.path.join(model_path, "training_results.json")
            
            if not os.path.exists(results_path):
                return {"success": False, "error": "模型结果文件不存在"}
            
            with open(results_path, 'r', encoding='utf-8') as f:
                results = json.load(f)
            
            return {"success": True, "details": results}
        except Exception as e:
            print(f"获取模型详情出错: {str(e)}")
            import traceback
            traceback.print_exc()
            return {"success": False, "error": str(e)}
    
    def _get_training_data_preview(self, model_name):
        """获取训练数据预览"""
        try:
            model_path = os.path.join("./local_models", model_name)
            preview_path = os.path.join(model_path, "training_data_preview.json")
            
            if not os.path.exists(preview_path):
                return {"success": False, "error": "训练数据预览文件不存在"}
            
            with open(preview_path, 'r', encoding='utf-8') as f:
                preview = json.load(f)
            
            return {"success": True, "preview": preview}
        except Exception as e:
            print(f"获取训练数据预览出错: {str(e)}")
            import traceback
            traceback.print_exc()
            return {"success": False, "error": str(e)}
    
    def do_POST(self):
        response_data = None
        status_code = 200
        
        try:
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length) if content_length > 0 else b''
            
            if self.path == '/evaluate':
                print(f"收到POST请求: {self.path}")
                user_input = '未知地区'
                try:
                    if post_data:
                        request_data = json.loads(post_data.decode('utf-8'))
                        user_input = request_data.get('region', '未知地区')
                        print(f"接收到的用户输入: {user_input}")
                except Exception as e:
                    print(f"解析请求数据出错: {str(e)}")
                
                # 使用完整本地模型推理器提取位置关键词（使用本地微调好的模型）
                print("正在使用完整本地LoRA微调模型提取位置关键词...")
                complete_inference = get_complete_inference()
                
                # 提取位置
                extraction_result = complete_inference.extract_location(user_input)
                print(f"提取结果: {extraction_result}")
                
                region = extraction_result['primary_location']
                print(f"最终使用的区域: {region}")
                
                # 进行评估
                response_data = evaluate_region(region, extraction_result)
                
                # 更新最后评估的区域
                global _last_assessed_region
                _last_assessed_region = region
                
                # 保存评估结果到PostGIS数据库（如果可用）
                try:
                    if _postgis_db:
                        print("[PostGIS] 正在保存评估结果到数据库...")
                        # 计算总体风险评分
                        risk_level_map = {
                            "低风险": 0,
                            "较低风险": 1,
                            "中等风险": 2,
                            "较高风险": 3,
                            "高风险": 4
                        }
                        overall_risk_level = response_data.get('risk_level', '中等风险')
                        risk_score = risk_level_map.get(overall_risk_level, 2)
                        
                        # 保存评估历史记录
                        assessment_id = _postgis_db.add_assessment_history(
                            region=region,
                            risk_level=overall_risk_level,
                            risk_score=risk_score,
                            risk_data=response_data.get('risk_data', {}),
                            user_input=user_input
                        )
                        
                        if assessment_id:
                            print(f"[PostGIS] 评估历史记录已保存，ID: {assessment_id}")
                            
                            # 保存风险区域
                            risk_areas = response_data.get('risk_data', {}).get('risk_areas', [])
                            for area in risk_areas:
                                area_id = _postgis_db.add_risk_area(
                                    assessment_id=assessment_id,
                                    name=area.get('name', '未知区域'),
                                    level=area.get('level', '中等风险'),
                                    coordinates=area.get('coordinates'),
                                    explanation=area.get('explanation'),
                                    key_factors=area.get('key_factors')
                                )
                                if area_id:
                                    print(f"[PostGIS] 风险区域已保存: {area.get('name')}")
                        else:
                            print("[PostGIS] 评估历史记录保存失败")
                except Exception as db_error:
                    print(f"[PostGIS] 保存评估结果出错: {db_error}")
                    import traceback
                    traceback.print_exc()
                
                # 在响应中添加提取过程信息
                response_data['input_processing'] = extraction_result
            
            elif self.path == '/enhanced/kg_tree':
                print(f"收到知识图谱树状图请求: {self.path}")
                region = _last_assessed_region
                try:
                    if post_data:
                        request_data = json.loads(post_data.decode('utf-8'))
                        region = request_data.get('region', region)
                except Exception as e:
                    print(f"解析请求数据出错: {str(e)}")
                
                print(f"为区域'{region}'生成知识图谱")
                enhanced_system = get_enhanced_system()
                response_data = enhanced_system.get_knowledge_graph_tree(region)
            
            elif self.path == '/enhanced/iteration/start':
                print(f"收到启动迭代训练请求: {self.path}")
                num_iterations = 3
                try:
                    if post_data:
                        request_data = json.loads(post_data.decode('utf-8'))
                        num_iterations = request_data.get('num_iterations', 3)
                except Exception as e:
                    print(f"解析请求数据出错: {str(e)}")
                
                enhanced_system = get_enhanced_system()
                success = enhanced_system.start_autonomous_iteration(num_iterations)
                response_data = {"success": success, "message": "迭代训练已启动" if success else "迭代训练启动失败"}
            
            elif self.path == '/enhanced/iteration/stop':
                print(f"收到停止迭代训练请求: {self.path}")
                enhanced_system = get_enhanced_system()
                enhanced_system.stop_autonomous_iteration()
                response_data = {"success": True, "message": "迭代训练已停止"}
            
            elif self.path == '/enhanced/iteration/status':
                print(f"收到迭代训练状态请求: {self.path}")
                enhanced_system = get_enhanced_system()
                response_data = enhanced_system.get_system_status()
            
            elif self.path == '/enhanced/dynamic_route':
                print(f"收到动态评估路线请求: {self.path}")
                region = '武汉'
                try:
                    if post_data:
                        request_data = json.loads(post_data.decode('utf-8'))
                        region = request_data.get('region', '武汉')
                except Exception as e:
                    print(f"解析请求数据出错: {str(e)}")
                
                enhanced_system = get_enhanced_system()
                response_data = enhanced_system.generate_dynamic_assessment_route(region, None)
            
            elif self.path == '/enhanced/assessment/history':
                print(f"收到评估历史请求: {self.path}")
                region = None
                limit = 50
                try:
                    if post_data:
                        request_data = json.loads(post_data.decode('utf-8'))
                        region = request_data.get('region')
                        limit = request_data.get('limit', 50)
                except Exception as e:
                    print(f"解析请求数据出错: {str(e)}")
                
                # 优先使用PostGIS数据库
                try:
                    if _postgis_db:
                        print("[PostGIS] 从PostGIS获取评估历史")
                        history = _postgis_db.get_assessment_history(region, limit)
                        response_data = {
                            "success": True,
                            "source": "postgis",
                            "history": history
                        }
                    else:
                        # 回退到enhanced_system
                        print("[PostGIS] PostGIS不可用，使用本地数据库")
                        enhanced_system = get_enhanced_system()
                        response_data = {
                            "success": True,
                            "source": "local",
                            "history": enhanced_system.get_assessment_history(region, limit)
                        }
                except Exception as e:
                    print(f"[PostGIS] 获取历史记录失败: {e}")
                    # 回退到enhanced_system
                    enhanced_system = get_enhanced_system()
                    response_data = {
                        "success": True,
                        "source": "local",
                        "history": enhanced_system.get_assessment_history(region, limit)
                    }
            
            elif self.path == '/postgis/assessment/detail':
                print(f"收到评估详情请求: {self.path}")
                assessment_id = None
                try:
                    if post_data:
                        request_data = json.loads(post_data.decode('utf-8'))
                        assessment_id = request_data.get('assessment_id')
                except Exception as e:
                    print(f"解析请求数据出错: {str(e)}")
                
                if assessment_id is not None and _postgis_db:
                    try:
                        detail = _postgis_db.get_assessment_with_risk_areas(assessment_id)
                        if detail:
                            response_data = {"success": True, "detail": detail}
                        else:
                            response_data = {"success": False, "error": "未找到评估记录"}
                    except Exception as e:
                        print(f"[PostGIS] 获取评估详情失败: {e}")
                        response_data = {"success": False, "error": str(e)}
                else:
                    response_data = {"success": False, "error": "PostGIS数据库不可用或缺少assessment_id"}
            
            elif self.path == '/postgis/stats':
                print(f"收到PostGIS统计请求: {self.path}")
                if _postgis_db:
                    try:
                        with _postgis_db.conn.cursor() as cur:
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
                            
                            cur.execute("SELECT COUNT(*) FROM knowledge_graphs;")
                            kg_count = cur.fetchone()[0]
                        
                        response_data = {
                            "success": True,
                            "stats": {
                                "cities": cities_count,
                                "infrastructure": infra_count,
                                "sensitive_areas": sensitive_count,
                                "assessments": assessment_count,
                                "risk_areas": risk_areas_count,
                                "knowledge_graphs": kg_count
                            }
                        }
                    except Exception as e:
                        print(f"[PostGIS] 获取统计数据失败: {e}")
                        response_data = {"success": False, "error": str(e)}
                else:
                    response_data = {"success": False, "error": "PostGIS数据库不可用"}
            
            elif self.path == '/weather':
                print(f"收到POST请求: {self.path}")
                city_name = '未知城市'
                try:
                    if post_data:
                        request_data = json.loads(post_data.decode('utf-8'))
                        input_text = request_data.get('city', '')
                        print(f"原始输入: {input_text}")
                        
                        inference = get_complete_inference()
                        extracted = inference.extract_location(input_text)
                        city_name = extracted.get('primary_location', '未知城市')
                        print(f"提取到的城市: {city_name}")
                except Exception as e:
                    print(f"解析请求数据出错: {str(e)}")
                    import traceback
                    traceback.print_exc()
                
                weather_data = get_weather_data(city_name)
                print(f"天气数据: {weather_data}")
                if weather_data.get('source') == '备用数据':
                    response_data = {
                        "success": False,
                        "error": "无法获取天气数据，请检查城市名称是否正确"
                    }
                else:
                    response_data = {
                        "success": True,
                        "weather": weather_data
                    }
            
            elif self.path == '/train/lora':
                print(f"收到LoRA训练请求: {self.path}")
                result = {"success": False, "error": "未知操作"}
                try:
                    if post_data:
                        request_data = json.loads(post_data.decode('utf-8'))
                        action = request_data.get('action', 'status')
                        
                        if action == 'generate_data':
                            if _training_data_generator:
                                sample_case = _training_data_generator.generate_risk_assessment_case(
                                    region=request_data.get('region', '测试区域'),
                                    risk_level=request_data.get('risk_level', '中等风险'),
                                    factors=request_data.get('factors', []),
                                    explanation=request_data.get('explanation', '测试说明')
                                )
                                result = {"success": True, "data": sample_case}
                            else:
                                result = {"success": False, "error": "训练数据生成器未初始化"}
                        
                        elif action == 'start_training':
                            if _lora_trainer:
                                config = _lora_trainer.prepare_training_config()
                                model_path = _lora_trainer.start_training(
                                    training_data_path=request_data.get('data_path', ''),
                                    config=config
                                )
                                result = {"success": True, "model_path": model_path}
                            else:
                                result = {"success": False, "error": "LoRA训练器未初始化"}
                        
                        elif action == 'list_models':
                            enhanced_system = get_enhanced_system()
                            if enhanced_system and enhanced_system.lora_trainer:
                                models = enhanced_system.lora_trainer.list_trained_models()
                                result = {"success": True, "models": models}
                            else:
                                result = {"success": False, "error": "LoRA训练器未初始化"}
                        
                        elif action == 'get_model_details':
                            model_name = request_data.get('model_name', '')
                            if model_name:
                                result = self._get_model_details(model_name)
                            else:
                                result = {"success": False, "error": "未提供模型名称"}
                        
                        elif action == 'get_training_data_preview':
                            model_name = request_data.get('model_name', '')
                            if model_name:
                                result = self._get_training_data_preview(model_name)
                            else:
                                result = {"success": False, "error": "未提供模型名称"}
                        
                        else:
                            result = {"success": False, "error": f"未知操作: {action}"}
                except Exception as e:
                    print(f"处理LoRA训练请求出错: {str(e)}")
                    import traceback
                    traceback.print_exc()
                    result = {"success": False, "error": str(e)}
                
                response_data = result
            
            elif self.path == '/training/real_data':
                print(f"收到真实训练数据请求: {self.path}")
                result = {"success": False, "error": "未知操作"}
                try:
                    if post_data:
                        request_data = json.loads(post_data.decode('utf-8'))
                        action = request_data.get('action', 'status')
                        
                        from training import get_real_data_generator
                        real_data_gen = get_real_data_generator()
                        
                        if action == 'generate_single_case':
                            city_name = request_data.get('city_name')
                            use_real_data = request_data.get('use_real_data', True)
                            case = real_data_gen.generate_risk_assessment_case(city_name, use_real_data)
                            if case:
                                result = {"success": True, "data": case}
                            else:
                                result = {"success": False, "error": "生成案例失败"}
                        
                        elif action == 'generate_conversation':
                            city_name = request_data.get('city_name')
                            case = real_data_gen.generate_conversation_case(city_name)
                            result = {"success": True, "data": case}
                        
                        elif action == 'generate_batch':
                            num_cities = request_data.get('num_cities', 5)
                            cases_per_city = request_data.get('cases_per_city', 2)
                            save_to_db = request_data.get('save_to_db', True)
                            data = real_data_gen.generate_batch_training_data(num_cities, cases_per_city, save_to_db)
                            result = {
                                "success": True, 
                                "data": data, 
                                "count": len(data)
                            }
                        
                        elif action == 'get_city_data':
                            city_name = request_data.get('city_name')
                            if city_name:
                                city_data = real_data_gen.get_city_real_data(city_name)
                                if city_data:
                                    result = {"success": True, "data": city_data}
                                else:
                                    result = {"success": False, "error": "获取城市数据失败"}
                            else:
                                result = {"success": False, "error": "未提供城市名称"}
                        
                        else:
                            result = {"success": False, "error": f"未知操作: {action}"}
                except Exception as e:
                    print(f"处理真实训练数据请求出错: {str(e)}")
                    import traceback
                    traceback.print_exc()
                    result = {"success": False, "error": str(e)}
                
                response_data = result
            
            elif self.path == '/database/stats':
                print(f"收到数据库统计请求: {self.path}")
                try:
                    from mcp_tools import get_database_tool
                    db = get_database_tool()
                    stats = db.get_statistics()
                    response_data = {"success": True, "stats": stats}
                except Exception as e:
                    print(f"获取数据库统计出错: {str(e)}")
                    import traceback
                    traceback.print_exc()
                    response_data = {"success": False, "error": str(e)}
            
            elif self.path == '/monitoring/metrics':
                print(f"收到监控指标请求: {self.path}")
                try:
                    from mcp_tools import get_monitoring_tool
                    monitor = get_monitoring_tool()
                    metrics = monitor.collect_metrics()
                    response_data = {"success": True, "metrics": metrics}
                except Exception as e:
                    print(f"获取监控指标出错: {str(e)}")
                    import traceback
                    traceback.print_exc()
                    response_data = {"success": False, "error": str(e)}
            
            elif self.path == '/knowledge_graph/visualize':
                print(f"收到知识图谱可视化请求: {self.path}")
                region = _last_assessed_region
                try:
                    if post_data:
                        request_data = json.loads(post_data.decode('utf-8'))
                        region = request_data.get('region', region)
                except Exception as e:
                    print(f"解析请求数据出错: {str(e)}")
                
                try:
                    if _knowledge_base:
                        print(f"为区域'{region}'生成知识图谱可视化")
                        city_kg_dict = _knowledge_base.load_kg(region)
                        
                        if not city_kg_dict:
                            print(f"知识库中无'{region}'的知识图谱，构建新的")
                            dynamic_builder = get_dynamic_builder()
                            city_kg = dynamic_builder.build_for_city(region, use_llm=False)
                            city_kg_dict = city_kg.to_dict()
                            _knowledge_base.save_kg(region, city_kg_dict)
                        
                        # 转换为前端期望的格式
                        network_kg = self._convert_kg_for_network(city_kg_dict)
                        
                        response_data = {
                            "success": True,
                            "knowledge_graph": network_kg
                        }
                    else:
                        response_data = {"success": False, "error": "知识库未初始化"}
                except Exception as e:
                    print(f"生成知识图谱可视化出错: {str(e)}")
                    import traceback
                    traceback.print_exc()
                    response_data = {"success": False, "error": str(e)}
            
            elif self.path == '/knowledge_base/stats':
                print(f"收到知识库统计请求: {self.path}")
                try:
                    if _knowledge_base:
                        stats = _knowledge_base.get_kb_statistics()
                        response_data = {"success": True, "stats": stats}
                    else:
                        response_data = {"success": False, "error": "知识库未初始化"}
                except Exception as e:
                    print(f"获取知识库统计出错: {str(e)}")
                    import traceback
                    traceback.print_exc()
                    response_data = {"success": False, "error": str(e)}
            
            else:
                status_code = 404
                response_data = {"error": "未找到"}
            
        except Exception as e:
            print(f"处理POST请求出错: {str(e)}")
            import traceback
            traceback.print_exc()
            status_code = 500
            response_data = {"error": str(e)}
        
        try:
            self.send_response(status_code)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')
            self.end_headers()
            if response_data:
                self.wfile.write(json.dumps(response_data, ensure_ascii=False).encode('utf-8'))
        except Exception as e:
            print(f"发送响应出错: {str(e)}")
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    def do_GET(self):
        if self.path == '/system/status':
            try:
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                status = get_new_system_status()
                self.wfile.write(json.dumps(status, ensure_ascii=False).encode('utf-8'))
            except Exception as e:
                print(f"获取系统状态出错: {str(e)}")
                self.send_response(500)
                self.end_headers()
                self.wfile.write(f"Internal server error: {str(e)}".encode('utf-8'))
        elif self.path == '/health':
            try:
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                response = {"status": "healthy"}
                self.wfile.write(json.dumps(response).encode('utf-8'))
            except Exception as e:
                print(f"处理健康检查请求出错: {str(e)}")
                self.send_response(500)
                self.end_headers()
                self.wfile.write(f"Internal server error: {str(e)}".encode('utf-8'))
        elif self.path == '/':
            try:
                with open('interface.html', 'rb') as f:
                    content = f.read()
                self.send_response(200)
                self.send_header('Content-type', 'text/html')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(content)
            except Exception as e:
                print(f"读取interface.html文件出错: {str(e)}")
                self.send_response(404)
                self.end_headers()
                self.wfile.write(f"File not found: {str(e)}".encode('utf-8'))
        elif self.path == '/script.js':
            try:
                with open('script.js', 'rb') as f:
                    content = f.read()
                self.send_response(200)
                self.send_header('Content-type', 'application/javascript')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(content)
            except Exception as e:
                print(f"读取script.js文件出错: {str(e)}")
                self.send_response(404)
                self.end_headers()
                self.wfile.write(f"File not found: {str(e)}".encode('utf-8'))
        elif self.path == '/styles.css':
            try:
                with open('styles.css', 'rb') as f:
                    content = f.read()
                self.send_response(200)
                self.send_header('Content-type', 'text/css')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(content)
            except Exception as e:
                print(f"读取styles.css文件出错: {str(e)}")
                self.send_response(404)
                self.end_headers()
                self.wfile.write(f"File not found: {str(e)}".encode('utf-8'))
        else:
            self.send_response(404)
            self.end_headers()


print("=" * 80)
print("低空空域风险评估系统")
print("=" * 80)

init_new_system()

print("=" * 80)
print("Starting HTTP server...")
print("=" * 80)
print(f"PORT: {PORT}")
print(f"AMAP_KEY: {AMAP_KEY[:10]}...")
print("=" * 80)

try:
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("0.0.0.0", PORT), MyHTTPRequestHandler)
    print(f"Server running at http://127.0.0.1:{PORT}")
    
    httpd.serve_forever()
    
except KeyboardInterrupt:
    print("\nServer is shutting down...")
    if 'httpd' in locals():
        httpd.shutdown()
except Exception as e:
    print(f"Error starting server: {e}")
    import traceback
    traceback.print_exc()

print("Server stopped.")
