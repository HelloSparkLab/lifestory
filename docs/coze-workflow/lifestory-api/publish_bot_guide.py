#!/usr/bin/env python3
"""
Coze Bot 发布指南和自动化辅助脚本
帮助用户在 Coze 网页端发布 Bot 以启用 API 调用
"""

import requests
import json
import webbrowser
from config import COZE_TOKEN


def check_bot_status():
    """检查已创建的 Bot 状态"""
    token = COZE_TOKEN
    base_url = "https://api.coze.cn"
    
    # 已创建的 Bot ID
    bot_id = "7588145652883030016"
    
    print("=" * 60)
    print("Coze Bot 状态检查")
    print("=" * 60)
    
    # 检查 Bot 是否已发布
    resp = requests.get(
        f"{base_url}/v1/bot/get_online_info",
        headers={"Authorization": f"Bearer {token}"},
        params={"bot_id": bot_id},
        timeout=30
    )
    
    data = resp.json()
    
    if data.get("code") == 0:
        print(f"\n✅ Bot 已发布到 API 通道！")
        print(f"\nBot 信息:")
        bot_info = data.get("data", {})
        print(f"  名称: {bot_info.get('name', 'N/A')}")
        print(f"  描述: {bot_info.get('description', 'N/A')}")
        print(f"  Bot ID: {bot_id}")
        print(f"\n现在可以使用以下命令运行生成:")
        print(f"\n  python main.py --type 爸爸 --name 于永乐 --age 58 \\")
        print(f"      --interview ../coze-prompts/99_访谈示例.md \\")
        print(f"      --bot-id {bot_id}")
        return True
    else:
        print(f"\n⚠️ Bot 尚未发布到 API 通道")
        print(f"\n错误信息: {data.get('msg', 'Unknown error')}")
        return False


def print_publish_guide():
    """打印发布指南"""
    guide = """
╔══════════════════════════════════════════════════════════════╗
║               Coze Bot 发布指南                               ║
╚══════════════════════════════════════════════════════════════╝

Bot 已创建成功，但需要在 Coze 网页端发布到 API 通道才能使用。

📌 发布步骤
────────────────────────────────────────────────────────────────

步骤 1: 打开 Coze 平台
   访问: https://www.coze.cn
   
步骤 2: 进入 Lifestory 工作空间
   点击左上角空间切换，选择 "Lifestory" 空间
   
步骤 3: 找到"人生传记生成器" Bot
   在项目列表中找到刚创建的 Bot
   
步骤 4: 进入 Bot 编辑页面
   点击 Bot 卡片进入编辑页面
   
步骤 5: 配置系统提示词
   在"人设与回复逻辑"中添加以下提示词:

   ┌────────────────────────────────────────────────────────┐
   │ 你是一位专业的传记作家，擅长根据访谈内容创作感人至深   │
   │ 的人生故事。                                           │
   │                                                        │
   │ 你的任务是根据用户提供的访谈文本，生成高质量的人生传   │
   │ 记章节内容。                                           │
   │                                                        │
   │ 写作原则：                                             │
   │ 1. 真实感：基于访谈内容，不虚构核心情节                │
   │ 2. 细节丰富：场景描写生动，五感俱全                    │
   │ 3. 情感克制：不煽情，让细节说话                        │
   │ 4. 时代感：符合那个年代的特征                          │
   │ 5. 人物鲜活：通过对话和动作展现性格                    │
   │                                                        │
   │ 输出格式：直接输出Markdown格式的传记正文。             │
   └────────────────────────────────────────────────────────┘

步骤 6: 发布 Bot
   点击右上角"发布"按钮
   
步骤 7: 选择发布渠道
   ⚠️ 重要：必须勾选 "Agent as API" 选项！
   
   ┌────────────────────────────────────────────────────────┐
   │ 发布渠道：                                             │
   │ ☑ Agent as API  ← 必须勾选这个！                       │
   │ ☐ 扣子商店                                             │
   │ ☐ 其他渠道...                                          │
   └────────────────────────────────────────────────────────┘

步骤 8: 确认发布
   点击"确认发布"完成

步骤 9: 验证发布状态
   再次运行本脚本检查发布状态:
   python publish_bot_guide.py check


📌 Bot 信息
────────────────────────────────────────────────────────────────
Bot ID: 7588145652883030016
工作空间: Lifestory (7587611982900592703)


📌 发布成功后
────────────────────────────────────────────────────────────────
发布成功后，运行以下命令生成传记:

python main.py --type 爸爸 --name 于永乐 --age 58 \\
    --interview ../coze-prompts/99_访谈示例.md \\
    --bot-id 7588145652883030016

"""
    print(guide)


def open_coze_platform():
    """打开 Coze 平台"""
    url = "https://www.coze.cn/space/7587611982900592703/develop"
    print(f"\n🌐 正在打开 Coze 平台: {url}")
    webbrowser.open(url)


def main():
    import sys
    
    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        if cmd == "check":
            check_bot_status()
        elif cmd == "open":
            open_coze_platform()
        elif cmd == "guide":
            print_publish_guide()
        else:
            print(f"未知命令: {cmd}")
            print("可用命令: check, open, guide")
    else:
        # 默认：检查状态并显示指南
        is_published = check_bot_status()
        if not is_published:
            print_publish_guide()
            
            response = input("\n是否打开 Coze 平台? (y/n): ")
            if response.lower() == 'y':
                open_coze_platform()


if __name__ == "__main__":
    main()

