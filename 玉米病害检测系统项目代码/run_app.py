#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
运行应用的简单脚本
"""

import sys
import os

print("开始运行应用...")

try:
    import app
    print("应用导入成功")
    
    # 检查模型是否加载成功
    if hasattr(app, 'model'):
        print("模型加载成功")
    else:
        print("模型加载失败")
    
    # 启动服务器
    print("启动Flask服务器...")
    print("服务器将在 http://127.0.0.1:5002 上运行")
    app.app.run(host='0.0.0.0', port=5002, debug=True)
    
except Exception as e:
    print(f"运行时错误: {e}")
    import traceback
    traceback.print_exc()
