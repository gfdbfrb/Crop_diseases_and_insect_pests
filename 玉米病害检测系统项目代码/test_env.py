print("Testing Python environment...")
import sys
print("Python version:", sys.version)

# 尝试导入必要的库
try:
    import flask
    print("Flask version:", flask.__version__)
except ImportError:
    print("Flask not found")

try:
    from ultralytics import YOLO
    print("Ultralytics YOLO found")
except ImportError:
    print("Ultralytics YOLO not found")

try:
    import torch
    print("PyTorch version:", torch.__version__)
except ImportError:
    print("PyTorch not found")

print("Test completed.")