#!/usr/bin/env python3
"""测试生成一个小节"""

import asyncio
import json
import httpx
import re

COZE_API_BASE = "https://api.coze.cn"
COZE_TOKEN = "sat_5hBJx4Noohaic2psBe8gN1VqbO6qOz7I9anDXh3mSHsiJdn3VFyPlL4W1E79HoKR"
BOT_ID = "7588147802375979042"

PROMPT = """你是一位专业的传记作家，擅长用真挚动人的笔触书写普通人的不平凡人生。

请为人生传记写一个小节：

## 基本信息
- 主人公: 鹤炜
- 章节: 第1章 《雪夜出生的鹤炜》
- 小节: 第1节 《雪夜降生》
- 时间段: 1966年

## 小节摘要
腊月二十三的雪夜，鹤炜出生

## 访谈原文参考
俺叫鹤炜，于家庄人，生于1966年腊月二十三。那天下着大雪，接生婆是踩着雪来的。
俺爹叫于德山，老实巴交的庄稼人；俺娘姓李，勤劳善良。俺家住村西头的土坯房里。

## 写作要求
1. 字数必须达到2000字以上
2. 使用第一人称"俺"视角
3. 融入山东章丘方言
4. 包含具体场景描写和人物对话
5. 情感真挚但不煽情

请开始写作："""


async def generate_section():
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
                "content": PROMPT,
                "content_type": "text"
            }
        ]
    }
    
    print("🔍 发送请求...")
    
    async with httpx.AsyncClient(timeout=180.0) as client:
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
                
                if line.startswith("event:"):
                    current_event = line[6:].strip()
                
                elif line.startswith("data:"):
                    try:
                        data = json.loads(line[5:].strip())
                        
                        if current_event == "conversation.message.delta":
                            if data.get("type") == "answer":
                                content = data.get("content", "")
                                if content:
                                    full_content += content
                                    print(content, end="", flush=True)
                        
                        elif current_event == "conversation.message.completed":
                            if data.get("type") == "answer":
                                if not full_content:
                                    full_content = data.get("content", "")
                        
                        elif current_event == "done":
                            break
                            
                    except json.JSONDecodeError:
                        continue
    
    # 统计字数
    chinese_chars = len(re.findall(r'[\u4e00-\u9fa5]', full_content))
    print(f"\n\n{'='*50}")
    print(f"✅ 生成完成！中文字符数: {chinese_chars}")
    
    # 保存内容
    with open("output/test_section.md", "w", encoding="utf-8") as f:
        f.write(full_content)
    print("💾 已保存到 output/test_section.md")
    
    return full_content


if __name__ == "__main__":
    asyncio.run(generate_section())

