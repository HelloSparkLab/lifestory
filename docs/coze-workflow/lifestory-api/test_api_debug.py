#!/usr/bin/env python3
"""
调试 Coze API 流式响应
"""

import asyncio
import json
import httpx
from config import COZE_TOKEN, COZE_API_BASE

BOT_ID = "7588147802375979042"  # 正文生成Bot

async def test_stream():
    headers = {
        "Authorization": f"Bearer {COZE_TOKEN}",
        "Content-Type": "application/json"
    }
    
    message = "你好，请简单介绍一下你自己（用一句话）"
    
    print("发送请求...")
    
    async with httpx.AsyncClient(timeout=60) as client:
        async with client.stream(
            "POST",
            f"{COZE_API_BASE}/v3/chat",
            headers=headers,
            json={
                "bot_id": BOT_ID,
                "user_id": "test_user_001",
                "stream": True,
                "auto_save_history": False,
                "additional_messages": [
                    {
                        "role": "user",
                        "content": message,
                        "content_type": "text"
                    }
                ]
            }
        ) as response:
            print(f"状态码: {response.status_code}")
            print(f"Content-Type: {response.headers.get('content-type', 'N/A')}")
            print("\n--- 流式响应 ---\n")
            
            line_count = 0
            async for line in response.aiter_lines():
                line_count += 1
                if line_count <= 20:  # 只打印前20行
                    print(f"行{line_count}: {line[:200]}")
                elif line_count == 21:
                    print("... (更多行省略)")
            
            print(f"\n总共 {line_count} 行")


if __name__ == "__main__":
    asyncio.run(test_stream())

