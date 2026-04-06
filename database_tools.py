"""
数据库交互工具 - 使用SQLite
"""
import sqlite3
import json
import os
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from contextlib import contextmanager


class DatabaseTool:
    """数据库工具 - SQLite实现"""
    
    def __init__(self, db_path: Optional[str] = None):
        """
        初始化数据库工具
        
        Args:
            db_path: SQLite数据库文件路径，默认为 data/risk_assessment.db
        """
        if db_path is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            data_dir = os.path.join(base_dir, 'data')
            os.makedirs(data_dir, exist_ok=True)
            db_path = os.path.join(data_dir, 'risk_assessment.db')
        
        self.db_path = db_path
        self._init_database()
    
    @contextmanager
    def _get_connection(self):
        """获取数据库连接的上下文管理器"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def _init_database(self):
        """初始化数据库表结构"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # 创建评估历史表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS assessment_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    region TEXT NOT NULL,
                    risk_level TEXT NOT NULL,
                    assessment_data TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    model_used TEXT
                )
            ''')
            
            # 创建训练数据表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS training_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    data_type TEXT NOT NULL,
                    content TEXT NOT NULL,
                    source TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_used INTEGER DEFAULT 0
                )
            ''')
            
            # 创建模型表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS models (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    model_name TEXT NOT NULL UNIQUE,
                    model_path TEXT NOT NULL,
                    accuracy REAL,
                    training_samples INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    description TEXT
                )
            ''')
            
            # 创建API调用日志表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS api_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    api_name TEXT NOT NULL,
                    endpoint TEXT,
                    request_data TEXT,
                    response_data TEXT,
                    status_code INTEGER,
                    response_time REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 创建索引
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_assessment_region ON assessment_history(region)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_assessment_date ON assessment_history(created_at)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_training_type ON training_data(data_type)')
    
    def query_data(self, table: str, filters: Optional[Dict[str, Any]] = None, 
                   limit: Optional[int] = None, offset: int = 0) -> List[Dict[str, Any]]:
        """
        查询数据
        
        Args:
            table: 表名
            filters: 查询条件字典
            limit: 返回数量限制
            offset: 偏移量
            
        Returns:
            查询结果列表
        """
        valid_tables = ['assessment_history', 'training_data', 'models', 'api_logs']
        if table not in valid_tables:
            raise ValueError(f"无效的表名: {table}")
        
        query = f"SELECT * FROM {table}"
        params = []
        
        if filters:
            conditions = []
            for key, value in filters.items():
                conditions.append(f"{key} = ?")
                params.append(value)
            if conditions:
                query += " WHERE " + " AND ".join(conditions)
        
        query += " ORDER BY created_at DESC"
        
        if limit:
            query += f" LIMIT {limit}"
            query += f" OFFSET {offset}"
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            results = []
            for row in rows:
                result = dict(row)
                # 尝试解析JSON字段
                for field in ['assessment_data', 'request_data', 'response_data', 'content']:
                    if field in result and result[field]:
                        try:
                            result[field] = json.loads(result[field])
                        except:
                            pass
                results.append(result)
            
            return results
    
    def insert_data(self, table: str, data: Dict[str, Any]) -> int:
        """
        插入数据
        
        Args:
            table: 表名
            data: 要插入的数据字典
            
        Returns:
            插入的记录ID
        """
        valid_tables = ['assessment_history', 'training_data', 'models', 'api_logs']
        if table not in valid_tables:
            raise ValueError(f"无效的表名: {table}")
        
        # 处理JSON字段
        data_to_insert = data.copy()
        for field in ['assessment_data', 'request_data', 'response_data', 'content']:
            if field in data_to_insert and isinstance(data_to_insert[field], (dict, list)):
                data_to_insert[field] = json.dumps(data_to_insert[field], ensure_ascii=False)
        
        columns = list(data_to_insert.keys())
        placeholders = ['?' for _ in columns]
        values = list(data_to_insert.values())
        
        query = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({', '.join(placeholders)})"
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, values)
            return cursor.lastrowid
    
    def update_data(self, table: str, data_id: int, updates: Dict[str, Any]) -> bool:
        """
        更新数据
        
        Args:
            table: 表名
            data_id: 记录ID
            updates: 要更新的字段字典
            
        Returns:
            是否更新成功
        """
        valid_tables = ['assessment_history', 'training_data', 'models', 'api_logs']
        if table not in valid_tables:
            raise ValueError(f"无效的表名: {table}")
        
        # 处理JSON字段
        updates_to_apply = updates.copy()
        for field in ['assessment_data', 'request_data', 'response_data', 'content']:
            if field in updates_to_apply and isinstance(updates_to_apply[field], (dict, list)):
                updates_to_apply[field] = json.dumps(updates_to_apply[field], ensure_ascii=False)
        
        set_clause = ', '.join([f"{key} = ?" for key in updates_to_apply.keys()])
        values = list(updates_to_apply.values()) + [data_id]
        
        query = f"UPDATE {table} SET {set_clause} WHERE id = ?"
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, values)
            return cursor.rowcount > 0
    
    def delete_data(self, table: str, data_id: int) -> bool:
        """
        删除数据
        
        Args:
            table: 表名
            data_id: 记录ID
            
        Returns:
            是否删除成功
        """
        valid_tables = ['assessment_history', 'training_data', 'models', 'api_logs']
        if table not in valid_tables:
            raise ValueError(f"无效的表名: {table}")
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(f"DELETE FROM {table} WHERE id = ?", (data_id,))
            return cursor.rowcount > 0
    
    def save_assessment(self, region: str, risk_level: str, 
                       assessment_data: Dict[str, Any], model_used: str = 'base_model') -> int:
        """
        保存评估结果
        
        Args:
            region: 区域名称
            risk_level: 风险等级
            assessment_data: 评估数据
            model_used: 使用的模型
            
        Returns:
            保存的记录ID
        """
        return self.insert_data('assessment_history', {
            'region': region,
            'risk_level': risk_level,
            'assessment_data': assessment_data,
            'model_used': model_used
        })
    
    def get_assessment_history(self, region: Optional[str] = None, 
                               limit: int = 100) -> List[Dict[str, Any]]:
        """
        获取评估历史
        
        Args:
            region: 区域名称（可选）
            limit: 返回数量限制
            
        Returns:
            评估历史列表
        """
        filters = {}
        if region:
            filters['region'] = region
        return self.query_data('assessment_history', filters, limit=limit)
    
    def save_training_data(self, data_type: str, content: Any, 
                          source: Optional[str] = None) -> int:
        """
        保存训练数据
        
        Args:
            data_type: 数据类型
            content: 数据内容
            source: 数据来源
            
        Returns:
            保存的记录ID
        """
        return self.insert_data('training_data', {
            'data_type': data_type,
            'content': content,
            'source': source
        })
    
    def get_training_data(self, data_type: Optional[str] = None, 
                         unused_only: bool = False, 
                         limit: int = 1000) -> List[Dict[str, Any]]:
        """
        获取训练数据
        
        Args:
            data_type: 数据类型（可选）
            unused_only: 是否只获取未使用的数据
            limit: 返回数量限制
            
        Returns:
            训练数据列表
        """
        filters = {}
        if data_type:
            filters['data_type'] = data_type
        if unused_only:
            filters['is_used'] = 0
        return self.query_data('training_data', filters, limit=limit)
    
    def mark_training_data_used(self, data_ids: List[int]) -> None:
        """
        标记训练数据为已使用
        
        Args:
            data_ids: 数据ID列表
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            for data_id in data_ids:
                cursor.execute("UPDATE training_data SET is_used = 1 WHERE id = ?", (data_id,))
    
    def save_model(self, model_name: str, model_path: str, 
                   accuracy: Optional[float] = None,
                   training_samples: Optional[int] = None,
                   description: Optional[str] = None) -> int:
        """
        保存模型信息
        
        Args:
            model_name: 模型名称
            model_path: 模型路径
            accuracy: 准确率
            training_samples: 训练样本数
            description: 描述
            
        Returns:
            保存的记录ID
        """
        return self.insert_data('models', {
            'model_name': model_name,
            'model_path': model_path,
            'accuracy': accuracy,
            'training_samples': training_samples,
            'description': description
        })
    
    def get_models(self, limit: int = 50) -> List[Dict[str, Any]]:
        """
        获取模型列表
        
        Args:
            limit: 返回数量限制
            
        Returns:
            模型列表
        """
        return self.query_data('models', limit=limit)
    
    def log_api_call(self, api_name: str, endpoint: Optional[str] = None,
                    request_data: Optional[Any] = None,
                    response_data: Optional[Any] = None,
                    status_code: Optional[int] = None,
                    response_time: Optional[float] = None) -> int:
        """
        记录API调用
        
        Args:
            api_name: API名称
            endpoint: 端点
            request_data: 请求数据
            response_data: 响应数据
            status_code: 状态码
            response_time: 响应时间（秒）
            
        Returns:
            保存的记录ID
        """
        return self.insert_data('api_logs', {
            'api_name': api_name,
            'endpoint': endpoint,
            'request_data': request_data,
            'response_data': response_data,
            'status_code': status_code,
            'response_time': response_time
        })
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        获取数据库统计信息
        
        Returns:
            统计信息字典
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            stats = {}
            
            # 评估统计
            cursor.execute("SELECT COUNT(*) FROM assessment_history")
            stats['total_assessments'] = cursor.fetchone()[0]
            
            cursor.execute("SELECT risk_level, COUNT(*) FROM assessment_history GROUP BY risk_level")
            stats['risk_level_distribution'] = dict(cursor.fetchall())
            
            # 训练数据统计
            cursor.execute("SELECT COUNT(*) FROM training_data")
            stats['total_training_data'] = cursor.fetchone()[0]
            
            cursor.execute("SELECT data_type, COUNT(*) FROM training_data GROUP BY data_type")
            stats['training_data_by_type'] = dict(cursor.fetchall())
            
            # 模型统计
            cursor.execute("SELECT COUNT(*) FROM models")
            stats['total_models'] = cursor.fetchone()[0]
            
            # API调用统计
            cursor.execute("SELECT COUNT(*) FROM api_logs")
            stats['total_api_calls'] = cursor.fetchone()[0]
            
            cursor.execute("SELECT api_name, COUNT(*) FROM api_logs GROUP BY api_name")
            stats['api_calls_by_name'] = dict(cursor.fetchall())
            
            return stats


_db_tool_instance: Optional[DatabaseTool] = None


def get_database_tool(db_path: Optional[str] = None) -> DatabaseTool:
    """
    获取数据库工具单例
    
    Args:
        db_path: 数据库路径（可选）
        
    Returns:
        DatabaseTool实例
    """
    global _db_tool_instance
    if _db_tool_instance is None:
        _db_tool_instance = DatabaseTool(db_path)
    return _db_tool_instance
