import cv2
import base64
import requests
import json

# 测试摄像头是否能够正常打开
print("测试摄像头是否能够正常打开...")
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("❌ 无法打开摄像头")
else:
    print("✅ 摄像头打开成功")
    # 读取一帧
    ret, frame = cap.read()
    if ret:
        print("✅ 成功读取摄像头帧")
        # 将帧转换为base64
        _, buffer = cv2.imencode('.jpg', frame)
        img_base64 = base64.b64encode(buffer).decode('utf-8')
        print(f"✅ 帧转换为base64成功，长度: {len(img_base64)}")
        
        # 测试后端API
        print("\n测试后端API...")
        url = "http://localhost:5004/detect-camera"
        data = {
            "image": f"data:image/jpeg;base64,{img_base64}",
            "language": "zh"
        }
        
        try:
            response = requests.post(url, json=data)
            print(f"✅ API请求成功，状态码: {response.status_code}")
            result = response.json()
            print(f"✅ API响应成功: {result['status']}")
            if 'detections' in result:
                print(f"✅ 检测到 {len(result['detections'])} 个目标")
                for detection in result['detections']:
                    print(f"  - {detection['chinese_class']}: {detection['confidence']:.2f}")
        except Exception as e:
            print(f"❌ API请求失败: {str(e)}")
    else:
        print("❌ 无法读取摄像头帧")
    cap.release()

print("\n测试完成！")