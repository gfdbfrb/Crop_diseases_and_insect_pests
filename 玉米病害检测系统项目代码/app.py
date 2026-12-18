from flask import Flask, request, jsonify, render_template, send_from_directory, send_file
import os
import tempfile
import base64
from ultralytics import YOLO
import os
import uuid
from PIL import Image
import io
import base64
from fpdf2 import FPDF
from datetime import datetime
import requests
import torch
import warnings
import re

warnings.filterwarnings('ignore')

original_load = torch.load
def patched_load(*args, **kwargs):
    kwargs['weights_only'] = False
    return original_load(*args, **kwargs)
torch.load = patched_load

import logging
logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__, template_folder='web', static_folder='web')
app.logger.setLevel(logging.DEBUG)

# 添加全局缓存控制和CORS头
@app.after_request
def add_header(response):
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, post-check=0, pre-check=0, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '-1'
    # 添加CORS头
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
    return response

# 加载你的YOLOv8玉米检测模型（用best.pt最优权重）
model_path = os.path.join(os.path.dirname(__file__), 'weights', 'best.pt')
model = YOLO(model_path)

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

disease_mapping_en = {
    'healthy': 'Healthy',
    'blight': 'Blight',
    'brown_spot': 'Brown Spot',
    'rust': 'Corn Rust',
    'corn_smut': 'Corn Smut',
    'downy_mildew': 'Downy Mildew',
    'fall-armyworm-larva': 'Fall Armyworm Larva',
    'grey_leaf_spot': 'Grey Leaf Spot',
    'maize-streak-disease': 'Maize Streak Disease',
    'yellow-stem-borer': 'Yellow Stem Borer',
    'fertilizer': 'Fertilizer'
}

treatment_plans_en = {
    'healthy': {
        'plan': 'Agricultural measures: No treatment needed, maintain normal management',
        'link': 'https://www.taobao.com'
    },
    'Blight': {
        'plan': 'Agricultural measures:\n1. Timely removal of diseased plant residues\n2. Reasonable dense planting, strengthen ventilation\nChemical control: Spray carbendazim or chlorothalonil fungicides',
        'link': 'https://s.taobao.com/search?q=carbendazim+fungicide'
    },
    'brown_spot': {
        'plan': 'Agricultural measures:\n1. Select disease-resistant varieties\n2. Crop rotation\n3. Reasonable fertilization to enhance plant disease resistance\nChemical control: Spray difenoconazole and other fungicides at the early stage of disease',
        'link': 'https://s.taobao.com/search?q=difenoconazole+fungicide'
    },
    'corn_rust': {
        'plan': 'Agricultural measures:\n1. Select disease-resistant varieties\n2. Timely removal of diseased leaves\n3. Reasonable dense planting, strengthen ventilation\nChemical control: Spray triadimefon or tebuconazole fungicides at the early stage of disease',
        'link': 'https://s.taobao.com/search?q=triadimefon+fungicide'
    },
    'corn_smut': {
        'plan': 'Agricultural measures:\n1. Select disease-resistant varieties\n2. Crop rotation\n3. Timely removal and destruction of diseased plants\n4. Avoid excessive nitrogen fertilizer\nChemical control: Use corn-specific fertilizers',
        'link': 'https://s.taobao.com/search?q=corn+fertilizer'
    },
    'downy_mildew': {
        'plan': 'Agricultural measures:\n1. Select disease-resistant varieties\n2. Reasonable dense planting, strengthen ventilation\n3. Timely drainage to reduce humidity\nChemical control: Spray metalaxyl or propamocarb fungicides at the early stage of disease',
        'link': 'https://s.taobao.com/search?q=metalaxyl+fungicide'
    },
    'fall-armyworm-larva': {
        'plan': 'Agricultural measures:\n1. Physical control: Use sex attractants or black light traps to kill adults\n2. Biological control: Release natural enemies such as Trichogramma\nChemical control: Spray chlorantraniliprole or emamectin benzoate insecticides',
        'link': 'https://s.taobao.com/search?q=chlorantraniliprole+insecticide'
    },
    'grey_leaf_spot': {
        'plan': 'Agricultural measures:\n1. Select disease-resistant varieties\n2. Crop rotation\n3. Reasonable fertilization to enhance plant disease resistance\nChemical control: Spray azoxystrobin or trifloxystrobin fungicides at the early stage of disease',
        'link': 'https://s.taobao.com/search?q=azoxystrobin+fungicide'
    },
    'maize-streak-disease': {
        'plan': 'Agricultural measures:\n1. Select disease-resistant varieties\n2. Timely removal and destruction of diseased plants\n3. Strengthen field management to enhance plant disease resistance\nChemical control: Control leafhoppers and other transmission vectors, use leafhopper insecticides',
        'link': 'https://s.taobao.com/search?q=leafhopper+insecticide'
    },
    'yellow-stem-borer': {
        'plan': 'Agricultural measures:\n1. Physical control: Use sex attractants to trap and kill adults\n2. Biological control: Release natural enemies such as Trichogramma\n3. Timely removal of straw to reduce overwintering insect sources\nChemical control: Spray chlorantraniliprole or emamectin benzoate insecticides',
        'link': 'https://s.taobao.com/search?q=emamectin+benzoate+insecticide'
    },
    'yellow-stem-borer-larva': {
        'plan': 'Agricultural measures:\n1. Physical control: Use sex attractants to trap and kill adults\n2. Biological control: Release natural enemies such as Trichogramma\n3. Timely removal of straw to reduce overwintering insect sources\nChemical control: Spray chlorantraniliprole or emamectin benzoate insecticides',
        'link': 'https://s.taobao.com/search?q=emamectin+benzoate+insecticide'
    }
}

# 治理方案和参考链接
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

# 配置上传和结果保存路径
UPLOAD_FOLDER = 'uploads'
RESULT_FOLDER = 'results'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(RESULT_FOLDER, exist_ok=True)

# 从配置文件导入豆包大模型配置
from config import DOUBAO_API_KEY, DOUBAO_MODEL, DOUBAO_ENDPOINT


# 首页路由：返回前端页面
@app.route('/')
def index():
    return render_template('index.html')

# 提供视频文件访问路由
@app.route('/results/<path:filename>')
def serve_result_file(filename):
    return send_from_directory(RESULT_FOLDER, filename)

# 提供上传文件访问路由
@app.route('/uploads/<path:filename>')
def serve_upload_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

@app.route('/detect', methods=['POST'])
def detect():
    if 'image' not in request.files:
        return jsonify({'error': '没有上传图片'}), 400

    file = request.files['image']
    if file.filename == '':
        return jsonify({'error': '未选择文件'}), 400
    
    language = request.form.get('language', 'zh')

    filename = str(uuid.uuid4()) + os.path.splitext(file.filename)[1]
    upload_path = os.path.join(UPLOAD_FOLDER, filename)
    file.save(upload_path)

    results = model(upload_path, conf=0.25, iou=0.4, max_det=100)
    result = results[0]

    result_path = os.path.join(RESULT_FOLDER, filename)
    result.save(result_path)

    detections = []
    for box in result.boxes:
        x1, y1, x2, y2 = box.xyxy[0].tolist()
        conf = box.conf[0].item()
        cls_id = int(box.cls[0].item())
        class_name = model.names[cls_id]
        
        if language == 'en':
            chinese_name = disease_mapping_en.get(class_name, class_name)
            treatment_data = treatment_plans_en.get(class_name, {'plan': 'No treatment plan available', 'link': 'https://www.agri.cn'})
        else:
            chinese_name = disease_mapping.get(class_name, class_name)
            treatment_data = treatment_plans.get(class_name, {'plan': '暂无治理方案', 'link': 'https://www.agri.cn'})
        
        treatment = treatment_data['plan']
        treatment_link = treatment_data['link']
        detections.append({
            'class': class_name,
            'chinese_class': chinese_name,
            'treatment': treatment,
            'treatment_link': treatment_link,
            'confidence': round(conf, 4),
            'bbox': [round(x1, 2), round(y1, 2), round(x2, 2), round(y2, 2)]
        })

    with open(result_path, 'rb') as f:
        img_base64 = base64.b64encode(f.read()).decode('utf-8')

    return jsonify({
        'status': 'success',
        'detections': detections,
        'image': f'data:image/jpeg;base64,{img_base64}',
        'language': language
    })


