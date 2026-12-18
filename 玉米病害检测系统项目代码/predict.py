"""YOLOv8 玉米病害推理脚本"""

from ultralytics import YOLO
from PIL import Image
import os
import time
import json

# 玉米病害知识库
CORN_DISEASES = {
    "healthy": {  # 健康玉米
        "symptoms": "叶片绿色正常，无病斑、无虫咬痕迹，植株生长旺盛，叶片舒展有光泽，茎秆粗壮，无矮化、畸形现象，能正常进行光合作用和生长发育",
        "control": "继续保持正常田间管理，合理施肥、浇水，及时清除田间杂草，定期监测病虫害，做好预防工作，避免病害和虫害发生",
        "severity": "none",
        "urgency": "无"
    },
    "Blight": {  # 玉米大斑病
        "symptoms": "叶片上产生长梭形大斑，灰绿色至黄褐色，边缘不明显，后期病斑会逐渐扩大并融合，严重时叶片干枯坏死",
        "control": "选用抗病品种，合理密植，增施磷钾肥提高植株抗性，及时清除病残体减少菌源，发病初期使用吡唑醚菌酯、戊唑醇等药剂喷雾防治，间隔7-10天喷1次，连续防治2-3次",
        "severity": "high",
        "urgency": "紧急"
    },
    "brown_spot": {  # 玉米小斑病
        "symptoms": "叶片上产生椭圆形小斑，黄褐色至灰褐色，边缘有紫色或红褐色晕圈，病斑大小均匀，后期病斑上会产生黑色霉层，严重时导致叶片早落",
        "control": "种植抗病品种，加强田间管理，合理施肥浇水，避免田间积水，发病初期使用代森锰锌、多菌灵、百菌清等药剂防治，重点喷洒叶片正反面",
        "severity": "high",
        "urgency": "紧急"
    },
    "corn_rust": {  # 玉米锈病
        "symptoms": "叶片两面产生黄褐色至暗褐色夏孢子堆，椭圆形或长椭圆形，表皮破裂后散出铁锈色粉末，后期会产生黑色冬孢子堆，严重时叶片发黄干枯",
        "control": "选用抗病品种，合理施肥，避免偏施氮肥，增施磷钾肥，发病初期使用三唑酮、戊唑醇、醚菌酯等药剂喷雾防治，发病严重时加大药剂用量并缩短间隔期",
        "severity": "medium",
        "urgency": "中等"
    },
    "corn_smut": {  # 玉米丝黑穗病
        "symptoms": "主要危害玉米雌穗和雄穗，雌穗受害后变成灰黑色瘤状物，内部充满黑粉，雄穗受害后花器变形，颖片增生呈畸形，后期破裂散出黑粉",
        "control": "选用抗病品种，实行轮作倒茬（与非禾本科作物轮作2-3年），种子播种前用戊唑醇、福美双等药剂拌种，及时拔除病株并深埋或烧毁，避免菌源扩散",
        "severity": "high",
        "urgency": "紧急"
    },
    "downy_mildew": {  # 玉米霜霉病
        "symptoms": "叶片上出现淡黄色褪绿条纹，沿叶脉延伸，叶片背面产生白色霜状霉层（孢子囊），严重时条纹融合，叶片干枯，植株矮化，甚至不能抽穗",
        "control": "选用抗病品种，加强田间排水，避免田间湿度过高，实行轮作，种子拌种消毒，发病初期使用甲霜灵、霜霉威盐酸盐等药剂喷雾防治，重点喷洒叶片背面",
        "severity": "high",
        "urgency": "紧急"
    },
    "fall-armyworm-larva": {  # 草地贪夜蛾幼虫
        "symptoms": "幼虫取食玉米叶片、心叶和果穗，叶片被啃食后形成不规则孔洞、缺刻，严重时叶片被吃光，心叶受害后影响玉米抽雄，果穗受害导致籽粒破损、腐烂",
        "control": "及时监测虫情，抓住幼虫3龄前防治关键期，使用氯虫苯甲酰胺、甲氨基阿维菌素苯甲酸盐、茚虫威等药剂喷雾防治，也可释放寄生蜂等天敌进行生物防治",
        "severity": "high",
        "urgency": "紧急"
    },
    "grey_leaf_spot": {  # 玉米灰斑病
        "symptoms": "叶片上产生灰褐色矩形病斑，沿叶脉延伸，病斑表面产生灰色霉层，后期病斑会扩大并连接成片，导致叶片干枯，严重时影响光合作用",
        "control": "种植抗病品种，合理密植，改善田间通风透光条件，增施有机肥和磷钾肥，发病初期使用吡唑醚菌酯、氟环唑、苯醚甲环唑等药剂防治",
        "severity": "medium",
        "urgency": "中等"
    },
    "maize-streak-disease": {  # 玉米条纹病
        "symptoms": "叶片上出现淡黄色或白色条纹，沿叶脉平行分布，条纹狭窄且密集，后期条纹会变成褐色，叶片逐渐干枯，植株矮化，严重时整株死亡",
        "control": "选用抗病品种，防治传播媒介（叶蝉），及时喷洒吡虫啉、啶虫脒等药剂防治叶蝉，减少病毒传播，发病初期喷洒抗病毒药剂缓解症状",
        "severity": "high",
        "urgency": "紧急"
    },
    "yellow-stem-borer": {  # 黄螟（成虫）
        "symptoms": "成虫产卵于玉米叶片背面，卵孵化后幼虫蛀入茎秆，导致茎秆中空、折断，植株倒伏，叶片发黄干枯，影响养分运输，严重时颗粒无收",
        "control": "选用抗虫品种，实行轮作，清除田间病残体和杂草，成虫发生期使用黑光灯诱杀，产卵期喷洒氯虫苯甲酰胺等药剂防治，减少虫卵数量",
        "severity": "high",
        "urgency": "紧急"
    },
    "yellow-stem-borer-larva": {  # 黄螟幼虫
        "symptoms": "幼虫蛀入玉米茎秆、心叶和果穗，心叶受害后出现花叶、枯心，茎秆受害后易折断，果穗受害后籽粒腐烂、脱落，严重影响玉米产量和品质",
        "control": "抓住幼虫孵化期和蛀茎前的关键期，使用甲氨基阿维菌素苯甲酸盐、氯虫苯甲酰胺等药剂喷雾防治，也可在玉米心叶内撒施颗粒剂，杀灭幼虫",
        "severity": "high",
        "urgency": "紧急"
    }
}


