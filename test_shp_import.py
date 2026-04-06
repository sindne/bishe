import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("Testing SHP reader...")
from mcp_tools.custom_shp_reader import get_custom_shp_reader
shp_reader = get_custom_shp_reader()
print(f"SHP data loaded: {len(shp_reader.data_cache)} cities")

print("\nTesting PostGIS...")
from mcp_tools.postgis_database import get_postgis_database
db = get_postgis_database(
    host='localhost',
    port=5432,
    database='postgres',
    user='postgres',
    password='035548'
)
print("PostGIS connected")

print("\nImporting first city...")
city_name = list(shp_reader.data_cache.keys())[0]
city_data = shp_reader.data_cache[city_name]
print(f"City: {city_name}")
print(f"Province: {city_data.get('province')}")
print(f"Center: {city_data.get('center')}")
print(f"Coordinates rings: {len(city_data.get('coordinates', []))}")

print("\nAdding to PostGIS...")
city_id = db.add_city(
    name=city_name,
    province=city_data.get('province'),
    center_lng=city_data.get('center')[0],
    center_lat=city_data.get('center')[1],
    city_code=city_data.get('city_code'),
    area=city_data.get('area'),
    boundary_coords=city_data.get('coordinates')
)
print(f"City added with ID: {city_id}")

print("\nVerifying...")
city_info = db.get_city(city_name)
if city_info:
    print(f"Name: {city_info['name']}")
    print(f"Has boundary: {city_info['boundary_geojson'] is not None}")
    print("SUCCESS!")
