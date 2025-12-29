#!/usr/bin/env python3
"""快速生成2个小节测试完整流程"""

import asyncio
import json
import httpx
import re
from datetime import datetime
from pathlib import Path

OUTPUT_DIR = Path(__file__).parent / "output"

COZE_API_BASE = "https://api.coze.cn"
COZE_TOKEN = "sat_5hBJx4Noohaic2psBe8gN1VqbO6qOz7I9anDXh3mSHsiJdn3VFyPlL4W1E79HoKR"
BOT_ID = "7588147802375979042"

SECTIONS = [
    {"num": 1, "title": "雪夜降生", "summary": "腊月二十三的雪夜，鹤炜出生"},
    {"num": 2, "title": "于家庄的于姓家族", "summary": "于姓家族的历史和地位"},
]

PROMPT_TEMPLATE = """你是一位专业的传记作家，擅长用真挚动人的笔触书写普通人的不平凡人生。

请为人生传记写一个小节：

## 基本信息
- 主人公: 鹤炜
- 章节: 第1章 《雪夜出生的鹤炜》
- 小节: 第{num}节 《{title}》
- 时间段: 1966年

## 小节摘要
{summary}

## 访谈原文参考
俺叫鹤炜，于家庄人，生于1966年腊月二十三。那天下着大雪，接生婆是踩着雪来的。
俺爹叫于德山，老实巴交的庄稼人；俺娘姓李，勤劳善良。俺家住村西头的土坯房里。
村里有口老井，井边有棵老槐树，夏天大伙儿都在树底下乘凉。

## 写作要求
1. 字数必须达到3000字以上
2. 使用第一人称"俺"视角，融入山东章丘方言
3. 包含具体场景描写和人物对话
4. 情感真挚但不煽情

请开始写作："""


async def generate_section(section: dict) -> dict:
    """生成一个小节"""
    prompt = PROMPT_TEMPLATE.format(**section)
    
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
            {"role": "user", "content": prompt, "content_type": "text"}
        ]
    }
    
    print(f"  📝 生成第{section['num']}节: {section['title']}")
    
    async with httpx.AsyncClient(timeout=180.0) as client:
        async with client.stream("POST", f"{COZE_API_BASE}/v3/chat", headers=headers, json=payload) as response:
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
                        if current_event == "conversation.message.delta" and data.get("type") == "answer":
                            content = data.get("content", "")
                            if content:
                                full_content += content
                        elif current_event == "done":
                            break
                    except json.JSONDecodeError:
                        continue
    
    word_count = len(re.findall(r'[\u4e00-\u9fa5]', full_content))
    print(f"    ✅ 完成 ({word_count}字)")
    
    return {
        "section_num": section["num"],
        "title": section["title"],
        "content": full_content,
        "word_count": word_count
    }


async def main():
    print("🚀 快速生成测试 (2个小节)")
    print("=" * 50)
    
    sections = []
    for sec in SECTIONS:
        result = await generate_section(sec)
        sections.append(result)
    
    # 保存数据
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    data = {
        "chapters": [{
            "chapter_num": 1,
            "title": "雪夜出生的鹤炜",
            "time_period": "1966-1973年",
            "sections": sections
        }]
    }
    
    json_path = OUTPUT_DIR / f"quick_test_{timestamp}.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    # 生成简单HTML
    html = generate_html(data)
    html_path = OUTPUT_DIR / f"quick_test_{timestamp}.html"
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)
    
    total_words = sum(s["word_count"] for s in sections)
    print(f"\n{'=' * 50}")
    print(f"✅ 完成! 总字数: {total_words}")
    print(f"📁 数据: {json_path.name}")
    print(f"📖 HTML: {html_path.name}")


def generate_html(data: dict) -> str:
    """生成HTML"""
    chapters = data["chapters"]
    sections_html = ""
    
    for ch in chapters:
        sections_html += f"<h2>第{ch['chapter_num']}章 {ch['title']}</h2>"
        for sec in ch.get("sections", []):
            sections_html += f"<h3>{sec['section_num']}. {sec['title']}</h3>"
            paragraphs = sec.get("content", "").split("\n\n")
            for p in paragraphs:
                p = p.strip()
                if p:
                    sections_html += f"<p>{p}</p>"
    
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>父亲的山河岁月 - 快速测试</title>
    <style>
        body {{
            font-family: 'Noto Serif SC', serif;
            max-width: 800px;
            margin: 0 auto;
            padding: 40px;
            line-height: 2;
            background: #fdf8f0;
            color: #333;
        }}
        h1 {{ color: #8b4513; text-align: center; }}
        h2 {{ color: #a0522d; border-bottom: 2px solid #d4a574; padding-bottom: 10px; }}
        h3 {{ color: #cd853f; }}
        p {{ text-indent: 2em; margin: 1em 0; }}
    </style>
</head>
<body>
    <h1>父亲的山河岁月</h1>
    <p style="text-align:center;color:#888;">AI 真实生成内容测试</p>
    {sections_html}
</body>
</html>"""


if __name__ == "__main__":
    asyncio.run(main())

