#!/usr/bin/env python3
"""
尝试通过 API 自动发布 Bot
"""

import json
import httpx
from config import COZE_TOKEN, COZE_API_BASE

# Bot 列表
BOTS = [
    {"name": "传记_信息提取Bot", "bot_id": "7588148844845400107"},
    {"name": "传记_全局设定Bot", "bot_id": "7588148664242520083"},
    {"name": "传记_章节大纲Bot", "bot_id": "7588148783465316379"},
    {"name": "传记_子节大纲Bot", "bot_id": "7588148687755837483"},
    {"name": "传记_正文生成Bot", "bot_id": "7588147802375979042"},
    {"name": "传记_摘要更新Bot", "bot_id": "7588148687755886635"},
    {"name": "传记_序言后记Bot", "bot_id": "7588148333752582178"},
]

def try_publish_bot(bot_id: str, bot_name: str):
    """尝试发布 Bot"""
    headers = {
        "Authorization": f"Bearer {COZE_TOKEN}",
        "Content-Type": "application/json"
    }
    
    # 尝试不同的发布方式
    endpoints = [
        # 方式1: 发布API
        {
            "url": f"{COZE_API_BASE}/v1/bot/publish",
            "data": {
                "bot_id": bot_id,
                "connector_ids": ["API"]  # 尝试 API 通道
            }
        },
        # 方式2: 使用 agent_as_api
        {
            "url": f"{COZE_API_BASE}/v1/bot/publish",
            "data": {
                "bot_id": bot_id,
                "connector_ids": ["agent_as_api"]
            }
        },
        # 方式3: 空连接器
        {
            "url": f"{COZE_API_BASE}/v1/bot/publish",
            "data": {
                "bot_id": bot_id
            }
        }
    ]
    
    for i, endpoint in enumerate(endpoints):
        try:
            response = httpx.post(
                endpoint["url"],
                headers=headers,
                json=endpoint["data"],
                timeout=30
            )
            result = response.json()
            
            if result.get("code") == 0:
                print(f"  ✅ 方式{i+1}成功!")
                return True
            else:
                print(f"  ❌ 方式{i+1}: {result.get('msg', 'Unknown error')}")
        except Exception as e:
            print(f"  ❌ 方式{i+1}: {e}")
    
    return False


def main():
    print("=" * 60)
    print("🚀 尝试自动发布 Bot 到 API 通道")
    print("=" * 60)
    
    success_count = 0
    
    for bot in BOTS:
        print(f"\n📦 {bot['name']} ({bot['bot_id']})")
        if try_publish_bot(bot['bot_id'], bot['name']):
            success_count += 1
    
    print("\n" + "=" * 60)
    print(f"结果: {success_count}/{len(BOTS)} 个 Bot 发布成功")
    print("=" * 60)
    
    if success_count < len(BOTS):
        print("""
⚠️ API 自动发布失败！

Coze 的 "Agent as API" 通道需要在网页端手动发布。
请按照下面的步骤操作：
""")
        print_manual_guide()


def print_manual_guide():
    """打印手动发布指南"""
    print("""
╔══════════════════════════════════════════════════════════════╗
║           📋 手动发布 Bot 操作指南                              ║
╠══════════════════════════════════════════════════════════════╣
║                                                              ║
║  第一步: 打开 Coze 网站                                       ║
║         https://www.coze.cn                                  ║
║                                                              ║
║  第二步: 进入工作空间                                          ║
║         点击左上角 → 选择你的工作空间                           ║
║                                                              ║
║  第三步: 依次发布以下 7 个 Bot                                  ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝

需要发布的 Bot 列表:
""")
    
    for i, bot in enumerate(BOTS, 1):
        print(f"""
┌─────────────────────────────────────────────────────────────┐
│ Bot {i}: {bot['name']}
│ ID: {bot['bot_id']}
│ 
│ 操作步骤:
│   1. 在工作空间找到「{bot['name']}」
│   2. 点击进入 Bot 编辑页
│   3. 点击右上角「发布」按钮
│   4. 在弹窗中选择「Agent as API」
│   5. 点击「发布」确认
└─────────────────────────────────────────────────────────────┘""")
    
    print("""
╔══════════════════════════════════════════════════════════════╗
║  ✅ 发布完成后，运行以下命令测试:                               ║
║                                                              ║
║     python3 final_product.py                                 ║
║                                                              ║
║  系统将自动调用真实 AI 生成传记内容！                           ║
╚══════════════════════════════════════════════════════════════╝
""")


if __name__ == "__main__":
    main()

