import os
from pathlib import Path

# 项目根目录（learn-system-new/）
ROOT_DIR = Path(__file__).parent.parent.parent

# 数据目录（原始HTML试卷）
# 优先使用环境变量 DATA_DIR，否则自动查找
# 自动查找顺序：1. 项目根目录下的 data 文件夹 2. 上级目录（原项目） 3. 当前目录
_data_dir_env = os.getenv('DATA_DIR', '')
if _data_dir_env:
    DATA_DIR = Path(_data_dir_env)
elif (ROOT_DIR / 'data').exists():
    DATA_DIR = ROOT_DIR / 'data'
elif (ROOT_DIR.parent / 'learn-system').exists():
    DATA_DIR = ROOT_DIR.parent / 'learn-system'
else:
    DATA_DIR = ROOT_DIR

# 答案文件夹
ANSWER_DIR_NAME = '广东省广州市中考模拟卷（答案html）'
ANSWER_DIR = DATA_DIR / ANSWER_DIR_NAME

# 数据库
DB_DIR = ROOT_DIR / 'database'
DB_PATH = DB_DIR / 'learn.db'

# 服务器
HOST = '0.0.0.0'
PORT = 8080

# AI配置
AI_PROVIDER = os.getenv('AI_PROVIDER', 'openai')  # claude/openai/gemini
AI_API_KEY = os.getenv('AI_API_KEY', '')
AI_MODEL = os.getenv('AI_MODEL', '')  # 可选，覆盖默认模型
AI_BASE_URL = os.getenv('AI_BASE_URL', '')  # 可选，自定义API端点

# 各provider默认模型
AI_DEFAULT_MODELS = {
    'claude': 'claude-sonnet-4-20250514',
    'openai': 'gpt-4o',
    'gemini': 'gemini-2.0-flash',
}

# 各provider默认API端点
AI_DEFAULT_BASE_URLS = {
    'claude': 'https://api.anthropic.com',
    'openai': 'https://api.openai.com',
    'gemini': 'https://generativelanguage.googleapis.com',
}

# 嵌入模型配置
EMBEDDING_PROVIDER = os.getenv('EMBEDDING_PROVIDER', 'openai')  # openai/cohere
EMBEDDING_API_KEY = os.getenv('EMBEDDING_API_KEY', '')  # 默认使用AI_API_KEY
EMBEDDING_MODEL = os.getenv('EMBEDDING_MODEL', '')
EMBEDDING_BASE_URL = os.getenv('EMBEDDING_BASE_URL', '')
EMBEDDING_DIMENSION = int(os.getenv('EMBEDDING_DIMENSION', '1024'))

# 嵌入模型默认配置
EMBEDDING_DEFAULT_MODELS = {
    'openai': 'text-embedding-3-small',
    'cohere': 'embed-multilingual-v3.0',
}

EMBEDDING_DEFAULT_BASE_URLS = {
    'openai': 'https://api.openai.com',
    'cohere': 'https://api.cohere.com',
}

# 学科配置
SUBJECTS = [
    {'name': '化学', 'folder': '化学', 'color': '#f5576c', 'icon': '⚗️', 'gradient': 'linear-gradient(135deg, #f093fb 0%, #f5576c 100%)'},
    {'name': '历史', 'folder': '历史', 'color': '#00c6fb', 'icon': '📜', 'gradient': 'linear-gradient(135deg, #4facfe 0%, #00f2fe 100%)'},
    {'name': '政治', 'folder': '政治', 'color': '#38f9d7', 'icon': '⚖️', 'gradient': 'linear-gradient(135deg, #43e97b 0%, #38f9d7 100%)'},
    {'name': '数学', 'folder': '数学', 'color': '#fee140', 'icon': '📐', 'gradient': 'linear-gradient(135deg, #fa709a 0%, #fee140 100%)'},
    {'name': '物理', 'folder': '物理', 'color': '#fed6e3', 'icon': '🔬', 'gradient': 'linear-gradient(135deg, #a8edea 0%, #fed6e3 100%)'},
    {'name': '英语', 'folder': '英语', 'color': '#764ba2', 'icon': '📚', 'gradient': 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)', 'is_english': True},
    {'name': '语文', 'folder': '语文', 'color': '#fda085', 'icon': '📖', 'gradient': 'linear-gradient(135deg, #f6d365 0%, #fda085 100%)'},
    {'name': '其他', 'folder': '其他', 'color': '#bfc9d9', 'icon': '📁', 'gradient': 'linear-gradient(135deg, #96a7cf 0%, #bfc9d9 100%)', 'skip_questions': True},
]

# 英语大题类型映射
ENGLISH_SECTIONS = {
    '语法选择': ['语法选择'],
    '完形填空': ['完形填空'],
    '阅读理解': ['阅读', '阅读理解'],
    '阅读填空': ['阅读填空', '短文填空', '语篇填词'],
    '写作': ['写作', '书面表达', '作文', '短文写作'],
}
