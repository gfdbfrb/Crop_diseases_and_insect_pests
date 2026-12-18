#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单测试脚本，测试单个函数
"""

import sys
import os

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import detect_language

print("测试detect_language函数...")

# 测试几个简单的例子
test_cases = [
    "我的玉米得了什么病？",
    "What's wrong with my corn?",
    "玉米 rust disease",
    "Corn 锈病"
]

for text in test_cases:
    result = detect_language(text)
    print(f"{text} → {result}")

print("测试完成！")
