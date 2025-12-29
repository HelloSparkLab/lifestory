#!/usr/bin/env python3
"""
测试 Coze Chat API v3 端点
"""

import asyncio
import json
import httpx

COZE_API_BASE = "https://api.coze.cn"
COZE_TOKEN = "sat_5hBJx4Noohaic2psBe8gN1VqbO6qOz7I9anDXh3mSHsiJdn3VFyPlL4W1E79HoKR"
BOT_ID = "7588147802375979042"  # 正文生成Bot


async def test_v3_chat():
    """测试 v3 Chat API"""
    print("🔍 测试 Coze Chat API v3...")
    
    headers = {
        "Authorization": f"Bearer {COZE_TOKEN}",
        "Content-Type": "application/json",
    }
    
    # v3 API 格式
    payload = {
        "bot_id": BOT_ID,
        "user_id": "test_user_123",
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
    
    # 尝试不同的 API 路径
    endpoints = [
        "/v3/chat",
        "/v2/chat",
        "/api/v3/chat",
        "/open/api/v3/chat",
    ]
    
    for endpoint in endpoints:
        url = f"{COZE_API_BASE}{endpoint}"
        print(f"\n📤 尝试: {url}")
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(url, headers=headers, json=payload)
                print(f"   状态码: {response.status_code}")
                
                if response.status_code == 200:
                    print(f"   ✅ 成功！")
                    # 尝试读取响应
                    content = response.text[:500]
                    print(f"   响应: {content}")
                    return endpoint
                else:
                    error_msg = response.text[:200]
                    print(f"   ❌ 失败: {error_msg}")
                    
        except Exception as e:
            print(f"   ❌ 异常: {e}")
    
    return None


async def test_stream_v3():
    """测试流式 v3 API"""
    print("\n🔍 测试流式 v3 Chat API...")
    
    headers = {
        "Authorization": f"Bearer {COZE_TOKEN}",
        "Content-Type": "application/json",
    }
    
    payload = {
        "bot_id": BOT_ID,
        "user_id": "test_user_123",
        "stream": True,
        "auto_save_history": True,
        "additional_messages": [
            {
                "role": "user",
                "content": "你好",
                "content_type": "text"
            }
        ]
    }
    
    url = f"{COZE_API_BASE}/v3/chat"
    
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            async with client.stream("POST", url, headers=headers, json=payload) as response:
                print(f"📥 响应状态: {response.status_code}")
                print(f"📥 Content-Type: {response.headers.get('content-type')}")
                
                if response.status_code == 200:
                    full_content = ""
                    async for line in response.aiter_lines():
                        if line:
                            print(f"   行: {line[:100]}")
                            if line.startswith("data:"):
                                try:
                                    data = json.loads(line[5:].strip())
                                    event_type = data.get("event")
                                    if event_type == "conversation.message.delta":
                                        msg = data.get("message", {})
                                        content = msg.get("content", "")
                                        if content:
                                            full_content += content
                                except:
                                    pass
                    
                    if full_content:
                        print(f"\n✅ 收到内容: {full_content}")
                else:
                    content = await response.aread()
                    print(f"❌ 错误: {content.decode()[:300]}")
                    
    except Exception as e:
        print(f"❌ 异常: {e}")


async def main():
    # 先测试端点
    working_endpoint = await test_v3_chat()
    
    if working_endpoint:
        print(f"\n🎉 找到可用端点: {working_endpoint}")
    else:
        print("\n⚠️ 未找到可用端点")
        
        # 尝试流式
        await test_stream_v3()


if __name__ == "__main__":
    asyncio.run(main())

