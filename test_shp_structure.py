"""
测试SHP文件结构
"""
import os
import struct

shp_path = r"D:\bishe1\data\collected\shp\shi2022.shp"
dbf_path = r"D:\bishe1\data\collected\shp\shi2022.dbf"

print("=" * 80)
print("检查SHP文件结构")
print("=" * 80)

print(f"\nSHP文件: {shp_path}")
print(f"存在: {os.path.exists(shp_path)}")

print(f"\nDBF文件: {dbf_path}")
print(f"存在: {os.path.exists(dbf_path)}")

if os.path.exists(dbf_path):
    print("\n" + "=" * 80)
    print("尝试读取DBF文件（属性表）")
    print("=" * 80)
    
    try:
        # 简单的DBF读取
        with open(dbf_path, 'rb') as f:
            # 读取DBF头
            header = f.read(32)
            version = header[0]
            num_records = struct.unpack('<I', header[4:8])[0]
            header_len = struct.unpack('<H', header[8:10])[0]
            record_len = struct.unpack('<H', header[10:12])[0]
            
            print(f"DBF版本: {version}")
            print(f"记录数: {num_records}")
            print(f"头部长度: {header_len}")
            print(f"每条记录长度: {record_len}")
            
            # 读取字段描述
            fields = []
            f.seek(32)
            while True:
                field_info = f.read(32)
                if field_info[0] == 0x0D:  # 字段描述终止符
                    break
                
                field_name = field_info[0:11].split(b'\x00')[0].decode('gbk', errors='ignore')
                field_type = chr(field_info[11])
                field_len = field_info[16]
                field_decimal = field_info[17]
                
                fields.append({
                    'name': field_name,
                    'type': field_type,
                    'length': field_len,
                    'decimal': field_decimal
                })
            
            print(f"\n字段列表:")
            for i, field in enumerate(fields):
                print(f"  {i+1}. {field['name']} (类型: {field['type']}, 长度: {field['length']})")
            
            # 读取前几条记录
            print(f"\n前5条记录:")
            f.seek(header_len)
            for i in range(min(5, num_records)):
                record = f.read(record_len)
                print(f"\n记录 {i+1}:")
                
                offset = 1  # 跳过删除标记
                for field in fields:
                    field_data = record[offset:offset + field['length']]
                    offset += field['length']
                    
                    try:
                        value = field_data.decode('gbk', errors='ignore').strip()
                    except:
                        value = field_data
                    
                    print(f"  {field['name']}: {value}")
    
    except Exception as e:
        print(f"读取DBF失败: {e}")
        import traceback
        traceback.print_exc()

print("\n" + "=" * 80)
print("检查完成")
print("=" * 80)