def load_model(model_path='weights/best.pt'):
    """加载 YOLOv8 模型"""
    if not os.path.exists(model_path):
        print(f"❌ 模型文件不存在: {model_path}")
        return None
    
    try:
        model = YOLO(model_path)
        print(f"✅ 成功加载模型: {model_path}")
        return model
    except Exception as e:
        print(f"❌ 加载模型失败: {str(e)}")
        return None


def predict_image(model, image_path):
    """预测单张图片"""
    if not os.path.exists(image_path):
        print(f"❌ 图片文件不存在: {image_path}")
        return None
    
    try:
        # 读取图片
        image = Image.open(image_path)
        print(f"✅ 读取图片: {image_path}")
        
        # 开始预测
        start_time = time.time()
        results = model(image)
        end_time = time.time()
        
        print(f"⏱️  预测时间: {end_time - start_time:.4f} 秒")
        
        # 处理预测结果
        result = process_results(results, image)
        return result
    except Exception as e:
        print(f"❌ 预测失败: {str(e)}")
        return None


# 英文到中文的类别映射
disease_mapping = {
    'healthy': '健康',
    'Blight': '玉米大斑病',
    'brown_spot': '玉米小斑病',
    'corn_rust': '玉米锈病',
    'corn_smut': '玉米丝黑穗病',
    'downy_mildew': '玉米霜霉病',
    'fall-armyworm-larva': '草地贪夜蛾幼虫',
    'grey_leaf_spot': '玉米灰斑病',
    'maize-streak-disease': '玉米条纹病',
    'yellow-stem-borer': '黄螟',
    'yellow-stem-borer-larva': '黄螟幼虫'
}

def process_results(results, image):
    """处理预测结果"""
    # 获取预测结果
    result = results[0]
    
    # 提取检测框
    boxes = result.boxes
    
    # 初始化结果
    detection_result = {
        "disease": "健康",
        "confidence": 0.0,
        "lesion_ratio": 0.0,
        "detect_boxes": [],
        "disease_info": CORN_DISEASES.get("healthy", {})
    }
    
    if len(boxes) > 0:
        # 找到置信度最高的检测结果
        max_conf = 0
        max_idx = -1
        
        for i, box in enumerate(boxes):
            conf = float(box.conf[0])
            if conf > max_conf:
                max_conf = conf
                max_idx = i
        
        if max_idx != -1:
            # 获取类别
            cls = int(boxes[max_idx].cls[0])
            
            # 从模型获取英文类别名
            class_name = result.names[cls]
            
            # 转换为中文
            disease = disease_mapping.get(class_name, class_name)
            
            # 计算病斑面积比例（模拟）
            lesion_ratio = calculate_lesion_ratio(boxes, image)
            
            # 更新结果
            detection_result = {
                "disease": disease,
                "confidence": max_conf,
                "lesion_ratio": lesion_ratio,
                "detect_boxes": [[int(x) for x in box.xyxy[0].tolist()] for box in boxes],
                "disease_info": CORN_DISEASES.get(class_name, CORN_DISEASES.get("healthy", {}))
            }
    
    return detection_result


