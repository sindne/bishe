import sys
sys.path.insert(0, 'd:\\bishe1')

try:
    from mcp_tools.postgis_database import get_postgis_database
    from mcp_tools.custom_shp_reader import get_custom_shp_reader
    
    print("1. Loading SHP reader...")
    shp = get_custom_shp_reader()
    print(f"   Loaded {len(shp.data_cache)} cities")
    
    print("\n2. Connecting to PostGIS...")
    db = get_postgis_database(
        host='localhost',
        port=5432,
        database='postgres',
        user='postgres',
        password='035548'
    )
    print("   Connected")
    
    print("\n3. Importing cities...")
    count = 0
    for name, data in list(shp.data_cache.items())[:5]:  # Import first 5 for testing
        print(f"   Importing {name}...")
        city_id = db.add_city(
            name=name,
            province=data.get('province'),
            center_lng=data['center'][0],
            center_lat=data['center'][1],
            city_code=data.get('city_code'),
            area=data.get('area'),
            boundary_coords=data.get('coordinates')
        )
        if city_id:
            print(f"   OK: {name} (ID: {city_id})")
            count += 1
    
    print(f"\nDone! Imported {count} cities")
    
except Exception as e:
    print(f"ERROR: {e}")
    import traceback
    traceback.print_exc()