# 文件夹检测接口：接收多个图片、执行检测、返回结果
@app.route('/detect-folder', methods=['POST'])
def detect_folder():
    if 'images' not in request.files:
        return jsonify({'error': '没有上传图片'}), 400

    files = request.files.getlist('images')
    if len(files) == 0:
        return jsonify({'error': '未选择文件'}), 400

    # 生成唯一文件夹名
    folder_id = str(uuid.uuid4())
    folder_upload_path = os.path.join(UPLOAD_FOLDER, folder_id)
    folder_result_path = os.path.join(RESULT_FOLDER, folder_id)
    os.makedirs(folder_upload_path, exist_ok=True)
    os.makedirs(folder_result_path, exist_ok=True)

    # 处理每个文件
    results = []
    for file in files:
        if file.filename == '':
            continue

        # 保存原始文件
        filename = os.path.basename(file.filename)
        upload_path = os.path.join(folder_upload_path, filename)
        file.save(upload_path)

        # 执行YOLOv8检测
        model_results = model(upload_path, conf=0.25, iou=0.4, max_det=100)
        result = model_results[0]

        # 保存标注后的图片
        result_filename = os.path.splitext(filename)[0] + '_result' + os.path.splitext(filename)[1]
        result_path = os.path.join(folder_result_path, result_filename)
        result.save(result_path)

        # 提取检测结果
        detections = []
        for box in result.boxes:
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            conf = box.conf[0].item()
            cls_id = int(box.cls[0].item())
            class_name = model.names[cls_id]
            chinese_name = disease_mapping.get(class_name, class_name)
            treatment_data = treatment_plans.get(class_name, {'plan': '暂无治理方案', 'link': 'https://www.agri.cn'})
            treatment = treatment_data['plan']
            treatment_link = treatment_data['link']
            detections.append({
                'class': class_name,
                'chinese_class': chinese_name,
                'treatment': treatment,
                'treatment_link': treatment_link,
                'confidence': round(conf, 4),
                'bbox': [round(x1, 2), round(y1, 2), round(x2, 2), round(y2, 2)]
            })

        # 将标注图转为base64
        with open(result_path, 'rb') as f:
            img_base64 = base64.b64encode(f.read()).decode('utf-8')

        results.append({
            'filename': filename,
            'detections': detections,
            'image': f'data:image/jpeg;base64,{img_base64}'
        })

    return jsonify({
        'status': 'success',
        'folder_id': folder_id,
        'results': results
    })


# 视频检测接口：接收视频文件、执行检测、返回结果
@app.route('/detect-video', methods=['POST'])
def detect_video():
    if 'video' not in request.files:
        return jsonify({'error': '没有上传视频'}), 400

    file = request.files['video']
    if file.filename == '':
        return jsonify({'error': '未选择文件'}), 400

    filename = str(uuid.uuid4()) + os.path.splitext(file.filename)[1]
    upload_path = os.path.join(UPLOAD_FOLDER, filename)
    file.save(upload_path)

    import cv2
    import numpy as np
    
    cap = cv2.VideoCapture(upload_path)
    if not cap.isOpened():
        return jsonify({'error': '无法打开视频文件'}), 400
    
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    # 创建输出视频路径，确保使用mp4格式
    output_filename = f'output_{os.path.splitext(filename)[0]}.mp4'
    output_path = os.path.join(RESULT_FOLDER, output_filename)
    
    # 创建VideoWriter对象 - 尝试使用更兼容的编码
    try:
        # 尝试使用H.264编码
        fourcc = cv2.VideoWriter_fourcc(*'avc1')
        out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    except:
        # 如果失败，回退到mp4v编码
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
    detections = {}
    detected_frames = 0
    
    frame_count = 0
    success_frames = 0
    
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        
        try:
            # 优化：使用stream=True参数，提高视频检测速度
            results = model(frame, conf=0.25, iou=0.4, max_det=100, stream=True)
            
            # 获取检测结果
            result = next(results)
            
            # 在帧上绘制检测结果
            annotated_frame = result.plot()
            
            # 写入输出视频
            out.write(annotated_frame)
            success_frames += 1
            if len(result.boxes) > 0:
                detected_frames += 1
                for box in result.boxes:
                    conf = box.conf[0].item()
                    cls_id = int(box.cls[0].item())
                    class_name = model.names[cls_id]
                    
                    if class_name not in detections:
                        detections[class_name] = {
                            'count': 0,
                            'total_confidence': 0
                        }
                    detections[class_name]['count'] += 1
                    detections[class_name]['total_confidence'] += conf
        except Exception as e:
            print(f"处理帧 {frame_count} 时出错: {e}")
        
        frame_count += 1
    
    # 释放资源
    cap.release()
    out.release()
    
    print(f"视频处理完成: 总帧数={total_frames}, 成功处理帧数={success_frames}, 检测到目标的帧数={detected_frames}")
    print(f"输出视频路径: {output_path}")
    print(f"输出视频文件大小: {os.path.getsize(output_path) if os.path.exists(output_path) else '文件不存在'}")
    
    detection_list = []
    for class_name, data in detections.items():
        avg_confidence = data['total_confidence'] / data['count']
        detection_list.append({
            'class': class_name,
            'chinese_class': disease_mapping.get(class_name, class_name),
            'confidence': round(avg_confidence, 3),
            'frame_count': data['count']
        })
    
    detection_list.sort(key=lambda x: x['frame_count'], reverse=True)
    
    treatment = '暂无治理方案'
    treatment_link = 'https://www.agri.cn'
    if detection_list:
        main_disease = detection_list[0]['class']
        treatment_data = treatment_plans.get(main_disease, {'plan': '暂无治理方案', 'link': 'https://www.agri.cn'})
        treatment = treatment_data['plan']
        treatment_link = treatment_data['link']
    
    # 构建相对路径，以便前端能够正确访问
    relative_output_path = os.path.join('results', output_filename)
    relative_upload_path = os.path.join('uploads', filename)
    
    result = {
        'status': 'success',
        'video_url': relative_output_path,
        'original_video_url': relative_upload_path,
        'total_frames': total_frames,
        'detected_frames': detected_frames,
        'detections': detection_list,
        'treatment': treatment,
        'treatment_link': treatment_link
    }

    return jsonify(result)

@app.route('/detect-camera', methods=['POST'])
def detect_camera():
    try:
        data = request.json
        if not data or 'image' not in data:
            return jsonify({'error': '没有提供图像数据'}), 400
        
        image_data = data['image']
        language = data.get('language', 'zh')
        
        if image_data.startswith('data:image'):
            image_data = image_data.split(',')[1]
        
        img_bytes = base64.b64decode(image_data)
        img = Image.open(io.BytesIO(img_bytes))
        
        # 生成唯一ID
        detection_id = str(uuid.uuid4())
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # 保存原始图像
        raw_image_path = os.path.join(UPLOAD_FOLDER, f'camera_raw_{detection_id}_{timestamp}.jpg')
        img.save(raw_image_path)
        
        # 优化：使用stream=True参数，提高实时检测速度
        results = model(raw_image_path, conf=0.25, iou=0.4, max_det=100, stream=True)
        result = next(results)
        
        # 保存标注后的图像
        annotated_image_path = os.path.join(RESULT_FOLDER, f'camera_annotated_{detection_id}_{timestamp}.jpg')
        result.save(annotated_image_path)
        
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
        
        return jsonify({
            'status': 'success',
            'detections': detections,
            'language': language,
            'detection_id': detection_id,
            'timestamp': timestamp
        })
        
    except Exception as e:
        print(f"摄像头检测错误: {str(e)}")
        return jsonify({'error': str(e)}), 500

