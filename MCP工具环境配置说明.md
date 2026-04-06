# 低空空域风险评估系统 - MCP工具环境配置说明

## 概述

本系统已集成真实可用的国内网络工具库与数据库，所有工具均可被大模型调用并产生真实成果。

## 目录

1. [快速开始](#快速开始)
2. [依赖安装](#依赖安装)
3. [API密钥配置](#api密钥配置)
4. [MCP工具说明](#mcp工具说明)
5. [数据库使用](#数据库使用)
6. [常见问题](#常见问题)

---

## 快速开始

### 1. 安装依赖

#### Windows系统（PowerShell）
```powershell
# 运行安装脚本（使用清华镜像源）
.\install_with_tsinghua_mirror.ps1
```

#### Linux/macOS系统（Bash）
```bash
# 运行安装脚本（使用清华镜像源）
chmod +x install_with_tsinghua_mirror.sh
./install_with_tsinghua_mirror.sh
```

#### 手动安装
```bash
# 设置清华镜像源
pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple

# 升级pip
python -m pip install --upgrade pip

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置API密钥

```bash
# 复制配置示例文件
cp .env.example .env

# 编辑.env文件，填写实际的API密钥
# Windows: 用记事本或VS Code打开
# Linux/macOS: vim .env 或 nano .env
```

### 3. 启动系统

```bash
python main.py
```

---

## 依赖安装

### 核心依赖包

| 包名 | 版本要求 | 用途 |
|------|---------|------|
| flask | >=3.0.0 | Web服务框架 |
| numpy | >=1.24.0 | 数值计算 |
| pandas | >=2.0.0 | 数据分析 |
| torch | >=2.0.0 | 深度学习框架 |
| transformers | >=4.36.0 | 大模型库 |
| peft | >=0.7.0 | LoRA微调 |
| chromadb | >=0.4.0 | 向量数据库 |
| psutil | >=5.9.0 | 系统监控 |
| geopandas | >=0.14.0 | 地理空间处理 |
| shapely | >=2.0.0 | 几何计算 |
| python-dotenv | >=1.0.0 | 环境配置 |

### 清华镜像源说明

系统默认使用清华大学镜像源：
- PyPI镜像：`https://pypi.tuna.tsinghua.edu.cn/simple`
- Hugging Face镜像：`https://hf-mirror.com`

### 其他国内镜像源（备用）

如果清华镜像源无法访问，可以尝试以下镜像源：

```bash
# 阿里云
pip config set global.index-url https://mirrors.aliyun.com/pypi/simple/

# 中科大
pip config set global.index-url https://pypi.mirrors.ustc.edu.cn/simple/

# 豆瓣
pip config set global.index-url https://pypi.douban.com/simple/
```

---

## API密钥配置

### 必需的API密钥

#### 1. 高德地图API密钥
- **获取地址**：https://lbs.amap.com/
- **用途**：获取行政区划边界、地理编码、天气数据、交通数据
- **配置项**：`AMAP_KEY`

注册步骤：
1. 访问高德开放平台
2. 注册账号并登录
3. 创建应用，选择"Web服务"类型
4. 获取Key并配置到.env文件

#### 2. DeepSeek API密钥
- **获取地址**：https://platform.deepseek.com/
- **用途**：大模型推理、数据分析
- **配置项**：`DEEPSEEK_KEY`

注册步骤：
1. 访问DeepSeek开放平台
2. 注册账号并登录
3. 在API Keys页面创建新的API Key
4. 配置到.env文件

### 可选的API密钥

#### 3. 百度地图API密钥（备用）
- **获取地址**：https://lbsyun.baidu.com/
- **用途**：备用地图API，高德地图失败时使用
- **配置项**：`BAIDU_MAP_KEY`

#### 4. 腾讯地图API密钥（备用）
- **获取地址**：https://lbs.qq.com/
- **用途**：备用地图API，前两个失败时使用
- **配置项**：`TENCENT_MAP_KEY`

#### 5. 和风天气API密钥（可选）
- **获取地址**：https://dev.qweather.com/
- **用途**：获取更详细的天气数据
- **配置项**：`QWEATHER_KEY`

### 配置验证

启动系统后，可以通过以下方式验证配置：

```python
from core import get_config_manager

config = get_config_manager()

# 检查必需配置
missing = config.get_missing_required_configs()
if missing:
    print(f"缺失的配置：{missing}")
else:
    print("所有必需配置已就绪")

# 查看所有配置（敏感信息会被隐藏）
print(config.get_all_configs(include_sensitive=False))
```

---

## MCP工具说明

### 1. DatabaseTool - 数据库工具

**功能**：
- 评估历史记录存储
- 训练数据管理
- 模型信息保存
- API调用日志

**使用示例**：

```python
from mcp_tools import get_database_tool

db = get_database_tool()

# 保存评估结果
db.save_assessment(
    region="武汉",
    risk_level="中等风险",
    assessment_data={"factors": ["人口密度", "建筑物密度"]},
    model_used="lora_model_v1"
)

# 获取评估历史
history = db.get_assessment_history(region="武汉", limit=10)

# 保存训练数据
db.save_training_data(
    data_type="risk_assessment",
    content={"region": "北京", "risk_level": "高风险"},
    source="manual"
)

# 获取统计信息
stats = db.get_statistics()
print(stats)
```

### 2. MonitoringTool - 监控工具

**功能**：
- CPU、内存、磁盘使用率监控
- 网络IO统计
- API调用统计
- 系统告警

**使用示例**：

```python
from mcp_tools import get_monitoring_tool

monitor = get_monitoring_tool()

# 收集系统指标
metrics = monitor.collect_metrics()
print(f"CPU使用率: {metrics['cpu_usage']}%")
print(f"内存使用率: {metrics['memory_usage']}%")

# 记录API调用
monitor.record_api_call(response_time=0.5)

# 检查系统健康
health = monitor.check_health()
print(f"系统状态: {health['status']}")

# 获取告警
alerts = monitor.get_alerts(severity="warning")
```

### 3. AnalyticsTool - 分析工具

**功能**：
- 风险趋势分析
- 区域对比分析
- 模型性能分析
- 报告生成

**使用示例**：

```python
from mcp_tools import get_analytics_tool

analytics = get_analytics_tool()

# 分析风险趋势
trends = analytics.analyze_risk_trends(region="武汉", days=30)
print(trends)

# 对比多个区域
comparison = analytics.compare_regions(
    regions=["北京", "上海", "武汉"],
    days=30
)

# 生成报告
history = get_database_tool().get_assessment_history()
report = analytics.generate_report(history, report_type="risk")
print(report)
```

### 4. 多地图API工具

**功能**：
- 统一管理高德、百度、腾讯地图API
- 自动降级策略
- 缓存机制

**使用示例**：

```python
from mcp_tools.multi_map_api import get_multi_map_api
from core import get_config_manager

config = get_config_manager()

multi_map = get_multi_map_api(
    amap_key=config.amap_key,
    baidu_key=config.baidu_map_key,
    tencent_key=config.tencent_map_key
)

# 获取行政区划边界
result, api_used = multi_map.get_administrative_boundary(
    keywords="武汉",
    subdistrict=1,
    extensions="all"
)

print(f"使用API: {api_used}")
print(f"区域名称: {result['name']}")
```

---

## 数据库使用

### 数据库表结构

系统使用SQLite数据库，包含以下表：

#### 1. assessment_history - 评估历史表
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键 |
| region | TEXT | 区域名称 |
| risk_level | TEXT | 风险等级 |
| assessment_data | TEXT | 评估数据（JSON） |
| created_at | TIMESTAMP | 创建时间 |
| model_used | TEXT | 使用的模型 |

#### 2. training_data - 训练数据表
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键 |
| data_type | TEXT | 数据类型 |
| content | TEXT | 数据内容（JSON） |
| source | TEXT | 数据来源 |
| created_at | TIMESTAMP | 创建时间 |
| is_used | INTEGER | 是否已使用 |

#### 3. models - 模型表
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键 |
| model_name | TEXT | 模型名称（唯一） |
| model_path | TEXT | 模型路径 |
| accuracy | REAL | 准确率 |
| training_samples | INTEGER | 训练样本数 |
| created_at | TIMESTAMP | 创建时间 |
| description | TEXT | 描述 |

#### 4. api_logs - API调用日志表
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键 |
| api_name | TEXT | API名称 |
| endpoint | TEXT | 端点 |
| request_data | TEXT | 请求数据（JSON） |
| response_data | TEXT | 响应数据（JSON） |
| status_code | INTEGER | 状态码 |
| response_time | REAL | 响应时间（秒） |
| created_at | TIMESTAMP | 创建时间 |

### 数据库位置

默认位置：`./data/risk_assessment.db`

可通过.env文件中的`DATABASE_PATH`配置项自定义路径。

### 数据库备份与恢复

```python
import shutil
import os

# 备份数据库
db_path = "./data/risk_assessment.db"
backup_path = f"./data/backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
shutil.copy2(db_path, backup_path)

# 恢复数据库
shutil.copy2(backup_path, db_path)
```

---

## 常见问题

### Q1: 安装依赖时速度很慢怎么办？

A: 确保已配置清华镜像源：
```bash
pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple
```

如果仍慢，可以尝试：
- 检查网络连接
- 临时使用其他镜像源（阿里云、中科大等）
- 分批安装依赖包

### Q2: 如何验证API密钥是否有效？

A: 可以运行简单测试：

```python
from core import get_config_manager
from mcp_tools.multi_map_api import get_multi_map_api

config = get_config_manager()

# 测试高德地图API
if config.amap_key:
    multi_map = get_multi_map_api(amap_key=config.amap_key)
    result, api_used = multi_map.get_administrative_boundary("北京", 0, "base")
    if result:
        print("高德地图API密钥有效")
    else:
        print("高德地图API密钥无效或调用失败")
```

### Q3: 数据库文件过大怎么办？

A: 可以定期清理旧数据：

```python
from mcp_tools import get_database_tool
from datetime import datetime, timedelta

db = get_database_tool()

# 清理30天前的API日志
# （需要在DatabaseTool中添加清理方法）
```

或者使用SQLite的VACUUM命令优化数据库：

```python
import sqlite3

conn = sqlite3.connect("./data/risk_assessment.db")
conn.execute("VACUUM")
conn.close()
```

### Q4: 如何在生产环境中部署？

A: 生产环境建议：
1. 使用环境变量而非.env文件存储敏感信息
2. 配置HTTPS
3. 使用更强大的数据库（PostgreSQL/MySQL）
4. 配置日志轮转
5. 设置监控告警

### Q5: psutil安装失败怎么办？

A: psutil通常容易安装，如果失败：
- 确保使用最新版本的pip
- Windows用户可能需要安装C++编译工具
- 可以跳过psutil（系统会降级使用模拟数据）

---

## 技术支持

如有问题，请检查：
1. Python版本（建议3.10+）
2. 依赖包版本
3. API密钥配置
4. 网络连接
5. 系统权限

---

## 更新日志

### v1.0.0 (2026-03-30)
- 集成真实SQLite数据库
- 添加系统监控工具（psutil）
- 添加数据分析工具
- 配置管理模块
- 清华镜像源安装脚本
