"""YOLOv8 玉米病害训练脚本"""

from ultralytics import YOLO
import os
import time

# 配置参数
config = {
    'data': 'data.yaml',  # 数据配置文件
    'model': 'yolov8s.pt',  # 预训练模型
    'epochs': 200,  # 训练轮数，增加到 200
    'batch': 8,  # 批次大小
    'imgsz': 640,  # 图片尺寸
    'device': 'cpu',  # 设备 (0 表示 GPU, 'cpu' 表示 CPU)
    'workers': 0,  # 数据加载线程数，CPU 训练设为 0
    'project': 'runs/train',  # 训练结果保存路径
    'name': 'corn_disease',  # 训练名称
    'exist_ok': True,  # 覆盖现有结果
    'verbose': True,  # 详细输出
    'patience': 20,  # 早停 patience，增加到 20
    'save_period': 20,  # 每 20 轮保存一次模型
    'pretrained': True,  # 使用预训练权重
    'optimizer': 'AdamW',  # 优化器
    'lr0': 0.0001,  # 初始学习率，减小到 0.0001
    'lrf': 0.001,  # 最终学习率，减小到 0.001
    'momentum': 0.937,  # 动量
    'weight_decay': 0.0005,  # 权重衰减
    'warmup_epochs': 5.0,  # 预热轮数，增加到 5
    'warmup_momentum': 0.8,  # 预热动量
    'warmup_bias_lr': 0.1,  # 预热偏置学习率
    'augment': True,  # 启用数据增强
    'degrees': 10.0,  # 旋转角度
    'translate': 0.1,  # 平移
    'scale': 0.1,  # 缩放
    'shear': 0.0,  # 剪切
    'flipud': 0.5,  # 上下翻转概率
    'fliplr': 0.5,  # 左右翻转概率
    'mosaic': 1.0,  # 马赛克增强概率
    'mixup': 0.0,  # 混合增强概率
}


def train_model():
    """训练 YOLOv8 模型"""
    print("=" * 60)
    print("🌽 开始训练玉米病害识别模型")
    print("=" * 60)
    print(f"配置参数:")
    for key, value in config.items():
        print(f"  {key}: {value}")
    print("=" * 60)
    
    # 加载模型
    model = YOLO(config['model'])
    print(f"✅ 加载预训练模型: {config['model']}")
    
    # 开始训练
    start_time = time.time()
    print("🚀 开始训练...")
    
    results = model.train(
        data=config['data'],
        epochs=config['epochs'],
        batch=config['batch'],
        imgsz=config['imgsz'],
        device=config['device'],
        workers=config['workers'],
        project=config['project'],
        name=config['name'],
        exist_ok=config['exist_ok'],
        verbose=config['verbose'],
        patience=config['patience'],
        save_period=config['save_period'],
        pretrained=config['pretrained'],
        optimizer=config['optimizer'],
        lr0=config['lr0'],
        lrf=config['lrf'],
        momentum=config['momentum'],
        weight_decay=config['weight_decay'],
        warmup_epochs=config['warmup_epochs'],
        warmup_momentum=config['warmup_momentum'],
        warmup_bias_lr=config['warmup_bias_lr'],
    )
    
    end_time = time.time()
    training_time = end_time - start_time
    
    print("=" * 60)
    print("🎉 训练完成！")
    print(f"⏱️  训练时间: {training_time:.2f} 秒")
    print(f"📁 训练结果保存路径: {os.path.join(config['project'], config['name'])}")
    print("=" * 60)
    
    # 保存最佳模型到 weights 目录
    # 检查多种可能的路径
    possible_paths = [
        os.path.join(config['project'], config['name'], 'best.pt'),
        os.path.join('runs', 'detect', config['project'], config['name'], 'best.pt'),
        os.path.join('runs', 'detect', config['project'], config['name'], 'weights', 'best.pt'),
        os.path.join('runs', 'train', config['name'], 'weights', 'best.pt')
    ]
    
    best_model_path = None
    for path in possible_paths:
        if os.path.exists(path):
            best_model_path = path
            break
    
    if best_model_path:
        import shutil
        target_path = 'weights/best.pt'
        # 确保 weights 目录存在
        os.makedirs('weights', exist_ok=True)
        shutil.copy(best_model_path, target_path)
        print(f"✅ 最佳模型已复制到: {target_path}")
        print(f"📁 模型来源路径: {best_model_path}")
    else:
        print("❌ 未找到最佳模型文件")
        # 打印所有尝试的路径
        print("尝试的路径:")
        for path in possible_paths:
            print(f"  - {path} {'✓' if os.path.exists(path) else '✗'}")
    
    return results


def validate_model():
    """验证模型性能"""
    print("=" * 60)
    print("🔍 验证模型性能")
    print("=" * 60)
    
    # 加载训练好的模型
    model_path = 'weights/best.pt'
    
    # 如果 weights/best.pt 不存在，尝试从训练目录找到
    if not os.path.exists(model_path):
        possible_paths = [
            os.path.join('runs', 'detect', 'runs', 'train', 'corn_disease', 'weights', 'best.pt'),
            os.path.join('runs', 'train', 'corn_disease', 'weights', 'best.pt')
        ]
        
        found = False
        for path in possible_paths:
            if os.path.exists(path):
                model_path = path
                found = True
                break
        
        if not found:
            print("❌ 未找到训练好的模型")
            return
    
    model = YOLO(model_path)
    print(f"✅ 加载模型: {model_path}")
    
    # 验证模型
    results = model.val(
        data=config['data'],
        batch=config['batch'],
        imgsz=config['imgsz'],
        device=config['device'],
        project='runs/val',
        name='corn_disease',
        exist_ok=True,
    )
    
    print("=" * 60)
    print("📊 验证结果:")
    print(f"mAP50: {results.box.map50:.4f}")
    print(f"mAP50-95: {results.box.map:.4f}")
    print(f"精确率: {results.box.p.mean():.4f}")
    print(f"召回率: {results.box.r.mean():.4f}")
    print(f"F1分数: {results.box.f1.mean():.4f}")
    print("=" * 60)
    
    return results


if __name__ == "__main__":
    # 训练模型
    train_model()
    
    # 验证模型
    validate_model()