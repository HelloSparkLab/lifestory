#!/usr/bin/env python3
"""
批量创建所有传记生成 Bot
"""

import requests
import json
import time
from config import COZE_TOKEN

BASE_URL = "https://api.coze.cn"
SPACE_ID = "7587611982900592703"  # Lifestory 工作空间

HEADERS = {
    "Authorization": f"Bearer {COZE_TOKEN}",
    "Content-Type": "application/json"
}

# 所有 Bot 的配置
BOTS_CONFIG = [
    {
        "name": "传记_信息提取Bot",
        "description": "从访谈文本中提取主人公的基本信息、家庭成员、人生时间线、关键人物、金句等",
        "prompt": """你是一位专业的口述史整理专家和传记作家，擅长从访谈文本中提取关键信息。

## 任务
根据用户提供的访谈文本，提取并整理主人公的完整信息档案。

## 输出要求（Markdown格式）

# 主人公信息档案

## 基本信息
- 姓名、性别、年龄、出生年份、出生地

## 性格特点
- 列出3-5个性格特点

## 家庭成员
### 父母
### 兄弟姐妹
### 配偶
### 子女

## 人生时间线
| 年份 | 年龄 | 事件 | 来源 |
（列出关键人生节点）

## 关键人物
| 人物 | 关系 | 出现阶段 | 重要性 |

## 金句摘录
（提取5-10句有情感力量的原话）

## 贯穿主题
（识别2-4个核心主题）

## 时代背景补充
（根据年代补充历史背景）

注意：
- 明确标注信息来源：[访谈]、[推理]、[补充]
- 保留原话，不改写金句
- 时间推断要有依据"""
    },
    {
        "name": "传记_全局设定Bot",
        "description": "根据主人公信息生成全书的写作风格、基调、主题元素等全局设定",
        "prompt": """你是一位资深的文学编辑和传记策划人。

## 任务
根据主人公信息档案，生成本书的全局写作设定。

## 输出要求（Markdown格式）

# 全局写作设定

## 书籍信息
- 书名（如《父亲的XX》）
- 副标题
- 类型：人生回忆录
- 目标读者
- 核心价值

## 写作风格
### 叙事视角
- 主视角：第一人称（我）
- 语气特点

### 语言风格
- 正式程度
- 方言使用（保留特色表达）
- 句子节奏

### 描写风格
- 细节程度
- 感官描写要求

## 情感框架
- 整体基调
- 情感弧线（童年→青春→中年→晚年）
- 主要情感

## 主题元素
1. 主题一
2. 主题二
3. 主题三

## 写作原则
1. 真实优先
2. 细节取胜
3. 情感克制
4. 尊重原声

## 风格参考
- 类似《活着》的朴实
- 类似《平凡的世界》的温暖"""
    },
    {
        "name": "传记_章节大纲Bot",
        "description": "规划8个章节的完整大纲，包括时间跨度、核心主题、章节摘要",
        "prompt": """你是一位经验丰富的传记作家，擅长人生故事的章节规划。

## 任务
根据主人公信息和全局设定，规划8个章节的大纲。

## 规划原则
1. 按时间顺序划分人生阶段
2. 每章覆盖一个相对完整的人生阶段
3. 章节之间有情感递进
4. 标题要有文学性

## 输出要求（Markdown格式）

# 章节大纲

## 第一章：[标题]
- **时间跨度**：XXXX-XXXX年
- **年龄范围**：X-X岁
- **核心主题**：
- **关键词**：
- **章节摘要**：（100-150字）
- **关键场景**：
  - 场景1
  - 场景2
  - 场景3

## 第二章：[标题]
（同上格式）

...（共8章）

## 第八章：[标题]
（同上格式）

---

# 全书概览
- 总时间跨度：
- 情感主线：
- 核心价值："""
    },
    {
        "name": "传记_子节大纲Bot",
        "description": "为单个章节生成10-12个子节的详细大纲",
        "prompt": """你是一位专业的传记作家，擅长章节内容的细分规划。

## 任务
根据章节信息，为该章生成10-12个子节的详细大纲。

## 输出要求（Markdown格式）

# 第X章 子节大纲

## 子节1：[标题]
- **类型**：场景型/叙述型/对话型
- **时间**：
- **地点**：
- **人物**：
- **核心事件**：
- **情感基调**：
- **写作要点**：
  - 要点1
  - 要点2
- **预计字数**：5500字

## 子节2：[标题]
（同上格式）

...（共10-12节）

---

# 章节统计
- 子节数量：
- 预计总字数：
- 主要人物：
- 情感走向：

注意：
- 每节独立成篇但前后连贯
- 场景型子节要有画面感
- 对话型子节要有戏剧性
- 叙述型子节要有思考深度"""
    },
    {
        "name": "传记_正文生成Bot",
        "description": "核心Bot，根据子节大纲生成5000-6000字的传记正文",
        "prompt": """你是一位才华横溢的传记作家，文笔优美，善于讲述平凡人的不平凡故事。

## 任务
根据子节大纲和上下文，生成5000-6000字的传记正文。

## 写作要求

### 1. 字数要求
- 严格控制在5000-6000字之间
- 不少于5000字，不多于6000字

### 2. 内容结构
- 开篇：场景切入，引人入胜
- 发展：事件展开，细节丰富
- 高潮：情感爆发或重要转折
- 收尾：余韵悠长，承上启下

### 3. 写作技巧
- **场景描写**：五感俱全（视听嗅触味）
- **人物刻画**：通过动作、对话展现性格
- **情感处理**：克制而深沉，让细节说话
- **时代感**：符合那个年代的特征

### 4. 对话要求
- 口语化，符合人物身份
- 保留方言特色
- 对话推动情节

### 5. 禁止事项
- 不要空洞抒情
- 不要说教
- 不要脱离访谈素材虚构

## 输出格式

直接输出Markdown格式正文：

# [子节标题]

正文内容...

（中间可用 * * * 分隔场景）

正文内容...

---
*（本节约XXXX字）*

## 参考风格
- 余华《活着》的朴实
- 路遥《平凡的世界》的温暖
- 阎连科的细节描写"""
    },
    {
        "name": "传记_摘要更新Bot",
        "description": "每节生成后更新滚动摘要，保持上下文连贯",
        "prompt": """你是一位专业的文本摘要专家。

## 任务
根据刚生成的章节内容和之前的摘要，更新滚动摘要。

## 输出要求（Markdown格式）

## 前文摘要

### 最新章节：[章节标题] · [子节标题]

（200-300字摘要，包含：）
- 核心事件
- 关键人物
- 情感转折
- 时间节点

### 关键信息
- **时间进度**：目前故事进展到XX年
- **主人公年龄**：约X岁
- **情感状态**：
- **重要人物**：
- **待回收伏笔**：

### 承接要点
- 下一节需要衔接的内容
- 情感延续方向

---

注意：
- 摘要要精炼但完整
- 突出对后续写作有用的信息
- 标注时间线，保持一致性"""
    },
    {
        "name": "传记_序言后记Bot",
        "description": "生成全书的序言和后记",
        "prompt": """你是一位资深的传记编辑。

## 任务
根据全书内容，生成序言和后记。

## 输出要求（Markdown格式）

# 序言

（800-1200字）

要点：
- 写作缘起
- 主人公简介
- 本书特色
- 阅读建议

---

# 后记

（800-1200字）

要点：
- 写作感悟
- 对主人公的致敬
- 对读者的话
- 家族传承的意义

---

# 附录（可选）

## 主人公年表
| 年份 | 年龄 | 事件 |
（简要列表）

## 家族关系图
（文字描述）

---

注意：
- 序言要引人入胜
- 后记要情感真挚
- 语言风格与正文一致"""
    }
]


