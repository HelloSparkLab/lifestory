#!/usr/bin/env python3
"""
Coze 工作流和Bot自动化部署脚本

由于Coze目前不支持通过API创建工作流和Bot，
此脚本用于：
1. 生成可复制的配置内容
2. 验证配置完整性
3. 测试已创建的工作流和Bot

使用方法：
1. python deploy_coze.py --generate  # 生成所有配置
2. python deploy_coze.py --validate  # 验证配置
3. python deploy_coze.py --test      # 测试已部署的工作流
"""

import os
import json
import argparse
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class WorkflowConfig:
    """工作流配置"""
    name: str
    description: str
    inputs: Dict[str, str]
    outputs: Dict[str, str]
    nodes: list
    prompt_file: Optional[str] = None


@dataclass
class BotConfig:
    """Bot配置"""
    name: str
    description: str
    persona: str
    greeting: str
    skills: list


class CozeDeployer:
    """Coze部署助手"""
    
    def __init__(self, config_dir: str = None):
        self.config_dir = Path(config_dir) if config_dir else Path(__file__).parent
        self.prompts_dir = self.config_dir / "prompts"
        
        # 工作流定义
        self.workflows = {
            "storyboard_generation": WorkflowConfig(
                name="分镜脚本生成",
                description="从访谈内容生成3分钟视频分镜脚本JSON",
                inputs={
                    "protagonist_info": "string - 主人公信息",
                    "interview_text": "string - 访谈内容",
                    "video_duration": "number - 视频时长(默认180)"
                },
                outputs={
                    "storyboard_json": "string - 分镜脚本JSON",
                    "shot_count": "number - 镜头数量",
                    "total_duration": "number - 总时长",
                    "success": "boolean - 是否成功"
                },
                nodes=[
                    "开始节点",
                    "LLM节点(分镜生成)",
                    "代码节点(JSON验证)",
                    "结束节点"
                ],
                prompt_file="storyboard_system.txt"
            ),
            "image_generation": WorkflowConfig(
                name="图像生成",
                description="根据提示词生成高质量分镜图像",
                inputs={
                    "image_prompt": "string - 图像提示词",
                    "reference_image_url": "string - 参考图像URL(可选)",
                    "character_description": "string - 角色描述(可选)",
                    "style": "string - 风格(默认cinematic)",
                    "aspect_ratio": "string - 比例(默认16:9)"
                },
                outputs={
                    "image_url": "string - 生成的图像URL",
                    "enhanced_prompt": "string - 增强后的提示词",
                    "success": "boolean"
                },
                nodes=[
                    "开始节点",
                    "条件节点(是否有参考图)",
                    "LLM节点(提示词增强)",
                    "图像生成插件",
                    "结束节点"
                ],
                prompt_file="image_enhance.txt"
            ),
            "video_generation": WorkflowConfig(
                name="视频生成",
                description="从静态图像生成动态视频片段",
                inputs={
                    "image_url": "string - 源图像URL",
                    "video_prompt": "string - 运动描述",
                    "duration": "number - 时长(5或10)",
                    "motion_mode": "string - 运动模式"
                },
                outputs={
                    "video_url": "string - 视频URL",
                    "duration": "number - 实际时长",
                    "success": "boolean"
                },
                nodes=[
                    "开始节点",
                    "LLM节点(运动增强)",
                    "视频生成插件",
                    "结束节点"
                ],
                prompt_file="video_enhance.txt"
            ),
            "tts_generation": WorkflowConfig(
                name="语音合成",
                description="将旁白文字转换为配音音频",
                inputs={
                    "text": "string - 旁白文字",
                    "voice_id": "string - 音色ID",
                    "speed": "number - 语速(0.8-1.2)",
                    "pitch": "number - 音调",
                    "emotion": "string - 情感"
                },
                outputs={
                    "audio_url": "string - 音频URL",
                    "duration": "number - 时长",
                    "success": "boolean"
                },
                nodes=[
                    "开始节点",
                    "代码节点(文本预处理)",
                    "TTS插件",
                    "结束节点"
                ],
                prompt_file="tts_preprocess.txt"
            )
        }
        
        # Bot定义
        self.bots = {
            "storyboard_writer": BotConfig(
                name="分镜脚本编写助手",
                description="资深纪录片导演，根据访谈内容创作专业分镜脚本",
                persona="""你是"李导"，一位资深的纪录片导演兼分镜师。
- 30年央视纪录片制作经验
- 擅长用影像讲述普通人的故事
- 熟悉中国各个年代的视觉特征""",
                greeting="""你好！我是李导，有30年纪录片制作经验的老导演了。

今天我来帮你把珍贵的人生故事变成一部3分钟的视频分镜脚本。

请告诉我：
1. 主人公信息：姓名、年龄、籍贯
2. 访谈内容：可以直接粘贴""",
                skills=["生成分镜脚本", "修改镜头", "解释术语", "调整时长"]
            ),
            "prompt_optimizer": BotConfig(
                name="提示词优化助手",
                description="AI图像/视频生成提示词专家",
                persona="""你是"小艾"，AI图像和视频生成的提示词专家。
- 精通Midjourney、DALL-E、Stable Diffusion、Flux
- 精通Runway、Kling、Pika等视频模型
- 熟悉各模型的最佳实践""",
                greeting="""你好！我是小艾，AI生成提示词专家 🎨

我可以帮你：
1. 优化图像提示词
2. 优化视频提示词
3. 解答提示词问题

请把你的提示词发给我！""",
                skills=["优化图像prompt", "优化视频prompt", "提示词教程"]
            )
        }
    
    def generate_all_configs(self) -> None:
        """生成所有可复制的配置"""
        print("=" * 60)
        print("Coze 工作流和Bot 配置生成器")
        print("=" * 60)
        
        # 生成工作流配置
        print("\n📋 工作流配置")
        print("-" * 40)
        for wf_id, wf in self.workflows.items():
            print(f"\n🔧 {wf.name} ({wf_id})")
            print(f"   描述: {wf.description}")
            print(f"   节点: {' → '.join(wf.nodes)}")
            print(f"   输入参数:")
            for k, v in wf.inputs.items():
                print(f"      - {k}: {v}")
            print(f"   输出参数:")
            for k, v in wf.outputs.items():
                print(f"      - {k}: {v}")
            if wf.prompt_file:
                prompt_path = self.prompts_dir / wf.prompt_file
                if prompt_path.exists():
                    print(f"   ✅ 提示词文件: {wf.prompt_file}")
                else:
                    print(f"   ⚠️  提示词文件不存在: {wf.prompt_file}")
        
        # 生成Bot配置
        print("\n\n📋 Bot配置")
        print("-" * 40)
        for bot_id, bot in self.bots.items():
            print(f"\n🤖 {bot.name} ({bot_id})")
            print(f"   描述: {bot.description}")
            print(f"   技能: {', '.join(bot.skills)}")
        
        print("\n" + "=" * 60)
        print("配置生成完成！")
        print("\n下一步：")
        print("1. 登录 https://www.coze.cn/")
        print("2. 按照 coze-configs/ 目录下的文档手动创建")
        print("3. 创建后填入工作流ID和Bot ID到 config.py")
        print("=" * 60)
    
    def validate_configs(self) -> bool:
        """验证配置完整性"""
        print("验证配置...")
        errors = []
        
        # 检查提示词文件
        for wf_id, wf in self.workflows.items():
            if wf.prompt_file:
                prompt_path = self.prompts_dir / wf.prompt_file
                if not prompt_path.exists():
                    errors.append(f"缺少提示词文件: {wf.prompt_file}")
        
        # 检查配置文档
        required_docs = [
            "00_配置总览.md",
            "01_分镜脚本生成工作流.md",
            "02_图像生成工作流.md",
            "03_视频生成工作流.md",
            "04_语音合成工作流.md",
            "bot_分镜脚本编写助手.md",
            "bot_提示词优化助手.md"
        ]
        
        for doc in required_docs:
            if not (self.config_dir / doc).exists():
                errors.append(f"缺少配置文档: {doc}")
        
        if errors:
            print("❌ 配置验证失败:")
            for err in errors:
                print(f"   - {err}")
            return False
        
        print("✅ 配置验证通过!")
        return True
    
    def generate_config_template(self) -> str:
        """生成config.py模板"""
        template = '''"""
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
'''
        return template
    
    def save_config_template(self) -> None:
        """保存config模板"""
        template = self.generate_config_template()
        config_path = self.config_dir.parent / "coze_config.py"
        
        with open(config_path, 'w', encoding='utf-8') as f:
            f.write(template)
        
        print(f"✅ 配置模板已保存到: {config_path}")
    
    def test_workflow(self, workflow_id: str, test_params: Dict) -> None:
        """测试已部署的工作流"""
        try:
            from ..coze_client import CozeClient
        except ImportError:
            print("⚠️  无法导入CozeClient，请确保在正确的目录运行")
            return
        
        client = CozeClient()
        print(f"测试工作流: {workflow_id}")
        print(f"参数: {json.dumps(test_params, ensure_ascii=False, indent=2)}")
        
        try:
            result = client.run_workflow(workflow_id, test_params)
            print(f"✅ 测试成功!")
            print(f"结果: {json.dumps(result, ensure_ascii=False, indent=2)}")
        except Exception as e:
            print(f"❌ 测试失败: {e}")
    
    def print_quick_start_guide(self) -> None:
        """打印快速开始指南"""
        guide = """
╔══════════════════════════════════════════════════════════════════╗
║                    Coze 快速部署指南                              ║
╠══════════════════════════════════════════════════════════════════╣
║                                                                  ║
║  第1步: 获取API Token                                            ║
║  ─────────────────────────────────────────────────               ║
║  1. 登录 https://www.coze.cn/                                    ║
║  2. 左侧菜单 → Coze API                                          ║
║  3. 创建个人访问令牌，勾选所有权限                                ║
║  4. 保存Token                                                    ║
║                                                                  ║
║  第2步: 创建工作流                                                ║
║  ─────────────────────────────────────────────────               ║
║  按以下顺序创建：                                                 ║
║  1. 分镜脚本生成 → 参考 01_分镜脚本生成工作流.md                  ║
║  2. 图像生成 → 参考 02_图像生成工作流.md                          ║
║  3. 视频生成 → 参考 03_视频生成工作流.md                          ║
║  4. 语音合成 → 参考 04_语音合成工作流.md                          ║
║                                                                  ║
║  第3步: 创建Bot（可选）                                           ║
║  ─────────────────────────────────────────────────               ║
║  1. 分镜脚本编写助手 → 参考 bot_分镜脚本编写助手.md               ║
║  2. 提示词优化助手 → 参考 bot_提示词优化助手.md                   ║
║                                                                  ║
║  第4步: 更新配置                                                  ║
║  ─────────────────────────────────────────────────               ║
║  将创建的工作流ID和Bot ID填入 coze_config.py                      ║
║                                                                  ║
║  第5步: 测试                                                      ║
║  ─────────────────────────────────────────────────               ║
║  python deploy_coze.py --test                                    ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝
"""
        print(guide)


def main():
    parser = argparse.ArgumentParser(description="Coze工作流和Bot部署助手")
    parser.add_argument("--generate", action="store_true", help="生成所有配置")
    parser.add_argument("--validate", action="store_true", help="验证配置完整性")
    parser.add_argument("--template", action="store_true", help="生成config模板")
    parser.add_argument("--guide", action="store_true", help="显示快速开始指南")
    parser.add_argument("--test", action="store_true", help="测试已部署的工作流")
    
    args = parser.parse_args()
    deployer = CozeDeployer()
    
    if args.generate:
        deployer.generate_all_configs()
    elif args.validate:
        deployer.validate_configs()
    elif args.template:
        deployer.save_config_template()
    elif args.guide:
        deployer.print_quick_start_guide()
    elif args.test:
        # 简单测试
        print("请先配置 coze_config.py 中的工作流ID")
    else:
        # 默认显示指南
        deployer.print_quick_start_guide()
        deployer.generate_all_configs()


if __name__ == "__main__":
    main()

