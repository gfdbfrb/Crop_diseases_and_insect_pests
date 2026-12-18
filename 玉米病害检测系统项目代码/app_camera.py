from flask import Flask, request, jsonify, render_template, send_from_directory
import os
import base64
from ultralytics import YOLO
import uuid
from PIL import Image
import io
from datetime import datetime
import torch
import json
import warnings

warnings.filterwarnings('ignore')

# 修复PyTorch 2.6+的weights_only问题
original_load = torch.load
def patched_load(*args, **kwargs):
    kwargs['weights_only'] = False
    return original_load(*args, **kwargs)
torch.load = patched_load

app = Flask(__name__, template_folder='web', static_folder='web')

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

print("模型加载成功")
print(f"模型类别: {model.names}")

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

# 图片检测接口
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

# 摄像头检测接口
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

# 静态资源路由（兼容前端样式、脚本）
@app.route('/<path:path>')
def serve_static(path):
    return send_from_directory('web', path)

if __name__ == '__main__':
    # 启动服务，0.0.0.0允许局域网访问，端口5002可自定义
    app.run(host='0.0.0.0', port=5002, debug=True)