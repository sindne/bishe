
import sys
sys.path.insert(0, 'd:\\bishe1')

print('Testing main.py import...')
import main
print('OK: main.py imported successfully')
print()
print('PostGIS available:', getattr(main, '_postgis_db_available', False))
print('get_postgis_database available:', getattr(main, 'get_postgis_database', None) is not None)
