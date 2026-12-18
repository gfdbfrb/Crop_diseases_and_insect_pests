#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
语言控制功能测试脚本
测试自动语言检测、关键词匹配、意图识别、上下文理解、模糊输入处理和语言切换功能
"""

import sys
import os

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import (
    detect_language,
    find_best_match,
    detect_intent,
    analyze_context,
    handle_fuzzy_input,
    detect_language_switch
)

class LanguageControlTester:
    def __init__(self):
        self.test_cases = {
            'language_detection': [
                # (输入文本, 预期语言, 描述)
                ("我的玉米得了什么病？", 'zh', "中文病害问题"),
                ("What's wrong with my corn?", 'en', "英文病害问题"),
                ("玉米 rust disease", 'zh', "中英混合，含中文"),
                ("Corn 锈病", 'zh', "中英混合，含中文"),
                ("Hello world", 'en', "纯英文"),
                ("你好世界", 'zh', "纯中文"),
                ("12345", 'zh', "纯数字"),
                ("!@#$%", 'zh', "纯符号")
            ],
            'keyword_matching': [
                # (输入文本, 预期关键词, 描述)
                ("玉米锈病怎么办？", 'rust', "中文锈病"),
                ("Corn rust treatment", 'rust', "英文锈病"),
                ("我的玉米有褐斑病", 'brown_spot', "中文褐斑病"),
                ("Brown spot on leaves", 'brown_spot', "英文褐斑病"),
                ("玉米施肥方法", 'fertilizer', "中文施肥"),
                ("Corn fertilizer recommendations", 'fertilizer', "英文施肥"),
                ("粘虫防治", 'fall-armyworm-larva', "中文粘虫"),
                ("Armyworm control", 'fall-armyworm-larva', "英文粘虫")
            ],
            'intent_recognition': [
                # (输入文本, 预期意图, 描述)
                ("我的玉米得了什么病？", 'disease_identification', "病害识别"),
                ("玉米锈病怎么防治？", 'disease_prevention', "病害防治"),
                ("玉米应该怎么施肥？", 'fertilization', "施肥建议"),
                ("如何提高玉米产量？", 'yield_improvement', "产量提高"),
                ("玉米种植管理方法", 'planting_management', "种植管理"),
                ("今天天气怎么样？", 'other', "其他问题")
            ],
            'fuzzy_input': [
                # (输入文本, 预期处理结果, 描述)
                ("玉未锈病", "玉米锈病", "中文拼写错误"),
                ("cornn desease", "corn disease", "英文拼写错误"),
                ("怎么弄", "如何处理", "中文模糊表达"),
                ("what to do", "how to handle", "英文模糊表达"),
                ("  玉米  锈病  ", "玉米 锈病", "多余空格"),
                ("锈", "请提供更详细的信息。", "不完整指令")
            ],
            'language_switch': [
                # (输入文本, 预期语言, 描述)
                ("说英语", 'en', "中文切换到英文"),
                ("change to english", 'en', "英文切换到英文"),
                ("说中文", 'zh', "英文切换到中文"),
                ("change to chinese", 'zh', "英文切换到中文"),
                ("English", 'en', "英文指令"),
                ("中文", 'zh', "中文指令"),
                ("玉米病害", None, "非语言切换指令")
            ],
            'context_analysis': [
                # (对话历史, 预期上下文信息, 描述)
                (
                    [
                        {'role': 'user', 'content': '玉米锈病怎么办？'},
                        {'role': 'assistant', 'content': '玉米锈病的防治方法...'},
                        {'role': 'user', 'content': '还有其他方法吗？'}
                    ],
                    {'recent_diseases': ['rust'], 'follow_up_question': True}, 
                    "跟进问题"
                ),
                (
                    [
                        {'role': 'user', 'content': '玉米施肥方法'},
                        {'role': 'assistant', 'content': '玉米施肥建议...'}
                    ],
                    {'recent_intents': ['fertilization']}, 
                    "施肥意图"
                )
            ]
        }
    
    def test_language_detection(self):
        """测试语言检测功能"""
        print("\n=== 测试语言检测功能 ===")
        total = len(self.test_cases['language_detection'])
        correct = 0
        
        for text, expected, description in self.test_cases['language_detection']:
            result = detect_language(text)
            if result == expected:
                correct += 1
                print(f"✓ {description}: {text} → {result}")
            else:
                print(f"✗ {description}: {text} → {result} (预期: {expected})")
        
        accuracy = (correct / total) * 100
        print(f"语言检测准确率: {accuracy:.1f}%")
        return accuracy
    
    def test_keyword_matching(self):
        """测试关键词匹配功能"""
        print("\n=== 测试关键词匹配功能 ===")
        total = len(self.test_cases['keyword_matching'])
        correct = 0
        
        for text, expected, description in self.test_cases['keyword_matching']:
            # 自动检测语言
            language = detect_language(text)
            result = find_best_match(text, language)
            if result == expected:
                correct += 1
                print(f"✓ {description}: {text} → {result}")
            else:
                print(f"✗ {description}: {text} → {result} (预期: {expected})")
        
        accuracy = (correct / total) * 100
        print(f"关键词匹配准确率: {accuracy:.1f}%")
        return accuracy
    
    def test_intent_recognition(self):
        """测试意图识别功能"""
        print("\n=== 测试意图识别功能 ===")
        total = len(self.test_cases['intent_recognition'])
        correct = 0
        
        for text, expected, description in self.test_cases['intent_recognition']:
            # 自动检测语言
            language = detect_language(text)
            result = detect_intent(text, language)
            if result == expected:
                correct += 1
                print(f"✓ {description}: {text} → {result}")
            else:
                print(f"✗ {description}: {text} → {result} (预期: {expected})")
        
        accuracy = (correct / total) * 100
        print(f"意图识别准确率: {accuracy:.1f}%")
        return accuracy
    
    def test_fuzzy_input(self):
        """测试模糊输入处理功能"""
        print("\n=== 测试模糊输入处理功能 ===")
        total = len(self.test_cases['fuzzy_input'])
        correct = 0
        
        for text, expected, description in self.test_cases['fuzzy_input']:
            # 自动检测语言
            language = detect_language(text)
            result = handle_fuzzy_input(text, language)
            if result == expected:
                correct += 1
                print(f"✓ {description}: {text} → {result}")
            else:
                print(f"✗ {description}: {text} → {result} (预期: {expected})")
        
        accuracy = (correct / total) * 100
        print(f"模糊输入处理准确率: {accuracy:.1f}%")
        return accuracy
    
    def test_language_switch(self):
        """测试语言切换功能"""
        print("\n=== 测试语言切换功能 ===")
        total = len(self.test_cases['language_switch'])
        correct = 0
        
        for text, expected, description in self.test_cases['language_switch']:
            result = detect_language_switch(text)
            if result == expected:
                correct += 1
                print(f"✓ {description}: {text} → {result}")
            else:
                print(f"✗ {description}: {text} → {result} (预期: {expected})")
        
        accuracy = (correct / total) * 100
        print(f"语言切换检测准确率: {accuracy:.1f}%")
        return accuracy
    
    def test_context_analysis(self):
        """测试上下文分析功能"""
        print("\n=== 测试上下文分析功能 ===")
        total = len(self.test_cases['context_analysis'])
        correct = 0
        
        for history, expected, description in self.test_cases['context_analysis']:
            # 自动检测语言
            language = detect_language(history[0]['content'])
            result = analyze_context(history, language)
            
            # 检查关键信息
            match = True
            for key, expected_value in expected.items():
                if key in result:
                    if isinstance(expected_value, list):
                        if set(result[key]) != set(expected_value):
                            match = False
                            break
                    elif result[key] != expected_value:
                        match = False
                        break
            
            if match:
                correct += 1
                print(f"✓ {description}")
            else:
                print(f"✗ {description}: {result}")
        
        accuracy = (correct / total) * 100
        print(f"上下文分析准确率: {accuracy:.1f}%")
        return accuracy
    
    def run_all_tests(self):
        """运行所有测试"""
        print("开始语言控制功能测试...")
        
        accuracies = []
        accuracies.append(self.test_language_detection())
        accuracies.append(self.test_keyword_matching())
        accuracies.append(self.test_intent_recognition())
        accuracies.append(self.test_fuzzy_input())
        accuracies.append(self.test_language_switch())
        accuracies.append(self.test_context_analysis())
        
        average_accuracy = sum(accuracies) / len(accuracies)
        print(f"\n=== 测试结果汇总 ===")
        print(f"平均准确率: {average_accuracy:.1f}%")
        
        if average_accuracy >= 95:
            print("✓ 测试通过！所有功能准确率达到95%以上")
        else:
            print("✗ 测试未通过！准确率未达到95%")
        
        return average_accuracy

if __name__ == "__main__":
    try:
        print("开始运行测试脚本...")
        tester = LanguageControlTester()
        print("创建测试对象成功")
        accuracy = tester.run_all_tests()
        print(f"测试完成，平均准确率: {accuracy:.1f}%")
    except Exception as e:
        print(f"测试过程中出现错误: {e}")
        import traceback
        traceback.print_exc()
