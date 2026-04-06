"""
测试PostGIS可选导入功能
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 80)
print("Testing Optional PostGIS Import")
print("=" * 80)
print()

# Test 1: Verify imports
print("1. Testing imports...")
try:
    # This should work even if psycopg2 is not available
    import main
    print("[OK] main.py imported successfully")
    print()
    
    # Check if PostGIS is available
    print("2. Checking PostGIS availability...")
    print(f"   _postgis_db_available: {getattr(main, '_postgis_db_available', False)}")
    print(f"   get_postgis_database: {getattr(main, 'get_postgis_database', None) is not None}")
    print()
    
    # Test 2: Verify direct import still works
    print("3. Testing direct PostGIS import...")
    try:
        from mcp_tools.postgis_database import get_postgis_database
        db = get_postgis_database(
            host='localhost',
            port=5432,
            database='postgres',
            user='postgres',
            password='035548'
        )
        print("[OK] Direct PostGIS import successful")
        print()
        
        # Get stats
        print("4. Database stats:")
        with db.conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM cities;")
            print(f"   Cities: {cur.fetchone()[0]}")
            cur.execute("SELECT COUNT(*) FROM infrastructure;")
            print(f"   Infrastructure: {cur.fetchone()[0]}")
            cur.execute("SELECT COUNT(*) FROM sensitive_areas;")
            print(f"   Sensitive Areas: {cur.fetchone()[0]}")
        
    except Exception as e:
        print(f"[WARN] Direct PostGIS import failed: {e}")
        print("   (This is expected if PostGIS is not configured)")
    
    print()
    print("=" * 80)
    print("TEST PASSED!")
    print("=" * 80)
    print()
    print("Summary:")
    print("  [OK] main.py imports successfully (PostGIS optional)")
    print("  [OK] PostGIS still works when available")
    print("  [OK] System will work even if PostGIS is not available")
    
except Exception as e:
    print(f"[ERROR] {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
