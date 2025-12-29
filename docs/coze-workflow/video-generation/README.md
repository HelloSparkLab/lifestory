# 回忆录视频生成系统 v2.0

基于 Coze API 的完整视频生成工作流系统，从访谈内容自动生成分镜脚本、图像、视频、音频、字幕，并导出剪映草稿。

## ✨ 核心功能

| 功能 | 说明 | Mock模式 |
|------|------|----------|
| 📝 分镜脚本 | 从访谈生成28个镜头的分镜脚本 | ✅ |
| 🖼️ 图像生成 | AI生成每个镜头的图像 | ✅ |
| 🎬 视频生成 | 图生视频，添加运镜效果 | ✅ |
| 🎙️ 旁白音频 | TTS语音合成旁白 | ✅ |
| 📄 字幕生成 | SRT/ASS/VTT多格式字幕 | ✅ |
| 🎞️ 视频合成 | 剪映草稿导出 + FFmpeg脚本 | ✅ |
| 👤 角色一致性 | 参考图像 + 年龄/年代外观变化 | ✅ |

## 🏗️ 系统架构

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        完整视频生成工作流                                  │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐            │
│  │  访谈    │ → │  分镜    │ → │  图像    │ → │  视频    │            │
│  │  输入    │   │  脚本    │   │  生成    │   │  生成    │            │
│  └──────────┘   └──────────┘   └──────────┘   └──────────┘            │
│       │               │               │               │                │
│       │               ↓               │               │                │
│       │         ┌──────────┐          │               │                │
│       │         │  旁白    │          │               │                │
│       │         │  音频    │          │               │                │
│       │         └──────────┘          │               │                │
│       │               │               │               │                │
│       │               ↓               ↓               ↓                │
│       │         ┌─────────────────────────────────────────┐            │
│       │         │              视频合成器                  │            │
│       │         │  ┌─────────┐  ┌─────────┐  ┌─────────┐ │            │
│       │         │  │剪映草稿 │  │FFmpeg   │  │ 字幕    │ │            │
│       │         │  │ 导出   │  │ 脚本    │  │SRT/ASS  │ │            │
│       │         │  └─────────┘  └─────────┘  └─────────┘ │            │
│       │         └─────────────────────────────────────────┘            │
│       ↑                                                                │
│  ┌────┴─────────────────────────────────────────────────────┐         │
│  │                  角色一致性管理器                          │         │
│  │            (参考图像 + 年龄变化 + 年代服装)                 │         │
│  └──────────────────────────────────────────────────────────┘         │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

## 📁 项目结构

```
video-generation/
├── README.md                    # 本文件
├── COZE_WORKFLOW_SETUP.md       # Coze工作流配置指南
├── requirements.txt             # Python依赖
│
├── config.py                    # 配置管理
├── coze_client.py              # Coze API客户端
│
├── models/                      # 数据模型
│   ├── __init__.py
│   └── models.py
│
├── character_manager.py         # 角色一致性管理 ⭐
├── storyboard_generator.py      # 分镜脚本生成
├── image_generator.py           # 图像生成
├── video_generator.py           # 视频生成
├── audio_generator.py           # 音频生成（TTS）⭐
├── subtitle_generator.py        # 字幕生成 ⭐
├── video_composer.py            # 视频合成（剪映草稿）⭐
├── main_workflow.py             # 主工作流编排
├── test_workflow.py             # 测试套件
│
├── coze-configs/                # 🆕 Coze平台配置文件
│   ├── 00_配置总览.md           # 配置清单和总览
│   ├── 01_分镜脚本生成工作流.md  # WF-01 详细配置
│   ├── 02_图像生成工作流.md      # WF-02 详细配置
│   ├── 03_视频生成工作流.md      # WF-03 详细配置
│   ├── 04_语音合成工作流.md      # WF-04 详细配置
│   ├── 05_一键创建指南.md        # 完整创建步骤
│   ├── bot_分镜脚本编写助手.md   # BOT-01 配置
│   ├── bot_提示词优化助手.md     # BOT-02 配置
│   ├── deploy_coze.py           # 部署辅助脚本
│   └── prompts/                 # 可复制的提示词
│       ├── storyboard_system.txt
│       ├── image_enhance.txt
│       ├── video_enhance.txt
│       └── tts_preprocess.txt
│
├── prompts/                     # Prompt模板
│   ├── storyboard_prompt.md
│   ├── image_prompt_template.md
│   └── video_prompt_template.md
│
├── examples/                    # 示例文件
│   ├── sample_interview.txt
│   └── sample_storyboard.json
│
└── output/                      # 输出目录
    ├── storyboards/            # 分镜脚本
    ├── images/                 # 生成的图像
    ├── videos/                 # 生成的视频片段
    ├── audio/                  # 旁白音频
    ├── subtitles/              # 字幕文件
    ├── compose/                # 合成配置和剪映草稿
    └── final/                  # 最终视频
```

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
# .env 文件
COZE_API_TOKEN=your_coze_api_token
COZE_API_BASE=https://api.coze.cn
GENERATION_MODE=mock  # mock / preview / production
```

### 3. 运行完整工作流

```python
from main_workflow import VideoWorkflow

