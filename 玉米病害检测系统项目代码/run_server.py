import subprocess
import sys
import os

os.chdir(r'e:\xwechat_files\wxid_79jgigk16zms22_ecde\msg\file\2026-04\YOLO最终版\YOLO5完善')

print("Starting Flask server...")
print(f"Working directory: {os.getcwd()}")
print(f"Python executable: {sys.executable}")

subprocess.Popen(
    [sys.executable, 'app.py'],
    cwd=r'e:\xwechat_files\wxid_79jgigk16zms22_ecde\msg\file\2026-04\YOLO最终版\YOLO5完善',
    creationflags=subprocess.CREATE_NEW_CONSOLE
)
print("Server started! Access http://localhost:5002")