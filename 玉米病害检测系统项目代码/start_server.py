import subprocess
import sys

print("Starting Flask server...")
print("Python executable:", sys.executable)

# 运行app.py并捕获所有输出
process = subprocess.Popen(
    [sys.executable, "app.py"],
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True
)

# 读取输出
stdout, stderr = process.communicate()

print("STDOUT:")
print(stdout)
print("\nSTDERR:")
print(stderr)
print("\nReturn code:", process.returncode)