# 创建工作流（Mock模式免费测试）
workflow = VideoWorkflow(mode="mock")

# 可选：设置参考图像保持角色一致性
workflow.set_reference_image("father", "父亲照片.jpg")
workflow.set_reference_image("mother", "母亲照片.jpg")

# 运行完整流程
result = workflow.run(
    interview_text="""
    我是1966年生的，在山东农村。
    后来进了化肥厂，认识了我老婆。
    虽然经历过下岗，但都一起扛过来了。
    """,
    protagonist_info={
        "type": "爸妈",
        "father_name": "于永乐",
        "father_age": 58,
        "mother_name": "王红云",
        "mother_age": 58,
    },
    voice_id="zh_female_narrator",  # 旁白音色
    export_jianying=True,           # 导出剪映草稿
)

# 查看结果
print(f"生成了 {result.completed_images} 张图像")
print(f"生成了 {result.completed_videos} 个视频")
print(f"预计成本: ${result.total_cost}")
```

### 4. 输出文件

运行完成后，在 `output/` 目录下会生成：

```
output/
├── storyboards/
│   └── sb_xxx.json              # 分镜脚本
├── images/
│   ├── 1-01_metadata.json       # 图像元数据
│   └── ...
├── audio/
│   ├── 1-01_metadata.json       # 音频元数据
│   └── ...
├── subtitles/
│   ├── wf_xxx_subtitle.srt      # SRT字幕
│   ├── wf_xxx_subtitle.ass      # ASS字幕
│   └── wf_xxx_subtitle.json     # JSON字幕
├── compose/
│   ├── composition_config.json  # 合成配置
│   ├── compose_video.sh         # FFmpeg脚本
│   └── wf_xxx_jianying/         # 剪映草稿目录
│       ├── draft_content.json
│       └── draft_meta_info.json
└── wf_xxx_result.json           # 工作流结果
```

## 🎭 角色一致性

系统支持多维度的角色一致性管理：

### 参考图像

```python
workflow.set_reference_image("father", "photo.jpg")
```

### 年龄变化

根据章节自动调整角色外观描述：
- 童年（5-12岁）：圆脸大眼
- 少年（13-18岁）：瘦高少年
- 青年（19-35岁）：面容英俊
- 中年（36-55岁）：成熟稳重
- 老年（56+岁）：头发花白

### 年代服装

根据场景年代自动添加服装描述：
- 1960年代：蓝色中山装
- 1970年代：绿军装
- 1980年代：的确良、红毛衣
- 1990年代：夹克、西装
- 2000年代至今：现代休闲装

## 🎬 剪映集成

系统生成的剪映草稿可以直接导入剪映APP：

1. 将草稿文件夹复制到剪映草稿目录
2. 在剪映中打开草稿
3. 素材已按时间轴排列好
4. 可进一步手动调整和导出

草稿包含：
- 视频/图片轨道
- 旁白音频轨道
- 字幕轨道
- 转场设置

## 💰 成本控制

### 三种运行模式

| 模式 | 用途 | 图像成本 | 视频成本 | 总成本 |
|------|------|----------|----------|--------|
| Mock | 流程测试 | $0 | $0 | **$0** |
| Preview | 效果预览 | ~$0.28 | ~$2.80 | ~$3 |
| Production | 正式生产 | ~$1.40 | ~$5.60 | ~$7 |

### 分步运行

```python
# 只生成分镜脚本
storyboard = workflow.run_storyboard_only(interview_text, protagonist_info)

