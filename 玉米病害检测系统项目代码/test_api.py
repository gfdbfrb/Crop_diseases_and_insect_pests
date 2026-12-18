import requests

# 测试健康检查接口
print("测试健康检查接口...")
response = requests.get('http://localhost:8000/api/health')
print(f"状态码: {response.status_code}")
print(f"响应: {response.json()}")
print()

# 测试病害检测接口
print("测试病害检测接口...")
files = {'file': ('test.jpg', open('training_data/images/test/10_jpg.rf.80837fc3fb41c8c12d8f22c6dff42529.jpg', 'rb'), 'image/jpeg')}
response = requests.post('http://localhost:8000/api/detect', files=files)
print(f"状态码: {response.status_code}")
print(f"响应: {response.json()}")
