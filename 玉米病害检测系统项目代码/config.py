# 配置文件
# 请在此填写您的豆包大模型API密钥

# 豆包大模型配置
DOUBAO_API_KEY = '9a42774e-2277-4f9f-8023-3897e5afb970'  # 豆包大模型API密钥
DOUBAO_MODEL = 'doubao-seed-1-8-251228'
DOUBAO_ENDPOINT = 'https://ark.cn-beijing.volces.com/api/v3/chat/completions'

# 如果环境变量中有API密钥，优先使用环境变量
import os
if os.environ.get('DOUBAO_API_KEY'):
    DOUBAO_API_KEY = os.environ.get('DOUBAO_API_KEY')