# 只生成图像（最便宜，先测试效果）
images = workflow.run_images_only(storyboard)

# 只生成音频
audios = workflow.run_audio_only(storyboard)

# 只生成字幕
subtitle = workflow.run_subtitles_only(storyboard)

# 满意后再生成视频（最贵）
videos = workflow.run_videos_only(storyboard)
```

## 🔧 配置选项

### 跳过特定阶段

```python
result = workflow.run(
    interview_text=text,
    protagonist_info=info,
    skip_images=False,      # 跳过图像
    skip_audio=False,       # 跳过音频
    skip_videos=True,       # 跳过视频（测试时推荐）
    skip_subtitles=False,   # 跳过字幕
    skip_synthesis=False,   # 跳过合成
)
```

### TTS音色选择

```python
# 可用音色
voice_ids = [
    "zh_male_narrator",    # 男声旁白
    "zh_male_warm",        # 温暖男声
    "zh_female_narrator",  # 女声旁白（推荐）
    "zh_female_warm",      # 温暖女声
    "zh_female_gentle",    # 温柔女声
]

result = workflow.run(..., voice_id="zh_female_narrator")
```

## 📊 工作流阶段

```
[初始化] → [分镜脚本] → [图像生成] → [音频生成] → [视频生成] → [字幕生成] → [视频合成] → [完成]
   0%         5%           30%          45%          75%          80%          90%       100%
```

## 🧪 运行测试

```bash
cd video-generation
python test_workflow.py
```

测试输出：
```
============================================================
测试完成: 8 通过, 0 失败
============================================================
```

## 🎯 Coze平台配置

在Coze平台创建工作流和智能体，请参考 `coze-configs/` 目录。

### 需要创建的工作流

| 序号 | 工作流 | 文档 | 必要性 |
|------|--------|------|--------|
| WF-01 | 分镜脚本生成 | [配置文档](coze-configs/01_分镜脚本生成工作流.md) | ⭐⭐⭐ 必须 |
| WF-02 | 图像生成 | [配置文档](coze-configs/02_图像生成工作流.md) | ⭐⭐⭐ 必须 |
| WF-03 | 视频生成 | [配置文档](coze-configs/03_视频生成工作流.md) | ⭐⭐ 重要 |
| WF-04 | 语音合成 | [配置文档](coze-configs/04_语音合成工作流.md) | ⭐⭐ 重要 |

### 需要创建的智能体

| 序号 | Bot | 文档 | 用途 |
|------|-----|------|------|
| BOT-01 | 分镜脚本编写助手 | [配置文档](coze-configs/bot_分镜脚本编写助手.md) | 交互式分镜创作 |
| BOT-02 | 提示词优化助手 | [配置文档](coze-configs/bot_提示词优化助手.md) | 优化AI生成提示词 |

### 快速创建步骤

```bash
# 查看创建指南
python coze-configs/deploy_coze.py --guide

# 验证配置完整性
python coze-configs/deploy_coze.py --validate
```

详细步骤请参考 [一键创建指南](coze-configs/05_一键创建指南.md)。

## 📚 相关文档

- [Coze工作流配置指南](COZE_WORKFLOW_SETUP.md)
- [Coze平台配置文件](coze-configs/00_配置总览.md) 🆕
- [分镜脚本Prompt模板](prompts/storyboard_prompt.md)
- [图像Prompt模板](prompts/image_prompt_template.md)
- [视频Prompt模板](prompts/video_prompt_template.md)

## 🔗 依赖服务

| 服务 | 用途 | 可选替代 |
|------|------|----------|
| Coze API | 工作流调度 | 直接调用各AI服务 |
| Flux/DALL-E | 图像生成 | Stable Diffusion, Midjourney |
| Kling/Runway | 视频生成 | Pika, Sora |
| 火山引擎TTS | 语音合成 | Azure TTS, 讯飞 |
| 剪映 | 视频合成 | FFmpeg, Premiere |
