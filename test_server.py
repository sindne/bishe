import sys
import os

print("Python version:", sys.version)
print("Current directory:", os.getcwd())

try:
    print("\nTesting imports...")
    
    # 测试基本导入
    print("1. Testing basic imports...")
    import warnings
    warnings.filterwarnings("ignore")
    
    print("2. Testing http.server...")
    import http.server
    import socketserver
    print("   OK")
    
    print("3. Testing json...")
    import json
    print("   OK")
    
    print("4. Testing urllib...")
    import urllib.request
    import urllib.parse
    print("   OK")
    
    print("5. Testing math...")
    import math
    print("   OK")
    
    print("6. Testing random...")
    import random
    print("   OK")
    
    print("7. Testing threading...")
    import threading
    print("   OK")
    
    print("8. Testing datetime...")
    from datetime import datetime
    print("   OK")
    
    print("9. Testing concurrent.futures...")
    from concurrent.futures import ThreadPoolExecutor, as_completed
    print("   OK")
    
    print("\nTesting core imports...")
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    
    print("10. Testing core.Config...")
    from core import Config, setup_logger
    print("   OK")
    
    print("11. Testing knowledge_graph...")
    from knowledge_graph import KnowledgeGraphBuilder, KnowledgeGraphStorage, StructuredInfoExtractor
    print("   OK")
    
    print("12. Testing vector_db...")
    from vector_db import ChromaDBClient, VectorRetriever, IndexManager
    print("   OK")
    
    print("13. Testing workflows...")
    from workflows import RiskAssessmentWorkflow, MultiModeController, WorkflowMode, DynamicRouter
    print("   OK")
    
    print("14. Testing mcp_tools...")
    from mcp_tools import (
        MonitoringTool, GISTool, AirspaceManagementTool, 
        FlightPlanningTool, DatabaseTool, AccessControlTool
    )
    print("   OK")
    
    print("15. Testing enhanced_gis_tools...")
    from mcp_tools.enhanced_gis_tools import get_enhanced_gis_tool
    print("   OK")
    
    print("16. Testing multi_map_api...")
    from mcp_tools.multi_map_api import get_multi_map_api
    print("   OK")
    
    print("17. Testing gis_spatial_operators...")
    from mcp_tools.gis_spatial_operators import get_gis_spatial_operators
    print("   OK")
    
    print("18. Testing environmental_factors...")
    from mcp_tools.environmental_factors import get_environmental_factors_processor
    print("   OK")
    
    print("19. Testing training...")
    from training import LoRATrainer, TrainingDataGenerator
    print("   OK")
    
    print("20. Testing enhanced_system...")
    from enhanced_system import get_enhanced_system
    print("   OK")
    
    print("21. Testing user_input_processor...")
    from user_input_processor import get_input_processor
    print("   OK")
    
    print("22. Testing local_model_inference...")
    from local_model_inference import get_local_inference
    print("   OK")
    
    print("23. Testing dynamic_builder...")
    from knowledge_graph.dynamic_builder import get_dynamic_builder
    print("   OK")
    
    print("24. Testing local_model_inference_complete...")
    from local_model_inference_complete import get_complete_inference
    print("   OK")
    
    print("\nAll imports successful!")
    print("\nTrying to import main module...")
    import main
    print("   OK")
    
    print("\nTesting complete!")
    
except Exception as e:
    print(f"\nError: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
