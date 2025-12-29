# Coze 工作流配置完整指南

## 📋 概述

本指南介绍如何在 Coze 平台上配置完整的人生传记生成工作流。

### 两种实现方案

| 方案 | 优点 | 缺点 | 推荐度 |
|------|------|------|--------|
| **方案A: 7个独立Bot** | 灵活可调 | 需单独发布 | ⭐⭐⭐ |
| **方案B: 1个工作流** | 一次发布 | 调试复杂 | ⭐⭐⭐⭐⭐ |

**推荐使用方案B（工作流）**，一次配置即可使用。

---

## 🔧 方案B: 创建主工作流

### 步骤1: 创建工作流

1. 登录 https://www.coze.cn
2. 进入「项目开发」→「工作流」
3. 点击「新建工作流」
4. 名称填写：`传记生成主流程`
5. 描述填写：`完整的人生传记生成流程，从访谈文本到最终书稿`

### 步骤2: 配置工作流节点

工作流结构如下：

```
开始
  │
  ▼
[LLM节点1: 信息提取]
  │
  ▼
[LLM节点2: 全局设定]
  │
  ▼
[LLM节点3: 章节大纲]
  │
  ▼
[循环节点: 遍历8章]
  │
  ├──▶ [LLM节点4: 子节大纲]
  │         │
  │         ▼
  │    [循环节点: 遍历10节]
  │         │
  │         ├──▶ [LLM节点5: 正文生成]
  │         │         │
  │         │         ▼
  │         │    [LLM节点6: 摘要更新]
  │         │         │
  │         └────────┘
  │
  └───────────────────┘
  │
  ▼
[LLM节点7: 序言后记]
  │
  ▼
[代码节点: 整合输出]
  │
  ▼
结束
```

### 步骤3: 配置各节点

#### 🔷 节点1: 信息提取

**节点类型**: LLM大模型

**系统提示词**:
```
你是一位资深的口述史整理专家和传记作家。根据访谈文本，提取主人公的完整信息档案。

输出要求（Markdown格式）：
# 主人公信息档案

## 基本信息
- 姓名、性别、年龄、出生年份、出生地

## 性格特点
- 列出3-5个性格特点，附具体表现

## 家庭成员
### 父母
### 兄弟姐妹
### 配偶
### 子女

## 人生时间线
| 年份 | 年龄 | 事件 | 来源 |
（列出关键人生节点）

## 关键人物
| 人物 | 关系 | 重要性 |

## 金句摘录
（提取5-10句有情感力量的原话）

## 贯穿主题
（识别2-4个核心主题）

注意：标注信息来源[访谈][推理][补充]
```

**输入变量**:
- `protagonist_type`: 主人公类型
- `protagonist_name`: 主人公姓名
- `interview_text`: 访谈文本

**输出变量**: `protagonist_info`

---

#### 🔷 节点2: 全局设定

**节点类型**: LLM大模型

**系统提示词**:
```
你是一位资深的文学编辑和传记策划人。

根据主人公信息，生成全书写作设定。

输出要求（Markdown格式）：
# 全局写作设定

## 书籍信息
- 书名（如《父亲的XX》）
- 副标题
- 核心价值

## 写作风格
- 叙事视角：第一人称（我）
- 语言风格：口语化，保留方言
- 描写要求：五感俱全

## 情感框架
- 整体基调
- 情感弧线：童年→青春→中年→晚年
- 主要情感

## 主题元素
1. 主题一
2. 主题二
3. 主题三

## 写作原则
1. 真实优先
2. 细节取胜
3. 情感克制
4. 每节5000-6000字
```

**输入变量**: `protagonist_info`
**输出变量**: `global_settings`

---

#### 🔷 节点3: 章节大纲

**节点类型**: LLM大模型