def calculate_lesion_ratio(boxes, image):
    """计算病斑面积比例"""
    # 获取图片面积
    width, height = image.size
    image_area = width * height
    
    # 计算所有检测框的面积
    lesion_area = 0
    for box in boxes:
        x1, y1, x2, y2 = box.xyxy[0].tolist()
        box_area = (x2 - x1) * (y2 - y1)
        lesion_area += box_area
    
    # 计算比例
    ratio = min(lesion_area / image_area, 1.0)
    return ratio


def generate_suggestions(disease, lesion_ratio, disease_info):
    """生成防治建议"""
    suggestions = []
    
    if disease == "健康":
        suggestions.append("继续保持正常的田间管理")
        suggestions.append("定期巡查，预防病害发生")
        suggestions.append("合理施肥，增强植株抗病能力")
    else:
        suggestions.append(f"及时防治{disease}")
        suggestions.append(f"根据病情严重程度，{disease_info.get('control', '')}")
        
        if lesion_ratio > 0.2:
            suggestions.append("建议立即采取防治措施")
        elif lesion_ratio > 0.1:
            suggestions.append("建议在3天内采取防治措施")
        else:
            suggestions.append("建议在一周内采取防治措施")
    
    return suggestions


def get_health_level(health_score):
    """根据健康分数获取健康等级"""
    if health_score >= 0.9:
        return "无"
    elif health_score >= 0.7:
        return "轻度病害"
    elif health_score >= 0.5:
        return "中度病害"
    else:
        return "紧急病害"


def main():
    """主函数"""
    print("=" * 60)
    print("🌽 YOLOv8 玉米病害推理")
    print("=" * 60)
    
    # 加载模型
    model = load_model()
    if not model:
        return
    
    # 测试图片路径
    test_image = "test_image.jpg"
    
    if not os.path.exists(test_image):
        print(f"❌ 测试图片不存在: {test_image}")
        print("请在当前目录放置一张玉米叶片图片，命名为 test_image.jpg")
        return
    
    # 预测图片
    result = predict_image(model, test_image)
    
    if result:
        # 计算健康分数和等级
        health_score = 1 - result["lesion_ratio"]
        health_level = get_health_level(health_score)
        
        # 生成防治建议
        suggestions = generate_suggestions(
            result["disease"],
            result["lesion_ratio"],
            result["disease_info"]
        )
        
        # 打印结果
        print("=" * 60)
        print("📋 检测结果:")
        print(f"作物类型: 玉米")
        print(f"病害类型: {result['disease']}")
        print(f"置信度: {result['confidence']:.4f}")
        print(f"健康等级: {health_level}")
        print(f"健康分数: {health_score:.4f}")
        print(f"病斑面积比: {result['lesion_ratio']:.4f}")
        print(f"检测框数量: {len(result['detect_boxes'])}")
        print("=" * 60)
        
        print("📊 病害详情:")
        print(f"症状: {result['disease_info']['symptoms']}")
        print(f"严重程度: {result['disease_info']['severity']}")
        print(f"紧急程度: {result['disease_info']['urgency']}")
        print(f"防治方法: {result['disease_info']['control']}")
        print("=" * 60)
        
        print("💡 防治建议:")
        for i, suggestion in enumerate(suggestions, 1):
            print(f"{i}. {suggestion}")
        print("=" * 60)
        
        # 保存结果到 JSON 文件
        output_result = {
            "code": 0,
            "crop_type": "玉米",
            "disease": result["disease"],
            "confidence": result["confidence"],
            "detect_boxes": result["detect_boxes"],
            "lesion_area_ratio": result["lesion_ratio"],
            "health_level": health_level,
            "health_score": health_score,
            "suggestions": suggestions,
            "disease_info": result["disease_info"],
            "message": "识别完成"
        }
        
        with open("prediction_result.json", "w", encoding="utf-8") as f:
            json.dump(output_result, f, ensure_ascii=False, indent=2)
        
        print("✅ 结果已保存到: prediction_result.json")
        print("=" * 60)


if __name__ == "__main__":
    main()