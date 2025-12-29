"""
视频生成工作流配置文件
支持多种生成模式和成本控制
"""

import os
from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, Dict, Any


class GenerationMode(Enum):
    """生成模式"""
    MOCK = "mock"           # 测试模式，返回占位内容
    PREVIEW = "preview"     # 预览模式，低质量快速生成
    PRODUCTION = "production"  # 生产模式，高质量生成


class ImageModel(Enum):
    """图像生成模型"""
    FLUX_PRO = "flux-1.1-pro"
    FLUX_SCHNELL = "flux-schnell"
    DALLE_3 = "dall-e-3"
    SD_XL = "stable-diffusion-xl"
    MIDJOURNEY = "midjourney"


class VideoModel(Enum):
    """视频生成模型"""
    KLING_V1 = "kling-v1"
    KLING_V1_5 = "kling-v1.5"
    RUNWAY_GEN3 = "runway-gen3"
    PIKA = "pika-v1"
    SORA = "sora"  # OpenAI Sora


# ============ API 配置 ============

# Coze API 配置
COZE_API_BASE = os.getenv("COZE_API_BASE", "https://api.coze.cn")
COZE_API_TOKEN = os.getenv("COZE_API_TOKEN", "")

# API 端点
API_ENDPOINTS = {
    # Bot 相关
    "bot_list": "/v1/bot/list",
    "bot_info": "/v1/bot/get_online_info",
    
    # 对话相关
    "conversation_create": "/v1/conversation/create",
    "conversation_retrieve": "/v1/conversation/retrieve",
    
    # 聊天相关
    "chat": "/v1/chat",
    "chat_retrieve": "/v1/chat/retrieve",
    "chat_message_list": "/v1/chat/message/list",
    
    # 工作流相关
    "workflow_run": "/v1/workflow/run",
    "workflow_run_async": "/v1/workflow/async/run",
    "workflow_history": "/v1/workflow/run_history",
    
    # 消息相关
    "message_create": "/v1/conversation/message/create",
    "message_list": "/v1/conversation/message/list",
    
    # 文件相关
    "file_upload": "/v1/files/upload",
    "file_retrieve": "/v1/files/retrieve",
}


# ============ 工作流ID配置 ============

# Coze工作流ID（需要在Coze平台创建后填入）
WORKFLOW_IDS = {
    "storyboard_generation": "",    # 分镜脚本生成工作流
    "image_generation": "",         # 图像生成工作流
    "video_generation": "",         # 视频生成工作流
    "video_synthesis": "",          # 视频合成工作流
}

# Bot ID（需要在Coze平台创建后填入）
BOT_IDS = {
    "storyboard_writer": "",        # 分镜脚本编写Bot
    "prompt_optimizer": "",         # 提示词优化Bot
}


# ============ 生成配置 ============

@dataclass
class ImageGenerationConfig:
    """图像生成配置"""
    model: ImageModel = ImageModel.FLUX_PRO
    width: int = 1920
    height: int = 1080
    quality: str = "high"
    style: str = "cinematic"
    guidance_scale: float = 7.5
    num_inference_steps: int = 50
    
    # 成本控制
    max_images_per_run: int = 30
    enable_batch: bool = True
    batch_size: int = 4
    
    # Mock模式配置
    mock_image_url: str = "https://via.placeholder.com/1920x1080/333333/ffffff?text=Mock+Image"


@dataclass
class VideoGenerationConfig:
    """视频生成配置"""
    model: VideoModel = VideoModel.KLING_V1
    width: int = 1920
    height: int = 1080
    fps: int = 24
    duration: int = 5  # 默认5秒
    quality: str = "high"
    
    # 运动控制
    motion_intensity: str = "medium"  # low/medium/high
    camera_motion: str = "auto"  # auto/static/pan/zoom/dolly
    
    # 成本控制
    max_videos_per_run: int = 30
    enable_batch: bool = True
    batch_size: int = 2
    
    # Mock模式配置
    mock_video_url: str = "https://example.com/placeholder.mp4"


@dataclass
class CharacterConfig:
    """角色配置"""
    name: str = ""
    age: int = 0
    gender: str = ""
    reference_image_path: str = ""
    reference_image_url: str = ""
    
    # 外观描述（用于prompt增强）
    appearance_description: str = ""
    clothing_style: str = ""
    
    # 一致性设置
    face_similarity_threshold: float = 0.8
    style_consistency: bool = True


