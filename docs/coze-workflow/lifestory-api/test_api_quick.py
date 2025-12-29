#!/usr/bin/env python3
"""快速测试 Coze API 响应解析"""

import asyncio
import json
import httpx

COZE_API_BASE = "https://api.coze.cn"
COZE_TOKEN = "sat_5hBJx4Noohaic2psBe8gN1VqbO6qOz7I9anDXh3mSHsiJdn3VFyPlL4W1E79HoKR"
BOT_ID = "7588147802375979042"


async def test_api():
    headers = {
        "Authorization": f"Bearer {COZE_TOKEN}",
        "Content-Type": "application/json",
    }
    
    payload = {
        "bot_id": BOT_ID,
        "user_id": "test_user",
        "stream": True,
        "auto_save_history": True,
        "additional_messages": [
            {
                "role": "user",
                "content": "用100字写一段关于雪夜的描写",
                "content_type": "text"
            }
        ]
    }
    
    print("🔍 发送请求...")
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        async with client.stream(
            "POST",
            f"{COZE_API_BASE}/v3/chat",
            headers=headers,
            json=payload
        ) as response:
            print(f"状态码: {response.status_code}")
            
            full_content = ""
            current_event = None
            
            async for line in response.aiter_lines():
                line = line.strip()
                if not line:
                    continue
                
                # 解析事件类型
                if line.startswith("event:"):
                    current_event = line[6:].strip()
                    print(f"  事件: {current_event}")
                
                elif line.startswith("data:"):
                    try:
                        data = json.loads(line[5:].strip())
                        
                        if current_event == "conversation.message.delta":
                            # 打印完整数据结构用于调试
                            print(f"    delta数据: {json.dumps(data, ensure_ascii=False)[:200]}")
                            
                            # 尝试多种方式获取内容
                            content = None
                            if "content" in data:
                                content = data["content"]
                            elif "message" in data:
                                msg = data["message"]
                                if isinstance(msg, dict):
                                    content = msg.get("content", "")
                                elif isinstance(msg, str):
                                    content = msg
                            
                            if content:
                                full_content += content
                                print(f"内容: {content}", end="", flush=True)
                        
                        elif current_event == "conversation.message.completed":
                            print(f"    completed数据: {json.dumps(data, ensure_ascii=False)[:300]}")
                            msg = data.get("message", {})
                            if isinstance(msg, dict):
                                if msg.get("type") == "answer" and not full_content:
                                    full_content = msg.get("content", "")
                        
                        elif current_event == "done":
                            break
                            
                    except json.JSONDecodeError as e:
                        print(f"  JSON解析错误: {e}")
    
    print(f"\n\n✅ 收到内容长度: {len(full_content)} 字符")
    return full_content


if __name__ == "__main__":
    result = asyncio.run(test_api())
    if result:
        print("🎉 API测试成功!")
    else:
        print("❌ API测试失败")