# PDF报告生成函数
def generate_pdf_report(data, report_type='image', language='chinese'):
    """
    生成PDF格式的检测结果报告
    :param data: 检测结果数据
    :param report_type: 报告类型 ('image', 'video', 'folder')
    :param language: 报告语言 ('chinese', 'english')
    :return: PDF文件路径
    """
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm
        import base64
        import io
        from PIL import Image as PILImage
        import os
        
        print(f"开始生成PDF，报告类型: {report_type}, 语言: {language}")
        print(f"检测结果数量: {len(data.get('detections', []))}")
        print(f"是否包含image_data: {'image_data' in data}")
        
        # 创建PDF文件
        pdf_filename = f'report_{uuid.uuid4()}.pdf'
        pdf_path = os.path.join('reports', pdf_filename)
        os.makedirs('reports', exist_ok=True)
        
        doc = SimpleDocTemplate(pdf_path, pagesize=A4)
        story = []
        
        # 获取样式
        styles = getSampleStyleSheet()
        
        # 创建通用样式 - 使用reportlab内置字体
        content_style = ParagraphStyle(
            'ContentStyle',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=12,
            leading=18
        )
        
        heading_style = ParagraphStyle(
            'HeadingStyle',
            parent=styles['Heading1'],
            fontName='Helvetica',
            fontSize=16,
            leading=24,
            textColor=colors.HexColor('#2C5A96')
        )
        
        subheading_style = ParagraphStyle(
            'SubheadingStyle',
            parent=styles['Heading2'],
            fontName='Helvetica',
            fontSize=14,
            leading=20,
            textColor=colors.HexColor('#2C5A96')
        )
        
        # 根据语言设置文本
        if language == 'chinese':
            title_text = '玉米病害检测报告'
            subtitle_text = '基于YOLOv8深度学习模型'
            image_title_text = '检测结果图'
            info_title_text = '检测信息'
            detection_time_text = f'检测时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}'
            detection_type_text = f'检测类型: {"图片检测" if report_type == "image" else "视频检测"}'
            results_title_text = '检测结果'
            total_text = f'检测总数: {len(data.get("detections", []))}'
            table_headers = ['编号', '病害名称', '置信度']
            treatment_title_text = '治理方案'
            treatment_label = '治理方案: '
            link_label = '推荐购买: '
            footer_text1 = '玉米病害检测系统生成'
            footer_text2 = '仅供参考，如有需要请咨询专业人士'
            footer_text3 = f'生成时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}'
        else:
            title_text = 'Corn Disease Detection Report'
            subtitle_text = 'Based on YOLOv8 Deep Learning Model'
            image_title_text = 'Detection Result Image'
            info_title_text = 'Detection Information'
            detection_time_text = f'Detection Time: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}'
            detection_type_text = f'Detection Type: {"Image Detection" if report_type == "image" else "Video Detection"}'
            results_title_text = 'Detection Results'
            total_text = f'Total Detections: {len(data.get("detections", []))}'
            table_headers = ['No', 'Disease', 'Confidence']
            treatment_title_text = 'Treatment Plan'
            treatment_label = 'Treatment: '
            link_label = 'Recommended Products: '
            footer_text1 = 'Generated by Corn Disease Detection System'
            footer_text2 = 'For reference only, consult professionals if needed'
            footer_text3 = f'Generated at: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}'
        
        # 添加标题
        title = Paragraph(title_text, heading_style)
        story.append(title)
        story.append(Spacer(1, 10))
        
        # 添加副标题
        subtitle = Paragraph(subtitle_text, styles['Normal'])
        story.append(subtitle)
        story.append(Spacer(1, 20))
        
        # 添加检测结果图片
        if 'image_data' in data and data['image_data']:
            try:
                # 解码base64图片数据
                img_data = base64.b64decode(data['image_data'].split(',')[1])
                img = PILImage.open(io.BytesIO(img_data))
                
                # 保存临时图片文件
                temp_img_path = f'temp_{uuid.uuid4()}.jpg'
                img.save(temp_img_path, 'JPEG')
                
                # 添加图片标题
                img_title = Paragraph(image_title_text, subheading_style)
                story.append(img_title)
                story.append(Spacer(1, 10))
                
                # 计算图片尺寸（保持宽高比）
                img_width, img_height = img.size
                max_width = 17 * cm  # PDF页面宽度减去边距
                max_height = 10 * cm
                
                if img_width > max_width:
                    ratio = max_width / img_width
                    img_width = max_width
                    img_height = int(img_height * ratio)
                
                if img_height > max_height:
                    ratio = max_height / img_height
                    img_height = max_height
                    img_width = int(img_width * ratio)
                
                # 添加图片
                img = Image(temp_img_path, width=img_width, height=img_height)
                story.append(img)
                story.append(Spacer(1, 20))
                
                # 删除临时图片
                if os.path.exists(temp_img_path):
                    os.remove(temp_img_path)
            except Exception as img_error:
                print(f"添加图片失败: {str(img_error)}")
        
        # 检测信息部分
        info_title = Paragraph(info_title_text, subheading_style)
        story.append(info_title)
        story.append(Spacer(1, 10))
        
        detection_time = Paragraph(detection_time_text, content_style)
        story.append(detection_time)
        detection_type = Paragraph(detection_type_text, content_style)
        story.append(detection_type)
        story.append(Spacer(1, 15))
        
        # 检测结果统计
        results_title = Paragraph(results_title_text, subheading_style)
        story.append(results_title)
        story.append(Spacer(1, 10))
        
        total_detections = len(data.get('detections', []))
        total_text = Paragraph(total_text, content_style)
        story.append(total_text)
        story.append(Spacer(1, 10))
        
        # 检测结果列表
        if total_detections > 0:
            # 创建表格数据
            table_data = [table_headers]
            for i, detection in enumerate(data.get('detections', []), 1):
                if language == 'chinese':
                    disease_name = detection.get('chinese_class', '未知')
                else:
                    disease_name = detection.get('class', 'Unknown')
                confidence = f"{detection.get('confidence', 0) * 100:.2f}%"
                table_data.append([str(i), disease_name, confidence])
            
            # 创建表格
            table = Table(table_data, colWidths=[2*cm, 8*cm, 4*cm])
            
            # 设置表格样式
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2C5A96')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica'),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('FONTSIZE', (0, 1), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            story.append(table)
        story.append(Spacer(1, 20))
        
        # 治理方案
        treatment_title = Paragraph(treatment_title_text, subheading_style)
        story.append(treatment_title)
        story.append(Spacer(1, 10))
        
        # 获取治理方案
        treatment = data.get('treatment', '无治理方案' if language == 'chinese' else 'No treatment plan available')
        treatment_link = data.get('treatment_link', '#')
        
        # 如果是图片检测，从detections中获取治理方案
        if report_type == 'image' and data.get('detections'):
            # 使用第一个检测结果的治理方案
            first_detection = data['detections'][0]
            treatment = first_detection.get('treatment', '无治理方案' if language == 'chinese' else 'No treatment plan available')
            treatment_link = first_detection.get('treatment_link', '#')
        
        print(f"治理方案: {treatment}")
        print(f"推荐链接: {treatment_link}")
        
        # 添加治理方案
        # 确保治理方案能够正确显示，不被打码
        treatment_text = Paragraph(f'{treatment_label}{treatment}', content_style)
        story.append(treatment_text)
        story.append(Spacer(1, 10))
        
        # 添加推荐链接
        # 确保推荐链接能够正确显示，不被打码
        link_text = Paragraph(f'{link_label}{treatment_link}', content_style)
        story.append(link_text)
        story.append(Spacer(1, 20))
        
        # 底部信息
        story.append(Spacer(1, 10))
        footer_text = Paragraph(footer_text1, styles['Italic'])
        story.append(footer_text)
        footer_text2 = Paragraph(footer_text2, styles['Italic'])
        story.append(footer_text2)
        footer_text3 = Paragraph(footer_text3, styles['Italic'])
        story.append(footer_text3)
        
        # 生成PDF
        doc.build(story)
        
        print(f"保存PDF到: {pdf_path}")
        print("PDF生成成功")
        return pdf_path
    except Exception as e:
        print(f"PDF生成函数错误: {str(e)}")
        import traceback
        traceback.print_exc()
        raise

# PDF报告生成接口
@app.route('/generate-pdf', methods=['POST'])
def generate_pdf():
    """
    生成PDF格式的检测结果报告
    """
    try:
        data = request.json
        if not data:
            return jsonify({'error': '没有提供检测结果数据'}), 400
        
        print(f"接收到的PDF生成请求数据: {data.keys()}")
        print(f"检测结果数量: {len(data.get('detections', []))}")
        
        report_type = data.get('report_type', 'image')
        language = data.get('language', 'chinese')  # 默认中文
        print(f"报告类型: {report_type}, 语言: {language}")
        
        pdf_path = generate_pdf_report(data, report_type, language)
        print(f"PDF生成成功，路径: {pdf_path}")
        download_name = '检测报告.pdf' if language == 'chinese' else 'detection_report.pdf'
        return send_file(pdf_path, as_attachment=True, download_name=download_name)
    except Exception as e:
        print(f"PDF生成错误: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

# 豆包大模型智能玉米防治助手接口
@app.route('/chat-with-ai', methods=['POST'])
def chat_with_ai():
    """
    智能玉米防治助手，回答用户关于玉米病害防治的问题
    支持多轮对话、上下文理解和智能建议
    """
    data = request.json
    if not data or 'message' not in data:
        return jsonify({'error': '没有提供问题'}), 400
    
    user_message = data['message']
    context = data.get('context', {})
    
    # 检测语言切换指令
    language_switch = detect_language_switch(user_message)
    
    if language_switch:
        # 如果用户要求切换语言，使用新语言
        language = language_switch
    else:
        # 自动检测语言，如果用户没有指定
        language = data.get('language', detect_language(user_message))
    
    # 处理模糊输入
    processed_message = handle_fuzzy_input(user_message, language)
    
    # 识别用户意图
    intent = detect_intent(processed_message, language)
    
    # 获取对话历史
    history = context.get('history', []) if isinstance(context, dict) else []
    
    # 分析对话历史，提取上下文信息
    context_info = analyze_context(history, language)
    
    # 首先尝试本地知识库快速回复
    local_response = get_local_response(processed_message, language)
    
    # 基于上下文优化回复
    local_response = optimize_response_based_on_context(local_response, context_info, language)
    
    # 根据语言选择系统提示词
    if language == 'en':
        system_prompt = """You are a professional corn disease prevention expert specializing in corn health management and pest control.

Your responsibilities:
1. Provide professional and accurate corn disease prevention advice based on user questions
2. Consider different growth stages and environmental factors of corn
3. Provide specific prevention measures including agricultural, chemical, and biological methods
4. Answer questions about corn disease identification, prevention, and treatment
5. Give scientific and practical advice to help users improve corn yield and quality

Response requirements:
- Respond in English with a professional but friendly tone
- Ensure information is accurate and reliable
- Use clear paragraph structure with each point in a separate paragraph
- Use subtitles or numbers to organize content for better readability
- Avoid overly technical terms to ensure ordinary farmers can understand
- Keep responses concise and clear with key points highlighted

After your response, suggest 3 follow-up questions the user might want to ask, formatted as a JSON array under the key "suggestions"."""
    else:
        system_prompt = """你是一个专业的玉米病害防治专家，专注于玉米健康管理和病虫害防治。

你的职责：
1. 基于用户的问题，提供专业、准确的玉米病害防治建议
2. 考虑玉米生长的不同阶段和环境因素
3. 提供具体的防治措施，包括农业措施、化学防治和生物防治方法
4. 解答用户关于玉米病害识别、预防和治疗的疑问
5. 给出科学、实用的建议，帮助用户提高玉米产量和品质

回答要求：
- 使用中文回答，保持专业但友好的语气
- 确保信息准确可靠
- 使用清晰的段落结构，每个要点单独成段
- 使用小标题或编号来组织内容，提高可读性
- 避免使用过于技术性的术语，确保普通农民也能理解
- 保持回答简洁明了，重点突出

在你的回答最后，添加3个用户可能想继续询问的问题，格式为JSON数组，放在"suggestions"键下。"""
    
    # 构建消息列表
    messages = [
        {'role': 'system', 'content': system_prompt}
    ]
    
    # 添加对话历史（最多保留6轮以提高速度）
    for item in history[-6:]:
        if isinstance(item, dict):
            messages.append({
                'role': item.get('role', 'user'),
                'content': item.get('content', '')
            })
    
    # 添加当前用户消息
    messages.append({'role': 'user', 'content': user_message})
    
    # 构建API请求
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {DOUBAO_API_KEY}'
    }
    
    payload = {
        'model': DOUBAO_MODEL,
        'messages': messages,
        'temperature': 0.7,
        'max_tokens': 1000,
        'stream': False
    }
    
    try:
        # 检查API密钥是否设置
        if not DOUBAO_API_KEY:
            return jsonify({
                'status': 'success',
                'response': local_response['response'],
                'suggestions': local_response['suggestions']
            })
        
        # 调用豆包API，减少超时时间
        response = requests.post(DOUBAO_ENDPOINT, headers=headers, json=payload, timeout=10)
        response.raise_for_status()
        
        result = response.json()
        ai_response = result['choices'][0]['message']['content']
        
        # 尝试提取建议
        suggestions = get_followup_suggestions(user_message, ai_response, language)
        
        return jsonify({
            'status': 'success',
            'response': ai_response,
            'suggestions': suggestions
        })
    except requests.Timeout:
        # 超时时使用本地回复
        return jsonify({
            'status': 'success',
            'response': local_response['response'],
            'suggestions': local_response['suggestions'],
            'language': language
        })
    except requests.RequestException as e:
        # API调用失败时使用本地回复
        return jsonify({
            'status': 'success',
            'response': local_response['response'],
            'suggestions': local_response['suggestions'],
            'language': language
        })
    except Exception as e:
        return jsonify({
            'status': 'success',
            'response': local_response['response'],
            'suggestions': local_response['suggestions'],
            'language': language
        })

def detect_language(text):
    """自动检测文本语言
    基于字符特征识别中文、英文和其他语言
    """
    # 中文检测：包含中文字符
    if re.search('[一-龥]', text):
        return 'zh'
    # 英文检测：只包含英文字母和常见标点
    elif re.match(r'^[a-zA-Z\s\.,!?;:\-\(\)\'"\d]*$', text):
        return 'en'
    # 默认返回中文
    return 'zh'

# 同义词词典
synonym_dict = {
    'healthy': ['健康', '正常', '没问题', 'good', 'well', 'normal'],
    'rust': ['锈病', '玉米锈', 'rust', 'rust disease', '玉米锈病'],
    'blight': ['枯萎病', '大斑病', 'blight', 'leaf blight', '玉米枯萎病'],
    'brown_spot': ['褐斑病', 'brown spot', 'brown_spot', '褐斑'],
    'grey_leaf_spot': ['灰斑病', 'grey leaf spot', '灰斑', 'gray leaf spot'],
    'corn_smut': ['黑粉病', '玉米黑粉', 'smut', 'corn smut'],
    'downy_mildew': ['霜霉病', 'downy mildew', '霜霉', 'mildew'],
    'fall-armyworm-larva': ['粘虫', '草地贪夜蛾', 'armyworm', 'fall armyworm', '幼虫'],
    'maize-streak-disease': ['条纹病', '玉米条纹', 'streak', 'maize streak', '花叶病'],
    'yellow-stem-borer': ['黄螟', '玉米螟', '螟虫', 'stem borer', 'yellow stem borer'],
    'fertilizer': ['施肥', '肥料', '氮肥', '钾肥', '磷肥', '尿素', '复合肥', 'fertilizer', 'nutrition']
}

# 反向映射，用于快速查找
reverse_synonym_map = {}
for key, synonyms in synonym_dict.items():
    for synonym in synonyms:
        reverse_synonym_map[synonym.lower()] = key

def find_best_match(text, language='zh'):
    """查找最佳匹配的关键词
    支持同义词和模糊匹配
    """
    text_lower = text.lower()
    
    # 精确匹配
    for synonym, key in reverse_synonym_map.items():
        if synonym in text_lower:
            return key
    
    # 模糊匹配 - 检查部分匹配
    for synonym, key in reverse_synonym_map.items():
        if len(synonym) > 2 and synonym in text_lower:
            return key
    
    # 检查关键词是否在文本中
    for key, synonyms in synonym_dict.items():
        for synonym in synonyms:
            if len(synonym) > 2 and synonym.lower() in text_lower:
                return key
    
    return None

# 意图类型定义
INTENT_TYPES = {
    'disease_identification': '病害识别',
    'disease_prevention': '病害防治',
    'fertilization': '施肥建议',
    'planting_management': '种植管理',
    'yield_improvement': '产量提高',
    'other': '其他问题'
}

# 意图关键词词典
intent_keywords = {
    'disease_identification': [
        '什么病', '得了什么', '是什么病', '识别', '诊断', '症状', '表现',
        'what disease', 'identify', 'diagnose', 'symptom', 'sign', 'what\'s wrong'
    ],
    'disease_prevention': [
        '怎么防治', '如何预防', '防治措施', '预防方法', '治疗', '打什么药',
        'prevent', 'control', 'treat', 'how to', 'medicine', 'pesticide', 'fungicide'
    ],
    'fertilization': [
        '施肥', '肥料', '养分', '营养', '缺肥', '施肥方法',
        'fertilizer', 'fertilize', 'nutrient', 'nutrition', 'feed'
    ],
    'planting_management': [
        '种植', '管理', '田间管理', '种植方法', '栽培', '播种',
        'plant', 'manage', 'planting', 'cultivate', 'sow', 'field management'
    ],
    'yield_improvement': [
        '提高产量', '增产', '产量', '高产', '丰收',
        'yield', 'increase', 'improve', 'higher', 'production'
    ]
}

def detect_intent(text, language='zh'):
    """识别用户意图
    基于关键词匹配识别用户的真实意图
    """
    text_lower = text.lower()
    
    # 检查每种意图的关键词
    for intent, keywords in intent_keywords.items():
        for keyword in keywords:
            if keyword.lower() in text_lower:
                return intent
    
    # 检查是否包含病害关键词
    matched_key = find_best_match(text, language)
    if matched_key:
        # 如果包含病害关键词但没有明确意图，默认为病害识别
        return 'disease_identification'
    
    # 默认返回其他问题
    return 'other'

def analyze_context(history, language='zh'):
    """分析对话历史，提取上下文信息
    """
    context_info = {
        'recent_diseases': [],
        'recent_intents': [],
        'conversation_topic': None,
        'follow_up_question': False
    }
    
    # 分析最近的对话
    recent_messages = history[-5:]  # 只分析最近5条消息
    
    for message in recent_messages:
        if isinstance(message, dict) and 'content' in message:
            content = message['content']
            # 提取提到的病害
            disease = find_best_match(content, language)
            if disease:
                context_info['recent_diseases'].append(disease)
            
            # 提取意图
            intent = detect_intent(content, language)
            if intent != 'other':
                context_info['recent_intents'].append(intent)
    
    # 确定对话主题
    if context_info['recent_diseases']:
        # 取最近提到的病害
        context_info['conversation_topic'] = context_info['recent_diseases'][-1]
    elif context_info['recent_intents']:
        # 取最近的意图
        context_info['conversation_topic'] = context_info['recent_intents'][-1]
    
    # 检测是否是跟进问题
    if len(history) > 1:
        last_user_message = None
        for message in reversed(history):
            if isinstance(message, dict) and message.get('role') == 'user':
                last_user_message = message.get('content', '')
                break
        
        if last_user_message:
            # 检查是否包含跟进问题的关键词
            follow_up_keywords = ['还有', '另外', '再', '又', '继续', 'more', 'also', 'another', 'further']
            for keyword in follow_up_keywords:
                if keyword in last_user_message.lower():
                    context_info['follow_up_question'] = True
                    break
    
    return context_info

def optimize_response_based_on_context(response, context_info, language='zh'):
    """基于上下文优化回复
    """
    # 如果是跟进问题，添加承接语
    if context_info['follow_up_question']:
        if language == 'en':
            response['response'] = "Additionally, " + response['response']
        else:
            response['response'] = "另外，" + response['response']
    
    # 如果有对话主题，在回复中体现
    if context_info['conversation_topic']:
        if language == 'en':
            if context_info['conversation_topic'] in disease_mapping_en:
                disease_name = disease_mapping_en[context_info['conversation_topic']]
                response['response'] = f"Regarding {disease_name}, " + response['response']
        else:
            if context_info['conversation_topic'] in disease_mapping:
                disease_name = disease_mapping[context_info['conversation_topic']]
                response['response'] = f"关于{disease_name}，" + response['response']
    
    return response

def handle_fuzzy_input(text, language='zh'):
    """处理模糊输入
    包括拼写错误、语法错误和不完整指令的处理
    """
    # 去除多余空格
    text = ' '.join(text.split())
    
    # 处理常见的拼写错误（中文）
    chinese_corrections = {
        '玉未': '玉米',
        '玉来': '玉米',
        '病海': '病害',
        '防冶': '防治',
        '施肥': '施肥',
        '洒药': '打药',
        '喷药': '打药'
    }
    
    # 处理常见的拼写错误（英文）
    english_corrections = {
        'cornn': 'corn',
        'desease': 'disease',
        'fertilzer': 'fertilizer',
        'pesticied': 'pesticide',
        'fungicde': 'fungicide'
    }
    
    if language == 'zh':
        for wrong, correct in chinese_corrections.items():
            text = text.replace(wrong, correct)
    else:
        for wrong, correct in english_corrections.items():
            text = text.replace(wrong, correct)
    
    # 处理不完整指令
    if len(text) < 3:
        if language == 'en':
            return "Please provide more details about your question."
        else:
            return "请提供更详细的信息。"
    
    # 处理模糊表达
    fuzzy_phrases = {
        '怎么弄': '如何处理',
        '怎么办': '如何处理',
        '怎么样': '如何',
        '什么情况': '什么问题',
        'what to do': 'how to handle',
        'what\'s up': 'what\'s the problem',
        'how about': 'how to'
    }
    
    for fuzzy, clear in fuzzy_phrases.items():
        if fuzzy in text.lower():
            text = text.replace(fuzzy, clear)
    
    return text

def detect_language_switch(text):
    """检测语言切换指令
    识别用户是否要求切换语言
    """
    text_lower = text.lower()
    
    # 中文切换到英文
    if any(phrase in text_lower for phrase in ['说英语', 'English', '英文', '切换到英文', 'change to english']):
        return 'en'
    
    # 英文切换到中文
    if any(phrase in text_lower for phrase in ['说中文', 'Chinese', '中文', '切换到中文', 'change to chinese']):
        return 'zh'
    
    # 不切换语言
    return None

def get_local_response(message, language='zh'):
    """本地模拟回复（当API不可用时）"""
    message_lower = message.lower()
    
    # 使用新的匹配算法
    matched_key = find_best_match(message, language)
    
    # 健康玉米
    if matched_key == 'healthy':
        if language == 'en':
            return {
                'response': 'Healthy corn plants show the following characteristics:\n\n1. **Leaf Color**: Leaves are green and normal without any yellowing or spots\n2. **Growth Status**: Plants grow vigorously with good vigor\n3. **Leaf Texture**: Leaves are glossy and spread out flat\n4. **Stem Condition**: Stems are thick and strong\n5. **Growth Stage**: Normal photosynthesis and growth development\n\n**Management Suggestions**:\n- Continue normal field management\n- Apply fertilizers reasonably based on soil fertility\n- Water appropriately to maintain soil moisture\n- Timely remove weeds from the field\n- Regularly monitor for pests and diseases\n- Consider preventive fungicide application during high humidity periods',
                'suggestions': [
                    'What diseases should I watch out for?',
                    'How to improve corn yield?',
                    'When is the best time to apply fertilizer?'
                ]
            }
        else:
            return {
                'response': '健康玉米植株具有以下特征：\n\n1. **叶片颜色**：叶片绿色正常，无发黄、无病斑\n2. **生长状态**：植株生长旺盛，长势良好\n3. **叶片形态**：叶片舒展，有光泽\n4. **茎秆状况**：茎秆粗壮有力\n5. **生长阶段**：能正常进行光合作用和生长发育\n\n**管理建议**：\n• 继续保持正常田间管理\n• 合理施肥，根据土壤肥力情况施用肥料\n• 适当浇水，保持土壤湿润\n• 及时清除田间杂草\n• 定期监测病虫害发生情况\n• 高温多湿季节可考虑预防性喷药',
                'suggestions': [
                    '有哪些病害需要注意预防？',
                    '如何提高玉米产量？',
                    '什么时候施肥效果最好？'
                ]
            }
    
    # 玉米锈病
    elif matched_key == 'rust':
        if language == 'en':
            return {
                'response': 'Corn rust is a fungal disease that requires timely management:\n\n**Symptoms**:\n• Yellow-brown to dark-brown urediniospores appear on both sides of leaves\n• Elliptical or oblong pustules\n• Epidermis ruptures releasing rust-colored powder\n• In later stages, black overwintering spores form\n\n**Impact**:\n• Affects photosynthesis causing leaf senescence\n• Can cause 20-30% yield loss in severe cases\n• Reduces grain quality\n\n**Control Measures**:\n1. **Agricultural Control**: Remove diseased plant residues promptly, plant at recommended density\n2. **Chemical Control**: Spray carbendazim, chlorothalonil, or triadimefon fungicides at early disease stage\n3. **Prevention**: Choose disease-resistant varieties, rotate crops',
                'suggestions': [
                    'What fungicides are most effective?',
                    'How to prevent corn rust?',
                    'When should I start spraying?'
                ]
            }
        else:
            return {
                'response': '玉米锈病是一种真菌性疾病，需要及时防治：\n\n**病症表现**:\n• 叶片两面产生黄褐色至暗褐色夏孢子堆\n• 椭圆形或长椭圆形病斑\n• 表皮破裂后散出铁锈色粉末\n• 后期产生黑色冬孢子堆\n\n**影响危害**:\n• 影响光合作用，导致叶片早衰\n• 严重时可造成20-30%的产量损失\n• 降低籽粒品质\n\n**防治措施**:\n1. **农业防治**: 及时清除病残体，合理密植\n2. **化学防治**: 发病初期喷施多菌灵、百菌清或三唑酮等杀菌剂\n3. **预防**: 选用抗病品种，合理轮作',
                'suggestions': [
                    '用什么杀菌剂效果最好？',
                    '如何预防玉米锈病？',
                    '玉米锈病会影响产量吗？'
                ]
            }
    
    # 玉米枯萎病/大斑病
    elif matched_key == 'blight':
        if language == 'en':
            return {
                'response': 'Corn blight (Northern Leaf Blight) is a serious fungal disease:\n\n**Symptoms**:\n• Long elliptical or cigar-shaped grayish-green to tan lesions\n• Lesions are 2-15 cm long\n• Lower leaves affected first\n• Severe cases cover entire leaves\n\n**Impact**:\n• Reduces photosynthetic area significantly\n• Can cause 30-50% yield loss in severe infections\n• Weakens plant vigor\n\n**Control Measures**:\n1. **Agricultural Control**: Remove infected debris, rotate crops 2-3 years\n2. **Chemical Control**: Apply propiconazole or azoxystrobin\n3. **Prevention**: Plant resistant hybrids',
                'suggestions': [
                    'Best fungicide for blight?',
                    'Resistant varieties?',
                    'How does blight spread?'
                ]
            }
        else:
            return {
                'response': '玉米枯萎病（大斑病）是一种严重的真菌性病害：\n\n**病症表现**:\n• 叶片上产生长椭圆形或雪茄形的灰绿色至黄褐色病斑\n• 病斑长度可达2-15厘米\n• 先从下部叶片开始发病\n• 严重时病斑可覆盖整个叶片\n\n**影响危害**:\n• 严重影响光合作用面积\n• 严重感染时可造成30-50%产量损失\n• 导致植株长势衰弱\n\n**防治措施**:\n1. **农业防治**: 清除病残体，实行2-3年轮作\n2. **化学防治**: 喷施丙环唑、嘧菌酯等杀菌剂\n3. **预防**: 种植抗病品种',
                'suggestions': [
                    '枯萎病用什么杀菌剂效果最好？',
                    '哪些品种抗枯萎病？',
                    '枯萎病是怎么传播的？'
                ]
            }
    
    # 褐斑病
    elif matched_key == 'brown_spot':
        if language == 'en':
            return {
                'response': 'Brown spot disease affects corn leaves:\n\n**Symptoms**:\n• Small oval to circular brown spots on leaves\n• Spots 0.5-2 cm in diameter\n• Yellow halos around older lesions\n• Spots can merge forming larger dead areas\n\n**Impact**:\n• Reduces photosynthesis leaf area\n• 10-20% yield reduction if upper leaves infected early\n• Affects grain filling\n\n**Control Measures**:\n1. **Agricultural Control**: Rotate crops, remove debris\n2. **Chemical Control**: Apply difenoconazole or azoxystrobin\n3. **Prevention**: Use disease-free seeds',
                'suggestions': [
                    'How to prevent brown spot?',
                    'Best fungicides for brown spot?',
                    'Does brown spot affect yield?'
                ]
            }
        else:
            return {
                'response': '褐斑病主要危害玉米叶片：\n\n**病症表现**:\n• 叶片上产生椭圆形至圆形的褐色病斑\n• 病斑直径0.5-2厘米\n• 老病斑周围有黄色晕圈\n• 病斑可愈合形成坏死区\n\n**影响危害**:\n• 减少光合作用叶面积\n• 早期感染上部叶片可减产10-20%\n• 影响籽粒灌浆\n\n**防治措施**:\n1. **农业防治**: 轮作换茬，清除病残体\n2. **化学防治**: 喷施苯醚甲环唑或嘧菌酯\n3. **预防**: 使用无病种子',
                'suggestions': [
                    '如何预防褐斑病？',
                    '褐斑病用什么杀菌剂好？',
                    '褐斑病对产量影响大吗？'
                ]
            }
    
    # 灰斑病
    elif matched_key == 'grey_leaf_spot':
        if language == 'en':
            return {
                'response': 'Gray leaf spot is one of the most damaging corn diseases:\n\n**Symptoms**:\n• Rectangular tan to brown lesions bounded by veins\n• Lesions 2-12 cm long, 0.3-1 cm wide\n• Grayish spore masses on lower leaf surface\n• Starts on lower leaves, progresses upward\n\n**Impact**:\n• Severely reduces photosynthetic capacity\n• 30-70% yield loss in severe cases\n• Premature plant death\n\n**Control Measures**:\n1. **Agricultural Control**: Rotate with non-host crops, tillage to bury residue\n2. **Chemical Control**: Apply strobilurin fungicides at tassel emergence\n3. **Prevention**: Choose resistant hybrids',
                'suggestions': [
                    'Best fungicides for gray leaf spot?',
                    'How to reduce through tillage?',
                    'Resistant varieties?'
                ]
            }
        else:
            return {
                'response': '灰斑病是最具破坏性的玉米病害之一：\n\n**病症表现**:\n• 病斑长方形，浅褐色至褐色，边界受叶脉限制\n• 病斑长2-12厘米，宽0.3-1厘米\n• 叶片下表面有灰色霉层\n• 从下层叶片开始，向上蔓延\n\n**影响危害**:\n• 严重削弱光合作用\n• 严重时减产30-70%\n• 导致植株提前枯死\n\n**防治措施**:\n1. **农业防治**: 与非寄主作物轮作，深翻土壤\n2. **化学防治**: 抽雄期喷施甲氧基丙烯酸酯类杀菌剂\n3. **预防**: 选择抗病杂交品种',
                'suggestions': [
                    '灰斑病用什么杀菌剂效果最好？',
                    '如何通过耕作减少灰斑病？',
                    '哪些品种抗灰斑病？'
                ]
            }
    
    # 玉米黑粉病
    elif matched_key == 'corn_smut':
        if language == 'en':
            return {
                'response': 'Corn smut forms galls on corn:\n\n**Symptoms**:\n• Grayish-white to silvery galls on ears, tassels, stalks\n• Galls initially covered with silvery membrane\n• Mature galls turn dark brown, release black spores\n• Infected ears may become galls\n\n**Impact**:\n• Direct damage to ears reduces yield\n• Quality severely affected\n• Spores persist in soil for years\n\n**Control Measures**:\n1. **Agricultural Control**: Remove galls before rupture, rotate crops\n2. **Chemical Control**: Seed treatment with systemic fungicides\n3. **Prevention**: Plant resistant varieties',
                'suggestions': [
                    'Is corn smut edible?',
                    'How to prevent corn smut?',
                    'Does corn smut spread easily?'
                ]
            }
        else:
            return {
                'response': '玉米黑粉病在玉米上形成菌瘿：\n\n**病症表现**:\n• 果穗、雄穗、茎秆上形成灰白色至银灰色菌瘿\n• 菌瘿初期被银白色膜包裹\n• 成熟后变暗褐色，释放黑色冬孢子\n• 感染果穗可能被菌瘿取代\n\n**影响危害**:\n• 直接危害果穗导致减产\n• 品质严重受影响\n• 孢子在土壤中可存活多年\n\n**防治措施**:\n1. **农业防治**: 菌瘿破裂前摘除，实行轮作\n2. **化学防治**: 种子处理使用系统性杀菌剂\n3. **预防**: 种植抗病品种',
                'suggestions': [
                    '玉米黑粉病能吃吗？',
                    '如何预防玉米黑粉病？',
                    '黑粉病容易传播吗？'
                ]
            }
    
    # 霜霉病
    elif matched_key == 'downy_mildew':
        if language == 'en':
            return {
                'response': 'Downy mildew in warm, humid conditions:\n\n**Symptoms**:\n• Yellow to pale green streaks on leaves\n• White to grayish downy growth on lower leaf surface\n• Infected plants stunted\n• Poor ear development\n\n**Impact**:\n• Severe stunting\n• Complete crop failure in susceptible varieties\n• Favors wet, warm weather\n\n**Control Measures**:\n1. **Agricultural Control**: Improve drainage, reduce density\n2. **Chemical Control**: Apply metalaxyl or propamocarb\n3. **Prevention**: Plant resistant varieties',
                'suggestions': [
                    'What weather favors downy mildew?',
                    'Best prevention methods?',
                    'Resistant varieties?'
                ]
            }
        else:
            return {
                'response': '霜霉病在温暖潮湿条件下尤为严重：\n\n**病症表现**:\n• 叶片出现黄色至浅绿色条纹\n• 叶片下表面产生白色至灰白色霜状霉层\n• 感染植株矮化\n• 果穗发育不良\n\n**影响危害**:\n• 导致植株严重矮化\n• 感病品种可绝收\n• 高温潮湿有利于发病\n\n**防治措施**:\n1. **农业防治**: 改善排水，合理密植\n2. **化学防治**: 甲霜灵或霜霉威处理\n3. **预防**: 种植抗病品种',
                'suggestions': [
                    '什么气候容易发生霜霉病？',
                    '霜霉病最佳预防方法？',
                    '哪些品种抗霜霉病？'
                ]
            }
    
    # 粘虫/草地贪夜蛾
    elif matched_key == 'fall-armyworm-larva':
        if language == 'en':
            return {
                'response': 'Fall armyworm is a destructive pest:\n\n**Symptoms**:\n• Young larvae create window-pane appearance\n• Older larvae cause ragged feeding damage\n• Large larvae consume entire leaves\n• Frass visible at whorl and ear zone\n\n**Impact**:\n• Complete defoliation if not controlled\n• Ear damage reduces yield and quality\n• Rapid reproduction causes outbreaks\n\n**Control Measures**:\n1. **Agricultural Control**: Use pheromone traps\n2. **Biological Control**: Release Trichogramma wasps, apply Bt\n3. **Chemical Control**: Chlorantraniliprole or emamectin benzoate',
                'suggestions': [
                    'Best pesticides for armyworm?',
                    'How to identify damage?',
                    'Natural enemies?'
                ]
            }
        else:
            return {
                'response': '粘虫（草地贪夜蛾）是破坏性极强的害虫：\n\n**病症表现**:\n• 幼虫初期形成"窗孔"状被害状\n• 老熟幼虫造成叶片缺刻\n• 大龄幼虫吃光叶片，只剩叶脉\n• 喇叭口和果穗处有虫粪\n\n**影响危害**:\n• 不防治可导致植株完全光秃\n• 果穗被害降低产量和品质\n• 繁殖速度快，容易暴发\n\n**防治措施**:\n1. **农业防治**: 使用性诱剂诱捕监测\n2. **生物防治**: 释放赤眼蜂，喷施Bt\n3. **化学防治**: 氯虫苯甲酰胺或甲维盐',
                'suggestions': [
                    '粘虫用什么农药效果最好？',
                    '如何识别粘虫危害？',
                    '粘虫的天敌有哪些？'
                ]
            }
    
    # 玉米条纹病
    elif matched_key == 'maize-streak-disease':
        if language == 'en':
            return {
                'response': 'Maize streak disease from leafhopper virus:\n\n**Symptoms**:\n• Yellow to white streaks along leaf veins\n• Streaks from base upward\n• Infected plants stunted\n• May fail to produce ears\n\n**Impact**:\n• Severely stunts growth\n• 50-100% yield loss in susceptible varieties\n• Early infection most damaging\n\n**Control Measures**:\n1. **Agricultural Control**: Remove infected plants early\n2. **Chemical Control**: Control leafhoppers with imidacloprid\n3. **Prevention**: Plant resistant varieties',
                'suggestions': [
                    'How does streak spread?',
                    'Control leafhoppers?',
                    'Resistant varieties?'
                ]
            }
        else:
            return {
                'response': '玉米条纹病由叶蝉传播的病毒引起：\n\n**病症表现**:\n• 沿叶脉产生黄色至白色条纹\n• 条纹从叶片基部向上延伸\n• 感染植株矮化\n• 严重时无法抽穗\n\n**影响危害**:\n• 严重抑制植株生长\n• 感病品种减产50-100%\n• 早期感染损害更严重\n\n**防治措施**:\n1. **农业防治**: 早期拔除病株\n2. **化学防治**: 吡虫啉控制叶蝉\n3. **预防**: 种植抗病品种',
                'suggestions': [
                    '条纹病是怎么传播的？',
                    '如何有效控制叶蝉？',
                    '哪些品种抗条纹病？'
                ]
            }
    
    # 黄螟
    elif matched_key == 'yellow-stem-borer':
        if language == 'en':
            return {
                'response': 'Yellow stem borer bores into corn stems:\n\n**Symptoms**:\n• \"Dead heart\" in young plants\n• Pinhole entrance wounds on stems\n• Frass exuded from holes\n• Stalks may break\n\n**Impact**:\n• Lodging and stalk breakage\n• Damages ear development\n• 20-40% loss in severe infestations\n\n**Control Measures**:\n1. **Agricultural Control**: Remove crop residues\n2. **Biological Control**: Release Trichogramma wasps\n3. **Chemical Control**: Chlorantraniliprole granules',
                'suggestions': [
                    'How to detect early?',
                    'Best control timing?',
                    'Natural enemies?'
                ]
            }
        else:
            return {
                'response': '黄螟危害玉米茎秆：\n\n**病症表现**:\n• 幼苗期形成"枯心苗"\n• 茎秆有针孔状入孔\n• 入孔处有虫粪\n• 茎秆可能折断\n\n**影响危害**:\n• 导致倒伏和折断\n• 损害果穗发育\n• 严重时损失20-40%\n\n**防治措施**:\n1. **农业防治**: 清除残体，使用无虫种子\n2. **生物防治**: 释放赤眼蜂\n3. **化学防治**: 氯虫苯甲酰胺颗粒剂',
                'suggestions': [
                    '如何及早发现黄螟危害？',
                    '最佳防治时期？',
                    '黄螟的天敌有哪些？'
                ]
            }
    
    # 施肥问题
    elif matched_key == 'fertilizer':
        if language == 'en':
            return {
                'response': 'Proper fertilization is crucial for corn:\n\n**Key Nutrients**:\n1. **Nitrogen (N)**: Most important, promotes leaf growth. 150-250 kg/ha split\n2. **Phosphorus (P)**: Root development. 50-100 kg/ha base\n3. **Potassium (K)**: Stalk strength. 100-150 kg/ha\n\n**Application Tips**:\n• Apply P and K as base fertilizer\n• Split N: 40% base, 60% top dressing at V6 and V12\n• Avoid excessive N\n\n**Deficiency Signs**:\n• N: Pale green or yellow lower leaves\n• P: Purple or red discoloration\n• K: Yellow leaf margins',
                'suggestions': [
                    'Identify nutrient deficiencies?',
                    'Organic fertilizers for corn?',
                    'When apply top dressing?'
                ]
            }
        else:
            return {
                'response': '合理施肥是玉米健康生长的关键：\n\n**主要营养元素**:\n1. **氮肥(N)**: 促进叶片生长，每亩150-250公斤，分次施用\n2. **磷肥(P)**: 促进根系发育，每亩50-100公斤作基肥\n3. **钾肥(K)**: 提高茎秆强度，每亩100-150公斤\n\n**施肥技巧**:\n• 磷钾肥播种前作基肥\n• 氮肥分次: 40%基肥，60%大喇叭口期和抽雄期追施\n• 避免过量氮肥\n\n**缺素症状**:\n• 缺氮: 下部叶片淡绿色或黄色\n• 缺磷: 叶片紫色或红色\n• 缺钾: 叶缘叶尖焦枯',
                'suggestions': [
                    '如何识别营养缺乏症？',
                    '玉米用什么有机肥好？',
                    '什么时候追肥效果最好？'
                ]
            }
    
    # 农药问题
    elif any(k in message_lower for k in ['农药', 'pesticide', '杀菌剂', 'fungicide', '杀虫剂', '多菌灵', '百菌清', '三唑酮', '氯虫', '吡虫啉']):
        if language == 'en':
            return {
                'response': 'Common pesticides for corn disease and pest control:\n\n**Fungicides (for diseases)**:\n1. **Carbendazim**: Controls blight, brown spot, leaf spot\n2. **Chlorothalonil**: Broad-spectrum, for rust and blight\n3. **Triadimefon**: Specifically for rust diseases\n4. **Azoxystrobin**: For gray leaf spot, northern leaf blight\n5. **Propiconazole**: Systemic, for various fungal diseases\n\n**Insecticides (for pests)**:\n1. **Chlorantraniliprole**: For armyworm, corn borer\n2. **Imidacloprid**: For aphids, leafhoppers\n3. **Emamectin benzoate**: For caterpillars\n\n**Application Tips**:\n• Spray in early morning or evening\n• Ensure good coverage\n• Follow label rates\n• Alternate products to avoid resistance',
                'suggestions': [
                    'Which fungicide for rust?',
                    'How to control armyworm?',
                    'Safe pesticide handling?'
                ]
            }
        else:
            return {
                'response': '玉米病虫害防治常用农药：\n\n**杀菌剂（防治病害）**:\n1. **多菌灵**: 防治大斑病、褐斑病、叶斑病\n2. **百菌清**: 广谱杀菌，防治锈病、大斑病\n3. **三唑酮**: 专治锈病类病害\n4. **嘧菌酯**: 防治灰斑病、大斑病\n5. **丙环唑**: 内吸性杀菌剂，防治多种真菌病害\n\n**杀虫剂（防治虫害）**:\n1. **氯虫苯甲酰胺**: 防治粘虫、玉米螟\n2. **吡虫啉**: 防治蚜虫、叶蝉\n3. **甲维盐**: 防治鳞翅目害虫幼虫\n\n**使用建议**:\n• 早晚喷药效果最佳\n• 确保喷洒均匀\n• 按推荐剂量使用\n• 交替用药避免抗药性',
                'suggestions': [
                    '锈病用什么杀菌剂？',
                    '如何防治粘虫？',
                    '农药安全使用注意事项？'
                ]
            }
    
    # 病害症状问题
    elif any(k in message_lower for k in ['症状', 'symptom', '表现', '特征', '识别', '怎么判断', '如何辨别']):
        if language == 'en':
            return {
                'response': 'How to identify corn diseases by symptoms:\n\n**Leaf Spots**:\n• Large elliptical gray-brown spots = Northern Leaf Blight\n• Small circular brown spots = Brown Spot\n• Rectangular gray spots = Gray Leaf Spot\n• Orange-brown pustules = Rust\n\n**Whole Plant Symptoms**:\n• Stunting + yellow streaks = Maize Streak Virus\n• Tassel deformation = Downy Mildew\n• Black galls on ears/stalks = Corn Smut\n\n**Insect Damage**:\n• Ragged leaf feeding = Armyworm\n• Stalk boring holes = Corn Borer\n• Window-pane feeding = Young larvae\n\n**Diagnosis Tips**:\n1. Check lower leaves first\n2. Look for patterns (spots, streaks)\n3. Note plant growth stage\n4. Consider recent weather',
                'suggestions': [
                    'How to identify rust?',
                    'Signs of corn borer damage?',
                    'Early disease detection?'
                ]
            }
        else:
            return {
                'response': '如何通过症状识别玉米病害：\n\n**叶片斑点类**:\n• 大型椭圆形灰褐色病斑 = 大斑病\n• 小型圆形褐色病斑 = 褐斑病\n• 长方形灰色病斑 = 灰斑病\n• 橙褐色铁锈状孢子堆 = 锈病\n\n**整株症状类**:\n• 矮化+黄色条纹 = 条纹病毒病\n• 雄穗畸形 = 霜霉病\n• 果穗/茎秆黑色菌瘿 = 黑粉病\n\n**虫害特征**:\n• 叶片缺刻被吃 = 粘虫\n• 茎秆有蛀孔 = 玉米螟\n• 窗孔状被害 = 低龄幼虫\n\n**诊断技巧**:\n1. 先检查下部叶片\n2. 观察病斑形态和分布\n3. 注意植株生长阶段\n4. 结合近期天气情况',
                'suggestions': [
                    '如何识别锈病？',
                    '玉米螟危害症状？',
                    '早期病害如何发现？'
                ]
            }
    
    # 预防问题
    elif any(k in message_lower for k in ['预防', 'prevent', '防止', '避免', '怎么防']):
        if language == 'en':
            return {
                'response': 'Key strategies for preventing corn diseases:\n\n**Before Planting**:\n1. Choose resistant varieties\n2. Treat seeds with fungicides\n3. Rotate crops (2-3 years)\n4. Deep plow to bury residues\n\n**During Growth**:\n1. Maintain proper plant density\n2. Ensure good drainage\n3. Apply balanced fertilizers\n4. Monitor fields regularly\n\n**After Harvest**:\n1. Remove crop residues\n2. Destroy infected plants\n3. Clean equipment\n\n**Weather-Based Prevention**:\n• High humidity: Watch for fungal diseases\n• Warm + wet: Risk of downy mildew\n• Dry periods: Monitor for pests',
                'suggestions': [
                    'Best resistant varieties?',
                    'Crop rotation benefits?',
                    'Early warning signs?'
                ]
            }
        else:
            return {
                'response': '玉米病害预防的关键策略：\n\n**播种前预防**:\n1. 选择抗病品种\n2. 种子包衣处理\n3. 实行轮作（2-3年）\n4. 深翻土壤掩埋病残体\n\n**生长期预防**:\n1. 合理密植\n2. 保持良好排水\n3. 平衡施肥\n4. 定期田间巡查\n\n**收获后预防**:\n1. 清除秸秆残体\n2. 销毁病株\n3. 清洁农机具\n\n**天气预警**:\n• 高湿天气：注意真菌病害\n• 温暖潮湿：霜霉病风险高\n• 干旱时期：监测虫害',
                'suggestions': [
                    '哪些品种抗病性好？',
                    '轮作有什么好处？',
                    '病害早期预警信号？'
                ]
            }
    
    # 产量问题
    elif any(k in message_lower for k in ['产量', 'yield', '增产', '高产']):
        if language == 'en':
            return {
                'response': 'Strategies to improve corn yield:\n\n**Key Factors**:\n1. **Variety Selection**: High-yield varieties for your region\n2. **Planting Density**: 60,000-75,000 plants/ha\n3. **Water Management**: Adequate water at tasseling\n4. **Nutrient Management**: Balanced fertilization\n\n**Critical Stages**:\n• V6: First N top dressing\n• V12: Second N, peak water need\n• Silking: Ear development critical\n• Grain filling: Good leaf health\n\n**Modern Technologies**:\n• Precision planting\n• Drip irrigation\n• Foliar fertilizers',
                'suggestions': [
                    'Best variety for yield?',
                    'Improve corn quality?',
                    'Optimal planting density?'
                ]
            }
        else:
            return {
                'response': '提高玉米产量的策略：\n\n**关键因素**:\n1. **品种选择**: 选择适合当地的高产品种\n2. **种植密度**: 每亩4500-5500株\n3. **水分管理**: 大喇叭口期和灌浆期保证水分\n4. **养分管理**: 合理施肥\n\n**关键生长期**:\n• 大喇叭口期(V6): 第一次追氮\n• 抽雄期(V12): 第二次追氮，需水高峰\n• 吐丝期: 果穗发育关键期\n• 灌浆期: 保证叶片健康\n\n**现代农业技术**:\n• 精量播种\n• 滴灌技术\n• 灌浆期叶面肥',
                'suggestions': [
                    '什么品种产量最高？',
                    '如何提高玉米品质？',
                    '最佳种植密度？'
                ]
            }
    
    # 通用回复
    else:
        if language == 'en':
            return {
                'response': 'Thank you for your question about corn disease prevention!\n\nI can help you with:\n• Identifying corn diseases and pests\n• Providing prevention and treatment plans\n• Recommending appropriate pesticides and fertilizers\n• Answering questions about corn planting techniques\n\nPlease describe the symptoms you observe on your corn plants, or tell me which specific disease you would like to learn about.',
                'suggestions': [
                    'Tell me about corn blight',
                    'How to prevent fall armyworm?',
                    'What is grey leaf spot disease?'
                ]
            }
        else:
            return {
                'response': '感谢您关于玉米病害防治的提问！\n\n我可以帮您解答：\n• 玉米病虫害识别与诊断\n• 病害防治方案制定\n• 农药化肥推荐使用\n• 玉米种植技术指导\n\n请描述您观察到的玉米植株症状，或者告诉我您想了解的具体病害，我会为您提供专业的防治建议。',
                'suggestions': [
                    '介绍玉米枯萎病的防治方法',
                    '如何预防粘虫虫害？',
                    '灰斑病是什么？如何防治？'
                ]
            }

def get_followup_suggestions(user_message, ai_response, language='zh'):
    """根据对话内容生成跟进建议"""
    suggestions = []
    message_lower = user_message.lower()
    
    if any(k in message_lower for k in ['锈病', 'rust', '玉米锈']):
        suggestions = [
            '用什么杀菌剂效果最好？' if language == 'zh' else 'What fungicides are most effective?',
            '如何预防玉米锈病？' if language == 'zh' else 'How to prevent corn rust?',
            '玉米锈病会影响产量吗？' if language == 'zh' else 'Will corn rust affect yield?'
        ]
    elif any(k in message_lower for k in ['枯萎病', 'blight', '大斑病']):
        suggestions = [
            '枯萎病用什么杀菌剂效果最好？' if language == 'zh' else 'Best fungicide for blight?',
            '哪些玉米品种抗枯萎病？' if language == 'zh' else 'Which varieties resist blight?',
            '枯萎病是怎么传播的？' if language == 'zh' else 'How does blight spread?'
        ]
    elif any(k in message_lower for k in ['褐斑病', 'brown_spot', '褐斑']):
        suggestions = [
            '如何预防褐斑病？' if language == 'zh' else 'How to prevent brown spot?',
            '褐斑病用什么杀菌剂好？' if language == 'zh' else 'Best fungicides for brown spot?',
            '褐斑病对产量影响大吗？' if language == 'zh' else 'Does brown spot affect yield?'
        ]
    elif any(k in message_lower for k in ['灰斑病', 'grey_leaf_spot', '灰斑']):
        suggestions = [
            '灰斑病用什么杀菌剂效果最好？' if language == 'zh' else 'Best fungicides for gray leaf spot?',
            '如何通过耕作减少灰斑病？' if language == 'zh' else 'How to reduce through tillage?',
            '哪些品种抗灰斑病？' if language == 'zh' else 'Which varieties resist gray leaf spot?'
        ]
    elif any(k in message_lower for k in ['黑粉病', 'corn_smut', '黑粉']):
        suggestions = [
            '玉米黑粉病能吃吗？' if language == 'zh' else 'Is corn smut edible?',
            '如何预防玉米黑粉病？' if language == 'zh' else 'How to prevent corn smut?',
            '黑粉病容易传播吗？' if language == 'zh' else 'Does corn smut spread easily?'
        ]
    elif any(k in message_lower for k in ['霜霉病', 'downy_mildew', '霜霉']):
        suggestions = [
            '什么气候容易发生霜霉病？' if language == 'zh' else 'What weather favors downy mildew?',
            '霜霉病最佳预防方法？' if language == 'zh' else 'Best prevention methods?',
            '哪些品种抗霜霉病？' if language == 'zh' else 'Which varieties resist downy mildew?'
        ]
    elif any(k in message_lower for k in ['粘虫', 'armyworm', '草地贪夜蛾', 'fall-armyworm', '幼虫']):
        suggestions = [
            '粘虫用什么农药效果最好？' if language == 'zh' else 'Best pesticides for armyworm?',
            '如何识别粘虫危害？' if language == 'zh' else 'How to identify damage?',
            '粘虫的天敌有哪些？' if language == 'zh' else 'Natural enemies of armyworm?'
        ]
    elif any(k in message_lower for k in ['条纹病', 'maize-streak', '条纹', '花叶病']):
        suggestions = [
            '条纹病是怎么传播的？' if language == 'zh' else 'How does streak spread?',
            '如何有效控制叶蝉？' if language == 'zh' else 'Control leafhoppers?',
            '哪些品种抗条纹病？' if language == 'zh' else 'Resistant varieties?'
        ]
    elif any(k in message_lower for k in ['黄螟', 'yellow-stem-borer', '玉米螟', '螟虫']):
        suggestions = [
            '如何及早发现黄螟危害？' if language == 'zh' else 'How to detect early?',
            '最佳防治时期是什么时候？' if language == 'zh' else 'Best control timing?',
            '黄螟的天敌有哪些？' if language == 'zh' else 'Natural enemies of stem borer?'
        ]
    elif any(k in message_lower for k in ['施肥', 'fertilizer', '肥料', '氮肥', '钾肥']):
        suggestions = [
            '如何识别营养缺乏症？' if language == 'zh' else 'Identify nutrient deficiencies?',
            '玉米用什么有机肥好？' if language == 'zh' else 'Organic fertilizers for corn?',
            '什么时候追肥效果最好？' if language == 'zh' else 'When apply top dressing?'
        ]
    elif any(k in message_lower for k in ['产量', 'yield', '增产', '高产']):
        suggestions = [
            '什么品种产量最高？' if language == 'zh' else 'Best variety for yield?',
            '如何提高玉米品质？' if language == 'zh' else 'Improve corn quality?',
            '最佳种植密度是多少？' if language == 'zh' else 'Optimal planting density?'
        ]
    elif any(k in message_lower for k in ['健康', 'healthy', '正常']):
        suggestions = [
            '有哪些病害需要注意预防？' if language == 'zh' else 'What diseases should I watch for?',
            '如何提高玉米产量？' if language == 'zh' else 'How to improve corn yield?',
            '什么时候施肥效果最好？' if language == 'zh' else 'When is the best time to fertilize?'
        ]
    else:
        suggestions = [
            '介绍玉米主要病害' if language == 'zh' else 'Introduce main corn diseases',
            '如何预防玉米病害？' if language == 'zh' else 'How to prevent corn diseases?',
            '玉米高产种植技术' if language == 'zh' else 'High-yield corn planting techniques'
        ]
    
    return suggestions

# 静态资源路由（兼容前端样式、脚本）
@app.route('/<path:path>')
def serve_static(path):
    return send_from_directory('web', path)

# 服务results文件夹中的图片
@app.route('/results/<path:filename>')
def serve_results(filename):
    return send_from_directory('results', filename)

# 语音合成API接口
@app.route('/synthesize-speech', methods=['POST'])
def synthesize_speech():
    try:
        data = request.get_json()
        text = data.get('text', '')
        language = data.get('language', 'zh-CN')
        
        if not text:
            return jsonify({'status': 'error', 'message': 'Text is required'})
        
        # 这里可以集成第三方TTS服务，如百度语音、讯飞语音等
        # 目前返回一个模拟的响应，实际项目中需要替换为真实的TTS服务
        
        # 模拟语音合成响应
        response = {
            'status': 'success',
            'message': 'Speech synthesis initiated',
            'text': text,
            'language': language,
            'audio_url': None,  # 实际项目中这里应该返回生成的音频URL
            'tts_provider': 'mock'  # 模拟提供者
        }
        
        return jsonify(response)
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

# 获取历史检测记录
@app.route('/get-history', methods=['GET'])
def get_history():
    try:
        history_folder = os.path.join('history')
        if not os.path.exists(history_folder):
            return jsonify({'status': 'success', 'history': []})
        
        history_files = [f for f in os.listdir(history_folder) if f.endswith('.json')]
        history_files.sort(reverse=True)  # 按时间倒序排序
        
        history = []
        for file in history_files:
            file_path = os.path.join(history_folder, file)
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                # 转换路径为相对路径
                if 'raw_image_path' in data:
                    data['raw_image_path'] = os.path.relpath(data['raw_image_path'])
                if 'annotated_image_path' in data:
                    data['annotated_image_path'] = os.path.relpath(data['annotated_image_path'])
                history.append(data)
        
        return jsonify({'status': 'success', 'history': history})
    except Exception as e:
        print(f"获取历史记录错误: {str(e)}")
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    # 启动服务，0.0.0.0允许局域网访问，端口5004可自定义
    app.run(host='0.0.0.0', port=5004, debug=False)