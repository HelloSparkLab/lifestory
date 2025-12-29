# Coze 工作流配置指南

本文档详细说明如何在 Coze 平台上配置视频生成所需的工作流和智能体。

## 一、概述

### 需要创建的工作流

| 序号 | 工作流名称 | 功能 | 触发方式 |
|------|------------|------|----------|
| 1 | 分镜脚本生成 | 从访谈生成分镜JSON | API调用 |
| 2 | 图像生成 | 根据prompt生成图像 | API调用 |
| 3 | 视频生成 | 从图像生成视频 | API调用 |
| 4 | 视频合成 | 合并视频片段 | API调用 |

### 需要创建的Bot

| 序号 | Bot名称 | 功能 | 使用场景 |
|------|---------|------|----------|
| 1 | 分镜脚本编写助手 | 生成分镜脚本 | 无工作流时的备选 |
| 2 | 提示词优化助手 | 优化图像/视频提示词 | 可选增强 |

## 二、准备工作

### 1. 获取API Token

1. 登录 [Coze平台](https://www.coze.cn/)
2. 点击左侧菜单的 "Coze API"
3. 创建新的个人访问令牌
4. 勾选以下权限：
   - ✅ Bot 管理权限
   - ✅ 会话权限
   - ✅ 消息权限
   - ✅ 文件权限
   - ✅ 工作流权限
5. 保存生成的Token

### 2. 配置环境变量

在项目根目录创建 `.env` 文件：

```bash
# Coze API 配置
COZE_API_TOKEN=your_token_here
COZE_API_BASE=https://api.coze.cn

# 生成模式
GENERATION_MODE=mock  # mock / preview / production
```

## 三、工作流配置

### 工作流1: 分镜脚本生成

#### 节点配置

```
┌─────────────┐
│   开始节点   │ 输入：user_message (string)
└──────┬──────┘
       ↓
┌──────┴──────┐
│   LLM节点   │ 模型：GPT-4 / Claude / 通义千问
└──────┬──────┘
       ↓
┌──────┴──────┐
│ JSON解析节点 │ 提取shots数组
└──────┬──────┘
       ↓
┌──────┴──────┐
│   结束节点   │ 输出：storyboard_json
└─────────────┘
```

#### LLM节点配置

**系统提示词**（从 `prompts/storyboard_prompt.md` 复制）:
```
你是一位资深的纪录片导演兼分镜师...
（完整内容见storyboard_prompt.md）
```

**输入变量**:
- `{{user_message}}` - 用户消息（包含访谈内容）

**输出配置**:
- 输出变量名: `storyboard_output`
- 格式: JSON

#### 在Coze平台创建步骤

1. 进入工作空间 → 创建工作流
2. 命名为 "分镜脚本生成"
3. 添加开始节点，配置输入参数 `user_message`
4. 添加LLM节点，粘贴系统提示词
5. 添加代码节点（可选），用于JSON验证
6. 添加结束节点，配置输出
7. 保存并发布
8. 记录工作流ID

### 工作流2: 图像生成

#### 节点配置

```
┌─────────────┐
│   开始节点   │ 输入：prompt, style, reference_image
└──────┬──────┘
       ↓
┌──────┴──────┐
│ 提示词增强   │ 添加风格关键词（可选）
│   (LLM)     │
└──────┬──────┘
       ↓
┌──────┴──────┐
│  图像生成   │ 调用图像生成插件
│   插件节点   │ (DALL-E / Flux / SD)
└──────┬──────┘
       ↓
┌──────┴──────┐
│   结束节点   │ 输出：image_url
└─────────────┘
```

#### 图像生成插件配置

**推荐插件**:
1. **DALL-E 3** - OpenAI官方
2. **Flux** - 开源高质量
3. **Stable Diffusion XL** - 开源可控

**参数配置**:
```json
{
  "prompt": "{{enhanced_prompt}}",
  "size": "1920x1080",
  "quality": "high",
  "style": "natural"
}
```

### 工作流3: 视频生成

#### 节点配置

```
┌─────────────┐
│   开始节点   │ 输入：image_url, video_prompt, duration
└──────┬──────┘
       ↓
┌──────┴──────┐
│ 提示词增强   │ 添加运动控制词
│   (LLM)     │
└──────┬──────┘
       ↓
┌──────┴──────┐
│  视频生成   │ 调用视频生成插件
│   插件节点   │ (Kling / Runway / Pika)
└──────┬──────┘
       ↓
┌──────┴──────┐
│   结束节点   │ 输出：video_url
└─────────────┘
```

#### 视频生成插件配置

**推荐插件**:
1. **Kling (可灵)** - 快手出品，性价比高
2. **Runway Gen-3** - 质量高，成本较高
3. **Pika** - 简单易用

**参数配置**:
```json
{
  "image_url": "{{image_url}}",
  "prompt": "{{video_prompt}}",
  "duration": 5,
  "motion_mode": "normal"
}
```

### 工作流4: 视频合成（可选）

这个工作流用于将多个视频片段合成为完整视频。

**注意**: 视频合成通常需要在本地完成，Coze工作流可以生成合成配置。

## 四、Bot配置

### Bot1: 分镜脚本编写助手

#### 基本设置

- **名称**: 分镜脚本编写助手
- **描述**: 根据访谈内容生成3分钟视频分镜脚本
- **头像**: 导演相关图标

#### 人格设定

```
你是一位资深的纪录片导演兼分镜师，名叫"李导"。你有30年的纪录片制作经验，擅长用影像讲述普通人的故事。

你的特点：
1. 擅长从日常生活中发现感人细节
2. 注重镜头语言和情感节奏
3. 熟悉中国不同年代的视觉特征
4. 能够精确控制时长和节奏

当用户提供访谈内容时，你会：
1. 仔细阅读，提取关键事件和情感节点
2. 规划8章结构，设计约28个镜头
3. 为每个镜头撰写详细的图像和视频描述
4. 输出完整的JSON格式分镜脚本
```

#### 提示词配置

使用 `prompts/storyboard_prompt.md` 中的系统提示词。

### Bot2: 提示词优化助手

#### 人格设定

```
你是一位AI图像和视频生成专家，名叫"画师小艾"。你精通各种AI生成模型的提示词技巧。

你的任务：
1. 优化用户提供的图像生成提示词
2. 添加必要的风格关键词
3. 确保提示词符合目标模型的最佳实践
4. 保持原始场景描述的准确性
```

## 五、API调用示例

### 调用分镜脚本生成工作流

```python
from coze_client import CozeClient

client = CozeClient()

# 准备参数
parameters = {
    "user_message": """
    这是一对夫妻的故事：
    - 丈夫：于永乐，58岁
    - 妻子：王红云，58岁
    
    ## 访谈内容
    我是1966年生的，在山东农村...
    """
}

# 调用工作流
result = client.run_workflow(
    workflow_id="your_workflow_id",
    parameters=parameters
)

# 获取分镜脚本
storyboard = result.get("storyboard_output")
```

### 调用图像生成工作流

```python
result = client.run_workflow(
    workflow_id="image_generation_workflow_id",
    parameters={
        "prompt": "1966年中国农村冬季全景，大雪覆盖的村庄...",
        "style": "cinematic",
        "reference_image": ""  # 可选的参考图像URL
    }
)

image_url = result.get("image_url")
```

### 调用视频生成工作流

```python
result = client.run_workflow(
    workflow_id="video_generation_workflow_id",
    parameters={
        "image_url": "https://...",
        "video_prompt": "航拍镜头缓缓下降...",
        "duration": 5
    }
)

video_url = result.get("video_url")
```

## 六、配置文件更新

创建工作流后，更新 `config.py` 中的工作流ID：

```python
WORKFLOW_IDS = {
    "storyboard_generation": "your_storyboard_workflow_id",
    "image_generation": "your_image_workflow_id",
    "video_generation": "your_video_workflow_id",
    "video_synthesis": "your_synthesis_workflow_id",
}

BOT_IDS = {
    "storyboard_writer": "your_bot_id",
    "prompt_optimizer": "your_optimizer_bot_id",
}
```

## 七、成本控制

### 测试阶段建议

1. **使用Mock模式**: 
   ```python
   workflow = VideoWorkflow(mode="mock")
   ```

2. **限制生成数量**:
   - 只生成前5个镜头进行测试
   - 使用低分辨率预览

3. **选择经济型模型**:
   - 图像: Flux-schnell (最便宜)
   - 视频: 暂时跳过，只测试图像

### 成本估算

| 模式 | 28张图 | 28个5秒视频 | 总计 |
|------|--------|-------------|------|
| Mock | $0 | $0 | $0 |
| Preview | ~$0.28 | ~$2.80 | ~$3.08 |
| Production | ~$1.40 | ~$5.60 | ~$7.00 |

## 八、故障排除

### 常见问题

1. **工作流调用超时**
   - 增加 `timeout` 参数
   - 使用异步调用 `is_async=True`

2. **JSON解析失败**
   - 检查LLM输出是否为纯JSON
   - 添加JSON验证节点

3. **图像生成失败**
   - 检查prompt是否包含敏感词
   - 减少prompt长度

4. **视频生成失败**
   - 确保图像URL可访问
   - 检查视频时长参数

### 日志调试

```python
import logging
logging.basicConfig(level=logging.DEBUG)

# 详细日志会显示API请求和响应
```

## 九、最佳实践

1. **先测试分镜脚本生成**
   - 确保能生成完整的JSON
   - 验证镜头数量和时长

2. **图像生成测试**
   - 先用Mock模式验证流程
   - 再用单张图测试真实生成
   - 最后批量生成

3. **视频生成测试**
   - 视频最贵，最后测试
   - 先生成1-2个验证效果

4. **保存中间结果**
   - 每个阶段都保存输出
   - 方便排查问题和重试

