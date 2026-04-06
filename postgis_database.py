"""
PostGIS数据库模块 - 用于存储和管理低空空域风险评估系统的数据
"""
import os
import json
import psycopg2
from psycopg2 import sql, extras
from psycopg2.extras import Json
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime


class PostGISDatabase:
    """PostGIS数据库管理器"""
    
    def __init__(self, 
                 host: str = 'localhost',
                 port: int = 5432,
                 database: str = 'postgres',
                 user: str = 'postgres',
                 password: str = '035548'):
        """
        初始化PostGIS数据库连接
        
        Args:
            host: 数据库主机
            port: 数据库端口
            database: 数据库名
            user: 用户名
            password: 密码
        """
        self.host = host
        self.port = port
        self.database = database
        self.user = user
        self.password = password
        self.conn = None
        self._connect()
        self._initialize_tables()
    
    def _connect(self):
        """连接到PostGIS数据库"""
        try:
            self.conn = psycopg2.connect(
                host=self.host,
                port=self.port,
                database=self.database,
                user=self.user,
                password=self.password
            )
            self.conn.autocommit = True
            print("[PostGIS] 数据库连接成功")
            
            # 检查并启用PostGIS扩展
            self._enable_postgis()
            
        except Exception as e:
            print(f"[PostGIS] 数据库连接失败: {e}")
            raise
    
    def _enable_postgis(self):
        """启用PostGIS扩展"""
        try:
            with self.conn.cursor() as cur:
                cur.execute("CREATE EXTENSION IF NOT EXISTS postgis;")
                cur.execute("CREATE EXTENSION IF NOT EXISTS postgis_topology;")
                print("[PostGIS] PostGIS扩展已启用")
        except Exception as e:
            print(f"[PostGIS] 启用PostGIS扩展失败: {e}")
    
    def _initialize_tables(self):
        """初始化数据库表结构"""
        try:
            with self.conn.cursor() as cur:
                # 1. 城市基本信息表
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS cities (
                        id SERIAL PRIMARY KEY,
                        name VARCHAR(100) NOT NULL UNIQUE,
                        province VARCHAR(100),
                        country VARCHAR(100) DEFAULT '中国',
                        center_lng DOUBLE PRECISION,
                        center_lat DOUBLE PRECISION,
                        center_point GEOMETRY(Point, 4326),
                        boundary GEOMETRY(MultiPolygon, 4326),
                        population_density DOUBLE PRECISION,
                        gdp DOUBLE PRECISION,
                        area DOUBLE PRECISION,
                        city_code VARCHAR(20),
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                
                # 2. 基础设施表（机场、火车站等）
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS infrastructure (
                        id SERIAL PRIMARY KEY,
                        city_id INTEGER REFERENCES cities(id) ON DELETE CASCADE,
                        name VARCHAR(200) NOT NULL,
                        type VARCHAR(50) NOT NULL,
                        location GEOMETRY(Point, 4326),
                        lng DOUBLE PRECISION,
                        lat DOUBLE PRECISION,
                        description TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                
                # 3. 敏感区域表（政府、大学、景点等）
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS sensitive_areas (
                        id SERIAL PRIMARY KEY,
                        city_id INTEGER REFERENCES cities(id) ON DELETE CASCADE,
                        name VARCHAR(200) NOT NULL,
                        type VARCHAR(50) NOT NULL,
                        priority INTEGER DEFAULT 1,
                        location GEOMETRY(Point, 4326),
                        lng DOUBLE PRECISION,
                        lat DOUBLE PRECISION,
                        description TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                
                # 4. 评估历史记录表
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS assessment_history (
                        id SERIAL PRIMARY KEY,
                        region VARCHAR(100) NOT NULL,
                        risk_level VARCHAR(50) NOT NULL,
                        risk_score DOUBLE PRECISION,
                        risk_data JSONB,
                        user_input TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                
                # 5. 风险区域表（评估结果中的子区域）
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS risk_areas (
                        id SERIAL PRIMARY KEY,
                        assessment_id INTEGER REFERENCES assessment_history(id) ON DELETE CASCADE,
                        name VARCHAR(200) NOT NULL,
                        level VARCHAR(50) NOT NULL,
                        polygon GEOMETRY(Polygon, 4326),
                        coordinates JSONB,
                        explanation TEXT,
                        key_factors JSONB,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                
                # 6. 知识图谱表
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS knowledge_graphs (
                        id SERIAL PRIMARY KEY,
                        city_name VARCHAR(100) NOT NULL,
                        region_name VARCHAR(100),
                        entities JSONB,
                        relations JSONB,
                        metadata JSONB,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(city_name, region_name)
                    );
                """)
                
                # 创建索引
                cur.execute("CREATE INDEX IF NOT EXISTS idx_cities_name ON cities(name);")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_cities_point ON cities USING GIST(center_point);")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_cities_boundary ON cities USING GIST(boundary);")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_infrastructure_city ON infrastructure(city_id);")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_infrastructure_location ON infrastructure USING GIST(location);")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_sensitive_areas_city ON sensitive_areas(city_id);")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_sensitive_areas_location ON sensitive_areas USING GIST(location);")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_assessment_region ON assessment_history(region);")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_assessment_created ON assessment_history(created_at);")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_risk_areas_assessment ON risk_areas(assessment_id);")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_risk_areas_polygon ON risk_areas USING GIST(polygon);")
                cur.execute("CREATE INDEX IF NOT EXISTS idx_kg_city ON knowledge_graphs(city_name);")
                
                print("[PostGIS] 数据库表结构初始化完成")
                
                # 更新表结构：添加source字段
                self._update_table_structure()
                
        except Exception as e:
            print(f"[PostGIS] 初始化表结构失败: {e}")
            import traceback
            traceback.print_exc()
    
    def _update_table_structure(self):
        """更新表结构，添加缺失的字段"""
        try:
            with self.conn.cursor() as cur:
                # 为infrastructure表添加source字段
                cur.execute("""
                    ALTER TABLE infrastructure ADD COLUMN IF NOT EXISTS source VARCHAR(100);
                """)
                
                # 为sensitive_areas表添加source字段
                cur.execute("""
                    ALTER TABLE sensitive_areas ADD COLUMN IF NOT EXISTS source VARCHAR(100);
                """)
                
                print("[PostGIS] 表结构更新完成")
                
        except Exception as e:
            print(f"[PostGIS] 更新表结构失败: {e}")
    
    # ==================== 城市相关操作 ====================
    
    def add_city(self, name: str, province: str = None, 
                 center_lng: float = None, center_lat: float = None,
                 population_density: float = None, gdp: float = None,
                 area: float = None, city_code: str = None,
                 boundary_coords: List = None) -> int:
        """
        添加或更新城市信息
        
        Args:
            name: 城市名称
            province: 省份
            center_lng: 中心经度
            center_lat: 中心纬度
            population_density: 人口密度
            gdp: GDP
            area: 面积
            city_code: 城市代码
            boundary_coords: 边界坐标
            
        Returns:
            城市ID
        """
        try:
            with self.conn.cursor() as cur:
                # 检查城市是否已存在
                cur.execute("SELECT id FROM cities WHERE name = %s;", (name,))
                existing = cur.fetchone()
                
                center_point = None
                if center_lng and center_lat:
                    cur.execute(
                        "SELECT ST_SetSRID(ST_MakePoint(%s, %s), 4326);",
                        (center_lng, center_lat)
                    )
                    center_point = cur.fetchone()[0]
                
                boundary = None
                if boundary_coords:
                    # 构建MultiPolygon
                    try:
                        wkt = self._coords_to_wkt(boundary_coords)
                        cur.execute(
                            "SELECT ST_SetSRID(ST_GeomFromText(%s), 4326);",
                            (wkt,)
                        )
                        boundary = cur.fetchone()[0]
                    except Exception as e:
                        print(f"[PostGIS] 边界数据转换失败: {e}")
                
                if existing:
                    # 更新现有城市
                    cur.execute("""
                        UPDATE cities 
                        SET province = %s, center_lng = %s, center_lat = %s,
                            center_point = %s, boundary = %s, population_density = %s,
                            gdp = %s, area = %s, city_code = %s,
                            updated_at = CURRENT_TIMESTAMP
                        WHERE id = %s
                        RETURNING id;
                    """, (province, center_lng, center_lat, center_point, boundary,
                          population_density, gdp, area, city_code, existing[0]))
                    return cur.fetchone()[0]
                else:
                    # 插入新城市
                    cur.execute("""
                        INSERT INTO cities 
                        (name, province, center_lng, center_lat, center_point, boundary,
                         population_density, gdp, area, city_code)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        RETURNING id;
                    """, (name, province, center_lng, center_lat, center_point, boundary,
                          population_density, gdp, area, city_code))
                    return cur.fetchone()[0]
                    
        except Exception as e:
            print(f"[PostGIS] 添加城市失败: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _coords_to_wkt(self, coords: List) -> str:
        """将坐标列表转换为WKT格式"""
        if not coords:
            return None
        
        # 假设coords是[[[lng1, lat1], [lng2, lat2], ...], ...]格式
        polygons = []
        for ring in coords:
            points = []
            for point in ring:
                if len(point) >= 2:
                    points.append(f"{point[0]} {point[1]}")
            if points:
                polygons.append(f"({', '.join(points)})")
        
        if polygons:
            return f"MULTIPOLYGON(({', '.join(polygons)}))"
        return None
    
    def get_city(self, name: str) -> Optional[Dict[str, Any]]:
        """获取城市信息"""
        try:
            with self.conn.cursor(cursor_factory=extras.RealDictCursor) as cur:
                cur.execute("""
                    SELECT id, name, province, country, center_lng, center_lat,
                           ST_AsGeoJSON(center_point) as center_point_geojson,
                           ST_AsGeoJSON(boundary) as boundary_geojson,
                           population_density, gdp, area, city_code,
                           created_at, updated_at
                    FROM cities WHERE name = %s;
                """, (name,))
                result = cur.fetchone()
                if result:
                    return dict(result)
                return None
        except Exception as e:
            print(f"[PostGIS] 获取城市失败: {e}")
            return None
    
    # ==================== 基础设施相关操作 ====================
    
    def add_infrastructure(self, city_id: int, name: str, infra_type: str,
                           lng: float, lat: float, description: str = None) -> int:
        """添加基础设施"""
        try:
            with self.conn.cursor() as cur:
                # 创建点几何
                cur.execute(
                    "SELECT ST_SetSRID(ST_MakePoint(%s, %s), 4326);",
                    (lng, lat)
                )
                location = cur.fetchone()[0]
                
                cur.execute("""
                    INSERT INTO infrastructure 
                    (city_id, name, type, location, lng, lat, description)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    RETURNING id;
                """, (city_id, name, infra_type, location, lng, lat, description))
                return cur.fetchone()[0]
        except Exception as e:
            print(f"[PostGIS] 添加基础设施失败: {e}")
            return None
    
    def get_infrastructure(self, city_name: str) -> List[Dict[str, Any]]:
        """获取城市的基础设施"""
        try:
            with self.conn.cursor(cursor_factory=extras.RealDictCursor) as cur:
                cur.execute("""
                    SELECT i.id, i.name, i.type, i.lng, i.lat,
                           ST_AsGeoJSON(i.location) as location_geojson,
                           i.description
                    FROM infrastructure i
                    JOIN cities c ON i.city_id = c.id
                    WHERE c.name = %s;
                """, (city_name,))
                return [dict(row) for row in cur.fetchall()]
        except Exception as e:
            print(f"[PostGIS] 获取基础设施失败: {e}")
            return []
    
    # ==================== 敏感区域相关操作 ====================
    
    def add_sensitive_area(self, city_id: int, name: str, area_type: str,
                           lng: float, lat: float, priority: int = 1,
                           description: str = None) -> int:
        """添加敏感区域"""
        try:
            with self.conn.cursor() as cur:
                cur.execute(
                    "SELECT ST_SetSRID(ST_MakePoint(%s, %s), 4326);",
                    (lng, lat)
                )
                location = cur.fetchone()[0]
                
                cur.execute("""
                    INSERT INTO sensitive_areas 
                    (city_id, name, type, priority, location, lng, lat, description)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id;
                """, (city_id, name, area_type, priority, location, lng, lat, description))
                return cur.fetchone()[0]
        except Exception as e:
            print(f"[PostGIS] 添加敏感区域失败: {e}")
            return None
    
    def get_sensitive_areas(self, city_name: str) -> List[Dict[str, Any]]:
        """获取城市的敏感区域"""
        try:
            with self.conn.cursor(cursor_factory=extras.RealDictCursor) as cur:
                cur.execute("""
                    SELECT s.id, s.name, s.type, s.priority, s.lng, s.lat,
                           ST_AsGeoJSON(s.location) as location_geojson,
                           s.description
                    FROM sensitive_areas s
                    JOIN cities c ON s.city_id = c.id
                    WHERE c.name = %s;
                """, (city_name,))
                return [dict(row) for row in cur.fetchall()]
        except Exception as e:
            print(f"[PostGIS] 获取敏感区域失败: {e}")
            return []
    
    def add_infrastructure(self, city_id: int, name: str, infra_type: str,
                           lng: float = None, lat: float = None, 
                           description: str = None, source: str = None) -> int:
        """添加基础设施（支持通过city_id或city_name添加）"""
        try:
            with self.conn.cursor() as cur:
                # 如果提供的是城市名称，先查找或创建城市
                if isinstance(city_id, str):
                    city = self.get_city(city_id)
                    if city:
                        city_id = city['id']
                    else:
                        city_id = self.add_city(city_id)
                        if not city_id:
                            return None
                
                # 创建点几何
                location = None
                if lng is not None and lat is not None:
                    cur.execute(
                        "SELECT ST_SetSRID(ST_MakePoint(%s, %s), 4326);",
                        (lng, lat)
                    )
                    location = cur.fetchone()[0]
                
                cur.execute("""
                    INSERT INTO infrastructure 
                    (city_id, name, type, location, lng, lat, description, source)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id;
                """, (city_id, name, infra_type, location, lng, lat, description, source))
                return cur.fetchone()[0]
        except Exception as e:
            print(f"[PostGIS] 添加基础设施失败: {e}")
            return None
    
    def add_sensitive_area(self, city_id: int, name: str, area_type: str,
                           lng: float = None, lat: float = None, 
                           priority: int = 1, description: str = None, 
                           source: str = None) -> int:
        """添加敏感区域（支持通过city_id或city_name添加）"""
        try:
            with self.conn.cursor() as cur:
                # 如果提供的是城市名称，先查找或创建城市
                if isinstance(city_id, str):
                    city = self.get_city(city_id)
                    if city:
                        city_id = city['id']
                    else:
                        city_id = self.add_city(city_id)
                        if not city_id:
                            return None
                
                # 创建点几何
                location = None
                if lng is not None and lat is not None:
                    cur.execute(
                        "SELECT ST_SetSRID(ST_MakePoint(%s, %s), 4326);",
                        (lng, lat)
                    )
                    location = cur.fetchone()[0]
                
                cur.execute("""
                    INSERT INTO sensitive_areas 
                    (city_id, name, type, priority, location, lng, lat, description, source)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id;
                """, (city_id, name, area_type, priority, location, lng, lat, description, source))
                return cur.fetchone()[0]
        except Exception as e:
            print(f"[PostGIS] 添加敏感区域失败: {e}")
            return None
    
    # ==================== 评估历史相关操作 ====================
    
    def add_assessment_history(self, region: str, risk_level: str,
                                risk_score: float = None, risk_data: Dict = None,
                                user_input: str = None) -> int:
        """添加评估历史记录"""
        try:
            with self.conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO assessment_history 
                    (region, risk_level, risk_score, risk_data, user_input)
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING id;
                """, (region, risk_level, risk_score, Json(risk_data) if risk_data else None, user_input))
                return cur.fetchone()[0]
        except Exception as e:
            print(f"[PostGIS] 添加评估历史失败: {e}")
            return None
    
    def add_risk_area(self, assessment_id: int, name: str, level: str,
                      coordinates: List = None, explanation: str = None,
                      key_factors: List = None) -> int:
        """添加风险区域"""
        try:
            with self.conn.cursor() as cur:
                # 构建多边形几何
                polygon = None
                if coordinates and len(coordinates) >= 3:
                    try:
                        wkt = self._coords_to_single_polygon_wkt(coordinates)
                        cur.execute(
                            "SELECT ST_SetSRID(ST_GeomFromText(%s), 4326);",
                            (wkt,)
                        )
                        polygon = cur.fetchone()[0]
                    except Exception as e:
                        print(f"[PostGIS] 风险区域几何转换失败: {e}")
                
                cur.execute("""
                    INSERT INTO risk_areas 
                    (assessment_id, name, level, polygon, coordinates, explanation, key_factors)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    RETURNING id;
                """, (assessment_id, name, level, polygon, 
                      Json(coordinates) if coordinates else None,
                      explanation, 
                      Json(key_factors) if key_factors else None))
                return cur.fetchone()[0]
        except Exception as e:
            print(f"[PostGIS] 添加风险区域失败: {e}")
            return None
    
    def get_assessment_with_risk_areas(self, assessment_id: int) -> Optional[Dict[str, Any]]:
        """获取评估历史记录及其关联的风险区域"""
        try:
            with self.conn.cursor(cursor_factory=extras.RealDictCursor) as cur:
                # 获取评估记录
                cur.execute("""
                    SELECT id, region, risk_level, risk_score, risk_data,
                           user_input, created_at, processed_at
                    FROM assessment_history
                    WHERE id = %s;
                """, (assessment_id,))
                assessment = cur.fetchone()
                if not assessment:
                    return None
                
                # 获取关联的风险区域
                cur.execute("""
                    SELECT id, name, level, ST_AsGeoJSON(polygon) as polygon_geojson,
                           coordinates, explanation, key_factors, created_at
                    FROM risk_areas
                    WHERE assessment_id = %s
                    ORDER BY id;
                """, (assessment_id,))
                risk_areas = [dict(row) for row in cur.fetchall()]
                
                result = dict(assessment)
                result['risk_areas'] = risk_areas
                return result
        except Exception as e:
            print(f"[PostGIS] 获取评估详情失败: {e}")
            return None
    
    def _coords_to_single_polygon_wkt(self, coords: List) -> Optional[str]:
        """将单个多边形坐标转换为WKT格式"""
        if not coords or len(coords) < 3:
            return None
        
        points = []
        for point in coords:
            if len(point) >= 2:
                points.append(f"{point[0]} {point[1]}")
        
        if len(points) >= 3:
            # 确保多边形闭合
            if points[0] != points[-1]:
                points.append(points[0])
            return f"POLYGON(({', '.join(points)}))"
        return None
    
    def get_assessment_history(self, region: str = None, limit: int = 10) -> List[Dict[str, Any]]:
        """获取评估历史"""
        try:
            with self.conn.cursor(cursor_factory=extras.RealDictCursor) as cur:
                if region:
                    cur.execute("""
                        SELECT id, region, risk_level, risk_score, risk_data,
                               user_input, created_at, processed_at
                        FROM assessment_history
                        WHERE region = %s
                        ORDER BY created_at DESC
                        LIMIT %s;
                    """, (region, limit))
                else:
                    cur.execute("""
                        SELECT id, region, risk_level, risk_score, risk_data,
                               user_input, created_at, processed_at
                        FROM assessment_history
                        ORDER BY created_at DESC
                        LIMIT %s;
                    """, (limit,))
                return [dict(row) for row in cur.fetchall()]
        except Exception as e:
            print(f"[PostGIS] 获取评估历史失败: {e}")
            return []
    
    # ==================== 知识图谱相关操作 ====================
    
    def save_knowledge_graph(self, city_name: str, region_name: str = None,
                             entities: List = None, relations: List = None,
                             metadata: Dict = None) -> int:
        """保存知识图谱"""
        try:
            with self.conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO knowledge_graphs 
                    (city_name, region_name, entities, relations, metadata)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (city_name, region_name) 
                    DO UPDATE SET 
                        entities = EXCLUDED.entities,
                        relations = EXCLUDED.relations,
                        metadata = EXCLUDED.metadata,
                        created_at = CURRENT_TIMESTAMP
                    RETURNING id;
                """, (city_name, region_name, 
                      Json(entities) if entities else None,
                      Json(relations) if relations else None,
                      Json(metadata) if metadata else None))
                return cur.fetchone()[0]
        except Exception as e:
            print(f"[PostGIS] 保存知识图谱失败: {e}")
            return None
    
    def get_knowledge_graph(self, city_name: str, region_name: str = None) -> Optional[Dict[str, Any]]:
        """获取知识图谱"""
        try:
            with self.conn.cursor(cursor_factory=extras.RealDictCursor) as cur:
                if region_name:
                    cur.execute("""
                        SELECT id, city_name, region_name, entities, relations,
                               metadata, created_at
                        FROM knowledge_graphs
                        WHERE city_name = %s AND region_name = %s;
                    """, (city_name, region_name))
                else:
                    cur.execute("""
                        SELECT id, city_name, region_name, entities, relations,
                               metadata, created_at
                        FROM knowledge_graphs
                        WHERE city_name = %s AND region_name IS NULL;
                    """, (city_name,))
                result = cur.fetchone()
                if result:
                    return dict(result)
                return None
        except Exception as e:
            print(f"[PostGIS] 获取知识图谱失败: {e}")
            return None
    
    def close(self):
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()
            print("[PostGIS] 数据库连接已关闭")


_postgis_db: Optional[PostGISDatabase] = None


def get_postgis_database(**kwargs) -> PostGISDatabase:
    """获取PostGIS数据库单例"""
    global _postgis_db
    if _postgis_db is None:
        _postgis_db = PostGISDatabase(**kwargs)
    return _postgis_db