**系统提示词**:
```
你是经验丰富的传记作家。

根据主人公信息和全局设定，规划8个章节大纲。

输出要求（JSON格式）：
```json
{
  "chapters": [
    {
      "chapter_num": 1,
      "title": "章节标题",
      "time_period": "XXXX-XXXX年",
      "age_range": "X-X岁",
      "theme": "核心主题",
      "emotional_tone": "情感基调",
      "summary": "150字摘要",
      "key_scenes": ["场景1", "场景2", "场景3"]
    },
    // ... 共8章
  ]
}
```

规划原则：
1. 按时间顺序划分人生阶段
2. 每章覆盖相对完整的阶段
3. 章节间有情感递进
4. 标题要有文学性
```

**输入变量**: `protagonist_info`, `global_settings`
**输出变量**: `chapter_outline`

---

#### 🔷 循环节点A: 遍历章节

**节点类型**: 循环

**循环对象**: `chapter_outline.chapters`
**循环变量**: `current_chapter`
**循环索引**: `chapter_idx`

---

#### 🔷 节点4: 子节大纲

**节点类型**: LLM大模型

**系统提示词**:
```
你是细腻的传记作家。

为当前章节规划10个子节大纲。

当前章节信息：
{{current_chapter}}

输出要求（JSON格式）：
```json
{
  "sections": [
    {
      "section_num": 1,
      "title": "子节标题",
      "type": "场景型/叙述型/对话型",
      "time": "具体时间",
      "location": "地点",
      "characters": ["人物1", "人物2"],
      "core_event": "核心事件",
      "emotional_tone": "情感基调",
      "word_count": 5500,
      "key_points": ["要点1", "要点2"]
    },
    // ... 共10节
  ]
}
```

原则：
1. 每节独立完整
2. 前后连贯
3. 类型交替变化
4. 每节5000-6000字
```

**输入变量**: `current_chapter`, `global_settings`
**输出变量**: `section_outline`

---

#### 🔷 循环节点B: 遍历子节

**节点类型**: 循环

**循环对象**: `section_outline.sections`
**循环变量**: `current_section`
**循环索引**: `section_idx`

---

#### 🔷 节点5: 正文生成（核心）

**节点类型**: LLM大模型

**模型选择**: 豆包 128k / GLM-4 / 通义千问-Max

**系统提示词**:
```
你是才华横溢的传记作家，文笔优美，情感细腻。

根据子节大纲，生成5000-6000字的传记正文。

子节信息：
{{current_section}}

上下文摘要：
{{rolling_summary}}

写作要求：

1. 字数要求【必须遵守】
   - 严格5000-6000字
   - 不少于5000字

2. 结构要求
   - 开篇（800字）：场景切入
   - 发展（2500字）：事件展开
   - 高潮（1200字）：情感爆发
   - 收尾（500字）：承上启下

3. 场景描写
   - 五感俱全：视听嗅触味
   - 环境渲染：以景衬情
   - 细节刻画：用物件承载记忆

4. 人物刻画
   - 动作精准
   - 对话口语化
   - 保留方言特色

5. 情感处理
   - 克制而深沉
   - 让细节说话
   - 不煽情不说教

6. 输出格式
```markdown
# {子节标题}

{正文内容...}

* * *

{正文内容...}

---
*（本节约XXXX字）*
```
```

**输入变量**: `current_section`, `rolling_summary`, `global_settings`
**输出变量**: `section_content`

---

#### 🔷 节点6: 摘要更新

**节点类型**: LLM大模型

**系统提示词**:
```
你是文本摘要专家。

根据刚生成的内容，更新滚动摘要。

刚生成的内容：
{{section_content}}

之前的摘要：
{{rolling_summary}}

输出要求：
# 滚动摘要

## 最新进展
- 章节：第X章第X节
- 时间点：XXXX年，主人公X岁

## 本节核心（100字）
...

## 人物状态
| 人物 | 状态 | 关系 |
...

## 待回收伏笔
...

## 下节承接
...
```

**输入变量**: `section_content`, `rolling_summary`
**输出变量**: `rolling_summary`（更新）

---

#### 🔷 节点7: 序言后记

**节点类型**: LLM大模型

**系统提示词**:
```
你是资深传记编辑。

根据全书概要，撰写序言和后记。

输出要求：
# 序言
（800-1200字）
- 写作缘起
- 主人公简介
- 本书特色
- 阅读建议

---

# 后记
（800-1200字）
- 写作感悟
- 致敬主人公
- 给读者的话
- 家族传承意义
```

