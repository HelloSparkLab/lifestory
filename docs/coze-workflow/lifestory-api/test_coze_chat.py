#!/usr/bin/env python3
"""
测试 Coze Chat API 是否真的可用
"""

import asyncio
import json
import httpx

COZE_API_BASE = "https://api.coze.cn"
COZE_TOKEN = "sat_5hBJx4Noohaic2psBe8gN1VqbO6qOz7I9anDXh3mSHsiJdn3VFyPlL4W1E79HoKR"
BOT_ID = "7588147802375979042"  # 正文生成Bot


async def test_chat():
    """测试Chat API"""
    print("🔍 测试 Coze Chat API...")
    
    headers = {
        "Authorization": f"Bearer {COZE_TOKEN}",
        "Content-Type": "application/json",
    }
    
    # 测试消息
    payload = {
        "bot_id": BOT_ID,
        "user_id": "test_user",
        "stream": True,
        "auto_save_history": True,
        "additional_messages": [
            {
                "role": "user",
                "content": "你好，请用一句话介绍自己",
                "content_type": "text"
            }
        ]
    }
    
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            print(f"📤 发送请求到: {COZE_API_BASE}/v1/chat")
            
            async with client.stream(
                "POST",
                f"{COZE_API_BASE}/v1/chat",
                headers=headers,
                json=payload
            ) as response:
                print(f"📥 响应状态: {response.status_code}")
                
                if response.status_code != 200:
                    content = await response.aread()
                    print(f"❌ 错误响应: {content.decode()}")
                    return False
                
                full_content = ""
                print("\n📝 AI响应内容:")
                print("-" * 40)
                
                async for line in response.aiter_lines():
                    if line.startswith("data:"):
                        try:
                            data = json.loads(line[5:].strip())
                            event_type = data.get("event")
                            
                            if event_type == "conversation.message.delta":
                                msg = data.get("message", {})
                                if msg.get("type") == "answer":
                                    content = msg.get("content", "")
                                    if content:
                                        print(content, end="", flush=True)
                                        full_content += content
                            
                            elif event_type == "done":
                                break
                                
                        except json.JSONDecodeError:
                            continue
                
                print("\n" + "-" * 40)
                
                if full_content:
                    print(f"\n✅ API 测试成功！收到 {len(full_content)} 字符")
                    return True
                else:
                    print("\n⚠️ 未收到内容")
                    return False
                    
    except Exception as e:
        print(f"❌ 异常: {e}")
        return False


async def main():
    success = await test_chat()
    if success:
        print("\n🎉 Coze API 可以正常使用！")
    else:
        print("\n⚠️ API 可能未正确配置，请检查:")
        print("   1. Bot 是否已发布到 'Agent as API' 渠道")
        print("   2. API Token 是否有效")
        print("   3. Bot ID 是否正确")


if __name__ == "__main__":
    asyncio.run(main())