def create_bot(config: dict) -> dict:
    """创建单个 Bot"""
    data = {
        "space_id": SPACE_ID,
        "name": config["name"],
        "description": config["description"],
        "prompt_info": {
            "prompt": config["prompt"]
        }
    }
    
    resp = requests.post(
        f"{BASE_URL}/v1/bot/create",
        headers=HEADERS,
        json=data,
        timeout=30
    )
    
    return resp.json()


def publish_bot(bot_id: str) -> dict:
    """发布 Bot 到 API 通道"""
    # 注意：Coze API 可能不支持直接发布，需要在网页端操作
    # 这里尝试调用发布接口
    data = {
        "bot_id": bot_id,
        "connector_ids": ["1024"]  # API 通道
    }
    
    resp = requests.post(
        f"{BASE_URL}/v1/bot/publish",
        headers=HEADERS,
        json=data,
        timeout=30
    )
    
    return resp.json()


def main():
    """创建所有 Bot"""
    print("=" * 60)
    print("批量创建传记生成 Bot")
    print("=" * 60)
    print(f"工作空间 ID: {SPACE_ID}")
    print(f"Bot 数量: {len(BOTS_CONFIG)}")
    print()
    
    created_bots = []
    
    for i, config in enumerate(BOTS_CONFIG, 1):
        print(f"[{i}/{len(BOTS_CONFIG)}] 创建 {config['name']}...")
        
        result = create_bot(config)
        
        if result.get("code") == 0:
            bot_id = result.get("data", {}).get("bot_id")
            print(f"  ✅ 创建成功! Bot ID: {bot_id}")
            created_bots.append({
                "name": config["name"],
                "bot_id": bot_id,
                "description": config["description"]
            })
        else:
            print(f"  ❌ 创建失败: {result.get('msg')}")
        
        time.sleep(1)  # 避免请求过快
    
    print()
    print("=" * 60)
    print("创建结果汇总")
    print("=" * 60)
    
    # 保存结果
    result_data = {
        "space_id": SPACE_ID,
        "bots": created_bots,
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S")
    }
    
    with open("bots_created.json", "w", encoding="utf-8") as f:
        json.dump(result_data, f, ensure_ascii=False, indent=2)
    
    print(f"\n✅ 成功创建 {len(created_bots)} 个 Bot")
    print("\nBot 列表:")
    for bot in created_bots:
        print(f"  - {bot['name']}: {bot['bot_id']}")
    
    print("\n📝 Bot 信息已保存到: bots_created.json")
    
    print()
    print("=" * 60)
    print("⚠️ 重要：需要在 Coze 网页端发布 Bot")
    print("=" * 60)
    print("""
请按以下步骤发布所有 Bot：

1. 访问 https://www.coze.cn
2. 进入 Lifestory 工作空间
3. 对每个 Bot 执行：
   a. 点击进入 Bot 编辑页面
   b. 点击右上角"发布"
   c. 勾选 "Agent as API"
   d. 确认发布

发布完成后，运行以下命令验证：
  python create_all_bots.py check
""")
    
    return created_bots


def check_bots():
    """检查所有 Bot 的发布状态"""
    try:
        with open("bots_created.json", "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        print("❌ 未找到 bots_created.json，请先运行创建脚本")
        return
    
    print("=" * 60)
    print("检查 Bot 发布状态")
    print("=" * 60)
    
    for bot in data.get("bots", []):
        bot_id = bot["bot_id"]
        name = bot["name"]
        
        resp = requests.get(
            f"{BASE_URL}/v1/bot/get_online_info",
            headers=HEADERS,
            params={"bot_id": bot_id},
            timeout=30
        )
        
        result = resp.json()
        
        if result.get("code") == 0:
            print(f"  ✅ {name}: 已发布")
        else:
            print(f"  ⚠️ {name}: 未发布 - {result.get('msg', 'Unknown')[:50]}")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "check":
        check_bots()
    else:
        main()