**输入变量**: `protagonist_info`, `global_settings`, `rolling_summary`
**输出变量**: `preface`, `epilogue`

---

#### 🔷 节点8: 整合输出

**节点类型**: 代码（Python）

**代码**:
```python
import json

async def main(args: Args) -> Output:
    # 获取所有生成内容
    chapters = args.params.get('all_chapters', [])
    preface = args.params.get('preface', '')
    epilogue = args.params.get('epilogue', '')
    protagonist_info = args.params.get('protagonist_info', '')
    global_settings = args.params.get('global_settings', '')
    
    # 统计字数
    total_words = sum(
        len(section.get('content', ''))
        for chapter in chapters
        for section in chapter.get('sections', [])
    )
    
    # 构建输出
    result = {
        "book": {
            "title": "父亲的山河岁月",
            "subtitle": "一个普通人的不平凡人生",
            "preface": preface,
            "chapters": chapters,
            "epilogue": epilogue
        },
        "metadata": {
            "protagonist_info": protagonist_info,
            "global_settings": global_settings,
            "total_chapters": len(chapters),
            "total_sections": sum(len(ch.get('sections', [])) for ch in chapters),
            "total_words": total_words
        }
    }
    
    return {"output": json.dumps(result, ensure_ascii=False)}
```

---

### 步骤4: 发布工作流

1. 点击右上角「发布」
2. 勾选「作为 API 发布」
3. 确认发布

### 步骤5: 获取工作流 ID

发布后，在工作流详情页获取 `workflow_id`，用于 API 调用。

---

## 📡 API 调用示例

```python
import requests
import json

COZE_TOKEN = "your_token_here"
WORKFLOW_ID = "your_workflow_id"

def run_workflow(interview_text: str, protagonist_name: str = "于永乐"):
    """运行传记生成工作流"""
    
    resp = requests.post(
        "https://api.coze.cn/v1/workflow/run",
        headers={
            "Authorization": f"Bearer {COZE_TOKEN}",
            "Content-Type": "application/json"
        },
        json={
            "workflow_id": WORKFLOW_ID,
            "parameters": {
                "protagonist_type": "爸爸",
                "protagonist_name": protagonist_name,
                "interview_text": interview_text
            }
        },
        timeout=600  # 工作流可能运行较长时间
    )
    
    return resp.json()

# 使用示例
result = run_workflow(interview_text="访谈内容...")
print(result)
```

---

## ⚠️ 注意事项

1. **模型选择**：正文生成节点建议使用 128k 上下文模型
2. **超时设置**：完整生成可能需要 30-60 分钟
3. **分批生成**：建议按章节分批调用，避免超时
4. **保存进度**：使用变量节点保存中间结果
5. **错误处理**：添加异常处理节点

---

## 📁 已创建的 Bot 列表

如果您选择方案A（独立Bot），以下是已创建的 Bot：

| Bot 名称 | Bot ID | 功能 |
|----------|--------|------|
| 传记_信息提取Bot | `7588148844845400107` | 提取主人公信息 |
| 传记_全局设定Bot | `7588148664242520083` | 生成写作设定 |
| 传记_章节大纲Bot | `7588148783465316379` | 规划8章大纲 |
| 传记_子节大纲Bot | `7588148687755837483` | 生成子节大纲 |
| 传记_正文生成Bot | `7588147802375979042` | 生成5000字正文 |
| 传记_摘要更新Bot | `7588148687755886635` | 更新滚动摘要 |
| 传记_序言后记Bot | `7588148333752582178` | 生成序言后记 |

**发布步骤**：进入每个 Bot → 发布 → 勾选「Agent as API」→ 确认

---

## 🔗 相关链接

- [Coze API 文档](https://www.coze.cn/open/docs/developer_guides/coze_api_overview)
- [工作流 API](https://www.coze.cn/open/docs/developer_guides/workflow_run)
- [Chat API](https://www.coze.cn/open/docs/developer_guides/chat_v3)