@dataclass 
class StoryboardConfig:
    """分镜脚本配置"""
    total_duration: int = 180  # 总时长（秒）
    total_chapters: int = 8
    shots_per_chapter: int = 4
    min_shot_duration: int = 5
    max_shot_duration: int = 10
    
    # 章节时长分配
    chapter_durations: Dict[int, int] = field(default_factory=lambda: {
        1: 20,  # 童年
        2: 20,  # 求学
        3: 20,  # 工作
        4: 25,  # 恋爱
        5: 20,  # 成家
        6: 25,  # 困难
        7: 25,  # 奋斗
        8: 25,  # 回望
    })


@dataclass
class WorkflowConfig:
    """工作流总配置"""
    mode: GenerationMode = GenerationMode.MOCK
    image_config: ImageGenerationConfig = field(default_factory=ImageGenerationConfig)
    video_config: VideoGenerationConfig = field(default_factory=VideoGenerationConfig)
    character_config: CharacterConfig = field(default_factory=CharacterConfig)
    storyboard_config: StoryboardConfig = field(default_factory=StoryboardConfig)
    
    # 输出配置
    output_dir: str = "./output"
    save_intermediate: bool = True
    
    # 重试配置
    max_retries: int = 3
    retry_delay: float = 2.0
    
    # 超时配置
    request_timeout: int = 120
    generation_timeout: int = 600  # 10分钟
    
    # 日志配置
    log_level: str = "INFO"
    log_file: str = "./logs/workflow.log"


# ============ 默认配置实例 ============

def get_default_config(mode: str = "mock") -> WorkflowConfig:
    """获取默认配置"""
    config = WorkflowConfig()
    config.mode = GenerationMode(mode)
    
    # 根据模式调整配置
    if config.mode == GenerationMode.MOCK:
        config.image_config.max_images_per_run = 5
        config.video_config.max_videos_per_run = 3
        
    elif config.mode == GenerationMode.PREVIEW:
        config.image_config.width = 1280
        config.image_config.height = 720
        config.image_config.quality = "medium"
        config.video_config.width = 1280
        config.video_config.height = 720
        config.video_config.quality = "medium"
        
    elif config.mode == GenerationMode.PRODUCTION:
        config.image_config.width = 1920
        config.image_config.height = 1080
        config.image_config.quality = "high"
        config.video_config.width = 1920
        config.video_config.height = 1080
        config.video_config.quality = "high"
    
    return config


# ============ 成本估算 ============

COST_ESTIMATES = {
    # 图像生成成本（美元/张）
    "image": {
        ImageModel.FLUX_PRO: 0.05,
        ImageModel.FLUX_SCHNELL: 0.01,
        ImageModel.DALLE_3: 0.04,
        ImageModel.SD_XL: 0.02,
        ImageModel.MIDJOURNEY: 0.10,
    },
    # 视频生成成本（美元/5秒）
    "video": {
        VideoModel.KLING_V1: 0.20,
        VideoModel.KLING_V1_5: 0.30,
        VideoModel.RUNWAY_GEN3: 0.50,
        VideoModel.PIKA: 0.15,
        VideoModel.SORA: 1.00,
    }
}


def estimate_cost(
    num_images: int,
    num_videos: int,
    image_model: ImageModel = ImageModel.FLUX_PRO,
    video_model: VideoModel = VideoModel.KLING_V1,
    video_duration: int = 5
) -> Dict[str, float]:
    """
    估算生成成本
    
    Args:
        num_images: 图像数量
        num_videos: 视频数量
        image_model: 图像模型
        video_model: 视频模型
        video_duration: 视频时长（秒）
        
    Returns:
        成本明细
    """
    image_cost = num_images * COST_ESTIMATES["image"].get(image_model, 0.05)
    video_cost = num_videos * (video_duration / 5) * COST_ESTIMATES["video"].get(video_model, 0.20)
    
    return {
        "image_cost": round(image_cost, 2),
        "video_cost": round(video_cost, 2),
        "total_cost": round(image_cost + video_cost, 2),
        "currency": "USD"
    }


if __name__ == "__main__":
    # 测试配置
    config = get_default_config("mock")
    print(f"Mode: {config.mode.value}")
    print(f"Image Model: {config.image_config.model.value}")
    print(f"Video Model: {config.video_config.model.value}")
    
    # 估算成本
    cost = estimate_cost(28, 28)
    print(f"\n预估成本（28张图片 + 28个5秒视频）:")
    print(f"  图片: ${cost['image_cost']}")
    print(f"  视频: ${cost['video_cost']}")
    print(f"  总计: ${cost['total_cost']}")

