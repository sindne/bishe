"""
增强系统 - 包含真实LoRA训练、自主迭代、知识图谱和动态评估路线
"""
import sys
import os
import json
import sqlite3
import threading
import time
from datetime import datetime
from typing import Dict, List, Any, Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core import Config, setup_logger
from knowledge_graph import KnowledgeGraphBuilder, KnowledgeGraphStorage
from vector_db import ChromaDBClient, IndexManager

# 延迟导入 RealLoRATrainer，避免在启动时卡住
RealLoRATrainer = None
TrainingDataGenerator = None

def _import_training_modules():
    global RealLoRATrainer, TrainingDataGenerator
    if RealLoRATrainer is None:
        from training import RealLoRATrainer as _RealLoRATrainer
        from training import TrainingDataGenerator as _TrainingDataGenerator
        RealLoRATrainer = _RealLoRATrainer
        TrainingDataGenerator = _TrainingDataGenerator


class EnhancedRiskAssessmentSystem:
    """增强的风险评估系统"""
    
    def __init__(self):
        self.db_path = "./data/risk_assessment.db"
        self.kg_storage = KnowledgeGraphStorage()
        self.vector_db_client = None
        self.lora_trainer = None
        self.data_generator = None
        self.iteration_thread = None
        self.is_running = False
        self.logger = setup_logger("enhanced_system")
        self._init_database()
        self._init_components()
    
    def _init_database(self):
        """初始化SQLite数据库"""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS assessments (
                id TEXT PRIMARY KEY,
                region TEXT NOT NULL,
                risk_level TEXT,
                factors TEXT,
                explanation TEXT,
                coordinates TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS training_iterations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                iteration_num INTEGER NOT NULL,
                model_name TEXT,
                samples_count INTEGER,
                metrics TEXT,
                status TEXT,
                started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS assessment_routes (
                id TEXT PRIMARY KEY,
                region TEXT NOT NULL,
                tools_used TEXT,
                factor_weights TEXT,
                workflow_steps TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
        self.logger.info("数据库初始化完成")
    
    def _init_components(self):
        """初始化组件"""
        self.vector_db_client = ChromaDBClient(
            persist_directory=Config.CHROMA_PERSIST_DIR,
            collection_name=Config.CHROMA_COLLECTION_NAME
        )
        
        try:
            from training import LoRATrainer
            self.lora_trainer = LoRATrainer()
            from training import TrainingDataGenerator
            self.data_generator = TrainingDataGenerator()
            self.logger.info("训练组件初始化成功")
        except Exception as e:
            self.logger.error(f"训练组件初始化失败: {e}")
            import traceback
            traceback.print_exc()
            self.lora_trainer = None
            self.data_generator = None
        
        self.logger.info("系统组件初始化完成")
    
    def save_assessment(self, assessment_data: Dict[str, Any]) -> str:
        """保存评估结果到数据库"""
        assessment_id = f"assess_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO assessments (id, region, risk_level, factors, explanation, coordinates)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            assessment_id,
            assessment_data.get('region', ''),
            assessment_data.get('risk_level', ''),
            json.dumps(assessment_data.get('factors', []), ensure_ascii=False),
            assessment_data.get('explanation', ''),
            json.dumps(assessment_data.get('coordinates', []), ensure_ascii=False)
        ))
        
        conn.commit()
        conn.close()
        self.logger.info(f"评估结果已保存: {assessment_id}")
        return assessment_id
    
    def get_assessment_history(self, region: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        """获取评估历史"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        if region:
            cursor.execute('''
                SELECT id, region, risk_level, factors, explanation, created_at
                FROM assessments WHERE region = ? ORDER BY created_at DESC LIMIT ?
            ''', (region, limit))
        else:
            cursor.execute('''
                SELECT id, region, risk_level, factors, explanation, created_at
                FROM assessments ORDER BY created_at DESC LIMIT ?
            ''', (limit,))
        
        results = []
        for row in cursor.fetchall():
            results.append({
                'id': row[0],
                'region': row[1],
                'risk_level': row[2],
                'factors': json.loads(row[3]) if row[3] else [],
                'explanation': row[4],
                'created_at': row[5]
            })
        
        conn.close()
        return results
    
    def generate_dynamic_assessment_route(self, region: str, deepseek_client) -> Dict[str, Any]:
        """
        使用DeepSeek动态生成评估路线
        包括：使用的工具库、风险因素权重、工作流步骤
        """
        system_prompt = '''你是一个专业的低空空域风险评估路线规划专家。
请根据输入的区域名称，动态规划风险评估路线。

返回JSON格式，包含以下内容：
{
    "tools": ["工具1", "工具2", ...],
    "factor_weights": {
        "人口密度": 20,
        "建筑物密度": 18,
        ...
    },
    "workflow_steps": [
        {
            "step": 1,
            "action": "步骤描述",
            "tool": "使用的工具"
        },
        ...
    ]
}

可用工具包括：
- 高德地图API: 获取行政区划、地理编码、天气、交通数据
- 知识图谱: 查询基础设施、敏感区域信息
- 向量数据库: 检索空域专业知识
- DeepSeek分析: 智能评估风险
'''
        
        user_prompt = f"请为区域'{region}'规划一条动态的风险评估路线。"
        
        default_tools = ['高德地图API', '知识图谱', '向量数据库']
        default_factor_weights = {
            '人口密度': 20,
            '建筑物密度': 18,
            '空中交通': 17,
            '天气条件': 15,
            '与市中心距离': 12,
            '地形复杂度': 10,
            '建筑物高度': 8
        }
        default_workflow_steps = [
            {'step': 1, 'action': '获取区域地理边界', 'tool': '高德地图API'},
            {'step': 2, 'action': '查询区域敏感设施', 'tool': '知识图谱'},
            {'step': 3, 'action': '检索空域专业知识', 'tool': '向量数据库'},
            {'step': 4, 'action': 'DeepSeek智能分析', 'tool': 'DeepSeek分析'},
            {'step': 5, 'action': '生成风险评估结果', 'tool': '综合评估'}
        ]
        
        try:
            from main import call_deepseek_api
            result, _ = call_deepseek_api(system_prompt, user_prompt, max_tokens=2000)
            
            if result:
                route = {
                    'id': f"route_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                    'region': region,
                    'tools': result.get('tools', default_tools) or default_tools,
                    'factor_weights': result.get('factor_weights', default_factor_weights) or default_factor_weights,
                    'workflow_steps': result.get('workflow_steps', default_workflow_steps) or default_workflow_steps,
                    'created_at': datetime.now().isoformat()
                }
                
                self._save_assessment_route(route)
                return route
        except Exception as e:
            self.logger.error(f"生成动态评估路线失败: {e}")
        
        return {
            'id': f"route_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            'region': region,
            'tools': default_tools,
            'factor_weights': default_factor_weights,
            'workflow_steps': default_workflow_steps,
            'created_at': datetime.now().isoformat()
        }
    
    def _save_assessment_route(self, route: Dict[str, Any]):
        """保存评估路线"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO assessment_routes 
            (id, region, tools_used, factor_weights, workflow_steps)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            route['id'],
            route['region'],
            json.dumps(route['tools'], ensure_ascii=False),
            json.dumps(route['factor_weights'], ensure_ascii=False),
            json.dumps(route['workflow_steps'], ensure_ascii=False)
        ))
        
        conn.commit()
        conn.close()
    
    def get_knowledge_graph_tree(self, region: Optional[str] = None) -> Dict[str, Any]:
        """
        获取知识图谱的树状图展示结构 - 使用动态构建器为当前区域构建
        """
        try:
            from knowledge_graph.dynamic_builder import get_dynamic_builder
            
            target_region = region or '武汉'
            print(f"为区域'{target_region}'构建动态知识图谱树状图...")
            
            dynamic_builder = get_dynamic_builder()
            kg = dynamic_builder.build_for_city(target_region, use_llm=False)
        except Exception as e:
            print(f"使用动态构建器失败: {e}，回退到存储的知识图谱")
            kg = self.kg_storage.load()
        
        if not kg:
            return {
                'name': '知识图谱',
                'children': []
            }
        
        tree = {
            'name': '空域风险评估知识图谱',
            'children': []
        }
        
        entity_type_map = {
            'airspace_region': {'name': '空域区域', 'children': []},
            'risk_factor': {'name': '风险因素', 'children': []},
            'infrastructure': {'name': '基础设施', 'children': []},
            'sensitive_area': {'name': '敏感区域', 'children': []},
            'weather_data': {'name': '天气数据', 'children': []}
        }
        
        entities_list = []
        if hasattr(kg, 'entities'):
            if isinstance(kg.entities, dict):
                entities_list = list(kg.entities.values())
            else:
                entities_list = kg.entities
        
        for entity in entities_list:
            try:
                if hasattr(entity, 'to_dict'):
                    entity_dict = entity.to_dict()
                else:
                    entity_dict = entity
                
                etype = entity_dict.get('entity_type', 'UNKNOWN')
                ename = entity_dict.get('name', '未命名')
                
                if etype in entity_type_map:
                    entity_type_map[etype]['children'].append({
                        'name': ename,
                        'properties': entity_dict.get('properties', {})
                    })
            except Exception as e:
                print(f"处理实体出错: {e}")
                continue
        
        for etype_data in entity_type_map.values():
            if etype_data['children']:
                tree['children'].append(etype_data)
        
        return tree
    
    def start_autonomous_iteration(self, num_iterations: int = 3):
        """
        启动自主迭代训练
        """
        if self.is_running:
            self.logger.warning("迭代训练已在运行中")
            return False
        
        if self.lora_trainer is None:
            self.logger.warning("训练组件未初始化，无法启动训练")
            return False
        
        self.is_running = True
        self.iteration_thread = threading.Thread(
            target=self._autonomous_iteration_loop,
            args=(num_iterations,)
        )
        self.iteration_thread.start()
        self.logger.info(f"已启动自主迭代训练，共 {num_iterations} 轮")
        return True
    
    def _autonomous_iteration_loop(self, num_iterations: int):
        """自主迭代训练主循环 - 简化版"""
        try:
            for iteration in range(1, num_iterations + 1):
                if not self.is_running:
                    break
                
                self.logger.info(f"=== 开始第 {iteration}/{num_iterations} 轮迭代 ===")
                print(f"\n=== 第 {iteration}/{num_iterations} 轮迭代 ===")
                
                iteration_id = self._record_iteration_start(iteration)
                
                try:
                    print(f"[步骤 1/3] 生成训练数据...")
                    training_data = self._generate_iteration_training_data(iteration)
                    print(f"  [OK] 生成了 {len(training_data)} 条训练数据")
                    
                    if training_data:
                        print(f"[步骤 2/3] 开始训练...")
                        
                        if self.lora_trainer:
                            model_path = self.lora_trainer.train(
                                training_data,
                                model_name=f"iter_{iteration}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                            )
                            print(f"  [OK] 训练完成，模型: {model_path}")
                        else:
                            print("  [WARNING] 训练器未初始化，跳过训练")
                            model_path = None
                        
                        self._record_iteration_complete(
                            iteration_id,
                            model_path,
                            len(training_data),
                            'completed'
                        )
                        
                        self.logger.info(f"第 {iteration} 轮迭代完成")
                        print(f"[OK] 第 {iteration} 轮迭代完成")
                    else:
                        self.logger.warning(f"第 {iteration} 轮迭代没有生成训练数据")
                        print(f"[WARNING] 第 {iteration} 轮迭代没有生成训练数据")
                        self._record_iteration_complete(
                            iteration_id,
                            None,
                            0,
                            'no_data'
                        )
                
                except Exception as e:
                    self.logger.error(f"第 {iteration} 轮迭代出错: {e}")
                    print(f"✗ 第 {iteration} 轮迭代出错: {e}")
                    import traceback
                    traceback.print_exc()
                    self._record_iteration_complete(
                        iteration_id,
                        None,
                        0,
                        'error'
                    )
                
                if iteration < num_iterations:
                    print(f"\n等待 3 秒后开始下一轮...")
                    time.sleep(3)
            
            self.logger.info("=== 自主迭代训练全部完成 ===")
            print("\n=== 自主迭代训练全部完成 ===")
        
        except Exception as e:
            self.logger.error(f"自主迭代训练出错: {e}")
            print(f"\n✗ 自主迭代训练出错: {e}")
            import traceback
            traceback.print_exc()
        
        finally:
            self.is_running = False
            print("\n训练线程已结束")
    
    def _record_iteration_start(self, iteration_num: int) -> int:
        """记录迭代开始"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO training_iterations (iteration_num, status)
            VALUES (?, ?)
        ''', (iteration_num, 'running'))
        
        conn.commit()
        iteration_id = cursor.lastrowid
        conn.close()
        return iteration_id
    
    def _record_iteration_complete(self, iteration_id: int, model_name: Optional[str], 
                                    samples_count: int, status: str):
        """记录迭代完成"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE training_iterations
            SET model_name = ?, samples_count = ?, status = ?, completed_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (model_name, samples_count, status, iteration_id))
        
        conn.commit()
        conn.close()
    
    def _generate_iteration_training_data(self, iteration: int) -> List[Dict[str, Any]]:
        """为当前迭代生成训练数据 - 使用简单可靠的生成器"""
        self.logger.info(f"=== 开始第 {iteration} 轮训练数据生成 ===")
        
        try:
            from training.simple_data_generator import SimpleTrainingDataGenerator
            
            generator = SimpleTrainingDataGenerator()
            
            num_samples = 50 + (iteration - 1) * 10
            training_data = generator.generate_training_data(num_samples=num_samples)
            
            self.logger.info(f"=== 第 {iteration} 轮完成: 共生成 {len(training_data)} 条训练数据 ===")
            
            return training_data
            
        except Exception as e:
            self.logger.error(f"生成训练数据失败: {e}")
            import traceback
            traceback.print_exc()
            
            self.logger.warning("使用备用数据生成方案...")
            return self._generate_fallback_training_data(iteration)
    
    def _generate_fallback_training_data(self, iteration: int) -> List[Dict[str, Any]]:
        """生成备用训练数据"""
        fallback_data = []
        regions = ['武汉', '北京', '上海', '广州', '深圳']
        risk_levels = ['低风险', '较低风险', '中等风险', '较高风险', '高风险']
        
        for idx, region in enumerate(regions):
            for risk_level in risk_levels:
                fallback_data.append({
                    'type': 'conversation',
                    'messages': [
                        {'role': 'user', 'content': f'请评估{region}的低空空域风险'},
                        {'role': 'assistant', 'content': f'{region}的低空空域风险等级为{risk_level}。主要考虑因素包括人口密度、建筑物高度、天气条件等。建议飞行前仔细核查空域限制，确保安全。'}
                    ],
                    'quality_score': 0.7
                })
        
        self.logger.info(f"备用数据生成完成: {len(fallback_data)} 条")
        return fallback_data
    
    def _collect_real_region_data(self, region: str, iteration: int) -> List[Dict[str, Any]]:
        """收集真实区域数据 - 使用高德地图API等网络工具"""
        from main import (
            get_administrative_district_multi, 
            get_weather_data,
            get_traffic_data,
            get_city_specific_factors,
            evaluate_region
        )
        
        region_data = []
        
        try:
            self.logger.info(f"  - 获取{region}行政区划数据...")
            district_data, _ = get_administrative_district_multi(region, subdistrict=1)
            
            self.logger.info(f"  - 获取{region}天气数据...")
            weather = get_weather_data(region)
            
            self.logger.info(f"  - 获取{region}交通数据...")
            try:
                traffic_json = get_traffic_data(region)
                traffic = json.loads(traffic_json) if traffic_json else None
            except:
                traffic = None
            
            self.logger.info(f"  - 获取{region}定制评估因素...")
            factors_result = get_city_specific_factors(region)
            factors = factors_result.get('factors', [])
            
            self.logger.info(f"  - 执行{region}实际风险评估...")
            assessment_result = evaluate_region(region)
            risk_areas = assessment_result.get('risk_data', {}).get('risk_areas', [])
            
            for idx, area in enumerate(risk_areas[:5]):
                area_name = area.get('name', f'{region}区域{idx+1}')
                risk_level = area.get('level', '中等风险')
                explanation = area.get('explanation', '')
                key_factors = area.get('key_factors', [])
                
                case = {
                    'id': f'real_{region}_{idx}_{datetime.now().strftime("%Y%m%d_%H%M%S")}',
                    'type': 'risk_assessment',
                    'region': region,
                    'area_name': area_name,
                    'risk_level': risk_level,
                    'factors': factors,
                    'key_factors': key_factors,
                    'explanation': explanation,
                    'weather_data': weather,
                    'traffic_data': traffic,
                    'district_data': district_data,
                    'coordinates': area.get('coordinates', []),
                    'iteration': iteration,
                    'source': 'real_assessment',
                    'created_at': datetime.now().isoformat()
                }
                region_data.append(case)
            
            conversation_cases = self._generate_conversation_cases(
                region, factors, weather, traffic, risk_areas, iteration
            )
            region_data.extend(conversation_cases)
            
        except Exception as e:
            self.logger.error(f"收集{region}真实数据出错: {e}")
            import traceback
            traceback.print_exc()
        
        return region_data
    
    def _generate_conversation_cases(
        self, 
        region: str, 
        factors: List[Dict], 
        weather: Dict, 
        traffic: Dict, 
        risk_areas: List[Dict],
        iteration: int
    ) -> List[Dict[str, Any]]:
        """生成对话式训练数据"""
        conversations = []
        
        query_templates = [
            {
                'query': f'请评估{region}的低空空域风险',
                'type': 'general_assessment'
            },
            {
                'query': f'{region}今天的天气对低空飞行有什么影响？',
                'type': 'weather_focus'
            },
            {
                'query': f'在{region}进行无人机飞行需要考虑哪些风险因素？',
                'type': 'factors_inquiry'
            },
            {
                'query': f'{region}哪些区域属于高风险区域？为什么？',
                'type': 'high_risk_areas'
            }
        ]
        
        for template in query_templates:
            try:
                assistant_response = self._generate_assistant_response(
                    template['type'], region, factors, weather, traffic, risk_areas
                )
                
                conv_case = {
                    'id': f'conv_{region}_{template["type"]}_{datetime.now().strftime("%Y%m%d_%H%M%S_%f")}',
                    'type': 'conversation',
                    'messages': [
                        {'role': 'user', 'content': template['query']},
                        {'role': 'assistant', 'content': assistant_response}
                    ],
                    'region': region,
                    'iteration': iteration,
                    'source': 'generated_conversation',
                    'created_at': datetime.now().isoformat()
                }
                conversations.append(conv_case)
                
            except Exception as e:
                self.logger.warning(f"生成对话案例失败: {e}")
                continue
        
        return conversations
    
    def _generate_assistant_response(
        self,
        response_type: str,
        region: str,
        factors: List[Dict],
        weather: Dict,
        traffic: Dict,
        risk_areas: List[Dict]
    ) -> str:
        """生成智能助手回复"""
        
        if response_type == 'general_assessment':
            factor_names = [f.get('name', '') for f in factors[:3]]
            high_risk_areas = [a.get('name', '') for a in risk_areas if a.get('level') in ['高风险', '较高风险']][:3]
            
            return f"""根据综合分析，{region}的低空空域风险评估如下：

主要风险因素：{', '.join(factor_names)}

天气状况：{weather.get('condition', '未知')}，气温{weather.get('temperature', 'N/A')}，能见度{weather.get('visibility', 'N/A')}

高风险区域：{', '.join(high_risk_areas) if high_risk_areas else '无特别高风险区域'}

建议：飞行前请仔细核查空域限制，避开人口密集区域和敏感设施。"""
        
        elif response_type == 'weather_focus':
            return f"""{region}当前天气：{weather.get('condition', '未知')}
气温：{weather.get('temperature', 'N/A')}
风速：{weather.get('wind_speed', 'N/A')}
能见度：{weather.get('visibility', 'N/A')}
湿度：{weather.get('humidity', 'N/A')}

对低空飞行的影响：
{'能见度良好，适合飞行' if '晴' in weather.get('condition', '') or '多云' in weather.get('condition', '') else '能见度较低，建议谨慎飞行'}
{'风速适中' if '级' in str(weather.get('wind_speed', '')) and int(str(weather.get('wind_speed', '')).split('级')[0]) < 5 else '风速较大，建议暂缓飞行'}"""
        
        elif response_type == 'factors_inquiry':
            factor_list = '\n'.join([f"- {f.get('name', '')}（权重{f.get('weight', 0)}）：{f.get('description', '')}" for f in factors[:5]])
            return f"""在{region}进行无人机飞行需要考虑以下关键风险因素：

{factor_list}

请根据具体飞行区域和高度，重点关注上述因素的变化情况。"""
        
        elif response_type == 'high_risk_areas':
            high_risk_list = [a for a in risk_areas if a.get('level') in ['高风险', '较高风险']]
            if not high_risk_list:
                return f"{region}目前没有特别标注的高风险区域，但仍需注意人口密集区和敏感设施附近的飞行安全。"
            
            area_details = '\n'.join([f"- {a.get('name', '未知')}：{a.get('explanation', '无说明')}" for a in high_risk_list[:5]])
            return f"""{region}的高风险区域包括：

{area_details}

这些区域通常由于人口密集、存在敏感设施或建筑高度等原因，对低空飞行安全构成较大威胁，建议避开或获得特别许可后飞行。"""
        
        return "感谢您的咨询，我将为您提供专业的低空空域风险评估服务。"
    
    def _clean_training_data(self, raw_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """数据清洗 - 过滤无效数据，标准化格式"""
        self.logger.info(f"  - 开始数据清洗，原始数据量: {len(raw_data)}")
        
        cleaned = []
        
        for item in raw_data:
            try:
                if not self._validate_data_item(item):
                    continue
                
                standardized = self._standardize_data_item(item)
                cleaned.append(standardized)
                
            except Exception as e:
                self.logger.warning(f"清洗数据项失败: {e}")
                continue
        
        self.logger.info(f"  - 数据清洗完成，有效数据量: {len(cleaned)}")
        return cleaned
    
    def _validate_data_item(self, item: Dict[str, Any]) -> bool:
        """验证数据项有效性"""
        if not item:
            return False
        
        item_type = item.get('type', '')
        
        if item_type == 'risk_assessment':
            required_fields = ['region', 'risk_level', 'explanation']
            for field in required_fields:
                if not item.get(field):
                    return False
            return True
        
        elif item_type == 'conversation':
            messages = item.get('messages', [])
            if len(messages) < 2:
                return False
            return True
        
        return False
    
    def _standardize_data_item(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """标准化数据项格式"""
        standardized = item.copy()
        
        if 'created_at' not in standardized:
            standardized['created_at'] = datetime.now().isoformat()
        
        if 'quality_score' not in standardized:
            standardized['quality_score'] = self._calculate_quality_score(standardized)
        
        return standardized
    
    def _calculate_quality_score(self, item: Dict[str, Any]) -> float:
        """计算数据质量分数"""
        score = 0.5
        
        item_type = item.get('type', '')
        
        if item_type == 'risk_assessment':
            if item.get('weather_data'):
                score += 0.1
            if item.get('traffic_data'):
                score += 0.1
            if item.get('coordinates') and len(item.get('coordinates', [])) > 0:
                score += 0.1
            if item.get('source') == 'real_assessment':
                score += 0.2
        
        elif item_type == 'conversation':
            messages = item.get('messages', [])
            if len(messages) >= 2:
                score += 0.1
            if len(str(messages[-1].get('content', ''))) > 100:
                score += 0.2
        
        return min(1.0, score)
    
    def _deduplicate_training_data(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """去重训练数据"""
        seen = set()
        deduplicated = []
        
        for item in data:
            item_key = self._get_data_item_key(item)
            
            if item_key not in seen:
                seen.add(item_key)
                deduplicated.append(item)
        
        if len(data) != len(deduplicated):
            self.logger.info(f"  - 去重完成: 移除了 {len(data) - len(deduplicated)} 条重复数据")
        
        return deduplicated
    
    def _get_data_item_key(self, item: Dict[str, Any]) -> str:
        """获取数据项的唯一键"""
        item_type = item.get('type', '')
        
        if item_type == 'risk_assessment':
            return f"ra_{item.get('region', '')}_{item.get('area_name', '')}_{item.get('risk_level', '')}"
        elif item_type == 'conversation':
            messages = item.get('messages', [])
            user_query = messages[0].get('content', '')[:50] if messages else ''
            return f"conv_{item.get('region', '')}_{hash(user_query)}"
        
        return f"unknown_{hash(str(item))}"
    
    def _format_for_training(self, cleaned_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """格式化为训练所需格式"""
        formatted = []
        
        for item in cleaned_data:
            try:
                item_type = item.get('type', '')
                
                if item_type == 'risk_assessment':
                    formatted_item = self._format_risk_assessment_for_training(item)
                    if formatted_item:
                        formatted.append(formatted_item)
                
                elif item_type == 'conversation':
                    formatted_item = self._format_conversation_for_training(item)
                    if formatted_item:
                        formatted.append(formatted_item)
            
            except Exception as e:
                self.logger.warning(f"格式化数据项失败: {e}")
                continue
        
        return formatted
    
    def _format_risk_assessment_for_training(self, item: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """格式化风险评估数据为训练格式"""
        region = item.get('region', '')
        area_name = item.get('area_name', '')
        risk_level = item.get('risk_level', '')
        explanation = item.get('explanation', '')
        factors = item.get('factors', [])
        key_factors = item.get('key_factors', [])
        
        user_query = f"请评估{region}{'的' + area_name if area_name else ''}低空空域风险"
        
        factor_str = '\n'.join([f"- {f.get('name', '')}: {f.get('weight', 0)}分" for f in factors[:5]])
        
        assistant_response = f"""风险等级：{risk_level}

主要风险因素：{', '.join(key_factors) if key_factors else '综合评估'}

评估说明：{explanation}

因素权重：
{factor_str}"""
        
        return {
            'type': 'conversation',
            'messages': [
                {'role': 'user', 'content': user_query},
                {'role': 'assistant', 'content': assistant_response}
            ],
            'quality_score': item.get('quality_score', 0.5)
        }
    
    def _format_conversation_for_training(self, item: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """格式化对话数据为训练格式"""
        return {
            'type': 'conversation',
            'messages': item.get('messages', []),
            'quality_score': item.get('quality_score', 0.5)
        }
    
    def stop_autonomous_iteration(self):
        """停止自主迭代训练"""
        self.is_running = False
        if self.iteration_thread and self.iteration_thread.is_alive():
            self.iteration_thread.join(timeout=5)
        self.logger.info("自主迭代训练已停止")
    
    def get_iteration_history(self) -> List[Dict[str, Any]]:
        """获取迭代历史"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, iteration_num, model_name, samples_count, status, started_at, completed_at
            FROM training_iterations ORDER BY started_at DESC
        ''')
        
        results = []
        for row in cursor.fetchall():
            results.append({
                'id': row[0],
                'iteration_num': row[1],
                'model_name': row[2],
                'samples_count': row[3],
                'status': row[4],
                'started_at': row[5],
                'completed_at': row[6]
            })
        
        conn.close()
        return results
    
    def get_system_status(self) -> Dict[str, Any]:
        """获取系统状态 - 包含详细的训练进度"""
        training_status = {}
        trained_models = []
        model_available_locally = False
        
        if self.lora_trainer:
            try:
                training_status = self.lora_trainer.get_training_status()
            except:
                training_status = {}
            try:
                trained_models = self.lora_trainer.list_trained_models()
            except:
                trained_models = []
            model_available_locally = training_status.get('model_available_locally', False) if training_status else False
        
        return {
            'is_running': self.is_running,
            'database_path': self.db_path,
            'vector_db_count': self.vector_db_client.count() if self.vector_db_client else 0,
            'trained_models': trained_models,
            'iteration_history': self.get_iteration_history()[-10:],
            'training_status': training_status,
            'model_available_locally': model_available_locally
        }


_enhanced_system = None
_enhanced_system_lock = threading.Lock()


def get_enhanced_system() -> EnhancedRiskAssessmentSystem:
    """获取增强系统单例"""
    global _enhanced_system
    
    with _enhanced_system_lock:
        if _enhanced_system is None:
            _enhanced_system = EnhancedRiskAssessmentSystem()
        return _enhanced_system
