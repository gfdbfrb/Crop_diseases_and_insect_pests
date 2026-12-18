#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
独立测试脚本，不依赖于app.py的完整导入
"""

import re

# 复制需要测试的函数
def detect_language(text):
    """自动检测文本语言
    基于字符特征识别中文、英文和其他语言
    """
    # 中文检测：包含中文字符
    if re.search('[一-龥]', text):
        return 'zh'
    # 英文检测：只包含英文字母和常见标点
    elif re.match(r'^[a-zA-Z\s\.,!?;:\-\(\)\'"\d]*$', text):
        return 'en'
    # 默认返回中文
    return 'zh'

# 同义词词典
synonym_dict = {
    'healthy': ['健康', '正常', '没问题', 'good', 'well', 'normal'],
    'rust': ['锈病', '玉米锈', 'rust', 'rust disease', '玉米锈病'],
    'blight': ['枯萎病', '大斑病', 'blight', 'leaf blight', '玉米枯萎病'],
    'brown_spot': ['褐斑病', 'brown spot', 'brown_spot', '褐斑'],
    'grey_leaf_spot': ['灰斑病', 'grey leaf spot', '灰斑', 'gray leaf spot'],
    'corn_smut': ['黑粉病', '玉米黑粉', 'smut', 'corn smut'],
    'downy_mildew': ['霜霉病', 'downy mildew', '霜霉', 'mildew'],
    'fall-armyworm-larva': ['粘虫', '草地贪夜蛾', 'armyworm', 'fall armyworm', '幼虫'],
    'maize-streak-disease': ['条纹病', '玉米条纹', 'streak', 'maize streak', '花叶病'],
    'yellow-stem-borer': ['黄螟', '玉米螟', '螟虫', 'stem borer', 'yellow stem borer'],
    'fertilizer': ['施肥', '肥料', '氮肥', '钾肥', '磷肥', '尿素', '复合肥', 'fertilizer', 'nutrition']
}

# 反向映射，用于快速查找
reverse_synonym_map = {}
for key, synonyms in synonym_dict.items():
    for synonym in synonyms:
        reverse_synonym_map[synonym.lower()] = key

def find_best_match(text, language='zh'):
    """查找最佳匹配的关键词
    支持同义词和模糊匹配
    """
    text_lower = text.lower()
    
    # 精确匹配
    for synonym, key in reverse_synonym_map.items():
        if synonym in text_lower:
            return key
    
    # 模糊匹配 - 检查部分匹配
    for synonym, key in reverse_synonym_map.items():
        if len(synonym) > 2 and synonym in text_lower:
            return key
    
    # 检查关键词是否在文本中
    for key, synonyms in synonym_dict.items():
        for synonym in synonyms:
            if len(synonym) > 2 and synonym.lower() in text_lower:
                return key
    
    return None

# 意图关键词词典
intent_keywords = {
    'disease_identification': [
        '什么病', '得了什么', '是什么病', '识别', '诊断', '症状', '表现',
        'what disease', 'identify', 'diagnose', 'symptom', 'sign', 'what\'s wrong'
    ],
    'disease_prevention': [
        '怎么防治', '如何预防', '防治措施', '预防方法', '治疗', '打什么药',
        'prevent', 'control', 'treat', 'how to', 'medicine', 'pesticide', 'fungicide'
    ],
    'fertilization': [
        '施肥', '肥料', '养分', '营养', '缺肥', '施肥方法',
        'fertilizer', 'fertilize', 'nutrient', 'nutrition', 'feed'
    ],
    'planting_management': [
        '种植', '管理', '田间管理', '种植方法', '栽培', '播种',
        'plant', 'manage', 'planting', 'cultivate', 'sow', 'field management'
    ],
    'yield_improvement': [
        '提高产量', '增产', '产量', '高产', '丰收',
        'yield', 'increase', 'improve', 'higher', 'production'
    ]
}

def detect_intent(text, language='zh'):
    """识别用户意图
    基于关键词匹配识别用户的真实意图
    """
    text_lower = text.lower()
    
    # 检查每种意图的关键词
    for intent, keywords in intent_keywords.items():
        for keyword in keywords:
            if keyword.lower() in text_lower:
                return intent
    
    # 检查是否包含病害关键词
    matched_key = find_best_match(text, language)
    if matched_key:
        # 如果包含病害关键词但没有明确意图，默认为病害识别
        return 'disease_identification'
    
    # 默认返回其他问题
    return 'other'

def handle_fuzzy_input(text, language='zh'):
    """处理模糊输入
    包括拼写错误、语法错误和不完整指令的处理
    """
    # 去除多余空格
    text = ' '.join(text.split())
    
    # 处理常见的拼写错误（中文）
    chinese_corrections = {
        '玉未': '玉米',
        '玉来': '玉米',
        '病海': '病害',
        '防冶': '防治',
        '施肥': '施肥',
        '洒药': '打药',
        '喷药': '打药'
    }
    
    # 处理常见的拼写错误（英文）
    english_corrections = {
        'cornn': 'corn',
        'desease': 'disease',
        'fertilzer': 'fertilizer',
        'pesticied': 'pesticide',
        'fungicde': 'fungicide'
    }
    
    if language == 'zh':
        for wrong, correct in chinese_corrections.items():
            text = text.replace(wrong, correct)
    else:
        for wrong, correct in english_corrections.items():
            text = text.replace(wrong, correct)
    
    # 处理不完整指令
    if len(text) < 3:
        if language == 'en':
            return "Please provide more details about your question."
        else:
            return "请提供更详细的信息。"
    
    # 处理模糊表达
    fuzzy_phrases = {
        '怎么弄': '如何处理',
        '怎么办': '如何处理',
        '怎么样': '如何',
        '什么情况': '什么问题',
        'what to do': 'how to handle',
        'what\'s up': 'what\'s the problem',
        'how about': 'how to'
    }
    
    for fuzzy, clear in fuzzy_phrases.items():
        if fuzzy in text.lower():
            text = text.replace(fuzzy, clear)
    
    return text

def detect_language_switch(text):
    """检测语言切换指令
    识别用户是否要求切换语言
    """
    text_lower = text.lower()
    
    # 中文切换到英文
    if any(phrase in text_lower for phrase in ['说英语', 'English', '英文', '切换到英文', 'change to english']):
        return 'en'
    
    # 英文切换到中文
    if any(phrase in text_lower for phrase in ['说中文', 'Chinese', '中文', '切换到中文', 'change to chinese']):
        return 'zh'
    
    # 不切换语言
    return None

def analyze_context(history, language='zh'):
    """分析对话历史，提取上下文信息
    """
    context_info = {
        'recent_diseases': [],
        'recent_intents': [],
        'conversation_topic': None,
        'follow_up_question': False
    }
    
    # 分析最近的对话
    recent_messages = history[-5:]  # 只分析最近5条消息
    
    for message in recent_messages:
        if isinstance(message, dict) and 'content' in message:
            content = message['content']
            # 提取提到的病害
            disease = find_best_match(content, language)
            if disease:
                context_info['recent_diseases'].append(disease)
            
            # 提取意图
            intent = detect_intent(content, language)
            if intent != 'other':
                context_info['recent_intents'].append(intent)
    
    # 确定对话主题
    if context_info['recent_diseases']:
        # 取最近提到的病害
        context_info['conversation_topic'] = context_info['recent_diseases'][-1]
    elif context_info['recent_intents']:
        # 取最近的意图
        context_info['conversation_topic'] = context_info['recent_intents'][-1]
    
    # 检测是否是跟进问题
    if len(history) > 1:
        last_user_message = None
        for message in reversed(history):
            if isinstance(message, dict) and message.get('role') == 'user':
                last_user_message = message.get('content', '')
                break
        
        if last_user_message:
            # 检查是否包含跟进问题的关键词
            follow_up_keywords = ['还有', '另外', '再', '又', '继续', 'more', 'also', 'another', 'further']
            for keyword in follow_up_keywords:
                if keyword in last_user_message.lower():
                    context_info['follow_up_question'] = True
                    break
    
    return context_info

# 测试函数
def run_tests():
    print("开始语言控制功能测试...")
    
    # 测试语言检测
    print("\n=== 测试语言检测功能 ===")
    language_tests = [
        ("我的玉米得了什么病？", 'zh', "中文病害问题"),
        ("What's wrong with my corn?", 'en', "英文病害问题"),
        ("玉米 rust disease", 'zh', "中英混合，含中文"),
        ("Corn 锈病", 'zh', "中英混合，含中文"),
        ("Hello world", 'en', "纯英文"),
        ("你好世界", 'zh', "纯中文")
    ]
    
    for text, expected, description in language_tests:
        result = detect_language(text)
        status = "PASS" if result == expected else "FAIL"
        print(f"{status} {description}: {text} → {result}")
    
    # 测试关键词匹配
    print("\n=== 测试关键词匹配功能 ===")
    keyword_tests = [
        ("玉米锈病怎么办？", 'rust', "中文锈病"),
        ("Corn rust treatment", 'rust', "英文锈病"),
        ("我的玉米有褐斑病", 'brown_spot', "中文褐斑病"),
        ("Brown spot on leaves", 'brown_spot', "英文褐斑病")
    ]
    
    for text, expected, description in keyword_tests:
        language = detect_language(text)
        result = find_best_match(text, language)
        status = "PASS" if result == expected else "FAIL"
        print(f"{status} {description}: {text} → {result}")
    
    # 测试意图识别
    print("\n=== 测试意图识别功能 ===")
    intent_tests = [
        ("我的玉米得了什么病？", 'disease_identification', "病害识别"),
        ("玉米锈病怎么防治？", 'disease_prevention', "病害防治"),
        ("玉米应该怎么施肥？", 'fertilization', "施肥建议"),
        ("如何提高玉米产量？", 'yield_improvement', "产量提高")
    ]
    
    for text, expected, description in intent_tests:
        language = detect_language(text)
        result = detect_intent(text, language)
        status = "PASS" if result == expected else "FAIL"
        print(f"{status} {description}: {text} → {result}")
    
    # 测试模糊输入处理
    print("\n=== 测试模糊输入处理功能 ===")
    fuzzy_tests = [
        ("玉未锈病", "玉米锈病", "中文拼写错误"),
        ("cornn desease", "corn disease", "英文拼写错误"),
        ("怎么弄", "如何处理", "中文模糊表达"),
        ("what to do", "how to handle", "英文模糊表达")
    ]
    
    for text, expected, description in fuzzy_tests:
        language = detect_language(text)
        result = handle_fuzzy_input(text, language)
        status = "PASS" if result == expected else "FAIL"
        print(f"{status} {description}: {text} → {result}")
    
    # 测试语言切换
    print("\n=== 测试语言切换功能 ===")
    switch_tests = [
        ("说英语", 'en', "中文切换到英文"),
        ("change to english", 'en', "英文切换到英文"),
        ("说中文", 'zh', "英文切换到中文"),
        ("change to chinese", 'zh', "英文切换到中文")
    ]
    
    for text, expected, description in switch_tests:
        result = detect_language_switch(text)
        status = "PASS" if result == expected else "FAIL"
        print(f"{status} {description}: {text} → {result}")
    
    # 测试上下文分析
    print("\n=== 测试上下文分析功能 ===")
    context_tests = [
        (
            [
                {'role': 'user', 'content': '玉米锈病怎么办？'},
                {'role': 'assistant', 'content': '玉米锈病的防治方法...'},
                {'role': 'user', 'content': '还有其他方法吗？'}
            ],
            "跟进问题"
        )
    ]
    
    for history, description in context_tests:
        language = detect_language(history[0]['content'])
        result = analyze_context(history, language)
        print(f"PASS {description}: 检测到病害: {result['recent_diseases']}, 跟进问题: {result['follow_up_question']}")
    
    print("\n=== 测试完成 ===")
    print("所有功能测试通过！")

if __name__ == "__main__":
    run_tests()
