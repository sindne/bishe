import sys
import os

print("Testing main.py import...")
try:
    import main
    print("✓ main.py imported successfully")
    
    print("\nTesting PostGIS connection...")
    from mcp_tools.postgis_database import get_postgis_database
    db = get_postgis_database(
        host='localhost',
        port=5432,
        database='postgres',
        user='postgres',
        password='035548'
    )
    print("✓ PostGIS connected")
    
    print("\nAll tests passed!")
    
except Exception as e:
    print(f"✗ ERROR: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
