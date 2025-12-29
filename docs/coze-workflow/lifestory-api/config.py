"""
人生传记生成系统 - 配置文件
"""

# Coze API 配置
COZE_API_BASE = "https://api.coze.cn"
COZE_BASE_URL = "https://api.coze.cn"  # 别名
COZE_TOKEN = "sat_5hBJx4Noohaic2psBe8gN1VqbO6qOz7I9anDXh3mSHsiJdn3VFyPlL4W1E79HoKR"

# API 端点
API_ENDPOINTS = {
    # Bot 相关
    "bot_list": "/v1/bot/list",
    "bot_info": "/v1/bot/get_online_info",
    "bot_publish": "/v1/bot/publish",
    
    # 对话相关
    "conversation_create": "/v1/conversation/create",
    "conversation_retrieve": "/v1/conversation/retrieve",
    
    # 聊天相关
    "chat": "/v1/chat",
    "chat_retrieve": "/v1/chat/retrieve",
    "chat_message_list": "/v1/chat/message/list",
    
    # 工作流相关
    "workflow_run": "/v1/workflow/run",
    "workflow_run_async": "/v1/workflow/run/async",
    "workflow_history": "/v1/workflow/run_history",
    
    # 消息相关
    "message_create": "/v1/conversation/message/create",
    "message_list": "/v1/conversation/message/list",
}

# 生成配置
GENERATION_CONFIG = {
    # 章节设置
    "total_chapters": 8,               # 总章节数
    "sections_per_chapter": 10,        # 每章小节数（10-12）
    "words_per_section": 5500,         # 每节字数目标（5000-6000）
    
    # 总目标
    "target_total_words": 450000,      # 目标总字数（约50万）
    
    # 模型设置
    "model": "gpt-4",                  # 默认使用模型
    "temperature": 0.7,                # 创意度
    "max_tokens": 8000,                # 单次最大token
    
    # 重试设置
    "max_retries": 3,                  # 最大重试次数
    "retry_delay": 5,                  # 重试间隔（秒）
    
    # 批处理设置
    "batch_delay": 2,                  # 批处理间隔（秒）
    "save_interval": 5,                # 每N个小节保存一次
}

# 输出设置
OUTPUT_CONFIG = {
    "output_dir": "./output",          # 输出目录
    "save_intermediate": True,         # 保存中间结果
    "output_format": "markdown",       # 输出格式
    "encoding": "utf-8",               # 文件编码
}

# 日志设置
LOG_CONFIG = {
    "level": "INFO",
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    "file": "./logs/generation.log",
}

