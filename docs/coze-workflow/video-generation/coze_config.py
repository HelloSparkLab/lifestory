"""
Coze 工作流和Bot ID配置

在Coze平台创建工作流和Bot后，将ID填入此处
"""

# Coze API配置
COZE_API_BASE = "https://api.coze.cn"
COZE_API_TOKEN = "your_token_here"  # 从Coze获取

# 工作流ID（在Coze平台创建后填入）
WORKFLOW_IDS = {
    "storyboard_generation": "",    # 分镜脚本生成
    "image_generation": "",         # 图像生成
    "video_generation": "",         # 视频生成
    "tts_generation": "",           # 语音合成
    "batch_image_generation": "",   # 批量图像生成（可选）
    "full_video_pipeline": "",      # 完整视频流程（可选）
}

# Bot ID
BOT_IDS = {
    "storyboard_writer": "",        # 分镜脚本编写助手
    "prompt_optimizer": "",         # 提示词优化助手
    "character_designer": "",       # 角色设计助手（可选）
}

# 检查配置是否完整
def check_config():
    """检查必要的配置是否已填写"""
    missing = []
    
    if COZE_API_TOKEN == "your_token_here":
        missing.append("COZE_API_TOKEN")
    
    required_workflows = ["storyboard_generation", "image_generation"]
    for wf in required_workflows:
        if not WORKFLOW_IDS.get(wf):
            missing.append(f"WORKFLOW_IDS['{wf}']")
    
    if missing:
        print(f"⚠️  缺少配置: {', '.join(missing)}")
        return False
    return True
