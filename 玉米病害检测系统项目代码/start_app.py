import subprocess
import time

print("启动Flask应用...")

# 启动Flask应用
process = subprocess.Popen(
    ['python', 'app.py'],
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True
)

# 等待应用启动
print("正在启动Flask应用，等待3秒...")
time.sleep(3)

# 检查应用状态
if process.poll() is None:
    print("Flask应用已成功启动并正在运行")
    print("应用运行在: http://127.0.0.1:5004")
    print("按Ctrl+C退出")
    
    # 持续监控应用运行状态
    try:
        while True:
            time.sleep(1)
            if process.poll() is not None:
                print("Flask应用已退出")
                break
    except KeyboardInterrupt:
        print("正在停止Flask应用...")
        process.terminate()
        process.wait()
        print("Flask应用已停止")
else:
    print("Flask应用启动失败")
    stdout, stderr = process.communicate()
    print(f"stdout: {stdout}")
    print(f"stderr: {stderr}")