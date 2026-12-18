import os
import torch
from ultralytics import YOLO
from PIL import Image
import io
import base64
import json
from datetime import datetime
import uuid

# 修复PyTorch 2.6+的weights_only问题
original_load = torch.load
def patched_load(*args, **kwargs):
    kwargs['weights_only'] = False
    return original_load(*args, **kwargs)
torch.load = patched_load

print("开始测试摄像头检测核心逻辑...")

try:
    # 加载模型
    model_path = os.path.join(os.path.dirname(__file__), 'weights', 'best.pt')
    print(f"模型路径: {model_path}")
    print(f"模型文件是否存在: {os.path.exists(model_path)}")
    
    model = YOLO(model_path)
    print("模型加载成功")
    print(f"模型类别: {model.names}")
    
    # 测试图像路径
    test_image_path = os.path.join(os.path.dirname(__file__), 'web', 'test_image.jpg')
    
    if not os.path.exists(test_image_path):
        # 如果测试图像不存在，创建一个简单的测试图像
        print("测试图像不存在，创建一个简单的测试图像...")
        from PIL import Image, ImageDraw, ImageFont
        img = Image.new('RGB', (640, 480), color=(255, 255, 255))
        d = ImageDraw.Draw(img)
        d.text((10, 10), "Test Image", fill=(0, 0, 0))
        img.save(test_image_path)
        print(f"测试图像已创建: {test_image_path}")
    
    # 读取测试图像
    img = Image.open(test_image_path)
    print(f"测试图像读取成功: {test_image_path}")
    
    # 将图像转换为base64格式，模拟前端发送的数据
    buffer = io.BytesIO()
    img.save(buffer, format='JPEG')
    image_data = base64.b64encode(buffer.getvalue()).decode('utf-8')
    print("图像转换为base64成功")
    
    # 模拟前端发送的请求数据
    data = {
        'image': f'data:image/jpeg;base64,{image_data}',
        'language': 'zh'
    }
    
    # 处理图像数据
    image_data = data['image']
    if image_data.startswith('data:image'):
        image_data = image_data.split(',')[1]
    
    img_bytes = base64.b64decode(image_data)
    img = Image.open(io.BytesIO(img_bytes))
    print("图像数据处理成功")
    
    # 生成唯一ID
    detection_id = str(uuid.uuid4())
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    # 保存原始图像
    UPLOAD_FOLDER = 'uploads'
    RESULT_FOLDER = 'results'
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(RESULT_FOLDER, exist_ok=True)
    
    raw_image_path = os.path.join(UPLOAD_FOLDER, f'camera_raw_{detection_id}_{timestamp}.jpg')
    img.save(raw_image_path)
    print(f"原始图像保存成功: {raw_image_path}")
    
    # 执行检测
    results = model(raw_image_path, conf=0.25, iou=0.4, max_det=100, stream=True)
    result = next(results)
    print("模型检测完成")
    
    # 保存标注后的图像
    annotated_image_path = os.path.join(RESULT_FOLDER, f'camera_annotated_{detection_id}_{timestamp}.jpg')
    result.save(annotated_image_path)
    print(f"标注图像保存成功: {annotated_image_path}")
    
    # 处理检测结果
    disease_mapping = {
        'healthy': '健康',
        'Blight': '枯萎病',
        'brown_spot': '褐斑病',
        'corn_rust': '玉米锈病',
        'corn_smut': '玉米黑粉病',
        'downy_mildew': '霜霉病',
        'fall-armyworm-larva': '粘虫幼虫',
        'grey_leaf_spot': '灰斑病',
        'maize-streak-disease': '玉米条纹病',
        'yellow-stem-borer': '黄螟',
        'yellow-stem-borer-larva': '黄螟幼虫'
    }
    
    treatment_plans = {
        'healthy': {
            'plan': '农业措施：无需治理，保持正常管理',
            'link': 'https://www.taobao.com'  # 淘宝首页
        },
        'Blight': {
            'plan': '农业措施：1. 及时清除病株残体\n2. 合理密植，加强通风\n化学防治：喷洒多菌灵或百菌清等杀菌剂',
            'link': 'https://s.taobao.com/search?q=多菌灵+杀菌剂'  # 多菌灵杀菌剂
        },
        'brown_spot': {
            'plan': '农业措施：1. 选择抗病品种\n2. 轮作倒茬\n3. 合理施肥，增强植株抗病性\n化学防治：发病初期喷洒苯醚甲环唑等杀菌剂',
            'link': 'https://s.taobao.com/search?q=苯醚甲环唑+杀菌剂'  # 苯醚甲环唑杀菌剂
        },
        'corn_rust': {
            'plan': '农业措施：1. 选择抗病品种\n2. 及时清除病叶\n3. 合理密植，加强通风\n化学防治：发病初期喷洒三唑酮或戊唑醇等杀菌剂',
            'link': 'https://s.taobao.com/search?q=三唑酮+杀菌剂'  # 三唑酮杀菌剂
        },
        'corn_smut': {
            'plan': '农业措施：1. 选择抗病品种\n2. 轮作倒茬\n3. 及时清除病株并销毁\n4. 避免偏施氮肥\n化学防治：使用玉米专用肥料',
            'link': 'https://s.taobao.com/search?q=玉米专用肥料'  # 玉米专用肥料
        },
        'downy_mildew': {
            'plan': '农业措施：1. 选择抗病品种\n2. 合理密植，加强通风\n3. 及时排水，降低湿度\n化学防治：发病初期喷洒甲霜灵或霜霉威等杀菌剂',
            'link': 'https://s.taobao.com/search?q=甲霜灵+杀菌剂'  # 甲霜灵杀菌剂
        },
        'fall-armyworm-larva': {
            'plan': '农业措施：1. 物理防治：使用性诱剂或黑光灯诱杀成虫\n2. 生物防治：释放赤眼蜂等天敌\n化学防治：喷洒氯虫苯甲酰胺或甲维盐等杀虫剂',
            'link': 'https://s.taobao.com/search?q=氯虫苯甲酰胺+杀虫剂'  # 氯虫苯甲酰胺杀虫剂
        },
        'grey_leaf_spot': {
            'plan': '农业措施：1. 选择抗病品种\n2. 轮作倒茬\n3. 合理施肥，增强植株抗病性\n化学防治：发病初期喷洒嘧菌酯或肟菌酯等杀菌剂',
            'link': 'https://s.taobao.com/search?q=嘧菌酯+杀菌剂'  # 嘧菌酯杀菌剂
        },
        'maize-streak-disease': {
            'plan': '农业措施：1. 选择抗病品种\n2. 及时清除病株并销毁\n3. 加强田间管理，增强植株抗病性\n化学防治：防治叶蝉等传播媒介，使用叶蝉杀虫剂',
            'link': 'https://s.taobao.com/search?q=叶蝉+杀虫剂'  # 叶蝉杀虫剂
        },
        'yellow-stem-borer': {
            'plan': '农业措施：1. 物理防治：使用性诱剂诱杀成虫\n2. 生物防治：释放赤眼蜂等天敌\n3. 及时清除秸秆，减少越冬虫源\n化学防治：喷洒氯虫苯甲酰胺或甲维盐等杀虫剂',
            'link': 'https://s.taobao.com/search?q=甲维盐+杀虫剂'  # 甲维盐杀虫剂
        },
        'yellow-stem-borer-larva': {
            'plan': '农业措施：1. 物理防治：使用性诱剂诱杀成虫\n2. 生物防治：释放赤眼蜂等天敌\n3. 及时清除秸秆，减少越冬虫源\n化学防治：喷洒氯虫苯甲酰胺或甲维盐等杀虫剂',
            'link': 'https://s.taobao.com/search?q=甲维盐+杀虫剂'  # 甲维盐杀虫剂
        }
    }
    
    detections = []
    for box in result.boxes:
        x1, y1, x2, y2 = box.xyxy[0].tolist()
        conf = box.conf[0].item()
        cls_id = int(box.cls[0].item())
        class_name = model.names[cls_id]
        
        chinese_name = disease_mapping.get(class_name, class_name)
        treatment_data = treatment_plans.get(class_name, {'plan': '暂无治理方案', 'link': 'https://www.agri.cn'})
        
        detections.append({
            'class': class_name,
            'chinese_class': chinese_name,
            'confidence': round(conf, 4),
            'bbox': [round(x1, 2), round(y1, 2), round(x2, 2), round(y2, 2)],
            'treatment': treatment_data['plan'],
            'treatment_link': treatment_data['link']
        })
    
    print(f"检测到 {len(detections)} 个目标")
    for detection in detections:
        print(f"目标: {detection['chinese_class']}, 置信度: {detection['confidence']}")
    
    # 保存检测结果到JSON文件
    detection_result = {
        'detection_id': detection_id,
        'timestamp': timestamp,
        'datetime': datetime.now().isoformat(),
        'detections': detections,
        'raw_image_path': raw_image_path,
        'annotated_image_path': annotated_image_path
    }
    
    # 确保历史记录文件夹存在
    history_folder = os.path.join('history')
    os.makedirs(history_folder, exist_ok=True)
    
    # 保存结果到JSON文件
    json_path = os.path.join(history_folder, f'detection_{detection_id}_{timestamp}.json')
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(detection_result, f, ensure_ascii=False, indent=2)
    
    print(f"检测结果保存成功: {json_path}")
    print("\n摄像头检测核心逻辑测试完成")
    print("核心功能正常，问题可能出在Flask应用的启动或配置上")
    
except Exception as e:
    print(f"错误: {str(e)}")
    import traceback
    traceback.print_exc()