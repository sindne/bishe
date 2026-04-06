"""
SHP文件读取模块 - 用于读取本地行政区划边界数据
"""
import os
import json
from typing import List, Dict, Any, Optional, Tuple
import warnings

warnings.filterwarnings('ignore')

class SHPReader:
    """SHP文件读取器"""
    
    def __init__(self, shp_dir: Optional[str] = None):
        """
        初始化SHP读取器
        
        Args:
            shp_dir: SHP文件所在目录，默认为data/collected/shp
        """
        if shp_dir is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            self.shp_dir = os.path.join(base_dir, 'data', 'collected', 'shp')
        else:
            self.shp_dir = shp_dir
        
        self.shp_file = os.path.join(self.shp_dir, 'shi2022.shp')
        self.data_cache = {}
        self.name_mapping = {}
        self._load_data()
    
    def _load_data(self):
        """加载SHP数据（尝试多种方式）"""
        try:
            if not os.path.exists(self.shp_file):
                print(f"[SHPReader] SHP文件不存在: {self.shp_file}")
                return
            
            print(f"[SHPReader] 尝试加载SHP文件: {self.shp_file}")
            
            # 方法1: 尝试使用geopandas
            try:
                import geopandas as gpd
                print(f"[SHPReader] 使用geopandas加载...")
                # 尝试多种编码（中国SHP文件通常使用GBK/GB2312）
                encodings = ['GBK', 'GB2312', 'GB18030', 'utf-8', 'latin1']
                gdf = None
                
                for encoding in encodings:
                    try:
                        print(f"[SHPReader] 尝试编码: {encoding}")
                        gdf = gpd.read_file(self.shp_file, encoding=encoding)
                        print(f"[SHPReader] 使用编码 {encoding} 成功")
                        break
                    except Exception as e:
                        print(f"[SHPReader] 编码 {encoding} 失败: {e}")
                        continue
                
                if gdf is not None:
                    self._process_geopandas_data(gdf)
                    print(f"[SHPReader] geopandas加载成功，共{len(self.data_cache)}条记录")
                    return
            except ImportError:
                print(f"[SHPReader] geopandas未安装，尝试其他方法")
            except Exception as e:
                print(f"[SHPReader] geopandas加载失败: {e}")
            
            # 方法2: 尝试使用shapefile库
            try:
                import shapefile
                print(f"[SHPReader] 使用shapefile库加载...")
                # 尝试多种编码
                encodings = ['GBK', 'GB2312', 'GB18030', 'utf-8', 'latin1']
                sf = None
                
                for encoding in encodings:
                    try:
                        print(f"[SHPReader] 尝试编码: {encoding}")
                        sf = shapefile.Reader(self.shp_file, encoding=encoding)
                        print(f"[SHPReader] 使用编码 {encoding} 成功")
                        break
                    except Exception as e:
                        print(f"[SHPReader] 编码 {encoding} 失败: {e}")
                        continue
                
                if sf is not None:
                    self._process_shapefile_data(sf)
                    print(f"[SHPReader] shapefile库加载成功，共{len(self.data_cache)}条记录")
                    return
            except ImportError:
                print(f"[SHPReader] shapefile库未安装")
            except Exception as e:
                print(f"[SHPReader] shapefile库加载失败: {e}")
            
            # 方法3: 尝试使用fiona
            try:
                import fiona
                print(f"[SHPReader] 使用fiona加载...")
                # 尝试多种编码
                encodings = ['GBK', 'GB2312', 'GB18030', 'utf-8', 'latin1']
                
                for encoding in encodings:
                    try:
                        print(f"[SHPReader] 尝试编码: {encoding}")
                        with fiona.open(self.shp_file, 'r', encoding=encoding) as src:
                            self._process_fiona_data(src)
                        print(f"[SHPReader] 使用编码 {encoding} 成功")
                        print(f"[SHPReader] fiona加载成功，共{len(self.data_cache)}条记录")
                        return
                    except Exception as e:
                        print(f"[SHPReader] 编码 {encoding} 失败: {e}")
                        continue
            except ImportError:
                print(f"[SHPReader] fiona未安装")
            except Exception as e:
                print(f"[SHPReader] fiona加载失败: {e}")
            
            # 方法4: 简化方法 - 只读取几何数据，不读取属性
            print(f"[SHPReader] 尝试简化方法（只读取几何数据）...")
            self._try_simple_geometry_load()
            
            print(f"[SHPReader] 所有方法都失败，SHP数据不可用")
            
        except Exception as e:
            print(f"[SHPReader] 初始化失败: {e}")
            import traceback
            traceback.print_exc()
    
    def _process_geopandas_data(self, gdf):
        """处理geopandas数据"""
        for idx, row in gdf.iterrows():
            # 尝试获取名称字段
            name = None
            for field in ['NAME', 'name', 'Name', '市名', '城市名', '地名', 'SHENG', 'SHI', 'XIAN']:
                if field in row:
                    val = row[field]
                    if val and isinstance(val, str) and len(val) >= 2:
                        name = val
                        break
            
            if not name:
                continue
            
            # 获取几何数据
            geometry = row.geometry
            if geometry is None:
                continue
            
            # 提取坐标
            coords = self._extract_coords_from_geometry(geometry)
            if coords:
                self.data_cache[name] = {
                    'name': name,
                    'coordinates': coords,
                    'center': self._calculate_center(coords)
                }
                # 建立名称映射（简化名称）
                simple_name = self._simplify_name(name)
                if simple_name not in self.name_mapping:
                    self.name_mapping[simple_name] = name
    
    def _process_shapefile_data(self, sf):
        """处理shapefile库数据"""
        fields = [f[0] for f in sf.fields[1:]]  # 跳过删除标记字段
        
        for shape_record in sf.shapeRecords():
            record = shape_record.record
            shape = shape_record.shape
            
            # 获取名称
            name = None
            for field in ['NAME', 'name', 'Name', '市名', '城市名', '地名', 'SHENG', 'SHI', 'XIAN']:
                if field in fields:
                    idx = fields.index(field)
                    val = record[idx]
                    if val and isinstance(val, str) and len(val) >= 2:
                        name = val
                        break
            
            if not name:
                continue
            
            # 提取坐标
            coords = self._extract_coords_from_shape(shape)
            if coords:
                self.data_cache[name] = {
                    'name': name,
                    'coordinates': coords,
                    'center': self._calculate_center(coords)
                }
                simple_name = self._simplify_name(name)
                if simple_name not in self.name_mapping:
                    self.name_mapping[simple_name] = name
    
    def _process_fiona_data(self, src):
        """处理fiona数据"""
        for feature in src:
            props = feature.get('properties', {})
            geom = feature.get('geometry')
            
            # 获取名称
            name = None
            for field in ['NAME', 'name', 'Name', '市名', '城市名', '地名', 'SHENG', 'SHI', 'XIAN']:
                if field in props:
                    val = props[field]
                    if val and isinstance(val, str) and len(val) >= 2:
                        name = val
                        break
            
            if not name or not geom:
                continue
            
            coords = self._extract_coords_from_geojson(geom)
            if coords:
                self.data_cache[name] = {
                    'name': name,
                    'coordinates': coords,
                    'center': self._calculate_center(coords)
                }
                simple_name = self._simplify_name(name)
                if simple_name not in self.name_mapping:
                    self.name_mapping[simple_name] = name
    
    def _extract_coords_from_geometry(self, geometry):
        """从geopandas几何对象提取坐标"""
        coords = []
        try:
            if hasattr(geometry, 'geoms'):
                for geom in geometry.geoms:
                    coords.extend(self._extract_coords_from_geometry(geom))
            elif hasattr(geometry, 'exterior'):
                ring_coords = []
                for point in geometry.exterior.coords:
                    ring_coords.append([float(point[0]), float(point[1])])
                if ring_coords:
                    coords.append(ring_coords)
            elif hasattr(geometry, 'coords'):
                ring_coords = []
                for point in geometry.coords:
                    ring_coords.append([float(point[0]), float(point[1])])
                if ring_coords:
                    coords.append(ring_coords)
        except Exception as e:
            print(f"[SHPReader] 提取坐标失败: {e}")
        return coords
    
    def _extract_coords_from_shape(self, shape):
        """从shapefile对象提取坐标"""
        coords = []
        try:
            if shape.shapeType in [1, 11, 21]:
                return coords
            
            parts = shape.parts if hasattr(shape, 'parts') else [0]
            points = shape.points
            
            for i in range(len(parts)):
                start_idx = parts[i]
                end_idx = parts[i+1] if i+1 < len(parts) else len(points)
                ring_coords = []
                for j in range(start_idx, end_idx):
                    ring_coords.append([float(points[j][0]), float(points[j][1])])
                if ring_coords:
                    coords.append(ring_coords)
        except Exception as e:
            print(f"[SHPReader] 提取shape坐标失败: {e}")
        return coords
    
    def _extract_coords_from_geojson(self, geom):
        """从GeoJSON几何对象提取坐标"""
        coords = []
        try:
            geom_type = geom.get('type')
            geom_coords = geom.get('coordinates', [])
            
            if geom_type == 'Polygon':
                for ring in geom_coords:
                    ring_coords = [[float(p[0]), float(p[1])] for p in ring]
                    coords.append(ring_coords)
            elif geom_type == 'MultiPolygon':
                for poly in geom_coords:
                    for ring in poly:
                        ring_coords = [[float(p[0]), float(p[1])] for p in ring]
                        coords.append(ring_coords)
        except Exception as e:
            print(f"[SHPReader] 提取GeoJSON坐标失败: {e}")
        return coords
    
    def _calculate_center(self, coords: List[List[List[float]]]) -> Tuple[float, float]:
        """计算多边形中心"""
        all_points = []
        for ring in coords:
            all_points.extend(ring)
        
        if not all_points:
            return 116.397428, 39.90923
        
        lng_sum = sum(p[0] for p in all_points)
        lat_sum = sum(p[1] for p in all_points)
        count = len(all_points)
        
        return lng_sum / count, lat_sum / count
    
    def _simplify_name(self, name: str) -> str:
        """简化名称，去掉后缀"""
        suffixes = ['市', '区', '县', '省', '自治区', '特别行政区', '自治州', '盟', '地区']
        result = name
        for suffix in suffixes:
            if result.endswith(suffix):
                result = result[:-len(suffix)]
        return result
    
    def get_boundary(self, name: str) -> Optional[Dict[str, Any]]:
        """
        获取指定名称的边界数据
        
        Args:
            name: 区域名称
            
        Returns:
            边界数据，包含name、coordinates、center
        """
        if not self.data_cache:
            return None
        
        # 精确匹配
        if name in self.data_cache:
            return self.data_cache[name]
        
        # 简化名称匹配
        simple_name = self._simplify_name(name)
        if simple_name in self.name_mapping:
            original_name = self.name_mapping[simple_name]
            return self.data_cache[original_name]
        
        # 包含匹配
        for cached_name in self.data_cache:
            if name in cached_name or cached_name in name:
                return self.data_cache[cached_name]
        
        return None
    
    def to_amap_format(self, name: str) -> Optional[Dict[str, Any]]:
        """
        转换为高德地图API格式
        
        Args:
            name: 区域名称
            
        Returns:
            高德格式的边界数据
        """
        boundary = self.get_boundary(name)
        if not boundary:
            return None
        
        # 转换polyline格式
        polyline_parts = []
        for ring in boundary['coordinates']:
            ring_str = ';'.join([f"{lng},{lat}" for lng, lat in ring])
            polyline_parts.append(ring_str)
        
        polyline = '|'.join(polyline_parts)
        
        return {
            'name': boundary['name'],
            'center': f"{boundary['center'][0]},{boundary['center'][1]}",
            'polyline': polyline,
            'level': 'city'
        }
    
    def _try_simple_geometry_load(self):
        """简化的几何数据加载（不读取属性）"""
        try:
            # 尝试使用geopandas只读取几何
            try:
                import geopandas as gpd
                print(f"[SHPReader] 使用geopandas简化加载...")
                
                encodings = ['GBK', 'GB2312', 'GB18030', 'utf-8', 'latin1']
                
                for encoding in encodings:
                    try:
                        gdf = gpd.read_file(self.shp_file, encoding=encoding, ignore_fields=True)
                        
                        # 为每个要素生成简单名称
                        for idx, row in gdf.iterrows():
                            geometry = row.geometry
                            if geometry is None:
                                continue
                            
                            coords = self._extract_coords_from_geometry(geometry)
                            if coords:
                                name = f"区域_{idx + 1}"
                                self.data_cache[name] = {
                                    'name': name,
                                    'coordinates': coords,
                                    'center': self._calculate_center(coords)
                                }
                        
                        if self.data_cache:
                            print(f"[SHPReader] 简化加载成功，共{len(self.data_cache)}条记录")
                            return
                    except Exception as e:
                        print(f"[SHPReader] 简化编码 {encoding} 失败: {e}")
                        continue
            except ImportError:
                pass
            except Exception as e:
                print(f"[SHPReader] 简化geopandas加载失败: {e}")
            
        except Exception as e:
            print(f"[SHPReader] 简化加载方法失败: {e}")
    
    def is_available(self) -> bool:
        """检查SHP数据是否可用"""
        return len(self.data_cache) > 0


_shp_reader: Optional[SHPReader] = None


def get_shp_reader(shp_dir: Optional[str] = None) -> SHPReader:
    """获取SHP读取器单例"""
    global _shp_reader
    if _shp_reader is None:
        _shp_reader = SHPReader(shp_dir)
    return _shp_reader
