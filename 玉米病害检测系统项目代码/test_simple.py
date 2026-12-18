import os
import torch

# 修复PyTorch 2.6+的weights_only问题
original_load = torch.load
def patched_load(*args, **kwargs):
    kwargs['weights_only'] = False
    return original_load(*args, **kwargs)
torch.load = patched_load

print("开始测试...")
print(f"当前目录: {os.getcwd()}")

# 检查模型文件是否存在
model_path = os.path.join(os.path.dirname(__file__), 'weights', 'best.pt')
print(f"模型路径: {model_path}")
print(f"模型文件是否存在: {os.path.exists(model_path)}")

# 尝试加载模型
try:
    from ultralytics import YOLO
    model = YOLO(model_path)
    print("模型加载成功")
    print(f"模型类别: {model.names}")
    print("测试完成")
except Exception as e:
    print(f"错误: {str(e)}")
    import traceback
    traceback.print_exc()