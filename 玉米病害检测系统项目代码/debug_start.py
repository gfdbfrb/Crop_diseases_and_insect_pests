import sys
import traceback

print("Starting debug script...")
print("Python version:", sys.version)

# 尝试导入app模块
try:
    import app
    print("app module imported successfully")
    
    # 检查app对象是否存在
    if hasattr(app, 'app'):
        print("Flask app object found")
    else:
        print("Flask app object not found")
    
    # 尝试运行app
    print("Attempting to run app...")
    app.app.run(host='0.0.0.0', port=5004, debug=True)
    
except Exception as e:
    print("Error occurred:")
    print(str(e))
    print("\nTraceback:")
    traceback.print_exc()